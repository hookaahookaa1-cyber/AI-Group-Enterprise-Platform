"""PostgreSQL composition contract for TIA governed Search and usage audit."""
from decimal import Decimal
from types import SimpleNamespace

import pytest

from group_operating_systems.research.search_provider_registry import (
    ResearchSearchProviderRegistry, SearchProviderRegistration,
)
from group_operating_systems.research.search_provider_runtime import SearchUsageProfile
from group_operating_systems.research.exa_search_provider import (
    EXA_PROVIDER_ID, EXA_PROVIDER_VERSION, ExaSearchProviderAdapter,
    exa_lite_search_usage_profile,
)
from tia.postgres_runtime import build_postgres_tia_research_search_runtime


class FakeConnection:
    def cursor(self):
        raise AssertionError("composition must not issue SQL")

    def transaction(self):
        raise AssertionError("composition must not own a transaction")


class FakeFoundationRepository:
    def __init__(self, connection):
        self.connection = connection

    def get_business(self, business_id):
        assert business_id == "BUS-1"
        return SimpleNamespace(group_id="GRP-1", company_id="COMP-1")

    def append_audit(self, event):
        raise AssertionError("audit delivery occurs only when the relay is explicitly run")

    def list_audit_events(self, *, resource_type, resource_id):
        return ()


class FakeSearchAdapter:
    provider_id = "fixture-search"
    provider_version = "1.0"

    def search(self, request):
        raise AssertionError("legacy search() must not be invoked by the governed runtime")

    def search_with_usage(self, request, *, attempt_id):
        raise AssertionError("provider invocation occurs only after explicit runtime execution")


class FakeReceiptVerifier:
    def verify(self, evidence, **identity):
        raise AssertionError("receipt verification occurs only after provider invocation")


class FakeClassificationResolver:
    def resolve(self, request, **identity):
        return "public"


def make_registry(*, enabled=False):
    adapter = FakeSearchAdapter()
    return ResearchSearchProviderRegistry((SearchProviderRegistration(
        provider_id=adapter.provider_id,
        provider_version=adapter.provider_version,
        adapter=adapter,
        capabilities=frozenset({"web_search"}),
        accepted_data_classifications=frozenset({"public"}),
        enabled=enabled,
        ready=enabled,
        health="healthy" if enabled else "unknown",
        conformance_passed=enabled,
    ),))


def make_profile(cost="0"):
    return SearchUsageProfile(
        policy_id="POLICY-SEARCH",
        service_id="search-api",
        reserved_units=1,
        reserved_cost=Decimal(cost),
        currency="USD",
    )


def test_postgres_search_runtime_binds_usage_guard_and_audit_relay_to_exact_foundation_connection():
    connection = FakeConnection()
    foundation = FakeFoundationRepository(connection)
    composed = build_postgres_tia_research_search_runtime(
        connection,
        foundation_repository=foundation,
        registry=make_registry(),
        provider_id="fixture-search",
        provider_version="1.0",
        usage_profile=make_profile(),
        receipt_verifier=FakeReceiptVerifier(),
        classification_resolver=FakeClassificationResolver(),
    )
    assert composed.usage_guard.connection is connection
    assert composed.runtime.usage_guard is composed.usage_guard
    assert composed.runtime.service_id == "search-api"
    assert composed.audit_relay.foundation_repository is foundation
    assert composed.audit_relay.outbox_store is None


def test_postgres_search_composition_does_not_activate_registered_provider():
    connection = FakeConnection()
    registry = make_registry(enabled=False)
    composed = build_postgres_tia_research_search_runtime(
        connection,
        foundation_repository=FakeFoundationRepository(connection),
        registry=registry,
        provider_id="fixture-search",
        provider_version="1.0",
        usage_profile=make_profile(),
        receipt_verifier=FakeReceiptVerifier(),
        classification_resolver=FakeClassificationResolver(),
    )
    assert composed.runtime.usage_guard.connection is connection
    with pytest.raises(ValueError, match="disabled"):
        registry.resolve(provider_id="fixture-search", provider_version="1.0")


def test_postgres_search_composition_rejects_a_separate_foundation_connection():
    with pytest.raises(ValueError, match="share the exact PostgreSQL connection"):
        build_postgres_tia_research_search_runtime(
            FakeConnection(),
            foundation_repository=FakeFoundationRepository(FakeConnection()),
            registry=make_registry(),
            provider_id="fixture-search",
            provider_version="1.0",
            usage_profile=make_profile(),
            receipt_verifier=FakeReceiptVerifier(),
            classification_resolver=FakeClassificationResolver(),
        )


