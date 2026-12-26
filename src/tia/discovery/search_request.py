"""Translate TIA country-desk plans into the Group-owned search contract.

This adapter only constructs a bounded request. Provider execution, source
retrieval authorization, evidence capture, and supplier qualification remain
separate concerns.
"""
from __future__ import annotations

from group_operating_systems.research.search_provider import SearchQuery, SearchRequest
from tia.discovery.exploratory_query_planner import ExploratoryCountryDeskPlan
from tia.discovery.query_planner import CountryDeskQueryPlan


def build_group_search_request(
    plan: CountryDeskQueryPlan,
    *,
    per_query_result_limit: int = 10,
    total_result_limit: int = 100,
) -> SearchRequest:
    """Build an exact request-bound Group SearchRequest from a TIA query plan.

    No truncation is performed: all planned TIA queries are preserved, and
    Group's SearchRequest validates the total result budget independently.
    """
    if not isinstance(plan, CountryDeskQueryPlan):
        raise TypeError("plan must be a CountryDeskQueryPlan")
    if (
        isinstance(per_query_result_limit, bool)
        or not isinstance(per_query_result_limit, int)
        or not 1 <= per_query_result_limit <= 50
    ):
        raise ValueError("per_query_result_limit must be between 1 and 50")
    if (
        isinstance(total_result_limit, bool)
        or not isinstance(total_result_limit, int)
        or not 1 <= total_result_limit <= 500
    ):
        raise ValueError("total_result_limit must be between 1 and 500")

    queries = tuple(
        SearchQuery(
            query_id=item.query_id,
            query_text=item.query_text,
            language=item.language,
            country_code=item.country_code,
            country_role=item.country_role,
            source_category=item.source_category,
            max_results=per_query_result_limit,
        )
        for item in plan.queries
    )
    return SearchRequest(
        request_id=plan.request_id,
        request_version=plan.request_version,
        plan_digest=plan.content_digest,
        queries=queries,
        total_result_limit=total_result_limit,
    )

def build_group_exploratory_search_request(
    plan: ExploratoryCountryDeskPlan,
    *,
    per_query_result_limit: int = 10,
    total_result_limit: int = 100,
) -> SearchRequest:
    """Preserve unresolved country/language metadata in the shared Group contract.

    Hints are never promoted to canonical ISO codes or roles. This only creates
    a typed request; Group's trusted classification resolver must authorize the
    exact outbound payload as PUBLIC before any provider invocation.
    """
    if not isinstance(plan, ExploratoryCountryDeskPlan):
        raise TypeError("plan must be an ExploratoryCountryDeskPlan")
    if not plan.queries:
        raise ValueError("exploratory plan contains no search queries")
    if isinstance(per_query_result_limit, bool) or not isinstance(per_query_result_limit, int) or not 1 <= per_query_result_limit <= 50:
        raise ValueError("per_query_result_limit must be between 1 and 50")
    if isinstance(total_result_limit, bool) or not isinstance(total_result_limit, int) or not 1 <= total_result_limit <= 500:
        raise ValueError("total_result_limit must be between 1 and 500")
    queries = tuple(
        SearchQuery(
            query_id=item.query_id,
            query_text=item.query_text,
            language=item.language,
            country_code=None,
            country_role=None,
            source_category=item.source_category,
            max_results=per_query_result_limit,
            country_text=item.country_text,
            country_code_hint=item.country_code_hint,
            country_role_hint=item.country_role_hint,
            country_evidence_state=item.country_evidence_state,
            language_evidence_state=item.terms_evidence_state,
            query_disposition=item.exploratory_disposition,
            reason_codes=item.reason_codes,
            country_producer=item.country_producer,
            language_producer=item.terms_producer,
            country_confidence=item.country_confidence,
            language_confidence=item.terms_confidence,
            country_source_refs=item.country_source_refs,
            language_source_refs=item.terms_source_refs,
        )
        for item in plan.queries
    )
    return SearchRequest(
        request_id=plan.request_id,
        request_version=plan.request_version,
        plan_digest=plan.content_digest,
        queries=queries,
        total_result_limit=total_result_limit,
    )

