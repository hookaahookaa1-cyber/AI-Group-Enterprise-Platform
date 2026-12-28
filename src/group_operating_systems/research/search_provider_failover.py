"""Explicit, usage-governed Primary/Fallback routing for Group Research search.

This router never invokes adapters directly. Each callback must be a separately
composed GovernedResearchSearchRuntime bound to its own provider policy,
usage guard, exact disclosure authorization and receipt verifier. Ambiguous
provider outcomes and authorization failures never trigger fallback.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

from ai_group_platform.provider_execution import (
    ProviderAccountingFailed, ProviderOperationFailed, ProviderInvocationNotStarted,
)
from ai_group_platform.usage import (
    PaidUsageNotApproved, UsageBudgetExceeded, UsageQuotaExceeded,
)
from ai_group_platform.provider_account_rate_limit import ProviderAccountRateLimitExceeded
from .search_provider import SearchLead, SearchRequest, SearchResponse
from .search_provider_runtime import ResearchSearchInvocationError
from .search_provider_registry import SearchProviderTemporarilyUnavailable

SearchExecutionCall = Callable[[SearchRequest, str], Awaitable[object]]
FALLBACK_FAILURES = frozenset({"provider_rate_limited", "provider_credits_exhausted"})


class SearchFailoverNotAllowed(RuntimeError):
    """The primary outcome is not a definitive, policy-permitted failover condition."""


@dataclass(frozen=True, slots=True)
class ProviderAttempt:
    provider_id: str
    execution: object
    fallback_reason: str | None = None


@dataclass(frozen=True, slots=True)
class AttributedSearchLead:
    provider_id: str
    lead: SearchLead


@dataclass(frozen=True, slots=True)
class SearchFailoverResult:
    primary_provider_id: str
    fallback_provider_id: str
    attempts: tuple[ProviderAttempt, ...]
    leads: tuple[AttributedSearchLead, ...]
    completed_query_ids: tuple[str, ...]
    failed_query_ids: tuple[str, ...]
    fallback_used: bool
    fallback_blocked_reason: str | None = None


class GovernedSearchFailoverRouter:
    """Run the configured primary and, only on definitive exhaustion, its fallback."""

    def __init__(
        self, *, primary_provider_id: str, fallback_provider_id: str,
        primary_call: SearchExecutionCall, fallback_call: SearchExecutionCall,
    ) -> None:
        for name, value in (("primary_provider_id", primary_provider_id), ("fallback_provider_id", fallback_provider_id)):
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} is required")
        if primary_provider_id == fallback_provider_id:
            raise ValueError("primary and fallback providers must be different")
        if not callable(primary_call) or not callable(fallback_call):
            raise TypeError("both providers require separately governed execution callbacks")
        self.primary_provider_id = primary_provider_id
        self.fallback_provider_id = fallback_provider_id
        self._primary_call = primary_call
        self._fallback_call = fallback_call

    async def execute(self, request: SearchRequest, *, idempotency_key: str) -> SearchFailoverResult:
        if not isinstance(request, SearchRequest):
            raise TypeError("typed SearchRequest is required")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        attempts: list[ProviderAttempt] = []
        primary_execution = None
        fallback_reason = None
        fallback_blocked_reason = None
        try:
            primary_execution = await self._primary_call(request, idempotency_key + ":primary")
        except (UsageQuotaExceeded, UsageBudgetExceeded, ProviderAccountRateLimitExceeded) as exc:
            fallback_reason = type(exc).__name__
        except SearchProviderTemporarilyUnavailable:
            # Registry health is known before reservation/provider invocation, so
            # switching cannot duplicate an unknown billable operation.
            fallback_reason = "primary_provider_health_unavailable"
        except ProviderOperationFailed as exc:
            # The executor wraps operation exceptions. Only this exact typed
            # pre-invocation quota failure is safe to fail over; all other
            # provider-operation failures may have an unknown billable outcome.
            if isinstance(exc.__cause__, ProviderAccountRateLimitExceeded):
                fallback_reason = "provider_account_rate_limit_exhausted"
            else:
                raise
        except ProviderInvocationNotStarted as exc:
            # Executor released the Business usage reservation, proving that
            # provider adapter I/O was never entered.
            if isinstance(exc.__cause__, ProviderAccountRateLimitExceeded):
                fallback_reason = "provider_account_rate_limit_exhausted"
            else:
                raise
        except (PaidUsageNotApproved, ProviderAccountingFailed,
                ResearchSearchInvocationError):
            raise
        if primary_execution is not None:
            attempts.append(ProviderAttempt(self.primary_provider_id, primary_execution))
            invocation = getattr(primary_execution, "result", None)
            response = getattr(invocation, "response", None)
            if not isinstance(response, SearchResponse):
                raise TypeError("primary governed callback did not return a ProviderExecutionReceipt[SearchProviderInvocation]")
            exhausted = {failure.category for failure in response.failures} & FALLBACK_FAILURES
            if exhausted:
                if response.completed_query_ids:
                    # A provider-specific disclosure is bound to the complete request
                    # digest. Replaying only failed cells requires a separately prepared
                    # exact subset disclosure; replaying the whole request duplicates
                    # already completed billable work. Preserve partial results instead.
                    fallback_blocked_reason = "partial_primary_completion_requires_exact_subset_disclosure"
                    fallback_reason = None
                else:
                    fallback_reason = ",".join(sorted(exhausted))
        if fallback_reason is None:
            return self._result(request, attempts, None, fallback_blocked_reason)
        try:
            fallback_execution = await self._fallback_call(request, idempotency_key + ":fallback")
        except (PaidUsageNotApproved, ProviderAccountingFailed, ProviderOperationFailed,
                ResearchSearchInvocationError):
            raise
        attempts.append(ProviderAttempt(self.fallback_provider_id, fallback_execution, fallback_reason))
        return self._result(request, attempts, fallback_reason)

    def _result(
        self, request: SearchRequest, attempts: list[ProviderAttempt],
        reason: str | None, blocked_reason: str | None = None,
    ) -> SearchFailoverResult:
        attributed: list[AttributedSearchLead] = []
        completed: set[str] = set()
        failed: set[str] = {query.query_id for query in request.queries}
        seen_urls: set[str] = set()
        for attempt in attempts:
            invocation = getattr(attempt.execution, "result", None)
            response = getattr(invocation, "response", None)
            if not isinstance(response, SearchResponse):
                raise TypeError("governed provider callback returned an invalid execution receipt")
            completed.update(response.completed_query_ids)
            failed.difference_update(response.completed_query_ids)
            for lead in response.results:
                normalized_url = lead.url.split("#", 1)[0].rstrip("/").lower()
                if normalized_url in seen_urls:
                    continue
                seen_urls.add(normalized_url)
                attributed.append(AttributedSearchLead(attempt.provider_id, lead))
        return SearchFailoverResult(
            primary_provider_id=self.primary_provider_id,
            fallback_provider_id=self.fallback_provider_id,
            attempts=tuple(attempts), leads=tuple(attributed),
            completed_query_ids=tuple(sorted(completed)),
            failed_query_ids=tuple(sorted(failed)),
            fallback_used=reason is not None,
            fallback_blocked_reason=blocked_reason,
        )
