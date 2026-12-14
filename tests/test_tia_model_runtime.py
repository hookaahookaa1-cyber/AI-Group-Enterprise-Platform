import asyncio
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskStatus
from tia.agents.execution import AgentExecutionContext
from tia.agents.model_routing import DataClassification
from tia.agents.model_runtime import (
    AgentPromptSpec,
    DEFAULT_PROMPTS,
    LLMRoleExecutor,
    ModelResponse,
    ModelUsageReceipt,
    ModelRuntimeError,
    PromptRegistry,
    ValidatedAgentOutput,
)


class FakeModelAdapter:
    def __init__(self, response):
        self.response = response
        self.requests = []
        self.execution_contexts = []

    async def generate(self, request, *, execution_context):
        self.requests.append(request)
        self.execution_contexts.append(execution_context)
        return self.response


class TestTaskClassificationResolver:
    def resolve(self, task):
        return task.data_classification


class FakeOutputValidator:
    def __init__(self):
        self.calls = []

    def validate(self, output_contract, payload, *, scope):
        self.calls.append((output_contract, dict(payload), scope))
        return ValidatedAgentOutput(
            payload=payload,
            evidence_ids=("EVIDENCE-1",),
            warnings=("independent corroboration pending",),
        )


class TIAModelRuntimeTests(unittest.TestCase):
    def _context(self):
        now = datetime.now(timezone.utc)
        task = AgentTaskEnvelope(
            task_id="TASK-MODEL-1", role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            correlation_id="corr-model-1", request_id="REQ-1",
            input_contract="DiscoveryProfile",
            input_payload={"product": "crude fish oil", "countries": ["Peru", "Morocco"]},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="model:REQ-1:1", created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(minutes=2),
            requested_capabilities=("approved_source.search",),
        )
        role = TIA_ROLE_CATALOG.get_role(task.role_id)
        return AgentExecutionContext(task, role, frozenset(task.requested_capabilities))

    def _response(self, *, finish_reason="stop"):
        return ModelResponse(
            provider_id="test-provider", model_id="test-model-v1",
            finish_reason=finish_reason,
            output_payload={"candidates": [{"name": "Example Ltd", "evidence_ids": ["EVIDENCE-1"]}]},
            input_tokens=120, output_tokens=45, latency_ms=230,
            usage_metadata={"provider_request_id": "req-opaque-1"},
            warnings=("model confidence is not verification",),
        )

    def test_default_prompt_registry_covers_all_seven_roles(self):
        self.assertEqual(len(DEFAULT_PROMPTS.list_specs()), 7)
        for role in TIA_ROLE_CATALOG.list_roles():
            prompt = DEFAULT_PROMPTS.get(role.role_id)
            self.assertTrue(set(prompt.input_contracts).issubset(role.input_contracts))
            self.assertTrue(set(prompt.output_contracts).issubset(role.output_contracts))
            self.assertTrue(prompt.version)

    def test_executor_builds_provider_neutral_request_and_validates_output(self):
        context = self._context()
        adapter = FakeModelAdapter(self._response())
        validator = FakeOutputValidator()
        executor = LLMRoleExecutor(adapter, validator, DEFAULT_PROMPTS)
        result = asyncio.run(executor.run(context))
        self.assertEqual(result.status, AgentTaskStatus.SUCCEEDED)
        self.assertEqual(result.evidence_ids, ("EVIDENCE-1",))
        self.assertEqual(result.warnings, ("model confidence is not verification", "independent corroboration pending"))
        self.assertEqual(result.usage_metadata["provider_id"], "test-provider")
        self.assertEqual(result.usage_metadata["input_tokens"], 120)
        request = adapter.requests[0]
        self.assertEqual(request.role_id, "tia.agent.discovery")
        self.assertIs(adapter.execution_contexts[0], context)
        self.assertEqual(request.output_contract, "SourcedCandidateSet")
        self.assertEqual(request.data_classification, DataClassification.BUSINESS_CONFIDENTIAL)
        self.assertIn("search snippet is not verification", request.system_instruction)
        self.assertFalse(hasattr(request, "api_key"))
        self.assertFalse(hasattr(request, "tools"))
        self.assertEqual(validator.calls[0][2], context.task.scope)

    def test_effective_classification_is_most_restrictive_of_task_and_prompt(self):
        context = self._context()
        internal_prompt = AgentPromptSpec(
            role_id=context.role.role_id, version="1.0.0", system_instruction="Generic internal-only instruction",
            input_contracts=("DiscoveryProfile",), output_contracts=("SourcedCandidateSet",),
            data_classification=DataClassification.INTERNAL,
        )
        task = __import__("dataclasses").replace(
            context.task, data_classification=DataClassification.PUBLIC,
        )
        context = AgentExecutionContext(task, context.role, context.authorized_capabilities)
        adapter = FakeModelAdapter(self._response())
        asyncio.run(LLMRoleExecutor(
            adapter, FakeOutputValidator(), PromptRegistry((internal_prompt,)),
            classification_resolver=TestTaskClassificationResolver(),
        ).run(context))
        self.assertEqual(adapter.requests[0].data_classification, DataClassification.INTERNAL)

    def test_default_resolver_fails_closed_even_when_task_claims_public(self):
        context = self._context()
        task = __import__("dataclasses").replace(context.task, data_classification=DataClassification.PUBLIC)
        context = AgentExecutionContext(task, context.role, context.authorized_capabilities)
        internal_prompt = AgentPromptSpec(
            role_id=context.role.role_id, version="1.0.0", system_instruction="Generic internal-only instruction",
            input_contracts=("DiscoveryProfile",), output_contracts=("SourcedCandidateSet",),
            data_classification=DataClassification.INTERNAL,
        )
        adapter = FakeModelAdapter(self._response())
        asyncio.run(LLMRoleExecutor(adapter, FakeOutputValidator(), PromptRegistry((internal_prompt,))).run(context))
        self.assertEqual(adapter.requests[0].data_classification, DataClassification.BUSINESS_CONFIDENTIAL)

    def test_internal_prompt_cannot_lower_confidential_task_classification(self):
        context = self._context()
        internal_prompt = AgentPromptSpec(
            role_id=context.role.role_id, version="1.0.0", system_instruction="Generic internal-only instruction",
            input_contracts=("DiscoveryProfile",), output_contracts=("SourcedCandidateSet",),
            data_classification=DataClassification.INTERNAL,
        )
        adapter = FakeModelAdapter(self._response())
        asyncio.run(LLMRoleExecutor(adapter, FakeOutputValidator(), PromptRegistry((internal_prompt,))).run(context))
        self.assertEqual(adapter.requests[0].data_classification, DataClassification.BUSINESS_CONFIDENTIAL)

    def test_incomplete_model_response_is_rejected(self):
        executor = LLMRoleExecutor(FakeModelAdapter(self._response(finish_reason="length")), FakeOutputValidator(), DEFAULT_PROMPTS)
        with self.assertRaisesRegex(ModelRuntimeError, "incomplete"):
            asyncio.run(executor.run(self._context()))

    def test_active_prompt_must_support_task_contracts(self):
        context = self._context()
        role = context.role
        prompt = AgentPromptSpec(
            role_id=role.role_id, version="1.0.0", system_instruction="Test instruction",
            input_contracts=("DiscoveryProfile",), output_contracts=("MatchRationale",),
        )
        executor = LLMRoleExecutor(FakeModelAdapter(self._response()), FakeOutputValidator(), PromptRegistry((prompt,)))
        with self.assertRaisesRegex(ModelRuntimeError, "output contract"):
            asyncio.run(executor.run(context))

    def test_model_response_rejects_negative_usage(self):
        with self.assertRaisesRegex(ValueError, "input_tokens"):
            ModelResponse(
                "provider", "model", "stop", {}, -1, 0, 0, {},
            )


    def test_model_usage_receipt_is_typed_and_bound_to_response_identity_and_tokens(self):
        receipt = ModelUsageReceipt(
            provider_id="test-provider", model_id="test-model-v1",
            provider_request_id="request-1", input_tokens=120, output_tokens=45,
            actual_cost="0.0123", currency="USD", receipt_reference="receipt-1",
            issued_at=datetime.now(timezone.utc),
        )
        response = ModelResponse(
            provider_id="test-provider", model_id="test-model-v1",
            finish_reason="stop", output_payload={}, input_tokens=120,
            output_tokens=45, latency_ms=1,
            usage_metadata={"provider_request_id": "request-1"}, usage_receipt=receipt,
        )
        self.assertEqual(response.usage_receipt.actual_cost, "0.0123")
        with self.assertRaisesRegex(ValueError, "request identity"):
            ModelResponse(
                provider_id="test-provider", model_id="test-model-v1",
                finish_reason="stop", output_payload={}, input_tokens=120,
                output_tokens=45, latency_ms=1,
                usage_metadata={"provider_request_id": "different-request"}, usage_receipt=receipt,
            )
        with self.assertRaisesRegex(ValueError, "provider/model identity"):
            ModelResponse(
                provider_id="spoofed", model_id="test-model-v1",
                finish_reason="stop", output_payload={}, input_tokens=120,
                output_tokens=45, latency_ms=1,
                usage_metadata={"provider_request_id": "request-1"}, usage_receipt=receipt,
            )
        with self.assertRaisesRegex(ValueError, "token counts"):
            ModelResponse(
                provider_id="test-provider", model_id="test-model-v1",
                finish_reason="stop", output_payload={}, input_tokens=121,
                output_tokens=45, latency_ms=1, usage_metadata={}, usage_receipt=receipt,
            )

    def test_executor_preserves_receipt_as_untrusted_diagnostic_metadata(self):
        context = self._context()
        receipt = ModelUsageReceipt(
            provider_id="test-provider", model_id="test-model-v1",
            provider_request_id="request-1", input_tokens=120, output_tokens=45,
            actual_cost="0.0123", currency="USD", receipt_reference="receipt-1",
            issued_at=datetime.now(timezone.utc),
        )
        response = ModelResponse(
            provider_id="test-provider", model_id="test-model-v1",
            finish_reason="stop",
            output_payload={"candidates": [{"name": "Example Ltd", "evidence_ids": ["EVIDENCE-1"]}]},
            input_tokens=120, output_tokens=45, latency_ms=10,
            usage_metadata={"provider_request_id": "request-1"}, usage_receipt=receipt,
        )
        result = asyncio.run(LLMRoleExecutor(
            FakeModelAdapter(response), FakeOutputValidator(), DEFAULT_PROMPTS,
        ).run(context))
        self.assertEqual(result.usage_metadata["usage_receipt"]["provider_request_id"], "request-1")
        self.assertEqual(result.usage_metadata["usage_receipt"]["actual_cost"], "0.0123")
        self.assertEqual(
            result.usage_metadata["usage_receipt_trust"],
            "unverified_adapter_reported_diagnostic_only",
        )

    def test_model_usage_receipt_rejects_invalid_cost_and_naive_timestamp(self):
        with self.assertRaisesRegex(ValueError, "actual_cost"):
            ModelUsageReceipt(
                "provider", "model", "request", 1, 1, "-0.01",
                "USD", "receipt", datetime.now(timezone.utc),
            )
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            ModelUsageReceipt(
                "provider", "model", "request", 1, 1, "0.01",
                "USD", "receipt", datetime.now(),
            )


if __name__ == "__main__":
    unittest.main()
