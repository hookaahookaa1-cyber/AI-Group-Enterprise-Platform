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
    PromptRegistry,
    ValidatedAgentOutput,
)


class FakeAdapter:
    def __init__(self, provider_id, model_id, *, response_provider=None):
        self.provider_id = provider_id
        self.model_id = model_id
        self.response_provider = response_provider or provider_id
        self.calls = 0

    async def generate(self, request):
        self.calls += 1
        return ModelResponse(
            provider_id=self.response_provider,
            model_id=self.model_id,
            finish_reason="stop",
            output_payload={"candidates": [{"name": "Example Ltd"}]},
            input_tokens=10,
            output_tokens=5,
            latency_ms=20,
            usage_metadata={"request_id": "opaque"},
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
