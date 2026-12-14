"""End-to-end PostgreSQL governed task-claim integration with real Foundation ports."""
import os
from datetime import datetime, timedelta, timezone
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
from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentCompetencyEvidence, AgentEvidenceStatus,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.postgres_agent_repository import PostgreSQLAgentCapabilityRepository
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.postgres_foundation_workforce_port import PostgreSQLFoundationWorkforcePort
from tia.agents.postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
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
