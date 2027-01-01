import asyncio
"""Conformance tests for Group Research governed search invocation."""
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from ai_group_platform.provider_circuit_breaker import ProviderCircuitOpen, ProviderCircuitPolicy
from ai_group_platform.provider_execution import (
    GovernedProviderExecutor, ProviderAccountingFailed, ProviderUsageReceipt, ProviderInvocationNotStarted,
)
from ai_group_platform.usage import UsageReservation, UsageReservationStatus
from ai_group_platform.provider_account_rate_limit import ProviderAccountRateLimitExceeded
from group_operating_systems.research.search_provider import (
    SearchLead, SearchQuery, SearchRequest, SearchResponse,
)
from group_operating_systems.research.search_provider_registry import (
    ResearchSearchProviderRegistry, SearchProviderRegistration,
)
from group_operating_systems.research.search_provider_runtime import (
    GovernedResearchSearchRuntime, ResearchSearchInvocationError,
    SearchInvocationAudit, SearchProviderInvocation, SearchUsageProfile,
)


NOW = datetime.now(timezone.utc)


class FakeUsageGuard:
    def __init__(self):
        self.reservations = {}
        self.reserve_calls = 0
        self.settle_calls = 0
        self.release_calls = 0
        self.outbox_events = {}

    def get_policy(self, policy_id, *, business_id):
        return SimpleNamespace(
            provider_id="fixture-search", service_id="search-api",
            business_id=business_id,
        )

    def reserve(self, *, policy_id, business_id, idempotency_key, units,
                reserved_cost, currency, occurred_at, reservation_id,
                reject_existing=False, audit_event=None):
        self.reserve_calls += 1
        if reservation_id in self.reservations:
            raise AssertionError("duplicate reservation")
        item = UsageReservation(
            reservation_id=reservation_id, policy_id=policy_id,
            business_id=business_id, idempotency_key=idempotency_key,
            units=units, reserved_cost=reserved_cost, currency=currency,
            status=UsageReservationStatus.RESERVED, created_at=occurred_at,
        )
        self.reservations[reservation_id] = item
        return item

    def settle(self, reservation_id, *, business_id, actual_units,
               actual_cost, settled_at, cost_basis="PROVIDER_REPORTED", audit_event=None):
        self.settle_calls += 1
        item = self.reservations[reservation_id]
        assert item.business_id == business_id
        settled = replace(
            item, status=UsageReservationStatus.SETTLED,
            actual_units=actual_units, actual_cost=actual_cost,
            settled_at=settled_at, actual_cost_basis=cost_basis,
        )
        self.reservations[reservation_id] = settled
        if audit_event is not None:
            self.outbox_events[audit_event["event_id"]] = {
                **dict(audit_event), "reservation_id": reservation_id,
            }
        return settled

    def get_reservation(self, reservation_id, *, business_id):
        item = self.reservations.get(reservation_id)
        if item is None or item.business_id != business_id:
            raise KeyError(reservation_id)
        return item

    def get_provider_usage_audit_outbox_event(self, event_id, *, business_id):
        item = self.outbox_events.get(event_id)
        if item is None or item.get("business_id") != business_id:
            return None
        return dict(item)

    def release_before_invocation(self, reservation_id, *, business_id, audit_event):
        self.release_calls += 1
        item = self.reservations[reservation_id]
        released = replace(item, status=UsageReservationStatus.RELEASED)
        self.reservations[reservation_id] = released
        return released


class FakeAdapter:
    provider_id = "fixture-search"
    provider_version = "1.0"

    def __init__(self, *, invalid=False):
        self.calls = 0
        self.invalid = invalid

    def search(self, request):
        raise AssertionError("governed runtime must not use direct search()")

    def search_with_usage(self, request, *, attempt_id):
        self.calls += 1
        query_id = request.queries[0].query_id
        response = SearchResponse(
            provider_id=self.provider_id,
            provider_version=self.provider_version,
            request_id=request.request_id,
            request_version=request.request_version,
            plan_digest=request.plan_digest if not self.invalid else "wrong-plan",
            completed_at=NOW.isoformat(),
            results=(SearchLead(
                query_id=query_id, rank=1,
                url="https://example.com/company",
                title="Example Company", snippet="Public search snippet",
                observed_at=NOW.isoformat(),
            ),),
            attempted_query_ids=(query_id,),
            completed_query_ids=(query_id,),
            usage_units=1,
            partial=(len(request.queries) > 1),
        )
        return SearchProviderInvocation(response=response, usage_evidence={"signed": "opaque-proof"})


class FakeClassificationResolver:
    def __init__(self, classification="public"):
        self.classification = classification
        self.calls = []

    def resolve(self, request, **identity):
        self.calls.append((request, identity))
        return self.classification


