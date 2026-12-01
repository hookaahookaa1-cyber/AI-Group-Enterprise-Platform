import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.hr.models import (
    CapacitySnapshot,
    CompetencyEvidence,
    ConflictOfInterest,
    ConflictStatus,
    EmploymentStatus,
    EvidenceSource,
    EvidenceStatus,
    ExperienceEvidence,
    HumanTalentProfile,
    QualificationEvidence,
    TrainingEvidence,
    PerformanceEvidence,
    DevelopmentGoal,
    DevelopmentGoalStatus,
)
from group_operating_systems.hr.matching import (
    AssigneeIneligible,
    HumanTalentAssigneeVerifier,
    TalentMatchingEngine,
)
from group_operating_systems.hr.repository import (
    SQLiteHumanTalentProfileRepository,
    TalentProfileAlreadyExists,
    TalentProfileConcurrencyConflict,
    TalentProfileNotFound,
    TalentProfileCapacityConflict,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.hr.service import (
    HumanTalentProfileService,
    TalentProfileServiceError,
)
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.lifecycle_application import TaskLifecycleApplicationService
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


NOW = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)
NOW_ISO = "2026-11-28T10:00:00+00:00"


def profile(*, employee_id="EMP-101", available_hours=40, allocated_hours=8, competencies=None, qualifications=None, experience=None, conflicts=()):
    return HumanTalentProfile(
        employee_id=employee_id,
        scope=Scope("GROUP-001"),
        employment_status=EmploymentStatus.ACTIVE,
        competencies=competencies or (
            CompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.ADVANCED,
                source=EvidenceSource.ASSESSMENT,
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://assessment/market-analysis",),
                assessor_ref="EMP-HR-001",
                verified_at="2026-10-01T00:00:00+00:00",
                review_at="2027-01-01T00:00:00+00:00",
            ),
        ),
        qualifications=qualifications if qualifications is not None else (
            QualificationEvidence(
                qualification_ref="cert:market-analysis@1.0.0",
                title="Market Analysis Certificate",
                issuer="Approved Institute",
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://qualification/market-analysis",),
                verified_by="EMP-HR-001",
                verified_at="2026-10-01T00:00:00+00:00",
                expires_at="2027-10-01T00:00:00+00:00",
            ),
        ),
        experience=experience if experience is not None else (
            ExperienceEvidence(
                domain_id="industrial_market",
                months=36,
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://experience/industrial-market",),
                verified_by="EMP-HR-001",
                verified_at="2026-10-01T00:00:00+00:00",
            ),
        ),
        capacity=CapacitySnapshot(
            period_start="2026-11-28T00:00:00+00:00",
            period_end="2026-12-05T00:00:00+00:00",
            available_hours=available_hours,
            allocated_hours=allocated_hours,
            reserved_hours=0,
            updated_at=NOW_ISO,
        ),
        training=(
            TrainingEvidence(
                training_ref="training:market-research@1.0.0",
                title="Advanced Market Research",
                provider="Approved Training Provider",
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://training/market-research",),
                verified_by="EMP-HR-001",
                completed_at="2026-09-01T00:00:00+00:00",
            ),
        ),
        performance=(
            PerformanceEvidence(
                metric_ref="metric:research-quality",
                period_start="2026-10-01T00:00:00+00:00",
                period_end="2026-10-31T23:59:00+00:00",
                value=0.94,
                unit="score",
                evidence_refs=("evidence://performance/research-quality",),
                reviewed_by="EMP-HR-001",
                reviewed_at="2026-11-01T00:00:00+00:00",
            ),
        ),
        development_goals=(
            DevelopmentGoal(
                goal_ref="goal:advanced-financial-modelling",
                competency_id="financial_modelling",
                target_level=ProficiencyLevel.ADVANCED,
                due_at="2027-03-01T00:00:00+00:00",
                status=DevelopmentGoalStatus.IN_PROGRESS,
                learning_refs=("training:financial-modelling@1.0.0",),
            ),
        ),
        responsibilities=("Market research and analysis",),
        conflicts=conflicts,
        version=1,
        updated_at=NOW_ISO,
    )


