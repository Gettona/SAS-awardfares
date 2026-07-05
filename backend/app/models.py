from datetime import date, datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Airport(SQLModel, table=True):
    code: str = Field(primary_key=True, max_length=3)
    name: str
    city: str
    country: str
    region: str
    latitude: float | None = None
    longitude: float | None = None


class Destination(SQLModel, table=True):
    airport_code: str = Field(primary_key=True, foreign_key="airport.code")
    name: str
    region: str
    tropical_score: int = 80
    active: bool = True


class Route(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    origin: str = Field(index=True, max_length=3)
    destination: str = Field(index=True, max_length=3)
    via_airport: str | None = Field(default=None, max_length=3)
    route_type: str = "one_stop"
    active: bool = True


class SearchRequest(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str | None = None
    origins_json: str
    destinations_json: str = "[]"
    regions_json: str = "[]"
    start_date: date
    end_date: date
    cabin: str
    passengers: int = 1
    min_seats: int = 1
    max_points: int | None = None
    trip_type: str = "return"
    created_at: datetime = Field(default_factory=utc_now)


class AvailabilityResult(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    origin: str = Field(index=True, max_length=3)
    destination: str = Field(index=True, max_length=3)
    departure_date: date = Field(index=True)
    return_date: date | None = None
    cabin: str = Field(index=True)
    seats: int | None = None
    points: int | None = None
    taxes: float | None = None
    airline: str | None = None
    flight_numbers: str | None = None
    segments_json: str = "[]"
    source: str = Field(index=True)
    raw_provider_json: str = "{}"
    freshness: str = "Fresh"
    confidence: str = "Medium"
    eurobonus_status: str = Field(default="unknown", index=True)
    mixed_cabin: bool = False
    notes: str | None = None
    checked_at: datetime = Field(default_factory=utc_now, index=True)
    created_at: datetime = Field(default_factory=utc_now)


class Alert(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    origins_json: str
    destinations_json: str = "[]"
    regions_json: str = "[]"
    start_date: date
    end_date: date
    cabin: str
    min_seats: int = 1
    max_points: int | None = None
    freshness_requirement: str = "Recent"
    active: bool = True
    created_at: datetime = Field(default_factory=utc_now)


class AlertHit(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    alert_id: int = Field(foreign_key="alert.id", index=True)
    availability_result_id: int = Field(foreign_key="availabilityresult.id", index=True)
    sent_at: datetime = Field(default_factory=utc_now)
    email_status: str = "mock_sent"


class ProviderRun(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    provider_name: str = Field(index=True)
    started_at: datetime = Field(default_factory=utc_now)
    finished_at: datetime | None = None
    status: str = "running"
    results_found: int = 0
    error_message: str | None = None
    searches_attempted: int = 0
    searches_succeeded: int = 0
    searches_failed: int = 0
    manual_action_required: bool = False
    screenshot_path: str | None = None
    html_snapshot_path: str | None = None
    provider_errors_json: str = "[]"


class UserSettings(SQLModel, table=True):
    id: int | None = Field(default=1, primary_key=True)
    has_amex_2_for_1: bool = False
    has_sas_mastercard_fly_premium: bool = False
    updated_at: datetime = Field(default_factory=utc_now)
