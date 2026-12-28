import asyncio
from dataclasses import dataclass
from decimal import Decimal
from types import SimpleNamespace

import pytest

from ai_group_platform.provider_execution import ProviderAccountingFailed, ProviderExecutionReceipt, ProviderInvocationNotStarted
from ai_group_platform.provider_account_rate_limit import ProviderAccountRateLimitExceeded
from ai_group_platform.usage import UsageBudgetExceeded, UsageQuotaExceeded, PaidUsageNotApproved
from group_operating_systems.research.search_provider import SearchLead, SearchProviderFailure, SearchRequest, SearchResponse, SearchQuery
from group_operating_systems.research.search_provider_runtime import SearchProviderInvocation
from group_operating_systems.research.search_provider_failover import GovernedSearchFailoverRouter
from group_operating_systems.research.search_provider_registry import (
    SearchProviderRegistryError, SearchProviderTemporarilyUnavailable,
)


@dataclass
class FakeExecution:
    result: object


def request():
    return SearchRequest(
        request_id="REQ-ROUTER", request_version=1, plan_digest="plan-router",
        queries=(SearchQuery(
            query_id="q1", query_text="public apples exporter Poland",
            language="en", country_code="PL", country_role="production",
            source_category="exporter", max_results=5,
        ),),
    )


def execution(provider, *, failure=None, url="https://example.com/a"):
    response = SearchResponse(
        provider_id=provider, provider_version="v1", request_id="REQ-ROUTER",
        request_version=1, plan_digest="plan-router", completed_at="2026-12-27T00:00:00Z",
        results=() if failure else (SearchLead(
            query_id="q1", rank=1, url=url, title="Public exporter",
            snippet="Public snippet", observed_at="2026-12-27T00:00:00Z",
        ),),
        failures=(SearchProviderFailure("q1", failure, True),) if failure else (),
        attempted_query_ids=("q1",), completed_query_ids=() if failure else ("q1",),
        usage_units=0 if failure else 1, partial=bool(failure),
    )
    return FakeExecution(SearchProviderInvocation(response, {"usage": "verified"}))


def test_router_uses_primary_without_fallback_on_success():
    calls = []
    async def primary(req, key):
        calls.append(("primary", key))
        return execution("you.com")
    async def fallback(req, key):
        calls.append(("fallback", key))
        return execution("exa")
    router = GovernedSearchFailoverRouter(
        primary_provider_id="you.com", fallback_provider_id="exa",
        primary_call=primary, fallback_call=fallback,
    )
    result = asyncio.run(router.execute(request(), idempotency_key="base"))
    assert calls == [("primary", "base:primary")]
    assert result.fallback_used is False
    assert result.leads[0].provider_id == "you.com"


@pytest.mark.parametrize("failure", ["provider_rate_limited", "provider_credits_exhausted"])
def test_router_falls_back_only_for_definitive_rate_or_credit_exhaustion(failure):
    calls = []
    async def primary(req, key):
        calls.append("primary")
        return execution("you.com", failure=failure)
    async def fallback(req, key):
        calls.append("fallback")
        return execution("exa")
    result = asyncio.run(GovernedSearchFailoverRouter(
        primary_provider_id="you.com", fallback_provider_id="exa",
        primary_call=primary, fallback_call=fallback,
    ).execute(request(), idempotency_key="base"))
    assert calls == ["primary", "fallback"]
    assert result.fallback_used is True
    assert result.attempts[1].fallback_reason == failure


def test_router_falls_back_when_primary_health_is_known_unavailable_before_invocation():
    calls = []
    async def primary(req, key):
        calls.append("primary-preflight")
        raise SearchProviderTemporarilyUnavailable("primary health is unhealthy")
    async def fallback(req, key):
        calls.append("fallback")
        return execution("exa")
    result = asyncio.run(GovernedSearchFailoverRouter(
        primary_provider_id="you.com", fallback_provider_id="exa",
        primary_call=primary, fallback_call=fallback,
    ).execute(request(), idempotency_key="health"))
    assert calls == ["primary-preflight", "fallback"]
    assert result.fallback_used is True
    assert result.attempts[0].provider_id == "exa"
    assert result.attempts[0].fallback_reason == "primary_provider_health_unavailable"


def test_router_falls_back_when_primary_usage_quota_is_exhausted_before_invocation():
    async def primary(req, key):
        raise UsageQuotaExceeded("primary quota exhausted")
    async def fallback(req, key):
        return execution("exa")
    result = asyncio.run(GovernedSearchFailoverRouter(
        primary_provider_id="you.com", fallback_provider_id="exa",
        primary_call=primary, fallback_call=fallback,
    ).execute(request(), idempotency_key="base"))
    assert result.fallback_used is True and result.attempts[0].provider_id == "exa"


