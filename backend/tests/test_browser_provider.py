import json
from datetime import date, datetime, timezone
from types import SimpleNamespace

from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine, select

from app.core.config import Settings
from app.models import Alert, AlertHit, AvailabilityResult, ProviderRun, SearchRequest
from app.providers.base import ProviderAvailability, normalize_provider_result
from app.providers.browser_provider import (
    BrowserProvider,
    BrowserProviderError,
    BrowserSearchParams,
    PROVIDER_STATUS_COMPLETED_NO_RESULTS,
    PROVIDER_STATUS_COMPLETED_WITH_RESULTS,
    PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED,
    PROVIDER_STATUS_DISABLED,
    PROVIDER_STATUS_LOGIN_REQUIRED,
    PROVIDER_STATUS_PROVIDER_CONFIG_MISSING,
    PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
    PROVIDER_STATUS_RATE_LIMITED,
    RawBrowserResult,
)
from app.providers.flyingblue_browser import CONFIRM_ON_SAS_NOTE, FlyingBlueBrowserProvider
from app.services.browser_queue import BrowserRunService


def browser_settings(**overrides):
    defaults = {
        "browser_automation_enabled": True,
        "browser_provider_default": "flyingblue",
        "browser_daily_limit": 100,
        "browser_max_searches_per_run": 20,
        "browser_min_delay_seconds": 0,
        "browser_max_delay_seconds": 0,
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


class FakeBrowserProvider(BrowserProvider):
    provider_name = "Flying Blue Browser"

    def __init__(
        self,
        enabled=True,
        error: BrowserProviderError | None = None,
        results: list[ProviderAvailability] | None = None,
        dry_report: dict | None = None,
        dry_error: BrowserProviderError | None = None,
    ) -> None:
        self.enabled = enabled
        self.error = error
        self.results = results
        self.dry_report = dry_report
        self.dry_error = dry_error
        self.calls: list[BrowserSearchParams] = []
        self.stage_events: list[dict] = []

    def health_check(self) -> dict:
        return {"provider_name": self.provider_name, "enabled": self.enabled, "status": "ready"}

    def search(self, params: BrowserSearchParams) -> list[ProviderAvailability]:
        self.calls.append(params)
        if self.error:
            raise self.error
        if self.results is not None:
            return self.results
        return [
            ProviderAvailability(
                origin=params.origins[0],
                destination=params.destinations[0],
                departure_date=params.start_date,
                return_date=params.end_date if params.trip_type == "return" else None,
                cabin=params.cabin,
                seats=2,
                points=176000,
                taxes=1200,
                airline="KLM",
                flight_numbers=["KL1270", "KL735"],
                segments=[
                    {"origin": params.origins[0], "destination": "AMS", "airline": "KLM"},
                    {"origin": "AMS", "destination": params.destinations[0], "airline": "KLM"},
                ],
                source=self.provider_name,
                checked_at=datetime.now(timezone.utc),
                confidence="estimated",
                notes=CONFIRM_ON_SAS_NOTE,
                raw_provider={"fake": True},
            )
        ]

    def dry_run(self) -> dict:
        if self.dry_error:
            raise self.dry_error
        return self.dry_report or {
            "provider": self.provider_name,
            "page_loaded": True,
            "login_required": False,
            "captcha_detected": False,
            "search_form_found": True,
            "origin_field_found": True,
            "destination_field_found": True,
            "date_field_found": True,
            "submit_button_found": True,
            "screenshot_path": "provider_debug/screenshots/fake.png",
            "html_snapshot_path": "provider_debug/html/fake.html",
            "stages": [{"stage": "dry_run"}],
        }

    def normalize(self, raw_result: RawBrowserResult) -> ProviderAvailability:
        return FlyingBlueBrowserProvider(settings=Settings()).normalize(raw_result)

    def rate_limit_info(self) -> dict:
        return {}

    def run_saved_searches(self) -> dict:
        return {}

    def detect_login_required(self, page=None) -> bool:
        return False

    def detect_blocked_or_captcha(self, page=None) -> bool:
        return False

    def close(self) -> None:
        return None


def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return Session(engine)


def add_saved_search(session: Session, origins=None, destinations=None) -> SearchRequest:
    search = SearchRequest(
        name="Browser test search",
        origins_json=json.dumps(origins or ["CPH"]),
        destinations_json=json.dumps(destinations or ["CUR"]),
        regions_json=json.dumps([]),
        start_date=date(2027, 2, 12),
        end_date=date(2027, 2, 26),
        cabin="business",
        passengers=2,
        min_seats=2,
        max_points=180000,
        trip_type="return",
    )
    session.add(search)
    session.commit()
    session.refresh(search)
    return search


def test_browser_provider_disabled_by_default():
    provider = FlyingBlueBrowserProvider(settings=Settings(browser_automation_enabled=False, flyingblue_provider_enabled=False))

    assert provider.enabled is False
    assert provider.health_check()["status"] == PROVIDER_STATUS_DISABLED


def test_provider_health_check_ready_when_enabled_and_configured():
    provider = FlyingBlueBrowserProvider(
        settings=Settings(
            browser_automation_enabled=True,
            flyingblue_provider_enabled=True,
            flyingblue_search_url="https://example.test/search",
        )
    )

    health = provider.health_check()

    assert health["status"] == "ready"
    assert health["enabled"] is True


def test_provider_health_check_reports_missing_config():
    provider = FlyingBlueBrowserProvider(
        settings=Settings(
            browser_automation_enabled=True,
            flyingblue_provider_enabled=True,
            flyingblue_search_url="",
            flyingblue_start_url="",
        )
    )

    health = provider.health_check()

    assert health["status"] == PROVIDER_STATUS_PROVIDER_CONFIG_MISSING
    assert health["enabled"] is True


def test_rate_limit_protection_blocks_when_daily_limit_reached():
    with session_factory() as session:
        add_saved_search(session)
        session.add(
            ProviderRun(
                provider_name="Flying Blue Browser",
                started_at=datetime.now(timezone.utc),
                status="completed",
                searches_attempted=1,
            )
        )
        session.commit()
        service = BrowserRunService(
            provider=FakeBrowserProvider(),
            settings=browser_settings(browser_daily_limit=1),
            delay_func=lambda _: None,
        )

        result = service.run_saved_searches(session)

        assert result["run"]["status"] == PROVIDER_STATUS_RATE_LIMITED
        assert result["run"]["searches_attempted"] == 0


def test_max_searches_per_run_is_enforced():
    with session_factory() as session:
        add_saved_search(session, origins=["CPH", "ARN"], destinations=["CUR", "AUA"])
        provider = FakeBrowserProvider()
        service = BrowserRunService(
            provider=provider,
            settings=browser_settings(browser_max_searches_per_run=2),
            delay_func=lambda _: None,
        )

        result = service.run_saved_searches(session)

        assert result["run"]["searches_attempted"] == 2
        assert len(provider.calls) == 2


def test_daily_limit_caps_searches_even_when_per_run_allows_more():
    with session_factory() as session:
        add_saved_search(session, origins=["CPH", "ARN"], destinations=["CUR", "AUA"])
        provider = FakeBrowserProvider()
        service = BrowserRunService(
            provider=provider,
            settings=browser_settings(browser_daily_limit=1, browser_max_searches_per_run=20),
            delay_func=lambda _: None,
        )

        result = service.run_saved_searches(session)

        assert result["run"]["searches_attempted"] == 1
        assert len(provider.calls) == 1


def test_login_required_status_is_logged():
    with session_factory() as session:
        add_saved_search(session)
        provider = FakeBrowserProvider(
            error=BrowserProviderError(
                PROVIDER_STATUS_LOGIN_REQUIRED,
                "Login required",
                manual_action_required=True,
            )
        )
        service = BrowserRunService(provider=provider, settings=browser_settings(), delay_func=lambda _: None)

        result = service.run_saved_searches(session)

        assert result["run"]["status"] == PROVIDER_STATUS_LOGIN_REQUIRED
        assert result["run"]["manual_action_required"] is True
        assert result["run"]["searches_failed"] == 1


def test_captcha_or_block_status_is_logged():
    with session_factory() as session:
        add_saved_search(session)
        provider = FakeBrowserProvider(
            error=BrowserProviderError(
                PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED,
                "CAPTCHA detected",
                screenshot_path=".browser-artifacts/flyingblue/captcha.png",
            )
        )
        service = BrowserRunService(provider=provider, settings=browser_settings(), delay_func=lambda _: None)

        result = service.run_saved_searches(session)

        assert result["run"]["status"] == PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED
        assert "captcha.png" in result["run"]["screenshot_path"]


def test_normalization_from_mocked_visible_data_marks_estimated_and_sas_confirmation():
    provider = FlyingBlueBrowserProvider(settings=Settings())
    raw = RawBrowserResult(
        origin="CPH",
        destination="CUR",
        departure_date=date(2027, 2, 12),
        return_date=date(2027, 2, 26),
        cabin="business",
        seats=None,
        points=176000,
        visible_text="Business award 176000 points",
    )

    normalized = provider.normalize(raw)
    result = normalize_provider_result(normalized)

    assert result.source == "Flying Blue Browser"
    assert result.confidence == "estimated"
    assert result.eurobonus_status == "partner_signal_only"
    assert result.freshness == "Estimated"
    assert result.notes == CONFIRM_ON_SAS_NOTE
    assert "Confirm availability on SAS" in result.raw_provider_json


def test_provider_run_logging_and_result_storage():
    with session_factory() as session:
        add_saved_search(session)
        service = BrowserRunService(provider=FakeBrowserProvider(), settings=browser_settings(), delay_func=lambda _: None)

        result = service.run_saved_searches(session)

        assert result["run"]["status"] == "completed"
        assert result["run"]["results_found"] == 1
        assert result["run"]["searches_succeeded"] == 1


def test_first_test_search_uses_single_controlled_params_and_partner_status():
    with session_factory() as session:
        provider = FakeBrowserProvider()
        service = BrowserRunService(provider=provider, settings=browser_settings(), delay_func=lambda _: None)

        result = service.run_first_test_search(session)
        saved = session.exec(select(AvailabilityResult)).all()

        assert result["run"]["status"] == PROVIDER_STATUS_COMPLETED_WITH_RESULTS
        assert result["run"]["searches_attempted"] == 1
        assert result["queue_size"] == 1
        assert len(provider.calls) == 1
        assert provider.calls[0].origins == ["CPH"]
        assert provider.calls[0].destinations == ["CUR"]
        assert provider.calls[0].start_date == date(2027, 2, 12)
        assert provider.calls[0].end_date == date(2027, 2, 14)
        assert saved[0].source == "Flying Blue Browser"
        assert saved[0].eurobonus_status == "partner_signal_only"


def test_first_test_search_logs_no_results_status():
    with session_factory() as session:
        provider = FakeBrowserProvider(results=[])
        service = BrowserRunService(provider=provider, settings=browser_settings(), delay_func=lambda _: None)

        result = service.run_first_test_search(session)

        assert result["run"]["status"] == PROVIDER_STATUS_COMPLETED_NO_RESULTS
        assert result["run"]["searches_attempted"] == 1
        assert result["run"]["searches_succeeded"] == 1
        assert result["results_saved"] == 0


def test_first_test_search_respects_daily_limit_before_provider_call():
    with session_factory() as session:
        session.add(
            ProviderRun(
                provider_name="Flying Blue Browser",
                started_at=datetime.now(timezone.utc),
                status="completed",
                searches_attempted=1,
            )
        )
        session.commit()
        provider = FakeBrowserProvider()
        service = BrowserRunService(
            provider=provider,
            settings=browser_settings(browser_daily_limit=1),
            delay_func=lambda _: None,
        )

        result = service.run_first_test_search(session)

        assert result["run"]["status"] == PROVIDER_STATUS_RATE_LIMITED
        assert result["run"]["searches_attempted"] == 0
        assert provider.calls == []


def test_first_test_login_required_status_and_artifacts_are_logged():
    with session_factory() as session:
        provider = FakeBrowserProvider(
            error=BrowserProviderError(
                PROVIDER_STATUS_LOGIN_REQUIRED,
                "Login required",
                manual_action_required=True,
                screenshot_path="provider_debug/screenshots/login.png",
                html_snapshot_path="provider_debug/html/login.html",
                stage="checking_login",
            )
        )
        service = BrowserRunService(provider=provider, settings=browser_settings(), delay_func=lambda _: None)

        result = service.run_first_test_search(session)

        assert result["run"]["status"] == PROVIDER_STATUS_LOGIN_REQUIRED
        assert result["run"]["manual_action_required"] is True
        assert result["run"]["searches_failed"] == 1
        assert "login.png" in result["run"]["screenshot_path"]
        assert "login.html" in result["run"]["html_snapshot_path"]


def test_first_test_selector_failure_saves_stage_and_artifacts():
    with session_factory() as session:
        provider = FakeBrowserProvider(
            error=BrowserProviderError(
                PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
                "Selector failed",
                screenshot_path="provider_debug/screenshots/selector.png",
                html_snapshot_path="provider_debug/html/selector.html",
                stage="locating_search_form",
            )
        )
        service = BrowserRunService(provider=provider, settings=browser_settings(), delay_func=lambda _: None)

        result = service.run_first_test_search(session)

        assert result["run"]["status"] == PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED
        assert "selector.png" in result["run"]["screenshot_path"]
        assert "locating_search_form" in result["run"]["provider_errors_json"]


def test_dry_run_disabled_returns_selector_report_shape():
    with session_factory() as session:
        service = BrowserRunService(
            provider=FakeBrowserProvider(enabled=False),
            settings=browser_settings(browser_automation_enabled=False),
            delay_func=lambda _: None,
        )

        result = service.dry_run(session)

        assert result["run"]["status"] == PROVIDER_STATUS_DISABLED
        assert result["report"]["page_loaded"] is False
        assert result["report"]["search_form_found"] is False
        assert result["report"]["submit_button_found"] is False


def test_dry_run_login_required_status_is_logged():
    with session_factory() as session:
        service = BrowserRunService(
            provider=FakeBrowserProvider(
                dry_report={
                    "provider": "Flying Blue Browser",
                    "page_loaded": True,
                    "login_required": True,
                    "captcha_detected": False,
                    "search_form_found": False,
                    "origin_field_found": False,
                    "destination_field_found": False,
                    "date_field_found": False,
                    "submit_button_found": False,
                    "screenshot_path": "provider_debug/screenshots/login.png",
                    "html_snapshot_path": "provider_debug/html/login.html",
                    "stages": [{"stage": "checking_login"}],
                }
            ),
            settings=browser_settings(),
            delay_func=lambda _: None,
        )

        result = service.dry_run(session)

        assert result["run"]["status"] == PROVIDER_STATUS_LOGIN_REQUIRED
        assert result["run"]["manual_action_required"] is True
        assert "login.png" in result["run"]["screenshot_path"]


def test_dry_run_captcha_status_is_logged_without_bypass():
    with session_factory() as session:
        service = BrowserRunService(
            provider=FakeBrowserProvider(
                dry_report={
                    "provider": "Flying Blue Browser",
                    "page_loaded": True,
                    "login_required": False,
                    "captcha_detected": True,
                    "search_form_found": False,
                    "origin_field_found": False,
                    "destination_field_found": False,
                    "date_field_found": False,
                    "submit_button_found": False,
                    "screenshot_path": "provider_debug/screenshots/captcha.png",
                    "html_snapshot_path": "provider_debug/html/captcha.html",
                    "stages": [{"stage": "checking_captcha"}],
                }
            ),
            settings=browser_settings(),
            delay_func=lambda _: None,
        )

        result = service.dry_run(session)

        assert result["run"]["status"] == PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED
        assert "CAPTCHA" in result["run"]["error_message"]


def test_dry_run_error_saves_provider_artifacts():
    with session_factory() as session:
        service = BrowserRunService(
            provider=FakeBrowserProvider(
                dry_error=BrowserProviderError(
                    PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
                    "Selector failed",
                    screenshot_path="provider_debug/screenshots/dry-selector.png",
                    html_snapshot_path="provider_debug/html/dry-selector.html",
                    stage="locating_search_form",
                )
            ),
            settings=browser_settings(),
            delay_func=lambda _: None,
        )

        result = service.dry_run(session)

        assert result["run"]["status"] == PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED
        assert "dry-selector.png" in result["run"]["screenshot_path"]
        assert result["report"]["error"] == "Selector failed"


def test_alert_matching_after_browser_result_and_duplicate_hit_prevention():
    with session_factory() as session:
        add_saved_search(session)
        alert = Alert(
            name="Browser alert",
            origins_json=json.dumps(["CPH"]),
            destinations_json=json.dumps(["CUR"]),
            regions_json=json.dumps([]),
            start_date=date(2027, 2, 1),
            end_date=date(2027, 2, 28),
            cabin="business",
            min_seats=2,
            max_points=180000,
            freshness_requirement="Estimated",
            active=True,
        )
        session.add(alert)
        session.commit()
        service = BrowserRunService(provider=FakeBrowserProvider(), settings=browser_settings(), delay_func=lambda _: None)

        first = service.run_saved_searches(session)
        second = service.run_saved_searches(session)
        hits = session.exec(select(AlertHit)).all()

        assert first["alert_hits_created"] == 1
        assert second["alert_hits_created"] == 0
        assert len(hits) == 1


def test_browser_result_freshness_is_estimated():
    provider_result = ProviderAvailability(
        origin="CPH",
        destination="CUR",
        departure_date=date(2027, 2, 12),
        cabin="business",
        seats=2,
        source="Flying Blue Browser",
        checked_at=datetime.now(timezone.utc),
        confidence="estimated",
        notes=CONFIRM_ON_SAS_NOTE,
    )

    result = normalize_provider_result(provider_result)

    assert result.freshness == "Estimated"
