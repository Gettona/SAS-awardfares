from datetime import datetime, timedelta, timezone


FRESHNESS_ORDER = {
    "Live": 0,
    "Fresh": 1,
    "Recent": 2,
    "Stale": 3,
    "Very stale": 4,
    "Estimated": 5,
}


def ensure_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def freshness_for(
    checked_at: datetime,
    source: str | None = None,
    confidence: str | None = None,
    now: datetime | None = None,
) -> str:
    if (confidence or "").lower() == "estimated" or "estimated" in (source or "").lower():
        return "Estimated"

    now = now or datetime.now(timezone.utc)
    delta = now - ensure_aware(checked_at)
    if delta <= timedelta(minutes=5):
        return "Live"
    if delta <= timedelta(hours=2):
        return "Fresh"
    if delta <= timedelta(hours=24):
        return "Recent"
    if delta <= timedelta(days=7):
        return "Stale"
    return "Very stale"


def meets_freshness_requirement(actual: str, required: str) -> bool:
    return FRESHNESS_ORDER.get(actual, 99) <= FRESHNESS_ORDER.get(required, 99)
