import asyncio
import sqlite3
import unittest
from group_foundation.secrets import SecretMaterial, SecretReference
from datetime import datetime, timedelta, timezone
from dataclasses import replace

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext, AgentExecutionDeferred
from tia.agents.recovery import AgentExecutionPolicy, AgentEffectClass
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
from tia.agents.model_runtime import DEFAULT_PROMPTS, PUBLIC_RESEARCH_PROMPTS, ModelResponse, PromptRegistry, ValidatedAgentOutput
from tia.agents.model_invocation_ledger import (
    ModelInvocationReconciliationRequired, SQLiteModelInvocationLedger,
)
from tia.agents.model_runtime import ModelCancellationAcknowledgement, ModelExecutionTargetBinding
from tia.agents.model_usage_governance import (
    ModelUsagePolicy, ModelUsageReservationStatus, ModelUsageQuotaExceeded,
    SQLiteModelUsageGuard,
)
from tia.agents.model_provider_registry import ModelAdapterExecutionTimeout
from tia.agents.gemini_model_adapter import (
    GEMINI_FREE_MODEL_IDS, GEMINI_INTERACTIONS_API_SURFACE, GEMINI_INTERACTIONS_URL,
)
from tia.agents.gemini_provider_registration import build_gemini_interactions_registration
from tia.agents.task_payload_provenance import TaskPayloadProvenanceError
from tia.agents.task_payload_provenance_attestor import (
    TaskPayloadEvidencePlan,
    TaskPayloadFieldPlan,
    TaskPayloadProvenancePlan,
    build_d03_task_payload_classification_resolver,
)
from tia.agents.task_payload_classification import canonical_payload_digest


class FakeAdapter:
    def __init__(self, provider_id, model_id, *, response_provider=None, accept_target=True,
                 cancellation=None):
        self.provider_id = provider_id
        self.model_id = model_id
        self.response_provider = response_provider or provider_id
        self.accept_target = accept_target
        self.cancellation = cancellation or ModelCancellationAcknowledgement(False)
        self.calls = 0
        self.events = []
        self.binding = None
        self.requests = []
        self.execution_contexts = []

    async def assert_target(self, binding):
        self.events.append("assert_target")
        self.binding = binding
        return self.accept_target

    async def generate(self, request, *, execution_context):
        self.execution_contexts.append(execution_context)
        self.events.append("generate")
        self.calls += 1
        self.requests.append(request)
        return ModelResponse(
            provider_id=self.response_provider, model_id=self.model_id,
            finish_reason="stop",
            output_payload={"candidates": [{"name": "Example Ltd"}]},
            input_tokens=12, output_tokens=7, latency_ms=10,
            usage_metadata={"provider_request_id": f"fake-{self.calls}"},
        )

    async def cancel(self, attempt_id):
        self.events.append("cancel")
        return self.cancellation


class Validator:
    def validate(self, output_contract, payload, *, scope):
        return ValidatedAgentOutput(payload=payload, evidence_ids=("E-1",))

