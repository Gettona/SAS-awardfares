import json

from sqlmodel import Session, select

from app.domain.catalog import DESTINATION_BY_CODE
from app.models import Alert, AlertHit, AvailabilityResult
from app.services.emailer import send_alert_email
from app.services.freshness import meets_freshness_requirement


def load_json_list(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return []
    return [str(item) for item in parsed]


def availability_matches_alert(alert: Alert, result: AvailabilityResult) -> bool:
    if not alert.active:
        return False

    origins = {code.upper() for code in load_json_list(alert.origins_json)}
    destinations = {code.upper() for code in load_json_list(alert.destinations_json)}
    regions = set(load_json_list(alert.regions_json))
    result_region = DESTINATION_BY_CODE.get(result.destination)

    if origins and result.origin.upper() not in origins:
        return False
    if destinations and result.destination.upper() not in destinations:
        return False
    if regions and (not result_region or result_region.region not in regions):
        return False
    if not (alert.start_date <= result.departure_date <= alert.end_date):
        return False
    if alert.cabin.lower() != result.cabin.lower():
        return False
    if result.seats is None or result.seats < alert.min_seats:
        return False
    if alert.max_points is not None and result.points is not None and result.points > alert.max_points:
        return False
    if not meets_freshness_requirement(result.freshness, alert.freshness_requirement):
        return False
    return True


def check_alerts(session: Session) -> list[AlertHit]:
    active_alerts = session.exec(select(Alert).where(Alert.active == True)).all()  # noqa: E712
    results = session.exec(select(AvailabilityResult)).all()
    hits: list[AlertHit] = []

    for alert in active_alerts:
        for result in results:
            if result.id is None or alert.id is None:
                continue
            if not availability_matches_alert(alert, result):
                continue
            existing = session.exec(
                select(AlertHit)
                .where(AlertHit.alert_id == alert.id)
                .where(AlertHit.availability_result_id == result.id)
            ).first()
            if existing:
                continue
            email_status = send_alert_email(alert, result)
            hit = AlertHit(
                alert_id=alert.id,
                availability_result_id=result.id,
                email_status=email_status,
            )
            session.add(hit)
            hits.append(hit)

    session.commit()
    for hit in hits:
        session.refresh(hit)
    return hits