class FakeVerifier:
    def __init__(self):
        self.calls = []

    def verify(self, evidence, **identity):
        self.calls.append((evidence, identity))
        return ProviderUsageReceipt(
            provider_id=identity["provider_id"],
            service_id=identity["service_id"],
            attempt_id=identity["attempt_id"],
            provider_request_id="request-123",
            units=identity["search_response"].usage_units, actual_cost=Decimal("0.02"),
            currency="USD", provider_receipt_ref="receipt-123",
        )


class FakeCircuitStore:
    def __init__(self, *, permitted=True):
        self.permitted = permitted
        self.calls = []

    def try_acquire(self, **identity):
        self.calls.append(("acquire", identity))
        return self.permitted

    def record_success(self, **identity):
        self.calls.append(("success", identity))

    def record_failure(self, **identity):
        self.calls.append(("failure", identity))


def make_runtime(*, adapter=None, verifier=None, guard=None, usage_profile=None, classification_resolver=FakeClassificationResolver(), invocation_guard=None, circuit_store=None):
    adapter = adapter or FakeAdapter()
    verifier = verifier or FakeVerifier()
    guard = guard or FakeUsageGuard()
    registry = ResearchSearchProviderRegistry((SearchProviderRegistration(
        provider_id=adapter.provider_id, provider_version=adapter.provider_version,
        adapter=adapter, capabilities=frozenset({"web_search"}),
        accepted_data_classifications=frozenset({"public"}),
        enabled=True, ready=True, health="healthy", conformance_passed=True,
    ),))
    def settlement_event(**event):
        reservation, receipt = event["reservation"], event["receipt"]
        return {
            "event_id": f"provider-usage-settled:{reservation.reservation_id}",
            "group_id": "group-1", "company_id": "company-1",
            "business_id": event["business_id"], "actor_id": event["actor_id"],
            "task_id": event["task_id"], "correlation_id": event["correlation_id"],
            "provider_id": event["provider_id"], "service_id": event["service_id"],
            "tool_id": "tia.research.search", "idempotency_key": receipt.attempt_id,
            "payload_digest": event["payload_digest"],
            "provider_request_id": receipt.provider_request_id,
            "provider_receipt_ref": receipt.provider_receipt_ref,
            "actual_units": str(receipt.units), "actual_cost": str(receipt.actual_cost),
            "cost_basis": receipt.cost_basis, "currency": receipt.currency,
            "outcome": "usage_settled",
        }

    audit = SearchInvocationAudit(
        usage_event=lambda **kwargs: None,
        reservation_event=lambda **kwargs: {"event": "reserved"},
        settlement_event=settlement_event,
        pre_invocation_release_event=lambda **kwargs: {"event": "released"},
    )
    runtime = GovernedResearchSearchRuntime(
        registry=registry, executor=GovernedProviderExecutor(guard),
        usage_profile=usage_profile or SearchUsageProfile(
            policy_id="policy-1", service_id="search-api",
            reserved_units=2, reserved_cost=Decimal("0.10"), currency="USD",
        ),
        receipt_verifier=verifier, audit=audit,
        classification_resolver=classification_resolver,
        invocation_guard=invocation_guard,
        circuit_store=circuit_store,
        circuit_account_ref="opaque-account-1" if circuit_store is not None else None,
        circuit_policy=ProviderCircuitPolicy(),
    )
    return runtime, adapter, verifier, guard


def request():
    return SearchRequest(
        request_id="request-1", request_version=1, plan_digest="plan-1",
        queries=(SearchQuery(
            query_id="q-1", query_text="apple exporter Poland",
            language="pl", country_code="PL", country_role="production",
            source_category="company_registry", max_results=5,
        ),),
    )


def test_runtime_recovers_exact_committed_settlement_after_lost_commit_acknowledgement():
    class CommitAcknowledgementLossGuard(FakeUsageGuard):
        def settle(self, *args, **kwargs):
            super().settle(*args, **kwargs)
            raise RuntimeError("database commit acknowledgement lost after commit")

    guard = CommitAcknowledgementLossGuard()
    runtime, adapter, _, _ = make_runtime(guard=guard)
    result = asyncio.run(runtime.execute(
        request(), provider_id="fixture-search", provider_version="1.0",
        business_id="business-1", actor_id="actor-1", task_id="task-ack",
        correlation_id="corr-ack", idempotency_key="attempt-ack",
    ))
    assert adapter.calls == 1
    assert guard.settle_calls == 1
    assert result.settlement.status == UsageReservationStatus.SETTLED
    assert result.usage_receipt is not None
    assert guard.get_reservation(
        result.settlement.reservation_id, business_id="business-1",
    ).status == UsageReservationStatus.SETTLED


