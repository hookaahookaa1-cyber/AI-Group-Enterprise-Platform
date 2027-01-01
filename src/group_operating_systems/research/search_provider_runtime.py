"""Governed Group Research search invocation.

This runtime deliberately requires an adapter that returns raw usage evidence
and an injected provider-specific verifier. A normalized receipt alone is not
proof of provider origin. No provider is activated by constructing this runtime.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable, Mapping, Protocol

from ai_group_platform.provider_execution import (
    GovernedProviderExecutor,
    ProviderAccountingFailed,
    ProviderExecutionReceipt,
    ProviderUsageReceipt,
)
from ai_group_platform.usage import UsageReservationStatus
from ai_group_platform.provider_circuit_breaker import (
    ProviderCircuitPolicy, ProviderCircuitStore,
)
from .search_provider import (
    SearchRequest,
    SearchResponse,
    validate_search_response,
)
from .search_provider_registry import (
    ResearchSearchProviderRegistry, SearchProviderTemporarilyUnavailable,
)
from .search_disclosure import search_request_payload_sha256


class ResearchSearchInvocationError(RuntimeError):
    """A search provider cannot be safely invoked or its result cannot be accepted."""

    def __init__(self, message: str, *, reservation_id: str | None = None) -> None:
        self.reservation_id = reservation_id
        super().__init__(message)


def search_provider_attempt_identity(
    *, business_id: str, provider_id: str, provider_version: str, idempotency_key: str,
) -> tuple[str, str]:
    """Return the exact Group attempt and usage-reservation IDs for one provider call."""
    for name, value in (
        ("business_id", business_id), ("provider_id", provider_id),
        ("provider_version", provider_version), ("idempotency_key", idempotency_key),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} is required for provider attempt identity")
    digest = hashlib.sha256(
        f"{business_id}|{provider_id}|{provider_version}|{idempotency_key}".encode("utf-8")
    ).hexdigest()
    return f"research-search-attempt:{digest}", f"research-search-reservation:{digest}"


@dataclass(frozen=True, slots=True)
class SearchUsageProfile:
    """Exact Business-scoped reservation profile; values must come from policy."""

    policy_id: str
    service_id: str
    reserved_units: int
    reserved_cost: Decimal
    currency: str
    reserved_units_per_query: int = 0
    reserved_cost_per_query: Decimal = Decimal("0")
    max_queries_per_reservation: int | None = None

    def __post_init__(self) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in (self.policy_id, self.service_id)):
            raise ValueError("usage policy and service IDs are required")
        if isinstance(self.reserved_units, bool) or not isinstance(self.reserved_units, int) or self.reserved_units < 0:
            raise ValueError("reserved_units must be a non-negative integer")
        if (
            isinstance(self.reserved_units_per_query, bool)
            or not isinstance(self.reserved_units_per_query, int)
            or self.reserved_units_per_query < 0
        ):
            raise ValueError("reserved_units_per_query must be a non-negative integer")
        if self.reserved_units < 1 and self.reserved_units_per_query < 1:
            raise ValueError("usage profile must reserve at least one base or per-query unit")
        if self.max_queries_per_reservation is not None and (
            isinstance(self.max_queries_per_reservation, bool)
            or not isinstance(self.max_queries_per_reservation, int)
            or not 1 <= self.max_queries_per_reservation <= 100
        ):
            raise ValueError("max_queries_per_reservation must be between 1 and 100")
        cost = self.reserved_cost if isinstance(self.reserved_cost, Decimal) else Decimal(str(self.reserved_cost))
        per_query_cost = (
            self.reserved_cost_per_query
            if isinstance(self.reserved_cost_per_query, Decimal)
            else Decimal(str(self.reserved_cost_per_query))
        )
        if not cost.is_finite() or cost < 0 or not per_query_cost.is_finite() or per_query_cost < 0:
            raise ValueError("reserved costs must be finite and non-negative")
        if not isinstance(self.currency, str) or len(self.currency) != 3 or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        object.__setattr__(self, "reserved_cost", cost)
        object.__setattr__(self, "reserved_cost_per_query", per_query_cost)

    # Query-scaled reservation lets one governed SearchRequest account for each provider call.
    def reservation_for(self, query_count: int) -> tuple[int, Decimal]:
        if isinstance(query_count, bool) or not isinstance(query_count, int) or not 1 <= query_count <= 100:
            raise ValueError("query_count must be between 1 and 100")
        billable_queries = (
            min(query_count, self.max_queries_per_reservation)
            if self.max_queries_per_reservation is not None else query_count
        )
        return (
            self.reserved_units + self.reserved_units_per_query * billable_queries,
            self.reserved_cost + self.reserved_cost_per_query * billable_queries,
        )


@dataclass(frozen=True, slots=True)
class SearchProviderInvocation:
    """Adapter return value: normalized search output plus opaque raw usage evidence."""

    response: SearchResponse
    usage_evidence: object

    def __post_init__(self) -> None:
        if not isinstance(self.response, SearchResponse):
            raise TypeError("search invocation must include a SearchResponse")
        if self.usage_evidence is None:
            raise ValueError("raw provider usage evidence is required")


class SearchProviderWithUsageAdapter(Protocol):
    provider_id: str
    provider_version: str

    def search_with_usage(
        self, request: SearchRequest, *, attempt_id: str
    ) -> SearchProviderInvocation: ...


class SearchRequestClassificationResolver(Protocol):
    """Trusted resolver over the exact query payload and authoritative data lineage."""

    def resolve(
        self, request: SearchRequest, *, business_id: str, actor_id: str, task_id: str,
        provider_id: str, provider_version: str, service_id: str,
    ) -> str:
        """Return the effective classification; callers cannot self-label a request."""


class SearchUsageEvidenceVerifier(Protocol):
    def verify(
        self, evidence: object, *, provider_id: str, provider_version: str,
        service_id: str, attempt_id: str, request_id: str, plan_digest: str,
        search_request: SearchRequest, search_response: SearchResponse,
        payload_sha256: str,
    ) -> ProviderUsageReceipt: ...


@dataclass(frozen=True, slots=True)
class SearchInvocationAudit:
    """Exact audit-event factories supplied by the owning integration."""

    usage_event: Callable
    reservation_event: Callable
    settlement_event: Callable
    pre_invocation_release_event: Callable

    def __post_init__(self) -> None:
        for name in ("usage_event", "reservation_event", "settlement_event", "pre_invocation_release_event"):
            if not callable(getattr(self, name)):
                raise TypeError(f"{name} audit factory must be callable")


class GovernedResearchSearchRuntime:
    """Resolve, reserve, invoke, verify, settle and validate one exact search request."""

    def __init__(
        self, *, registry: ResearchSearchProviderRegistry,
        executor: GovernedProviderExecutor,
        usage_profile: SearchUsageProfile,
        receipt_verifier: SearchUsageEvidenceVerifier,
        audit: SearchInvocationAudit,
        classification_resolver: SearchRequestClassificationResolver | None = None,
        invocation_guard: Callable[..., None] | None = None,
        circuit_store: ProviderCircuitStore | None = None,
        circuit_account_ref: str | None = None,
        circuit_policy: ProviderCircuitPolicy = ProviderCircuitPolicy(),
        required_capabilities: frozenset[str] = frozenset({"web_search"}),
    ) -> None:
        if not isinstance(registry, ResearchSearchProviderRegistry):
            raise TypeError("Group Research search registry is required")
        if not isinstance(executor, GovernedProviderExecutor):
            raise TypeError("GovernedProviderExecutor is required")
        if not callable(getattr(receipt_verifier, "verify", None)):
            raise TypeError("provider-specific usage evidence verifier is required")
        if not isinstance(audit, SearchInvocationAudit):
            raise TypeError("explicit audit event factories are required")
        if classification_resolver is not None and not callable(
            getattr(classification_resolver, "resolve", None)
        ):
            raise TypeError("classification_resolver must implement resolve")
        if not isinstance(required_capabilities, frozenset) or not required_capabilities:
            raise ValueError("required capabilities must be a non-empty immutable set")
        self._registry = registry
        self._executor = executor
        self._usage_profile = usage_profile
        self._receipt_verifier = receipt_verifier
        self._audit = audit
        if invocation_guard is not None and not callable(invocation_guard):
            raise TypeError("invocation_guard must be callable when configured")
        if circuit_store is not None and not callable(getattr(circuit_store, "try_acquire", None)):
            raise TypeError("circuit_store must implement the provider circuit store port")
        if circuit_store is not None and (
            not isinstance(circuit_account_ref, str) or not circuit_account_ref.strip()
        ):
            raise ValueError("circuit_account_ref is required when circuit breaker is configured")
        if not isinstance(circuit_policy, ProviderCircuitPolicy):
            raise TypeError("circuit_policy must be ProviderCircuitPolicy")
        self._classification_resolver = classification_resolver
        self._invocation_guard = invocation_guard
        self._circuit_store = circuit_store
        self._circuit_account_ref = circuit_account_ref
        self._circuit_policy = circuit_policy
        self._required_capabilities = required_capabilities

    @property
    def service_id(self) -> str:
        """Public immutable service identity used for exact disclosure binding."""
        return self._usage_profile.service_id

    @property
    def usage_guard(self):
        """Expose the exact usage guard for deployment composition verification."""
        return self._executor.usage_guard

    @property
    def account_rate_limit_enabled(self) -> bool:
        """Whether account-wide quota is enforced immediately before adapter I/O."""
        return self._invocation_guard is not None

    def account_rate_limit_required_for(self, provider_id: str, provider_version: str) -> bool:
        """Whether an enabled/ready exact registration lacks its account-wide guard."""
        registration = next((
            item for item in self._registry.list_registrations()
            if item.provider_id == provider_id and item.provider_version == provider_version
        ), None)
        if registration is None:
            raise ValueError("exact provider registration is required for account quota composition")
        return bool(
            registration.enabled and registration.ready
            and self._invocation_guard is None
        )

    async def execute(
        self, request: SearchRequest, *, provider_id: str, provider_version: str,
        business_id: str, actor_id: str, task_id: str, correlation_id: str,
        idempotency_key: str, occurred_at: datetime | None = None,
    ) -> ProviderExecutionReceipt[SearchProviderInvocation]:
        if not isinstance(request, SearchRequest):
            raise TypeError("SearchRequest is required")
        for name, value in (
            ("business_id", business_id), ("actor_id", actor_id),
            ("task_id", task_id), ("correlation_id", correlation_id),
            ("idempotency_key", idempotency_key),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if self._classification_resolver is None:
            raise ResearchSearchInvocationError(
                "trusted search-request classification resolver is not configured"
            )
        try:
            effective_classification = self._classification_resolver.resolve(
                request, business_id=business_id, actor_id=actor_id, task_id=task_id,
                provider_id=provider_id, provider_version=provider_version,
                service_id=self._usage_profile.service_id,
            )
        except Exception as exc:
            raise ResearchSearchInvocationError(
                "trusted search-request classification could not be resolved"
            ) from exc
        if effective_classification != "public":
            raise ResearchSearchInvocationError(
                "external search invocation accepts PUBLIC-classified requests only"
            )
        adapter = self._registry.resolve(
            provider_id=provider_id,
            provider_version=provider_version,
            required_capabilities=self._required_capabilities,
            data_classification=effective_classification,
        )
        if not callable(getattr(adapter, "search_with_usage", None)):
            raise ResearchSearchInvocationError(
                "provider adapter lacks governed search_with_usage(request, attempt_id)"
            )
        invocation_time = occurred_at or datetime.now(timezone.utc)
        if self._circuit_store is not None:
            try:
                permitted = self._circuit_store.try_acquire(
                    account_ref=self._circuit_account_ref,
                    provider_id=provider_id, service_id=self._usage_profile.service_id,
                    now=invocation_time, policy=self._circuit_policy,
                )
            except Exception as exc:
                raise ResearchSearchInvocationError(
                    "provider circuit state could not be safely resolved"
                ) from exc
            if not permitted:
                raise SearchProviderTemporarilyUnavailable(
                    "provider circuit is open or a half-open recovery attempt is already in progress"
                )
        profile = self._usage_profile
        validate_usage_profile = getattr(adapter, "validate_usage_profile", None)
        if callable(validate_usage_profile):
            try:
                validate_usage_profile(profile, query_count=len(request.queries))
            except Exception as exc:
                raise ResearchSearchInvocationError(
                    "provider usage profile does not reserve the exact adapter execution frontier"
                ) from exc
        request_payload_digest = search_request_payload_sha256(request)
        invocation_identity = {
            "request_id": request.request_id,
            "request_version": request.request_version,
            "plan_digest": request.plan_digest,
            "request_payload_sha256": request_payload_digest,
            "provider_id": provider_id,
            "provider_version": provider_version,
            "service_id": profile.service_id,
        }
        payload_digest = hashlib.sha256(
            json.dumps(
                invocation_identity, sort_keys=True, separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        attempt_id, reservation_id = search_provider_attempt_identity(
            business_id=business_id, provider_id=provider_id,
            provider_version=provider_version, idempotency_key=idempotency_key,
        )

        async def invoke(attempt_id: str) -> SearchProviderInvocation:
            result = await asyncio.to_thread(
                adapter.search_with_usage, request, attempt_id=attempt_id,
            )
            if not isinstance(result, SearchProviderInvocation):
                raise ResearchSearchInvocationError(
                    "provider must return SearchProviderInvocation with raw usage evidence"
                )
            return result

        def verify_receipt(result: SearchProviderInvocation) -> ProviderUsageReceipt:
            receipt = self._receipt_verifier.verify(
                result.usage_evidence,
                provider_id=provider_id,
                provider_version=provider_version,
                service_id=profile.service_id,
                attempt_id=attempt_id,
                request_id=request.request_id,
                plan_digest=request.plan_digest,
                search_request=request,
                search_response=result.response,
                payload_sha256=request_payload_digest,
            )
            if not isinstance(receipt, ProviderUsageReceipt):
                raise ResearchSearchInvocationError("usage verifier did not return ProviderUsageReceipt")
            if (
                receipt.provider_id != provider_id
                or receipt.service_id != profile.service_id
                or receipt.attempt_id != attempt_id
                or receipt.currency != profile.currency
                or receipt.units != result.response.usage_units
            ):
                raise ResearchSearchInvocationError("verified usage receipt does not match exact invocation")
            return receipt

        reserved_units, reserved_cost = profile.reservation_for(len(request.queries))
        try:
            execution = await self._executor.execute_async(
                policy_id=profile.policy_id,
                business_id=business_id,
                provider_id=provider_id,
                service_id=profile.service_id,
                idempotency_key=attempt_id,
                units=reserved_units,
                reserved_cost=reserved_cost,
                currency=profile.currency,
                occurred_at=invocation_time,
                reservation_id=reservation_id,
                operation=lambda: invoke(attempt_id),
                usage_receipt=verify_receipt,
                pre_invocation_guard=(
                    (lambda: asyncio.to_thread(
                        self._invocation_guard,
                        attempt_id=attempt_id, provider_id=provider_id,
                        service_id=profile.service_id,
                        occurred_at=datetime.now(timezone.utc),
                    ))
                    if self._invocation_guard is not None else None
                ),
                usage_event=lambda outcome, reservation, receipt=None: self._audit.usage_event(
                    outcome=outcome, reservation=reservation, receipt=receipt,
                    business_id=business_id, actor_id=actor_id, task_id=task_id,
                    correlation_id=correlation_id, provider_id=provider_id,
                    provider_version=provider_version, service_id=profile.service_id,
                    payload_digest=payload_digest, currency=profile.currency,
                ),
                reservation_audit_event=lambda rid: self._audit.reservation_event(
                    reservation_id=rid, business_id=business_id, actor_id=actor_id,
                    task_id=task_id, correlation_id=correlation_id,
                    provider_id=provider_id, provider_version=provider_version,
                    service_id=profile.service_id, request_id=request.request_id,
                    plan_digest=request.plan_digest, idempotency_key=attempt_id,
                    payload_digest=payload_digest, currency=profile.currency,
                ),
                settlement_audit_event=lambda reservation, receipt: self._audit.settlement_event(
                    reservation=reservation, receipt=receipt, business_id=business_id,
                    actor_id=actor_id, task_id=task_id, correlation_id=correlation_id,
                    provider_id=provider_id, provider_version=provider_version,
                    service_id=profile.service_id, request_id=request.request_id,
                    plan_digest=request.plan_digest, payload_digest=payload_digest,
                    idempotency_key=receipt.attempt_id, currency=receipt.currency,
                ),
                pre_invocation_release_audit_event=lambda reservation: self._audit.pre_invocation_release_event(
                    reservation=reservation, business_id=business_id, actor_id=actor_id,
                    task_id=task_id, correlation_id=correlation_id,
                    provider_id=provider_id, provider_version=provider_version,
                    service_id=profile.service_id, request_id=request.request_id,
                    plan_digest=request.plan_digest, payload_digest=payload_digest,
                    idempotency_key=reservation.idempotency_key, currency=profile.currency,
                ),
            )
        except ProviderAccountingFailed as accounting_error:
            receipt = accounting_error.receipt
            initial_reservation = accounting_error.reservation
            result = accounting_error.result
            if receipt is None or initial_reservation is None or not isinstance(result, SearchProviderInvocation):
                raise
            guard = self._executor.usage_guard
            read_reservation = getattr(guard, "get_reservation", None)
            read_outbox_event = getattr(guard, "get_provider_usage_audit_outbox_event", None)
            if not callable(read_reservation) or not callable(read_outbox_event):
                raise
            try:
                settled_reservation = read_reservation(
                    reservation_id=reservation_id, business_id=business_id,
                )
                if (
                    settled_reservation.reservation_id != reservation_id
                    or settled_reservation.business_id != business_id
                    or settled_reservation.idempotency_key != attempt_id
                    or settled_reservation.status != UsageReservationStatus.SETTLED
                    or settled_reservation.actual_units != receipt.units
                    or settled_reservation.actual_cost != receipt.actual_cost
                    or settled_reservation.actual_cost_basis != receipt.cost_basis
                    or settled_reservation.currency != receipt.currency
                ):
                    raise ValueError("durable usage reservation does not prove exact settlement")
                expected_audit = self._audit.settlement_event(
                    reservation=initial_reservation, receipt=receipt,
                    business_id=business_id, actor_id=actor_id, task_id=task_id,
                    correlation_id=correlation_id, provider_id=provider_id,
                    provider_version=provider_version, service_id=profile.service_id,
                    request_id=request.request_id, plan_digest=request.plan_digest,
                    payload_digest=payload_digest, idempotency_key=receipt.attempt_id,
                    currency=receipt.currency,
                )
                event_id = expected_audit.get("event_id") if isinstance(expected_audit, Mapping) else None
                if not isinstance(event_id, str) or not event_id:
                    raise ValueError("exact settlement audit event identity is unavailable")
                stored_audit = read_outbox_event(event_id, business_id=business_id)
                if stored_audit is None or stored_audit.get("reservation_id") != reservation_id:
                    raise ValueError("durable settlement audit outbox event is unavailable")
                for key, expected_value in expected_audit.items():
                    actual_value = stored_audit.get(key)
                    if actual_value != expected_value and str(actual_value) != str(expected_value):
                        raise ValueError("durable settlement audit outbox event does not match receipt")
            except Exception:
                # Any read-back failure leaves the original accounting ambiguity
                # intact. Never re-enter the provider operation to resolve it.
                raise accounting_error
            execution = ProviderExecutionReceipt(
                result=result, reservation=initial_reservation,
                settlement=settled_reservation, usage_receipt=receipt,
            )
        # Validation is deliberately after accounting: malformed provider output
        # must not turn an already-consumed provider call into unmetered usage.
        try:
            validate_search_response(request, execution.result.response)
        except (TypeError, ValueError) as exc:
            raise ResearchSearchInvocationError(
                "provider response violated the exact planned query/coverage contract; usage was settled",
                reservation_id=execution.reservation.reservation_id,
            ) from exc
        if self._circuit_store is not None:
            try:
                rate_limited = any(
                    failure.category == "provider_rate_limited"
                    for failure in execution.result.response.failures
                )
                if rate_limited:
                    self._circuit_store.record_failure(
                        account_ref=self._circuit_account_ref,
                        provider_id=provider_id, service_id=profile.service_id,
                        now=datetime.now(timezone.utc), policy=self._circuit_policy,
                    )
                else:
                    self._circuit_store.record_success(
                        account_ref=self._circuit_account_ref,
                        provider_id=provider_id, service_id=profile.service_id,
                        now=datetime.now(timezone.utc),
                    )
            except Exception as exc:
                # Provider usage is already settled. Do not retry or reclassify the
                # invocation; surface the state-write failure for reconciliation.
                raise ResearchSearchInvocationError(
                    "provider circuit state update failed after usage settlement",
                    reservation_id=execution.reservation.reservation_id,
                ) from exc
        return execution