def task_definition(**overrides):
    values = {
        "task_definition_id": "STR-TASK-001",
        "version": "1.0.0",
        "task_type": "market_research",
        "department_id": "D07",
        "allowed_role_ids": ("group.agent.strategy", "group.human.strategy_analyst"),
        "required_competencies": ("market_analysis",),
        "required_competency_levels": {"market_analysis": ProficiencyLevel.INTERMEDIATE},
        "required_qualification_refs": ("cert:market-analysis@1.0.0",),
        "required_experience_months": {"industrial_market": 24},
        "estimated_effort_hours": 5.0,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def trusted_context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal:hr-manager",
            employee_id="EMP-HR-MANAGER",
            issuer="https://identity.example",
            subject="hr-manager",
        ),
        authenticated_at=NOW_ISO,
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-hr",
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
    def employee_exists(self, employee_id, *, group_id):
        return employee_id in {"EMP-101", "EMP-102"} and group_id == "GROUP-001"


class ProfileAudit:
    def __init__(self):
        self.events = []

    def record_profile_event(self, **event):
        self.events.append(event)


class PrincipalResolver:
    def resolve_employee_id(self, principal_ref):
        return {"principal:employee-101": "EMP-101"}.get(principal_ref)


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
            raise PermissionError("HR match access denied")


class MatchAudit:
    def __init__(self):
        self.events = []

    def record_talent_match(self, **event):
        self.events.append(event)


class HumanTalentRegistryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteHumanTalentProfileRepository(self.connection)
        self.profile = profile()
        self.repository.create(self.profile)
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_profile_round_trip_and_version_history(self):
        self.assertEqual(self.repository.get("EMP-101"), self.profile)
        updated = replace(
            self.profile,
            version=2,
            responsibilities=("Market research", "Supplier intelligence"),
            updated_at="2026-11-28T11:00:00+00:00",
        )
        self.repository.save(updated, expected_version=1)
        self.assertEqual(self.repository.get("EMP-101"), updated)
        self.assertEqual(self.repository.get_version("EMP-101", 1), self.profile)
        self.assertEqual(self.repository.get_version("EMP-101", 2), updated)

    def test_duplicate_and_stale_profile_updates_are_rejected(self):
        with self.assertRaises(TalentProfileAlreadyExists):
            self.repository.create(self.profile)
        updated = replace(self.profile, version=2, updated_at="2026-11-28T11:00:00+00:00")
        self.repository.save(updated, expected_version=1)
        with self.assertRaises(TalentProfileConcurrencyConflict):
            self.repository.save(replace(updated, version=2), expected_version=1)

    def test_profile_capacity_cannot_be_reduced_below_active_task_reservations(self):
        self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-RESERVED",
            scope=Scope("GROUP-001"), effort_hours=10, updated_at=NOW_ISO,
        )
        reduced = replace(
            self.profile,
            version=2,
            capacity=replace(self.profile.capacity, available_hours=15),
            updated_at="2026-11-28T11:00:00+00:00",
        )
        with self.assertRaises(TalentProfileCapacityConflict):
            self.repository.save(reduced, expected_version=1)

    def test_profile_contains_no_direct_personal_contact_or_demographic_fields(self):
        fields = set(HumanTalentProfile.__dataclass_fields__)
        self.assertFalse({"name", "email", "phone", "date_of_birth", "address"} & fields)

    def test_verified_evidence_requires_auditable_sources(self):
        with self.assertRaisesRegex(ValueError, "requires source refs"):
            CompetencyEvidence(
                competency_id="finance_analysis",
                proficiency=ProficiencyLevel.ADVANCED,
                source=EvidenceSource.ASSESSMENT,
                status=EvidenceStatus.VERIFIED,
            )
        with self.assertRaisesRegex(ValueError, "Self-reported"):
            CompetencyEvidence(
                competency_id="finance_analysis",
                proficiency=ProficiencyLevel.ADVANCED,
                source=EvidenceSource.SELF_REPORTED,
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://self",),
                assessor_ref="EMP-HR-001",
                verified_at=NOW_ISO,
            )

    def test_level_zero_cannot_be_recorded_as_human_competency_evidence(self):
        with self.assertRaisesRegex(ValueError, "Level 0"):
            CompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.NOT_ASSESSED,
                source=EvidenceSource.ASSESSMENT,
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://assessment/not-assessed",),
                assessor_ref="EMP-HR-001",
                verified_at=NOW_ISO,
            )

    def test_group_scope_is_mandatory_for_human_talent_profiles(self):
        with self.assertRaisesRegex(ValueError, "Group scope"):
            replace(self.profile, scope=Scope("GROUP-001", company_id="COMP-001"))

    def test_capacity_reservations_are_atomic_and_releasable(self):
        self.assertTrue(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-1", scope=Scope("GROUP-001"),
            effort_hours=5, updated_at=NOW_ISO,
        ))
        self.assertTrue(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-1", scope=Scope("GROUP-001"),
            effort_hours=5, updated_at=NOW_ISO,
        ))
        self.assertTrue(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-2", scope=Scope("GROUP-001"),
            effort_hours=20, updated_at=NOW_ISO,
        ))
        self.assertFalse(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-3", scope=Scope("GROUP-001"),
            effort_hours=8, updated_at=NOW_ISO,
        ))
        self.repository.release_capacity("TASK-1", updated_at=NOW_ISO)
        self.assertTrue(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-3", scope=Scope("GROUP-001"),
            effort_hours=8, updated_at=NOW_ISO,
        ))

    def test_capacity_reservation_is_group_scoped_and_requires_active_profile(self):
        self.assertFalse(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-1", scope=Scope("GROUP-OTHER"),
            effort_hours=1, updated_at=NOW_ISO,
        ))
        inactive = replace(self.profile, employment_status=EmploymentStatus.LEAVE, version=2)
        self.repository.save(inactive, expected_version=1)
        self.assertFalse(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-2", scope=Scope("GROUP-001"),
            effort_hours=1, updated_at=NOW_ISO,
        ))

    def test_profile_service_enforces_foundation_hr_permissions_and_audits(self):
        authorizer = Authorizer()
        audit = ProfileAudit()
        service = HumanTalentProfileService(
            context_verifier=ContextVerifier(),
            authorizer=authorizer,
            employee_directory=EmployeeDirectory(),
            repository=SQLiteHumanTalentProfileRepository(self.connection),
            audit_sink=audit,
            transaction_context=lambda: self.connection,
            read_permission_ref="hr.profile.read",
            write_permission_ref="hr.profile.write",
        )
        retrieved = service.get_profile(trusted_context(), "EMP-101", purpose="workforce_planning")
        self.assertEqual(retrieved, self.profile)
        self.assertEqual(authorizer.calls[0][1], "hr.profile.read")
        self.assertEqual(audit.events[0]["action"], "profile_read")
        self.assertNotIn("competencies", audit.events[0])

    def test_profile_service_creates_updates_and_preserves_versions(self):
        authorizer = Authorizer()
        audit = ProfileAudit()
        repository = SQLiteHumanTalentProfileRepository(self.connection)
        service = HumanTalentProfileService(
            context_verifier=ContextVerifier(),
            authorizer=authorizer,
            employee_directory=EmployeeDirectory(),
            repository=repository,
            audit_sink=audit,
            transaction_context=lambda: self.connection,
            read_permission_ref="hr.profile.read",
            write_permission_ref="hr.profile.write",
        )
        initial = profile(employee_id="EMP-102")
        service.create_profile(trusted_context(), initial)
        updated = replace(
            initial,
            version=2,
            responsibilities=("Commercial analysis",),
            updated_at="2026-11-28T11:00:00+00:00",
        )
        service.update_profile(
            trusted_context(), updated, expected_version=1, purpose="competency_review",
        )
        self.assertEqual(service.get_profile_version(
            trusted_context(), "EMP-102", 1, purpose="audit_review",
        ), initial)
        self.assertEqual(service.get_profile(
            trusted_context(), "EMP-102", purpose="workforce_planning",
        ), updated)
        self.assertEqual([event["action"] for event in audit.events], [
            "profile_created", "profile_updated", "profile_version_read", "profile_read",
        ])

    def test_profile_service_denial_prevents_profile_disclosure(self):
        service = HumanTalentProfileService(
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(error=PermissionError("denied")),
            employee_directory=EmployeeDirectory(),
            repository=self.repository,
            audit_sink=ProfileAudit(),
            transaction_context=lambda: self.connection,
            read_permission_ref="hr.profile.read",
            write_permission_ref="hr.profile.write",
        )
        with self.assertRaisesRegex(TalentProfileServiceError, "Foundation denied"):
            service.get_profile(trusted_context(), "EMP-101", purpose="workforce_planning")

    def test_matching_requires_verified_competencies_qualifications_experience_and_capacity(self):
        engine = TalentMatchingEngine()
        decision = engine.evaluate(
            self.profile,
            task_definition(),
            Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
            task_id="TASK-1",
            now=NOW,
        )
        self.assertTrue(decision.eligible)
        self.assertEqual(decision.matched_competencies, ("market_analysis",))
        self.assertEqual(decision.remaining_capacity_hours, 32)

    def test_matching_rejects_self_reported_expired_or_insufficient_evidence(self):
        weak = profile(competencies=(
            CompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.BASIC,
                source=EvidenceSource.SELF_REPORTED,
                status=EvidenceStatus.SELF_REPORTED,
            ),
        ), qualifications=())
        decision = TalentMatchingEngine().evaluate(
            weak, task_definition(), Scope("GROUP-001"), now=NOW,
        )
        self.assertFalse(decision.eligible)
        self.assertIn("competency_proficiency_gap", decision.reason_codes)
        self.assertIn("required_qualification_missing_or_expired", decision.reason_codes)

    def test_matching_rejects_conflicts_and_insufficient_capacity(self):
        conflicted = profile(conflicts=(
            ConflictOfInterest(
                conflict_ref="COI-001",
                status=ConflictStatus.ACTIVE,
                department_id="D07",
            ),
        ))
        decision = TalentMatchingEngine().evaluate(
            conflicted, task_definition(), Scope("GROUP-001"), now=NOW,
        )
        self.assertFalse(decision.eligible)
        self.assertIn("active_conflict_of_interest", decision.reason_codes)
        low_capacity = profile(available_hours=10, allocated_hours=8)
        decision = TalentMatchingEngine().evaluate(
            low_capacity, task_definition(), Scope("GROUP-001"), now=NOW,
        )
        self.assertIn("insufficient_available_capacity", decision.reason_codes)

    def test_matching_rejects_expired_verified_experience(self):
        expired = profile(experience=(
            ExperienceEvidence(
                domain_id="industrial_market",
                months=60,
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://experience/old",),
                verified_by="EMP-HR-001",
                verified_at="2024-01-01T00:00:00+00:00",
                expires_at="2026-11-27T00:00:00+00:00",
            ),
        ))
        decision = TalentMatchingEngine().evaluate(
            expired, task_definition(), Scope("GROUP-001"), now=NOW,
        )
        self.assertFalse(decision.eligible)
        self.assertIn("verified_experience_gap", decision.reason_codes)

    def test_matching_reservation_fails_on_concurrent_capacity_consumption(self):
        self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-OTHER-RESERVED",
            scope=Scope("GROUP-001"), effort_hours=28, updated_at=NOW_ISO,
        )
        verifier = HumanTalentAssigneeVerifier(
            principal_resolver=PrincipalResolver(),
            assignment_verifier=ActiveAssignmentVerifier(),
            profile_repository=self.repository,
            profile_access_authorizer=MatchAccessAuthorizer(),
            matching_engine=TalentMatchingEngine(),
            audit_sink=MatchAudit(),
            clock=lambda: NOW,
        )
        with self.assertRaises(AssigneeIneligible) as caught:
            verifier.resolve_eligible_assignee(
                "principal:employee-101",
                package=SimpleNamespace(task=task_definition()),
                scope=Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
                task_id="TASK-ASSIGN-RACE",
            )
        self.assertIn("insufficient_available_capacity", caught.exception.reason_codes)

    def test_matching_rejects_stale_capacity_snapshot(self):
        stale = replace(
            self.profile,
            capacity=replace(
                self.profile.capacity,
                updated_at="2026-11-01T00:00:00+00:00",
            ),
        )
        decision = TalentMatchingEngine().evaluate(
            stale, task_definition(), Scope("GROUP-001"), now=NOW,
        )
        self.assertIn("capacity_snapshot_stale_or_future_dated", decision.reason_codes)

    def test_human_assignee_verifier_checks_foundation_and_reserves_capacity(self):
        verifier = HumanTalentAssigneeVerifier(
            principal_resolver=PrincipalResolver(),
            assignment_verifier=ActiveAssignmentVerifier(),
            profile_repository=self.repository,
            profile_access_authorizer=MatchAccessAuthorizer(),
            matching_engine=TalentMatchingEngine(),
            audit_sink=MatchAudit(),
            clock=lambda: NOW,
        )
        package = SimpleNamespace(task=task_definition())
        employee_id = verifier.resolve_eligible_assignee(
            "principal:employee-101",
            package=package,
            scope=Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
            task_id="TASK-ASSIGN-1",
        )
        self.assertEqual(employee_id, "EMP-101")
        self.assertTrue(self.repository.reserve_capacity(
            employee_id="EMP-101", task_id="TASK-ASSIGN-1",
            scope=Scope("GROUP-001"), effort_hours=5, updated_at=NOW_ISO,
        ))
        verifier.release_capacity("TASK-ASSIGN-1")

    def test_human_talent_resolver_is_transactionally_integrated_with_task_assignment(self):
        connection = self.connection
        task_repository = SQLiteTaskRepository(connection)
        contract_repository = SQLiteTaskExecutionContractRepository(connection, task_repository)
        scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        task_record = TaskRecord(
            task_id="TASK-HR-INTEGRATION",
            scope=scope,
            title="Market research",
            created_by="EMP-HR-MANAGER",
        )
        envelope = TaskExecutionEnvelope(
            task_id="TASK-HR-INTEGRATION",
            task_type="market_research",
            task_type_version="1.0.0",
            scope=scope,
            requester_ref="principal:hr-manager",
            accountable_owner_ref="EMP-STRATEGY",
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
            idempotency_key="idem:TASK-HR-INTEGRATION",
            correlation_id="corr:TASK-HR-INTEGRATION",
            created_at=NOW_ISO,
            updated_at=NOW_ISO,
        )
        task_repository.create(task_record)
        contract_repository.attach(envelope)
        self.connection.commit()

        human_resolver = HumanTalentAssigneeVerifier(
            principal_resolver=PrincipalResolver(),
            assignment_verifier=ActiveAssignmentVerifier(),
            profile_repository=self.repository,
            profile_access_authorizer=MatchAccessAuthorizer(),
            matching_engine=TalentMatchingEngine(),
            audit_sink=MatchAudit(),
            clock=lambda: NOW,
        )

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

        service = TaskLifecycleApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(),
            package_binder=PackageBinder(),
            task_repository=task_repository,
            contract_repository=contract_repository,
            approval_verifier=ApprovalVerifier(),
            assignee_verifier=human_resolver,
            audit_sink=TaskAudit(),
            transaction_context=lambda: connection,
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
            assignee_ref="principal:employee-101",
        )
        self.assertEqual(assigned.assignee_id, "EMP-101")
        self.assertEqual(self.repository.active_reserved_hours("EMP-101", self.profile), 5.0)
        service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.ACCEPTED, expected_version=2)
        service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.IN_PROGRESS, expected_version=3)
        service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.PENDING_REVIEW, expected_version=4)
        completed = service.transition(trusted_context(), task_record.task_id, target=AssignmentStatus.COMPLETED, expected_version=5)
        self.assertEqual(completed.status, AssignmentStatus.COMPLETED)
        self.assertEqual(self.repository.active_reserved_hours("EMP-101", self.profile), 0.0)

    def test_human_assignee_verifier_fails_closed_on_missing_foundation_or_hr_access(self):
        verifier = HumanTalentAssigneeVerifier(
            principal_resolver=PrincipalResolver(),
            assignment_verifier=ActiveAssignmentVerifier(active=False),
            profile_repository=self.repository,
            profile_access_authorizer=MatchAccessAuthorizer(),
            matching_engine=TalentMatchingEngine(),
            audit_sink=MatchAudit(),
            clock=lambda: NOW,
        )
        with self.assertRaises(AssigneeIneligible):
            verifier.resolve_eligible_assignee(
                "principal:employee-101",
                package=SimpleNamespace(task=task_definition()),
                scope=Scope("GROUP-001"),
                task_id="TASK-ASSIGN-2",
            )
        verifier.assignment_verifier = ActiveAssignmentVerifier()
        verifier.profile_access_authorizer = MatchAccessAuthorizer(allowed=False)
        with self.assertRaises(PermissionError):
            verifier.resolve_eligible_assignee(
                "principal:employee-101",
                package=SimpleNamespace(task=task_definition()),
                scope=Scope("GROUP-001"),
                task_id="TASK-ASSIGN-3",
            )


if __name__ == "__main__":
    unittest.main()