def test_runtime_does_not_recover_commit_ack_when_settlement_outbox_identity_mismatches():
    class MismatchedOutboxGuard(FakeUsageGuard):
        def settle(self, *args, **kwargs):
            settled = super().settle(*args, **kwargs)
            event_id = next(iter(self.outbox_events))
            self.outbox_events[event_id]["provider_receipt_ref"] = "different-receipt"
            raise RuntimeError("database commit acknowledgement lost after commit")

    guard = MismatchedOutboxGuard()
    runtime, adapter, _, _ = make_runtime(guard=guard)
    with pytest.raises(ProviderAccountingFailed):
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-ack-mismatch",
            correlation_id="corr-ack-mismatch", idempotency_key="attempt-ack-mismatch",
        ))
    assert adapter.calls == 1
    assert guard.settle_calls == 1


def test_runtime_reserves_query_scaled_units_and_cost_before_provider_invocation():
    profile = SearchUsageProfile(
        policy_id="policy-1", service_id="search-api",
        reserved_units=0, reserved_cost=Decimal("0"), currency="USD",
        reserved_units_per_query=1,
        reserved_cost_per_query=Decimal("0.05"),
        max_queries_per_reservation=25,
    )
    runtime, adapter, verifier, guard = make_runtime(usage_profile=profile)
    first = request().queries[0]
    second = SearchQuery(
        query_id="q-2", query_text="apple exporter Poland",
        language="pl", country_code="PL", country_role="production",
        source_category="company_registry", max_results=5,
    )
    supplied = SearchRequest(
        request_id="request-2", request_version=1, plan_digest="plan-2",
        queries=(first, second),
    )
    asyncio.run(runtime.execute(
        supplied, provider_id="fixture-search", provider_version="1.0",
        business_id="business-1", actor_id="actor-1", task_id="task-2",
        correlation_id="corr-2", idempotency_key="attempt-query-scaled",
    ))
    reservation = next(iter(guard.reservations.values()))
    assert reservation.units == 2
    assert reservation.reserved_cost == Decimal("0.10")
    assert adapter.calls == 1


def test_runtime_requires_trusted_classification_before_provider_resolution_or_reservation():
    runtime, adapter, _, guard = make_runtime(classification_resolver=None)
    with pytest.raises(ResearchSearchInvocationError, match="classification resolver"):
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-1", idempotency_key="attempt-classification-missing",
        ))
    assert adapter.calls == 0
    assert guard.reserve_calls == 0


def test_runtime_rejects_confidential_search_payload_before_provider_invocation():
    resolver = FakeClassificationResolver("business_confidential")
    runtime, adapter, _, guard = make_runtime(classification_resolver=resolver)
    with pytest.raises(ResearchSearchInvocationError, match="PUBLIC-classified"):
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-1", idempotency_key="attempt-classification-confidential",
        ))
    assert len(resolver.calls) == 1
    assert resolver.calls[0][1] == {
        "business_id": "business-1", "actor_id": "actor-1", "task_id": "task-1",
        "provider_id": "fixture-search", "provider_version": "1.0",
        "service_id": "search-api",
    }
    assert adapter.calls == 0
    assert guard.reserve_calls == 0


def test_runtime_reserves_invokes_verifies_and_settles_exact_business_scope():
    runtime, adapter, verifier, guard = make_runtime()
    result = asyncio.run(runtime.execute(
        request(), provider_id="fixture-search", provider_version="1.0",
        business_id="business-1", actor_id="actor-1", task_id="task-1",
        correlation_id="corr-1", idempotency_key="attempt-1",
    ))
    assert adapter.calls == 1
    assert verifier.calls[0][1]["provider_version"] == "1.0"
    assert result.settlement.status == UsageReservationStatus.SETTLED
    assert result.usage_receipt.actual_cost == Decimal("0.02")
    assert guard.reserve_calls == 1 and guard.settle_calls == 1


def test_missing_governed_adapter_method_fails_before_reservation():
    class LegacyAdapter:
        provider_id = "fixture-search"
        provider_version = "1.0"
        def search(self, request):
            raise AssertionError("must not call legacy method")
    runtime, _, _, guard = make_runtime(adapter=LegacyAdapter())
    with pytest.raises(ResearchSearchInvocationError, match="search_with_usage"):
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-1", idempotency_key="attempt-1",
        ))
    assert guard.reserve_calls == 0


