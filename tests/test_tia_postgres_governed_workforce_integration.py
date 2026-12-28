"""End-to-end PostgreSQL governed task-claim integration with real Foundation ports."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from pathlib import Path
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Department, Employee,
    IdentityStatus, JobRole, Group, PrincipalIdentity, Scope,
)
from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from group_foundation.audit_contract import ExactEventDisposition, ExactEventLookupResult
from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentCompetencyEvidence, AgentEvidenceStatus,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.postgres_agent_repository import PostgreSQLAgentCapabilityRepository
from ai_group_platform.incidents import IncidentSeverity
from ai_group_platform.incident_workflow import IncidentApplicationService
from ai_group_platform.internal_notifications import InternalNotificationService
from ai_group_platform.postgres_incidents import PostgreSQLIncidentRegistry
from ai_group_platform.postgres_internal_notifications import PostgreSQLInternalNotificationInbox
from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
from ai_group_platform.usage import ProviderUsagePolicy
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.postgres_foundation_workforce_port import PostgreSQLFoundationWorkforcePort
from tia.agents.postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from tia.agents.postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger
from tia.agents.postgres_model_usage_governance import PostgreSQLModelUsageGuard
from tia.agents.postgres_runtime import (
    build_postgres_tia_agent_runtime,
    build_postgres_tia_incident_projection_components,
)
from tia.agents.reconciliation import ReconciliationCase
from tia.agents.operational_incidents import TIAReconciliationIncidentProjector
from tia.agents.model_provider_registry import (
    ModelAdapterRegistration, ModelProviderAdapterRegistry, RoutedLLMRoleExecutor,
)
from tia.agents.model_routing import (
    ConfiguredModelRouter, DataClassification, ModelRoute, ModelTarget, ModelTier,
)
from tia.agents.model_runtime import DEFAULT_PROMPTS, ModelResponse, ValidatedAgentOutput
from tia.agents.model_usage_governance import ModelUsagePolicy, ModelUsageReservationNotFound, ModelUsageReservationStatus
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.workforce_candidates import (
    FoundationExactWorkforceAssignmentVerifier,
    FoundationWorkerPrincipalReferenceResolver,
    TIAWorkforceCandidateResolver,
)


DSN = os.environ.get("TIA_POSTGRES_DSN")
WORKER = "EMP-TIA-001"
GROUP = "GRP-TIA-001"
COMPANY = "CO-TIA-001"
BUSINESS = "BUS-TIA-001"
ROLE = "tia.agent.discovery"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLGovernedWorkforceTaskClaimIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.foundation_audit_connection = None
        self.foundation_audit_schema = None
        self.connection = psycopg.connect(DSN)
        self.schema = "tia_pg_workforce_claim_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()

        self.foundation = PostgreSQLFoundationWorkforceRepository(self.connection)
        self.workforce_port = PostgreSQLFoundationWorkforcePort(self.connection)
        self.capabilities = PostgreSQLAgentCapabilityRepository(self.connection)
        self.connection.execute(Path("db/migrations/tia/0012_create_tia_tool_invocations.sql").read_text())
        self.connection.execute(Path("db/migrations/tia/0013_create_tia_agent_tasks.sql").read_text())
        self.connection.execute(Path("db/migrations/tia/0014_create_tia_model_invocations.sql").read_text())
        self.connection.execute(Path("db/migrations/tia/0015_create_tia_model_usage_guard.sql").read_text())
        self.connection.execute(Path("db/migrations/tia/0016_fnd079_audit_outbox_quarantine_and_immutability.sql").read_text())
        self.connection.execute(Path("db/migrations/platform/0001_create_provider_usage.sql").read_text())
        self.connection.execute(Path("db/migrations/platform/0004_add_provider_usage_cost_basis.sql").read_text())
        self.connection.execute(Path("db/migrations/tia/0016_create_tia_reconciliation.sql").read_text())
        self.connection.execute(Path("db/migrations/tia/0019_add_reconciliation_execution_identity.sql").read_text())
        self.connection.execute(Path("db/migrations/platform/0002_create_incident_notification_stores.sql").read_text())
        self.connection.commit()

        self.now = datetime.now(timezone.utc)
        self.now_text = self.now.isoformat()
        self.expires_text = (self.now + timedelta(days=365)).isoformat()
        self.task_store = PostgreSQLAgentTaskStore(
            self.connection, lease_seconds=30, max_attempts=3, clock=lambda: self.now,
        )
        self.invocation_ledger = PostgreSQLTIAToolInvocationLedger(self.connection)
        self._seed_foundation()
        self._seed_capability()
        self.resolver = TIAWorkforceCandidateResolver(
            foundation_workforce_port=self.workforce_port,
            principal_reference_resolver=FoundationWorkerPrincipalReferenceResolver(self.workforce_port),
            assignment_verifier=FoundationExactWorkforceAssignmentVerifier(self.workforce_port),
            profile_repository=self.capabilities,
            matching_engine=AgentCapabilityMatchingEngine(),
            clock=lambda: self.now,
        )
        self.task_store.configure_workforce_candidate_resolution(self.resolver, required=True)

    def tearDown(self):
        if self.foundation_audit_connection is not None:
            self.foundation_audit_connection.rollback()
            self.foundation_audit_connection.execute("SET search_path TO public")
            if self.foundation_audit_schema is not None:
                self.foundation_audit_connection.execute(
                    f'DROP SCHEMA IF EXISTS "{self.foundation_audit_schema}" CASCADE'
                )
            self.foundation_audit_connection.commit()
            self.foundation_audit_connection.close()
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    def _seed_foundation(self):
        self.foundation.add_group(Group(GROUP, "TIA Group"))
        self.foundation.add_company(Company(COMPANY, GROUP, "TIA Company", "active"))
        self.foundation.add_business(Business(BUSINESS, GROUP, COMPANY, "TIA Business", "active"))
        self.foundation.add_department(Department("DEP-TIA", "Trade"))
        self.foundation.add_employee(Employee(WORKER, "TIA Discovery Agent", "virtual"))
        self.foundation.add_role(JobRole(ROLE, "Discovery Agent", "DEP-TIA"))
        self.foundation.add_assignment(Assignment(
            "ASN-TIA-001", WORKER, ROLE,
            Scope(GROUP, company_id=COMPANY, business_id=BUSINESS),
            AssignmentStatus.ACCEPTED,
        ))
        self.foundation.add_identity(PrincipalIdentity(
            "IDENT-TIA-001", WORKER, "virtual_agent", IdentityStatus.ACTIVE,
        ))
        self.connection.commit()

    def _seed_capability(self, *, max_concurrent_tasks=2):
        capability = AgentCapabilityEvidence(
            "candidate.create", "suite:capability-v1", "run:capability-001",
            ("D03-EVIDENCE-001",), AgentEvidenceStatus.VERIFIED, self.now_text, self.expires_text,
        )
        competency = AgentCompetencyEvidence(
            "trade.research", ProficiencyLevel.BASIC, "suite:competency-v1",
            "run:competency-001", ("D03-EVIDENCE-002",),
            AgentEvidenceStatus.VERIFIED, self.now_text, self.expires_text,
        )
        profile = AgentCapabilityProfile(
            employee_id=WORKER,
            principal_ref="principal:IDENT-TIA-001",
            scope=Scope(GROUP),
            status=AgentCapabilityStatus.ACTIVE,
            capability_evidence=(capability,),
            tool_evidence=(),
            competencies=(competency,),
            supported_locales=("en", "ar"),
            max_concurrent_tasks=max_concurrent_tasks,
            last_evaluated_at=self.now_text,
            updated_at=self.now_text,
            model_profile_ref="model-profile:tia-discovery-v1",
            version=1,
        )
        self.capabilities.create(profile)
        self.connection.commit()

    def _task(self, *, task_id="TIA-PG-GOV-001", scope=None):
        selected_scope = scope or Scope(GROUP, company_id=COMPANY, business_id=BUSINESS)
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id=WORKER,
            allowed_alternate_worker_ids=(),
            allowed_role_ids=(ROLE,),
            max_same_worker_retries=1,
            max_failovers=0,
            retry_backoff_seconds=(0,),
            effect_class=AgentEffectClass.IDEMPOTENT_WRITE,
        )
        return AgentTaskEnvelope(
            task_id=task_id,
            role_id=ROLE,
            scope=selected_scope,
            correlation_id=f"corr:{task_id}",
            request_id=f"REQ:{task_id}",
            input_contract="DiscoveryProfile",
            input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key=f"idem:{task_id}",
            created_at=self.now - timedelta(seconds=1),
            deadline_at=self.now + timedelta(minutes=5),
            requested_capabilities=("candidate.create",),
            execution_policy=policy,
        )

    def test_real_foundation_and_group_capability_ports_claim_atomically(self):
        task = self._task()
        self.assertTrue(self.task_store.enqueue(task, now=self.now))
        leases = self.task_store.claim(now=self.now, worker_id=WORKER)
        self.assertEqual(len(leases), 1)
        lease = leases[0]
        self.assertEqual(lease.worker_id, WORKER)
        self.assertEqual(lease.fencing_generation, 1)
        self.assertTrue(lease.attempt_id)
        self.assertEqual(self.capabilities.active_task_count(WORKER, task.scope), 1)
        self.assertTrue(self.task_store.is_attempt_current(
            task.task_id, WORKER, lease.attempt_id, lease.fencing_generation, now=self.now,
        ))
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")

        # The exact same connection supports the invocation ledger's fenced claim.
        self.invocation_ledger.claim_fenced(
            task_id=task.task_id,
            scope=task.scope,
            tool_ref="tia.test|input.v1|output.v1",
            idempotency_key="effect-1",
            payload_digest="a" * 64,
            allow_completed_replay=False,
            lease_validator=self.task_store,
            fencing_generation=lease.fencing_generation,
            worker_id=WORKER,
            attempt_id=lease.attempt_id,
        )
        self.invocation_ledger.mark_not_executed(
            task_id=task.task_id,
            tool_ref="tia.test|input.v1|output.v1",
            idempotency_key="effect-1",
        )

        self.task_store.retry(
            task.task_id, lease.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=self.now + timedelta(seconds=1), fencing_generation=lease.fencing_generation,
        )
        self.assertEqual(self.capabilities.active_task_count(WORKER, task.scope), 0)
        self.assertFalse(self.task_store.is_attempt_current(
            task.task_id, WORKER, lease.attempt_id, lease.fencing_generation,
            now=self.now + timedelta(seconds=2),
        ))
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")


    def test_composed_postgres_runtime_claims_authorizes_and_completes_governed_task(self):
        task = self._task(task_id="TIA-PG-RUNTIME-EXEC-001")
        self.assertTrue(self.task_store.enqueue(task, now=self.now))

        model_ledger = PostgreSQLModelInvocationLedger(self.connection)
        usage_guard = PostgreSQLModelUsageGuard(self.connection)

        class SyntheticFoundationAuthorization:
            def __init__(inner_self):
                inner_self.authenticated = []
                inner_self.checked = []

            def authenticate_virtual_agent(inner_self, credential, *, role_id, scope):
                if credential != "synthetic-workload-credential":
                    raise AssertionError("unexpected synthetic credential")
                if role_id != ROLE or scope != task.scope:
                    raise AssertionError("Foundation authorization scope mismatch")
                inner_self.authenticated.append((role_id, scope))
                return SimpleNamespace(
                    principal=SimpleNamespace(employee_id=WORKER),
                    session_id=None,
                )

            def check_scope_access_as(inner_self, context, *, permission, scope):
                if context.principal.employee_id != WORKER or permission != "candidate.create" or scope != task.scope:
                    raise AssertionError("Foundation permission check mismatch")
                inner_self.checked.append((permission, scope))

            def revoke_current_session_as(inner_self, context, *, reason):
                raise AssertionError("synthetic Foundation session should not be opened")

        class SyntheticCredentials:
            def __init__(inner_self):
                inner_self.requests = []

            def get_credential(inner_self, role_id):
                raise AssertionError("policy-bound tasks must use worker-bound credentials")

            def get_credential_for_worker(inner_self, worker_id, role_id):
                inner_self.requests.append((worker_id, role_id))
                return "synthetic-workload-credential"

        class SyntheticExecutor:
            def __init__(inner_self):
                inner_self.invocation_ledger = model_ledger
                inner_self.model_usage_guard = usage_guard

            async def run(inner_self, context):
                if context.worker_id != WORKER or context.task.task_id != task.task_id:
                    raise AssertionError("worker execution context is not bound to the claimed task")
                started = datetime.now(timezone.utc)
                return AgentTaskResult(
                    task_id=task.task_id,
                    role_id=task.role_id,
                    scope=task.scope,
                    correlation_id=task.correlation_id,
                    status=AgentTaskStatus.SUCCEEDED,
                    output_contract=task.expected_output_contract,
                    output_payload={"candidates": [{"candidate_id": "SYNTHETIC-CANDIDATE"}]},
                    evidence_ids=("SYNTHETIC-EVIDENCE-001",),
                    warnings=(),
                    started_at=started,
                    finished_at=started + timedelta(milliseconds=1),
                    usage_metadata={"test_executor": "synthetic"},
                )

        foundation_authorization = SyntheticFoundationAuthorization()
        credentials = SyntheticCredentials()
        executor = SyntheticExecutor()
        runtime = build_postgres_tia_agent_runtime(
            self.connection,
            store=self.task_store,
            foundation_authorization=foundation_authorization,
            credential_provider=credentials,
            executor=executor,
            model_invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            capability_repository=self.capabilities,
            foundation_workforce_port=self.workforce_port,
        )

        summary = asyncio.run(runtime.worker.run_once(limit=1, worker_id=WORKER))
        stored = runtime.store.get(task.task_id)
        self.assertEqual(summary.claimed, 1)
        self.assertEqual(summary.succeeded, 1)
        self.assertEqual(stored.state.value, "SUCCEEDED")
        self.assertEqual(credentials.requests, [(WORKER, ROLE)])
        self.assertEqual(len(foundation_authorization.authenticated), 1)
        self.assertEqual(len(foundation_authorization.checked), 1)
        self.assertEqual(self.capabilities.active_task_count(WORKER, task.scope), 0)
        self.assertIs(runtime.worker.store, self.task_store)
        self.assertIs(runtime.model_invocation_ledger.connection, self.connection)
        self.assertIs(runtime.model_usage_guard.connection, self.connection)
        self.assertEqual(runtime.activation_status, "NON_ACTIVATABLE")
        self.assertIsNone(runtime.tool_broker)
        # The caller owns the shared connection and explicitly closes the read UoW.
        self.connection.commit()
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")


    def test_postgres_worker_loop_recovers_open_incident_projection_with_real_stores(self):
        task = self._task(task_id="TIA-PG-RECOVERY-WORKER-001")
        self.assertTrue(self.task_store.enqueue(task, now=self.now))
        leases = self.task_store.claim(now=self.now, worker_id=WORKER)
        self.assertEqual(len(leases), 1)
        lease = leases[0]
        self.task_store.require_review(
            task.task_id, lease.claim_token, error_code="PROVIDER_OUTCOME_UNKNOWN",
            now=self.now + timedelta(seconds=1),
            fencing_generation=lease.fencing_generation,
        )

        provider_guard = PostgreSQLProviderUsageGuard(self.connection)
        provider_policy = ProviderUsagePolicy(
            policy_id="PROVIDER-POLICY-RECOVERY",
            business_id=BUSINESS,
            provider_id="synthetic-provider",
            service_id="search",
            window_start=self.now - timedelta(minutes=1),
            window_end=self.now + timedelta(hours=1),
            unit_limit=10,
            spend_limit=Decimal("0"),
        )
        provider_guard.add_policy(provider_policy)
        reservation = provider_guard.reserve(
            policy_id=provider_policy.policy_id,
            business_id=BUSINESS,
            idempotency_key="provider-usage-recovery",
            units=1,
            reserved_cost=Decimal("0"),
            currency="USD",
            occurred_at=self.now,
            reservation_id="RSV-PG-RECOVERY",
        )
        tool_ref = "tia.test|input.v1|output.v1"
        invocation_key = "provider-attempt-recovery"
        payload_digest = "a" * 64
        with self.connection.transaction():
            self.connection.execute(
                """INSERT INTO tia_tool_invocations
                   (task_id,tool_ref,idempotency_key,group_id,company_id,business_id,payload_digest,status,result_json)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,'outcome_unknown',NULL)""",
                (task.task_id, tool_ref, invocation_key, GROUP, COMPANY, BUSINESS, payload_digest),
            )
        case = ReconciliationCase(
            case_id="CASE-PG-WORKER-RECOVERY",
            scope=task.scope,
            task_id=task.task_id,
            executor_role_id=ROLE,
            provider_id="synthetic-provider",
            provider_contract_version="provider-v1",
            service_id="search",
            tool_id="synthetic-search",
            tool_contract_ref=tool_ref,
            invocation_idempotency_key=invocation_key,
            usage_reservation_id=reservation.reservation_id,
            usage_policy_id=provider_policy.policy_id,
            payload_digest=payload_digest,
            reserved_units=reservation.units,
            reserved_cost=reservation.reserved_cost,
            currency=reservation.currency,
            executor_worker_id=WORKER,
            executor_attempt_id=lease.attempt_id,
        )
        tool_invocation_ledger = self.invocation_ledger
        model_ledger = PostgreSQLModelInvocationLedger(self.connection)
        model_guard = PostgreSQLModelUsageGuard(self.connection)
        incident_registry = PostgreSQLIncidentRegistry(self.connection)
        notification_inbox = PostgreSQLInternalNotificationInbox(self.connection)

        class ContextVerifier:
            def verify(inner_self, context):
                if not isinstance(context, TrustedRequestContext):
                    raise AssertionError("projector must receive a trusted Foundation context")
                return context

        class ScopedAuthorizer:
            def __init__(inner_self):
                inner_self.checks = []

            def require_scope(inner_self, employee_id, permission, scope):
                if employee_id != WORKER or scope != task.scope:
                    raise AssertionError("incident service authorization must bind exact worker and scope")
                inner_self.checks.append(permission)

        class QueueMembership:
            def __init__(inner_self):
                inner_self.assignment_verifier = self.workforce_port

            def is_configured_queue(inner_self, queue):
                return queue == "D01_OPERATIONS_REVIEW"

            def is_member(inner_self, employee_id, queue, scope):
                return self.workforce_port.has_active_assignment(
                    employee_id, scope=scope, allowed_role_ids=(ROLE,),
                )

        context_verifier = ContextVerifier()
        scoped_authorizer = ScopedAuthorizer()
        incident_service = IncidentApplicationService(
            registry=incident_registry, context_verifier=context_verifier,
            authorizer=scoped_authorizer, clock=lambda: self.now,
        )
        notification_service = InternalNotificationService(
            inbox=notification_inbox, context_verifier=context_verifier,
            authorizer=scoped_authorizer, role_membership_verifier=QueueMembership(),
            clock=lambda: self.now.isoformat(),
        )
        projector = TIAReconciliationIncidentProjector(
            incident_service=incident_service,
            notification_service=notification_service,
            severity=IncidentSeverity.HIGH,
            recipient_role="D01_OPERATIONS_REVIEW",
            clock=lambda: self.now,
        )

        class FoundationAuthorization:
            def __init__(inner_self):
                inner_self.authenticated = []
                inner_self.checked = []
                inner_self.revoked = []

            def authenticate_virtual_agent(inner_self, credential, *, role_id, scope):
                if credential != "synthetic-recovery-credential" or role_id != ROLE or scope != task.scope:
                    raise AssertionError("Foundation authentication must bind the exact worker role and scope")
                inner_self.authenticated.append((role_id, scope))
                return TrustedRequestContext(
                    principal=TrustedPrincipal(
                        principal_id="principal:recovery-worker",
                        employee_id=WORKER,
                        issuer="synthetic-foundation",
                        subject=WORKER,
                    ),
                    authenticated_at=self.now.isoformat(),
                    authentication_method="synthetic_workload",
                    session_id="SESSION-PG-RECOVERY",
                )

            def check_scope_access_as(inner_self, context, *, permission, scope):
                if context.principal.employee_id != WORKER or scope != task.scope:
                    raise AssertionError("Foundation permission check must bind exact worker and scope")
                inner_self.checked.append(permission)

            def revoke_current_session_as(inner_self, context, *, reason):
                inner_self.revoked.append((context.session_id, reason))

        class Credentials:
            def get_credential(inner_self, role_id):
                raise AssertionError("governed recovery must use a worker-bound credential")

            def get_credential_for_worker(inner_self, worker_id, role_id):
                if (worker_id, role_id) != (WORKER, ROLE):
                    raise AssertionError("worker credential lookup must use exact persisted identity")
                return "synthetic-recovery-credential"

        foundation = FoundationAuthorization()
        credentials = Credentials()
        components = build_postgres_tia_incident_projection_components(
            self.connection,
            task_store=self.task_store,
            model_invocation_ledger=model_ledger,
            model_usage_guard=model_guard,
            tool_invocation_ledger=tool_invocation_ledger,
            provider_usage_guard=provider_guard,
            foundation_workforce_port=self.workforce_port,
            foundation_authorization=foundation,
            credential_provider=credentials,
            incident_registry=incident_registry,
            notification_inbox=notification_inbox,
            projector=projector,
            worker_role_id=ROLE,
        )
        components.reconciliation_store.create_open(case)
        persisted_cases = asyncio.run(components.reconciliation_store.list_open(scope=task.scope))
        self.assertEqual(tuple(item.case_id for item in persisted_cases), (case.case_id,))
        self.assertEqual(components.scope_provider.list_scopes(WORKER), (task.scope,))
        self.assertTrue(components.scope_provider.is_currently_authorized(WORKER, task.scope))

        resolver_error = [None]
        invoker_error = [None]
        original_resolve = components.recovery_worker.context_resolver.resolve
        original_project = components.recovery_worker.invoker.project

        async def capture_resolve(reconciliation_case):
            try:
                return await original_resolve(reconciliation_case)
            except Exception as exc:
                resolver_error[0] = exc
                raise

        def capture_project(execution_context, reconciliation_case):
            try:
                return original_project(execution_context, reconciliation_case)
            except Exception as exc:
                invoker_error[0] = exc
                raise

        # Wrap methods, not dependency objects: the composed runner enforces
        # exact resolver/invoker object identity.
        components.recovery_worker.context_resolver.resolve = capture_resolve
        components.recovery_worker.invoker.project = capture_project
        runtime = build_postgres_tia_agent_runtime(
            self.connection,
            store=self.task_store,
            foundation_authorization=foundation,
            credential_provider=credentials,
            executor=SimpleNamespace(invocation_ledger=model_ledger, model_usage_guard=model_guard),
            model_invocation_ledger=model_ledger,
            model_usage_guard=model_guard,
            capability_repository=self.capabilities,
            foundation_workforce_port=self.workforce_port,
            incident_projection_components=components,
        )

        summary = asyncio.run(runtime.worker.run_once(limit=1, worker_id=WORKER))
        if resolver_error[0] is not None:
            raise resolver_error[0]
        if invoker_error[0] is not None:
            raise invoker_error[0]
        self.assertEqual(summary.claimed, 0)
        self.assertEqual(summary.incident_projection_examined, 1)
        self.assertEqual(summary.incident_projection_projected, 1)
        self.assertEqual(summary.incident_projection_failed, 0)
        self.assertEqual(len(foundation.authenticated), 1)
        self.assertEqual(
            foundation.checked,
            [
                "operations.incident.read",
                "operations.incident.create",
                "operations.notification.create",
            ],
        )
        self.assertEqual(foundation.revoked, [("SESSION-PG-RECOVERY", "tia_incident_projection_complete")])
        self.assertEqual(
            scoped_authorizer.checks,
            [
                "operations.incident.read",
                "operations.incident.create",
                "operations.notification.create",
            ],
        )
        incidents = incident_registry.list_active(business_id=BUSINESS)
        self.assertEqual(len(incidents), 1)
        notifications = notification_inbox.list_inbox(
            business_id=BUSINESS, group_id=GROUP, company_id=COMPANY,
            recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
        )
        self.assertEqual(len(notifications), 1)
        self.assertEqual(notifications[0].incident_id, incidents[0].incident_id)
        self.assertEqual(self.task_store.get(task.task_id).state.value, "NEEDS_REVIEW")
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT status FROM tia_tool_invocations WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s",
                (task.task_id, tool_ref, invocation_key),
            )
            self.assertEqual(cur.fetchone()[0], "outcome_unknown")
        self.assertEqual(
            provider_guard.get_reservation(reservation.reservation_id, business_id=BUSINESS).status.value,
            "RESERVED",
        )
        self.assertEqual(runtime.activation_status, "NON_ACTIVATABLE")
        self.connection.commit()
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")

    def test_composed_runtime_runs_synthetic_routed_model_and_records_business_usage(self):
        task = self._task(task_id="TIA-PG-RUNTIME-MODEL-001")
        self.assertTrue(self.task_store.enqueue(task, now=self.now))

        model_ledger = PostgreSQLModelInvocationLedger(self.connection)
        usage_guard = PostgreSQLModelUsageGuard(self.connection)
        policy = ModelUsagePolicy(
            policy_id="MODEL-POLICY-TIA-PG-001",
            group_id=GROUP,
            company_id=COMPANY,
            business_id=BUSINESS,
            provider_id="synthetic-provider",
            model_id="synthetic-model",
            window_start=self.now - timedelta(minutes=1),
            window_end=self.now + timedelta(hours=1),
            invocation_limit=1,
        )
        usage_guard.add_policy(policy)

        class SyntheticFoundationAuthorization:
            def authenticate_virtual_agent(inner_self, credential, *, role_id, scope):
                if credential != "synthetic-workload-credential" or role_id != ROLE or scope != task.scope:
                    raise AssertionError("synthetic Foundation identity binding mismatch")
                return SimpleNamespace(
                    principal=SimpleNamespace(employee_id=WORKER),
                    session_id=None,
                )

            def check_scope_access_as(inner_self, context, *, permission, scope):
                if context.principal.employee_id != WORKER or permission != "candidate.create" or scope != task.scope:
                    raise AssertionError("synthetic Foundation permission scope mismatch")

            def revoke_current_session_as(inner_self, context, *, reason):
                raise AssertionError("synthetic Foundation session should not be opened")

        class SyntheticCredentials:
            def __init__(inner_self):
                inner_self.requests = []

            def get_credential(inner_self, role_id):
                raise AssertionError("worker-bound credential resolution is required")

            def get_credential_for_worker(inner_self, worker_id, role_id):
                if (worker_id, role_id) != (WORKER, ROLE):
                    raise AssertionError("credential request is not bound to exact worker and role")
                inner_self.requests.append((worker_id, role_id))
                return "synthetic-workload-credential"

        class SyntheticModelAdapter:
            def __init__(inner_self):
                inner_self.calls = 0

            async def assert_target(inner_self, binding):
                return binding.provider_id == "synthetic-provider" and binding.model_id == "synthetic-model"

            async def generate(inner_self, request, *, execution_context):
                inner_self.calls += 1
                if execution_context.worker_id != WORKER or execution_context.task.task_id != task.task_id:
                    raise AssertionError("model execution context lost the exact worker/task binding")
                return ModelResponse(
                    provider_id="synthetic-provider",
                    model_id="synthetic-model",
                    finish_reason="stop",
                    output_payload={"candidates": [{"name": "Synthetic Buyer Ltd"}]},
                    input_tokens=11,
                    output_tokens=6,
                    latency_ms=5,
                    usage_metadata={"provider_request_id": "synthetic-request-001"},
                )

            async def cancel(inner_self, attempt_id):
                raise AssertionError("successful synthetic model call must not be cancelled")

        class SyntheticValidator:
            def validate(inner_self, output_contract, payload, *, scope):
                return ValidatedAgentOutput(
                    payload=payload,
                    evidence_ids=("SYNTHETIC-MODEL-EVIDENCE-001",),
                )

        adapter = SyntheticModelAdapter()
        target = ModelTarget(
            "synthetic-local-target",
            "synthetic-provider",
            "synthetic-model",
            ModelTier.LOCAL,
            (DataClassification.BUSINESS_CONFIDENTIAL,),
        )
        router = ConfiguredModelRouter(
            targets=(target,),
            routes=(ModelRoute(ROLE, target.target_id),),
        )
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration(
                "synthetic-provider",
                "1.0.0",
                adapter,
                ("synthetic-model",),
                readiness_check=lambda: True,
            ),
        ))
        executor = RoutedLLMRoleExecutor(
            router=router,
            registry=registry,
            validator=SyntheticValidator(),
            prompts=DEFAULT_PROMPTS,
            invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            model_usage_policy_ids={
                (BUSINESS, "synthetic-provider", "synthetic-model"): policy.policy_id,
            },
        )
        # FND-079 delivery is opt-in and uses a genuinely separate PostgreSQL
        # Foundation audit connection/schema; all identities remain synthetic.
        self.foundation_audit_connection = psycopg.connect(DSN)
        self.foundation_audit_schema = "tia_pg_fnd079_runtime_" + uuid4().hex
        self.foundation_audit_connection.execute(
            f'CREATE SCHEMA "{self.foundation_audit_schema}"'
        )
        self.foundation_audit_connection.execute(
            f'SET search_path TO "{self.foundation_audit_schema}"'
        )
        self.foundation_audit_connection.commit()
        foundation_audit_repository = PostgreSQLFoundationAuditStore(
            self.foundation_audit_connection
        )
        foundation_authorization = SyntheticFoundationAuthorization()
        credentials = SyntheticCredentials()
        runtime = build_postgres_tia_agent_runtime(
            self.connection,
            store=self.task_store,
            foundation_authorization=foundation_authorization,
            credential_provider=credentials,
            executor=executor,
            model_invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            capability_repository=self.capabilities,
            foundation_workforce_port=self.workforce_port,
            foundation_audit_repository=foundation_audit_repository,
        )

        summary = asyncio.run(runtime.worker.run_once(limit=1, worker_id=WORKER))
        stored = runtime.store.get(task.task_id)
        attempts = model_ledger.list_attempts(
            task_id=task.task_id,
            task_idempotency_key=task.idempotency_key,
        )
        self.assertEqual(summary.claimed, 1)
        self.assertEqual(summary.succeeded, 1)
        self.assertEqual(stored.state.value, "SUCCEEDED")
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].status, "completed")
        reservation = usage_guard.get_reservation(
            attempts[0].attempt_id,
            business_id=BUSINESS,
        )
        self.assertEqual(reservation.status, ModelUsageReservationStatus.COUNTED)
        snapshot = usage_guard.snapshot(policy.policy_id, business_id=BUSINESS)
        self.assertEqual(snapshot.invocations_committed, 1)
        self.assertEqual(snapshot.invocations_remaining, 0)
        usage_events = usage_guard.list_events(attempts[0].attempt_id)
        self.assertCountEqual(
            [event["event_type"] for event in usage_events],
            ["reservation_created", "invocation_counted"],
        )
        outbox = self.connection.execute(
            """SELECT event_type,delivery_state FROM tia_model_usage_audit_outbox
               WHERE reservation_id=%s ORDER BY event_time,outbox_id""",
            (attempts[0].attempt_id,),
        ).fetchall()
        self.assertCountEqual([row[0] for row in outbox], ["reservation_created", "invocation_counted"])
        self.assertTrue(all(row[1] == "PENDING" for row in outbox))
        self.assertIsNotNone(runtime.model_usage_audit_relay)
        self.assertTrue(runtime.model_usage_audit_delivery_configured)
        # Simulate a lost source ACK after Foundation has durably committed.
        # The source rows must stay PENDING, then recover by exact event lookup
        # after the relay/runtime is reconstructed, without a second model call.
        self.connection.execute(
            """CREATE OR REPLACE FUNCTION fail_composed_fnd079_source_ack()
               RETURNS trigger LANGUAGE plpgsql AS 'BEGIN
                   RAISE EXCEPTION ''injected composed relay source ACK loss'';
               END;'"""
        )
        self.connection.execute(
            """CREATE TRIGGER fail_composed_fnd079_source_ack
               BEFORE UPDATE OF delivery_state ON tia_model_usage_audit_outbox
               FOR EACH ROW
               WHEN (OLD.delivery_state='PENDING' AND NEW.delivery_state='DELIVERED')
               EXECUTE FUNCTION fail_composed_fnd079_source_ack()"""
        )
        self.connection.commit()
        first_batch = runtime.model_usage_audit_relay.relay_batch(limit=10)
        self.assertEqual(first_batch.attempted_count, 1)
        self.assertEqual(first_batch.delivered_count, 0)
        self.assertEqual(len(first_batch.failed_outbox_ids), 1)
        self.assertEqual(first_batch.pending_count, 2)
        pending_after_ack_loss = self.connection.execute(
            """SELECT outbox_id,event_type,delivery_state,foundation_actor_id
               FROM tia_model_usage_audit_outbox WHERE reservation_id=%s
               ORDER BY event_time,outbox_id""",
            (attempts[0].attempt_id,),
        ).fetchall()
        self.assertEqual(len(pending_after_ack_loss), 2)
        self.assertTrue(all(row[2] == "PENDING" for row in pending_after_ack_loss))
        actor_by_type = {row[1]: row[3] for row in pending_after_ack_loss}
        self.assertEqual(actor_by_type["reservation_created"], WORKER)
        self.assertIsNone(actor_by_type["invocation_counted"])
        self.assertEqual(len(runtime.model_usage_audit_relay.witness_required()), 1)
        eligible_before_recovery = runtime.model_usage_audit_relay.pending()
        self.assertEqual(len(eligible_before_recovery), 1)
        expected_foundation_event = runtime.model_usage_audit_relay._envelope(
            eligible_before_recovery[0],
            actor_id=runtime.model_usage_audit_relay._freeze_actor(eligible_before_recovery[0]),
        )
        committed_before_recovery = foundation_audit_repository.read_exact(
            expected_foundation_event
        )
        self.assertEqual(
            committed_before_recovery.disposition,
            ExactEventDisposition.FOUND_MATCH,
        )
        # Exact Foundation lookup is primary/read-only and requires the caller's
        # prior read Unit-of-Work to be closed before relay reconstruction.
        self.foundation_audit_connection.commit()
        self.assertEqual(
            self.foundation_audit_connection.info.transaction_status.name,
            "IDLE",
        )
        credential_requests_before_recovery = len(credentials.requests)

        self.connection.execute("DROP TRIGGER fail_composed_fnd079_source_ack ON tia_model_usage_audit_outbox")
        self.connection.execute("DROP FUNCTION fail_composed_fnd079_source_ack()")
        self.connection.commit()
        recovered_runtime = build_postgres_tia_agent_runtime(
            self.connection,
            store=self.task_store,
            foundation_authorization=foundation_authorization,
            credential_provider=credentials,
            executor=executor,
            model_invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            capability_repository=self.capabilities,
            foundation_workforce_port=self.workforce_port,
            foundation_audit_repository=foundation_audit_repository,
        )
        recovery_batch = recovered_runtime.model_usage_audit_relay.relay_batch(limit=10)
        self.assertEqual(recovery_batch.attempted_count, 1)
        self.assertEqual(recovery_batch.delivered_count, 1)
        self.assertEqual(recovery_batch.failed_outbox_ids, ())
        self.assertEqual(recovery_batch.pending_count, 1)
        self.assertEqual(len(credentials.requests), credential_requests_before_recovery)
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(recovered_runtime.model_usage_audit_relay.pending(), ())
        self.assertEqual(len(recovered_runtime.model_usage_audit_relay.witness_required()), 1)

        delivered = self.connection.execute(
            """SELECT outbox_id,event_type,delivery_state,foundation_event_id
               FROM tia_model_usage_audit_outbox WHERE reservation_id=%s
               ORDER BY event_time,outbox_id""",
            (attempts[0].attempt_id,),
        ).fetchall()
        self.assertEqual([row[1] for row in delivered], ["reservation_created", "invocation_counted"])
        reservation_event = delivered[0]
        counted_event = delivered[1]
        self.assertEqual(reservation_event[2], "DELIVERED")
        self.assertEqual(reservation_event[3], reservation_event[0])
        self.assertEqual(counted_event[2], "PENDING")
        self.assertIsNone(counted_event[3])
        exact_after_recovery = foundation_audit_repository.read_exact(
            expected_foundation_event
        )
        self.assertEqual(exact_after_recovery.disposition, ExactEventDisposition.FOUND_MATCH)
        stored_envelope = exact_after_recovery.stored_envelope
        self.assertEqual(stored_envelope.producer_event_name, "tia.model_usage.reservation_created")
        self.assertEqual(stored_envelope.actor_ref, WORKER)
        self.assertEqual(stored_envelope.actor_kind, "worker_employee")
        self.assertEqual(stored_envelope.outcome, "RESERVED")
        self.assertTrue(any(
            ref.startswith('model_usage_reason_json:') and '"schema":"tia.model_usage.audit.v1"' in ref
            for ref in stored_envelope.provenance_refs
        ))
        self.assertIn("decision:D05-W1-EC09-001", stored_envelope.provenance_refs)
        self.assertEqual(recovered_runtime.activation_status, "NON_ACTIVATABLE")
        self.assertIsNone(recovered_runtime.tool_broker)
        self.assertEqual(self.capabilities.active_task_count(WORKER, task.scope), 0)
        self.connection.commit()
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")


    def test_composed_runtime_quarantines_ambiguous_model_outcome_and_retains_quota(self):
        task = self._task(task_id="TIA-PG-RUNTIME-AMBIGUOUS-001")
        self.assertTrue(self.task_store.enqueue(task, now=self.now))

        model_ledger = PostgreSQLModelInvocationLedger(self.connection)
        usage_guard = PostgreSQLModelUsageGuard(self.connection)
        policy = ModelUsagePolicy(
            policy_id="MODEL-POLICY-TIA-PG-AMBIGUOUS",
            group_id=GROUP,
            company_id=COMPANY,
            business_id=BUSINESS,
            provider_id="synthetic-provider",
            model_id="synthetic-model",
            window_start=self.now - timedelta(minutes=1),
            window_end=self.now + timedelta(hours=1),
            invocation_limit=1,
        )
        usage_guard.add_policy(policy)

        class SyntheticFoundationAuthorization:
            def authenticate_virtual_agent(inner_self, credential, *, role_id, scope):
                if credential != "synthetic-workload-credential" or role_id != ROLE or scope != task.scope:
                    raise AssertionError("synthetic Foundation identity binding mismatch")
                return SimpleNamespace(
                    principal=SimpleNamespace(employee_id=WORKER),
                    session_id=None,
                )

            def check_scope_access_as(inner_self, context, *, permission, scope):
                if context.principal.employee_id != WORKER or permission != "candidate.create" or scope != task.scope:
                    raise AssertionError("synthetic Foundation permission scope mismatch")

            def revoke_current_session_as(inner_self, context, *, reason):
                raise AssertionError("synthetic Foundation session should not be opened")

        class SyntheticCredentials:
            def get_credential(self, role_id):
                raise AssertionError("worker-bound credential resolution is required")

            def get_credential_for_worker(self, worker_id, role_id):
                if (worker_id, role_id) != (WORKER, ROLE):
                    raise AssertionError("credential request is not bound to exact worker and role")
                return "synthetic-workload-credential"

        class AmbiguousSyntheticAdapter:
            def __init__(inner_self):
                inner_self.calls = 0

            async def assert_target(inner_self, binding):
                return True

            async def generate(inner_self, request, *, execution_context):
                inner_self.calls += 1
                raise RuntimeError("synthetic transport interruption after adapter entry")

            async def cancel(inner_self, attempt_id):
                raise AssertionError("no cancellation should be attempted for a completed adapter error")

        class SyntheticValidator:
            def validate(inner_self, output_contract, payload, *, scope):
                return ValidatedAgentOutput(
                    payload=payload,
                    evidence_ids=("SYNTHETIC-MODEL-EVIDENCE-001",),
                )

        adapter = AmbiguousSyntheticAdapter()
        target = ModelTarget(
            "synthetic-local-target",
            "synthetic-provider",
            "synthetic-model",
            ModelTier.LOCAL,
            (DataClassification.BUSINESS_CONFIDENTIAL,),
        )
        router = ConfiguredModelRouter(
            targets=(target,),
            routes=(ModelRoute(ROLE, target.target_id),),
        )
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration(
                "synthetic-provider",
                "1.0.0",
                adapter,
                ("synthetic-model",),
                readiness_check=lambda: True,
            ),
        ))
        executor = RoutedLLMRoleExecutor(
            router=router,
            registry=registry,
            validator=SyntheticValidator(),
            prompts=DEFAULT_PROMPTS,
            invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            model_usage_policy_ids={
                (BUSINESS, "synthetic-provider", "synthetic-model"): policy.policy_id,
            },
        )
        runtime = build_postgres_tia_agent_runtime(
            self.connection,
            store=self.task_store,
            foundation_authorization=SyntheticFoundationAuthorization(),
            credential_provider=SyntheticCredentials(),
            executor=executor,
            model_invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            capability_repository=self.capabilities,
            foundation_workforce_port=self.workforce_port,
        )

        summary = asyncio.run(runtime.worker.run_once(limit=1, worker_id=WORKER))
        stored = runtime.store.get(task.task_id)
        attempts = model_ledger.list_attempts(
            task_id=task.task_id,
            task_idempotency_key=task.idempotency_key,
        )
        self.assertEqual(summary.claimed, 1)
        self.assertEqual(summary.needs_review, 1)
        self.assertEqual(summary.retried, 0)
        self.assertEqual(stored.state.value, "NEEDS_REVIEW")
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].status, "outcome_uncertain")
        reservation = usage_guard.get_reservation(
            attempts[0].attempt_id,
            business_id=BUSINESS,
        )
        self.assertEqual(reservation.status, ModelUsageReservationStatus.OUTCOME_UNCERTAIN)
        snapshot = usage_guard.snapshot(policy.policy_id, business_id=BUSINESS)
        self.assertEqual(snapshot.invocations_committed, 1)
        self.assertEqual(snapshot.invocations_remaining, 0)
        usage_events = usage_guard.list_events(attempts[0].attempt_id)
        self.assertCountEqual(
            [event["event_type"] for event in usage_events],
            ["reservation_created", "invocation_outcome_uncertain"],
        )
        outbox = self.connection.execute(
            """SELECT event_type,delivery_state FROM tia_model_usage_audit_outbox
               WHERE reservation_id=%s""",
            (attempts[0].attempt_id,),
        ).fetchall()
        self.assertCountEqual(
            [row[0] for row in outbox],
            ["reservation_created", "invocation_outcome_uncertain"],
        )
        self.assertTrue(all(row[1] == "PENDING" for row in outbox))
        self.assertEqual(self.capabilities.active_task_count(WORKER, task.scope), 0)
        self.connection.commit()
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")


    def test_composed_runtime_blocks_model_adapter_when_business_quota_is_exhausted(self):
        task = self._task(task_id="TIA-PG-RUNTIME-QUOTA-DENIED-001")
        self.assertTrue(self.task_store.enqueue(task, now=self.now))

        model_ledger = PostgreSQLModelInvocationLedger(self.connection)
        usage_guard = PostgreSQLModelUsageGuard(self.connection)
        policy = ModelUsagePolicy(
            policy_id="MODEL-POLICY-TIA-PG-QUOTA-DENIED",
            group_id=GROUP,
            company_id=COMPANY,
            business_id=BUSINESS,
            provider_id="synthetic-provider",
            model_id="synthetic-model",
            window_start=self.now - timedelta(minutes=1),
            window_end=self.now + timedelta(hours=1),
            invocation_limit=1,
        )
        usage_guard.add_policy(policy)
        usage_guard.reserve(
            policy_id=policy.policy_id,
            group_id=GROUP,
            company_id=COMPANY,
            business_id=BUSINESS,
            provider_id="synthetic-provider",
            model_id="synthetic-model",
            target_tier="local",
            task_id="TIA-PG-QUOTA-SEED",
            correlation_id="TIA-PG-QUOTA-SEED-CORR",
            idempotency_key="TIA-PG-QUOTA-SEED-ATTEMPT",
            reservation_id="TIA-PG-QUOTA-SEED-RESERVATION",
            occurred_at=self.now,
            actor_role_id=ROLE,
            target_id="synthetic-local-target",
            contract_version="1.0.0",
        )
        usage_guard.count_invocation(
            "TIA-PG-QUOTA-SEED-RESERVATION",
            business_id=BUSINESS,
            provider_request_id="synthetic-seed-request",
        )

        class SyntheticFoundationAuthorization:
            def authenticate_virtual_agent(inner_self, credential, *, role_id, scope):
                if credential != "synthetic-workload-credential" or role_id != ROLE or scope != task.scope:
                    raise AssertionError("synthetic Foundation identity binding mismatch")
                return SimpleNamespace(
                    principal=SimpleNamespace(employee_id=WORKER),
                    session_id=None,
                )

            def check_scope_access_as(inner_self, context, *, permission, scope):
                if context.principal.employee_id != WORKER or permission != "candidate.create" or scope != task.scope:
                    raise AssertionError("synthetic Foundation permission scope mismatch")

            def revoke_current_session_as(inner_self, context, *, reason):
                raise AssertionError("synthetic Foundation session should not be opened")

        class SyntheticCredentials:
            def get_credential(self, role_id):
                raise AssertionError("worker-bound credential resolution is required")

            def get_credential_for_worker(self, worker_id, role_id):
                if (worker_id, role_id) != (WORKER, ROLE):
                    raise AssertionError("credential request is not bound to exact worker and role")
                return "synthetic-workload-credential"

        class NeverEnteredAdapter:
            def __init__(inner_self):
                inner_self.calls = 0

            async def assert_target(inner_self, binding):
                return True

            async def generate(inner_self, request, *, execution_context):
                inner_self.calls += 1
                return ModelResponse(
                    provider_id="synthetic-provider",
                    model_id="synthetic-model",
                    finish_reason="stop",
                    output_payload={"candidates": [{"name": "Must Not Be Produced"}]},
                    input_tokens=1,
                    output_tokens=1,
                    latency_ms=1,
                    usage_metadata={"provider_request_id": "unexpected-request"},
                )

            async def cancel(inner_self, attempt_id):
                raise AssertionError("adapter must not be entered or cancelled")

        class SyntheticValidator:
            def validate(inner_self, output_contract, payload, *, scope):
                return ValidatedAgentOutput(
                    payload=payload,
                    evidence_ids=("SYNTHETIC-MODEL-EVIDENCE-001",),
                )

        adapter = NeverEnteredAdapter()
        target = ModelTarget(
            "synthetic-local-target",
            "synthetic-provider",
            "synthetic-model",
            ModelTier.LOCAL,
            (DataClassification.BUSINESS_CONFIDENTIAL,),
        )
        router = ConfiguredModelRouter(
            targets=(target,),
            routes=(ModelRoute(ROLE, target.target_id),),
        )
        registry = ModelProviderAdapterRegistry((
            ModelAdapterRegistration(
                "synthetic-provider",
                "1.0.0",
                adapter,
                ("synthetic-model",),
                readiness_check=lambda: True,
            ),
        ))
        executor = RoutedLLMRoleExecutor(
            router=router,
            registry=registry,
            validator=SyntheticValidator(),
            prompts=DEFAULT_PROMPTS,
            invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            model_usage_policy_ids={
                (BUSINESS, "synthetic-provider", "synthetic-model"): policy.policy_id,
            },
        )
        runtime = build_postgres_tia_agent_runtime(
            self.connection,
            store=self.task_store,
            foundation_authorization=SyntheticFoundationAuthorization(),
            credential_provider=SyntheticCredentials(),
            executor=executor,
            model_invocation_ledger=model_ledger,
            model_usage_guard=usage_guard,
            capability_repository=self.capabilities,
            foundation_workforce_port=self.workforce_port,
        )

        summary = asyncio.run(runtime.worker.run_once(limit=1, worker_id=WORKER))
        stored = runtime.store.get(task.task_id)
        attempts = model_ledger.list_attempts(
            task_id=task.task_id,
            task_idempotency_key=task.idempotency_key,
        )
        self.assertEqual(summary.claimed, 1)
        self.assertEqual(summary.needs_review, 1)
        self.assertEqual(summary.retried, 0)
        self.assertEqual(stored.state.value, "NEEDS_REVIEW")
        self.assertEqual(adapter.calls, 0)
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].status, "failed_before_execution")
        with self.assertRaises(ModelUsageReservationNotFound):
            usage_guard.get_reservation(attempts[0].attempt_id, business_id=BUSINESS)
        snapshot = usage_guard.snapshot(policy.policy_id, business_id=BUSINESS)
        self.assertEqual(snapshot.invocations_committed, 1)
        self.assertEqual(snapshot.invocations_remaining, 0)
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_model_usage_reservations WHERE task_id=%s",
                (task.task_id,),
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_model_usage_audit_outbox WHERE reservation_id=%s",
                (attempts[0].attempt_id,),
            ).fetchone()[0],
            0,
        )
        self.connection.commit()
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")


    def test_composed_runtime_delivers_model_usage_outbox_to_separate_foundation_audit_store(self):
        foundation_connection = psycopg.connect(DSN)
        try:
            foundation_connection.execute(f'SET search_path TO "{self.schema}"')
            foundation_connection.commit()
            foundation_audit = PostgreSQLFoundationAuditStore(foundation_connection)

            class AppendThenLoseAck:
                def __init__(inner_self, store):
                    inner_self.store = store
                    inner_self.connection = store.connection
                    inner_self.append_calls = 0

                def append(inner_self, envelope, *, transaction_ref=None):
                    inner_self.append_calls += 1
                    receipt = inner_self.store.append(envelope, transaction_ref=transaction_ref)
                    if inner_self.append_calls == 1:
                        raise RuntimeError("synthetic Foundation append acknowledgement loss")
                    return receipt

                def read_exact(inner_self, expected):
                    return inner_self.store.read_exact(expected)

            lossy_foundation_audit = AppendThenLoseAck(foundation_audit)

            model_ledger = PostgreSQLModelInvocationLedger(self.connection)
            usage_guard = PostgreSQLModelUsageGuard(self.connection)
            policy = ModelUsagePolicy(
                policy_id="MODEL-POLICY-TIA-PG-RELAY-001",
                group_id=GROUP,
                company_id=COMPANY,
                business_id=BUSINESS,
                provider_id="synthetic-provider",
                model_id="synthetic-model",
                window_start=self.now - timedelta(minutes=1),
                window_end=self.now + timedelta(hours=1),
                invocation_limit=2,
            )
            usage_guard.add_policy(policy)
            usage_guard.reserve(
                policy_id=policy.policy_id,
                group_id=GROUP,
                company_id=COMPANY,
                business_id=BUSINESS,
                provider_id="synthetic-provider",
                model_id="synthetic-model",
                target_tier="local",
                task_id="TIA-PG-RELAY-TASK",
                correlation_id="TIA-PG-RELAY-CORR",
                idempotency_key="TIA-PG-RELAY-ATTEMPT",
                reservation_id="TIA-PG-RELAY-RESERVATION",
                occurred_at=self.now,
                actor_role_id=ROLE,
                target_id="synthetic-local-target",
                contract_version="1.0.0",
                worker_id=WORKER,
                task_attempt_id="TIA-PG-RELAY-WORKER-ATTEMPT",
            )
            usage_guard.count_invocation(
                "TIA-PG-RELAY-RESERVATION",
                business_id=BUSINESS,
                provider_request_id="synthetic-relay-request",
            )

            class SyntheticFoundationAuthorization:
                def authenticate_virtual_agent(inner_self, credential, *, role_id, scope):
                    if credential != "synthetic-workload-credential":
                        raise AssertionError("unexpected synthetic Foundation credential")
                    if role_id != ROLE or scope != Scope(GROUP, COMPANY, BUSINESS):
                        raise AssertionError("model usage actor scope mismatch")
                    return SimpleNamespace(
                        principal=SimpleNamespace(employee_id=WORKER),
                        session_id=None,
                    )

                def check_scope_access_as(inner_self, context, *, permission, scope):
                    raise AssertionError("relay actor resolution does not perform task authorization")

                def revoke_current_session_as(inner_self, context, *, reason):
                    raise AssertionError("synthetic Foundation session should not be opened")

            class SyntheticCredentials:
                def get_credential(self, role_id):
                    raise AssertionError("worker-bound actor resolution is required")

                def get_credential_for_worker(self, worker_id, role_id):
                    if (worker_id, role_id) != (WORKER, ROLE):
                        raise AssertionError("relay actor resolution lost exact worker/role binding")
                    return "synthetic-workload-credential"

            executor = SimpleNamespace(
                invocation_ledger=model_ledger,
                model_usage_guard=usage_guard,
            )
            runtime = build_postgres_tia_agent_runtime(
                self.connection,
                store=self.task_store,
                foundation_authorization=SyntheticFoundationAuthorization(),
                credential_provider=SyntheticCredentials(),
                executor=executor,
                model_invocation_ledger=model_ledger,
                model_usage_guard=usage_guard,
                capability_repository=self.capabilities,
                foundation_workforce_port=self.workforce_port,
                foundation_audit_repository=lossy_foundation_audit,
            )
            self.assertTrue(runtime.model_usage_audit_delivery_configured)
            self.assertIsNot(runtime.model_usage_audit_relay.repository.connection, self.connection)

            first_batch = runtime.model_usage_audit_relay.relay_batch(limit=10)
            self.assertEqual(first_batch.attempted_count, 1)
            self.assertEqual(first_batch.delivered_count, 1)
            self.assertEqual(first_batch.failed_outbox_ids, ())
            self.assertEqual(first_batch.pending_count, 1)

            # The first Foundation append committed but its acknowledgement was
            # lost. The same relay call must exact-read-back that event, not append it again.
            second_batch = runtime.model_usage_audit_relay.relay_batch(limit=10)
            self.assertEqual(second_batch.attempted_count, 0)
            self.assertEqual(second_batch.delivered_count, 0)
            self.assertEqual(second_batch.failed_outbox_ids, ())
            self.assertEqual(second_batch.pending_count, 1)
            self.assertEqual(lossy_foundation_audit.append_calls, 1)
            self.assertEqual(runtime.model_usage_audit_relay.pending(), ())
            self.assertEqual(len(runtime.model_usage_audit_relay.witness_required()), 1)
            self.assertEqual(runtime.model_usage_audit_relay.snapshot().witness_required_count, 1)

            source_rows = self.connection.execute(
                """SELECT outbox_id,event_type,delivery_state,foundation_event_id
                   FROM tia_model_usage_audit_outbox
                   WHERE reservation_id=%s ORDER BY event_time,outbox_id""",
                ("TIA-PG-RELAY-RESERVATION",),
            ).fetchall()
            self.assertEqual(len(source_rows), 2)
            delivered_rows = [row for row in source_rows if row[2] == "DELIVERED"]
            witness_rows = [row for row in source_rows if row[1] == "invocation_counted"]
            self.assertEqual(len(delivered_rows), 1)
            self.assertEqual(delivered_rows[0][1], "reservation_created")
            self.assertEqual(delivered_rows[0][0], delivered_rows[0][3])
            self.assertEqual(len(witness_rows), 1)
            self.assertEqual(witness_rows[0][2], "PENDING")
            self.assertIsNone(witness_rows[0][3])
            foundation_rows = foundation_connection.execute(
                "SELECT event_id,actor_id FROM audit_events WHERE source_system=%s AND source_event_id=%s",
                ("tia.model_usage", delivered_rows[0][0]),
            ).fetchall()
            self.assertEqual(len(foundation_rows), 1)
            self.assertEqual(foundation_rows[0][1], WORKER)
            self.connection.commit()
            foundation_connection.commit()
            self.assertEqual(self.connection.info.transaction_status.name, "IDLE")
            self.assertEqual(foundation_connection.info.transaction_status.name, "IDLE")
        finally:
            foundation_connection.close()


    def test_composed_runtime_quarantines_incomplete_foundation_lookup(self):
        foundation_connection = psycopg.connect(DSN)
        try:
            foundation_connection.execute(f'SET search_path TO "{self.schema}"')
            foundation_connection.commit()
            foundation_audit = PostgreSQLFoundationAuditStore(foundation_connection)

            model_ledger = PostgreSQLModelInvocationLedger(self.connection)
            usage_guard = PostgreSQLModelUsageGuard(self.connection)
            policy = ModelUsagePolicy(
                policy_id="MODEL-POLICY-TIA-PG-RELAY-INCOMPLETE",
                group_id=GROUP,
                company_id=COMPANY,
                business_id=BUSINESS,
                provider_id="synthetic-provider",
                model_id="synthetic-model",
                window_start=self.now - timedelta(minutes=1),
                window_end=self.now + timedelta(hours=1),
                invocation_limit=1,
            )
            usage_guard.add_policy(policy)
            usage_guard.reserve(
                policy_id=policy.policy_id,
                group_id=GROUP,
                company_id=COMPANY,
                business_id=BUSINESS,
                provider_id="synthetic-provider",
                model_id="synthetic-model",
                target_tier="local",
                task_id="TIA-PG-RELAY-INCOMPLETE-TASK",
                correlation_id="TIA-PG-RELAY-INCOMPLETE-CORR",
                idempotency_key="TIA-PG-RELAY-INCOMPLETE-ATTEMPT",
                reservation_id="TIA-PG-RELAY-INCOMPLETE-RESERVATION",
                occurred_at=self.now,
                actor_role_id=ROLE,
                target_id="synthetic-local-target",
                contract_version="1.0.0",
                worker_id=WORKER,
                task_attempt_id="TIA-PG-RELAY-INCOMPLETE-WORKER-ATTEMPT",
            )

            class IncompleteLookupRepository:
                def __init__(inner_self, store):
                    inner_self.store = store
                    inner_self.connection = store.connection
                    inner_self.append_calls = 0

                def read_exact(inner_self, expected):
                    return ExactEventLookupResult(
                        expected.identity, ExactEventDisposition.UNKNOWN,
                    )

                def append(inner_self, envelope, *, transaction_ref=None):
                    inner_self.append_calls += 1
                    raise AssertionError("incomplete lookup must never be followed by append")

            incomplete_repository = IncompleteLookupRepository(foundation_audit)

            class SyntheticFoundationAuthorization:
                def authenticate_virtual_agent(inner_self, credential, *, role_id, scope):
                    if credential != "synthetic-workload-credential" or role_id != ROLE:
                        raise AssertionError("unexpected synthetic Foundation actor binding")
                    return SimpleNamespace(
                        principal=SimpleNamespace(employee_id=WORKER),
                        session_id=None,
                    )

                def check_scope_access_as(inner_self, context, *, permission, scope):
                    raise AssertionError("relay actor resolution does not perform task authorization")

                def revoke_current_session_as(inner_self, context, *, reason):
                    raise AssertionError("synthetic Foundation session should not be opened")

            class SyntheticCredentials:
                def get_credential(self, role_id):
                    raise AssertionError("worker-bound actor resolution is required")

                def get_credential_for_worker(self, worker_id, role_id):
                    if (worker_id, role_id) != (WORKER, ROLE):
                        raise AssertionError("relay actor resolution lost exact worker/role binding")
                    return "synthetic-workload-credential"

            executor = SimpleNamespace(
                invocation_ledger=model_ledger,
                model_usage_guard=usage_guard,
            )
            runtime = build_postgres_tia_agent_runtime(
                self.connection,
                store=self.task_store,
                foundation_authorization=SyntheticFoundationAuthorization(),
                credential_provider=SyntheticCredentials(),
                executor=executor,
                model_invocation_ledger=model_ledger,
                model_usage_guard=usage_guard,
                capability_repository=self.capabilities,
                foundation_workforce_port=self.workforce_port,
                foundation_audit_repository=incomplete_repository,
            )

            batch = runtime.model_usage_audit_relay.relay_batch(limit=1)
            self.assertEqual(batch.attempted_count, 1)
            self.assertEqual(batch.delivered_count, 0)
            self.assertEqual(len(batch.failed_outbox_ids), 1)
            self.assertEqual(batch.pending_count, 0)
            self.assertEqual(incomplete_repository.append_calls, 0)
            state = self.connection.execute(
                """SELECT delivery_state,hold_code FROM tia_model_usage_audit_outbox
                   WHERE reservation_id=%s""",
                ("TIA-PG-RELAY-INCOMPLETE-RESERVATION",),
            ).fetchone()
            self.assertEqual(state, ("QUARANTINED", "FOUNDATION_READBACK_INCOMPLETE"))
            self.assertEqual(
                foundation_connection.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE resource_id=%s",
                    ("TIA-PG-RELAY-INCOMPLETE-RESERVATION",),
                ).fetchone()[0],
                0,
            )
            self.connection.commit()
            foundation_connection.commit()
            self.assertEqual(self.connection.info.transaction_status.name, "IDLE")
            self.assertEqual(foundation_connection.info.transaction_status.name, "IDLE")
        finally:
            foundation_connection.close()

    def test_wrong_business_assignment_fails_closed_without_capacity_reservation(self):
        wrong_scope = Scope(GROUP, company_id=COMPANY, business_id="BUS-OTHER")
        task = self._task(task_id="TIA-PG-GOV-WRONG-SCOPE", scope=wrong_scope)
        self.assertTrue(self.task_store.enqueue(task, now=self.now))
        leases = self.task_store.claim(now=self.now, worker_id=WORKER)
        self.assertEqual(leases, ())
        self.assertEqual(self.capabilities.active_task_count(WORKER, wrong_scope), 0)
        stored = self.task_store.get(task.task_id)
        self.assertEqual(stored.state.value, "PENDING")


if __name__ == "__main__":
    unittest.main()