def test_router_does_not_fallback_when_provider_health_is_unknown():
    async def primary(req, key):
        raise SearchProviderRegistryError("provider health is unknown")
    async def fallback(req, key):
        pytest.fail("unknown health must not be treated as a safe failover signal")
    with pytest.raises(SearchProviderRegistryError, match="health is unknown"):
        asyncio.run(GovernedSearchFailoverRouter(
            primary_provider_id="you.com", fallback_provider_id="exa",
            primary_call=primary, fallback_call=fallback,
        ).execute(request(), idempotency_key="unknown-health"))


def test_router_does_not_fallback_on_paid_usage_denial_or_unknown_outcome():
    async def primary(req, key):
        raise PaidUsageNotApproved("not approved")
    async def fallback(req, key):
        pytest.fail("must not bypass paid usage gate")
    with pytest.raises(PaidUsageNotApproved):
        asyncio.run(GovernedSearchFailoverRouter(
            primary_provider_id="you.com", fallback_provider_id="exa",
            primary_call=primary, fallback_call=fallback,
        ).execute(request(), idempotency_key="base"))

    async def uncertain(req, key):
        raise ProviderAccountingFailed("reservation-1")
    with pytest.raises(ProviderAccountingFailed):
        asyncio.run(GovernedSearchFailoverRouter(
            primary_provider_id="you.com", fallback_provider_id="exa",
            primary_call=uncertain, fallback_call=fallback,
        ).execute(request(), idempotency_key="base"))


def test_router_can_reverse_primary_and_fallback_without_code_changes():
    async def primary(req, key):
        return execution("exa")
    async def fallback(req, key):
        pytest.fail("reverse order should not need fallback")
    result = asyncio.run(GovernedSearchFailoverRouter(
        primary_provider_id="exa", fallback_provider_id="you.com",
        primary_call=primary, fallback_call=fallback,
    ).execute(request(), idempotency_key="reverse"))
    assert result.primary_provider_id == "exa"
    assert result.fallback_provider_id == "you.com"
    assert result.fallback_used is False

 
def test_router_falls_back_when_shared_account_quota_is_exhausted_before_provider_invocation():
    async def primary(req, key):
        try:
            raise ProviderAccountRateLimitExceeded("account daily request limit exhausted")
        except ProviderAccountRateLimitExceeded as cause:
            raise ProviderInvocationNotStarted("primary-reservation") from cause

    async def fallback(req, key):
        return execution("exa")

    result = asyncio.run(GovernedSearchFailoverRouter(
        primary_provider_id="you.com", fallback_provider_id="exa",
        primary_call=primary, fallback_call=fallback,
    ).execute(request(), idempotency_key="account-quota"))
    assert result.fallback_used is True
    assert result.attempts[0].provider_id == "exa"
    assert result.attempts[0].fallback_reason == "provider_account_rate_limit_exhausted"


def test_router_preserves_partial_primary_success_without_replaying_completed_queries():
    from group_operating_systems.research.search_provider import SearchQuery

    supplied = SearchRequest(
        request_id="REQ-ROUTER", request_version=1, plan_digest="plan-router",
        queries=(
            SearchQuery(
                query_id="q1", query_text="public apples producer Poland",
                language="en", country_code="PL", country_role="production",
                source_category="producer", max_results=5,
            ),
            SearchQuery(
                query_id="q2", query_text="public apples exporter Poland",
                language="en", country_code="PL", country_role="production",
                source_category="exporter", max_results=5,
            ),
        ),
    )
    primary_response = SearchResponse(
        provider_id="you.com", provider_version="v1",
        request_id="REQ-ROUTER", request_version=1, plan_digest="plan-router",
        completed_at="2026-12-27T00:00:00Z",
        results=(SearchLead(
            query_id="q1", rank=1, url="https://example.com/producer",
            title="Producer", snippet="Public producer result",
            observed_at="2026-12-27T00:00:00Z",
        ),),
        failures=(SearchProviderFailure("q2", "provider_rate_limited", True),),
        attempted_query_ids=("q1", "q2"),
        completed_query_ids=("q1",),
        usage_units=1, partial=True,
    )
    calls = []

    async def primary(req, key):
        calls.append(("primary", tuple(q.query_id for q in req.queries)))
        return FakeExecution(SearchProviderInvocation(primary_response, {"usage": "verified"}))

    async def fallback(req, key):
        calls.append(("fallback", tuple(q.query_id for q in req.queries)))
        pytest.fail("fallback must not replay already completed primary query cells")

    result = asyncio.run(GovernedSearchFailoverRouter(
        primary_provider_id="you.com", fallback_provider_id="exa",
        primary_call=primary, fallback_call=fallback,
    ).execute(supplied, idempotency_key="partial-primary"))

    assert calls == [("primary", ("q1", "q2"))]
    assert result.fallback_used is False
    assert result.fallback_blocked_reason == "partial_primary_completion_requires_exact_subset_disclosure"
    assert result.completed_query_ids == ("q1",)
    assert result.failed_query_ids == ("q2",)
    assert len(result.leads) == 1
    assert result.leads[0].provider_id == "you.com"
