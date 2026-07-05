import json
import random
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlmodel import Session, select

from app.core.config import Settings, get_settings
from app.domain.catalog import DESTINATION_BY_CODE
from app.models import AvailabilityResult, ProviderRun, SearchRequest
from app.providers.base import ProviderAvailability
from app.providers.browser_provider import (
    BrowserProvider,
    BrowserProviderError,
    BrowserSearchParams,
    PROVIDER_STATUS_COMPLETED,
    PROVIDER_STATUS_COMPLETED_NO_RESULTS,
    PROVIDER_STATUS_COMPLETED_WITH_RESULTS,
    PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED,
    PROVIDER_STATUS_DISABLED,
    PROVIDER_STATUS_FAILED,
    PROVIDER_STATUS_LOGIN_REQUIRED,
    PROVIDER_STATUS_PROVIDER_CONFIG_MISSING,
    PROVIDER_STATUS_PROVIDER_FAILED,
    PROVIDER_STATUS_RATE_LIMITED,
)
from app.providers.flyingblue_browser import FlyingBlueBrowserProvider
from app.services.alerts import check_alerts, load_json_list
from app.services.availability import save_provider_availabilities


def provider_run_to_dict(run: ProviderRun) -> dict:
    return {
        "id": run.id,
        "provider_name": run.provider_name,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
        "status": run.status,
        "results_found": run.results_found,
        "error_message": run.error_message,
        "searches_attempted": run.searches_attempted,
        "searches_succeeded": run.searches_succeeded,
        "searches_failed": run.searches_failed,
        "manual_action_required": run.manual_action_required,
        "screenshot_path": run.screenshot_path,
        "html_snapshot_path": run.html_snapshot_path,
        "provider_errors_json": run.provider_errors_json,
    }


@dataclass
class BrowserQueueItem:
    search_id: int
    params: BrowserSearchParams


