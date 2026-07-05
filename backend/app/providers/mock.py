from datetime import date, datetime, timedelta, timezone

from app.providers.base import AwardAvailabilityProvider, ProviderAvailability


def leg(origin: str, destination: str, airline: str, flight_number: str, cabin: str) -> dict:
    return {
        "origin": origin,
        "destination": destination,
        "airline": airline,
        "flight_number": flight_number,
        "cabin": cabin,
    }


class MockProvider(AwardAvailabilityProvider):
    name = "MockProvider"

    def check_availability(self, routes: list[dict] | None = None) -> list[ProviderAvailability]:
        now = datetime.now(timezone.utc)
        return [
            ProviderAvailability(
                origin="CPH",
                destination="CUR",
                departure_date=date(2027, 2, 12),
                return_date=date(2027, 2, 26),
                cabin="business",
                seats=2,
                points=176000,
                taxes=1280,
                airline="KLM",
                flight_numbers=["KL1270", "KL735"],
                segments=[
                    leg("CPH", "AMS", "KLM", "KL1270", "business"),
                    leg("AMS", "CUR", "KLM", "KL735", "business"),
                ],
                source=self.name,
                checked_at=now - timedelta(minutes=18),
                confidence="High",
                raw_provider={"mock_id": "mock-cph-ams-cur-biz-2"},
            ),
            ProviderAvailability(
                origin="ARN",
                destination="AUA",
                departure_date=date(2027, 2, 18),
                return_date=date(2027, 3, 3),
                cabin="premium",
                seats=2,
                points=118000,
                taxes=1150,
                airline="KLM",
                flight_numbers=["KL1216", "KL765"],
                segments=[
                    leg("ARN", "AMS", "KLM", "KL1216", "premium"),
                    leg("AMS", "AUA", "KLM", "KL765", "premium"),
                ],
                source=self.name,
                checked_at=now - timedelta(hours=3),
                confidence="Medium",
                raw_provider={"mock_id": "mock-arn-ams-aua-prem-2"},
            ),
            ProviderAvailability(
                origin="CPH",
                destination="ZNZ",
                departure_date=date(2027, 3, 6),
                return_date=date(2027, 3, 19),
                cabin="economy",
                seats=4,
                points=78000,
                taxes=990,
                airline="KLM",
                flight_numbers=["KL1274", "KL515"],
                segments=[
                    leg("CPH", "AMS", "KLM", "KL1274", "economy"),
                    leg("AMS", "ZNZ", "KLM", "KL515", "economy"),
                ],
                source=self.name,
                checked_at=now - timedelta(minutes=2),
                confidence="High",
                raw_provider={"mock_id": "mock-cph-ams-znz-eco-4"},
            ),
            ProviderAvailability(
                origin="CPH",
                destination="BKK",
                departure_date=date(2027, 1, 21),
                return_date=date(2027, 2, 4),
                cabin="business",
                seats=1,
                points=190000,
                taxes=1425,
                airline="SAS",
                flight_numbers=["SK973"],
                segments=[leg("CPH", "BKK", "SAS", "SK973", "business")],
                source=self.name,
                checked_at=now - timedelta(hours=26),
                confidence="Medium",
                raw_provider={"mock_id": "mock-cph-bkk-biz-1"},
            ),
            ProviderAvailability(
                origin="OSL",
                destination="PUJ",
                departure_date=date(2027, 2, 26),
                return_date=date(2027, 3, 8),
                cabin="business",
                seats=2,
                points=181000,
                taxes=1360,
                airline="Air France",
                flight_numbers=["AF1775", "AF968"],
                segments=[
                    leg("OSL", "CDG", "Air France", "AF1775", "business"),
                    leg("CDG", "PUJ", "Air France", "AF968", "business"),
                ],
                source=self.name,
                checked_at=now - timedelta(hours=20),
                confidence="High",
                raw_provider={"mock_id": "mock-osl-cdg-puj-biz-2"},
            ),
            ProviderAvailability(
                origin="CPH",
                destination="MRU",
                departure_date=date(2027, 3, 15),
                return_date=date(2027, 3, 30),
                cabin="business",
                seats=2,
                points=205000,
                taxes=1680,
                airline="Air France",
                flight_numbers=["AF1351", "AF470"],
                segments=[
                    leg("CPH", "CDG", "Air France", "AF1351", "business"),
                    leg("CDG", "MRU", "Air France", "AF470", "premium"),
                ],
                source="MockProvider estimated cache",
                checked_at=now - timedelta(days=9),
                confidence="Estimated",
                mixed_cabin=True,
                raw_provider={"mock_id": "mock-cph-cdg-mru-estimated"},
            ),
        ]
