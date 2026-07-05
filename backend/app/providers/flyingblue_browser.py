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
    PROVIDER_STATUS_READY,
    RawBrowserResult,
)

CONFIRM_ON_SAS_NOTE = "Estimated partner availability. Confirm availability on SAS before booking."

FLYINGBLUE_SELECTORS = {
    # TODO: These partner-site selectors are intentionally centralized because Flying Blue markup changes often.
    "login_markers": [
        "text=Log in",
        "text=Sign in",
        "text=Connectez-vous",
        "[data-testid*='login']",
    ],
    "captcha_markers": [
        "text=CAPTCHA",
        "text=verify you are human",
        "text=unusual traffic",
        "iframe[src*='captcha']",
        "iframe[src*='recaptcha']",
        "iframe[src*='hcaptcha']",
    ],
    "result_rows": [
        "[data-testid*='award']",
        "[data-testid*='flight']",
        ".flight-result",
        ".award-result",
    ],
}


class FlyingBlueBrowserProvider(BrowserProvider):
    provider_name = "Flying Blue Browser"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.enabled = bool(self.settings.browser_automation_enabled and self.settings.flyingblue_provider_enabled)
        self.context = None
        self.page = None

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
                "status": PROVIDER_STATUS_MANUAL_ACTION_REQUIRED,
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
        if not self.enabled:
            raise BrowserProviderError(PROVIDER_STATUS_DISABLED, "Flying Blue browser provider is disabled.")
        if not self.search_url:
            raise BrowserProviderError(
                PROVIDER_STATUS_MANUAL_ACTION_REQUIRED,
                "FLYINGBLUE_SEARCH_URL is not configured.",
                manual_action_required=True,
            )

        try:
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise BrowserProviderError(
                PROVIDER_STATUS_FAILED,
                "Playwright is not installed. Run `pip install -r requirements.txt` and `playwright install`.",
            ) from exc

        self.profile_dir.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            browser_type = playwright.chromium
            self.context = browser_type.launch_persistent_context(
                user_data_dir=str(self.profile_dir),
                headless=self.settings.browser_headless,
                slow_mo=500,
            )
            self.page = self.context.new_page()
            try:
                self.page.goto(self.search_url, wait_until="domcontentloaded", timeout=60_000)
                if self.detect_blocked_or_captcha(self.page):
                    screenshot_path, html_path = self._capture_artifacts(self.page, "captcha-or-block")
                    raise BrowserProviderError(
                        PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED,
                        "CAPTCHA or bot-protection was detected. The run was stopped without bypass attempts.",
                        screenshot_path=screenshot_path,
                        html_snapshot_path=html_path,
                    )
                if self.detect_login_required(self.page):
                    screenshot_path, html_path = self._capture_artifacts(self.page, "login-required")
                    raise BrowserProviderError(
                        PROVIDER_STATUS_LOGIN_REQUIRED,
                        "Login is required. Complete login manually in the headed browser profile, then run again.",
                        manual_action_required=True,
                        screenshot_path=screenshot_path,
                        html_snapshot_path=html_path,
                    )

                raw_results = self.extract_visible_results(self.page, params)
                return [self.normalize(raw) for raw in raw_results]
            except PlaywrightTimeoutError as exc:
                screenshot_path, html_path = self._capture_artifacts(self.page, "timeout")
                raise BrowserProviderError(
                    PROVIDER_STATUS_FAILED,
                    f"Browser provider timed out: {exc}",
                    screenshot_path=screenshot_path,
                    html_snapshot_path=html_path,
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

    def _capture_artifacts(self, page: object | None, reason: str) -> tuple[str | None, str | None]:
        if page is None:
            return None, None
        artifact_dir = Path(".browser-artifacts") / "flyingblue"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        base = artifact_dir / f"{timestamp}-{reason}"
        screenshot_path = f"{base}.png"
        html_path = f"{base}.html"
        try:
            page.screenshot(path=screenshot_path, full_page=True)
        except Exception:
            screenshot_path = None
        try:
            Path(html_path).write_text(page.content(), encoding="utf-8")
        except Exception:
            html_path = None
        return screenshot_path, html_path