class BrowserRunService:
    def __init__(
        self,
        provider: BrowserProvider | None = None,
        settings: Settings | None = None,
        delay_func=time.sleep,
    ) -> None:
        self.settings = settings or get_settings()
        self.provider = provider or FlyingBlueBrowserProvider(self.settings)
        self.delay_func = delay_func

    @property
    def provider_name(self) -> str:
        return self.provider.provider_name

    def status(self, session: Session) -> dict:
        last_run = self.last_run(session)
        return {
            "enabled": bool(self.settings.browser_automation_enabled),
            "active_provider": self.settings.browser_provider_default,
            "provider": self.provider.health_check(),
            "rate_limit": self.rate_limit_info(session),
            "last_run": provider_run_to_dict(last_run) if last_run else None,
            "saved_search_count": len(session.exec(select(SearchRequest)).all()),
            "provider_config": {
                "headless": self.settings.browser_headless,
                "profile_dir": self.settings.browser_profile_dir,
                "flyingblue_profile_dir": getattr(self.settings, "flyingblue_profile_dir", None),
                "flyingblue_start_url_configured": bool(getattr(self.settings, "flyingblue_start_url", None)),
                "flyingblue_search_url_configured": bool(getattr(self.settings, "flyingblue_search_url", None)),
                "daily_limit": self.settings.browser_daily_limit,
                "max_searches_per_run": self.settings.browser_max_searches_per_run,
                "delay_seconds": f"{self.settings.browser_min_delay_seconds}-{self.settings.browser_max_delay_seconds}",
            },
            "warning": "Results are estimated. Confirm on SAS before booking.",
        }

    def last_run(self, session: Session) -> ProviderRun | None:
        runs = session.exec(
            select(ProviderRun)
            .where(ProviderRun.provider_name == self.provider_name)
            .order_by(ProviderRun.started_at.desc())
        ).all()
        return runs[0] if runs else None

    def rate_limit_info(self, session: Session) -> dict:
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        runs = session.exec(
            select(ProviderRun)
            .where(ProviderRun.provider_name == self.provider_name)
            .where(ProviderRun.started_at >= today)
        ).all()
        used = sum(run.searches_attempted for run in runs)
        daily_limit = self.settings.browser_daily_limit
        return {
            "provider_name": self.provider_name,
            "searches_used_today": used,
            "daily_limit": daily_limit,
            "remaining_today": max(0, daily_limit - used),
            "max_searches_per_run": self.settings.browser_max_searches_per_run,
            "min_delay_seconds": self.settings.browser_min_delay_seconds,
            "max_delay_seconds": self.settings.browser_max_delay_seconds,
        }

    def build_queue(self, session: Session) -> list[BrowserQueueItem]:
        searches = session.exec(select(SearchRequest).order_by(SearchRequest.created_at.asc())).all()
        queue: list[BrowserQueueItem] = []
        for search in searches:
            origins = [origin.upper() for origin in load_json_list(search.origins_json)]
            destinations = self._resolve_destinations(search)
            for origin in origins:
                for destination in destinations:
                    if self._checked_recently(session, origin, destination, search.cabin, search.start_date, search.end_date):
                        continue
                    queue.append(
                        BrowserQueueItem(
                            search_id=search.id or 0,
                            params=BrowserSearchParams(
                                origins=[origin],
                                destinations=[destination],
                                start_date=search.start_date,
                                end_date=search.end_date,
                                cabin=search.cabin,
                                passengers=search.passengers,
                                min_seats=search.min_seats,
                                trip_type=search.trip_type,
                                max_points=search.max_points,
                                search_id=search.id,
                            ),
                        )
                    )
        return queue

    def run_saved_searches(self, session: Session) -> dict:
        run = ProviderRun(provider_name=self.provider_name, status="running")
        session.add(run)
        session.commit()
        session.refresh(run)

        provider_errors: list[dict] = []
        saved_results: list[AvailabilityResult] = []
        status = PROVIDER_STATUS_COMPLETED

        if not self.provider.enabled:
            status = PROVIDER_STATUS_DISABLED
            run.status = status
            run.error_message = "Browser automation provider is disabled."
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            return self._run_response(run, saved_results, 0)

        saved_search_count = len(session.exec(select(SearchRequest)).all())
        queue = self.build_queue(session)
        if not queue:
            run.status = PROVIDER_STATUS_COMPLETED
            run.error_message = (
                "Create a saved search first, then run the browser provider."
                if saved_search_count == 0
                else "All saved-search route/date/cabin checks were skipped because they were checked recently."
            )
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            return self._run_response(run, saved_results, 0)

        rate_limit = self.rate_limit_info(session)
        remaining_today = rate_limit["remaining_today"]
        max_to_run = min(self.settings.browser_max_searches_per_run, remaining_today, len(queue))
        if max_to_run <= 0:
            run.status = PROVIDER_STATUS_RATE_LIMITED
            run.error_message = "Daily browser automation limit reached."
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            return self._run_response(run, saved_results, len(queue))

        for index, item in enumerate(queue[:max_to_run]):
            run.searches_attempted += 1
            try:
                results = self.provider.search(item.params)
                saved = save_provider_availabilities(session, results)
                saved_results.extend(saved)
                run.searches_succeeded += 1
                run.results_found += len(saved)
            except BrowserProviderError as exc:
                status = exc.status
                run.searches_failed += 1
                run.error_message = exc.message
                run.manual_action_required = exc.manual_action_required
                run.screenshot_path = exc.screenshot_path
                run.html_snapshot_path = exc.html_snapshot_path
                provider_errors.append(exc.to_dict())
                if exc.manual_action_required or exc.status in {PROVIDER_STATUS_DISABLED, PROVIDER_STATUS_RATE_LIMITED}:
                    break
            except Exception as exc:  # pragma: no cover - defensive provider boundary
                status = PROVIDER_STATUS_FAILED
                run.searches_failed += 1
                run.error_message = str(exc)
                provider_errors.append({"status": PROVIDER_STATUS_FAILED, "message": str(exc)})

            if index < max_to_run - 1:
                self.delay_func(self._delay_seconds())

        run.status = status
        run.provider_errors_json = json.dumps(provider_errors)
        run.finished_at = datetime.now(timezone.utc)
        session.add(run)
        session.commit()
        session.refresh(run)
        hits = check_alerts(session)
        return self._run_response(run, saved_results, len(queue), alert_hits_created=len(hits))

    def first_test_params(self) -> BrowserSearchParams:
        return BrowserSearchParams(
            origins=["CPH"],
            destinations=["CUR"],
            start_date=date(2027, 2, 12),
            end_date=date(2027, 2, 14),
            cabin="business",
            passengers=2,
            min_seats=2,
            trip_type="return",
            max_points=None,
        )

    def run_first_test_search(self, session: Session) -> dict:
        run = ProviderRun(provider_name=self.provider_name, status="running")
        session.add(run)
        session.commit()
        session.refresh(run)
        saved_results: list[AvailabilityResult] = []
        provider_errors: list[dict] = []

        if not self.settings.browser_automation_enabled or not self.provider.enabled:
            run.status = PROVIDER_STATUS_DISABLED
            run.error_message = "Browser automation provider is disabled."
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            session.refresh(run)
            return self._run_response(run, saved_results, 1)

        if self.rate_limit_info(session)["remaining_today"] <= 0:
            run.status = PROVIDER_STATUS_RATE_LIMITED
            run.error_message = "Daily browser automation limit reached."
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            session.refresh(run)
            return self._run_response(run, saved_results, 1)

        run.searches_attempted = 1
        try:
            params = self.first_test_params()
            results = self.provider.first_test_search(params)
            provider_errors.extend(getattr(self.provider, "stage_events", []))
            if results:
                provider_errors.append({"stage": "saving_results", "timestamp": datetime.now(timezone.utc).isoformat()})
                saved_results = save_provider_availabilities(session, results)
                run.results_found = len(saved_results)
                run.searches_succeeded = 1
                run.status = PROVIDER_STATUS_COMPLETED_WITH_RESULTS
                provider_errors.append({"stage": "matching_alerts", "timestamp": datetime.now(timezone.utc).isoformat()})
                hits = check_alerts(session)
            else:
                run.searches_succeeded = 1
                run.status = PROVIDER_STATUS_COMPLETED_NO_RESULTS
                hits = []
            provider_errors.append({"stage": "completed", "timestamp": datetime.now(timezone.utc).isoformat()})
            run.provider_errors_json = json.dumps(provider_errors)
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            session.refresh(run)
            return self._run_response(run, saved_results, 1, alert_hits_created=len(hits))
        except BrowserProviderError as exc:
            run.status = exc.status
            run.searches_failed = 1
            run.error_message = exc.message
            run.manual_action_required = exc.manual_action_required
            run.screenshot_path = exc.screenshot_path
            run.html_snapshot_path = exc.html_snapshot_path
            provider_errors.extend(getattr(self.provider, "stage_events", []))
            provider_errors.append(exc.to_dict())
            run.provider_errors_json = json.dumps(provider_errors)
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            session.refresh(run)
            return self._run_response(run, saved_results, 1)
        except Exception as exc:  # pragma: no cover - defensive provider boundary
            run.status = PROVIDER_STATUS_PROVIDER_FAILED
            run.searches_failed = 1
            run.error_message = str(exc)
            provider_errors.extend(getattr(self.provider, "stage_events", []))
            provider_errors.append({"status": PROVIDER_STATUS_PROVIDER_FAILED, "message": str(exc)})
            run.provider_errors_json = json.dumps(provider_errors)
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            session.refresh(run)
            return self._run_response(run, saved_results, 1)

    def dry_run(self, session: Session) -> dict:
        run = ProviderRun(provider_name=self.provider_name, status="running")
        session.add(run)
        session.commit()
        session.refresh(run)
        report: dict = {
            "provider": self.provider_name,
            "page_loaded": False,
            "login_required": False,
            "captcha_detected": False,
            "search_form_found": False,
            "origin_field_found": False,
            "destination_field_found": False,
            "date_field_found": False,
            "submit_button_found": False,
        }

        if not self.settings.browser_automation_enabled or not self.provider.enabled:
            run.status = PROVIDER_STATUS_DISABLED
            run.error_message = "Browser automation provider is disabled."
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            session.refresh(run)
            return {"run": provider_run_to_dict(run), "report": report}

        try:
            report = self.provider.dry_run()
            run.status = PROVIDER_STATUS_COMPLETED
            if report.get("login_required"):
                run.status = PROVIDER_STATUS_LOGIN_REQUIRED
                run.manual_action_required = True
                run.error_message = "Please log in manually in the opened browser profile, then run the provider again."
            elif report.get("captcha_detected"):
                run.status = PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED
                run.error_message = "CAPTCHA or bot protection detected. No bypass was attempted."
            run.screenshot_path = report.get("screenshot_path")
            run.html_snapshot_path = report.get("html_snapshot_path")
            run.provider_errors_json = json.dumps(report.get("stages", []))
        except BrowserProviderError as exc:
            run.status = exc.status
            run.error_message = exc.message
            run.manual_action_required = exc.manual_action_required
            run.screenshot_path = exc.screenshot_path
            run.html_snapshot_path = exc.html_snapshot_path
            run.provider_errors_json = json.dumps([*getattr(self.provider, "stage_events", []), exc.to_dict()])
            report["error"] = exc.message
        except Exception as exc:  # pragma: no cover - defensive provider boundary
            run.status = PROVIDER_STATUS_PROVIDER_FAILED
            run.error_message = str(exc)
            run.provider_errors_json = json.dumps([{"status": PROVIDER_STATUS_PROVIDER_FAILED, "message": str(exc)}])
            report["error"] = str(exc)

        run.finished_at = datetime.now(timezone.utc)
        session.add(run)
        session.commit()
        session.refresh(run)
        return {"run": provider_run_to_dict(run), "report": report}

    def _run_response(
        self,
        run: ProviderRun,
        saved_results: list[AvailabilityResult],
        queue_size: int,
        alert_hits_created: int = 0,
    ) -> dict:
        return {
            "run": provider_run_to_dict(run),
            "results_saved": len(saved_results),
            "queue_size": queue_size,
            "alert_hits_created": alert_hits_created,
        }

    def _resolve_destinations(self, search: SearchRequest) -> list[str]:
        destinations = [destination.upper() for destination in load_json_list(search.destinations_json)]
        if destinations:
            return destinations
        regions = set(load_json_list(search.regions_json))
        return sorted(
            code
            for code, definition in DESTINATION_BY_CODE.items()
            if definition.active and (not regions or definition.region in regions)
        )

    def _checked_recently(
        self,
        session: Session,
        origin: str,
        destination: str,
        cabin: str,
        start_date,
        end_date,
    ) -> bool:
        recent_cutoff = datetime.now(timezone.utc) - timedelta(hours=2)
        existing = session.exec(
            select(AvailabilityResult)
            .where(AvailabilityResult.source == self.provider_name)
            .where(AvailabilityResult.origin == origin)
            .where(AvailabilityResult.destination == destination)
            .where(AvailabilityResult.cabin == cabin.lower())
            .where(AvailabilityResult.departure_date >= start_date)
            .where(AvailabilityResult.departure_date <= end_date)
            .where(AvailabilityResult.checked_at >= recent_cutoff)
        ).first()
        return existing is not None

    def _delay_seconds(self) -> int:
        low = max(0, self.settings.browser_min_delay_seconds)
        high = max(low, self.settings.browser_max_delay_seconds)
        return random.randint(low, high)
