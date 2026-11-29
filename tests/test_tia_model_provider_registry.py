import asyncio
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import sqlite3

from group_foundation.models import Scope
from ai_group_platform.usage import ProviderUsagePolicy, SQLiteProviderUsageGuard, UsageReservationStatus
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.model_provider_registry import (
    ModelAdapterRegistration,
    ModelAdapterRegistryError,
    ModelProviderAdapterRegistry,
    RoutedLLMRoleExecutor,
    ModelUsageReservationBinding,
)
from tia.agents.model_routing import (
    ConfiguredModelRouter,
    DataClassification,
    ModelRoute,
    ModelTarget,
    NoEligibleModel,
    ModelTier,
)
from tia.agents.model_runtime import (
    AgentPromptSpec,
    ModelResponse,
    ModelUsageReceipt,
    PromptRegistry,
    ValidatedAgentOutput,
)


class FakeAdapter:
    def __init__(self, provider_id, model_id, *, response_provider=None, include_receipt=False, cost="0.01"):
        self.provider_id = provider_id
        self.model_id = model_id
        self.response_provider = response_provider or provider_id
        self.include_receipt = include_receipt
        self.cost = cost
        self.calls = 0

    async def generate(self, request):
        self.calls += 1
        receipt = ModelUsageReceipt(
            provider_id=self.response_provider, model_id=self.model_id,
            provider_request_id="request-" + str(self.calls),
            input_tokens=10, output_tokens=5,
            actual_cost=Decimal(self.cost), currency="USD",
            receipt_reference="receipt-" + str(self.calls),
            issued_at=datetime.now(timezone.utc),
        ) if self.include_receipt else None
        return ModelResponse(
            provider_id=self.response_provider,
            model_id=self.model_id,
            finish_reason="stop",
            output_payload={"candidates": [{"name": "Example Ltd"}]},
            input_tokens=10,
            output_tokens=5,
            latency_ms=20,
            usage_metadata={"request_id": "opaque"},
            usage_receipt=receipt,
        )


class Validator:
    def validate(self, output_contract, payload, *, scope):
        return ValidatedAgentOutput(payload=payload, evidence_ids=("E-1",))


