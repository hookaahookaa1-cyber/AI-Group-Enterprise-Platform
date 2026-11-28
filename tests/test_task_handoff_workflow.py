import sqlite3
import unittest
from types import SimpleNamespace
from dataclasses import replace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.handoffs import (
    HandoffAlreadyExists,
    HandoffIdempotencyConflict,
    HandoffNotFound,
    HandoffStatus,
    HandoffTransitionError,
    SQLiteHandoffRepository,
    TaskHandoffApplicationService,
    TaskHandoffApplicationError,
)
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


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


class PackageBinder:
    def bind(self, envelope):
        department, service, owner = {
            "source_report": ("D07", "STR-SVC-001", "EMP-SENDER"),
            "target_analysis": ("D01", "OPS-SVC-001", "EMP-RECIPIENT"),
        }[envelope.task_type]
        return SimpleNamespace(
            task=SimpleNamespace(
                department_id=department,
                service_id=service,
                owner_ref=owner,
            )
        )


class EvidenceVerifier:
    def __init__(self, valid=True):
        self.valid = valid
        self.calls = []

    def verify_evidence_refs(self, refs, *, source_task_id, scope):
        self.calls.append((refs, source_task_id, scope))
        return self.valid


class AuditSink:
    def __init__(self, error=None):
        self.error = error
        self.events = []

    def record_handoff_event(self, **event):
        if self.error:
            raise self.error
        self.events.append(event)


def owner_context(principal_id, employee_id):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id,
            employee_id=employee_id,
            issuer="https://identity.example",
            subject=principal_id,
        ),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-" + employee_id,
    )


def task_and_envelope(task_id, task_type, owner_ref, status):
    scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
    task = TaskRecord(
        task_id=task_id,
        scope=scope,
        title=task_type,
        created_by="EMP-SENDER",
        status=status,
    )
    envelope = TaskExecutionEnvelope(
        task_id=task_id,
        task_type=task_type,
        task_type_version="1.0.0",
        scope=scope,
        requester_ref="principal:sender",
        accountable_owner_ref=owner_ref,
        objective="Complete department service work",
        priority="normal",
        input_contract_ref=f"{task_type}.Input@1.0.0",
        inputs={"reference": task_id},
        required_competencies=("analysis",),
        required_capabilities=("research",),
        required_permission_refs=("task.read",),
        allowed_tool_refs=("research.search@1.0.0",),
        workflow_ref=f"{task_type}.workflow@1.0.0",
        output_contract_ref=f"{task_type}.Output@1.0.0",
        acceptance_criteria=("Provide evidence",),
        idempotency_key="idem:" + task_id,
        correlation_id="corr:" + task_id,
        created_at="2026-11-28T09:00:00+00:00",
        updated_at="2026-11-28T09:00:00+00:00",
    )
    return task, envelope


class TaskHandoffApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.tasks = SQLiteTaskRepository(self.connection)
        self.contracts = SQLiteTaskExecutionContractRepository(self.connection, self.tasks)
        self.handoffs = SQLiteHandoffRepository(self.connection)
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.source_task, self.source_envelope = task_and_envelope(
            "TASK-SOURCE", "source_report", "EMP-SENDER", AssignmentStatus.COMPLETED,
        )
        self.target_task, self.target_envelope = task_and_envelope(
            "TASK-TARGET", "target_analysis", "EMP-RECIPIENT", AssignmentStatus.DRAFT,
        )
        self.tasks.create(self.source_task)
        self.tasks.create(self.target_task)
        self.contracts.attach(self.source_envelope)
        self.contracts.attach(self.target_envelope)
        self.connection.commit()
        self.context_verifier = ContextVerifier()
        self.authorizer = Authorizer()
        self.binder = PackageBinder()
        self.evidence = EvidenceVerifier()
        self.audit = AuditSink()
        self.now = "2026-11-28T10:00:00+00:00"
        self.service = TaskHandoffApplicationService(
            context_verifier=self.context_verifier,
            authorizer=self.authorizer,
            package_binder=self.binder,
            task_repository=self.tasks,
            contract_repository=self.contracts,
            handoff_repository=self.handoffs,
            evidence_verifier=self.evidence,
            audit_sink=self.audit,
            transaction_context=lambda: self.connection,
            permission_refs={
                HandoffStatus.PROPOSED: "task.handoff.create",
                HandoffStatus.ACCEPTED: "task.handoff.accept",
                HandoffStatus.REJECTED: "task.handoff.reject",
                HandoffStatus.CANCELLED: "task.handoff.cancel",
                HandoffStatus.ESCALATED: "task.handoff.escalate",
            },
            clock=lambda: self.now,
        )

    def tearDown(self):
        self.connection.close()

    def create(self, **overrides):
        values = {
            "handoff_id": "HANDOFF-001",
            "source_task_id": "TASK-SOURCE",
            "target_task_id": "TASK-TARGET",
            "evidence_refs": ("evidence://verified/source-output",),
            "acceptance_criteria": ("Validate market assumptions",),
            "sla_due_at": "2026-11-28T11:00:00+00:00",
            "idempotency_key": "idem:HANDOFF-001",
            "correlation_id": "corr:HANDOFF-001",
        }
        values.update(overrides)
        return self.service.create_handoff(owner_context("principal:sender", "EMP-SENDER"), **values)

    def test_create_derives_departments_and_recipient_from_approved_packages(self):
        record = self.create()
        self.assertEqual(record.status, HandoffStatus.PROPOSED)
        self.assertEqual(record.source_department_id, "D07")
        self.assertEqual(record.target_department_id, "D01")
        self.assertEqual(record.target_service_id, "OPS-SVC-001")
        self.assertEqual(record.recipient_owner_ref, "EMP-RECIPIENT")
        self.assertEqual(self.evidence.calls[0][1], "TASK-SOURCE")
        self.assertEqual(self.audit.events[0]["to_status"], HandoffStatus.PROPOSED)

    def test_source_must_be_completed(self):
        pending_source = replace(
            self.source_task,
            status=AssignmentStatus.PENDING_REVIEW,
            version=2,
        )
        self.tasks.save(pending_source, expected_version=self.source_task.version)
        with self.assertRaisesRegex(TaskHandoffApplicationError, "Source task must be completed"):
            self.create()

    def test_target_must_be_unassigned_draft(self):
        assigned_target = replace(
            self.target_task,
            status=AssignmentStatus.ASSIGNED,
            assignee_id="EMP-RECIPIENT",
            version=2,
        )
        self.tasks.save(assigned_target, expected_version=self.target_task.version)
        with self.assertRaisesRegex(TaskHandoffApplicationError, "Target task must be an unassigned Draft"):
            self.create()

    def test_evidence_must_be_verified_and_bound_to_source(self):
        self.evidence.valid = False
        with self.assertRaisesRegex(TaskHandoffApplicationError, "evidence is missing"):
            self.create()
        with self.assertRaises(HandoffNotFound):
            self.handoffs.get("HANDOFF-001")

    def test_handoff_requires_same_exact_scope(self):
        other_scope = Scope("GROUP-001", company_id="COMP-OTHER", business_id="BUS-OTHER")
        other_task = TaskRecord(
            task_id="TASK-OTHER",
            scope=other_scope,
            title="Other target",
            created_by="EMP-SENDER",
        )
        self.tasks.create(other_task)
        with self.assertRaisesRegex(TaskHandoffApplicationError, "same exact scope"):
            self.create(target_task_id="TASK-OTHER")

    def test_recipient_owner_accepts_and_target_task_remains_draft_for_assignment(self):
        self.create()
        updated = self.service.respond(
            owner_context("principal:recipient", "EMP-RECIPIENT"),
            "HANDOFF-001",
            decision=HandoffStatus.ACCEPTED,
            expected_version=1,
        )
        self.assertEqual(updated.status, HandoffStatus.ACCEPTED)
        self.assertEqual(updated.responded_by_employee_id, "EMP-RECIPIENT")
        self.assertEqual(self.tasks.get("TASK-TARGET").status, AssignmentStatus.DRAFT)

    def test_only_receiving_owner_can_accept_or_reject(self):
        self.create()
        with self.assertRaisesRegex(HandoffTransitionError, "receiving service owner"):
            self.service.respond(
                owner_context("principal:sender", "EMP-SENDER"),
                "HANDOFF-001",
                decision=HandoffStatus.ACCEPTED,
                expected_version=1,
            )
        with self.assertRaisesRegex(HandoffTransitionError, "receiving service owner"):
            self.service.respond(
                owner_context("principal:other", "EMP-OTHER"),
                "HANDOFF-001",
                decision=HandoffStatus.REJECTED,
                expected_version=1,
                reason="Not our responsibility",
            )

    def test_rejection_requires_reason_and_is_audited(self):
        self.create()
        with self.assertRaisesRegex(HandoffTransitionError, "requires a reason"):
            self.service.respond(
                owner_context("principal:recipient", "EMP-RECIPIENT"),
                "HANDOFF-001",
                decision=HandoffStatus.REJECTED,
                expected_version=1,
            )
        rejected = self.service.respond(
            owner_context("principal:recipient", "EMP-RECIPIENT"),
            "HANDOFF-001",
            decision=HandoffStatus.REJECTED,
            expected_version=1,
            reason="Input evidence does not answer the requested question",
        )
        self.assertEqual(rejected.status, HandoffStatus.REJECTED)
        self.assertEqual(rejected.response_reason, "Input evidence does not answer the requested question")

    def test_only_sender_can_cancel(self):
        self.create()
        with self.assertRaisesRegex(HandoffTransitionError, "original sender"):
            self.service.cancel(
                owner_context("principal:recipient", "EMP-RECIPIENT"),
                "HANDOFF-001",
                expected_version=1,
                reason="Cancel",
            )
        cancelled = self.service.cancel(
            owner_context("principal:sender", "EMP-SENDER"),
            "HANDOFF-001",
            expected_version=1,
            reason="Request withdrawn",
        )
        self.assertEqual(cancelled.status, HandoffStatus.CANCELLED)

    def test_sla_escalation_is_denied_before_due_and_allowed_after_due(self):
        self.create()
        with self.assertRaisesRegex(TaskHandoffApplicationError, "SLA has not expired"):
            self.service.escalate(
                owner_context("principal:ops", "EMP-OPS"),
                "HANDOFF-001",
                expected_version=1,
                reason="Escalate",
            )
        self.now = "2026-11-28T11:01:00+00:00"
        escalated = self.service.escalate(
            owner_context("principal:ops", "EMP-OPS"),
            "HANDOFF-001",
            expected_version=1,
            reason="Receiving department missed the agreed SLA",
        )
        self.assertEqual(escalated.status, HandoffStatus.ESCALATED)

    def test_idempotency_conflict_prevents_duplicate_handoff(self):
        self.create()
        with self.assertRaises(HandoffIdempotencyConflict):
            self.create(handoff_id="HANDOFF-002")

    def test_audit_failure_rolls_back_handoff_creation(self):
        self.audit.error = RuntimeError("audit unavailable")
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.create()
        with self.assertRaises(HandoffNotFound):
            self.handoffs.get("HANDOFF-001")

    def test_acceptance_audit_failure_rolls_back_transition_and_retry_is_single(self):
        self.create()
        audit_count_before = len(self.audit.events)
        self.audit.error = RuntimeError("audit unavailable")
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.service.respond(
                owner_context("principal:recipient", "EMP-RECIPIENT"),
                "HANDOFF-001",
                decision=HandoffStatus.ACCEPTED,
                expected_version=1,
            )

        after_failure = self.handoffs.get("HANDOFF-001")
        self.assertEqual(after_failure.status, HandoffStatus.PROPOSED)
        self.assertEqual(after_failure.version, 1)
        self.assertEqual(self.tasks.get("TASK-TARGET").status, AssignmentStatus.DRAFT)
        self.assertIsNone(self.tasks.get("TASK-TARGET").assignee_id)

        self.audit.error = None
        accepted = self.service.respond(
            owner_context("principal:recipient", "EMP-RECIPIENT"),
            "HANDOFF-001",
            decision=HandoffStatus.ACCEPTED,
            expected_version=1,
        )
        self.assertEqual(accepted.status, HandoffStatus.ACCEPTED)
        self.assertEqual(accepted.version, 2)
        self.assertEqual(len(accepted.history), 1)
        self.assertEqual(len(self.audit.events), audit_count_before + 1)

    def test_acceptance_rejects_target_task_that_changed_after_proposal(self):
        self.create()
        assigned = replace(
            self.target_task,
            status=AssignmentStatus.ASSIGNED,
            assignee_id="EMP-RECIPIENT",
            version=2,
        )
        self.tasks.save(assigned, expected_version=self.target_task.version)
        self.connection.commit()
        with self.assertRaisesRegex(TaskHandoffApplicationError, "no longer an unassigned Draft"):
            self.service.respond(
                owner_context("principal:recipient", "EMP-RECIPIENT"),
                "HANDOFF-001",
                decision=HandoffStatus.ACCEPTED,
                expected_version=1,
            )

    def test_handoff_repository_round_trip_preserves_history(self):
        self.create()
        accepted = self.service.respond(
            owner_context("principal:recipient", "EMP-RECIPIENT"),
            "HANDOFF-001",
            decision=HandoffStatus.ACCEPTED,
            expected_version=1,
        )
        restored = self.handoffs.get("HANDOFF-001")
        self.assertEqual(restored, accepted)
        self.assertEqual(len(restored.history), 1)


if __name__ == "__main__":
    unittest.main()
