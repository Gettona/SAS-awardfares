from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date

from app.providers.base import ProviderAvailability

PROVIDER_STATUS_DISABLED = "disabled"
PROVIDER_STATUS_READY = "ready"
PROVIDER_STATUS_RUNNING = "running"
PROVIDER_STATUS_LOGIN_REQUIRED = "login_required"
PROVIDER_STATUS_MANUAL_ACTION_REQUIRED = "manual_action_required"
PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED = "captcha_or_block_detected"
PROVIDER_STATUS_RATE_LIMITED = "rate_limited"
PROVIDER_STATUS_FAILED = "failed"
PROVIDER_STATUS_COMPLETED = "completed"
PROVIDER_STATUS_COMPLETED_WITH_RESULTS = "completed_with_results"
PROVIDER_STATUS_COMPLETED_NO_RESULTS = "completed_no_results"
PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED = "provider_selector_failed"
PROVIDER_STATUS_PROVIDER_CONFIG_MISSING = "provider_config_missing"
PROVIDER_STATUS_PROVIDER_FAILED = "provider_failed"

BROWSER_PROVIDER_STATUSES = {
    PROVIDER_STATUS_DISABLED,
    PROVIDER_STATUS_READY,
    PROVIDER_STATUS_RUNNING,
    PROVIDER_STATUS_LOGIN_REQUIRED,
    PROVIDER_STATUS_MANUAL_ACTION_REQUIRED,
    PROVIDER_STATUS_CAPTCHA_OR_BLOCK_DETECTED,
    PROVIDER_STATUS_RATE_LIMITED,
    PROVIDER_STATUS_FAILED,
    PROVIDER_STATUS_COMPLETED,
    PROVIDER_STATUS_COMPLETED_WITH_RESULTS,
    PROVIDER_STATUS_COMPLETED_NO_RESULTS,
    PROVIDER_STATUS_PROVIDER_SELECTOR_FAILED,
    PROVIDER_STATUS_PROVIDER_CONFIG_MISSING,
    PROVIDER_STATUS_PROVIDER_FAILED,
}


class BrowserProviderError(Exception):
    def __init__(
        self,
        status: str,
        message: str,
        *,
        manual_action_required: bool = False,
        screenshot_path: str | None = None,
        html_snapshot_path: str | None = None,
        stage: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.manual_action_required = manual_action_required
        self.screenshot_path = screenshot_path
        self.html_snapshot_path = html_snapshot_path
        self.stage = stage

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "message": self.message,
            "manual_action_required": self.manual_action_required,
            "screenshot_path": self.screenshot_path,
            "html_snapshot_path": self.html_snapshot_path,
            "stage": self.stage,
        }


@dataclass
class BrowserSearchParams:
    origins: list[str]
    destinations: list[str]
    start_date: date
    end_date: date
    cabin: str
    passengers: int = 1
    min_seats: int = 1
    trip_type: str = "return"
    max_points: int | None = None
    search_id: int | None = None


@dataclass
class RawBrowserResult:
    origin: str
    destination: str
    departure_date: date
    cabin: str
    return_date: date | None = None
    seats: int | None = None
    points: int | None = None
    taxes: float | None = None
    airline: str | None = None
    flight_numbers: list[str] = field(default_factory=list)
    segments: list[dict] = field(default_factory=list)
    mixed_cabin: bool = False
    visible_text: str | None = None
    raw: dict = field(default_factory=dict)


class BrowserProvider(ABC):
    provider_name: str
    enabled: bool

    @abstractmethod
    def health_check(self) -> dict:
        raise NotImplementedError

    @abstractmethod
    def search(self, params: BrowserSearchParams) -> list[ProviderAvailability]:
        raise NotImplementedError

    @abstractmethod
    def normalize(self, raw_result: RawBrowserResult) -> ProviderAvailability:
        raise NotImplementedError

    @abstractmethod
    def rate_limit_info(self) -> dict:
        raise NotImplementedError

    @abstractmethod
    def run_saved_searches(self) -> dict:
        raise NotImplementedError

    @abstractmethod
    def detect_login_required(self, page: object | None = None) -> bool:
        raise NotImplementedError

    @abstractmethod
    def detect_blocked_or_captcha(self, page: object | None = None) -> bool:
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        raise NotImplementedError

    def dry_run(self) -> dict:
        return {"provider": self.provider_name, "page_loaded": False}

    def first_test_search(self, params: BrowserSearchParams) -> list[ProviderAvailability]:
        return self.search(params)