class RoutedProviderRegistryTests(unittest.TestCase):
    def setUp(self):
        now = datetime.now(timezone.utc)
        task = AgentTaskEnvelope(
            task_id="TASK-ROUTED-1",
            role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            correlation_id="corr-1",
            request_id="REQ-1",
            input_contract="DiscoveryProfile",
            input_payload={"product": "test"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="route:1",
            created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(minutes=1),
            requested_capabilities=("approved_source.search",),
        )
        self.context = AgentExecutionContext(
            task, TIA_ROLE_CATALOG.get_role(task.role_id),
            frozenset(task.requested_capabilities),
        )
        self.prompts = PromptRegistry((
            AgentPromptSpec(
                role_id="tia.agent.discovery",
                version="test-1",
                system_instruction="Use supplied sources only.",
                input_contracts=("DiscoveryProfile",),
                output_contracts=("SourcedCandidateSet",),
                data_classification="internal",
            ),
        ))
        self.targets = (
            ModelTarget(
                "target-a", "provider-a", "model-a", ModelTier.LOCAL,
                (DataClassification.INTERNAL,),
            ),
            ModelTarget(
                "target-b", "provider-b", "model-b", ModelTier.LOCAL,
                (DataClassification.INTERNAL,),
            ),
            ModelTarget(
                "target-paid", "provider-paid", "model-paid", ModelTier.PAID,
                (DataClassification.INTERNAL,),
            ),
        )
        self.adapter_a = FakeAdapter("provider-a", "model-a")
        self.adapter_b = FakeAdapter("provider-b", "model-b")
        self.router = ConfiguredModelRouter(
            targets=self.targets,
            routes=(ModelRoute("tia.agent.discovery", "target-a", ("target-b", "target-paid")),),
        )

    def _executor(self, route, registry):
        return RoutedLLMRoleExecutor(
            router=route, registry=registry, validator=Validator(), prompts=self.prompts,
        )

    def test_route_configuration_alone_selects_a_different_registered_adapter(self):
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=lambda: True),
            ModelAdapterRegistration("provider-b", "1.0.0", self.adapter_b, ("model-b",), readiness_check=lambda: True),
        ))
        first = asyncio.run(self._executor(self.router, registry).run(self.context))
        self.assertEqual(first.usage_metadata["model_target_id"], "target-a")
        self.assertEqual(self.adapter_a.calls, 1)
        self.assertEqual(self.adapter_b.calls, 0)

        changed_router = ConfiguredModelRouter(
            targets=self.targets,
            routes=(ModelRoute("tia.agent.discovery", "target-b", ("target-a", "target-paid")),),
        )
        second = asyncio.run(self._executor(changed_router, registry).run(self.context))
        self.assertEqual(second.usage_metadata["model_target_id"], "target-b")
        self.assertEqual(self.adapter_a.calls, 1)
        self.assertEqual(self.adapter_b.calls, 1)

    def test_unregistered_or_incompatible_adapter_is_not_invoked(self):
        registry = ModelProviderAdapterRegistry()
        with self.assertRaises(NoEligibleModel):
            asyncio.run(self._executor(self.router, registry).run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)
        self.assertEqual(self.adapter_b.calls, 0)

    def test_registered_adapter_without_readiness_evidence_is_not_selected(self):
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",)),
        ))
        with self.assertRaises(NoEligibleModel):
            asyncio.run(self._executor(self.router, registry).run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)

    def test_provider_identity_mismatch_is_rejected(self):
        mismatched = FakeAdapter(
            "provider-a", "model-a", response_provider="provider-spoofed",
        )
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", mismatched, ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "identity"):
            asyncio.run(self._executor(self.router, registry).run(self.context))

    def test_governed_execution_reserves_before_call_and_settles_typed_receipt(self):
        db = sqlite3.connect(":memory:")
        try:
            now = datetime.now(timezone.utc)
            guard = SQLiteProviderUsageGuard(db, approval_verifier=lambda policy: True)
            guard.add_policy(ProviderUsagePolicy(
                policy_id="POLICY-A", business_id="BUSINESS-TIA",
                provider_id="provider-paid", service_id="model-inference",
                window_start=now - timedelta(minutes=1),
                window_end=now + timedelta(minutes=5),
                unit_limit=100, spend_limit=Decimal("1.00"),
                paid_usage_approved=True, approval_reference="APR-VALID",
            ))
            adapter = FakeAdapter("provider-paid", "model-paid", include_receipt=True, cost="0.01")
            registry = ModelProviderAdapterRegistry((
                ModelAdapterRegistration("provider-paid", "1.0.0", adapter, ("model-paid",), readiness_check=lambda: True),
            ))
            paid_router = ConfiguredModelRouter(targets=self.targets, routes=(ModelRoute("tia.agent.discovery", "target-paid"),))
            executor = RoutedLLMRoleExecutor(
                router=paid_router, registry=registry, validator=Validator(), prompts=self.prompts,
                usage_guard=guard,
                usage_bindings={"target-paid": ModelUsageReservationBinding(
                    "POLICY-A", "model-inference", 20, Decimal("0.10"), "USD",
                )},
            )
            result = asyncio.run(executor.run(self.context))
            self.assertEqual(adapter.calls, 1)
            self.assertEqual(result.usage_metadata["provider_id"], "provider-paid")
            provider_usage = result.usage_metadata["provider_usage"]
            self.assertEqual(provider_usage["usage_status"], "SETTLED")
            self.assertEqual(provider_usage["provider_receipt_reference"], "receipt-1")
            rows = db.execute("SELECT status,actual_units,actual_cost FROM provider_usage_reservations").fetchall()
            self.assertEqual([tuple(row) for row in rows], [("SETTLED", 15, "0.01")])
        finally:
            db.close()

    def test_governed_execution_requires_typed_receipt_and_retains_reservation(self):
        db = sqlite3.connect(":memory:")
        try:
            now = datetime.now(timezone.utc)
            guard = SQLiteProviderUsageGuard(db, approval_verifier=lambda policy: True)
            guard.add_policy(ProviderUsagePolicy(
                policy_id="POLICY-A", business_id="BUSINESS-TIA",
                provider_id="provider-paid", service_id="model-inference",
                window_start=now - timedelta(minutes=1),
                window_end=now + timedelta(minutes=5),
                unit_limit=100, spend_limit=Decimal("1.00"),
                paid_usage_approved=True, approval_reference="APR-VALID",
            ))
            adapter = FakeAdapter("provider-paid", "model-paid", include_receipt=False)
            registry = ModelProviderAdapterRegistry((
                ModelAdapterRegistration("provider-paid", "1.0.0", adapter, ("model-paid",), readiness_check=lambda: True),
            ))
            paid_router = ConfiguredModelRouter(targets=self.targets, routes=(ModelRoute("tia.agent.discovery", "target-paid"),))
            executor = RoutedLLMRoleExecutor(
                router=paid_router, registry=registry, validator=Validator(), prompts=self.prompts,
                usage_guard=guard,
                usage_bindings={"target-paid": ModelUsageReservationBinding(
                    "POLICY-A", "model-inference", 20, Decimal("0.10"), "USD",
                )},
            )
            from ai_group_platform.provider_execution import ProviderAccountingFailed
            with self.assertRaises(ProviderAccountingFailed):
                asyncio.run(executor.run(self.context))
            row = db.execute("SELECT status FROM provider_usage_reservations").fetchone()
            self.assertEqual(row[0], UsageReservationStatus.RESERVED.value)
        finally:
            db.close()

    def test_paid_route_requires_live_foundation_policy_approval_before_selection(self):
        db = sqlite3.connect(":memory:")
        try:
            now = datetime.now(timezone.utc)
            guard = SQLiteProviderUsageGuard(db, approval_verifier=lambda policy: False)
            guard.add_policy(ProviderUsagePolicy(
                policy_id="POLICY-PAID", business_id="BUSINESS-TIA",
                provider_id="provider-paid", service_id="model-inference",
                window_start=now - timedelta(minutes=1),
                window_end=now + timedelta(minutes=5),
                unit_limit=100, spend_limit=Decimal("1.00"),
                paid_usage_approved=True, approval_reference="APR-REVOKED",
            ))
            paid_adapter = FakeAdapter("provider-paid", "model-paid", include_receipt=True)
            registry = ModelProviderAdapterRegistry((
                ModelAdapterRegistration("provider-paid", "1.0.0", paid_adapter, ("model-paid",), readiness_check=lambda: True),
            ))
            paid_router = ConfiguredModelRouter(
                targets=self.targets,
                routes=(ModelRoute("tia.agent.discovery", "target-paid"),),
            )
            executor = RoutedLLMRoleExecutor(
                router=paid_router, registry=registry, validator=Validator(), prompts=self.prompts,
                usage_guard=guard,
                usage_bindings={"target-paid": ModelUsageReservationBinding(
                    "POLICY-PAID", "model-inference", 20, Decimal("0.10"), "USD",
                )},
            )
            with self.assertRaises(NoEligibleModel):
                asyncio.run(executor.run(self.context))
            self.assertEqual(paid_adapter.calls, 0)
        finally:
            db.close()

    def test_paid_target_is_never_implicitly_selected(self):
        only_paid_router = ConfiguredModelRouter(
            targets=self.targets,
            routes=(ModelRoute("tia.agent.discovery", "target-paid"),),
        )
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-paid", "1.0.0", self.adapter_a, ("model-paid",), readiness_check=lambda: True),
        ))
        with self.assertRaises(NoEligibleModel):
            asyncio.run(self._executor(only_paid_router, registry).run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)


if __name__ == "__main__":
    unittest.main()
