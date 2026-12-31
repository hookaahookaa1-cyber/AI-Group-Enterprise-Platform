"""Execute TIA Country Desk search through Group-owned Research contracts.

The legacy synchronous adapter entrypoint remains for deterministic fixtures.
Actionable Country Desk execution must use the asynchronous governed runtime,
which reserves and settles Business-scoped provider usage before returning.
Neither path retrieves target pages, persists evidence, contacts suppliers,
qualifies counterparties, or activates a provider.
"""
from __future__ import annotations

from dataclasses import dataclass

from ai_group_platform.provider_execution import ProviderUsageReceipt
from group_operating_systems.research.search_provider import SearchProviderAdapter, SearchRequest
from group_operating_systems.research.search_provider_registry import ResearchSearchProviderRegistry
from group_operating_systems.research.search_provider_runtime import GovernedResearchSearchRuntime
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
    usage_receipt: ProviderUsageReceipt | None = None
    usage_reservation_id: str | None = None
    usage_status: str | None = None
    run_id: str | None = None


def _compose_country_desk_execution(
    request, response, *, provider_id: str, provider_version: str,
    usage_receipt: ProviderUsageReceipt | None = None,
    usage_reservation_id: str | None = None,
    usage_status: str | None = None,
) -> CountryDeskSearchExecution:
    projected = project_country_desk_search_response(request, response)
    if projected.provider_id != provider_id or projected.provider_version != provider_version:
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
    return CountryDeskSearchExecution(
        search_result=projected, coverage=coverage,
        usage_receipt=usage_receipt,
        usage_reservation_id=usage_reservation_id,
        usage_status=usage_status,
    )


def execute_country_desk_search(
    handoff: CountryIntelligenceQueryHandoff,
    *,
    provider: SearchProviderAdapter | None = None,
    provider_registry: ResearchSearchProviderRegistry | None = None,
    provider_id: str | None = None,
    provider_version: str | None = None,
    per_query_result_limit: int = 10,
    total_result_limit: int = 100,
) -> CountryDeskSearchExecution:
    """Synchronous compatibility path for deterministic fixtures only.

    Production execution should use execute_country_desk_search_governed().
    Registry resolution still enforces exact version, capability and public
    classification. This compatibility path does not meter usage.
    """
    if not isinstance(handoff, CountryIntelligenceQueryHandoff):
        raise TypeError("handoff must be a CountryIntelligenceQueryHandoff")
    if provider_registry is not None:
        if provider is not None:
            raise ValueError("provide either a direct fixture provider or a Group registry, not both")
        if not isinstance(provider_id, str) or not provider_id.strip() or not isinstance(provider_version, str) or not provider_version.strip():
            raise ValueError("registry execution requires exact provider_id and provider_version")
        provider = provider_registry.resolve(
            provider_id=provider_id,
            provider_version=provider_version,
            required_capabilities=frozenset({"web_search"}),
            data_classification="public",
        )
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
    return _compose_country_desk_execution(
        request, response,
        provider_id=provider.provider_id,
        provider_version=provider.provider_version,
    )


async def execute_group_search_request_governed(
    request: SearchRequest,
    *,
    runtime: GovernedResearchSearchRuntime,
    provider_id: str,
    provider_version: str,
    business_id: str,
    actor_id: str,
    task_id: str,
    correlation_id: str,
    idempotency_key: str,
) -> CountryDeskSearchExecution:
    """Execute any typed Group SearchRequest through governed provider controls."""
    if not isinstance(request, SearchRequest):
        raise TypeError("request must be a Group SearchRequest")
    if not isinstance(runtime, GovernedResearchSearchRuntime):
        raise TypeError("runtime must be a GovernedResearchSearchRuntime")
    execution = await runtime.execute(
        request,
        provider_id=provider_id,
        provider_version=provider_version,
        business_id=business_id,
        actor_id=actor_id,
        task_id=task_id,
        correlation_id=correlation_id,
        idempotency_key=idempotency_key,
    )
    settlement = execution.settlement
    status = getattr(getattr(settlement, "status", None), "value", None)
    return _compose_country_desk_execution(
        request, execution.result.response,
        provider_id=provider_id,
        provider_version=provider_version,
        usage_receipt=execution.usage_receipt,
        usage_reservation_id=execution.reservation.reservation_id,
        usage_status=status,
    )


async def execute_country_desk_search_governed(
    handoff: CountryIntelligenceQueryHandoff,
    *,
    runtime: GovernedResearchSearchRuntime,
    provider_id: str,
    provider_version: str,
    business_id: str,
    actor_id: str,
    task_id: str,
    correlation_id: str,
    idempotency_key: str,
    per_query_result_limit: int = 10,
    total_result_limit: int = 100,
) -> CountryDeskSearchExecution:
    """Execute the canonical Country Desk handoff through Group governance."""
    if not isinstance(handoff, CountryIntelligenceQueryHandoff):
        raise TypeError("handoff must be a CountryIntelligenceQueryHandoff")
    request = build_group_search_request(
        handoff.query_plan,
        per_query_result_limit=per_query_result_limit,
        total_result_limit=total_result_limit,
    )
    return await execute_group_search_request_governed(
        request,
        runtime=runtime,
        provider_id=provider_id,
        provider_version=provider_version,
        business_id=business_id,
        actor_id=actor_id,
        task_id=task_id,
        correlation_id=correlation_id,
        idempotency_key=idempotency_key,
    )
