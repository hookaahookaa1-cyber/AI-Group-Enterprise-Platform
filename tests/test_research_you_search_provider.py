from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json

import pytest

from group_operating_systems.research.you_search_provider import (
    YOU_MAX_ESTIMATED_COST_PER_CALL, YOU_PROVIDER_ID, YOU_PROVIDER_VERSION,
    YOU_SERVICE_ID, YouHTTPResponse, YouProviderNotEnabled,
    YouSearchOutcomeUnknown, YouSearchProviderAdapter,
    YouSearchUsageEvidenceVerifier, you_web_search_usage_profile,
)
from group_operating_systems.research.search_disclosure import search_request_payload_sha256
from group_operating_systems.research.search_provider import SearchQuery, SearchRequest


NOW = datetime(2026, 12, 27, tzinfo=timezone.utc)


class FakeHTTP:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, *, url, headers, body, timeout):
        self.calls.append((url, headers, body, timeout))
        return self.responses.pop(0)


def request(count=2):
    return SearchRequest(
        request_id="REQ-YOU-1", request_version=1, plan_digest="plan-you-1",
        queries=tuple(SearchQuery(
            query_id=f"q-{i}", query_text=f"fresh apple packhouses Poland {i}",
            language="pl", country_code="PL", country_role="production",
            country_name="Poland", source_category="producer_packer_exporter",
            max_results=5,
        ) for i in range(1, count + 1)), total_result_limit=50,
    )


def response(search_uuid, *, status=200, cost="0.005"):
    payload = {"metadata": {"search_uuid": search_uuid}, "results": {"web": [{
        "url": f"https://supplier-{search_uuid}.example/",
        "title": f"Apple packhouse {search_uuid}",
        "description": "Producer and exporter of fresh apples in Poland.",
        "snippets": ["Public company information."],
    }]}}
    headers = (("content-type", "application/json"),)
    if status == 200:
        headers += (("X-YDC-Usage", json.dumps({
            "v": 1, "usage": [{"sku": "web_search", "count": 1}],
            "estimated_cost_usd": cost, "pricing": "plan",
        })),)
    else:
        payload = {"detail": "rate limit" if status == 429 else "credits exhausted"}
    return YouHTTPResponse(status, headers, json.dumps(payload, separators=(",", ":")).encode(), True)


def adapter(http, *, enabled=True, calls=None):
    calls = calls if calls is not None else []
    return YouSearchProviderAdapter(
        api_key_provider=lambda: calls.append("read-key") or "test-you-key",
        http_client=http, enabled=enabled, clock=lambda: NOW,
        monotonic=iter(range(100)).__next__, sleeper=lambda delay: None,
    )


def verify(invocation, supplied):
    return YouSearchUsageEvidenceVerifier().verify(
        invocation.usage_evidence, provider_id=YOU_PROVIDER_ID,
        provider_version=YOU_PROVIDER_VERSION, service_id=YOU_SERVICE_ID,
        attempt_id="attempt-you-1", request_id=supplied.request_id,
        plan_digest=supplied.plan_digest, search_request=supplied,
        search_response=invocation.response,
        payload_sha256=search_request_payload_sha256(supplied),
    )


def test_you_adapter_is_disabled_by_default_without_secret_or_network_access():
    key_calls, http = [], FakeHTTP([])
    item = adapter(http, enabled=False, calls=key_calls)
    with pytest.raises(YouProviderNotEnabled):
        item.search_with_usage(request(1), attempt_id="attempt-you-1")
    assert key_calls == [] and http.calls == []


def test_you_snippet_search_maps_localized_query_and_provider_estimate():
    supplied = request(2)
    http = FakeHTTP([response("you-1"), response("you-2")])
    invocation = adapter(http).search_with_usage(supplied, attempt_id="attempt-you-1")
    assert invocation.response.provider_id == YOU_PROVIDER_ID
    assert invocation.response.attempted_query_ids == ("q-1", "q-2")
    assert invocation.response.completed_query_ids == ("q-1", "q-2")
    assert invocation.response.usage_units == 2
    assert len(invocation.response.results) == 2
    assert all(call[1]["X-API-Key"] == "test-you-key" for call in http.calls)
    for _, _, body, _ in http.calls:
        sent = json.loads(body)
        assert sent["query"].startswith("fresh apple")
        assert sent["country"] == "PL" and sent["language"] == "pl"
        assert "extraction" not in sent and "knowledge" not in sent
    receipt = verify(invocation, supplied)
    assert receipt.units == 2 and receipt.actual_cost == Decimal("0.010")
    assert receipt.cost_basis == "PROVIDER_ESTIMATE"
    assert receipt.provider_receipt_ref.startswith("you-provider-estimate:sha256:")


def test_you_rate_limit_is_a_definitive_partial_outcome_for_governed_fallback():
    supplied = request(2)
    invocation = adapter(FakeHTTP([response("you-1"), response("unused", status=429)])).search_with_usage(
        supplied, attempt_id="attempt-you-1",
    )
    assert invocation.response.completed_query_ids == ("q-1",)
    assert invocation.response.failures[0].category == "provider_rate_limited"
    assert invocation.response.partial is True
    assert verify(invocation, supplied).units == 1


def test_you_server_error_has_unknown_accounting_outcome():
    with pytest.raises(YouSearchOutcomeUnknown):
        adapter(FakeHTTP([response("unused", status=500)])).search_with_usage(
            request(1), attempt_id="attempt-you-1",
        )


def test_you_usage_verifier_rejects_changed_query_and_estimate_over_ceiling():
    supplied = request(1)
    invocation = adapter(FakeHTTP([response("you-1")])).search_with_usage(supplied, attempt_id="attempt-you-1")
    record = invocation.usage_evidence.responses[0]
    changed = record.request_body.replace(b"fresh apple", b"private deal")
    tampered = replace(record, request_body=changed, request_body_sha256=sha256(changed).hexdigest())
    with pytest.raises(ValueError, match="approved SearchQuery projection"):
        verify(replace(invocation, usage_evidence=replace(invocation.usage_evidence, responses=(tampered,))), supplied)

    expensive = response("you-1", cost="0.02")
    bad = adapter(FakeHTTP([expensive])).search_with_usage(supplied, attempt_id="attempt-you-1")
    with pytest.raises(ValueError, match="ceiling"):
        verify(bad, supplied)


def test_you_usage_profile_reserves_bounded_estimate():
    profile = you_web_search_usage_profile(policy_id="YOU-FREE-STARTER")
    assert profile.reservation_for(2) == (2, Decimal("0.010"))
    assert profile.reservation_for(100) == (25, Decimal("0.125"))
    assert profile.reserved_cost_per_query == YOU_MAX_ESTIMATED_COST_PER_CALL
