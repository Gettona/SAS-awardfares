from datetime import date, datetime, timezone

from app.api.routes import result_to_dict
from app.models import AvailabilityResult
from app.providers.base import eurobonus_status_for_source, normalize_provider_result
from app.providers.mock import MockProvider


def test_mock_provider_normalizes_source_freshness_confidence_and_segments():
    provider_result = MockProvider().check_availability()[0]
    normalized = normalize_provider_result(provider_result)

    assert normalized.origin == "CPH"
    assert normalized.destination == "CUR"
    assert normalized.source == "MockProvider"
    assert normalized.freshness in {"Live", "Fresh", "Recent", "Stale", "Very stale", "Estimated"}
    assert normalized.confidence == "High"
    assert normalized.eurobonus_status == "unknown"
    assert "AMS" in normalized.segments_json


def test_eurobonus_status_source_mapping_keeps_partner_signals_unconfirmed():
    assert eurobonus_status_for_source("SAS EuroBonus Browser") == "confirmed"
    assert eurobonus_status_for_source("Flying Blue Browser") == "partner_signal_only"
    assert eurobonus_status_for_source("KLM award search") == "partner_signal_only"
    assert eurobonus_status_for_source("SkyTeam partner cache") == "likely"
    assert eurobonus_status_for_source("Unknown import") == "unknown"


def test_result_dict_reminds_unless_eurobonus_status_is_confirmed():
    result = AvailabilityResult(
        origin="CPH",
        destination="CUR",
        departure_date=date(2027, 2, 12),
        cabin="business",
        seats=2,
        source="Flying Blue Browser",
        freshness="Estimated",
        confidence="estimated",
        eurobonus_status="partner_signal_only",
        checked_at=datetime.now(timezone.utc),
    )

    assert result_to_dict(result)["confirm_on_sas_reminder"]

    result.eurobonus_status = "confirmed"

    assert result_to_dict(result)["confirm_on_sas_reminder"] is None
