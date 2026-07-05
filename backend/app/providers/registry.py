from app.providers.future import FutureEuroBonusProvider, FutureSeatsAeroProvider
from app.providers.manual import ManualImportProvider
from app.providers.mock import MockProvider


def get_providers() -> list:
    return [
        MockProvider(),
        ManualImportProvider(),
        FutureSeatsAeroProvider(),
        FutureEuroBonusProvider(),
    ]


def get_provider_statuses() -> list[dict]:
    return [provider.status() for provider in get_providers()]
