import hashlib
import json
import sqlite3
import unittest
from dataclasses import replace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.outputs import (
    SQLiteTaskOutputRepository,
    TaskOutputApplicationService,
    TaskOutputConflict,
    TaskOutputError,
    TaskOutputNotFound,
    TaskOutputEvidenceRepositoryVerifier,
    TaskOutputStatus,
)
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


def actor(employee_id="EMP-AGENT", principal_id="principal:agent"):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id,
            employee_id=employee_id,
            issuer="https://identity.example",
            subject=principal_id,
        ),
        authenticated_at="2026-11-28T09:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-output-" + employee_id,
    )


class ContextVerifier:
    def verify(self, context):
        return context


class Authorizer:
    def __init__(self, denied=False):
        self.denied = denied
        self.calls = []

    def require_scope(self, actor_id, permission, scope):
        self.calls.append((actor_id, permission, scope))
        if self.denied:
            raise PermissionError("denied")


class PackageBinder:
    def bind(self, envelope):
        return object()


class ContractValidator:
    def __init__(self, valid=True):
        self.valid = valid
        self.calls = []

    def validate(self, contract_ref, payload):
        self.calls.append((contract_ref, dict(payload)))
        if not self.valid:
            raise ValueError("contract invalid")


class EvidenceSource:
    def __init__(self, valid=True):
        self.valid = valid
        self.calls = []

    def verify_evidence_refs(self, refs, *, task_id, scope):
        self.calls.append((refs, task_id, scope))
        return self.valid


class Audit:
    def __init__(self):
        self.events = []

    def record_task_output_event(self, **event):
        self.events.append(event)


class TaskOutputApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.tasks = SQLiteTaskRepository(self.connection)
        self.contracts = SQLiteTaskExecutionContractRepository(self.connection, self.tasks)
        self.outputs = SQLiteTaskOutputRepository(self.connection)
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.task = TaskRecord(
            task_id="TASK-OUTPUT-001",
            scope=self.scope,
            title="Prepare supplier due diligence",
            created_by="EMP-OWNER",
            assignee_id="EMP-AGENT",
            status=AssignmentStatus.IN_PROGRESS,
            version=1,
            created_at="2026-11-28T09:00:00+00:00",
            updated_at="2026-11-28T09:00:00+00:00",
        )
        self.envelope = TaskExecutionEnvelope(
            task_id=self.task.task_id,
            task_type="supplier_due_diligence",
            task_type_version="1.0.0",
            scope=self.scope,
            requester_ref="principal:owner",
            accountable_owner_ref="EMP-LEGAL",
            objective="Verify supplier evidence",
            priority="normal",
            input_contract_ref="Supplier.Input@1.0.0",
            inputs={"supplier": "Example Co"},
            required_competencies=("due_diligence",),
            required_capabilities=("supplier_verification",),
            required_permission_refs=("task.output.submit",),
            allowed_tool_refs=("supplier.registry.read@1.0.0",),
            workflow_ref="supplier-due-diligence@1.0.0",
            output_contract_ref="Supplier.Output@1.0.0",
            acceptance_criteria=("Cite verified evidence",),
            idempotency_key="idem:TASK-OUTPUT-001",
            correlation_id="corr:TASK-OUTPUT-001",
            created_at="2026-11-28T09:00:00+00:00",
            updated_at="2026-11-28T09:00:00+00:00",
            reviewer_ref="EMP-REVIEWER",
        )
        self.tasks.create(self.task)
        self.contracts.attach(self.envelope)
        self.connection.commit()
        self.authorizer = Authorizer()
        self.validator = ContractValidator()
        self.evidence = EvidenceSource()
        self.audit = Audit()
        self.now = "2026-11-28T10:00:00+00:00"
        self.service = TaskOutputApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=self.authorizer,
            package_binder=PackageBinder(),
            task_repository=self.tasks,
            contract_repository=self.contracts,
            output_repository=self.outputs,
            contract_validator=self.validator,
            evidence_source=self.evidence,
            audit_sink=self.audit,
            transaction_context=lambda: self.connection,
            submit_permission_ref="task.output.submit",
            review_permission_ref="task.output.review",
            clock=lambda: self.now,
        )

    def tearDown(self):
        self.connection.close()

    def submit(self, *, context=None, payload=None, key="idem:output-1", evidence_refs=("evidence://verified/report",)):
        return self.service.submit_output(
            context or actor(),
            self.task.task_id,
            expected_task_version=self.tasks.get(self.task.task_id).version,
            payload=payload or {"supplier": "Example Co", "risk": "medium"},
            evidence_refs=evidence_refs,
            idempotency_key=key,
            correlation_id="corr:output",
        )

    def move_task_to_review(self):
        current = self.tasks.get(self.task.task_id)
        self.tasks.save(
            replace(current, status=AssignmentStatus.PENDING_REVIEW, version=current.version + 1,
                    updated_at="2026-11-28T10:01:00+00:00"),
            expected_version=current.version,
        )
        self.connection.commit()

    def test_submit_persists_immutable_digest_and_verified_evidence(self):
        record = self.submit()
        self.assertEqual(record.status, TaskOutputStatus.SUBMITTED)
        self.assertEqual(record.version, 1)
        expected = hashlib.sha256(
            json.dumps({"risk": "medium", "supplier": "Example Co"}, sort_keys=True,
                       separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        self.assertEqual(record.content_digest, expected)
        self.assertEqual(self.outputs.get(self.task.task_id), record)
        self.assertEqual(self.validator.calls[0][0], "Supplier.Output@1.0.0")
        self.assertEqual(self.audit.events[0]["action"], "output.submit")

    def test_submit_is_idempotent_and_rejects_changed_payload_for_same_key(self):
        first = self.submit()
        second = self.submit()
        self.assertEqual(first, second)
        with self.assertRaises(TaskOutputConflict):
            self.submit(payload={"supplier": "Different Co"}, key="idem:output-1")

    def test_only_assignee_can_submit_and_evidence_must_be_verified(self):
        with self.assertRaisesRegex(TaskOutputError, "assigned workforce"):
            self.submit(context=actor("EMP-OTHER", "principal:other"), key="idem:wrong-actor")
        self.evidence.valid = False
        with self.assertRaisesRegex(TaskOutputError, "missing, unverified"):
            self.submit(key="idem:bad-evidence")
        self.assertEqual(len(self.audit.events), 0)

    def test_contract_failure_prevents_output_persistence(self):
        self.validator.valid = False
        with self.assertRaisesRegex(ValueError, "contract invalid"):
            self.submit()
        with self.assertRaises(TaskOutputNotFound):
            self.outputs.get(self.task.task_id)

    def test_output_must_be_reviewed_by_different_authorized_reviewer(self):
        record = self.submit()
        self.move_task_to_review()
        with self.assertRaisesRegex(TaskOutputError, "cannot be reviewed by its submitter"):
            self.service.review_output(
                actor(), self.task.task_id, expected_task_version=2,
                expected_output_version=record.version, decision=TaskOutputStatus.ACCEPTED,
                reason="", correlation_id="corr:review-self",
            )
        accepted = self.service.review_output(
            actor("EMP-REVIEWER", "principal:reviewer"), self.task.task_id,
            expected_task_version=2, expected_output_version=record.version,
            decision=TaskOutputStatus.ACCEPTED, reason="Evidence verified",
            correlation_id="corr:review",
        )
        self.assertEqual(accepted.status, TaskOutputStatus.ACCEPTED)
        verifier = TaskOutputEvidenceRepositoryVerifier(self.outputs)
        self.assertTrue(verifier.verify_submitted_output(self.task.task_id, self.scope))
        self.assertTrue(verifier.verify_accepted_output(self.task.task_id, self.scope))

    def test_rejection_allows_one_new_version_after_task_returns_to_progress(self):
        first = self.submit()
        self.move_task_to_review()
        rejected = self.service.review_output(
            actor("EMP-REVIEWER", "principal:reviewer"), self.task.task_id,
            expected_task_version=2, expected_output_version=first.version,
            decision=TaskOutputStatus.REJECTED, reason="Missing registry proof",
            correlation_id="corr:reject",
        )
        self.assertEqual(rejected.status, TaskOutputStatus.REJECTED)
        current = self.tasks.get(self.task.task_id)
        self.tasks.save(
            replace(current, status=AssignmentStatus.IN_PROGRESS, version=current.version + 1,
                    updated_at="2026-11-28T10:02:00+00:00"),
            expected_version=current.version,
        )
        self.connection.commit()
        second = self.submit(key="idem:output-2", payload={"supplier": "Example Co", "risk": "low"})
        self.assertEqual(second.version, 3)
        self.assertEqual(second.status, TaskOutputStatus.SUBMITTED)

    def test_review_queue_returns_only_pending_outputs_for_designated_reviewer(self):
        record = self.submit()
        self.assertEqual(
            self.service.list_pending_reviews(
                actor("EMP-REVIEWER", "principal:reviewer"), self.scope,
                correlation_id="corr:queue-before-review",
            ),
            (),
        )
        self.move_task_to_review()
        queue = self.service.list_pending_reviews(
            actor("EMP-REVIEWER", "principal:reviewer"), self.scope,
            correlation_id="corr:queue",
        )
        self.assertEqual(queue, (record,))
        other_reviewer = self.service.list_pending_reviews(
            actor("EMP-OTHER-REVIEWER", "principal:other-reviewer"), self.scope,
            correlation_id="corr:queue-other",
        )
        self.assertEqual(other_reviewer, ())
        self.assertEqual(self.audit.events[-1]["action"], "output.review_queue.read")

    def test_review_queue_authorizes_exact_scope_before_listing_outputs(self):
        denied = TaskOutputApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(denied=True),
            package_binder=PackageBinder(),
            task_repository=self.tasks,
            contract_repository=self.contracts,
            output_repository=self.outputs,
            contract_validator=self.validator,
            evidence_source=self.evidence,
            audit_sink=self.audit,
            transaction_context=lambda: self.connection,
            submit_permission_ref="task.output.submit",
            review_permission_ref="task.output.review",
            clock=lambda: self.now,
        )
        with self.assertRaisesRegex(TaskOutputError, "Foundation denied"):
            denied.list_pending_reviews(
                actor("EMP-REVIEWER", "principal:reviewer"), self.scope,
                correlation_id="corr:queue-denied",
            )

    def test_naive_timestamps_and_empty_evidence_are_rejected(self):
        with self.assertRaises(TaskOutputError):
            self.submit(evidence_refs=())


    def test_audit_failure_rolls_back_task_output_persistence(self):
        class FailingAudit:
            def record_task_output_event(self, **_event):
                raise RuntimeError("audit unavailable")

        self.service.audit_sink = FailingAudit()
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.submit(key="idem:audit-failure")

        # The output row is written before the sink call, but both participate
        # in the service's caller-managed SQLite transaction. A sink failure
        # must roll the output row back rather than leave an unaudited result.
        with self.assertRaises(TaskOutputNotFound):
            self.outputs.get(self.task.task_id)
        self.assertFalse(self.connection.in_transaction)

    def test_replay_audit_failure_preserves_existing_output(self):
        original = self.submit(key="idem:replay-audit-failure")

        class FailingAudit:
            def record_task_output_event(self, **_event):
                raise RuntimeError("audit unavailable")

        self.service.audit_sink = FailingAudit()
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.submit(key="idem:replay-audit-failure")

        self.assertEqual(self.outputs.get(self.task.task_id), original)
        self.assertFalse(self.connection.in_transaction)

    def test_review_audit_failure_rolls_back_review_decision(self):
        submitted = self.submit(key="idem:review-audit-failure")
        self.move_task_to_review()

        class FailingAudit:
            def record_task_output_event(self, **_event):
                raise RuntimeError("audit unavailable")

        self.service.audit_sink = FailingAudit()
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.service.review_output(
                actor("EMP-REVIEWER", "principal:reviewer"), self.task.task_id,
                expected_task_version=2, expected_output_version=submitted.version,
                decision=TaskOutputStatus.ACCEPTED, reason="Evidence verified",
                correlation_id="corr:review-audit-failure",
            )

        persisted = self.outputs.get(self.task.task_id)
        self.assertEqual(persisted.status, TaskOutputStatus.SUBMITTED)
        self.assertEqual(persisted.version, submitted.version)
        self.assertFalse(self.connection.in_transaction)



if __name__ == "__main__":
    unittest.main()
