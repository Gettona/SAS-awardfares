import json
from datetime import date, datetime, timezone

from app.models import Alert, AvailabilityResult
from app.services.alerts import availability_matches_alert


def test_alert_matching_requires_region_date_cabin_seats_points_and_freshness():
    alert = Alert(
        name="Caribbean business",
        origins_json=json.dumps(["CPH", "ARN", "OSL"]),
        destinations_json=json.dumps([]),
        regions_json=json.dumps(["Caribbean"]),
        start_date=date(2027, 1, 1),
        end_date=date(2027, 3, 31),
        cabin="business",
        min_seats=2,
        max_points=180000,
        freshness_requirement="Recent",
        active=True,
    )
    result = AvailabilityResult(
        origin="CPH",
        destination="CUR",
        departure_date=date(2027, 2, 12),
        cabin="business",
        seats=2,
        points=176000,
        source="MockProvider",
        freshness="Fresh",
        confidence="High",
        checked_at=datetime.now(timezone.utc),
    )

    assert availability_matches_alert(alert, result)


def test_alert_matching_rejects_stale_or_too_expensive_result():
    alert = Alert(
        name="Fresh Caribbean business",
        origins_json=json.dumps(["CPH"]),
        destinations_json=json.dumps([]),
        regions_json=json.dumps(["Caribbean"]),
        start_date=date(2027, 1, 1),
        end_date=date(2027, 3, 31),
        cabin="business",
        min_seats=2,
        max_points=180000,
        freshness_requirement="Fresh",
        active=True,
    )
    result = AvailabilityResult(
        origin="CPH",
        destination="CUR",
        departure_date=date(2027, 2, 12),
        cabin="business",
        seats=2,
        points=210000,
        source="MockProvider",
        freshness="Stale",
        confidence="High",
        checked_at=datetime.now(timezone.utc),
    )

    assert not availability_matches_alert(alert, result)
