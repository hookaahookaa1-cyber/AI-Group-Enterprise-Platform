import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Department, Employee,
    Group, IdentityStatus, JobRole, PrincipalIdentity, Scope,
)
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
from group_operating_systems.workforce.agent_repository import SQLiteAgentCapabilityRepository
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentEvidenceStatus, AgentCompetencyEvidence,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.recovery import AgentExecutionPolicy
from tia.agents.task_store import AgentTaskStoreError, SQLiteAgentTaskStore, StoredTaskState
from tia.agents.workforce_candidates import (
    FoundationExactWorkforceAssignmentVerifier,
    FoundationWorkerPrincipalReferenceResolver,
    TIAWorkforceCandidateResolver,
)


NOW = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)
SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")


def make_profile(employee_id, principal_ref, *, max_concurrent_tasks=2):
    return AgentCapabilityProfile(
        employee_id=employee_id,
        principal_ref=principal_ref,
        scope=Scope("GROUP-1"),
        status=AgentCapabilityStatus.ACTIVE,
        capability_evidence=(
            AgentCapabilityEvidence(
                capability_id="approved_source.search",
                evaluation_suite_ref="suite@1",
                evaluation_run_ref="run:1",
                evidence_refs=("evidence:capability:1",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-20T10:00:00+00:00",
                expires_at="2027-02-20T10:00:00+00:00",
            ),
        ),
        tool_evidence=(),
        competencies=(
            AgentCompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.ADVANCED,
                evaluation_suite_ref="suite@1",
                evaluation_run_ref="run:1",
                evidence_refs=("evidence:competency:1",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-20T10:00:00+00:00",
                expires_at="2027-02-20T10:00:00+00:00",
            ),
        ),
        supported_locales=("ar-EG",),
        max_concurrent_tasks=max_concurrent_tasks,
        last_evaluated_at="2026-11-20T10:00:00+00:00",
        updated_at="2026-11-28T10:00:00+00:00",
    )


def make_task(policy, *, requested_capabilities=("approved_source.search",)):
    return AgentTaskEnvelope(
        task_id="TASK-CANDIDATES",
        role_id="tia.agent.discovery",
        scope=SCOPE,
        correlation_id="corr:1",
        request_id="REQ-1",
        input_contract="DiscoveryProfile",
        input_payload={"product": "test"},
        expected_output_contract="SourcedCandidateSet",
        idempotency_key="idem:1",
        created_at=NOW,
        deadline_at=NOW + timedelta(minutes=10),
        requested_capabilities=requested_capabilities,
        execution_policy=policy,
    )


class WorkforceCandidateResolverTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.profiles = SQLiteAgentCapabilityRepository(self.connection)
        self.primary = make_profile("EMP-PRIMARY", "principal:primary")
        self.alternate = make_profile("EMP-ALTERNATE", "principal:alternate")
        self.profiles.create(self.primary)
        self.profiles.create(self.alternate)
        self.connection.commit()
        self.policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
        )
        self.task = make_task(self.policy)
        self.foundation = SimpleNamespace(
            employees={
                "EMP-PRIMARY": SimpleNamespace(workforce_type="virtual"),
                "EMP-ALTERNATE": SimpleNamespace(workforce_type="virtual"),
            },
            identities={
                "identity:primary": SimpleNamespace(
                    employee_id="EMP-PRIMARY", principal_type="virtual_agent",
                    status=IdentityStatus.ACTIVE,
                ),
                "identity:alternate": SimpleNamespace(
                    employee_id="EMP-ALTERNATE", principal_type="virtual_agent",
                    status=IdentityStatus.ACTIVE,
                ),
            },
        )

        class PrincipalRefs:
            def resolve_principal_ref(inner, worker_id):
                return {
                    "EMP-PRIMARY": "principal:primary",
                    "EMP-ALTERNATE": "principal:alternate",
                }[worker_id]

        class Assignments:
            def has_active_assignment(inner, employee_id, *, scope, allowed_role_ids):
                return (
                    scope == SCOPE
                    and allowed_role_ids == ("tia.agent.discovery",)
                    and employee_id in {"EMP-PRIMARY", "EMP-ALTERNATE"}
                )

        self.resolver = TIAWorkforceCandidateResolver(
            foundation_repository=self.foundation,
            principal_reference_resolver=PrincipalRefs(),
            assignment_verifier=Assignments(),
            profile_repository=self.profiles,
            matching_engine=AgentCapabilityMatchingEngine(),
            clock=lambda: NOW,
        )

    def tearDown(self):
        self.connection.close()

    def test_resolves_primary_and_approved_alternate_from_authoritative_sources(self):
        result = self.resolver.resolve(self.task)
        self.assertEqual(
            tuple(item.worker_id for item in result.eligible_candidates),
            ("EMP-PRIMARY", "EMP-ALTERNATE"),
        )
        self.assertEqual(result.task_id, self.task.task_id)
        self.assertEqual(result.observed_at, NOW)
        self.assertEqual(result.rejected_candidates, ())

    def test_rejects_inactive_identity_and_unapproved_worker(self):
        self.foundation.identities["identity:alternate"] = SimpleNamespace(
            employee_id="EMP-ALTERNATE", principal_type="virtual_agent",
            status=IdentityStatus.SUSPENDED,
        )
        result = self.resolver.resolve(self.task)
        self.assertEqual(tuple(x.worker_id for x in result.eligible_candidates), ("EMP-PRIMARY",))
        self.assertEqual(result.rejected_candidates[0].reason_code, "FOUNDATION_IDENTITY_NOT_ACTIVE")

    def test_rejects_capacity_exhaustion_without_reserving_a_slot(self):
        self.profiles.reserve_task_slot(
            employee_id="EMP-PRIMARY", task_id="OTHER-TASK-1",
            scope=SCOPE, updated_at=NOW.isoformat(),
        )
        self.profiles.reserve_task_slot(
            employee_id="EMP-PRIMARY", task_id="OTHER-TASK-2",
            scope=SCOPE, updated_at=NOW.isoformat(),
        )
        result = self.resolver.resolve(self.task)
        self.assertNotIn("EMP-PRIMARY", tuple(x.worker_id for x in result.eligible_candidates))
        self.assertEqual(
            next(x.reason_code for x in result.rejected_candidates if x.worker_id == "EMP-PRIMARY"),
            "WORKER_CAPACITY_UNAVAILABLE",
        )
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 2)

    def test_rejects_missing_foundation_assignment(self):
        class DeniedAssignments:
            def has_active_assignment(inner, employee_id, *, scope, allowed_role_ids):
                return False

        self.resolver.assignment_verifier = DeniedAssignments()
        result = self.resolver.resolve(self.task)
        self.assertEqual(result.eligible_candidates, ())
        self.assertTrue(all(
            item.reason_code == "FOUNDATION_ROLE_ASSIGNMENT_NOT_ACTIVE"
            for item in result.rejected_candidates
        ))

    def test_requires_immutable_task_policy_and_exact_task_role(self):
        ungoverned = replace(self.task, execution_policy=None)
        with self.assertRaisesRegex(RuntimeError, "immutable governed execution policy"):
            self.resolver.resolve(ungoverned)
        wrong_policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=("tia.agent.verification",),
        )
        with self.assertRaisesRegex(RuntimeError, "differs from the immutable"):
            self.resolver.resolve(self.task, policy=wrong_policy)


class AtomicPrimaryCapacityClaimTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.profiles = SQLiteAgentCapabilityRepository(self.connection)
        self.profiles.create(make_profile("EMP-PRIMARY", "principal:primary", max_concurrent_tasks=1))
        self.profiles.create(make_profile("EMP-ALTERNATE", "principal:alternate"))
        self.connection.commit()
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1,
            max_failovers=1,
        )
        self.task = make_task(policy)
        self.foundation = SimpleNamespace(
            employees={
                "EMP-PRIMARY": SimpleNamespace(workforce_type="virtual"),
                "EMP-ALTERNATE": SimpleNamespace(workforce_type="virtual"),
            },
            identities={
                "id:p": SimpleNamespace(employee_id="EMP-PRIMARY", principal_type="virtual_agent", status=IdentityStatus.ACTIVE),
                "id:a": SimpleNamespace(employee_id="EMP-ALTERNATE", principal_type="virtual_agent", status=IdentityStatus.ACTIVE),
            },
        )

        class PrincipalRefs:
            def resolve_principal_ref(inner, worker_id):
                return {"EMP-PRIMARY": "principal:primary", "EMP-ALTERNATE": "principal:alternate"}[worker_id]

        class Assignments:
            def has_active_assignment(inner, employee_id, *, scope, allowed_role_ids):
                return employee_id in {"EMP-PRIMARY", "EMP-ALTERNATE"} and scope == SCOPE and allowed_role_ids == ("tia.agent.discovery",)

        self.resolver = TIAWorkforceCandidateResolver(
            foundation_repository=self.foundation,
            principal_reference_resolver=PrincipalRefs(),
            assignment_verifier=Assignments(),
            profile_repository=self.profiles,
            matching_engine=AgentCapabilityMatchingEngine(),
            clock=lambda: NOW,
        )
        self.store = SQLiteAgentTaskStore(
            self.connection,
            lease_seconds=10,
            max_attempts=3,
            workforce_candidate_resolver=self.resolver,
            require_governed_candidate_resolution=True,
        )
        self.store.enqueue(self.task, now=NOW)

    def tearDown(self):
        self.connection.close()

    def _result(self):
        return AgentTaskResult(
            task_id=self.task.task_id,
            role_id=self.task.role_id,
            scope=self.task.scope,
            correlation_id=self.task.correlation_id,
            status=AgentTaskStatus.SUCCEEDED,
            output_contract=self.task.expected_output_contract,
            output_payload={"candidates": []},
            evidence_ids=("EVIDENCE-1",),
            warnings=(),
            started_at=NOW,
            finished_at=NOW + timedelta(seconds=1),
        )

    def test_claim_atomically_reserves_primary_capacity_and_completion_releases_it(self):
        lease = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 1)
        self.assertEqual(lease.worker_id, "EMP-PRIMARY")
        self.assertEqual(
            self.store.list_attempt_events(self.task.task_id)[0].event_type,
            "claimed",
        )
        self.store.complete(
            self.task.task_id, lease.claim_token, self._result(),
            now=NOW + timedelta(seconds=1),
            fencing_generation=lease.fencing_generation,
        )
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 0)
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.SUCCEEDED)

    def test_full_capacity_prevents_claim_and_leaves_task_pending(self):
        active_task = replace(
            self.task,
            task_id="TASK-ACTIVE",
            idempotency_key="idem:active",
        )
        self.store.enqueue(active_task, now=NOW)
        active_lease = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(active_lease.task.task_id, active_task.task_id)
        leases = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")
        self.assertEqual(leases, ())
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.PENDING)
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 1)

    def test_retry_releases_capacity_and_primary_retry_budget_is_enforced(self):
        first = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")[0]
        self.store.retry(
            self.task.task_id, first.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=NOW + timedelta(seconds=1), delay_seconds=0,
            fencing_generation=first.fencing_generation,
        )
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 0)
        second = self.store.claim(now=NOW + timedelta(seconds=2), worker_id="EMP-PRIMARY")[0]
        self.store.retry(
            self.task.task_id, second.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=NOW + timedelta(seconds=3), delay_seconds=0,
            fencing_generation=second.fencing_generation,
        )
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 0)
        self.assertEqual(
            self.store.claim(now=NOW + timedelta(seconds=4), worker_id="EMP-PRIMARY"),
            (),
        )
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.DEAD_LETTER)
        self.assertEqual(stored.last_error, "PRIMARY_WORKER_RETRY_BUDGET_EXHAUSTED")

    def test_expired_lease_releases_capacity_but_quarantines_task(self):
        self.store.claim(now=NOW, worker_id="EMP-PRIMARY")
        leases = self.store.claim(now=NOW + timedelta(seconds=11), worker_id="EMP-PRIMARY")
        self.assertEqual(leases, ())
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 0)
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.NEEDS_REVIEW)

    def _occupy_primary_capacity(self):
        busy = replace(
            self.task,
            task_id="TASK-PRIMARY-BUSY",
            idempotency_key="idem:primary-busy",
            created_at=NOW - timedelta(seconds=1),
        )
        self.store.enqueue(busy, now=NOW - timedelta(seconds=1))
        lease = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(lease.task.task_id, busy.task_id)
        return lease

    def test_alternate_claims_remain_disabled_by_default_even_when_primary_is_full(self):
        self._occupy_primary_capacity()
        self.assertEqual(
            self.store.claim(now=NOW, worker_id="EMP-ALTERNATE"),
            (),
        )
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.PENDING)

    def test_opt_in_alternate_claim_is_atomic_and_records_exact_worker_attempt(self):
        self._occupy_primary_capacity()
        self.store.configure_workforce_candidate_resolution(
            self.resolver, required=True, allow_initial_alternate_claims=True,
        )
        lease = self.store.claim(now=NOW, worker_id="EMP-ALTERNATE")[0]
        self.assertEqual(lease.task.task_id, self.task.task_id)
        self.assertEqual(lease.worker_id, "EMP-ALTERNATE")
        self.assertEqual(self.store.get(self.task.task_id).selected_worker_id, "EMP-ALTERNATE")
        self.assertTrue(self.store.is_attempt_current(
            self.task.task_id, "EMP-ALTERNATE", lease.attempt_id,
            lease.fencing_generation, now=NOW,
        ))
        self.assertFalse(self.store.is_attempt_current(
            self.task.task_id, "EMP-PRIMARY", lease.attempt_id,
            lease.fencing_generation, now=NOW,
        ))
        events = self.store.list_attempt_events(self.task.task_id)
        self.assertEqual(
            [event.event_type for event in events],
            ["alternate_worker_selected", "claimed"],
        )
        self.assertTrue(all(event.worker_id == "EMP-ALTERNATE" for event in events))
        self.assertEqual(self.profiles.active_task_count("EMP-ALTERNATE", SCOPE), 1)

    def test_inactive_primary_identity_allows_approved_alternate_initial_claim(self):
        self.foundation.identities["id:p"] = SimpleNamespace(
            employee_id="EMP-PRIMARY", principal_type="virtual_agent",
            status=IdentityStatus.SUSPENDED,
        )
        self.store.configure_workforce_candidate_resolution(
            self.resolver, required=True, allow_initial_alternate_claims=True,
        )
        lease = self.store.claim(now=NOW, worker_id="EMP-ALTERNATE")[0]
        self.assertEqual(lease.worker_id, "EMP-ALTERNATE")
        self.assertEqual(self.store.get(self.task.task_id).selected_worker_id, "EMP-ALTERNATE")

    def test_primary_role_authorization_denial_does_not_fall_through_to_alternate(self):
        class AlternateOnlyAssignments:
            def has_active_assignment(inner, employee_id, *, scope, allowed_role_ids):
                return (
                    employee_id == "EMP-ALTERNATE"
                    and scope == SCOPE
                    and allowed_role_ids == ("tia.agent.discovery",)
                )
        self.resolver.assignment_verifier = AlternateOnlyAssignments()
        self.store.configure_workforce_candidate_resolution(
            self.resolver, required=True, allow_initial_alternate_claims=True,
        )
        self.assertEqual(
            self.store.claim(now=NOW, worker_id="EMP-ALTERNATE"),
            (),
        )
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.PENDING)

    def test_alternate_cannot_take_over_after_primary_attempt_has_started(self):
        first = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")[0]
        self.store.retry(
            self.task.task_id, first.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=NOW + timedelta(seconds=1), delay_seconds=0,
            fencing_generation=first.fencing_generation,
        )
        self.foundation.identities["id:p"] = SimpleNamespace(
            employee_id="EMP-PRIMARY", principal_type="virtual_agent",
            status=IdentityStatus.SUSPENDED,
        )
        self.store.configure_workforce_candidate_resolution(
            self.resolver, required=True, allow_initial_alternate_claims=True,
        )
        self.assertEqual(
            self.store.claim(now=NOW + timedelta(seconds=2), worker_id="EMP-ALTERNATE"),
            (),
        )

    def test_alternate_retry_remains_pinned_to_the_initially_selected_alternate(self):
        self._occupy_primary_capacity()
        self.store.configure_workforce_candidate_resolution(
            self.resolver, required=True, allow_initial_alternate_claims=True,
        )
        first = self.store.claim(now=NOW, worker_id="EMP-ALTERNATE")[0]
        self.store.retry(
            self.task.task_id, first.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=NOW + timedelta(seconds=1), delay_seconds=0,
            fencing_generation=first.fencing_generation,
        )
        self.assertEqual(
            self.store.claim(now=NOW + timedelta(seconds=2), worker_id="EMP-PRIMARY"),
            (),
        )
        second = self.store.claim(now=NOW + timedelta(seconds=2), worker_id="EMP-ALTERNATE")[0]
        self.assertEqual(second.worker_id, "EMP-ALTERNATE")
        self.assertNotEqual(second.attempt_id, first.attempt_id)

    def test_governed_claim_fails_closed_without_resolver_when_required(self):
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(ValueError, "requires an authoritative workforce resolver"):
                SQLiteAgentTaskStore(
                    other, require_governed_candidate_resolution=True,
                )
        finally:
            other.close()


    def test_sqlite_foundation_read_model_refreshes_inside_atomic_claim(self):
        connection = sqlite3.connect(":memory:", isolation_level=None)
        try:
            foundation = SQLiteRegistryRepository(connection=connection)
            foundation.add_group(Group("GROUP-1", "Group"))
            foundation.add_company(Company("COMPANY-1", "GROUP-1", "Company"))
            foundation.add_business(Business("BUSINESS-1", "GROUP-1", "COMPANY-1", "Business"))
            foundation.add_department(Department("DEPT-1", "TIA"))
            foundation.add_employee(Employee("EMP-PRIMARY", "Primary Agent", "virtual"))
            foundation.add_role(JobRole("tia.agent.discovery", "Discovery Agent", "DEPT-1"))
            foundation.add_identity(PrincipalIdentity(
                "IDENTITY-PRIMARY", "EMP-PRIMARY", "virtual_agent", IdentityStatus.ACTIVE,
            ))
            foundation.add_assignment(Assignment(
                "ASSIGNMENT-PRIMARY", "EMP-PRIMARY", "tia.agent.discovery",
                SCOPE, AssignmentStatus.ASSIGNED,
            ))
            profiles = SQLiteAgentCapabilityRepository(connection)
            profiles.create(make_profile("EMP-PRIMARY", "principal:IDENTITY-PRIMARY", max_concurrent_tasks=1))
            connection.commit()
            policy = AgentExecutionPolicy(
                policy_version="v1",
                primary_worker_id="EMP-PRIMARY",
                allowed_alternate_worker_ids=(),
                allowed_role_ids=("tia.agent.discovery",),
                max_same_worker_retries=0,
            )
            task = make_task(policy)
            resolver = TIAWorkforceCandidateResolver(
                foundation_repository=foundation,
                principal_reference_resolver=FoundationWorkerPrincipalReferenceResolver(foundation),
                assignment_verifier=FoundationExactWorkforceAssignmentVerifier(foundation),
                profile_repository=profiles,
                matching_engine=AgentCapabilityMatchingEngine(),
                clock=lambda: NOW,
            )
            store = SQLiteAgentTaskStore(
                connection,
                workforce_candidate_resolver=resolver,
                require_governed_candidate_resolution=True,
            )
            store.enqueue(task, now=NOW)
            lease = store.claim(now=NOW, worker_id="EMP-PRIMARY")
            self.assertEqual(len(lease), 1)
            self.assertEqual(profiles.active_task_count("EMP-PRIMARY", SCOPE), 1)
        finally:
            connection.close()



    def test_pending_task_orphan_reservation_is_released_before_candidate_matching(self):
        self.profiles.reserve_task_slot(
            employee_id="EMP-PRIMARY",
            task_id=self.task.task_id,
            scope=SCOPE,
            updated_at=NOW.isoformat(),
        )
        self.connection.commit()
        lease = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")
        self.assertEqual(len(lease), 1)
        self.assertEqual(self.profiles.active_task_count("EMP-PRIMARY", SCOPE), 1)

    def test_active_governed_task_without_capacity_reservation_blocks_new_claims(self):
        lease = self.store.claim(now=NOW, worker_id="EMP-PRIMARY")[0]
        self.profiles.release_task_slot(
            self.task.task_id, updated_at=(NOW + timedelta(seconds=1)).isoformat(),
        )
        self.connection.commit()
        second_task = replace(
            self.task,
            task_id="TASK-CANDIDATES-SECOND",
            idempotency_key="idem:second",
        )
        self.store.enqueue(second_task, now=NOW + timedelta(seconds=1))
        with self.assertRaisesRegex(AgentTaskStoreError, "missing its exact worker capacity reservation"):
            self.store.claim(now=NOW + timedelta(seconds=2), worker_id="EMP-PRIMARY")
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)
        self.assertEqual(self.store.get(second_task.task_id).state, StoredTaskState.PENDING)
        self.assertEqual(self.store.list_attempt_events(second_task.task_id), ())
        self.assertTrue(lease.claim_token)

    def test_active_governed_task_with_wrong_worker_reservation_blocks_new_claims(self):
        self.store.claim(now=NOW, worker_id="EMP-PRIMARY")
        self.connection.execute(
            "UPDATE group_agent_task_reservations SET employee_id='EMP-ALTERNATE' WHERE task_id=?",
            (self.task.task_id,),
        )
        self.connection.commit()
        with self.assertRaisesRegex(AgentTaskStoreError, "missing its exact worker capacity reservation"):
            self.store.claim(now=NOW + timedelta(seconds=1), worker_id="EMP-PRIMARY")
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)



