"""Execute a planned TIA country desk search through a Group adapter.

This composition executes provider search only. It does not retrieve target
pages, persist evidence, contact suppliers, qualify counterparties, or activate
a provider. Runtime composition may resolve an explicitly enabled adapter
from the Group-owned Research search registry; registry resolution does not
supply credentials or replace provider usage accounting and audit.
"""
from __future__ import annotations

from dataclasses import dataclass

from group_operating_systems.research.search_provider import SearchProviderAdapter
from tia.discovery.country_intelligence import CountryIntelligenceQueryHandoff
from tia.discovery.search_request import build_group_search_request
from tia.discovery.search_results import (
    CountryDeskSearchResult, project_country_desk_search_response,
)


@dataclass(frozen=True, slots=True)
class CountryDeskSearchCoverage:
    planned_query_count: int
    attempted_query_count: int
    successful_query_count: int
    failed_query_count: int
    completed_without_results_count: int
    incomplete_query_count: int
    not_started_query_count: int
    lead_count: int
    attempted_query_ids: tuple[str, ...]
    successful_query_ids: tuple[str, ...]
    failed_query_ids: tuple[str, ...]
    incomplete_query_ids: tuple[str, ...]
    not_started_query_ids: tuple[str, ...]
    partial: bool


@dataclass(frozen=True, slots=True)
class CountryDeskSearchExecution:
    search_result: CountryDeskSearchResult
    coverage: CountryDeskSearchCoverage


def execute_country_desk_search(
    handoff: CountryIntelligenceQueryHandoff,
    *,
    provider: SearchProviderAdapter,
    per_query_result_limit: int = 10,
    total_result_limit: int = 100,
) -> CountryDeskSearchExecution:
    """Run all planned queries and preserve provider partial successes/failures.

    Provider exceptions are deliberately propagated to the caller rather than
    converted into fabricated per-query outcomes. A returned SearchResponse
    is validated against the exact request before any leads are projected.
    """
    if not isinstance(handoff, CountryIntelligenceQueryHandoff):
        raise TypeError("handoff must be a CountryIntelligenceQueryHandoff")
    if (
        not callable(getattr(provider, "search", None))
        or not isinstance(getattr(provider, "provider_id", None), str)
        or not isinstance(getattr(provider, "provider_version", None), str)
    ):
        raise TypeError("provider must implement the Group SearchProviderAdapter contract")

    request = build_group_search_request(
        handoff.query_plan,
        per_query_result_limit=per_query_result_limit,
        total_result_limit=total_result_limit,
    )
    response = provider.search(request)
    projected = project_country_desk_search_response(request, response)
    if projected.provider_id != provider.provider_id or projected.provider_version != provider.provider_version:
        raise ValueError("search response provider identity does not match the invoked adapter")

    failed_query_ids = tuple(failure.query_id for failure in projected.failures)
    failed_set = set(failed_query_ids)
    completed_query_ids = projected.completed_query_ids
    completed_set = set(completed_query_ids)
    incomplete_query_ids = projected.incomplete_query_ids
    not_started_query_ids = projected.not_started_query_ids
    result_query_ids = {lead.query_id for lead in projected.leads}
    planned_query_ids = tuple(query.query_id for query in request.queries)
    coverage = CountryDeskSearchCoverage(
        planned_query_count=len(planned_query_ids),
        attempted_query_count=len(projected.attempted_query_ids),
        successful_query_count=len(completed_set),
        failed_query_count=len(failed_set),
        completed_without_results_count=len(completed_set - result_query_ids),
        incomplete_query_count=len(incomplete_query_ids),
        not_started_query_count=len(not_started_query_ids),
        lead_count=len(projected.leads),
        attempted_query_ids=projected.attempted_query_ids,
        successful_query_ids=completed_query_ids,
        failed_query_ids=failed_query_ids,
        incomplete_query_ids=incomplete_query_ids,
        not_started_query_ids=not_started_query_ids,
        partial=projected.partial,
    )
    return CountryDeskSearchExecution(search_result=projected, coverage=coverage)