class StaticAttemptLeaseValidator:
    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation, *, now=None):
        return True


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
                        (DataClassification.BUSINESS_CONFIDENTIAL,),
                        provider_account_id="account-a", provider_project_id="project-a",
                        quota_scope_id="quota-a", api_surface="provider.generate",
                        secret_reference_id="secret://group/test/provider-a"),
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
        self.db = sqlite3.connect(":memory:")
        self.ledger = SQLiteModelInvocationLedger(self.db)

    def tearDown(self):
        self.db.close()

    def executor(self, router, registry):
        return RoutedLLMRoleExecutor(
            router=router, registry=registry, validator=Validator(), prompts=DEFAULT_PROMPTS,
            invocation_ledger=self.ledger,
        )

    def _governed_executor(self, *, adapter=None, policy_limit=2, readiness=None):
        now = datetime.now(timezone.utc)
        guard = SQLiteModelUsageGuard(self.db)
        guard.add_policy(ModelUsagePolicy(
            policy_id="MODEL-POLICY-A", group_id="GROUP-1", company_id="COMPANY-1",
            business_id="BUSINESS-TIA", provider_id="provider-a", model_id="model-a",
            window_start=now-timedelta(minutes=1), window_end=now+timedelta(hours=1),
            invocation_limit=policy_limit,
        ))
        selected_adapter = adapter or self.adapter_a
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration(
                "provider-a", "1.0.0", selected_adapter, ("model-a",),
                readiness_check=readiness or (lambda: True),
            ),
        ))
        executor = RoutedLLMRoleExecutor(
            router=self.router, registry=registry, validator=Validator(), prompts=DEFAULT_PROMPTS,
            invocation_ledger=self.ledger, model_usage_guard=guard,
            model_usage_policy_ids={("BUSINESS-TIA","provider-a","model-a"):"MODEL-POLICY-A"},
        )
        return executor, guard

    def test_d03_provenance_denial_blocks_before_model_adapter_and_invocation_ledger(self):
        now = datetime.now(timezone.utc)
        task = self.context.task
        plan = TaskPayloadProvenancePlan(
            plan_ref="plan-pre-provider-denial",
            planner_id="trusted-intake-planner-v1",
            task_id=task.task_id,
            request_id=task.request_id,
            role_id=task.role_id,
            input_contract=task.input_contract,
            scope=task.scope,
            payload_sha256=canonical_payload_digest(task.input_payload),
            issued_at=now - timedelta(seconds=10),
            expires_at=now + timedelta(minutes=2),
            field_plans=(
                TaskPayloadFieldPlan(
                    payload_path="/product",
                    source_id="SRC-1",
                    source_version=1,
                    project_id="PROJ-1",
                    evidence=(
                        TaskPayloadEvidencePlan(
                            "EVD-1", 1, "object://d03/evidence/1", "a" * 64,
                        ),
                    ),
                    classification=DataClassification.PUBLIC,
                ),
            
            mapping_set_id="TEST-MAPPING-SET",
            mapping_set_version=1,
            mapping_set_digest="c" * 64,
            parent_signal_version=1,
            parent_request_version=1,
            classification_policy_id="DEC-TIA-WP2-WP3-CLASSIFICATION-001",
            classification_policy_version="1",
            source_policy_receipts_digest="d" * 64,),
        )

        class PlanProvider:
            def plan_task_payload(self, received_task):
                self.asserted_task = received_task
                return plan

        class ContextProvider:
            def context_for_task(self, received_task, *, execution_context=None):
                return object()

            def close_context(self, context):
                return None

        class DenyingD03ResearchService:
            def read_model_processing_evidence_object(self, context, **kwargs):
                raise TaskPayloadProvenanceError("D03 transfer or evidence read-back denied")

            def read_model_processing_evidence_objects(self, context, **kwargs):
                raise TaskPayloadProvenanceError("D03 transfer or evidence read-back denied")

        resolver = build_d03_task_payload_classification_resolver(
            plan_provider=PlanProvider(),
            context_provider=ContextProvider(),
            research_application_service=DenyingD03ResearchService(),
            attestor_id="tia-d03-provenance-attestor-v1",
            clock=lambda: now,
        )
        registry = ModelProviderAdapterRegistry((ModelAdapterRegistration(
            "provider-a", "1.0.0", self.adapter_a, ("model-a",),
            readiness_check=lambda: True,
        ),))
        executor = RoutedLLMRoleExecutor(
            router=self.router, registry=registry, validator=Validator(),
            prompts=DEFAULT_PROMPTS, invocation_ledger=self.ledger,
            classification_resolver=resolver,
        )
        with self.assertRaises(ModelAdapterRegistryError):
            asyncio.run(executor.run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM tia_model_invocations").fetchone()[0],
            0,
        )

    def test_routed_executor_composes_explicit_task_classification_resolver(self):
        target = ModelTarget(
            "target-internal", "provider-a", "model-a", ModelTier.LOCAL,
            (DataClassification.INTERNAL,),
        )
        router = ConfiguredModelRouter(
            targets=(target,), routes=(ModelRoute("tia.agent.discovery", "target-internal"),),
        )
        registry = ModelProviderAdapterRegistry((ModelAdapterRegistration(
            "provider-a", "1.0.0", self.adapter_a, ("model-a",),
            readiness_check=lambda: True,
        ),))
        prompt = replace(
            DEFAULT_PROMPTS.get("tia.agent.discovery"),
            data_classification=DataClassification.INTERNAL,
        )
        task = replace(self.context.task, data_classification=DataClassification.INTERNAL)
        context = replace(self.context, task=task)
        class TrustedTestResolver:
            def resolve(self, task):
                return DataClassification.INTERNAL
        executor = RoutedLLMRoleExecutor(
            router=router, registry=registry, validator=Validator(),
            prompts=PromptRegistry((prompt,)), invocation_ledger=self.ledger,
            classification_resolver=TrustedTestResolver(),
        )
        asyncio.run(executor.run(context))
        self.assertEqual(self.adapter_a.calls, 1)
        self.assertEqual(self.adapter_a.requests[0].data_classification, DataClassification.INTERNAL)

    def test_routed_executor_default_resolver_still_blocks_free_eligible_prompt(self):
        target = ModelTarget(
            "target-internal", "provider-a", "model-a", ModelTier.LOCAL,
            (DataClassification.INTERNAL,),
        )
        router = ConfiguredModelRouter(
            targets=(target,), routes=(ModelRoute("tia.agent.discovery", "target-internal"),),
        )
        registry = ModelProviderAdapterRegistry((ModelAdapterRegistration(
            "provider-a", "1.0.0", self.adapter_a, ("model-a",),
            readiness_check=lambda: True,
        ),))
        prompt = replace(
            DEFAULT_PROMPTS.get("tia.agent.discovery"),
            data_classification=DataClassification.INTERNAL,
        )
        task = replace(self.context.task, data_classification=DataClassification.INTERNAL)
        context = replace(self.context, task=task)
        executor = RoutedLLMRoleExecutor(
            router=router, registry=registry, validator=Validator(),
            prompts=PromptRegistry((prompt,)), invocation_ledger=self.ledger,
        )
        with self.assertRaises(NoEligibleModel):
            asyncio.run(executor.run(context))
        self.assertEqual(self.adapter_a.calls, 0)

    def test_public_research_prompt_routes_to_free_only_with_trusted_public_classification(self):
        target = ModelTarget(
            "gemini-free-public", "provider-a", "model-a", ModelTier.FREE,
            (DataClassification.PUBLIC,),
            provider_account_id="google-account",
            provider_project_id="google-project",
            quota_scope_id="google-project",
            api_surface="gemini.interactions.create",
            secret_reference_id="secret://business/tia/google-gemini",
        )
        router = ConfiguredModelRouter(
            targets=(target,), routes=(ModelRoute("tia.agent.discovery", "gemini-free-public"),),
        )
        registry = ModelProviderAdapterRegistry((ModelAdapterRegistration(
            "provider-a", "1.0.0", self.adapter_a, ("model-a",),
            readiness_check=lambda: True,
        ),))
        task = replace(self.context.task, data_classification=DataClassification.PUBLIC)
        context = replace(self.context, task=task)
        class TrustedPublicTestResolver:
            def resolve(self, task):
                return DataClassification.PUBLIC
        executor = RoutedLLMRoleExecutor(
            router=router, registry=registry, validator=Validator(),
            prompts=PUBLIC_RESEARCH_PROMPTS, invocation_ledger=self.ledger,
            classification_resolver=TrustedPublicTestResolver(),
        )
        asyncio.run(executor.run(context))
        self.assertEqual(self.adapter_a.calls, 1)
        self.assertEqual(self.adapter_a.requests[0].data_classification, DataClassification.PUBLIC)
        self.assertEqual(self.adapter_a.binding.api_surface, "gemini.interactions.create")

    def test_public_research_prompt_does_not_bypass_fail_closed_default_resolver(self):
        target = ModelTarget(
            "gemini-free-public", "provider-a", "model-a", ModelTier.FREE,
            (DataClassification.PUBLIC,),
            provider_account_id="google-account",
            provider_project_id="google-project",
            quota_scope_id="google-project",
            api_surface="gemini.interactions.create",
            secret_reference_id="secret://business/tia/google-gemini",
        )
        router = ConfiguredModelRouter(
            targets=(target,), routes=(ModelRoute("tia.agent.discovery", "gemini-free-public"),),
        )
        registry = ModelProviderAdapterRegistry((ModelAdapterRegistration(
            "provider-a", "1.0.0", self.adapter_a, ("model-a",),
            readiness_check=lambda: True,
        ),))
        task = replace(self.context.task, data_classification=DataClassification.PUBLIC)
        context = replace(self.context, task=task)
        executor = RoutedLLMRoleExecutor(
            router=router, registry=registry, validator=Validator(),
            prompts=PUBLIC_RESEARCH_PROMPTS, invocation_ledger=self.ledger,
        )
        with self.assertRaises(NoEligibleModel):
            asyncio.run(executor.run(context))
        self.assertEqual(self.adapter_a.calls, 0)

    def test_policy_bound_model_execution_fails_closed_until_usage_audit_binds_worker(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=(self.context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        context = replace(
            self.context,
            task=replace(self.context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-1",
            fencing_generation=1, lease_validator=object(),
        )
        registry = ModelProviderAdapterRegistry((ModelAdapterRegistration(
            provider_id="provider-a", contract_version="v1", adapter=self.adapter_a,
            supported_model_ids=("model-a",), capabilities=("structured_output",),
        ),))
        executor = self.executor(self.router, registry)
        with self.assertRaises(AgentExecutionDeferred):
            asyncio.run(executor.run(context))
        self.assertEqual(self.adapter_a.calls, 0)

    def test_policy_bound_model_usage_is_pinned_to_exact_worker_and_task_attempt(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=(self.context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(self.context.task, execution_policy=policy)
        context = replace(
            self.context, task=task, worker_id="EMP-PRIMARY",
            attempt_id="task-claim-17", fencing_generation=1, lease_validator=StaticAttemptLeaseValidator(),
            worker_identity_verified=True,
        )
        executor, guard = self._governed_executor(policy_limit=2)
        result = asyncio.run(executor.run(context))
        model_attempt_id = result.usage_metadata["model_invocation_attempt_id"]
        reservation = guard.get_reservation(model_attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(reservation.worker_id, "EMP-PRIMARY")
        self.assertEqual(reservation.task_attempt_id, "task-claim-17")
        row = self.db.execute(
            "SELECT worker_id,task_attempt_id FROM tia_model_usage_audit_outbox WHERE reservation_id=?",
            (model_attempt_id,),
        ).fetchone()
        self.assertEqual(tuple(row), ("EMP-PRIMARY", "task-claim-17"))

    def test_policy_bound_model_usage_accepts_only_approved_alternate_worker(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(self.context.task, execution_policy=policy)
        context = replace(
            self.context, task=task, worker_id="EMP-ALTERNATE",
            attempt_id="alternate-attempt-17", fencing_generation=1,
            lease_validator=StaticAttemptLeaseValidator(), worker_identity_verified=True,
        )
        executor, guard = self._governed_executor(policy_limit=2)
        result = asyncio.run(executor.run(context))
        model_attempt_id = result.usage_metadata["model_invocation_attempt_id"]
        reservation = guard.get_reservation(model_attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(reservation.worker_id, "EMP-ALTERNATE")
        self.assertEqual(reservation.task_attempt_id, "alternate-attempt-17")

    def test_routed_model_execution_reserves_and_counts_business_invocation(self):
        executor, guard = self._governed_executor()
        result = asyncio.run(executor.run(self.context))
        attempt_id = result.usage_metadata["model_invocation_attempt_id"]
        reservation = guard.get_reservation(attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(reservation.status, ModelUsageReservationStatus.COUNTED)
        snapshot = guard.snapshot("MODEL-POLICY-A", business_id="BUSINESS-TIA")
        self.assertEqual(snapshot.invocations_committed, 1)
        self.assertEqual(snapshot.invocations_remaining, 1)

    def test_model_timeout_after_adapter_entry_retains_quota_as_uncertain(self):
        class BlockingAdapter(FakeAdapter):
            async def generate(self, request, *, execution_context):
                self.calls += 1
                await asyncio.Event().wait()

        adapter = BlockingAdapter("provider-a", "model-a")
        executor, guard = self._governed_executor(adapter=adapter, policy_limit=1)
        deadline_task = replace(
            self.context.task, deadline_at=datetime.now(timezone.utc)+timedelta(milliseconds=30),
        )
        with self.assertRaises(ModelAdapterExecutionTimeout):
            asyncio.run(executor.run(replace(self.context, task=deadline_task)))
        attempt = self.ledger.list_attempts(
            task_id=self.context.task.task_id, task_idempotency_key=self.context.task.idempotency_key,
        )[0]
        reservation = guard.get_reservation(attempt.attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(attempt.status, "outcome_uncertain")
        self.assertEqual(reservation.status, ModelUsageReservationStatus.OUTCOME_UNCERTAIN)
        self.assertEqual(
            guard.snapshot("MODEL-POLICY-A", business_id="BUSINESS-TIA").invocations_committed, 1,
        )

    def test_confirmed_pre_execution_cancellation_releases_model_quota(self):
        class ConfirmingAdapter(FakeAdapter):
            async def generate(self, request, *, execution_context):
                self.calls += 1
                await asyncio.Event().wait()

            async def cancel(self, attempt_id):
                return ModelCancellationAcknowledgement(True, True)

        adapter = ConfirmingAdapter("provider-a", "model-a")
        executor, guard = self._governed_executor(adapter=adapter, policy_limit=1)
        deadline_task = replace(
            self.context.task, deadline_at=datetime.now(timezone.utc)+timedelta(milliseconds=30),
        )
        with self.assertRaises(ModelAdapterExecutionTimeout):
            asyncio.run(executor.run(replace(self.context, task=deadline_task)))
        attempt = self.ledger.list_attempts(
            task_id=self.context.task.task_id, task_idempotency_key=self.context.task.idempotency_key,
        )[0]
        reservation = guard.get_reservation(attempt.attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(attempt.status, "cancelled_not_executed")
        self.assertEqual(reservation.status, ModelUsageReservationStatus.RELEASED)
        self.assertEqual(
            guard.snapshot("MODEL-POLICY-A", business_id="BUSINESS-TIA").invocations_committed, 0,
        )

    def test_unready_model_target_does_not_reserve_quota(self):
        executor, guard = self._governed_executor(readiness=lambda: False)
        with self.assertRaises(NoEligibleModel):
            asyncio.run(executor.run(self.context))
        self.assertEqual(
            guard.snapshot("MODEL-POLICY-A", business_id="BUSINESS-TIA").invocations_committed, 0,
        )
        self.assertEqual(self.adapter_a.calls, 0)

    def test_quota_exhaustion_prevents_adapter_entry_and_marks_pre_execution_failure(self):
        executor, guard = self._governed_executor(policy_limit=1)
        guard.reserve(
            policy_id="MODEL-POLICY-A", group_id="GROUP-1", company_id="COMPANY-1",
            business_id="BUSINESS-TIA", provider_id="provider-a", model_id="model-a",
            target_tier="local", task_id="TASK-OTHER", correlation_id="corr-other",
            idempotency_key="already-used", reservation_id="already-used",
            occurred_at=datetime.now(timezone.utc), actor_role_id="tia.agent.discovery", target_id="target-a", contract_version="1.0.0",
        )
        guard.count_invocation("already-used", business_id="BUSINESS-TIA")
        with self.assertRaises(ModelUsageQuotaExceeded):
            asyncio.run(executor.run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)
        attempt = self.ledger.list_attempts(
            task_id=self.context.task.task_id, task_idempotency_key=self.context.task.idempotency_key,
        )[0]
        self.assertEqual(attempt.status, "failed_before_execution")

    def test_missing_business_provider_model_policy_fails_before_attempt_creation(self):
        guard = SQLiteModelUsageGuard(self.db)
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a","1.0.0",self.adapter_a,("model-a",),readiness_check=lambda:True),
        ))
        executor = RoutedLLMRoleExecutor(
            router=self.router, registry=registry, validator=Validator(), prompts=DEFAULT_PROMPTS,
            invocation_ledger=self.ledger, model_usage_guard=guard, model_usage_policy_ids={},
        )
        with self.assertRaisesRegex(Exception, "no exact Business/provider/model"):
            asyncio.run(executor.run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)
        self.assertEqual(self.ledger.list_attempts(
            task_id=self.context.task.task_id, task_idempotency_key=self.context.task.idempotency_key,
        ), ())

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
        second_task = replace(
            self.context.task, task_id="TASK-ROUTED-2", idempotency_key="route:2",
        )
        second_context = replace(self.context, task=second_task)
        second = asyncio.run(self.executor(changed, registry).run(second_context))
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

    def test_free_external_target_requires_provider_execution_identity(self):
        target = ModelTarget(
            "free-target", "provider-free", "model-free", ModelTier.FREE,
            (DataClassification.PUBLIC,),
        )
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-free", "1.0.0", self.adapter_a, ("model-free",), readiness_check=lambda: True),
        ))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "quota scope.*API surface.*secret reference"):
            registry.resolve(target)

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
        with self.assertRaisesRegex(ModelAdapterRegistryError, "paid targets are disabled"):
            registry.resolve(self.targets[2])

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

    def test_readiness_is_rechecked_before_invocation_and_direct_resolution(self):
        readiness = iter((True, True, False))
        registration = ModelAdapterRegistration(
            "provider-a", "1.0.0", self.adapter_a, ("model-a",),
            readiness_check=lambda: next(readiness),
        )
        registry = ModelProviderAdapterRegistry((registration,))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "readiness changed"):
            asyncio.run(self.executor(self.router, registry).run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)
        self.assertEqual(self.ledger.list_attempts(
            task_id=self.context.task.task_id,
            task_idempotency_key=self.context.task.idempotency_key,
        )[0].status, "failed_before_execution")

        with self.assertRaisesRegex(ModelAdapterRegistryError, "not ready"):
            ModelProviderAdapterRegistry((ModelAdapterRegistration(
                "provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=lambda: False,
            ),)).resolve(self.targets[0])

    def test_binding_is_asserted_before_generate_and_reaches_adapter_immutably(self):
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=lambda: True),
        ))
        result = asyncio.run(self.executor(self.router, registry).run(self.context))
        binding = self.adapter_a.binding
        self.assertIsInstance(binding, ModelExecutionTargetBinding)
        self.assertEqual(binding.provider_id, "provider-a")
        self.assertEqual(binding.model_id, "model-a")
        self.assertEqual(binding.contract_version, "1.0.0")
        self.assertEqual(self.adapter_a.events[:2], ["assert_target", "generate"])
        self.assertIs(self.adapter_a.requests[0].target_binding, binding)
        self.assertIs(self.adapter_a.execution_contexts[0], self.context)
        self.assertEqual(self.adapter_a.binding.provider_account_id, "account-a")
        self.assertEqual(self.adapter_a.binding.provider_project_id, "project-a")
        self.assertEqual(self.adapter_a.binding.quota_scope_id, "quota-a")
        self.assertEqual(self.adapter_a.binding.api_surface, "provider.generate")
        self.assertEqual(self.adapter_a.binding.secret_reference_id, "secret://group/test/provider-a")
        self.assertEqual(self.adapter_a.binding.requesting_business_id, self.context.task.scope.business_id)
        self.assertEqual(self.adapter_a.requests[0].idempotency_key, self.context.task.idempotency_key)
        attempt = self.ledger.list_attempts(
            task_id=self.context.task.task_id,
            task_idempotency_key=self.context.task.idempotency_key,
        )[0]
        self.assertEqual(result.usage_metadata["model_invocation_attempt_id"], attempt.attempt_id)
        self.assertEqual(attempt.provider_request_id, "fake-1")
        self.assertEqual(attempt.status, "completed")
        with self.assertRaises(AttributeError):
            binding.provider_id = "spoofed"

    def test_adapter_rejects_wrong_target_before_generation(self):
        rejecting = FakeAdapter("provider-a", "model-a", accept_target=False)
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", rejecting, ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "rejected"):
            asyncio.run(self.executor(self.router, registry).run(self.context))
        self.assertEqual(rejecting.calls, 0)

    def test_adapter_binding_rejects_different_provider_or_model_before_generation(self):
        class BoundAdapter(FakeAdapter):
            async def assert_target(self, binding):
                self.events.append("assert_target")
                return (
                    self.accept_target
                    and binding.provider_id == self.provider_id
                    and binding.model_id == self.model_id
                )

        for actual_provider, actual_model in (("other-provider", "model-a"), ("provider-a", "other-model")):
            with self.subTest(provider=actual_provider, model=actual_model):
                adapter = BoundAdapter(actual_provider, actual_model)
                registry = ModelProviderAdapterRegistry((
                    ModelAdapterRegistration("provider-a", "1.0.0", adapter, ("model-a",), readiness_check=lambda: True),
                ))
                with self.assertRaises(ModelAdapterRegistryError):
                    asyncio.run(self.executor(self.router, registry).run(self.context))
                self.assertEqual(adapter.calls, 0)

    def test_adapter_without_binding_conformance_is_rejected_at_registration(self):
        class NoBindingAdapter:
            async def generate(self, request, *, execution_context):
                raise AssertionError("must fail during registration")
        with self.assertRaisesRegex(TypeError, "assert_target"):
            ModelAdapterRegistration("provider-a", "1.0.0", NoBindingAdapter(), ("model-a",))

    def test_incompatible_target_binding_is_rejected_without_generation(self):
        wrong_model = FakeAdapter("provider-a", "model-a", accept_target=False)
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", wrong_model, ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaises(ModelAdapterRegistryError):
            asyncio.run(self.executor(self.router, registry).run(self.context))
        self.assertEqual(wrong_model.calls, 0)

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
            async def assert_target(self, binding):
                return True

            async def generate(self, request, *, execution_context):
                return {"provider_id": "provider-a", "model_id": "model-a"}

            async def cancel(self, attempt_id):
                return ModelCancellationAcknowledgement(False)

        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", InvalidAdapter(), ("model-a",), readiness_check=lambda: True),
        ))
        with self.assertRaisesRegex(ModelAdapterRegistryError, "invalid response"):
            asyncio.run(self.executor(self.router, registry).run(self.context))

    def test_adapter_cancellation_is_not_swallowed(self):
        class BlockingAdapter:
            async def assert_target(self, binding):
                return True

            async def generate(self, request, *, execution_context):
                await asyncio.Event().wait()

            async def cancel(self, attempt_id):
                return ModelCancellationAcknowledgement(False)

        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", BlockingAdapter(), ("model-a",), readiness_check=lambda: True),
        ))
        async def run_and_cancel():
            task = asyncio.create_task(self.executor(self.router, registry).run(self.context))
            await asyncio.sleep(0.01)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        asyncio.run(run_and_cancel())
        attempt = self.ledger.list_attempts(
            task_id=self.context.task.task_id,
            task_idempotency_key=self.context.task.idempotency_key,
        )[0]
        self.assertEqual(attempt.status, "outcome_uncertain")

    def test_adapter_timeout_is_bounded_and_uncertain_execution_cannot_retry(self):
        class BlockingAdapter(FakeAdapter):
            async def generate(self, request, *, execution_context):
                self.calls += 1
                await asyncio.Event().wait()

        blocking = BlockingAdapter("provider-a", "model-a")
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", blocking, ("model-a",), readiness_check=lambda: True),
        ))
        short_deadline = replace(
            self.context.task, deadline_at=datetime.now(timezone.utc) + timedelta(milliseconds=30),
        )
        short_context = replace(self.context, task=short_deadline)
        with self.assertRaises(ModelAdapterExecutionTimeout):
            asyncio.run(self.executor(self.router, registry).run(short_context))
        attempt = self.ledger.list_attempts(
            task_id=short_context.task.task_id,
            task_idempotency_key=short_context.task.idempotency_key,
        )[0]
        self.assertEqual(attempt.status, "outcome_uncertain")
        with self.assertRaises(ModelInvocationReconciliationRequired):
            asyncio.run(self.executor(self.router, registry).run(short_context))
        self.assertEqual(blocking.calls, 1)

    def test_confirmed_cancellation_records_safe_non_execution(self):
        class ConfirmingAdapter(FakeAdapter):
            def __init__(self):
                super().__init__(
                    "provider-a", "model-a",
                    cancellation=ModelCancellationAcknowledgement(True, True),
                )

            async def generate(self, request, *, execution_context):
                self.calls += 1
                await asyncio.Event().wait()

        adapter = ConfirmingAdapter()
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", adapter, ("model-a",), readiness_check=lambda: True),
        ))
        short_deadline = replace(
            self.context.task, deadline_at=datetime.now(timezone.utc) + timedelta(milliseconds=30),
        )
        with self.assertRaises(ModelAdapterExecutionTimeout):
            asyncio.run(self.executor(self.router, registry).run(replace(self.context, task=short_deadline)))
        attempt = self.ledger.list_attempts(
            task_id=short_deadline.task_id,
            task_idempotency_key=short_deadline.idempotency_key,
        )[0]
        self.assertEqual(attempt.status, "cancelled_not_executed")

    def test_cancellation_cleanup_error_is_reported_with_uncertain_outcome(self):
        class CleanupFailureAdapter(FakeAdapter):
            async def generate(self, request, *, execution_context):
                self.calls += 1
                await asyncio.Event().wait()

            async def cancel(self, attempt_id):
                raise RuntimeError("provider cancellation unavailable")

        adapter = CleanupFailureAdapter("provider-a", "model-a")
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", adapter, ("model-a",), readiness_check=lambda: True),
        ))
        short_deadline = replace(
            self.context.task, deadline_at=datetime.now(timezone.utc) + timedelta(milliseconds=30),
        )
        with self.assertRaises(ModelAdapterExecutionTimeout) as raised:
            asyncio.run(self.executor(self.router, registry).run(replace(self.context, task=short_deadline)))
        self.assertIsInstance(raised.exception.__cause__, RuntimeError)
        attempt = self.ledger.list_attempts(
            task_id=short_deadline.task_id,
            task_idempotency_key=short_deadline.idempotency_key,
        )[0]
        self.assertEqual(attempt.status, "outcome_uncertain")

    def test_cancellation_acknowledged_before_execution_is_retryable_with_new_attempt(self):
        first = self.ledger.create_attempt(
            task_id="TASK-RETRY", task_idempotency_key="stable-key", provider_id="provider-a",
            model_id="model-a", contract_version="1.0.0", target_id="target-a", correlation_id="corr-1",
        )
        self.ledger.mark_execution_started(first.attempt_id)
        self.ledger.mark_cancelled_not_executed(
            first.attempt_id, failure_code="cancelled", provider_request_id=None,
        )
        second = self.ledger.create_attempt(
            task_id="TASK-RETRY", task_idempotency_key="stable-key", provider_id="provider-a",
            model_id="model-a", contract_version="1.0.0", target_id="target-a", correlation_id="corr-1",
        )
        self.assertNotEqual(first.attempt_id, second.attempt_id)
        self.assertEqual(first.task_idempotency_key, second.task_idempotency_key)

    def test_ledger_persistence_failure_prevents_adapter_invocation(self):
        class FailingLedger:
            def create_attempt(self, **kwargs):
                raise OSError("database unavailable")

        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration("provider-a", "1.0.0", self.adapter_a, ("model-a",), readiness_check=lambda: True),
        ))
        executor = RoutedLLMRoleExecutor(
            router=self.router, registry=registry, validator=Validator(), prompts=DEFAULT_PROMPTS,
            invocation_ledger=FailingLedger(),
        )
        with self.assertRaisesRegex(OSError, "database unavailable"):
            asyncio.run(executor.run(self.context))
        self.assertEqual(self.adapter_a.calls, 0)

    def test_suppressed_cancellation_remains_tracked_until_adapter_finishes(self):
        class SuppressingAdapter(FakeAdapter):
            def __init__(self):
                super().__init__("provider-a", "model-a")
                self.release = asyncio.Event()
                self.release_detached = asyncio.Event()

            async def generate(self, request, *, execution_context):
                self.calls += 1
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError:
                    self.detached = asyncio.create_task(self.release_detached.wait())
                    await self.release.wait()
                    return ModelResponse(
                        provider_id="provider-a", model_id="model-a",
                        finish_reason="stop", output_payload={"candidates": []},
                        input_tokens=0, output_tokens=0, latency_ms=1,
                        usage_metadata={},
                    )

        async def run_test():
            adapter = SuppressingAdapter()
            registry = ModelProviderAdapterRegistry((
                ModelAdapterRegistration("provider-a", "1.0.0", adapter, ("model-a",), readiness_check=lambda: True),
            ))
            executor = self.executor(self.router, registry)
            deadline = replace(
                self.context.task, deadline_at=datetime.now(timezone.utc) + timedelta(milliseconds=30),
            )
            with self.assertRaises(ModelAdapterExecutionTimeout):
                await executor.run(replace(self.context, task=deadline))
            pending = tuple(executor._pending_adapter_tasks)
            self.assertEqual(len(pending), 1)
            self.assertTrue(all(not task.done() for task in pending))
            self.assertTrue(adapter.detached.done())
            adapter.release.set()
            adapter.release_detached.set()
            await asyncio.wait(pending, timeout=1)
            self.assertFalse(executor._pending_adapter_tasks)

        asyncio.run(run_test())

    def test_adapter_detached_task_is_cancelled_and_recorded_uncertain(self):
        class DetachingAdapter(FakeAdapter):
            async def generate(self, request, *, execution_context):
                self.calls += 1
                asyncio.create_task(asyncio.Event().wait())
                return ModelResponse(
                    provider_id="provider-a", model_id="model-a",
                    finish_reason="stop", output_payload={"candidates": []},
                    input_tokens=0, output_tokens=0, latency_ms=1,
                    usage_metadata={},
                )

        async def run_test():
            adapter = DetachingAdapter("provider-a", "model-a")
            registry = ModelProviderAdapterRegistry((
                ModelAdapterRegistration("provider-a", "1.0.0", adapter, ("model-a",), readiness_check=lambda: True),
            ))
            executor = self.executor(self.router, registry)
            with self.assertRaisesRegex(ModelAdapterRegistryError, "detached background work"):
                await executor.run(self.context)
            await asyncio.sleep(0)
            self.assertFalse(executor._pending_adapter_tasks)
            attempt = self.ledger.list_attempts(
                task_id=self.context.task.task_id,
                task_idempotency_key=self.context.task.idempotency_key,
            )[0]
            self.assertEqual(attempt.status, "outcome_uncertain")

        asyncio.run(run_test())

    def test_ledger_start_failure_releases_only_pre_entry_model_quota(self):
        executor, guard = self._governed_executor(policy_limit=1)

        def fail_before_entry(_attempt_id):
            raise sqlite3.OperationalError("injected ledger start failure")

        self.ledger.mark_execution_started = fail_before_entry
        with self.assertRaisesRegex(sqlite3.OperationalError, "injected ledger start failure"):
            asyncio.run(executor.run(self.context))

        attempt = self.ledger.list_attempts(
            task_id=self.context.task.task_id,
            task_idempotency_key=self.context.task.idempotency_key,
        )[0]
        reservation = guard.get_reservation(attempt.attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(attempt.status, "failed_before_execution")
        self.assertEqual(reservation.status, ModelUsageReservationStatus.RELEASED)
        self.assertEqual(self.adapter_a.calls, 0)
        self.assertEqual(
            guard.snapshot("MODEL-POLICY-A", business_id="BUSINESS-TIA").invocations_committed,
            0,
        )

    def test_usage_finalize_database_failure_retains_quota_and_blocks_replay(self):
        executor, guard = self._governed_executor(policy_limit=1)
        original_event = guard._event

        def fail_count_event(reservation_id, event_type, details=None):
            if event_type == "invocation_counted":
                raise sqlite3.OperationalError("injected usage event write failure")
            return original_event(reservation_id, event_type, details)

        guard._event = fail_count_event
        with self.assertRaisesRegex(sqlite3.OperationalError, "injected usage event write failure"):
            asyncio.run(executor.run(self.context))

        attempt = self.ledger.list_attempts(
            task_id=self.context.task.task_id,
            task_idempotency_key=self.context.task.idempotency_key,
        )[0]
        reservation = guard.get_reservation(attempt.attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(attempt.status, "completed")
        self.assertEqual(reservation.status, ModelUsageReservationStatus.RESERVED)
        self.assertEqual(self.adapter_a.calls, 1)
        self.assertEqual(
            guard.snapshot("MODEL-POLICY-A", business_id="BUSINESS-TIA").invocations_committed,
            1,
        )

        with self.assertRaises(ModelInvocationReconciliationRequired):
            asyncio.run(executor.run(self.context))
        self.assertEqual(self.adapter_a.calls, 1)


    def test_gemini_registration_routes_through_foundation_jit_and_shared_usage_controls(self):
        now = datetime.now(timezone.utc)
        task = replace(
            self.context.task,
            requested_capabilities=("approved_source.search", "secret.read"),
            deadline_at=now + timedelta(minutes=1),
            data_classification=DataClassification.INTERNAL,
        )
        context = replace(
            self.context,
            task=task,
            authorized_capabilities=frozenset(task.requested_capabilities),
        )

        class FakeGateway:
            def __init__(self):
                self.calls = []

            async def retrieve_for_adapter(self, execution_context, alias):
                self.calls.append((alias, execution_context.task.scope.business_id))
                return SecretMaterial(
                    SecretReference(alias, "business:BUSINESS-TIA"),
                    "version-1",
                    b"synthetic-provider-key",
                    now.isoformat(),
                )

        class FakeResponse:
            status_code = 200
            headers = {}

            @staticmethod
            def json():
                return {
                    "id": "gemini-interaction-1",
                    "model": GEMINI_FREE_MODEL_IDS[0],
                    "status": "completed",
                    "steps": [{
                        "type": "model_output",
                        "content": [{
                            "type": "text",
                            "text": '{"candidates":[{"name":"Example Ltd"}]}',
                        }],
                    }],
                    "usage": {
                        "total_input_tokens": 15,
                        "total_output_tokens": 9,
                        "total_thought_tokens": 2,
                        "total_tokens": 26,
                    },
                }

        class FakeTransport:
            def __init__(self):
                self.calls = []

            async def post(self, url, *, headers, json, timeout):
                self.calls.append({
                    "url": url, "headers": dict(headers),
                    "json": dict(json), "timeout": timeout,
                })
                return FakeResponse()

            async def aclose(self):
                return None

        gateway = FakeGateway()
        transport = FakeTransport()
        registration = build_gemini_interactions_registration(
            transport=transport,
            secret_gateway=gateway,
            readiness_check=lambda: True,
        )
        target = ModelTarget(
            "gemini-free",
            "google",
            GEMINI_FREE_MODEL_IDS[0],
            ModelTier.FREE,
            (DataClassification.PUBLIC, DataClassification.INTERNAL),
            provider_account_id="google-account-1",
            provider_project_id="google-project-1",
            quota_scope_id="google-free-pool",
            api_surface=GEMINI_INTERACTIONS_API_SURFACE,
            secret_reference_id="google-gemini-key",
        )
        router = ConfiguredModelRouter(
            targets=(target,),
            routes=(ModelRoute("tia.agent.discovery", "gemini-free"),),
        )
        registry = ModelProviderAdapterRegistry((registration,))
        self.assertIs(registry.resolve(target), registration)

        # The shipped TIA prompt catalogue defaults to BUSINESS_CONFIDENTIAL.
        # Free-tier routing must remain blocked for those prompts.
        default_prompt = DEFAULT_PROMPTS.get("tia.agent.discovery")
        self.assertEqual(DataClassification.BUSINESS_CONFIDENTIAL, default_prompt.data_classification)
        available = registry.available_target_ids((target,))
        with self.assertRaises(NoEligibleModel):
            router.select(
                "tia.agent.discovery",
                data_classification=DataClassification(default_prompt.data_classification),
                available_target_ids=available,
            )

        # This synthetic test uses a separately declared INTERNAL-only prompt;
        # it does not change or downgrade the shipped TIA prompt classification.
        safe_prompts = PromptRegistry((
            replace(default_prompt, data_classification=DataClassification.INTERNAL),
        ))

        guard = SQLiteModelUsageGuard(self.db)
        guard.add_policy(ModelUsagePolicy(
            policy_id="MODEL-POLICY-GEMINI",
            group_id="GROUP-1",
            company_id="COMPANY-1",
            business_id="BUSINESS-TIA",
            provider_id="google",
            model_id=GEMINI_FREE_MODEL_IDS[0],
            window_start=now - timedelta(minutes=1),
            window_end=now + timedelta(hours=1),
            invocation_limit=2,
        ))
        class TrustedSyntheticResolver:
            def resolve(self, task):
                return DataClassification.INTERNAL

        executor = RoutedLLMRoleExecutor(
            router=router,
            registry=registry,
            validator=Validator(),
            prompts=safe_prompts,
            invocation_ledger=self.ledger,
            classification_resolver=TrustedSyntheticResolver(),
            model_usage_guard=guard,
            model_usage_policy_ids={
                ("BUSINESS-TIA", "google", GEMINI_FREE_MODEL_IDS[0]): "MODEL-POLICY-GEMINI",
            },
        )

        result = asyncio.run(executor.run(context))
        self.assertEqual(gateway.calls, [("google-gemini-key", "BUSINESS-TIA")])
        self.assertEqual(len(transport.calls), 1)
        call = transport.calls[0]
        self.assertEqual(GEMINI_INTERACTIONS_URL, call["url"])
        self.assertEqual("synthetic-provider-key", call["headers"]["x-goog-api-key"])
        self.assertIs(call["json"]["store"], False)
        self.assertEqual(GEMINI_FREE_MODEL_IDS[0], call["json"]["model"])
        self.assertNotIn("synthetic-provider-key", str(task.input_payload))
        self.assertEqual("gemini-interaction-1", result.usage_metadata["provider_usage"]["provider_request_id"])
        self.assertEqual("gemini-free", result.usage_metadata["model_target_id"])

        attempt = self.ledger.list_attempts(
            task_id=task.task_id, task_idempotency_key=task.idempotency_key,
        )[0]
        reservation = guard.get_reservation(attempt.attempt_id, business_id="BUSINESS-TIA")
        self.assertEqual(attempt.status, "completed")
        self.assertEqual(attempt.provider_request_id, "gemini-interaction-1")
        self.assertEqual(reservation.status, ModelUsageReservationStatus.COUNTED)
        self.assertEqual(
            guard.snapshot("MODEL-POLICY-GEMINI", business_id="BUSINESS-TIA").invocations_committed,
            1,
        )

    def test_gemini_registration_requires_explicit_readiness_policy(self):
        class FakeGateway:
            async def retrieve_for_adapter(self, execution_context, alias):
                raise AssertionError("readiness validation must not retrieve a secret")

        class FakeTransport:
            async def post(self, url, *, headers, json, timeout):
                raise AssertionError("readiness validation must not call Google")

        with self.assertRaises(TypeError):
            build_gemini_interactions_registration(
                transport=FakeTransport(),
                secret_gateway=FakeGateway(),
                readiness_check=None,
            )

if __name__ == "__main__":
    unittest.main()
