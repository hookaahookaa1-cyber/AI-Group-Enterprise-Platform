import sqlite3
import unittest
from dataclasses import replace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.application import (
    TaskCreationApplicationService,
    TaskCreationError,
)
from group_operating_systems.tasks.sqlite_execution_contracts import (
    SQLiteTaskExecutionContractRepository,
    TaskExecutionContractNotFound,
    TaskExecutionIdempotencyConflict,
)
from group_operating_systems.tasks.sqlite_repository import (
    SQLiteTaskRepository,
    TaskNotFound,
)


class FakeContextVerifier:
    def __init__(self, *, error=None, result=None):
        self.error = error
        self.result = result
        self.calls = 0

    def verify(self, context):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result or context


class FakeAuthorizer:
    def __init__(self, *, error=None):
        self.error = error
        self.calls = []

    def require_scope(self, actor_id, permission, scope):
        self.calls.append((actor_id, permission, scope))
        if self.error:
            raise self.error


class FakePackageBinder:
    def __init__(self, *, error=None):
        self.error = error
        self.calls = []

    def bind(self, envelope):
        self.calls.append(envelope)
        if self.error:
            raise self.error
        return object()


class FakeAuditSink:
    def __init__(self, *, error=None):
        self.error = error
        self.events = []

    def record_task_created(self, **event):
        if self.error:
            raise self.error
        self.events.append(event)


def trusted_context():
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


def task_and_envelope(**envelope_changes):
    scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
    task = TaskRecord(
        task_id="TASK-APP-001",
        scope=scope,
        title="Prepare market research",
        description="Prepare an evidence-backed market overview",
        created_by="EMP-OWNER",
    )
    values = {
        "task_id": "TASK-APP-001",
        "task_type": "market_research",
        "task_type_version": "1.0.0",
        "scope": scope,
        "requester_ref": "principal:owner",
        "accountable_owner_ref": "EMP-STRATEGY",
        "objective": "Prepare an evidence-backed market overview",
        "priority": "normal",
        "input_contract_ref": "Market.Input@1.0.0",
        "inputs": {"market": "Egypt"},
        "required_competencies": ("market_analysis",),
        "required_capabilities": ("market_research",),
        "required_permission_refs": ("task.create",),
        "allowed_tool_refs": ("research.search@1.0.0",),
        "workflow_ref": "market-research@1.0.0",
        "output_contract_ref": "Market.Output@1.0.0",
        "acceptance_criteria": ("Cite primary sources",),
        "idempotency_key": "idem:TASK-APP-001",
        "correlation_id": "corr:TASK-APP-001",
        "created_at": "2026-11-28T10:00:00+00:00",
        "updated_at": "2026-11-28T10:00:00+00:00",
    }
    values.update(envelope_changes)
    return task, TaskExecutionEnvelope(**values)


class TaskCreationApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.tasks = SQLiteTaskRepository(self.connection)
        self.contracts = SQLiteTaskExecutionContractRepository(self.connection, self.tasks)
        self.verifier = FakeContextVerifier()
        self.authorizer = FakeAuthorizer()
        self.binder = FakePackageBinder()
        self.audit = FakeAuditSink()
        self.service = TaskCreationApplicationService(
            context_verifier=self.verifier,
            authorizer=self.authorizer,
            package_binder=self.binder,
            task_repository=self.tasks,
            contract_repository=self.contracts,
            audit_sink=self.audit,
            transaction_context=lambda: self.connection,
            create_permission_ref="task.create",
        )

    def tearDown(self):
        self.connection.close()

    def test_creates_task_contract_and_audit_in_one_unit_of_work(self):
        context = trusted_context()
        task, envelope = task_and_envelope()
        result = self.service.create_task(context, task, envelope)
        self.assertEqual(result, task)
        self.assertEqual(self.tasks.get(task.task_id), task)
        self.assertEqual(self.contracts.get(task.task_id), envelope)
        self.assertEqual(len(self.audit.events), 1)
        self.assertEqual(self.audit.events[0]["principal_id"], "principal:owner")
        self.assertEqual(self.audit.events[0]["employee_id"], "EMP-OWNER")
        self.assertEqual(self.authorizer.calls, [("EMP-OWNER", "task.create", task.scope)])
        self.assertEqual(self.binder.calls, [envelope])

    def test_rejects_missing_or_invalid_trusted_context_before_authorization(self):
        task, envelope = task_and_envelope()
        with self.assertRaises(TaskCreationError):
            self.service.create_task(None, task, envelope)
        self.verifier.error = RuntimeError("revoked")
        with self.assertRaisesRegex(TaskCreationError, "invalid or inactive"):
            self.service.create_task(trusted_context(), task, envelope)
        self.assertEqual(self.authorizer.calls, [])

    def test_requester_and_creator_must_match_verified_principal(self):
        task, envelope = task_and_envelope(requester_ref="principal:other")
        with self.assertRaisesRegex(TaskCreationError, "requester"):
            self.service.create_task(trusted_context(), task, envelope)
        task, envelope = task_and_envelope()
        wrong_creator = TaskRecord(
            task_id=task.task_id,
            scope=task.scope,
            title=task.title,
            created_by="EMP-OTHER",
        )
        with self.assertRaisesRegex(TaskCreationError, "creator"):
            self.service.create_task(trusted_context(), wrong_creator, envelope)
        self.assertEqual(self.authorizer.calls, [])

    def test_task_and_envelope_identity_scope_and_due_date_must_match(self):
        task, envelope = task_and_envelope(task_id="TASK-OTHER")
        with self.assertRaisesRegex(TaskCreationError, "identifiers or scope"):
            self.service.create_task(trusted_context(), task, envelope)
        task, envelope = task_and_envelope(due_at="2026-12-01T00:00:00Z")
        with self.assertRaisesRegex(TaskCreationError, "due dates"):
            self.service.create_task(trusted_context(), task, envelope)

    def test_new_task_must_be_unassigned_draft_version_one(self):
        task, envelope = task_and_envelope()
        assigned = TaskRecord(
            task_id=task.task_id,
            scope=task.scope,
            title=task.title,
            created_by=task.created_by,
            assignee_id="EMP-ASSIGNEE",
        )
        with self.assertRaisesRegex(TaskCreationError, "unassigned Draft"):
            self.service.create_task(trusted_context(), assigned, envelope)
        completed = replace(envelope, status=AssignmentStatus.COMPLETED)
        with self.assertRaisesRegex(TaskCreationError, "unassigned Draft"):
            self.service.create_task(trusted_context(), task, completed)

    def test_package_mismatch_prevents_authorization_and_persistence(self):
        self.binder.error = ValueError("not approved")
        task, envelope = task_and_envelope()
        with self.assertRaisesRegex(TaskCreationError, "approved department"):
            self.service.create_task(trusted_context(), task, envelope)
        self.assertEqual(self.authorizer.calls, [])
        with self.assertRaises(TaskNotFound):
            self.tasks.get(task.task_id)

    def test_foundation_denial_prevents_persistence(self):
        self.authorizer.error = PermissionError("denied")
        task, envelope = task_and_envelope()
        with self.assertRaisesRegex(TaskCreationError, "Foundation denied"):
            self.service.create_task(trusted_context(), task, envelope)
        with self.assertRaises(TaskNotFound):
            self.tasks.get(task.task_id)

    def test_audit_failure_rolls_back_task_and_contract(self):
        self.audit.error = RuntimeError("audit unavailable")
        task, envelope = task_and_envelope()
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.service.create_task(trusted_context(), task, envelope)
        with self.assertRaises(TaskNotFound):
            self.tasks.get(task.task_id)
        with self.assertRaises(TaskExecutionContractNotFound):
            self.contracts.get(task.task_id)

    def test_idempotency_conflict_rolls_back_second_task(self):
        first_task, first_envelope = task_and_envelope()
        self.service.create_task(trusted_context(), first_task, first_envelope)
        second_task = TaskRecord(
            task_id="TASK-APP-002",
            scope=first_task.scope,
            title="Duplicate submission",
            created_by="EMP-OWNER",
        )
        second_envelope = replace(first_envelope, task_id="TASK-APP-002")
        with self.assertRaises(TaskExecutionIdempotencyConflict):
            self.service.create_task(trusted_context(), second_task, second_envelope)
        with self.assertRaises(TaskNotFound):
            self.tasks.get("TASK-APP-002")
        self.assertEqual(self.tasks.get("TASK-APP-001"), first_task)

    def test_transactional_action_commits_with_task_and_rolls_back_on_failure(self):
        self.connection.execute(
            "CREATE TABLE task_creation_links (task_id TEXT PRIMARY KEY, binding_id TEXT NOT NULL)"
        )
        task, envelope = task_and_envelope()
        result = self.service.create_task(
            trusted_context(), task, envelope,
            transactional_action=lambda record, contract: self.connection.execute(
                "INSERT INTO task_creation_links VALUES (?, ?)",
                (record.task_id, "BIND-001"),
            ),
        )
        self.assertEqual(task, result)
        self.assertEqual(
            ("BIND-001",),
            tuple(row[0] for row in self.connection.execute(
                "SELECT binding_id FROM task_creation_links WHERE task_id = ?",
                (task.task_id,),
            ).fetchall()),
        )

        failed_task, failed_envelope = task_and_envelope(
            task_id="TASK-APP-ROLLBACK",
            idempotency_key="idem:TASK-APP-ROLLBACK",
            correlation_id="corr:TASK-APP-ROLLBACK",
        )
        def fail_after_link(record, contract):
            self.connection.execute(
                "INSERT INTO task_creation_links VALUES (?, ?)",
                (record.task_id, "BIND-ROLLBACK"),
            )
            raise RuntimeError("binding link failed")
        with self.assertRaisesRegex(RuntimeError, "binding link failed"):
            self.service.create_task(
                trusted_context(), failed_task, failed_envelope,
                transactional_action=fail_after_link,
            )
        with self.assertRaises(TaskNotFound):
            self.tasks.get(failed_task.task_id)
        with self.assertRaises(TaskExecutionContractNotFound):
            self.contracts.get(failed_task.task_id)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM task_creation_links WHERE task_id = ?",
            (failed_task.task_id,),
        ).fetchone())

    def test_repositories_must_share_the_same_connection(self):
        other = sqlite3.connect(":memory:")
        other_tasks = SQLiteTaskRepository(other)
        other_contracts = SQLiteTaskExecutionContractRepository(other, other_tasks)
        with self.assertRaisesRegex(ValueError, "share one database connection"):
            TaskCreationApplicationService(
                context_verifier=self.verifier,
                authorizer=self.authorizer,
                package_binder=self.binder,
                task_repository=self.tasks,
                contract_repository=other_contracts,
                audit_sink=self.audit,
                transaction_context=lambda: self.connection,
                create_permission_ref="task.create",
            )
        other.close()


if __name__ == "__main__":
    unittest.main()
