import asyncio
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.secrets import (
    InMemorySecretAccessPolicy, InMemorySecretAuditStore, InMemorySecretStore,
    SecretAccessService, SecretReference,
)
from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.secret_gateway import (
    TIAFoundationSecretGateway, TIASecretAccessDenied, TIASecretGrant,
)
from tia.agents.model_runtime import (
    ModelCancellationAcknowledgement, ModelExecutionTargetBinding, ModelRequest, ModelResponse,
)
from tia.agents.model_secret_adapter import FoundationJITModelAdapter, ModelSecretResolutionError


class FakeFoundationAuthorizer:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    async def authorize_tool(self, context, capability):
        self.calls.append((context.task.task_id, capability, context.task.scope))
        if not self.accepted:
            raise PermissionError("Foundation denied")


class TIAFoundationSecretGatewayTests(unittest.TestCase):
    def setUp(self):
        self.role = TIA_ROLE_CATALOG.get_role("tia.agent.outreach")
        now = datetime.now(timezone.utc)
        self.task = AgentTaskEnvelope(
            task_id="TASK-SECRET-1", role_id=self.role.role_id,
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-1"),
            correlation_id="corr-secret-1", request_id="REQ-1",
            input_contract="ApprovedTradeRequest", input_payload={"request_id": "REQ-1"},
            expected_output_contract="RFQDraft", idempotency_key="task-secret-1",
            created_at=now - timedelta(seconds=1), deadline_at=now + timedelta(minutes=2),
            requested_capabilities=("secret.read",),
        )
        self.context = AgentExecutionContext(self.task, self.role, frozenset({"secret.read"}))
        self.reference = SecretReference("mail/provider-token", "business:BUSINESS-1")
        self.store = InMemorySecretStore()
        self.policy = InMemorySecretAccessPolicy()
        self.audit = InMemorySecretAuditStore()
        self.access = SecretAccessService(self.store, self.policy, self.audit)
        staged = self.store.put_version(self.reference, b"provider-secret")
        self.store.activate_version(self.reference, staged.version_id)
        self.policy.grant(self.role.role_id, self.reference, "secret.read")
        self.authorizer = FakeFoundationAuthorizer()
        self.gateway = TIAFoundationSecretGateway(
            self.access, self.authorizer,
            (TIASecretGrant("mail-provider", self.reference),),
        )

    def test_retrieval_requires_fresh_foundation_check_and_explicit_secret_policy(self):
        material = asyncio.run(self.gateway.retrieve_for_adapter(self.context, "mail-provider"))
        self.assertEqual(b"provider-secret", material.value)
        self.assertEqual([(self.task.task_id, "secret.read", self.task.scope)], self.authorizer.calls)
        self.assertEqual("allowed", self.audit.events[-1].outcome)

    def test_foundation_denial_prevents_secret_store_read(self):
        self.authorizer.accepted = False
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.gateway.retrieve_for_adapter(self.context, "mail-provider"))
        self.assertEqual([], self.audit.events)
        self.assertEqual(1, len(self.authorizer.calls))

    def test_unknown_alias_is_rejected_without_provider_access(self):
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.gateway.retrieve_for_adapter(self.context, "arbitrary-vault-path"))
        self.assertEqual([], self.authorizer.calls)
        self.assertEqual([], self.audit.events)

    def test_cross_business_reference_is_rejected_before_authorization(self):
        other = SecretReference("mail/provider-token", "business:BUSINESS-2")
        gateway = TIAFoundationSecretGateway(
            self.access, self.authorizer, (TIASecretGrant("mail-provider", other),)
        )
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(gateway.retrieve_for_adapter(self.context, "mail-provider"))
        self.assertEqual([], self.authorizer.calls)
        self.assertEqual([], self.audit.events)

    def test_missing_task_capability_is_rejected(self):
        context = AgentExecutionContext(self.task, self.role, frozenset())
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.gateway.retrieve_for_adapter(context, "mail-provider"))
        self.assertEqual([], self.authorizer.calls)

    def test_secret_policy_remains_a_second_deny_by_default_gate(self):
        self.policy._grants.clear()
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.gateway.retrieve_for_adapter(self.context, "mail-provider"))
        self.assertEqual(1, len(self.authorizer.calls))
        self.assertEqual("denied", self.audit.events[-1].outcome)

    def test_model_adapter_resolves_logical_alias_jit_and_keeps_material_out_of_request(self):
        class SecretAwareAdapter:
            def __init__(self):
                self.calls = 0
                self.material = None
                self.request = None

            async def assert_target(self, binding):
                return True

            async def generate_with_secret(self, request, *, secret_material):
                self.calls += 1
                self.material = secret_material
                self.request = request
                return ModelResponse(
                    provider_id="google", model_id="gemini-flash-lite",
                    finish_reason="stop", output_payload={"candidates": []},
                    input_tokens=3, output_tokens=2, latency_ms=1,
                    usage_metadata={"provider_request_id": "provider-request-1"},
                )

            async def cancel(self, attempt_id):
                return ModelCancellationAcknowledgement(True, True)

        adapter = SecretAwareAdapter()
        wrapped = FoundationJITModelAdapter(adapter, self.gateway)
        binding = ModelExecutionTargetBinding(
            target_id="gemini-lite", provider_id="google", model_id="gemini-flash-lite",
            contract_version="1.0.0", capabilities=("structured_output",),
            configuration_identity="configuration-hash",
            provider_account_id="google-account", provider_project_id="google-project",
            quota_scope_id="google-project", api_surface="gemini.generateContent",
            secret_reference_id="mail-provider", requesting_business_id="BUSINESS-1",
        )
        request = ModelRequest(
            task_id=self.task.task_id, role_id=self.task.role_id,
            correlation_id=self.task.correlation_id, system_instruction="Return JSON",
            input_contract="ApprovedTradeRequest", input_payload={"request_id": "REQ-1"},
            constraints=(), output_contract="RFQDraft", max_output_tokens=256,
            deadline_at=self.task.deadline_at, target_binding=binding,
            attempt_id="attempt-1", idempotency_key=self.task.idempotency_key,
        )
        self.assertTrue(asyncio.run(wrapped.assert_target(binding)))
        response = asyncio.run(wrapped.generate(request, execution_context=self.context))
        self.assertEqual(response.provider_id, "google")
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(adapter.material.value, b"provider-secret")
        self.assertIs(adapter.request, request)
        self.assertNotIn(b"provider-secret", repr(request).encode("utf-8"))
        self.assertEqual(self.authorizer.calls, [(self.task.task_id, "secret.read", self.task.scope)])
        self.assertEqual(self.audit.events[-1].outcome, "allowed")

    def test_model_adapter_rejects_unregistered_secret_alias_before_provider_call(self):
        class SecretAwareAdapter:
            def __init__(self):
                self.calls = 0

            async def assert_target(self, binding):
                return True

            async def generate_with_secret(self, request, *, secret_material):
                self.calls += 1
                raise AssertionError("provider must not be called")

            async def cancel(self, attempt_id):
                return ModelCancellationAcknowledgement(True, True)

        adapter = SecretAwareAdapter()
        wrapped = FoundationJITModelAdapter(adapter, self.gateway)
        binding = ModelExecutionTargetBinding(
            target_id="gemini-lite", provider_id="google", model_id="gemini-flash-lite",
            contract_version="1.0.0", capabilities=("structured_output",),
            configuration_identity="configuration-hash", quota_scope_id="google-project",
            api_surface="gemini.generateContent", secret_reference_id="not-registered",
            requesting_business_id="BUSINESS-1",
        )
        request = ModelRequest(
            task_id=self.task.task_id, role_id=self.task.role_id,
            correlation_id=self.task.correlation_id, system_instruction="Return JSON",
            input_contract="ApprovedTradeRequest", input_payload={"request_id": "REQ-1"},
            constraints=(), output_contract="RFQDraft", max_output_tokens=256,
            deadline_at=self.task.deadline_at, target_binding=binding,
            attempt_id="attempt-2", idempotency_key=self.task.idempotency_key,
        )
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(wrapped.generate(request, execution_context=self.context))
        self.assertEqual(adapter.calls, 0)
        self.assertEqual(self.authorizer.calls, [])

    def test_model_adapter_rejects_business_mismatch_before_secret_lookup(self):
        class SecretAwareAdapter:
            def __init__(self):
                self.calls = 0

            async def assert_target(self, binding):
                return True

            async def generate_with_secret(self, request, *, secret_material):
                self.calls += 1
                raise AssertionError("provider must not be called")

            async def cancel(self, attempt_id):
                return ModelCancellationAcknowledgement(True, True)

        adapter = SecretAwareAdapter()
        wrapped = FoundationJITModelAdapter(adapter, self.gateway)
        binding = ModelExecutionTargetBinding(
            target_id="gemini-lite", provider_id="google", model_id="gemini-flash-lite",
            contract_version="1.0.0", capabilities=("structured_output",),
            configuration_identity="configuration-hash", quota_scope_id="google-project",
            api_surface="gemini.generateContent", secret_reference_id="mail-provider",
            requesting_business_id="BUSINESS-OTHER",
        )
        request = ModelRequest(
            task_id=self.task.task_id, role_id=self.task.role_id,
            correlation_id=self.task.correlation_id, system_instruction="Return JSON",
            input_contract="ApprovedTradeRequest", input_payload={"request_id": "REQ-1"},
            constraints=(), output_contract="RFQDraft", max_output_tokens=256,
            deadline_at=self.task.deadline_at, target_binding=binding,
            attempt_id="attempt-3", idempotency_key=self.task.idempotency_key,
        )
        with self.assertRaisesRegex(ModelSecretResolutionError, "Business identity"):
            asyncio.run(wrapped.generate(request, execution_context=self.context))
        self.assertEqual(adapter.calls, 0)
        self.assertEqual(self.authorizer.calls, [])
        self.assertEqual(self.audit.events, [])

    def test_material_is_redacted_and_audit_never_contains_value(self):
        material = asyncio.run(self.gateway.retrieve_for_adapter(self.context, "mail-provider"))
        self.assertNotIn("provider-secret", repr(material))
        self.assertNotIn("provider-secret", repr(self.audit.events))


if __name__ == "__main__":
    unittest.main()
