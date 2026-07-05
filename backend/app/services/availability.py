from sqlmodel import Session, select

from app.models import AvailabilityResult
from app.providers.base import ProviderAvailability, normalize_provider_result
from app.services.freshness import freshness_for


def find_duplicate(session: Session, result: AvailabilityResult) -> AvailabilityResult | None:
    statement = (
        select(AvailabilityResult)
        .where(AvailabilityResult.origin == result.origin)
        .where(AvailabilityResult.destination == result.destination)
        .where(AvailabilityResult.departure_date == result.departure_date)
        .where(AvailabilityResult.cabin == result.cabin)
        .where(AvailabilityResult.source == result.source)
        .where(AvailabilityResult.flight_numbers == result.flight_numbers)
    )
    return session.exec(statement).first()


def save_provider_availabilities(
    session: Session,
    provider_results: list[ProviderAvailability],
) -> list[AvailabilityResult]:
    saved: list[AvailabilityResult] = []
    for provider_result in provider_results:
        result = normalize_provider_result(provider_result)
        duplicate = find_duplicate(session, result)
        if duplicate:
            duplicate.seats = result.seats
            duplicate.points = result.points
            duplicate.taxes = result.taxes
            duplicate.raw_provider_json = result.raw_provider_json
            duplicate.freshness = result.freshness
            duplicate.confidence = result.confidence
            duplicate.eurobonus_status = result.eurobonus_status
            duplicate.notes = result.notes
            duplicate.checked_at = result.checked_at
            saved.append(duplicate)
        else:
            session.add(result)
            saved.append(result)
    session.commit()
    for result in saved:
        session.refresh(result)
    return saved


def update_freshness_statuses(session: Session) -> int:
    count = 0
    for result in session.exec(select(AvailabilityResult)).all():
        updated = freshness_for(result.checked_at, result.source, result.confidence)
        if updated != result.freshness:
            result.freshness = updated
            count += 1
    session.commit()
    return count
