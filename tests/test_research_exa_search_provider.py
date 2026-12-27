from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json

import pytest

from group_operating_systems.research.exa_search_provider import (
    EXA_LITE_MAX_COST_PER_REQUEST,
    EXA_PROVIDER_ID,
    EXA_PROVIDER_VERSION,
    EXA_SERVICE_ID,
    ExaHTTPResponse,
    ExaProviderNotEnabled,
    ExaSearchOutcomeUnknown,
    ExaSearchProviderAdapter,
    ExaSearchUsageEvidenceVerifier,
    exa_lite_search_usage_profile,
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


def make_request(count=2):
    return SearchRequest(
        request_id="REQ-EXA-1",
        request_version=3,
        plan_digest="plan-exa-1",
        queries=tuple(
            SearchQuery(
                query_id=f"q-{i}",
                query_text=f"fresh apple packhouses Poland producer {i}",
                language="pl",
                country_code="PL",
                country_role="production",
                country_name="Poland",
                source_category="producer_packer_exporter",
                max_results=5,
            )
            for i in range(1, count + 1)
        ),
        total_result_limit=50,
    )


def response(request_id, *, status=200, cost="0.004", results=None):
    payload = {"requestId": request_id}
    if status == 200:
        payload["costDollars"] = {"total": float(cost)}
        payload["results"] = results if results is not None else [{
            "id": f"https://exa.example/result/{request_id}",
            "url": f"https://supplier-{request_id}.example/",
            "title": f"Apple packhouse {request_id}",
            "highlights": ["Producer and exporter of fresh apples in Poland."],
        }]
    else:
        payload["error"] = "credits exhausted" if status == 402 else "request rejected"
        payload["tag"] = "PAYMENT_REQUIRED" if status == 402 else "REQUEST_REJECTED"
    return ExaHTTPResponse(
        status_code=status,
        headers=(("content-type", "application/json"),),
        body=json.dumps(payload, separators=(",", ":")).encode(),
        tls_verified=True,
    )


def make_adapter(http, *, enabled=True, key_calls=None):
    calls = key_calls if key_calls is not None else []
    return ExaSearchProviderAdapter(
        api_key_provider=lambda: calls.append("read-secret") or "test-exa-key",
        http_client=http,
        enabled=enabled,
        clock=lambda: NOW,
        monotonic=iter(range(100)).__next__,
        sleeper=lambda delay: None,
    )


def verify(invocation, request):
    return ExaSearchUsageEvidenceVerifier().verify(
        invocation.usage_evidence,
        provider_id=EXA_PROVIDER_ID,
        provider_version=EXA_PROVIDER_VERSION,
        service_id=EXA_SERVICE_ID,
        attempt_id="attempt-exa-1",
        request_id=request.request_id,
        plan_digest=request.plan_digest,
        search_request=request,
        search_response=invocation.response,
        payload_sha256=search_request_payload_sha256(request),
    )


def test_exa_adapter_is_disabled_by_default_and_does_not_read_secret_or_call_network():
    key_calls = []
    http = FakeHTTP([])
    adapter = ExaSearchProviderAdapter(
        api_key_provider=lambda: key_calls.append("read-secret") or "test-exa-key",
        http_client=http,
    )
    with pytest.raises(ExaProviderNotEnabled):
        adapter.search_with_usage(make_request(1), attempt_id="attempt-exa-1")
    assert key_calls == []
    assert http.calls == []


def test_exa_lite_maps_public_search_leads_and_verifies_provider_cost_receipt():
    request = make_request(2)
    http = FakeHTTP([response("exa-req-1"), response("exa-req-2")])
    adapter = make_adapter(http)
    invocation = adapter.search_with_usage(request, attempt_id="attempt-exa-1")

    assert invocation.response.provider_id == EXA_PROVIDER_ID
    assert invocation.response.provider_version == EXA_PROVIDER_VERSION
    assert invocation.response.attempted_query_ids == ("q-1", "q-2")
    assert invocation.response.completed_query_ids == ("q-1", "q-2")
    assert invocation.response.usage_units == 2
    assert len(invocation.response.results) == 2
    assert invocation.response.results[0].evidence_status == "lead_only"
    assert invocation.response.results[0].snippet.startswith("Producer and exporter")
    assert all(call[1]["Authorization"] == "Bearer test-exa-key" for call in http.calls)
    for _, _, body, _ in http.calls:
        payload = json.loads(body)
        assert payload["type"] == "lite"
        assert payload["numResults"] == 5
        assert payload["contents"] == {"highlights": True}
        assert payload["userLocation"] == "PL"
        assert "maxAgeHours" not in payload

    receipt = verify(invocation, request)
    assert receipt.units == 2
    assert receipt.actual_cost == Decimal("0.008")
    assert receipt.currency == "USD"
    assert receipt.provider_request_id.startswith("exa-batch:")
    assert receipt.provider_receipt_ref.startswith("exa-usage-evidence:sha256:")


def test_exa_credits_exhaustion_preserves_prior_success_and_stops_further_queries():
    request = make_request(3)
    http = FakeHTTP([response("exa-req-1"), response("exa-req-2", status=402)])
    invocation = make_adapter(http).search_with_usage(request, attempt_id="attempt-exa-1")
    assert invocation.response.attempted_query_ids == ("q-1", "q-2")
    assert invocation.response.completed_query_ids == ("q-1",)
    assert [failure.category for failure in invocation.response.failures] == ["provider_credits_exhausted"]
    assert invocation.response.partial is True
    assert invocation.response.usage_units == 1
    assert len(http.calls) == 2
    receipt = verify(invocation, request)
    assert receipt.units == 1
    assert receipt.actual_cost == Decimal("0.004")


def test_exa_server_error_leaves_usage_outcome_unknown_for_reconciliation():
    http = FakeHTTP([response("exa-req-1", status=503)])
    with pytest.raises(ExaSearchOutcomeUnknown):
        make_adapter(http).search_with_usage(make_request(1), attempt_id="attempt-exa-1")


def test_exa_usage_verifier_rejects_outbound_query_drift_and_cost_overrun():
    request = make_request(1)
    invocation = make_adapter(FakeHTTP([response("exa-req-1")])).search_with_usage(
        request, attempt_id="attempt-exa-1",
    )
    record = invocation.usage_evidence.responses[0]
    changed_body = record.request_body.replace(b"fresh apple", b"confidential deal")
    changed_record = replace(
        record, request_body=changed_body,
        request_body_sha256=sha256(changed_body).hexdigest(),
    )
    changed_evidence = replace(invocation.usage_evidence, responses=(changed_record,))
    with pytest.raises(ValueError, match="approved SearchQuery projection"):
        verify(replace(invocation, usage_evidence=changed_evidence), request)

    tampered_lead = replace(invocation.response.results[0], title="Fabricated exporter")
    tampered_response = replace(invocation.response, results=(tampered_lead,))
    with pytest.raises(ValueError, match="SearchLead fields differ"):
        verify(replace(invocation, response=tampered_response), request)

    expensive_body = json.dumps({
        "requestId": "exa-req-1",
        "costDollars": {"total": 0.01},
        "results": [],
    }, separators=(",", ":")).encode()
    expensive_record = replace(
        record, response_body=expensive_body,
        response_body_sha256=sha256(expensive_body).hexdigest(),
    )
    expensive_evidence = replace(invocation.usage_evidence, responses=(expensive_record,))
    with pytest.raises(ValueError, match="cost exceeds"):
        verify(replace(invocation, usage_evidence=expensive_evidence), request)


def test_exa_usage_verifier_rejects_unverified_tls_and_payload_identity_mismatch():
    request = make_request(1)
    invocation = make_adapter(FakeHTTP([response("exa-req-1")])).search_with_usage(
        request, attempt_id="attempt-exa-1",
    )
    record = invocation.usage_evidence.responses[0]
    no_tls = replace(record, tls_verified=False)
    evidence = replace(invocation.usage_evidence, responses=(no_tls,))
    with pytest.raises(ValueError, match="TLS"):
        verify(replace(invocation, usage_evidence=evidence), request)

    with pytest.raises(ValueError, match="exact governed SearchRequest"):
        ExaSearchUsageEvidenceVerifier().verify(
            invocation.usage_evidence,
            provider_id=EXA_PROVIDER_ID,
            provider_version=EXA_PROVIDER_VERSION,
            service_id=EXA_SERVICE_ID,
            attempt_id="attempt-exa-1",
            request_id=request.request_id,
            plan_digest=request.plan_digest,
            search_request=request,
            search_response=invocation.response,
            payload_sha256="0" * 64,
        )


def test_exa_lite_profile_scales_and_caps_reservations_to_adapter_frontier():
    profile = exa_lite_search_usage_profile(policy_id="EXA-FREE-STARTER")
    assert profile.reservation_for(2) == (2, Decimal("0.008"))
    assert profile.reservation_for(100) == (25, Decimal("0.100"))
    assert profile.reserved_cost_per_query == EXA_LITE_MAX_COST_PER_REQUEST

def test_exa_profile_preflight_rejects_disabled_adapter_missing_secret_and_under_reserved_budget():
    profile = exa_lite_search_usage_profile(policy_id="EXA-FREE-STARTER")
    disabled = ExaSearchProviderAdapter(api_key_provider=lambda: "test-key")
    with pytest.raises(ExaProviderNotEnabled):
        disabled.validate_usage_profile(profile, query_count=2)

    enabled = ExaSearchProviderAdapter(
        api_key_provider=lambda: "test-key", http_client=FakeHTTP([]), enabled=True,
    )
    enabled.validate_usage_profile(profile, query_count=2)

    underfunded = replace(profile, reserved_cost_per_query=Decimal("0.003"))
    with pytest.raises(ValueError, match="under-reserves"):
        enabled.validate_usage_profile(underfunded, query_count=2)

    undersized_frontier = replace(profile, max_queries_per_reservation=10)
    with pytest.raises(ValueError, match="under-reserves"):
        enabled.validate_usage_profile(undersized_frontier, query_count=100)

    missing_secret = ExaSearchProviderAdapter(
        api_key_provider=lambda: "", http_client=FakeHTTP([]), enabled=True,
    )
    with pytest.raises(ValueError, match="API key secret"):
        missing_secret.validate_usage_profile(profile, query_count=1)
