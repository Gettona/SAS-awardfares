from app.providers.base import AwardAvailabilityProvider, ProviderAvailability


class ManualImportProvider(AwardAvailabilityProvider):
    name = "ManualImportProvider"

    def check_availability(self, routes: list[dict] | None = None) -> list[ProviderAvailability]:
        # Manual entries are created through the API instead of fetched.
        return []

    def status(self) -> dict:
        return {
            "provider_name": self.name,
            "status": "ready",
            "mode": "user-entered",
        }