def test_postgres_search_composition_requires_owner_verifier_for_paid_usage():
    connection = FakeConnection()
    with pytest.raises(ValueError, match="non-zero Search usage cost"):
        build_postgres_tia_research_search_runtime(
            connection,
            foundation_repository=FakeFoundationRepository(connection),
            registry=make_registry(),
            provider_id="fixture-search",
            provider_version="1.0",
            usage_profile=make_profile("0.01"),
            receipt_verifier=FakeReceiptVerifier(),
            classification_resolver=FakeClassificationResolver(),
        )


def test_postgres_search_audit_factories_bind_business_attempt_payload_and_verified_receipt():
    connection = FakeConnection()
    composed = build_postgres_tia_research_search_runtime(
        connection,
        foundation_repository=FakeFoundationRepository(connection),
        registry=make_registry(),
        provider_id="fixture-search",
        provider_version="1.0",
        usage_profile=make_profile(),
        receipt_verifier=FakeReceiptVerifier(),
        classification_resolver=FakeClassificationResolver(),
    )
    reservation = composed.runtime._audit.reservation_event(
        reservation_id="RSV-1", business_id="BUS-1", actor_id="EMP-1",
        task_id="TASK-1", correlation_id="CORR-1", provider_id="fixture-search",
        provider_version="1.0", service_id="search-api", request_id="REQ-1",
        plan_digest="PLAN-1", idempotency_key="attempt-1",
        payload_digest="a" * 64, currency="USD",
    )
    assert reservation["event_id"] == "provider-usage-reserved:RSV-1"
    assert reservation["group_id"] == "GRP-1"
    assert reservation["company_id"] == "COMP-1"
    assert reservation["tool_id"] == "tia.research.search"
    assert reservation["payload_digest"] == "a" * 64

    settled = composed.runtime._audit.settlement_event(
        reservation=SimpleNamespace(reservation_id="RSV-1"),
        receipt=SimpleNamespace(
            attempt_id="attempt-1", provider_request_id="PROVIDER-REQ-1",
            provider_receipt_ref="RECEIPT-1", units=1,
            actual_cost=Decimal("0"), cost_basis="PROVIDER_ESTIMATE", currency="USD",
        ),
        business_id="BUS-1", actor_id="EMP-1", task_id="TASK-1",
        correlation_id="CORR-1", provider_id="fixture-search",
        provider_version="1.0", service_id="search-api", request_id="REQ-1",
        plan_digest="PLAN-1", payload_digest="a" * 64,
    )
    assert settled["event_id"] == "provider-usage-settled:RSV-1"
    assert settled["provider_request_id"] == "PROVIDER-REQ-1"
    assert settled["provider_receipt_ref"] == "RECEIPT-1"
    assert settled["outcome"] == "usage_settled"

def test_postgres_composition_requires_owner_cost_verifier_for_exa_starter_credits():
    connection = FakeConnection()
    adapter = ExaSearchProviderAdapter(api_key_provider=lambda: "", enabled=False)
    registry = ResearchSearchProviderRegistry((SearchProviderRegistration(
        provider_id=EXA_PROVIDER_ID, provider_version=EXA_PROVIDER_VERSION,
        adapter=adapter, capabilities=frozenset({"web_search"}),
        accepted_data_classifications=frozenset({"public"}),
        enabled=False, ready=False, health="unknown", conformance_passed=False,
    ),))
    args = dict(
        connection=connection,
        foundation_repository=FakeFoundationRepository(connection),
        registry=registry,
        provider_id=EXA_PROVIDER_ID,
        provider_version=EXA_PROVIDER_VERSION,
        usage_profile=exa_lite_search_usage_profile(policy_id="EXA-FREE-STARTER"),
        receipt_verifier=FakeReceiptVerifier(),
        classification_resolver=FakeClassificationResolver(),
    )
    with pytest.raises(ValueError, match="non-zero Search usage cost"):
        build_postgres_tia_research_search_runtime(**args)
    composed = build_postgres_tia_research_search_runtime(
        **args, paid_usage_approval_verifier=lambda policy: True,
    )
    assert composed.runtime.usage_guard is composed.usage_guard
    assert composed.usage_guard.connection is connection
    assert composed.audit_relay.outbox_store is None



def test_enabled_postgres_search_provider_requires_account_wide_rate_limit_reference():
    connection = FakeConnection()
    with pytest.raises(ValueError, match="account-wide rate-limit reference"):
        build_postgres_tia_research_search_runtime(
            connection,
            foundation_repository=FakeFoundationRepository(connection),
            registry=make_registry(enabled=True),
            provider_id="fixture-search",
            provider_version="1.0",
            usage_profile=make_profile(),
            receipt_verifier=FakeReceiptVerifier(),
            classification_resolver=FakeClassificationResolver(),
        )
