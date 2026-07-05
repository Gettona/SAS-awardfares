from app.providers.base import AwardAvailabilityProvider, ProviderAvailability


class FutureSeatsAeroProvider(AwardAvailabilityProvider):
    name = "FutureSeatsAeroProvider"

    def check_availability(self, routes: list[dict] | None = None) -> list[ProviderAvailability]:
        # TODO: Add a real provider adapter here only if you have lawful API access.
        # Do not scrape airlines, bypass CAPTCHAs, call SAS directly, or store airline credentials.
        return []

    def status(self) -> dict:
        return {
            "provider_name": self.name,
            "status": "not_configured",
            "mode": "stub",
        }


class FutureEuroBonusProvider(AwardAvailabilityProvider):
    name = "FutureEuroBonusProvider"

    def check_availability(self, routes: list[dict] | None = None) -> list[ProviderAvailability]:
        # TODO: Keep this as an integration boundary. No SAS calls are implemented in this MVP.
        return []

    def status(self) -> dict:
        return {
            "provider_name": self.name,
            "status": "not_configured",
            "mode": "stub",
        }
