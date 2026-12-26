"""Project Group Research search responses into TIA lead-only records.

Search results remain discovery leads. This projection never creates a
DiscoveryCandidate, verifies supplier identity, or persists evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from group_operating_systems.research.search_provider import (
    SearchRequest, SearchResponse, validate_search_response,
)


@dataclass(frozen=True, slots=True)
class CountryDeskSearchLead:
    lead_id: str
    request_id: str
    request_version: int
    plan_digest: str
    query_id: str
    rank: int
    url: str
    title: str
    snippet: str
    observed_at: str
    language: str | None
    country_code: str | None
    country_role: str | None
    source_category: str
    provider_id: str
    provider_version: str
    country_text: str | None = None
    country_code_hint: str | None = None
    country_role_hint: str | None = None
    country_evidence_state: str = "UNKNOWN"
    language_evidence_state: str = "UNKNOWN"
    query_disposition: str = "CANONICAL"
    reason_codes: tuple[str, ...] = ()
    country_producer: str | None = None
    language_producer: str | None = None
    country_confidence: float | None = None
    language_confidence: float | None = None
    country_source_refs: tuple[str, ...] = ()
    language_source_refs: tuple[str, ...] = ()
    evidence_status: str = "LEAD_ONLY"


@dataclass(frozen=True, slots=True)
class CountryDeskSearchFailure:
    query_id: str
    category: str
    retryable: bool


@dataclass(frozen=True, slots=True)
class CountryDeskSearchResult:
    request_id: str
    request_version: int
    plan_digest: str
    provider_id: str
    provider_version: str
    completed_at: str
    leads: tuple[CountryDeskSearchLead, ...]
    failures: tuple[CountryDeskSearchFailure, ...]
    attempted_query_ids: tuple[str, ...]
    completed_query_ids: tuple[str, ...]
    incomplete_query_ids: tuple[str, ...]
    not_started_query_ids: tuple[str, ...]
    usage_units: int
    partial: bool


def project_country_desk_search_response(
    request: SearchRequest,
    response: SearchResponse,
) -> CountryDeskSearchResult:
    """Validate exact Group response binding and preserve query provenance."""
    validate_search_response(request, response)
    queries = {query.query_id: query for query in request.queries}
    leads: list[CountryDeskSearchLead] = []
    for result in response.results:
        query = queries[result.query_id]
        identity = {
            "request_id": request.request_id,
            "request_version": request.request_version,
            "plan_digest": request.plan_digest,
            "query_id": result.query_id,
            "rank": result.rank,
            "url": result.url,
            "observed_at": result.observed_at,
            "title": result.title,
            "snippet": result.snippet,
            "provider_id": response.provider_id,
            "provider_version": response.provider_version,
        }
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"))
        lead_id = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        leads.append(CountryDeskSearchLead(
            lead_id=lead_id,
            request_id=request.request_id,
            request_version=request.request_version,
            plan_digest=request.plan_digest,
            query_id=result.query_id,
            rank=result.rank,
            url=result.url,
            title=result.title,
            snippet=result.snippet,
            observed_at=result.observed_at,
            language=query.language,
            country_code=query.country_code,
            country_role=query.country_role,
            source_category=query.source_category,
            country_text=query.country_text,
            country_code_hint=query.country_code_hint,
            country_role_hint=query.country_role_hint,
            country_evidence_state=query.country_evidence_state,
            language_evidence_state=query.language_evidence_state,
            query_disposition=query.query_disposition,
            reason_codes=query.reason_codes,
            country_producer=query.country_producer,
            language_producer=query.language_producer,
            country_confidence=query.country_confidence,
            language_confidence=query.language_confidence,
            country_source_refs=query.country_source_refs,
            language_source_refs=query.language_source_refs,
            provider_id=response.provider_id,
            provider_version=response.provider_version,
        ))
    failures = tuple(
        CountryDeskSearchFailure(
            query_id=failure.query_id,
            category=failure.category,
            retryable=failure.retryable,
        )
        for failure in response.failures
    )
    return CountryDeskSearchResult(
        request_id=request.request_id,
        request_version=request.request_version,
        plan_digest=request.plan_digest,
        provider_id=response.provider_id,
        provider_version=response.provider_version,
        completed_at=response.completed_at,
        leads=tuple(leads),
        failures=failures,
        attempted_query_ids=response.attempted_query_ids,
        completed_query_ids=response.completed_query_ids,
        incomplete_query_ids=response.incomplete_query_ids,
        not_started_query_ids=tuple(
            query.query_id for query in request.queries
            if query.query_id not in set(response.attempted_query_ids)
        ),
        usage_units=response.usage_units,
        partial=response.partial,
    )
