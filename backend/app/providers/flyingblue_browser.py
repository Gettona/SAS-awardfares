from datetime import datetime, timezone
from pathlib import Path

from app.core.config import Settings, get_settings
from app.providers.base import ProviderAvailability
from app.providers.browser_provider import (
    BrowserProvider,
    BrowserProviderError,
    BrowserSearchParams,
    PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED,
    PROVIDER_STATUS_DISABLED,
    PROVIDER_STATUS_FAILED,
    PROVIDER_STATUS_LOGIN_REQUIRED,
    PROVIDER_STATUS_MANUAL_ACTION_REQUIRED,
    PROVIDER_STATUS_PROVIDER_CONFIG_MISSING,
    PROVIDER_STATUS_PROVIDER_FAILED,
    PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
    PROVIDER_STATUS_READY,
    RawBrowserResult,
)
from app.providers.selectors.flyingblue_selectors import FLYINGBLUE_SELECTORS

CONFIRM_ON_SAS_NOTE = "Estimated partner availability. Confirm availability on SAS before booking."


class FlyingBlueBrowserProvider(BrowserProvider):
    provider_name = "Flying Blue Browser"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.enabled = bool(self.settings.browser_automation_enabled and self.settings.flyingblue_provider_enabled)
        self.context = None
        self.page = None
        self.stage_events: list[dict] = []

    @property
    def profile_dir(self) -> Path:
        return Path(self.settings.flyingblue_profile_dir or self.settings.browser_profile_dir)

    @property
    def search_url(self) -> str | None:
        return self.settings.flyingblue_search_url or self.settings.flyingblue_start_url

    def health_check(self) -> dict:
        if not self.enabled:
            return {
                "provider_name": self.provider_name,
                "enabled": False,
                "status": PROVIDER_STATUS_DISABLED,
                "message": "Browser automation is disabled by default.",
            }
        if not self.search_url:
            return {
                "provider_name": self.provider_name,
                "enabled": True,
                "status": PROVIDER_STATUS_PROVIDER_CONFIG_MISSING,
                "message": "Configure FLYINGBLUE_SEARCH_URL before running the browser provider.",
            }
        return {
            "provider_name": self.provider_name,
            "enabled": True,
            "status": PROVIDER_STATUS_READY,
            "headless": self.settings.browser_headless,
            "profile_dir": str(self.profile_dir),
        }

    def status(self) -> dict:
        health = self.health_check()
        return {
            "provider_name": self.provider_name,
            "status": health["status"],
            "mode": "local headed browser",
            "enabled": health["enabled"],
        }

    def rate_limit_info(self) -> dict:
        return {
            "daily_limit": self.settings.browser_daily_limit,
            "max_searches_per_run": self.settings.browser_max_searches_per_run,
            "min_delay_seconds": self.settings.browser_min_delay_seconds,
            "max_delay_seconds": self.settings.browser_max_delay_seconds,
        }

    def run_saved_searches(self) -> dict:
        return {
            "status": PROVIDER_STATUS_MANUAL_ACTION_REQUIRED,
            "message": "Use BrowserRunService with a database session to run saved searches.",
        }

    def search(self, params: BrowserSearchParams) -> list[ProviderAvailability]:
        return self._run_search_flow(params, submit=True)

    def first_test_search(self, params: BrowserSearchParams) -> list[ProviderAvailability]:
        return self._run_search_flow(params, submit=True)

    def dry_run(self) -> dict:
        self.stage_events = []
        report = {
            "provider": self.provider_name,
            "page_loaded": False,
            "login_required": False,
            "captcha_detected": False,
            "search_form_found": False,
            "origin_field_found": False,
            "destination_field_found": False,
            "date_field_found": False,
            "submit_button_found": False,
            "screenshot_path": None,
            "html_snapshot_path": None,
            "stages": [],
        }
        self._validate_ready()
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise BrowserProviderError(
                PROVIDER_STATUS_PROVIDER_FAILED,
                "Playwright is not installed. Run `pip install -r requirements.txt` and `playwright install`.",
                stage="launching_browser",
            ) from exc

        with sync_playwright() as playwright:
            self._stage("launching_browser")
            self.context = playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.profile_dir),
                headless=self.settings.browser_headless,
                slow_mo=500,
            )
            self.page = self.context.new_page()
            try:
                self._stage("opening_provider_url")
                self.page.goto(self.search_url, wait_until="domcontentloaded", timeout=60_000)
                report["page_loaded"] = True

                self._stage("checking_login")
                report["login_required"] = self.detect_login_required(self.page)
                self._stage("checking_captcha")
                report["captcha_detected"] = self.detect_blocked_or_captcha(self.page)
                self._stage("locating_search_form")
                report["search_form_found"] = self._any_visible(self.page, FLYINGBLUE_SELECTORS["search_form"])
                report["origin_field_found"] = self._any_visible(self.page, FLYINGBLUE_SELECTORS["origin_fields"])
                report["destination_field_found"] = self._any_visible(self.page, FLYINGBLUE_SELECTORS["destination_fields"])
                report["date_field_found"] = self._any_visible(self.page, FLYINGBLUE_SELECTORS["date_fields"])
                report["submit_button_found"] = self._any_visible(self.page, FLYINGBLUE_SELECTORS["submit_buttons"])
                screenshot_path, html_path = self._capture_artifacts(self.page, "dry-run")
                report["screenshot_path"] = screenshot_path
                report["html_snapshot_path"] = html_path
                report["stages"] = self.stage_events
                return report
            finally:
                self.close()

    def _run_search_flow(self, params: BrowserSearchParams, submit: bool) -> list[ProviderAvailability]:
        self.stage_events = []
        if not self.enabled:
            raise BrowserProviderError(PROVIDER_STATUS_DISABLED, "Flying Blue browser provider is disabled.")
        if not self.search_url:
            raise BrowserProviderError(
                PROVIDER_STATUS_PROVIDER_CONFIG_MISSING,
                "FLYINGBLUE_SEARCH_URL is not configured.",
                manual_action_required=True,
                stage="opening_provider_url",
            )

        try:
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise BrowserProviderError(
                PROVIDER_STATUS_PROVIDER_FAILED,
                "Playwright is not installed. Run `pip install -r requirements.txt` and `playwright install`.",
                stage="launching_browser",
            ) from exc

        self.profile_dir.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            self._stage("launching_browser")
            browser_type = playwright.chromium
            self.context = browser_type.launch_persistent_context(
                user_data_dir=str(self.profile_dir),
                headless=self.settings.browser_headless,
                slow_mo=500,
            )
            self.page = self.context.new_page()
            try:
                self._stage("opening_provider_url")
                self.page.goto(self.search_url, wait_until="domcontentloaded", timeout=60_000)
                self._stage("checking_login")
                if self.detect_login_required(self.page):
                    screenshot_path, html_path = self._capture_artifacts(self.page, "login-required")
                    raise BrowserProviderError(
                        PROVIDER_STATUS_LOGIN_REQUIRED,
                        "Please log in manually in the opened browser profile, then run the provider again.",
                        manual_action_required=True,
                        screenshot_path=screenshot_path,
                        html_snapshot_path=html_path,
                        stage="checking_login",
                    )
                self._stage("checking_captcha")
                if self.detect_blocked_or_captcha(self.page):
                    screenshot_path, html_path = self._capture_artifacts(self.page, "captcha-or-block")
                    raise BrowserProviderError(
                        PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED,
                        "CAPTCHA or bot-protection was detected. The run was stopped without bypass attempts.",
                        screenshot_path=screenshot_path,
                        html_snapshot_path=html_path,
                        stage="checking_captcha",
                    )

                self._stage("locating_search_form")
                if not self._any_visible(self.page, FLYINGBLUE_SELECTORS["search_form"]):
                    screenshot_path, html_path = self._capture_artifacts(self.page, "selector-search-form")
                    raise BrowserProviderError(
                        PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
                        "Could not locate the provider search form. Adjust Flying Blue selectors after inspecting debug artifacts.",
                        screenshot_path=screenshot_path,
                        html_snapshot_path=html_path,
                        stage="locating_search_form",
                    )

                if submit:
                    self._fill_control("filling_origin", FLYINGBLUE_SELECTORS["origin_fields"], params.origins[0])
                    self._fill_control("filling_destination", FLYINGBLUE_SELECTORS["destination_fields"], params.destinations[0])
                    self._fill_control("selecting_dates", FLYINGBLUE_SELECTORS["date_fields"], params.start_date.isoformat(), required=False)
                    self._fill_control("selecting_passengers", FLYINGBLUE_SELECTORS["passenger_fields"], str(params.passengers), required=False)
                    self._fill_control("selecting_cabin", FLYINGBLUE_SELECTORS["cabin_fields"], params.cabin, required=False)
                    self._click_first("submitting_search", FLYINGBLUE_SELECTORS["submit_buttons"])
                    self._stage("waiting_for_results")
                    try:
                        self.page.wait_for_load_state("networkidle", timeout=30_000)
                    except Exception:
                        pass

                self._stage("extracting_results")
                raw_results = self.extract_visible_results(self.page, params)
                self._stage("normalizing_results")
                normalized = [self.normalize(raw) for raw in raw_results]
                self._stage("completed")
                return normalized
            except PlaywrightTimeoutError as exc:
                screenshot_path, html_path = self._capture_artifacts(self.page, "timeout")
                raise BrowserProviderError(
                    PROVIDER_STATUS_PROVIDER_FAILED,
                    f"Browser provider timed out: {exc}",
                    screenshot_path=screenshot_path,
                    html_snapshot_path=html_path,
                    stage=self.stage_events[-1]["stage"] if self.stage_events else "unknown",
                ) from exc
            finally:
                self.close()

    def extract_visible_results(self, page: object, params: BrowserSearchParams) -> list[RawBrowserResult]:
        text = ""
        rows: list[str] = []
        for selector in FLYINGBLUE_SELECTORS["result_rows"]:
            try:
                locator = page.locator(selector)
                count = min(locator.count(), 10)
                for index in range(count):
                    rows.append(locator.nth(index).inner_text(timeout=3_000))
            except Exception:
                continue
        try:
            text = page.locator("body").inner_text(timeout=5_000)
        except Exception:
            text = ""

        # TODO: Replace this conservative parser with provider-specific extraction once selectors are confirmed.
        if not rows:
            return []

        raw_results: list[RawBrowserResult] = []
        for visible in rows:
            origin = params.origins[0].upper()
            destination = params.destinations[0].upper()
            raw_results.append(
                RawBrowserResult(
                    origin=origin,
                    destination=destination,
                    departure_date=params.start_date,
                    return_date=params.end_date if params.trip_type == "return" else None,
                    cabin=params.cabin,
                    seats=None,
                    points=None,
                    taxes=None,
                    visible_text=visible,
                    raw={"visible_text": visible, "page_text_excerpt": text[:2000]},
                )
            )
        return raw_results

    def normalize(self, raw_result: RawBrowserResult) -> ProviderAvailability:
        return ProviderAvailability(
            origin=raw_result.origin,
            destination=raw_result.destination,
            departure_date=raw_result.departure_date,
            return_date=raw_result.return_date,
            cabin=raw_result.cabin,
            seats=raw_result.seats,
            points=raw_result.points,
            taxes=raw_result.taxes,
            airline=raw_result.airline,
            flight_numbers=raw_result.flight_numbers,
            segments=raw_result.segments,
            source=self.provider_name,
            checked_at=datetime.now(timezone.utc),
            confidence="estimated",
            eurobonus_status="partner_signal_only",
            mixed_cabin=raw_result.mixed_cabin,
            notes=CONFIRM_ON_SAS_NOTE,
            raw_provider={
                "provider": self.provider_name,
                "visible_text": raw_result.visible_text,
                "raw": raw_result.raw,
                "confirmation_required": "Confirm availability on SAS before booking.",
            },
        )

    def detect_login_required(self, page: object | None = None) -> bool:
        return self._any_visible(page, FLYINGBLUE_SELECTORS["login_markers"])

    def detect_blocked_or_captcha(self, page: object | None = None) -> bool:
        return self._any_visible(page, FLYINGBLUE_SELECTORS["captcha_markers"])

    def close(self) -> None:
        if self.context:
            self.context.close()
        self.context = None
        self.page = None

    def _any_visible(self, page: object | None, selectors: list[str]) -> bool:
        if page is None:
            return False
        for selector in selectors:
            try:
                locator = page.locator(selector)
                if locator.count() and locator.first.is_visible(timeout=1_000):
                    return True
            except Exception:
                continue
        return False

    def _validate_ready(self) -> None:
        if not self.enabled:
            raise BrowserProviderError(PROVIDER_STATUS_DISABLED, "Flying Blue browser provider is disabled.")
        if not self.search_url:
            raise BrowserProviderError(
                PROVIDER_STATUS_PROVIDER_CONFIG_MISSING,
                "FLYINGBLUE_SEARCH_URL is not configured.",
                manual_action_required=True,
                stage="opening_provider_url",
            )
        self.profile_dir.mkdir(parents=True, exist_ok=True)

    def _stage(self, stage: str) -> None:
        self.stage_events.append(
            {
                "stage": stage,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    def _first_visible_locator(self, selectors: list[str]):
        for selector in selectors:
            try:
                locator = self.page.locator(selector)
                count = locator.count()
                for index in range(count):
                    candidate = locator.nth(index)
                    if candidate.is_visible(timeout=1_000):
                        return candidate
            except Exception:
                continue
        return None

    def _fill_control(self, stage: str, selectors: list[str], value: str, required: bool = True) -> None:
        self._stage(stage)
        locator = self._first_visible_locator(selectors)
        if locator is None:
            if required:
                screenshot_path, html_path = self._capture_artifacts(self.page, f"selector-{stage}")
                raise BrowserProviderError(
                    PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
                    f"Could not locate control while {stage}. Adjust Flying Blue selectors after inspecting debug artifacts.",
                    screenshot_path=screenshot_path,
                    html_snapshot_path=html_path,
                    stage=stage,
                )
            return
        try:
            locator.fill(value, timeout=3_000)
        except Exception:
            try:
                locator.click(timeout=3_000)
                locator.type(value, timeout=3_000)
            except Exception as exc:
                if required:
                    screenshot_path, html_path = self._capture_artifacts(self.page, f"fill-{stage}")
                    raise BrowserProviderError(
                        PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
                        f"Could not fill control while {stage}: {exc}",
                        screenshot_path=screenshot_path,
                        html_snapshot_path=html_path,
                        stage=stage,
                    ) from exc

    def _click_first(self, stage: str, selectors: list[str]) -> None:
        self._stage(stage)
        locator = self._first_visible_locator(selectors)
        if locator is None:
            screenshot_path, html_path = self._capture_artifacts(self.page, f"selector-{stage}")
            raise BrowserProviderError(
                PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
                f"Could not locate submit button while {stage}. Adjust Flying Blue selectors after inspecting debug artifacts.",
                screenshot_path=screenshot_path,
                html_snapshot_path=html_path,
                stage=stage,
            )
        locator.click(timeout=5_000)

    def _capture_artifacts(self, page: object | None, reason: str) -> tuple[str | None, str | None]:
        if page is None:
            return None, None
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        safe_reason = reason.replace("_", "-")
        screenshot_dir = Path("provider_debug") / "screenshots"
        html_dir = Path("provider_debug") / "html"
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        html_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{timestamp}-flyingblue-{safe_reason}"
        screenshot_path = str(screenshot_dir / f"{filename}.png")
        html_path = str(html_dir / f"{filename}.html")
        try:
            page.screenshot(path=screenshot_path, full_page=True)
        except Exception:
            screenshot_path = None
        try:
            Path(html_path).write_text(page.content(), encoding="utf-8")
        except Exception:
            html_path = None
        return screenshot_path, html_path
