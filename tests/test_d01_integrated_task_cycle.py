"""Integrated D01 reference task cycle with synthetic test-only ports."""
import sqlite3
import unittest
from types import SimpleNamespace
from dataclasses import replace

from group_foundation.models import (
    Assignment as FoundationAssignment,
    AssignmentStatus as FoundationAssignmentStatus,
    Business, Company, Employee, Group, IdentityStatus, JobRole,
    PrincipalIdentity, AssignmentStatus, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.workforce_identity import FoundationActiveWorkforceAssignmentVerifier
from group_operating_systems.workforce.assignment import (
    CompositeWorkforceAssigneeVerifier, FoundationGatedWorkforceAssigneeVerifier,
)
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
from group_operating_systems.catalog.models import CatalogStatus
from group_operating_systems.catalog.seeds.operations import EVALUATIONS, PROMPTS, SERVICES, TASKS, TOOLS
from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.application import TaskCreationApplicationService
from group_operating_systems.tasks.lifecycle_application import TaskLifecycleApplicationService
from group_operating_systems.tasks.outputs import SQLiteTaskOutputRepository, TaskOutputApplicationService, TaskOutputEvidenceRepositoryVerifier
from group_operating_systems.tasks.review_workflow import SQLiteTaskReviewWorkflowRepository, TaskOutputReviewWorkflowService
from group_operating_systems.tasks.handoffs import HandoffStatus, SQLiteHandoffRepository, TaskHandoffApplicationService
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


def approved_test_catalog():
    # Test-only approval fixture. The actual D01 seed catalogue remains Draft.
    return DepartmentCapabilityCatalog(
        services=tuple(replace(x, status=CatalogStatus.APPROVED) for x in SERVICES),
        tasks=tuple(replace(x, status=CatalogStatus.APPROVED) for x in TASKS),
        prompts=tuple(replace(x, status=CatalogStatus.APPROVED) for x in PROMPTS),
        tools=tuple(replace(x, status=CatalogStatus.APPROVED) for x in TOOLS),
        evaluations=tuple(replace(x, status=CatalogStatus.APPROVED) for x in EVALUATIONS),
    )


def actor(employee, principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal, employee_id=employee,
            issuer="https://test.invalid", subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",
        expires_at=1795860000, session_id="session:" + employee,
    )


class ContextVerifier:
    def verify(self, context):
        if not isinstance(context, TrustedRequestContext):
            raise PermissionError("trusted context required")
        return context


class Authorizer:
    def __init__(self): self.calls = []
    def require_scope(self, actor_id, permission, scope):
        if not actor_id or not permission or not isinstance(scope, Scope):
            raise PermissionError("invalid test authorization")
        self.calls.append((actor_id, permission, scope))


class Audit:
    def __init__(self): self.events = []
    def __getattr__(self, name):
        if name.startswith("record_"):
            return lambda **event: self.events.append((name, event))
        raise AttributeError(name)


class SyntheticAssignees:
    """Synthetic workforce fixture; not a production HR/agent capability registry."""
    def __init__(self, connection):
        self.connection = connection
        self.profiles = {
            "principal:human": ("human", "EMP-HUMAN"),
            "principal:agent": ("ai_agent", "EMP-AGENT"),
        }
        self.reserved = {}
    def resolve_eligible_assignee(self, ref, *, package, scope, task_id):
        profile = self.profiles.get(ref)
        if not profile or package.task.department_id != "D01" or scope.business_id != "BUS-001":
            raise PermissionError("synthetic profile is ineligible")
        self.reserved[task_id] = profile
        return profile[1]
    def release_capacity(self, task_id): self.reserved.pop(task_id, None)


class PrincipalKindResolver:
    def resolve_kind(self, principal_ref):
        return {"principal:human": "human", "principal:agent": "ai_agent"}.get(principal_ref, "unknown")


class ApprovalVerifier:
    def verify_pending_request(self, approval_request_id, *, task_id, scope): return False
    def verify_approved_request(self, approval_request_id, *, task_id, scope): return False


class OutputContract:
    def validate(self, ref, payload):
        if ref != "OPS.Intake.Triage@1.0.0" or set(payload) != {"triage_summary", "missing_information"}:
            raise ValueError("fixture output contract mismatch")
        if not isinstance(payload["triage_summary"], str) or not isinstance(payload["missing_information"], list):
            raise ValueError("fixture output types mismatch")


class Evidence:
    def verify_evidence_refs(self, refs, *, task_id, scope):
        return bool(refs) and all(x.startswith("fixture://verified/") for x in refs) and scope.business_id == "BUS-001"


class D01IntegratedTaskCycleTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.catalog = approved_test_catalog()
        self.binder = TaskEnvelopeCatalogBinder(self.catalog)
        self.tasks = SQLiteTaskRepository(self.db)
        self.contracts = SQLiteTaskExecutionContractRepository(self.db, self.tasks)
        self.outputs = SQLiteTaskOutputRepository(self.db)
        self.reviews = SQLiteTaskReviewWorkflowRepository(self.db)
        # Persistence repositories are composed before task-cycle Unit-of-Work writes.
        self.handoffs = SQLiteHandoffRepository(self.db)
        self.contexts, self.auth, self.audit = ContextVerifier(), Authorizer(), Audit()
        self.synthetic_human_assignees = SyntheticAssignees(self.db)
        self.synthetic_human_assignees.profiles = {"principal:human": ("human", "EMP-HUMAN")}
        self.synthetic_agent_assignees = SyntheticAssignees(self.db)
        self.synthetic_agent_assignees.profiles = {"principal:agent": ("ai_agent", "EMP-AGENT")}
        self.foundation_registry = InMemoryRegistryRepository()
        self.foundation_registry.add_group(Group("GROUP-001", "AI Group"))
        self.foundation_registry.add_company(Company("COMP-001", "GROUP-001", "Operating Company"))
        self.foundation_registry.add_business(Business("BUS-001", "GROUP-001", "COMP-001", "Operations"))
        for employee_id, label, role_id, principal_type in (
            ("EMP-HUMAN", "Synthetic human", "group.human.operations_coordinator", "human"),
            ("EMP-AGENT", "Synthetic AI agent", "group.agent.operations", "virtual_agent"),
        ):
            self.foundation_registry.add_employee(Employee(employee_id, label))
            self.foundation_registry.add_role(JobRole(role_id, label, "D01"))
            self.foundation_registry.add_identity(PrincipalIdentity(
                "IDENTITY-" + employee_id, employee_id, principal_type, IdentityStatus.ACTIVE,
            ))
            self.foundation_registry.add_assignment(FoundationAssignment(
                "ASSIGN-" + employee_id, employee_id, role_id, self.scope,
                FoundationAssignmentStatus.ASSIGNED,
            ))
        self.foundation_assignment_verifier = FoundationActiveWorkforceAssignmentVerifier(
            self.foundation_registry,
        )
        self.human_assignee_verifier = FoundationGatedWorkforceAssigneeVerifier(
            capability_verifier=self.synthetic_human_assignees,
            foundation_verifier=self.foundation_assignment_verifier,
            employee_id_resolver=lambda ref: self.synthetic_human_assignees.profiles.get(ref, (None, ""))[1],
            allowed_role_ids_resolver=lambda ref, package: (
                ("group.human.operations_coordinator",) if ref == "principal:human" else ()
            ),
        )
        self.agent_assignee_verifier = FoundationGatedWorkforceAssigneeVerifier(
            capability_verifier=self.synthetic_agent_assignees,
            foundation_verifier=self.foundation_assignment_verifier,
            employee_id_resolver=lambda ref: self.synthetic_agent_assignees.profiles.get(ref, (None, ""))[1],
            allowed_role_ids_resolver=lambda ref, package: (
                ("group.agent.operations",) if ref == "principal:agent" else ()
            ),
        )
        self.assignees = CompositeWorkforceAssigneeVerifier(
            principal_kind_resolver=PrincipalKindResolver(),
            human_verifier=self.human_assignee_verifier,
            agent_verifier=self.agent_assignee_verifier,
        )
        self.now = "2026-11-28T10:30:00+00:00"
        self.create = TaskCreationApplicationService(
            context_verifier=self.contexts, authorizer=self.auth, package_binder=self.binder,
            task_repository=self.tasks, contract_repository=self.contracts, audit_sink=self.audit,
            transaction_context=lambda: self.db, create_permission_ref="group.task.create")
        self.lifecycle = TaskLifecycleApplicationService(
            context_verifier=self.contexts, authorizer=self.auth, package_binder=self.binder,
            task_repository=self.tasks, contract_repository=self.contracts,
            approval_verifier=ApprovalVerifier(), assignee_verifier=self.assignees,
            audit_sink=self.audit, transaction_context=lambda: self.db,
            transition_permission_refs={
                AssignmentStatus.ASSIGNED:"group.task.assign",
                AssignmentStatus.ACCEPTED:"group.task.accept",
                AssignmentStatus.IN_PROGRESS:"group.task.start",
                AssignmentStatus.PENDING_REVIEW:"group.task.submit_review",
                AssignmentStatus.PENDING_APPROVAL:"group.task.request_approval",
                AssignmentStatus.COMPLETED:"group.task.complete",
                AssignmentStatus.BLOCKED:"group.task.block",
                AssignmentStatus.CANCELLED:"group.task.cancel"},
            output_evidence_verifier=TaskOutputEvidenceRepositoryVerifier(self.outputs),
            clock=lambda: self.now)
        self.output_service = TaskOutputApplicationService(
            context_verifier=self.contexts, authorizer=self.auth, package_binder=self.binder,
            task_repository=self.tasks, contract_repository=self.contracts, output_repository=self.outputs,
            contract_validator=OutputContract(), evidence_source=Evidence(), audit_sink=self.audit,
            transaction_context=lambda: self.db, submit_permission_ref="group.task.output.submit",
            review_permission_ref="group.task.output.review", clock=lambda: self.now)
        self.review = TaskOutputReviewWorkflowService(
            output_service=self.output_service, lifecycle_service=self.lifecycle,
            task_repository=self.tasks, contract_repository=self.contracts,
            workflow_repository=self.reviews, transaction_context=lambda: self.db,
            workflow_id_factory=lambda: "REVIEW:" + self.task_id, audit_sink=self.audit)

    def tearDown(self): self.db.close()

    def create_draft(self, task_id):
        owner = actor("EMP-OWNER", "principal:owner")
        d = TASKS[0]
        task = TaskRecord(task_id=task_id, scope=self.scope, title="D01 intake triage",
            description="Synthetic integrated test", created_by="EMP-OWNER",
            created_at=self.now, updated_at=self.now)
        envelope = TaskExecutionEnvelope(
            task_id=task_id, task_type=d.task_type, task_type_version=d.version, scope=self.scope,
            requester_ref=owner.principal.principal_id, accountable_owner_ref=d.owner_ref,
            objective="Triage synthetic request", priority="normal",
            input_contract_ref=d.input_contract_ref, inputs={"request":"Synthetic enquiry"},
            required_competencies=d.required_competencies, required_capabilities=d.required_capabilities,
            required_permission_refs=d.required_permission_refs, allowed_tool_refs=d.allowed_tool_refs,
            workflow_ref=d.workflow_ref, output_contract_ref=d.output_contract_ref,
            acceptance_criteria=d.acceptance_criteria, idempotency_key="idem:"+task_id,
            correlation_id="corr:"+task_id, created_at=self.now, updated_at=self.now,
            reviewer_ref=d.reviewer_ref)
        self.create.create_task(owner, task, envelope)
        return task

    def cycle(self, principal, employee, task_id):
        self.task_id = task_id
        owner, worker, reviewer = actor("EMP-OWNER","principal:owner"), actor(employee,principal), actor("EMP-005","principal:reviewer")
        draft = self.create_draft(task_id)
        assigned = self.lifecycle.transition(owner, task_id, target=AssignmentStatus.ASSIGNED,
            expected_version=draft.version, assignee_ref=principal)
        accepted = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.ACCEPTED, expected_version=assigned.version)
        started = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.IN_PROGRESS, expected_version=accepted.version)
        output = self.output_service.submit_output(worker, task_id, expected_task_version=started.version,
            payload={"triage_summary":"Classified synthetic enquiry","missing_information":[]},
            evidence_refs=("fixture://verified/"+task_id+"/source",),
            idempotency_key="idem:output:"+task_id, correlation_id="corr:output:"+task_id)
        pending = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.PENDING_REVIEW, expected_version=started.version)
        queue = self.output_service.list_pending_reviews(reviewer, self.scope, correlation_id="corr:queue:"+task_id)
        self.assertEqual(tuple(x.task_id for x in queue), (task_id,))
        args = dict(expected_task_version=pending.version, expected_output_version=output.version,
            decision="accepted", reason="Synthetic evidence checked",
            idempotency_key="idem:review:"+task_id, correlation_id="corr:review:"+task_id)
        result = self.review.review_and_advance(reviewer, task_id, **args)
        replay = self.review.review_and_advance(reviewer, task_id, **args)
        return result, replay

    def test_full_reference_cycle_for_human_and_ai_assignees(self):
        for principal, employee, task_id in (
            ("principal:human","EMP-HUMAN","TASK-D01-HUMAN"),
            ("principal:agent","EMP-AGENT","TASK-D01-AGENT")):
            with self.subTest(principal=principal):
                result, replay = self.cycle(principal, employee, task_id)
                self.assertEqual(result.task.status, AssignmentStatus.COMPLETED)
                self.assertEqual(result.output.status.value, "accepted")
                self.assertEqual(result.workflow.status.value, "completed")
                self.assertEqual(replay.workflow, result.workflow)
                self.assertEqual(self.tasks.get(task_id).version, 6)
                self.assertEqual(self.outputs.get(task_id).version, 2)
                self.assertNotIn(task_id, self.synthetic_human_assignees.reserved)
                self.assertNotIn(task_id, self.synthetic_agent_assignees.reserved)

    def test_completed_task_handoff_is_integrated_with_real_task_and_output_records(self):
        source_id="TASK-D01-HANDOFF-SOURCE"
        result,replay=self.cycle("principal:agent","EMP-AGENT",source_id)
        self.assertEqual(result.task.status,AssignmentStatus.COMPLETED)
        target_id="TASK-D02-HANDOFF-TARGET"
        target=TaskRecord(task_id=target_id,scope=self.scope,title="Technology follow-up",
            description="Synthetic cross-department target",created_by="EMP-OWNER",
            created_at=self.now,updated_at=self.now)
        target_envelope=TaskExecutionEnvelope(
            task_id=target_id,task_type="TECH.Security.Followup",task_type_version="1.0.0",
            scope=self.scope,requester_ref="principal:owner",accountable_owner_ref="EMP-TECH",
            objective="Review a technology control finding",priority="normal",
            input_contract_ref="TECH.Input@1.0.0",inputs={"source_task_id":source_id},
            required_competencies=("security_review",),required_capabilities=("technology.review",),
            required_permission_refs=("technology.read",),allowed_tool_refs=("technology.read@1.0.0",),
            workflow_ref="TECH.Security.workflow@1.0.0",output_contract_ref="TECH.Output@1.0.0",
            acceptance_criteria=("Record evidence-backed review",),idempotency_key="idem:"+target_id,
            correlation_id="corr:"+target_id,created_at=self.now,updated_at=self.now,
            reviewer_ref="EMP-TECH-REVIEWER")
        self.tasks.create(target)
        self.contracts.attach(target_envelope)

        class HandoffBinder:
            def bind(self,envelope):
                if envelope.task_id==source_id:
                    return SimpleNamespace(task=SimpleNamespace(
                        department_id="D01",service_id="OPS-SVC-001",owner_ref="EMP-OPS"))
                if envelope.task_id==target_id:
                    return SimpleNamespace(task=SimpleNamespace(
                        department_id="D02",service_id="TECH-SVC-001",owner_ref="EMP-TECH"))
                raise PermissionError("unknown synthetic package")
        output_repo=self.outputs
        class HandoffEvidence:
            def verify_evidence_refs(self,refs,*,source_task_id,scope):
                stored=output_repo.get(source_task_id)
                return (scope==self_scope and tuple(refs)==stored.evidence_refs
                    and stored.status.value=="accepted")
        self_scope=self.scope
        handoff_service=TaskHandoffApplicationService(
            context_verifier=self.contexts,authorizer=self.auth,package_binder=HandoffBinder(),
            task_repository=self.tasks,contract_repository=self.contracts,
            handoff_repository=self.handoffs,evidence_verifier=HandoffEvidence(),
            audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={HandoffStatus.PROPOSED:"group.task.handoff.create",
                HandoffStatus.ACCEPTED:"group.task.handoff.accept",
                HandoffStatus.REJECTED:"group.task.handoff.reject"},
            clock=lambda:self.now)
        proposed=handoff_service.create_handoff(actor("EMP-OPS","principal:ops"),
            handoff_id="HANDOFF-D01-D02",source_task_id=source_id,target_task_id=target_id,
            evidence_refs=result.output.evidence_refs,
            acceptance_criteria=("Technology reviewer validates the evidence",),
            sla_due_at="2026-11-28T11:30:00+00:00",
            idempotency_key="idem:handoff:"+source_id,correlation_id="corr:handoff:"+source_id)
        self.assertEqual(proposed.status,HandoffStatus.PROPOSED)
        self.assertEqual(proposed.source_department_id,"D01")
        self.assertEqual(proposed.target_department_id,"D02")
        accepted=handoff_service.respond(actor("EMP-TECH","principal:tech-owner"),
            "HANDOFF-D01-D02",decision=HandoffStatus.ACCEPTED,expected_version=1)
        self.assertEqual(accepted.status,HandoffStatus.ACCEPTED)
        self.assertEqual(accepted.responded_by_employee_id,"EMP-TECH")
        self.assertEqual(self.tasks.get(target_id).status,AssignmentStatus.DRAFT)
        self.assertTrue(any(name=="record_handoff_event" for name,_ in self.audit.events))


    def test_suspended_foundation_identity_blocks_real_lifecycle_assignment_before_capacity(self):
        task_id = "TASK-D01-FOUNDATION-DENY"
        draft = self.create_draft(task_id)
        self.foundation_registry.identities["IDENTITY-EMP-AGENT"] = PrincipalIdentity(
            "IDENTITY-EMP-AGENT", "EMP-AGENT", "virtual_agent", IdentityStatus.SUSPENDED,
        )
        with self.assertRaisesRegex(PermissionError, "active Foundation identity"):
            self.lifecycle.transition(
                actor("EMP-OWNER", "principal:owner"), task_id,
                target=AssignmentStatus.ASSIGNED, expected_version=draft.version,
                assignee_ref="principal:agent",
            )
        self.assertEqual(self.tasks.get(task_id).status, AssignmentStatus.DRAFT)
        self.assertNotIn(task_id, self.synthetic_agent_assignees.reserved)

    def test_unassigned_worker_cannot_submit_output(self):
        task_id = "TASK-D01-DENY"
        draft = self.create_draft(task_id)
        owner = actor("EMP-OWNER","principal:owner")
        assigned = self.lifecycle.transition(owner, task_id, target=AssignmentStatus.ASSIGNED,
            expected_version=draft.version, assignee_ref="principal:human")
        worker = actor("EMP-HUMAN","principal:human")
        accepted = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.ACCEPTED, expected_version=assigned.version)
        started = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.IN_PROGRESS, expected_version=accepted.version)
        with self.assertRaisesRegex(Exception, "Only the assigned workforce member"):
            self.output_service.submit_output(actor("EMP-AGENT","principal:agent"), task_id,
                expected_task_version=started.version,
                payload={"triage_summary":"wrong actor","missing_information":[]},
                evidence_refs=("fixture://verified/"+task_id+"/source",),
                idempotency_key="idem:wrong:"+task_id, correlation_id="corr:wrong:"+task_id)
        self.assertEqual(self.tasks.get(task_id).status, AssignmentStatus.IN_PROGRESS)
        self.assertEqual(self.outputs.list_for_scope(self.scope), ())


    def test_output_submission_replay_is_idempotent_and_changed_content_conflicts(self):
        task_id = "TASK-D01-OUTPUT-REPLAY"
        draft = self.create_draft(task_id)
        owner, worker = actor("EMP-OWNER", "principal:owner"), actor("EMP-HUMAN", "principal:human")
        assigned = self.lifecycle.transition(owner, task_id, target=AssignmentStatus.ASSIGNED,
            expected_version=draft.version, assignee_ref="principal:human")
        accepted = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.ACCEPTED, expected_version=assigned.version)
        started = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.IN_PROGRESS, expected_version=accepted.version)
        request = dict(expected_task_version=started.version,
            payload={"triage_summary":"same output","missing_information":[]},
            evidence_refs=("fixture://verified/"+task_id+"/source",),
            idempotency_key="idem:stable:"+task_id, correlation_id="corr:"+task_id)
        first = self.output_service.submit_output(worker, task_id, **request)
        replay = self.output_service.submit_output(worker, task_id, **request)
        self.assertEqual(first, replay)
        changed = dict(request)
        changed["payload"] = {"triage_summary":"changed output","missing_information":[]}
        with self.assertRaisesRegex(Exception, "reused with different content"):
            self.output_service.submit_output(worker, task_id, **changed)
        self.assertEqual(self.outputs.get(task_id).version, 1)

    def test_self_review_is_denied_and_output_remains_pending(self):
        task_id = "TASK-D01-SELF-REVIEW"
        self.task_id = task_id
        draft = self.create_draft(task_id)
        owner, worker = actor("EMP-OWNER", "principal:owner"), actor("EMP-HUMAN", "principal:human")
        assigned = self.lifecycle.transition(owner, task_id, target=AssignmentStatus.ASSIGNED,
            expected_version=draft.version, assignee_ref="principal:human")
        accepted = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.ACCEPTED, expected_version=assigned.version)
        started = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.IN_PROGRESS, expected_version=accepted.version)
        output = self.output_service.submit_output(worker, task_id, expected_task_version=started.version,
            payload={"triage_summary":"ready for independent review","missing_information":[]},
            evidence_refs=("fixture://verified/"+task_id+"/source",),
            idempotency_key="idem:output:"+task_id, correlation_id="corr:"+task_id)
        pending = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.PENDING_REVIEW, expected_version=started.version)
        with self.assertRaisesRegex(Exception, "cannot be reviewed by its submitter"):
            self.review.review_and_advance(worker, task_id,
                expected_task_version=pending.version, expected_output_version=output.version,
                decision="accepted", reason="self review attempt",
                idempotency_key="idem:self-review:"+task_id, correlation_id="corr:self-review")
        self.assertEqual(self.tasks.get(task_id).status, AssignmentStatus.PENDING_REVIEW)
        self.assertEqual(self.outputs.get(task_id).status.value, "submitted")

    def test_pending_review_queue_does_not_leak_across_business_scope(self):
        task_id = "TASK-D01-SCOPE-ISOLATION"
        draft = self.create_draft(task_id)
        owner, worker = actor("EMP-OWNER", "principal:owner"), actor("EMP-HUMAN", "principal:human")
        assigned = self.lifecycle.transition(owner, task_id, target=AssignmentStatus.ASSIGNED,
            expected_version=draft.version, assignee_ref="principal:human")
        accepted = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.ACCEPTED, expected_version=assigned.version)
        started = self.lifecycle.transition(worker, task_id, target=AssignmentStatus.IN_PROGRESS, expected_version=accepted.version)
        self.output_service.submit_output(worker, task_id, expected_task_version=started.version,
            payload={"triage_summary":"scope isolated","missing_information":[]},
            evidence_refs=("fixture://verified/"+task_id+"/source",),
            idempotency_key="idem:output:"+task_id, correlation_id="corr:"+task_id)
        self.lifecycle.transition(worker, task_id, target=AssignmentStatus.PENDING_REVIEW, expected_version=started.version)
        other_business = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-002")
        reviewer = actor("EMP-005", "principal:reviewer")
        self.assertEqual(self.output_service.list_pending_reviews(
            reviewer, other_business, correlation_id="corr:other-business"), ())


if __name__ == "__main__":
    unittest.main()
