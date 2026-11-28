import sqlite3
import unittest
from types import SimpleNamespace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.outputs import TaskOutputStatus
from group_operating_systems.tasks.review_workflow import (
    SQLiteTaskReviewWorkflowRepository,
    TaskOutputReviewWorkflowService,
    TaskReviewWorkflowConflict,
    TaskReviewWorkflowError,
    TaskReviewWorkflowStatus,
)


def context(employee="EMP-REVIEWER", principal="principal:reviewer"):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal,
            employee_id=employee,
            issuer="https://identity.example",
            subject=principal,
        ),
        authenticated_at="2026-11-28T09:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-review-workflow",
    )


class FakeOutputRepository:
    def __init__(self, record):
        self.record = record

    def get(self, task_id):
        if self.record is None:
            raise LookupError(task_id)
        return self.record


class FakeOutputService:
    def __init__(self, record):
        self.output_repository = FakeOutputRepository(record)
        self.review_calls = []

    def _trusted(self, request):
        return request

    def review_output(self, request, task_id, **kwargs):
        self.review_calls.append((request, task_id, kwargs))
        current = self.output_repository.get(task_id)
        self.output_repository.record = SimpleNamespace(
            task_id=task_id,
            status=kwargs["decision"],
            version=current.version + 1,
            reviewed_by_employee_id=request.principal.employee_id,
            reviewed_by_principal_ref=request.principal.principal_id,
            evidence_refs=current.evidence_refs,
        )
        return self.output_repository.record


class FakeTaskRepository:
    def __init__(self, task):
        self.task = task

    def get(self, task_id):
        if task_id != self.task.task_id:
            raise LookupError(task_id)
        return self.task


class FakeContractRepository:
    def __init__(self, envelope):
        self.envelope = envelope

    def get(self, task_id):
        return self.envelope


class FakeLifecycleService:
    def __init__(self, task_repository):
        self.task_repository = task_repository
        self.calls = []

    def transition(self, request, task_id, *, target, expected_version, reason, approval_request_id=None):
        self.calls.append((request, task_id, target, expected_version, reason, approval_request_id))
        current = self.task_repository.task
        if current.version != expected_version:
            raise RuntimeError("version conflict")
        updated = TaskRecord(
            task_id=current.task_id,
            scope=current.scope,
            title=current.title,
            created_by=current.created_by,
            assignee_id=current.assignee_id,
            status=target,
            approval_request_id=approval_request_id if target == AssignmentStatus.PENDING_APPROVAL else current.approval_request_id,
            version=current.version + 1,
            created_at=current.created_at,
            updated_at="2026-11-28T10:00:00+00:00",
        )
        self.task_repository.task = updated
        return updated


class Audit:
    def __init__(self):
        self.events = []

    def record_task_review_workflow(self, **event):
        self.events.append(event)


class FailOnceRepository(SQLiteTaskReviewWorkflowRepository):
    def __init__(self, connection, fail_on_save_number):
        super().__init__(connection)
        self.fail_on_save_number = fail_on_save_number
        self.save_calls = 0

    def save(self, record, *, expected_version):
        self.save_calls += 1
        if self.save_calls == self.fail_on_save_number:
            raise RuntimeError("simulated checkpoint failure")
        return super().save(record, expected_version=expected_version)


class TaskOutputReviewWorkflowServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.task = TaskRecord(
            task_id="TASK-REVIEW-WORKFLOW",
            scope=self.scope,
            title="Operations task",
            created_by="EMP-OWNER",
            assignee_id="EMP-AGENT",
            status=AssignmentStatus.PENDING_REVIEW,
            version=4,
            created_at="2026-11-28T09:00:00+00:00",
            updated_at="2026-11-28T09:30:00+00:00",
        )
        self.envelope = self.make_envelope()
        self.output = SimpleNamespace(
            task_id=self.task.task_id,
            status=TaskOutputStatus.SUBMITTED,
            version=2,
            evidence_refs=("evidence://verified/output",),
            reviewed_by_employee_id=None,
            reviewed_by_principal_ref=None,
        )
        self.outputs = FakeOutputService(self.output)
        self.tasks = FakeTaskRepository(self.task)
        self.contracts = FakeContractRepository(self.envelope)
        self.lifecycle = FakeLifecycleService(self.tasks)
        self.audit = Audit()
        self.repository = SQLiteTaskReviewWorkflowRepository(self.connection)
        self.counter = 0
        self.service = self.make_service()

    def tearDown(self):
        self.connection.close()

    def make_envelope(self, approval_policy_ref=None):
        return TaskExecutionEnvelope(
            task_id="TASK-REVIEW-WORKFLOW",
            task_type="operations",
            task_type_version="1.0.0",
            scope=self.scope,
            requester_ref="principal:owner",
            accountable_owner_ref="EMP-005",
            objective="Test review orchestration",
            priority="normal",
            input_contract_ref="Operations.Input@1.0.0",
            inputs={"test": True},
            required_competencies=("operations",),
            required_capabilities=("task.output.submit",),
            required_permission_refs=("group.task.output.submit",),
            allowed_tool_refs=("ops.task.submit_output@1.0.0",),
            workflow_ref="operations-workflow@1.0.0",
            output_contract_ref="Operations.Output@1.0.0",
            acceptance_criteria=("Evidence accepted",),
            idempotency_key="idem:review-task",
            correlation_id="corr:review-task",
            created_at="2026-11-28T09:00:00+00:00",
            updated_at="2026-11-28T09:00:00+00:00",
            reviewer_ref="EMP-REVIEWER",
            approval_policy_ref=approval_policy_ref,
        )

    def make_service(self, repository=None):
        def workflow_id():
            self.counter += 1
            return f"REVIEW-WORKFLOW-{self.counter}"
        return TaskOutputReviewWorkflowService(
            output_service=self.outputs,
            lifecycle_service=self.lifecycle,
            task_repository=self.tasks,
            contract_repository=self.contracts,
            workflow_repository=repository or self.repository,
            transaction_context=lambda: self.connection,
            workflow_id_factory=workflow_id,
            audit_sink=self.audit,
        )

    def review(self, *, decision=TaskOutputStatus.ACCEPTED, key="idem:review-1", reason="Evidence checked", approval=None):
        return self.service.review_and_advance(
            context(), self.task.task_id,
            expected_task_version=4, expected_output_version=2,
            decision=decision, reason=reason, idempotency_key=key,
            correlation_id="corr:review", approval_request_id=approval,
        )

    def test_acceptance_advances_task_to_completed_after_output_review(self):
        result = self.review()
        self.assertEqual(result.output.status, TaskOutputStatus.ACCEPTED)
        self.assertEqual(result.task.status, AssignmentStatus.COMPLETED)
        self.assertEqual(result.workflow.status, TaskReviewWorkflowStatus.COMPLETED)
        self.assertEqual(self.lifecycle.calls[0][2], AssignmentStatus.COMPLETED)

    def test_rejection_returns_task_to_in_progress_with_reason(self):
        result = self.review(
            decision=TaskOutputStatus.REJECTED,
            reason="Missing supplier registry proof",
        )
        self.assertEqual(result.output.status, TaskOutputStatus.REJECTED)
        self.assertEqual(result.task.status, AssignmentStatus.IN_PROGRESS)
        self.assertEqual(self.lifecycle.calls[0][4], "Missing supplier registry proof")

    def test_approval_policy_routes_accepted_output_to_pending_owner_approval(self):
        self.contracts.envelope = self.make_envelope("owner.approval.policy")
        result = self.review(approval="APPROVAL-REQ-001")
        self.assertEqual(result.task.status, AssignmentStatus.PENDING_APPROVAL)
        self.assertEqual(result.task.approval_request_id, "APPROVAL-REQ-001")

    def test_missing_owner_approval_request_fails_before_output_is_reviewed(self):
        self.contracts.envelope = self.make_envelope("owner.approval.policy")
        with self.assertRaisesRegex(TaskReviewWorkflowError, "Owner approval request is required"):
            self.review()
        self.assertEqual(self.outputs.review_calls, [])

    def test_completed_workflow_replay_does_not_repeat_review_or_transition(self):
        first = self.review()
        second = self.review()
        self.assertEqual(first.workflow, second.workflow)
        self.assertEqual(len(self.outputs.review_calls), 1)
        self.assertEqual(len(self.lifecycle.calls), 1)

    def test_idempotency_key_cannot_be_reused_for_a_different_decision(self):
        self.review()
        with self.assertRaises(TaskReviewWorkflowConflict):
            self.review(decision=TaskOutputStatus.REJECTED, key="idem:review-1", reason="Different decision")

    def test_recovers_when_output_review_commits_before_workflow_checkpoint(self):
        repository = FailOnceRepository(self.connection, fail_on_save_number=1)
        service = self.make_service(repository)
        with self.assertRaisesRegex(RuntimeError, "checkpoint failure"):
            service.review_and_advance(
                context(), self.task.task_id, expected_task_version=4,
                expected_output_version=2, decision=TaskOutputStatus.ACCEPTED,
                reason="Evidence checked", idempotency_key="idem:recover-output",
                correlation_id="corr:recover-output",
            )
        self.assertEqual(self.outputs.output_repository.record.status, TaskOutputStatus.ACCEPTED)
        result = service.review_and_advance(
            context(), self.task.task_id, expected_task_version=4,
            expected_output_version=2, decision=TaskOutputStatus.ACCEPTED,
            reason="Evidence checked", idempotency_key="idem:recover-output",
            correlation_id="corr:recover-output",
        )
        self.assertEqual(result.task.status, AssignmentStatus.COMPLETED)
        self.assertEqual(len(self.outputs.review_calls), 1)

    def test_recovers_when_task_transition_commits_before_final_checkpoint(self):
        repository = FailOnceRepository(self.connection, fail_on_save_number=2)
        service = self.make_service(repository)
        with self.assertRaisesRegex(RuntimeError, "checkpoint failure"):
            service.review_and_advance(
                context(), self.task.task_id, expected_task_version=4,
                expected_output_version=2, decision=TaskOutputStatus.ACCEPTED,
                reason="Evidence checked", idempotency_key="idem:recover-task",
                correlation_id="corr:recover-task",
            )
        self.assertEqual(self.tasks.task.status, AssignmentStatus.COMPLETED)
        result = service.review_and_advance(
            context(), self.task.task_id, expected_task_version=4,
            expected_output_version=2, decision=TaskOutputStatus.ACCEPTED,
            reason="Evidence checked", idempotency_key="idem:recover-task",
            correlation_id="corr:recover-task",
        )
        self.assertEqual(result.workflow.status, TaskReviewWorkflowStatus.COMPLETED)
        self.assertEqual(len(self.lifecycle.calls), 1)


if __name__ == "__main__":
    unittest.main()
