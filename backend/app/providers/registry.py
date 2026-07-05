from app.providers.future import FutureEuroBonusProvider, FutureSeatsAeroProvider
from app.providers.flyingblue_browser import FlyingBlueBrowserProvider
from app.providers.manual import ManualImportProvider
from app.providers.mock import MockProvider


def get_providers() -> list:
    return [
        MockProvider(),
        ManualImportProvider(),
        FlyingBlueBrowserProvider(),
        FutureSeatsAeroProvider(),
        FutureEuroBonusProvider(),
    ]


def get_provider_statuses() -> list[dict]:
    return [provider.status() for provider in get_providers()]
