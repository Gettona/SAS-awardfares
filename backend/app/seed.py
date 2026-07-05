import json
from datetime import date

from sqlmodel import Session, select

from app.domain.catalog import AIRPORTS, DESTINATIONS
from app.models import Airport, Alert, Destination, Route, SearchRequest, UserSettings
from app.providers.mock import MockProvider
from app.services.availability import save_provider_availabilities
from app.services.route_expander import expand_routes


def seed_static_data(session: Session) -> None:
    if not session.exec(select(Airport)).first():
        for airport in AIRPORTS:
            session.add(Airport(**airport.__dict__))

    if not session.exec(select(Destination)).first():
        for destination in DESTINATIONS:
            session.add(Destination(**destination.__dict__))

    if not session.exec(select(Route)).first():
        for route in expand_routes(["CPH", "ARN", "OSL"], regions=["Caribbean", "Africa / Indian Ocean", "Asia"]):
            session.add(
                Route(
                    origin=route["origin"],
                    destination=route["destination"],
                    via_airport=route["via_airport"],
                    route_type=route["route_type"],
                )
            )

    if not session.exec(select(SearchRequest)).first():
        session.add(
            SearchRequest(
                name="First test: CPH to Curacao business",
                origins_json=json.dumps(["CPH"]),
                destinations_json=json.dumps(["CUR"]),
                regions_json=json.dumps([]),
                start_date=date(2027, 2, 12),
                end_date=date(2027, 2, 14),
                cabin="business",
                passengers=2,
                min_seats=2,
                max_points=None,
                trip_type="return",
            )
        )
        session.add(
            SearchRequest(
                name="2 business seats to Curacao or Aruba in Jan-Mar 2027",
                origins_json=json.dumps(["CPH", "ARN", "OSL"]),
                destinations_json=json.dumps(["CUR", "AUA"]),
                regions_json=json.dumps([]),
                start_date=date(2027, 1, 1),
                end_date=date(2027, 3, 31),
                cabin="business",
                passengers=2,
                min_seats=2,
                max_points=180000,
                trip_type="return",
            )
        )
        session.add(
            SearchRequest(
                name="Premium or business to Thailand during winter",
                origins_json=json.dumps(["CPH", "ARN", "OSL"]),
                destinations_json=json.dumps(["BKK", "HKT", "KBV"]),
                regions_json=json.dumps(["Asia"]),
                start_date=date(2027, 1, 1),
                end_date=date(2027, 3, 31),
                cabin="business",
                passengers=2,
                min_seats=1,
                max_points=None,
                trip_type="return",
            )
        )
        session.add(
            SearchRequest(
                name="2 business seats to Zanzibar in February",
                origins_json=json.dumps(["CPH", "ARN", "OSL"]),
                destinations_json=json.dumps(["ZNZ"]),
                regions_json=json.dumps([]),
                start_date=date(2027, 2, 1),
                end_date=date(2027, 2, 28),
                cabin="business",
                passengers=2,
                min_seats=2,
                max_points=180000,
                trip_type="return",
            )
        )
        session.add(
            SearchRequest(
                name="Any tropical destination under 180,000 EuroBonus points",
                origins_json=json.dumps(["CPH", "ARN", "OSL"]),
                destinations_json=json.dumps([]),
                regions_json=json.dumps(["Caribbean", "Africa / Indian Ocean", "Asia"]),
                start_date=date(2027, 1, 1),
                end_date=date(2027, 3, 31),
                cabin="business",
                passengers=2,
                min_seats=1,
                max_points=180000,
                trip_type="return",
            )
        )

    if not session.exec(select(Alert)).first():
        session.add(
            Alert(
                name="Business seats to Caribbean under 180k",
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
        )

    if not session.get(UserSettings, 1):
        session.add(UserSettings(id=1))

    session.commit()

    from app.models import AvailabilityResult

    if not session.exec(select(AvailabilityResult)).first():
        save_provider_availabilities(session, MockProvider().check_availability())