class FileBackedWorkforceCapacityRaceTests(unittest.TestCase):
    def _stack(self, database_path, *, seed=False):
        connection = sqlite3.connect(
            database_path, timeout=10, check_same_thread=False, isolation_level=None,
        )
        foundation = SQLiteRegistryRepository(connection=connection)
        profiles = SQLiteAgentCapabilityRepository(connection)
        if seed:
            foundation.add_group(Group("GROUP-1", "Group"))
            foundation.add_company(Company("COMPANY-1", "GROUP-1", "Company"))
            foundation.add_business(Business("BUSINESS-1", "GROUP-1", "COMPANY-1", "Business"))
            foundation.add_department(Department("DEPT-1", "TIA"))
            foundation.add_employee(Employee("EMP-PRIMARY", "Primary Agent", "virtual"))
            foundation.add_role(JobRole("tia.agent.discovery", "Discovery Agent", "DEPT-1"))
            foundation.add_identity(PrincipalIdentity(
                "IDENTITY-PRIMARY", "EMP-PRIMARY", "virtual_agent", IdentityStatus.ACTIVE,
            ))
            foundation.add_assignment(Assignment(
                "ASSIGNMENT-PRIMARY", "EMP-PRIMARY", "tia.agent.discovery",
                SCOPE, AssignmentStatus.ASSIGNED,
            ))
            profiles.create(make_profile(
                "EMP-PRIMARY", "principal:IDENTITY-PRIMARY", max_concurrent_tasks=1,
            ))
        resolver = TIAWorkforceCandidateResolver(
            foundation_repository=foundation,
            principal_reference_resolver=FoundationWorkerPrincipalReferenceResolver(foundation),
            assignment_verifier=FoundationExactWorkforceAssignmentVerifier(foundation),
            profile_repository=profiles,
            matching_engine=AgentCapabilityMatchingEngine(),
            clock=lambda: NOW,
        )
        store = SQLiteAgentTaskStore(
            connection,
            lease_seconds=10,
            max_attempts=3,
            workforce_candidate_resolver=resolver,
            require_governed_candidate_resolution=True,
        )
        return connection, profiles, store

    def _policy(self):
        return AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1,
        )

    def test_two_connections_cannot_overbook_one_primary_worker_slot(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = f"{directory}/tia-capacity.db"
            connection1, profiles1, store1 = self._stack(database_path, seed=True)
            connection2, profiles2, store2 = self._stack(database_path)
            try:
                first_task = make_task(self._policy())
                second_task = replace(
                    first_task,
                    task_id="TASK-CANDIDATES-SECOND",
                    idempotency_key="idem:second",
                )
                store1.enqueue(first_task, now=NOW)
                store1.enqueue(second_task, now=NOW)
                barrier = Barrier(2)

                def claim(store):
                    barrier.wait(timeout=5)
                    return store.claim(now=NOW, worker_id="EMP-PRIMARY")

                with ThreadPoolExecutor(max_workers=2) as pool:
                    future1 = pool.submit(claim, store1)
                    future2 = pool.submit(claim, store2)
                    leases1 = future1.result(timeout=15)
                    leases2 = future2.result(timeout=15)

                self.assertEqual(len(leases1) + len(leases2), 1)
                self.assertEqual(profiles1.active_task_count("EMP-PRIMARY", SCOPE), 1)
                self.assertEqual(profiles2.active_task_count("EMP-PRIMARY", SCOPE), 1)
                claimed = [
                    event
                    for task_id in (first_task.task_id, second_task.task_id)
                    for event in store1.list_attempt_events(task_id)
                    if event.event_type == "claimed"
                ]
                self.assertEqual(len(claimed), 1)
            finally:
                connection2.close()
                connection1.close()

    def test_expired_lease_releases_reservation_after_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = f"{directory}/tia-restart.db"
            connection1, profiles1, store1 = self._stack(database_path, seed=True)
            task = make_task(self._policy())
            try:
                store1.enqueue(task, now=NOW)
                leases = store1.claim(now=NOW, worker_id="EMP-PRIMARY")
                self.assertEqual(len(leases), 1)
                self.assertEqual(profiles1.active_task_count("EMP-PRIMARY", SCOPE), 1)
            finally:
                connection1.close()

            connection2, profiles2, store2 = self._stack(database_path)
            try:
                reclaimed = store2.claim(
                    now=NOW + timedelta(seconds=11),
                    worker_id="EMP-PRIMARY",
                )
                self.assertEqual(reclaimed, ())
                self.assertEqual(store2.get(task.task_id).state, StoredTaskState.NEEDS_REVIEW)
                self.assertEqual(
                    store2.get(task.task_id).last_error,
                    "LEASE_EXPIRED_OUTCOME_UNKNOWN",
                )
                self.assertEqual(profiles2.active_task_count("EMP-PRIMARY", SCOPE), 0)
                events = store2.list_attempt_events(task.task_id)
                self.assertEqual(
                    [event.event_type for event in events],
                    ["claimed", "lease_expired_outcome_unknown"],
                )
            finally:
                connection2.close()




if __name__ == "__main__":
    unittest.main()
