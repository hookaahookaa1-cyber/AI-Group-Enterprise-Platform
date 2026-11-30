import asyncio
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.model_provider_registry import (
    ModelAdapterRegistration,
    ModelAdapterRegistryError,
    ModelProviderAdapterRegistry,
    RoutedLLMRoleExecutor,
)
from tia.agents.model_routing import (
    ConfiguredModelRouter, DataClassification, ModelRoute, ModelTarget,
    NoEligibleModel, ModelTier,
)
from tia.agents.model_runtime import DEFAULT_PROMPTS, ModelResponse, ValidatedAgentOutput


class FakeAdapter:
    def __init__(self, provider_id, model_id, *, response_provider=None):
        self.provider_id = provider_id
        self.model_id = model_id
        self.response_provider = response_provider or provider_id
        self.calls = 0

    async def generate(self, request):
        self.calls += 1
        return ModelResponse(
            provider_id=self.response_provider, model_id=self.model_id,
            finish_reason="stop",
            output_payload={"candidates": [{"name": "Example Ltd"}]},
            input_tokens=12, output_tokens=7, latency_ms=10,
            usage_metadata={"request_id": f"fake-{self.calls}"},
        )


class Validator:
    def validate(self, output_contract, payload, *, scope):
        return ValidatedAgentOutput(payload=payload, evidence_ids=("E-1",))


class TIAProviderRegistryTests(unittest.TestCase):
    def setUp(self):
        now = datetime.now(timezone.utc)
        task = AgentTaskEnvelope(
            task_id="TASK-ROUTED-1", role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            correlation_id="corr-1", request_id="REQ-1",
            input_contract="DiscoveryProfile", input_payload={"product": "test"},
            expected_output_contract="SourcedCandidateSet", idempotency_key="route:1",
            created_at=now - timedelta(seconds=1), deadline_at=now + timedelta(minutes=1),
            requested_capabilities=("approved_source.search",),
        )
        self.context = AgentExecutionContext(
            task, TIA_ROLE_CATALOG.get_role(task.role_id),
            frozenset(task.requested_capabilities),
        )
        self.targets = (
            ModelTarget("target-a", "provider-a", "model-a", ModelTier.LOCAL,
                        (DataClassification.BUSINESS_CONFIDENTIAL,)),
            ModelTarget("target-b", "provider-b", "model-b", ModelTier.LOCAL,
                        (DataClassification.BUSINESS_CONFIDENTIAL,)),
            ModelTarget("target-paid", "provider-paid", "model-paid", ModelTier.PAID,
                        (DataClassification.BUSINESS_CONFIDENTIAL,)),
        )
        self.router = ConfiguredModelRouter(
            targets=self.targets,
            routes=(ModelRoute("tia.agent.discovery", "target-a", ("target-b", "target-paid")),),
        )
        self.adapter_a = FakeAdapter("provider-a", "model-a")
        self.adapter_b = FakeAdapter("provider-b", "model-b")

    def executor(self, router, registry):
        return RoutedLLMRoleExecutor(
            router=router, registry=registry, validator=Validator(), prompts=DEFAULT_PROMPTS,
        )

    def test_registry_snapshot_is_immutable(self):
        registration = ModelAdapterRegistration(
            "provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=lambda: True,
        )
        registry = ModelProviderAdapterRegistry((registration,))
        with self.assertRaises(TypeError):
            registry._registrations[("provider-b", "1.0.0")] = registration
        self.assertIs(registry.resolve(self.targets[0]), registration)

    def test_route_change_selects_different_registered_adapter(self):
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=lambda: True),
            ModelAdapterRegistration("provider-b", "1.0.0", self.adapter_b, ("model-b",), readiness_check=lambda: True),
        ))
        first = asyncio.run(self.executor(self.router, registry).run(self.context))
        self.assertEqual(first.usage_metadata["model_target_id"], "target-a")
        changed = ConfiguredModelRouter(
            targets=self.targets,
            routes=(ModelRoute("tia.agent.discovery", "target-b", ("target-a",)),),
        )
        second = asyncio.run(self.executor(changed, registry).run(self.context))
        self.assertEqual(second.usage_metadata["model_target_id"], "target-b")
        self.assertEqual((self.adapter_a.calls, self.adapter_b.calls), (1, 1))

    def test_missing_readiness_evidence_fails_closed(self):
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",)),
        ))
        with self.assertRaises(NoEligibleModel):
            asyncio.run(self.executor(self.router, registry).run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)

    def test_provider_identity_mismatch_is_rejected(self):
        spoofed = FakeAdapter("provider-a", "model-a", response_provider="spoofed")
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", spoofed, ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "provider response identity"):
            asyncio.run(self.executor(self.router, registry).run(self.context))

    def test_paid_targets_are_never_exposed_by_this_increment(self):
        paid_router = ConfiguredModelRouter(
            targets=self.targets,
            routes=(ModelRoute("tia.agent.discovery", "target-paid"),),
        )
        paid_adapter = FakeAdapter("provider-paid", "model-paid")
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-paid", "1.0.0", paid_adapter, ("model-paid",), readiness_check=lambda: True),
        ))
        with self.assertRaises(NoEligibleModel):
            asyncio.run(self.executor(paid_router, registry).run(self.context))
        self.assertEqual(paid_adapter.calls, 0)

    def test_adapter_contract_version_must_match_target(self):
        target = ModelTarget(
            "versioned", "provider-a", "model-a", ModelTier.LOCAL,
            (DataClassification.BUSINESS_CONFIDENTIAL,), adapter_contract_version="2.0.0",
        )
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaises(ModelAdapterRegistryError):
            registry.resolve(target)


    def test_model_identity_mismatch_is_rejected(self):
        wrong_model = FakeAdapter("provider-a", "different-model")
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", wrong_model, ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "model response identity"):
            asyncio.run(self.executor(self.router, registry).run(self.context))

    def test_readiness_exception_fails_closed_and_fallback_is_selected(self):
        def unavailable():
            raise RuntimeError("health probe failed")
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=unavailable),
            ModelAdapterRegistration("provider-b", "1.0.0", self.adapter_b, ("model-b",), readiness_check=lambda: True),
        ))
        result = asyncio.run(self.executor(self.router, registry).run(self.context))
        self.assertEqual(result.usage_metadata["model_target_id"], "target-b")
        self.assertEqual((self.adapter_a.calls, self.adapter_b.calls), (0, 1))

    def test_missing_required_capability_fails_closed(self):
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration(
                "provider-a", "1.0.0", self.adapter_a, ("model-a",),
                capabilities=("text_generation",), readiness_check=lambda: True,
            ),
        ))
        with self.assertRaises(NoEligibleModel):
            asyncio.run(self.executor(self.router, registry).run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)

    def test_invalid_adapter_response_type_is_rejected(self):
        class InvalidAdapter:
            async def generate(self, request):
                return {"provider_id": "provider-a", "model_id": "model-a"}
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", InvalidAdapter(), ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "invalid response"):
            asyncio.run(self.executor(self.router, registry).run(self.context))

    def test_adapter_cancellation_is_not_swallowed(self):
        class BlockingAdapter:
            async def generate(self, request):
                await asyncio.Event().wait()
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", BlockingAdapter(), ("model-a",), readiness_check=lambda: True),
        ))
        async def run_and_cancel():
            task = asyncio.create_task(self.executor(self.router, registry).run(self.context))
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        asyncio.run(run_and_cancel())


if __name__ == "__main__":
    unittest.main()
