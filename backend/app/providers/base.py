import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime

from app.models import AvailabilityResult
from app.services.freshness import freshness_for

EUROBONUS_STATUSES = {
    "confirmed",
    "likely",
    "partner_signal_only",
    "unknown",
    "not_bookable",
}


@dataclass
class ProviderAvailability:
    origin: str
    destination: str
    departure_date: date
    cabin: str
    seats: int | None
    source: str
    checked_at: datetime
    confidence: str = "Medium"
    eurobonus_status: str | None = None
    return_date: date | None = None
    points: int | None = None
    taxes: float | None = None
    airline: str | None = None
    flight_numbers: list[str] = field(default_factory=list)
    segments: list[dict] = field(default_factory=list)
    mixed_cabin: bool = False
    notes: str | None = None
    raw_provider: dict = field(default_factory=dict)


class AwardAvailabilityProvider(ABC):
    name: str

    @abstractmethod
    def check_availability(self, routes: list[dict] | None = None) -> list[ProviderAvailability]:
        raise NotImplementedError

    def status(self) -> dict:
        return {
            "provider_name": self.name,
            "status": "ready",
            "mode": "mock/manual",
        }


def normalize_provider_result(result: ProviderAvailability) -> AvailabilityResult:
    return AvailabilityResult(
        origin=result.origin.upper(),
        destination=result.destination.upper(),
        departure_date=result.departure_date,
        return_date=result.return_date,
        cabin=result.cabin.lower(),
        seats=result.seats,
        points=result.points,
        taxes=result.taxes,
        airline=result.airline,
        flight_numbers=", ".join(result.flight_numbers) if result.flight_numbers else None,
        segments_json=json.dumps(result.segments),
        source=result.source,
        raw_provider_json=json.dumps(result.raw_provider),
        freshness=freshness_for(result.checked_at, result.source, result.confidence),
        confidence=result.confidence,
        eurobonus_status=normalize_eurobonus_status(result.eurobonus_status, result.source),
        mixed_cabin=result.mixed_cabin,
        notes=result.notes,
        checked_at=result.checked_at,
    )


def normalize_eurobonus_status(value: str | None, source: str | None = None) -> str:
    normalized = (value or "").strip().lower()
    if normalized in EUROBONUS_STATUSES:
        return normalized
    return eurobonus_status_for_source(source)


def eurobonus_status_for_source(source: str | None) -> str:
    normalized = (source or "").lower()
    if any(marker in normalized for marker in ["sas eurobonus", "eurobonus", "sas partner-award", "sas partner award"]):
        return "confirmed"
    if any(marker in normalized for marker in ["flying blue", "klm", "air france", "delta"]):
        return "partner_signal_only"
    if "skyteam" in normalized:
        return "likely"
    return "unknown"
