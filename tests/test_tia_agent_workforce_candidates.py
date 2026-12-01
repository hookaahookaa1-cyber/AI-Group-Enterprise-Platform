import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from group_foundation.models import IdentityStatus, Scope
from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
from group_operating_systems.workforce.agent_repository import SQLiteAgentCapabilityRepository
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentEvidenceStatus, AgentCompetencyEvidence,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.recovery import AgentExecutionPolicy
from tia.agents.workforce_candidates import TIAWorkforceCandidateResolver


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
                capability_id="market_research",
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


def make_task(policy, *, requested_capabilities=("market_research",)):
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
        with self.assertRaisesRegex(RuntimeError, "outside the immutable"):
            self.resolver.resolve(self.task, policy=wrong_policy)


if __name__ == "__main__":
    unittest.main()
