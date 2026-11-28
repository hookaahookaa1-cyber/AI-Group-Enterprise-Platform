import sqlite3
import unittest

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.catalog.seeds.operations import build_operations_catalog
from group_operating_systems.operations.query_service import (
    OperationsQueryApplicationService,
    OperationsQueryError,
)
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.handoffs import SQLiteHandoffRepository
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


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


class Audit:
    def __init__(self):
        self.events = []

    def record_operations_read(self, **event):
        self.events.append(event)


def context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal:owner",
            employee_id="EMP-OWNER",
            issuer="https://identity.example",
            subject="owner-subject",
        ),
        authenticated_at="2026-11-28T09:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-ops-query",
    )


def make_task_and_envelope(scope):
    task = TaskRecord(
        task_id="TASK-OPS-READ",
        scope=scope,
        title="Operations SLA check",
        created_by="EMP-OWNER",
        status=AssignmentStatus.IN_PROGRESS,
        due_at="2026-11-28T09:30:00+00:00",
        created_at="2026-11-28T09:00:00+00:00",
        updated_at="2026-11-28T09:00:00+00:00",
    )
    envelope = TaskExecutionEnvelope(
        task_id=task.task_id,
        task_type="operations_test",
        task_type_version="1.0.0",
        scope=scope,
        requester_ref="principal:owner",
        accountable_owner_ref="EMP-OPS",
        objective="Read-only query fixture",
        priority="normal",
        input_contract_ref="OPS.Test.Input@1.0.0",
        inputs={"test": True},
        required_competencies=("operations",),
        required_capabilities=("task.read",),
        required_permission_refs=("group.task.read",),
        allowed_tool_refs=("ops.task.read@1.0.0",),
        workflow_ref="ops-test@1.0.0",
        output_contract_ref="OPS.Test.Output@1.0.0",
        acceptance_criteria=("Read task",),
        idempotency_key="idem:OPS-READ",
        correlation_id="corr:OPS-READ",
        created_at="2026-11-28T09:00:00+00:00",
        updated_at="2026-11-28T09:00:00+00:00",
    )
    return task, envelope


class OperationsQueryApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.tasks = SQLiteTaskRepository(self.connection)
        self.contracts = SQLiteTaskExecutionContractRepository(self.connection, self.tasks)
        self.handoffs = SQLiteHandoffRepository(self.connection)
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.task, self.envelope = make_task_and_envelope(self.scope)
        self.tasks.create(self.task)
        self.contracts.attach(self.envelope)
        self.connection.commit()
        self.authorizer = Authorizer()
        self.audit = Audit()
        self.service = OperationsQueryApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=self.authorizer,
            task_repository=self.tasks,
            contract_repository=self.contracts,
            handoff_repository=self.handoffs,
            catalog=build_operations_catalog(),
            audit_sink=self.audit,
            transaction_context=lambda: self.connection,
            permission_refs={
                "task.read": "group.task.read",
                "handoff.read": "group.handoff.read",
                "service.catalog.read": "group.service_catalog.read",
                "operations.report.read": "group.report.read",
            },
            clock=lambda: "2026-11-28T10:00:00+00:00",
        )

    def tearDown(self):
        self.connection.close()

    def test_task_read_is_exact_scope_authorized_and_audited(self):
        result = self.service.read_task(context(), self.task.task_id, correlation_id="corr-read")
        self.assertEqual(result.task, self.task)
        self.assertEqual(result.execution_contract, self.envelope)
        self.assertEqual(self.authorizer.calls, [("EMP-OWNER", "group.task.read", self.scope)])
        self.assertEqual(self.audit.events[0]["operation"], "task.read")
        self.assertEqual(self.audit.events[0]["result_count"], 1)

    def test_permission_denial_prevents_data_read_and_audit(self):
        denied = OperationsQueryApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(denied=True),
            task_repository=self.tasks,
            contract_repository=self.contracts,
            handoff_repository=self.handoffs,
            catalog=build_operations_catalog(),
            audit_sink=self.audit,
            transaction_context=lambda: self.connection,
            permission_refs={
                "task.read": "group.task.read",
                "handoff.read": "group.handoff.read",
                "service.catalog.read": "group.service_catalog.read",
                "operations.report.read": "group.report.read",
            },
            clock=lambda: "2026-11-28T10:00:00+00:00",
        )
        with self.assertRaisesRegex(OperationsQueryError, "Foundation denied"):
            denied.list_tasks(context(), self.scope, correlation_id="corr-denied")
        self.assertEqual(self.audit.events, [])

    def test_workload_report_uses_exact_scope_and_timezone_aware_sla(self):
        report = self.service.workload_report(context(), self.scope, correlation_id="corr-report")
        self.assertEqual(report.total_tasks, 1)
        self.assertEqual(report.tasks_by_status, {"in_progress": 1})
        self.assertEqual(report.overdue_tasks, (self.task.task_id,))
        self.assertEqual(report.open_handoffs, 0)
        self.assertEqual(self.audit.events[-1]["operation"], "operations.workload_report")

    def test_service_catalog_does_not_expose_draft_entries(self):
        services, tasks = self.service.read_service_catalog(
            context(), self.scope, correlation_id="corr-catalog", department_id="D01",
        )
        self.assertEqual(services, ())
        self.assertEqual(tasks, ())
        self.assertEqual(self.audit.events[-1]["result_count"], 0)

    def test_handoff_list_is_exact_scope(self):
        result = self.service.list_handoffs(context(), self.scope, correlation_id="corr-handoffs")
        self.assertEqual(result, ())
        self.assertEqual(self.audit.events[-1]["operation"], "handoff.list")


if __name__ == "__main__":
    unittest.main()
