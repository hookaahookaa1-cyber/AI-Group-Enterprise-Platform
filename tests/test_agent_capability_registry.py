import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence,
    AgentCapabilityProfile,
    AgentCapabilityStatus,
    AgentCompetencyEvidence,
    AgentEvidenceStatus,
    AgentToolEvidence,
)
from group_operating_systems.workforce.agent_repository import (
    AgentCapabilityProfileExists,
    AgentCapabilityConcurrencyConflict,
    AgentCapabilityRepositoryError,
    SQLiteAgentCapabilityRepository,
)
from group_operating_systems.workforce.agent_matching import (
    AgentAssigneeIneligible,
    AgentCapabilityAssigneeVerifier,
    AgentCapabilityMatchingEngine,
)
from group_operating_systems.workforce.agent_service import (
    AgentCapabilityProfileService,
    AgentCapabilityProfileServiceError,
)
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.lifecycle_application import TaskLifecycleApplicationService
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository
from group_operating_systems.workforce.assignment import (
    CompositeWorkforceAssigneeVerifier,
    WorkforceAssigneeRoutingError,
)


NOW = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)
NOW_ISO = "2026-11-28T10:00:00+00:00"


def profile(*, max_concurrent_tasks=2, status=AgentCapabilityStatus.ACTIVE):
    return AgentCapabilityProfile(
        employee_id="EMP-AGENT-007",
        principal_ref="principal:agent-007",
        scope=Scope("GROUP-001"),
        status=status,
        capability_evidence=(
            AgentCapabilityEvidence(
                capability_id="market_research",
                evaluation_suite_ref="STR-EVAL-001@1.0.0",
                evaluation_run_ref="run:STR-EVAL-001:2026-11-20",
                evidence_refs=("evidence://eval/market-research",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-20T10:00:00+00:00",
                expires_at="2027-02-20T10:00:00+00:00",
            ),
        ),
        tool_evidence=(
            AgentToolEvidence(
                tool_ref="research.search@1.0.0",
                evaluation_suite_ref="STR-EVAL-001@1.0.0",
                evaluation_run_ref="run:STR-EVAL-001:2026-11-20",
                evidence_refs=("evidence://eval/research-search",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-20T10:00:00+00:00",
                expires_at="2027-02-20T10:00:00+00:00",
            ),
        ),
        competencies=(
            AgentCompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.ADVANCED,
                evaluation_suite_ref="STR-EVAL-001@1.0.0",
                evaluation_run_ref="run:STR-EVAL-001:2026-11-20",
                evidence_refs=("evidence://eval/market-analysis",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-20T10:00:00+00:00",
                expires_at="2027-02-20T10:00:00+00:00",
            ),
        ),
        supported_locales=("ar-EG", "en"),
        max_concurrent_tasks=max_concurrent_tasks,
        last_evaluated_at="2026-11-20T10:00:00+00:00",
        updated_at=NOW_ISO,
        model_profile_ref="model-profile:strategy-agent@1.0.0",
        version=1,
    )


def task_definition(**overrides):
    values = {
        "required_capabilities": ("market_research",),
        "allowed_tool_refs": ("research.search@1.0.0",),
        "required_competencies": ("market_analysis",),
        "required_competency_levels": {"market_analysis": ProficiencyLevel.INTERMEDIATE},
        "allowed_role_ids": ("group.agent.strategy",),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def trusted_context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal:owner",
            employee_id="EMP-OWNER",
            issuer="https://identity.example",
            subject="owner",
        ),
        authenticated_at=NOW_ISO,
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-agent",
    )


class ContextVerifier:
    def verify(self, context):
        return context


class Authorizer:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    def require_scope(self, actor_id, permission, scope):
        self.calls.append((actor_id, permission, scope))
        if self.error:
            raise self.error


class EmployeeDirectory:
    def employee_principal_matches(self, employee_id, principal_ref, *, group_id):
        return (
            employee_id == "EMP-AGENT-007"
            and principal_ref == "principal:agent-007"
            and group_id == "GROUP-001"
        )


class ProfileAudit:
    def __init__(self):
        self.events = []

    def record_agent_profile_event(self, **event):
        self.events.append(event)


class PrincipalResolver:
    def resolve_employee_id(self, principal_ref):
        return {"principal:agent-007": "EMP-AGENT-007"}.get(principal_ref)


class ActiveAssignmentVerifier:
    def __init__(self, active=True):
        self.active = active
        self.calls = []

    def has_active_assignment(self, employee_id, *, scope, allowed_role_ids):
        self.calls.append((employee_id, scope, allowed_role_ids))
        return self.active


class MatchAccessAuthorizer:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []

    def require_match_access(self, scope):
        self.calls.append(scope)
        if not self.allowed:
            raise PermissionError("Agent capability matching denied")


class MatchAudit:
    def __init__(self):
        self.events = []

    def record_agent_capability_match(self, **event):
        self.events.append(event)


class AgentCapabilityRegistryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteAgentCapabilityRepository(self.connection)
        self.profile = profile()
        self.repository.create(self.profile)
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_profile_round_trip_and_version_history(self):
        self.assertEqual(self.repository.get("EMP-AGENT-007"), self.profile)
        updated = replace(
            self.profile,
            version=2,
            max_concurrent_tasks=3,
            updated_at="2026-11-28T11:00:00+00:00",
        )
        self.repository.save(updated, expected_version=1)
        self.assertEqual(self.repository.get("EMP-AGENT-007"), updated)
        self.assertEqual(self.repository.get_version("EMP-AGENT-007", 1), self.profile)

    def test_duplicate_and_stale_profile_updates_are_rejected(self):
        with self.assertRaises(AgentCapabilityProfileExists):
            self.repository.create(self.profile)
        updated = replace(self.profile, version=2, updated_at="2026-11-28T11:00:00+00:00")
        self.repository.save(updated, expected_version=1)
        with self.assertRaises(AgentCapabilityConcurrencyConflict):
            self.repository.save(replace(updated, version=2), expected_version=1)

    def test_agent_profile_does_not_contain_persona_or_voice_attributes(self):
        fields = set(AgentCapabilityProfile.__dataclass_fields__)
        self.assertFalse({
            "display_name", "voice", "voice_id", "persona",
            "communication_style", "preferred_address",
        } & fields)

    def test_level_zero_cannot_be_recorded_as_agent_competency_evidence(self):
        with self.assertRaisesRegex(ValueError, "Level 0"):
            AgentCompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.NOT_ASSESSED,
                evaluation_suite_ref="STR-EVAL-001@1.0.0",
                evaluation_run_ref="run:STR-EVAL-001:not-assessed",
                evidence_refs=("evidence://eval/not-assessed",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at=NOW_ISO,
                expires_at="2027-02-20T10:00:00+00:00",
            )

    def test_exact_tool_version_and_evaluation_evidence_are_required(self):
        with self.assertRaisesRegex(ValueError, "exact tool_id@version"):
            replace(
                self.profile,
                tool_evidence=(replace(self.profile.tool_evidence[0], tool_ref="research.search"),),
            )
        with self.assertRaisesRegex(ValueError, "Active agent profiles require"):
            replace(
                self.profile,
                status=AgentCapabilityStatus.ACTIVE,
                capability_evidence=(),
            )

    def test_task_slot_reservations_enforce_concurrency_and_release(self):
        scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-AGENT-007", task_id="TASK-1", scope=scope, updated_at=NOW_ISO,
        ))
        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-AGENT-007", task_id="TASK-1", scope=scope, updated_at=NOW_ISO,
        ))
        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-AGENT-007", task_id="TASK-2", scope=scope, updated_at=NOW_ISO,
        ))
        self.assertFalse(self.repository.reserve_task_slot(
            employee_id="EMP-AGENT-007", task_id="TASK-3", scope=scope, updated_at=NOW_ISO,
        ))
        self.repository.release_task_slot("TASK-1", updated_at=NOW_ISO)
        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-AGENT-007", task_id="TASK-3", scope=scope, updated_at=NOW_ISO,
        ))

    def test_profile_cannot_reduce_concurrency_below_active_task_slots(self):
        self.repository.reserve_task_slot(
            employee_id="EMP-AGENT-007", task_id="TASK-1",
            scope=Scope("GROUP-001"), updated_at=NOW_ISO,
        )
        self.repository.reserve_task_slot(
            employee_id="EMP-AGENT-007", task_id="TASK-2",
            scope=Scope("GROUP-001"), updated_at=NOW_ISO,
        )
        reduced = replace(
            self.profile,
            version=2,
            max_concurrent_tasks=1,
            updated_at="2026-11-28T11:00:00+00:00",
        )
        with self.assertRaises(AgentCapabilityRepositoryError):
            self.repository.save(reduced, expected_version=1)

    def test_matching_requires_verified_capabilities_tools_and_competencies(self):
        decision = AgentCapabilityMatchingEngine().evaluate(
            self.profile, task_definition(),
            Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
            active_task_count=0, now=NOW,
        )
        self.assertTrue(decision.eligible)
        self.assertEqual(decision.reason_codes, ())

    def test_matching_rejects_missing_or_expired_tool_and_capability_evidence(self):
        expired_tool = replace(
            self.profile.tool_evidence[0],
            status=AgentEvidenceStatus.EXPIRED,
        )
        reduced = replace(self.profile, tool_evidence=(expired_tool,))
        decision = AgentCapabilityMatchingEngine().evaluate(
            reduced, task_definition(),
            Scope("GROUP-001"), active_task_count=0, now=NOW,
        )
        self.assertFalse(decision.eligible)
        self.assertIn("required_tool_version_not_verified", decision.reason_codes)
        no_capability = replace(self.profile, capability_evidence=(
            replace(self.profile.capability_evidence[0], status=AgentEvidenceStatus.REVOKED),
        ))
        decision = AgentCapabilityMatchingEngine().evaluate(
            no_capability, task_definition(),
            Scope("GROUP-001"), active_task_count=0, now=NOW,
        )
        self.assertIn("required_capability_not_verified", decision.reason_codes)

    def test_matching_rejects_concurrency_exhaustion_and_competency_gap(self):
        decision = AgentCapabilityMatchingEngine().evaluate(
            self.profile, task_definition(),
            Scope("GROUP-001"), active_task_count=2, now=NOW,
        )
        self.assertIn("agent_concurrency_capacity_exhausted", decision.reason_codes)
        low = replace(
            self.profile,
            competencies=(replace(
                self.profile.competencies[0],
                proficiency=ProficiencyLevel.BASIC,
            ),),
        )
        decision = AgentCapabilityMatchingEngine().evaluate(
            low, task_definition(),
            Scope("GROUP-001"), active_task_count=0, now=NOW,
        )
        self.assertIn("competency_proficiency_gap", decision.reason_codes)

    def test_agent_assignee_verifier_checks_foundation_and_reserves_slot(self):
        verifier = AgentCapabilityAssigneeVerifier(
            principal_resolver=PrincipalResolver(),
            assignment_verifier=ActiveAssignmentVerifier(),
            profile_repository=self.repository,
            profile_access_authorizer=MatchAccessAuthorizer(),
            matching_engine=AgentCapabilityMatchingEngine(),
            audit_sink=MatchAudit(),
            clock=lambda: NOW,
        )
        employee_id = verifier.resolve_eligible_assignee(
            "principal:agent-007",
            package=SimpleNamespace(task=task_definition()),
            scope=Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
            task_id="TASK-AGENT-ASSIGN",
        )
        self.assertEqual(employee_id, "EMP-AGENT-007")
        self.assertEqual(self.repository.active_task_count(employee_id, Scope("GROUP-001")), 1)
        verifier.release_capacity("TASK-AGENT-ASSIGN")
        self.assertEqual(self.repository.active_task_count(employee_id, Scope("GROUP-001")), 0)

    def test_agent_assignee_verifier_fails_closed_on_role_access_and_binding(self):
        verifier = AgentCapabilityAssigneeVerifier(
            principal_resolver=PrincipalResolver(),
            assignment_verifier=ActiveAssignmentVerifier(active=False),
            profile_repository=self.repository,
            profile_access_authorizer=MatchAccessAuthorizer(),
            matching_engine=AgentCapabilityMatchingEngine(),
            audit_sink=MatchAudit(),
            clock=lambda: NOW,
        )
        with self.assertRaises(AgentAssigneeIneligible):
            verifier.resolve_eligible_assignee(
                "principal:agent-007",
                package=SimpleNamespace(task=task_definition()),
                scope=Scope("GROUP-001"),
                task_id="TASK-DENIED-1",
            )
        verifier.assignment_verifier = ActiveAssignmentVerifier()
        verifier.profile_access_authorizer = MatchAccessAuthorizer(allowed=False)
        with self.assertRaises(PermissionError):
            verifier.resolve_eligible_assignee(
                "principal:agent-007",
                package=SimpleNamespace(task=task_definition()),
                scope=Scope("GROUP-001"),
                task_id="TASK-DENIED-2",
            )

    def test_agent_profile_service_enforces_permissions_and_audits(self):
        authorizer = Authorizer()
        audit = ProfileAudit()
        repository = SQLiteAgentCapabilityRepository(self.connection)
        service = AgentCapabilityProfileService(
            context_verifier=ContextVerifier(),
            authorizer=authorizer,
            employee_directory=EmployeeDirectory(),
            repository=repository,
            audit_sink=audit,
            transaction_context=lambda: self.connection,
            read_permission_ref="agent.capability.read",
            write_permission_ref="agent.capability.write",
        )
        retrieved = service.get_profile(
            trusted_context(), "EMP-AGENT-007", purpose="capability_review",
        )
        self.assertEqual(retrieved, self.profile)
        self.assertEqual(authorizer.calls[0][1], "agent.capability.read")
        self.assertEqual(audit.events[0]["action"], "agent_capability_profile_read")

    def test_agent_profile_service_creates_updates_and_audits(self):
        connection = sqlite3.connect(":memory:")
        repository = SQLiteAgentCapabilityRepository(connection)
        authorizer = Authorizer()
        audit = ProfileAudit()
        service = AgentCapabilityProfileService(
            context_verifier=ContextVerifier(),
            authorizer=authorizer,
            employee_directory=EmployeeDirectory(),
            repository=repository,
            audit_sink=audit,
            transaction_context=lambda: connection,
            read_permission_ref="agent.capability.read",
            write_permission_ref="agent.capability.write",
        )
        initial = profile()
        service.create_profile(trusted_context(), initial, purpose="agent_capability_registration")
        updated = replace(
            initial,
            version=2,
            supported_locales=("en",),
            updated_at="2026-11-28T11:00:00+00:00",
        )
        service.update_profile(
            trusted_context(), updated, expected_version=1, purpose="evaluation_refresh",
        )
        self.assertEqual(service.get_profile(
            trusted_context(), "EMP-AGENT-007", purpose="capability_review",
        ), updated)
        self.assertEqual([event["action"] for event in audit.events], [
            "agent_capability_profile_created",
            "agent_capability_profile_updated",
            "agent_capability_profile_read",
        ])
        self.assertEqual(authorizer.calls[0][1], "agent.capability.write")
        connection.close()

    def test_agent_profile_service_denies_unauthorized_read(self):
        service = AgentCapabilityProfileService(
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(error=PermissionError("denied")),
            employee_directory=EmployeeDirectory(),
            repository=self.repository,
            audit_sink=ProfileAudit(),
            transaction_context=lambda: self.connection,
            read_permission_ref="agent.capability.read",
            write_permission_ref="agent.capability.write",
        )
        with self.assertRaisesRegex(AgentCapabilityProfileServiceError, "Foundation denied"):
            service.get_profile(
                trusted_context(), "EMP-AGENT-007", purpose="capability_review",
            )

    def test_agent_capability_resolver_integrates_with_task_lifecycle_transaction(self):
        task_repository = SQLiteTaskRepository(self.connection)
        contract_repository = SQLiteTaskExecutionContractRepository(self.connection, task_repository)
        scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        task_record = TaskRecord(
            task_id="TASK-AGENT-LIFECYCLE",
            scope=scope,
            title="Market research",
            created_by="EMP-OWNER",
        )
        envelope = TaskExecutionEnvelope(
            task_id="TASK-AGENT-LIFECYCLE",
            task_type="market_research",
            task_type_version="1.0.0",
            scope=scope,
            requester_ref="principal:owner",
            accountable_owner_ref="EMP-AGENT-007",
            objective="Prepare a market overview",
            priority="normal",
            input_contract_ref="Market.Input@1.0.0",
            inputs={"market": "Egypt"},
            required_competencies=("market_analysis",),
            required_capabilities=("market_research",),
            required_permission_refs=("task.create",),
            allowed_tool_refs=("research.search@1.0.0",),
            workflow_ref="market-research@1.0.0",
            output_contract_ref="Market.Output@1.0.0",
            acceptance_criteria=("Cite primary sources",),
            idempotency_key="idem:TASK-AGENT-LIFECYCLE",
            correlation_id="corr:TASK-AGENT-LIFECYCLE",
            created_at=NOW_ISO,
            updated_at=NOW_ISO,
        )
        task_repository.create(task_record)
        contract_repository.attach(envelope)
        self.connection.commit()

        agent_verifier = AgentCapabilityAssigneeVerifier(
            principal_resolver=PrincipalResolver(),
            assignment_verifier=ActiveAssignmentVerifier(),
            profile_repository=self.repository,
            profile_access_authorizer=MatchAccessAuthorizer(),
            matching_engine=AgentCapabilityMatchingEngine(),
            audit_sink=MatchAudit(),
            clock=lambda: NOW,
        )

        connection_ref = self.connection

        class HumanVerifier:
            connection = connection_ref

            def resolve_eligible_assignee(self, assignee_ref, *, package, scope, task_id):
                raise AssertionError("AI-agent principal must not use human HR profile")

            def release_capacity(self, task_id):
                return None

        class KindResolver:
            def resolve_kind(self, principal_ref):
                return "ai_agent" if principal_ref == "principal:agent-007" else "human"

        class ApprovalVerifier:
            def verify_pending_request(self, approval_request_id, *, task_id, scope):
                return True

            def verify_approved_request(self, approval_request_id, *, task_id, scope):
                return True

        class TaskAudit:
            def record_task_transition(self, **event):
                return None

        class OutputEvidenceVerifier:
            def verify_submitted_output(self, task_id, scope):
                return True

            def verify_accepted_output(self, task_id, scope):
                return True

        class PackageBinder:
            def bind(self, execution_envelope):
                return SimpleNamespace(task=task_definition())

        router = CompositeWorkforceAssigneeVerifier(
            principal_kind_resolver=KindResolver(),
            human_verifier=HumanVerifier(),
            agent_verifier=agent_verifier,
        )
        service = TaskLifecycleApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(),
            package_binder=PackageBinder(),
            task_repository=task_repository,
            contract_repository=contract_repository,
            approval_verifier=ApprovalVerifier(),
            assignee_verifier=router,
            audit_sink=TaskAudit(),
            transaction_context=lambda: self.connection,
            transition_permission_refs={
                AssignmentStatus.ASSIGNED: "task.assign",
                AssignmentStatus.ACCEPTED: "task.accept",
                AssignmentStatus.IN_PROGRESS: "task.start",
                AssignmentStatus.PENDING_REVIEW: "task.review",
                AssignmentStatus.COMPLETED: "task.complete",
            },
            output_evidence_verifier=OutputEvidenceVerifier(),
            clock=lambda: NOW_ISO,
        )
        assigned = service.transition(
            trusted_context(), task_record.task_id,
            target=AssignmentStatus.ASSIGNED, expected_version=1,
            assignee_ref="principal:agent-007",
        )
        self.assertEqual(assigned.assignee_id, "EMP-AGENT-007")
        self.assertEqual(self.repository.active_task_count("EMP-AGENT-007", Scope("GROUP-001")), 1)
        service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.ACCEPTED, expected_version=2)
        service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.IN_PROGRESS, expected_version=3)
        service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.PENDING_REVIEW, expected_version=4)
        completed = service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.COMPLETED, expected_version=5)
        self.assertEqual(completed.status, AssignmentStatus.COMPLETED)
        self.assertEqual(self.repository.active_task_count("EMP-AGENT-007", Scope("GROUP-001")), 0)

    def test_composite_assignee_router_uses_foundation_principal_kind(self):
        calls = []

        class KindResolver:
            def resolve_kind(self, principal_ref):
                if principal_ref.startswith("principal:agent"):
                    return "ai_agent"
                if principal_ref.startswith("principal:human"):
                    return "human"
                return "unknown"

        connection_ref = self.connection

        class FakeVerifier:
            def __init__(self):
                self.connection = connection_ref

            def resolve_eligible_assignee(self, assignee_ref, *, package, scope, task_id):
                calls.append(("agent" if assignee_ref.startswith("principal:agent") else "human", task_id))
                return "EMP-AGENT-007" if assignee_ref.startswith("principal:agent") else "EMP-HUMAN-001"

            def release_capacity(self, task_id):
                calls.append(("release", task_id))

        human = FakeVerifier()
        agent = FakeVerifier()
        router = CompositeWorkforceAssigneeVerifier(
            principal_kind_resolver=KindResolver(),
            human_verifier=human,
            agent_verifier=agent,
        )
        package = SimpleNamespace(task=task_definition())
        self.assertEqual(router.resolve_eligible_assignee(
            "principal:agent-007", package=package, scope=Scope("GROUP-001"), task_id="T1",
        ), "EMP-AGENT-007")
        self.assertEqual(router.resolve_eligible_assignee(
            "principal:human-001", package=package, scope=Scope("GROUP-001"), task_id="T2",
        ), "EMP-HUMAN-001")
        with self.assertRaises(WorkforceAssigneeRoutingError):
            router.resolve_eligible_assignee(
                "principal:unknown", package=package, scope=Scope("GROUP-001"), task_id="T3",
            )
        router.release_capacity("T1")
        self.assertIn(("agent", "T1"), calls)
        self.assertIn(("human", "T2"), calls)
        self.assertEqual(calls[-2:], [("release", "T1"), ("release", "T1")])


if __name__ == "__main__":
    unittest.main()
