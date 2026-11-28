import sqlite3
import unittest

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.lifecycle_application import (
    TaskLifecycleApplicationService,
    TaskTransitionApplicationError,
)
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import (
    SQLiteTaskRepository,
    TaskConcurrencyConflict,
)


class ContextVerifier:
    def __init__(self, error=None):
        self.error = error

    def verify(self, context):
        if self.error:
            raise self.error
        return context


class Authorizer:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    def require_scope(self, actor_id, permission, scope):
        self.calls.append((actor_id, permission, scope))
        if self.error:
            raise self.error


class PackageBinder:
    def bind(self, envelope):
        return {"task_type": envelope.task_type}


class ApprovalVerifier:
    def __init__(self, *, pending=True, approved=True):
        self.pending = pending
        self.approved = approved
        self.pending_calls = []
        self.approved_calls = []

    def verify_pending_request(self, approval_request_id, *, task_id, scope):
        self.pending_calls.append((approval_request_id, task_id, scope))
        return self.pending

    def verify_approved_request(self, approval_request_id, *, task_id, scope):
        self.approved_calls.append((approval_request_id, task_id, scope))
        return self.approved


class AssigneeVerifier:
    def __init__(self, *, employee_id="EMP-STRATEGY", error=None):
        self.employee_id = employee_id
        self.error = error
        self.calls = []

    def resolve_eligible_assignee(self, assignee_ref, *, package, scope, task_id):
        self.calls.append((assignee_ref, package, scope, task_id))
        if self.error:
            raise self.error
        return self.employee_id

    def release_capacity(self, task_id):
        return None


class OutputEvidenceVerifier:
    def __init__(self, submitted=True, accepted=True):
        self.submitted = submitted
        self.accepted = accepted
        self.calls = []

    def verify_submitted_output(self, task_id, scope):
        self.calls.append(("submitted", task_id, scope))
        return self.submitted

    def verify_accepted_output(self, task_id, scope):
        self.calls.append(("accepted", task_id, scope))
        return self.accepted


class AuditSink:
    def __init__(self, error=None):
        self.error = error
        self.events = []

    def record_task_transition(self, **event):
        if self.error:
            raise self.error
        self.events.append(event)


def context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal:owner",
            employee_id="EMP-OWNER",
            issuer="https://identity.example",
            subject="owner-subject",
        ),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-001",
    )


def task_and_envelope():
    scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
    task = TaskRecord(
        task_id="TASK-LIFE-001",
        scope=scope,
        title="Market research",
        created_by="EMP-OWNER",
    )
    envelope = TaskExecutionEnvelope(
        task_id="TASK-LIFE-001",
        task_type="market_research",
        task_type_version="1.0.0",
        scope=scope,
        requester_ref="principal:owner",
        accountable_owner_ref="EMP-STRATEGY",
        objective="Prepare an evidence-backed market overview",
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
        idempotency_key="idem:TASK-LIFE-001",
        correlation_id="corr:TASK-LIFE-001",
        created_at="2026-11-28T10:00:00+00:00",
        updated_at="2026-11-28T10:00:00+00:00",
    )
    return task, envelope


class TaskLifecycleApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.tasks = SQLiteTaskRepository(self.connection)
        self.contracts = SQLiteTaskExecutionContractRepository(self.connection, self.tasks)
        self.task, self.envelope = task_and_envelope()
        self.tasks.create(self.task)
        self.contracts.attach(self.envelope)
        self.connection.commit()
        self.context_verifier = ContextVerifier()
        self.authorizer = Authorizer()
        self.binder = PackageBinder()
        self.approvals = ApprovalVerifier()
        self.assignees = AssigneeVerifier()
        self.outputs = OutputEvidenceVerifier()
        self.audit = AuditSink()
        permissions = {
            AssignmentStatus.ASSIGNED: "task.assign",
            AssignmentStatus.ACCEPTED: "task.accept",
            AssignmentStatus.IN_PROGRESS: "task.start",
            AssignmentStatus.PENDING_REVIEW: "task.submit_review",
            AssignmentStatus.PENDING_APPROVAL: "task.request_approval",
            AssignmentStatus.COMPLETED: "task.complete",
            AssignmentStatus.BLOCKED: "task.block",
            AssignmentStatus.CANCELLED: "task.cancel",
        }
        self.service = TaskLifecycleApplicationService(
            context_verifier=self.context_verifier,
            authorizer=self.authorizer,
            package_binder=self.binder,
            task_repository=self.tasks,
            contract_repository=self.contracts,
            approval_verifier=self.approvals,
            assignee_verifier=self.assignees,
            audit_sink=self.audit,
            transaction_context=lambda: self.connection,
            transition_permission_refs=permissions,
            output_evidence_verifier=self.outputs,
            clock=lambda: "2026-11-28T10:05:00+00:00",
        )

    def tearDown(self):
        self.connection.close()

    def transition(self, target, version, **kwargs):
        return self.service.transition(
            context(), self.task.task_id,
            target=target, expected_version=version, **kwargs,
        )

    def move_to_pending_review(self):
        self.transition(AssignmentStatus.ASSIGNED, 1, assignee_ref="principal:strategy")
        self.transition(AssignmentStatus.ACCEPTED, 2)
        self.transition(AssignmentStatus.IN_PROGRESS, 3)
        return self.transition(AssignmentStatus.PENDING_REVIEW, 4)

    def test_task_cannot_enter_review_without_submitted_output_evidence(self):
        self.transition(AssignmentStatus.ASSIGNED, 1, assignee_ref="principal:strategy")
        self.transition(AssignmentStatus.ACCEPTED, 2)
        self.transition(AssignmentStatus.IN_PROGRESS, 3)
        self.outputs.submitted = False
        with self.assertRaisesRegex(TaskTransitionApplicationError, "must be submitted before review"):
            self.transition(AssignmentStatus.PENDING_REVIEW, 4)
        self.assertEqual(self.tasks.get(self.task.task_id).status, AssignmentStatus.IN_PROGRESS)

    def test_task_cannot_complete_until_reviewer_accepts_output(self):
        self.move_to_pending_review()
        self.outputs.accepted = False
        with self.assertRaisesRegex(TaskTransitionApplicationError, "explicitly accepted"):
            self.transition(AssignmentStatus.COMPLETED, 5)
        self.assertEqual(self.tasks.get(self.task.task_id).status, AssignmentStatus.PENDING_REVIEW)

    def test_assignment_resolves_eligible_assignee_and_records_audit(self):
        updated = self.transition(AssignmentStatus.ASSIGNED, 1, assignee_ref="principal:strategy")
        self.assertEqual(updated.status, AssignmentStatus.ASSIGNED)
        self.assertEqual(updated.assignee_id, "EMP-STRATEGY")
        self.assertEqual(self.assignees.calls[0][0], "principal:strategy")
        self.assertEqual(self.authorizer.calls[0][1], "task.assign")
        self.assertEqual(self.audit.events[0]["principal_id"], "principal:owner")
        self.assertEqual(self.audit.events[0]["task_version"], 2)

    def test_assignment_requires_assignee_and_eligibility(self):
        with self.assertRaisesRegex(TaskTransitionApplicationError, "explicit eligible assignee"):
            self.transition(AssignmentStatus.ASSIGNED, 1)
        self.assignees.error = PermissionError("insufficient competency")
        with self.assertRaises(PermissionError):
            self.transition(AssignmentStatus.ASSIGNED, 1, assignee_ref="principal:other")
        self.assertEqual(self.tasks.get(self.task.task_id).status, AssignmentStatus.DRAFT)

    def test_invalid_or_unauthorized_context_is_denied_before_task_read(self):
        self.context_verifier.error = RuntimeError("revoked")
        with self.assertRaisesRegex(TaskTransitionApplicationError, "invalid or inactive"):
            self.transition(AssignmentStatus.ASSIGNED, 1, assignee_ref="principal:strategy")
        self.context_verifier.error = None
        self.authorizer.error = PermissionError("denied")
        with self.assertRaisesRegex(TaskTransitionApplicationError, "Foundation denied"):
            self.transition(AssignmentStatus.ASSIGNED, 1, assignee_ref="principal:strategy")
        self.assertEqual(self.tasks.get(self.task.task_id).status, AssignmentStatus.DRAFT)

    def test_transition_requires_current_expected_version(self):
        with self.assertRaises(TaskConcurrencyConflict):
            self.transition(AssignmentStatus.ASSIGNED, 9, assignee_ref="principal:strategy")
        self.assertEqual(self.tasks.get(self.task.task_id).version, 1)

    def test_pending_approval_requires_verified_submitted_request(self):
        self.move_to_pending_review()
        self.approvals.pending = False
        with self.assertRaisesRegex(TaskTransitionApplicationError, "missing, inactive or mismatched"):
            self.transition(
                AssignmentStatus.PENDING_APPROVAL, 5,
                approval_request_id="APPROVAL-001",
            )
        self.assertEqual(self.tasks.get(self.task.task_id).status, AssignmentStatus.PENDING_REVIEW)
        self.approvals.pending = True
        updated = self.transition(
            AssignmentStatus.PENDING_APPROVAL, 5,
            approval_request_id="APPROVAL-001",
        )
        self.assertEqual(updated.status, AssignmentStatus.PENDING_APPROVAL)
        self.assertEqual(updated.approval_request_id, "APPROVAL-001")

    def test_completion_from_pending_approval_rechecks_exact_final_approval(self):
        self.move_to_pending_review()
        self.transition(
            AssignmentStatus.PENDING_APPROVAL, 5,
            approval_request_id="APPROVAL-001",
        )
        self.approvals.approved = False
        with self.assertRaisesRegex(TaskTransitionApplicationError, "Final Owner approval"):
            self.transition(AssignmentStatus.COMPLETED, 6)
        self.assertEqual(self.tasks.get(self.task.task_id).status, AssignmentStatus.PENDING_APPROVAL)
        self.approvals.approved = True
        updated = self.transition(AssignmentStatus.COMPLETED, 6)
        self.assertEqual(updated.status, AssignmentStatus.COMPLETED)
        self.assertEqual(self.approvals.approved_calls[-1][0], "APPROVAL-001")

    def test_audit_failure_rolls_back_lifecycle_transition(self):
        self.audit.error = RuntimeError("audit unavailable")
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.transition(AssignmentStatus.ASSIGNED, 1, assignee_ref="principal:strategy")
        restored = self.tasks.get(self.task.task_id)
        self.assertEqual(restored.status, AssignmentStatus.DRAFT)
        self.assertEqual(restored.version, 1)

    def test_approval_reference_is_not_accepted_for_other_transitions(self):
        with self.assertRaisesRegex(TaskTransitionApplicationError, "accepted only when requesting approval"):
            self.transition(
                AssignmentStatus.ASSIGNED, 1,
                assignee_ref="principal:strategy",
                approval_request_id="APPROVAL-001",
            )


if __name__ == "__main__":
    unittest.main()
