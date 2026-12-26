"""Conformance tests for the provider-neutral research search contract."""
from datetime import datetime, timezone

import pytest

from group_operating_systems.research.search_provider import (
    SearchLead,
    SearchProviderFailure,
    SearchRequest,
    SearchResponse,
    SearchQuery,
    validate_search_response,
)


def _request():
    return SearchRequest(
        request_id="trade-001",
        request_version=2,
        plan_digest="sha256:plan",
        queries=(
            SearchQuery("pl-registry", "jabłka eksporter Polska", "pl", "PL", "origin", "business_registry", 3),
            SearchQuery("en-export", "Polish apple exporter", "en", "PL", "origin", "official_export_portal", 2),
        ),
        total_result_limit=4,
    )


def _lead(query_id, rank=1):
    return SearchLead(
        query_id=query_id,
        rank=rank,
        url="https://example.org/exporters",
        title="Exporter directory",
        snippet="Public search result; not supplier verification.",
        observed_at="2026-12-26T12:00:00Z",
    )


def test_request_is_immutable_and_rejects_duplicate_query_ids():
    request = _request()
    assert request.queries[0].language == "pl"
    with pytest.raises(ValueError, match="unique"):
        SearchRequest("r", 1, "d", (request.queries[0], request.queries[0]))


@pytest.mark.parametrize("url", [
    "http://example.org", "https://user:pass@example.org", "https://example.org:444/x",
    "https://example.org/a\nheader",
])
def test_search_lead_rejects_unsafe_urls(url):
    with pytest.raises(ValueError):
        SearchLead("q", 1, url, "title", "snippet", "2026-12-26T12:00:00Z")


def test_exploratory_search_query_preserves_unresolved_country_and_language_provenance():
    query = SearchQuery(
        query_id="raw-egypt-registry",
        query_text="industrial water pumps Egypt business registry",
        language=None,
        country_code=None,
        country_role=None,
        source_category="business_registry",
        country_text="Egypt",
        country_evidence_state="USER_PROVIDED",
        language_evidence_state="UNKNOWN",
        query_disposition="USER_SUPPLIED_EXPLORATORY",
        reason_codes=("COUNTRY_IDENTITY_UNRESOLVED", "ROLE_AMBIGUOUS", "LANGUAGE_UNRESOLVED"),
    )
    request = SearchRequest(
        request_id="trade-raw-001",
        request_version=1,
        plan_digest="sha256:exploratory",
        queries=(query,),
    )
    assert request.queries[0].country_code is None
    assert request.queries[0].country_text == "Egypt"
    assert request.queries[0].language is None
    assert "ROLE_AMBIGUOUS" in request.queries[0].reason_codes


def test_search_results_are_always_leads_not_verified_suppliers():
    assert _lead("pl-registry").evidence_status == "lead_only"


def test_response_must_bind_exact_request_and_obey_per_query_and_total_limits():
    request = _request()
    response = SearchResponse(
        provider_id="test-provider",
        provider_version="1",
        request_id=request.request_id,
        request_version=request.request_version,
        plan_digest=request.plan_digest,
        completed_at="2026-12-26T12:01:00Z",
        results=(_lead("pl-registry", 1), _lead("pl-registry", 2), _lead("en-export", 1)),
        attempted_query_ids=("pl-registry", "en-export"),
        completed_query_ids=("pl-registry", "en-export"),
    )
    validate_search_response(request, response)
    too_many = SearchResponse(
        provider_id="test-provider", provider_version="1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, completed_at="2026-12-26T12:01:00Z",
        results=tuple(_lead("pl-registry", rank) for rank in range(1, 5)),
        attempted_query_ids=("pl-registry",),
        completed_query_ids=("pl-registry",),
    )
    with pytest.raises(ValueError, match="per-query"):
        validate_search_response(request, too_many)


def test_response_rejects_foreign_request_and_unplanned_query():
    request = _request()
    response = SearchResponse(
        provider_id="test-provider", provider_version="1",
        request_id="other", request_version=2, plan_digest="sha256:plan",
        completed_at="2026-12-26T12:01:00Z", results=(_lead("unknown"),),
        attempted_query_ids=("unknown",), completed_query_ids=("unknown",),
    )
    with pytest.raises(ValueError, match="does not bind"):
        validate_search_response(request, response)


def test_partial_response_requires_failures_and_failures_bind_planned_queries():
    request = _request()
    failure = SearchProviderFailure("pl-registry", "rate_limited", True)
    response = SearchResponse(
        provider_id="test-provider", provider_version="1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, completed_at="2026-12-26T12:01:00Z",
        results=(_lead("en-export"),), failures=(failure,),
        attempted_query_ids=("pl-registry", "en-export"),
        completed_query_ids=("en-export",), partial=True,
    )
    validate_search_response(request, response)



def test_response_distinguishes_not_started_and_incomplete_queries():
    request = _request()
    response = SearchResponse(
        provider_id="test-provider", provider_version="1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, completed_at="2026-12-26T12:01:00Z",
        results=(_lead("pl-registry"),),
        attempted_query_ids=("pl-registry",),
        completed_query_ids=("pl-registry",),
        partial=True,
    )
    validate_search_response(request, response)


def test_response_rejects_status_overlap_and_results_for_unattempted_query():
    request = _request()
    overlap = SearchResponse(
        provider_id="test-provider", provider_version="1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, completed_at="2026-12-26T12:01:00Z",
        results=(_lead("pl-registry"),),
        attempted_query_ids=("pl-registry",),
        completed_query_ids=("pl-registry",),
        incomplete_query_ids=("pl-registry",),
        partial=True,
    )
    with pytest.raises(ValueError, match="exactly one terminal"):
        validate_search_response(request, overlap)

    unattempted_result = SearchResponse(
        provider_id="test-provider", provider_version="1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, completed_at="2026-12-26T12:01:00Z",
        results=(_lead("en-export"),),
        attempted_query_ids=("pl-registry",),
        completed_query_ids=("pl-registry",),
        partial=True,
    )
    with pytest.raises(ValueError, match="not attempted"):
        validate_search_response(request, unattempted_result)


def test_response_rejects_incomplete_or_failed_status_without_partial_flag():
    request = _request()
    response = SearchResponse(
        provider_id="test-provider", provider_version="1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, completed_at="2026-12-26T12:01:00Z",
        results=(_lead("pl-registry"),),
        attempted_query_ids=("pl-registry", "en-export"),
        completed_query_ids=("pl-registry",),
        incomplete_query_ids=("en-export",),
        partial=False,
    )
    with pytest.raises(ValueError, match="must be marked partial"):
        validate_search_response(request, response)
