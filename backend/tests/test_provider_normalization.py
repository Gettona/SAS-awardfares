from app.providers.base import normalize_provider_result
from app.providers.mock import MockProvider


def test_mock_provider_normalizes_source_freshness_confidence_and_segments():
    provider_result = MockProvider().check_availability()[0]
    normalized = normalize_provider_result(provider_result)

    assert normalized.origin == "CPH"
    assert normalized.destination == "CUR"
    assert normalized.source == "MockProvider"
    assert normalized.freshness in {"Live", "Fresh", "Recent", "Stale", "Very stale", "Estimated"}
    assert normalized.confidence == "High"
    assert "AMS" in normalized.segments_json
