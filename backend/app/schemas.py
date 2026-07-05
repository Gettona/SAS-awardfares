from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

EuroBonusStatus = Literal["confirmed", "likely", "partner_signal_only", "unknown", "not_bookable"]


class SearchPayload(BaseModel):
    name: str | None = None
    origins: list[str] = Field(default_factory=lambda: ["CPH", "ARN", "OSL"])
    destinations: list[str] = Field(default_factory=list)
    regions: list[str] = Field(default_factory=list)
    start_date: date
    end_date: date
    cabin: str = "business"
    passengers: int = 2
    min_seats: int = 2
    max_points: int | None = None
    trip_type: str = "return"
    save: bool = False


class SavedSearchCreate(SearchPayload):
    save: bool = True


class AlertCreate(BaseModel):
    name: str
    origins: list[str] = Field(default_factory=lambda: ["CPH", "ARN", "OSL"])
    destinations: list[str] = Field(default_factory=list)
    regions: list[str] = Field(default_factory=list)
    start_date: date
    end_date: date
    cabin: str = "business"
    min_seats: int = 2
    max_points: int | None = None
    freshness_requirement: str = "Recent"
    active: bool = True


class ManualImportCreate(BaseModel):
    origin: str
    destination: str
    departure_date: date
    return_date: date | None = None
    cabin: str
    seats: int
    airline: str | None = None
    flight_numbers: str | None = None
    points: int | None = None
    taxes: float | None = None
    source: str = "Manual"
    checked_at: datetime
    confidence: str = "Medium"
    eurobonus_status: EuroBonusStatus | None = None
    mixed_cabin: bool = False
    notes: str | None = None


class SettingsUpdate(BaseModel):
    has_amex_2_for_1: bool = False
    has_sas_mastercard_fly_premium: bool = False