def test_unverifiable_usage_evidence_never_settles_or_assumes_zero_cost():
    class RejectingVerifier:
        def verify(self, evidence, **identity):
            raise ValueError("signature not verified")
    runtime, adapter, _, guard = make_runtime(verifier=RejectingVerifier())
    with pytest.raises(ProviderAccountingFailed):
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-1", idempotency_key="attempt-1",
        ))
    assert adapter.calls == 1
    assert guard.reserve_calls == 1 and guard.settle_calls == 0
    reservation = next(iter(guard.reservations.values()))
    assert reservation.status == UsageReservationStatus.RESERVED


def test_invalid_search_response_is_accounted_before_result_rejection():
    runtime, adapter, _, guard = make_runtime(adapter=FakeAdapter(invalid=True))
    with pytest.raises(ResearchSearchInvocationError, match="usage was settled"):
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-1", idempotency_key="attempt-1",
        ))
    assert adapter.calls == 1
    assert guard.settle_calls == 1
    assert next(iter(guard.reservations.values())).status == UsageReservationStatus.SETTLED


def test_registry_rejection_occurs_before_reservation_or_provider_call():
    runtime, adapter, _, guard = make_runtime()
    with pytest.raises(Exception, match="not registered"):
        asyncio.run(runtime.execute(
            request(), provider_id="unknown-provider", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-1", idempotency_key="attempt-1",
        ))
    assert adapter.calls == 0 and guard.reserve_calls == 0

 
def test_runtime_runs_account_rate_guard_before_adapter_outbound_call():
    adapter = FakeAdapter()
    guard_calls = []

    def account_guard(**identity):
        assert adapter.calls == 0
        guard_calls.append(identity)

    runtime, _, _, _ = make_runtime(adapter=adapter, invocation_guard=account_guard)
    asyncio.run(runtime.execute(
        request(), provider_id="fixture-search", provider_version="1.0",
        business_id="business-1", actor_id="actor-1", task_id="task-1",
        correlation_id="corr-1", idempotency_key="attempt-account-rate",
    ))
    assert adapter.calls == 1
    assert len(guard_calls) == 1
    assert guard_calls[0]["provider_id"] == "fixture-search"
    assert guard_calls[0]["service_id"] == "search-api"
    assert guard_calls[0]["attempt_id"].startswith("research-search-attempt:")

 
def test_account_quota_denial_releases_business_usage_before_any_provider_call():
    adapter = FakeAdapter()

    def account_guard(**identity):
        raise ProviderAccountRateLimitExceeded("account daily request limit exhausted")

    runtime, _, _, usage_guard = make_runtime(
        adapter=adapter, invocation_guard=account_guard,
    )
    with pytest.raises(ProviderInvocationNotStarted) as raised:
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-1", idempotency_key="attempt-account-limit-denied",
        ))
    assert isinstance(raised.value.__cause__, ProviderAccountRateLimitExceeded)
    assert adapter.calls == 0
    assert usage_guard.reserve_calls == 1
    assert usage_guard.release_calls == 1
    assert usage_guard.settle_calls == 0



def test_runtime_acquires_account_scoped_circuit_before_usage_reservation_and_closes_on_success():
    circuit = FakeCircuitStore()
    runtime, adapter, _, usage_guard = make_runtime(circuit_store=circuit)
    asyncio.run(runtime.execute(
        request(), provider_id="fixture-search", provider_version="1.0",
        business_id="business-1", actor_id="actor-1", task_id="task-1",
        correlation_id="corr-circuit-success", idempotency_key="attempt-circuit-success",
        occurred_at=NOW,
    ))
    assert [item[0] for item in circuit.calls] == ["acquire", "success"]
    assert circuit.calls[0][1]["account_ref"] == "opaque-account-1"
    assert circuit.calls[0][1]["provider_id"] == "fixture-search"
    assert circuit.calls[0][1]["service_id"] == "search-api"
    assert adapter.calls == 1 and usage_guard.reserve_calls == 1


def test_open_circuit_blocks_before_business_reservation_or_provider_io():
    circuit = FakeCircuitStore(permitted=False)
    runtime, adapter, _, usage_guard = make_runtime(circuit_store=circuit)
    from group_operating_systems.research.search_provider_registry import SearchProviderTemporarilyUnavailable
    with pytest.raises(SearchProviderTemporarilyUnavailable, match="circuit is open"):
        asyncio.run(runtime.execute(
            request(), provider_id="fixture-search", provider_version="1.0",
            business_id="business-1", actor_id="actor-1", task_id="task-1",
            correlation_id="corr-circuit-open", idempotency_key="attempt-circuit-open",
            occurred_at=NOW,
        ))
    assert adapter.calls == 0
    assert usage_guard.reserve_calls == 0
    assert [item[0] for item in circuit.calls] == ["acquire"]
