import asyncio
import unittest
from collections.abc import Mapping
from dataclasses import replace
from types import SimpleNamespace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
from group_operating_systems.catalog.models import CatalogStatus
from group_operating_systems.catalog.seeds.operations import EVALUATIONS, PROMPTS, SERVICES, TASKS, TOOLS
from group_operating_systems.operations.tool_adapters import (
    OperationsToolAdapter,
    OperationsToolContractValidator,
    OperationsToolServices,
    build_operations_tool_adapters,
)
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.handoffs import HandoffStatus
from group_operating_systems.tools.broker import GroupToolExecutionContext


def approved_catalog():
    return DepartmentCapabilityCatalog(
        services=tuple(replace(x, status=CatalogStatus.APPROVED) for x in SERVICES),
        tasks=tuple(replace(x, status=CatalogStatus.APPROVED) for x in TASKS),
        prompts=tuple(replace(x, status=CatalogStatus.APPROVED) for x in PROMPTS),
        tools=tuple(replace(x, status=CatalogStatus.APPROVED) for x in TOOLS),
        evaluations=tuple(replace(x, status=CatalogStatus.APPROVED) for x in EVALUATIONS),
    )


def execution_context():
    scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
    trusted = TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal:ops-agent",
            employee_id="EMP-OPS-AGENT",
            issuer="https://identity.example",
            subject="ops-agent-subject",
        ),
        authenticated_at="2026-11-28T09:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-ops-adapter",
    )
    envelope = TaskExecutionEnvelope(
        task_id="TASK-PARENT",
        task_type="intake_triage",
        task_type_version="1.0.0",
        scope=scope,
        requester_ref=trusted.principal.principal_id,
        accountable_owner_ref="EMP-005",
        objective="Run Operations adapter tests",
        priority="normal",
        input_contract_ref="OPS.Intake.Request@1.0.0",
        inputs={"request": "test"},
        required_competencies=("workflow_triage", "service_ownership", "risk_assessment"),
        required_capabilities=TASKS[0].required_capabilities,
        required_permission_refs=TASKS[0].required_permission_refs,
        allowed_tool_refs=TASKS[0].allowed_tool_refs,
        workflow_ref="OPS-WF-INTAKE@1.0.0",
        output_contract_ref="OPS.Intake.Triage@1.0.0",
        acceptance_criteria=TASKS[0].acceptance_criteria,
        reviewer_ref=TASKS[0].reviewer_ref,
        idempotency_key="idem:parent",
        correlation_id="corr:parent",
        created_at="2026-11-28T09:00:00+00:00",
        updated_at="2026-11-28T09:00:00+00:00",
    )
    task = TaskRecord(
        task_id="TASK-PARENT",
        scope=scope,
        title="Parent Operations task",
        created_by="EMP-OWNER",
        assignee_id="EMP-OPS-AGENT",
        status=AssignmentStatus.IN_PROGRESS,
    )
    return GroupToolExecutionContext(trusted, task, envelope)


class OperationsToolContractValidatorTests(unittest.TestCase):
    def setUp(self):
        self.catalog = approved_catalog()
        self.validator = OperationsToolContractValidator(tuple(self.catalog.tools.values()))

    def test_validates_strict_versioned_input_contract(self):
        manifest = self.catalog.get_tool("ops.task.read", "1.0.0")
        self.validator.validate(manifest.input_contract_ref, {"task_id": "TASK-1"})

    def test_rejects_missing_extra_and_wrongly_typed_fields(self):
        manifest = self.catalog.get_tool("ops.task.read", "1.0.0")
        with self.assertRaises(ValueError):
            self.validator.validate(manifest.input_contract_ref, {})
        with self.assertRaises(ValueError):
            self.validator.validate(manifest.input_contract_ref, {"task_id": "TASK-1", "scope": "other"})
        with self.assertRaises(ValueError):
            self.validator.validate(manifest.input_contract_ref, {"task_id": 42})

    def test_rejects_boolean_as_expected_version_integer(self):
        manifest = self.catalog.get_tool("ops.task.assign", "1.0.0")
        with self.assertRaisesRegex(ValueError, "not boolean"):
            self.validator.validate(
                manifest.input_contract_ref,
                {"task_id": "TASK-1", "expected_version": True, "assignee_ref": "principal:agent"},
            )

    def test_unknown_contract_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not registered"):
            self.validator.validate("unknown@1.0.0", {})


class OperationsToolAdapterTests(unittest.TestCase):
    def setUp(self):
        self.catalog = approved_catalog()
        self.calls = {}
        self.created = []

        class TaskCreation:
            def create_task(inner, context, task, envelope):
                self.created.append((context, task, envelope))
                return task

        class Lifecycle:
            def transition(inner, context, task_id, **kwargs):
                self.calls["lifecycle"] = (context, task_id, kwargs)
                return SimpleNamespace(task_id=task_id, status=kwargs["target"], version=kwargs["expected_version"] + 1)

        class Outputs:
            def submit_output(inner, context, task_id, **kwargs):
                self.calls["output_submit"] = (context, task_id, kwargs)
                return SimpleNamespace(
                    task_id=task_id, status=SimpleNamespace(value="submitted"),
                    version=2, content_digest="sha256:abc",
                    evidence_refs=kwargs["evidence_refs"],
                )

        class Handoffs:
            def create_handoff(inner, context, **kwargs):
                self.calls["handoff_create"] = (context, kwargs)
                return SimpleNamespace(
                    handoff_id=kwargs["handoff_id"], status=HandoffStatus.PROPOSED,
                    version=1, evidence_refs=kwargs["evidence_refs"],
                )

            def respond(inner, context, handoff_id, **kwargs):
                self.calls["handoff_respond"] = (context, handoff_id, kwargs)
                return SimpleNamespace(handoff_id=handoff_id, status=kwargs["decision"], version=kwargs["expected_version"] + 1)

            def escalate(inner, context, handoff_id, **kwargs):
                self.calls["handoff_escalate"] = (context, handoff_id, kwargs)
                return SimpleNamespace(handoff_id=handoff_id, status=HandoffStatus.ESCALATED, version=kwargs["expected_version"] + 1)

        class Queries:
            def read_task(inner, context, task_id, *, correlation_id):
                self.calls["read_task"] = (context, task_id, correlation_id)
                return SimpleNamespace(
                    task=TaskRecord(
                        task_id=task_id, scope=execution_context().task.scope,
                        title="Read task", created_by="EMP-OWNER",
                    ),
                    execution_contract=execution_context().envelope,
                )

            def read_handoff(inner, context, handoff_id, *, correlation_id):
                self.calls["read_handoff"] = (context, handoff_id, correlation_id)
                return SimpleNamespace(
                    handoff_id=handoff_id, source_task_id="TASK-A", target_task_id="TASK-B",
                    source_department_id="D02", target_department_id="D01",
                    target_service_id="OPS-SVC-001", recipient_owner_ref="EMP-005",
                    evidence_refs=("evidence://source",), acceptance_criteria=("Review",),
                    sla_due_at="2026-11-28T11:00:00+00:00", status=HandoffStatus.PROPOSED,
                    version=1, response_reason="",
                )

            def read_service_catalog(inner, context, scope, *, correlation_id, department_id):
                self.calls["service_catalog"] = (context, scope, correlation_id, department_id)
                return ((), ())

            def workload_report(inner, context, scope, *, correlation_id):
                self.calls["report"] = (context, scope, correlation_id)
                return SimpleNamespace(
                    generated_at="2026-11-28T10:00:00+00:00", total_tasks=3,
                    tasks_by_status={"in_progress": 2, "completed": 1},
                    overdue_tasks=("TASK-2",), open_handoffs=1, escalated_handoffs=0,
                )

        self.services = OperationsToolServices(
            catalog=self.catalog,
            task_creation=TaskCreation(),
            task_lifecycle=Lifecycle(),
            outputs=Outputs(),
            handoffs=Handoffs(),
            queries=Queries(),
            id_factory=lambda: "TASK-CHILD-001",
            clock=lambda: "2026-11-28T10:00:00+00:00",
        )

    def adapter(self, tool_id):
        manifest = self.catalog.get_tool(tool_id, "1.0.0")
        return OperationsToolAdapter(manifest, self.services)

    def invoke(self, tool_id, payload):
        return asyncio.run(self.adapter(tool_id).invoke(
            payload, scope=execution_context().task.scope,
            correlation_id="corr:adapter", idempotency_key="idem:adapter",
            execution_context=execution_context(),
        ))

    def test_builder_registers_only_approved_d01_manifests(self):
        adapters = build_operations_tool_adapters(self.catalog, self.services)
        self.assertEqual(len(adapters), 18)
        draft = build_operations_tool_adapters(
            DepartmentCapabilityCatalog(
                services=SERVICES, tasks=TASKS, prompts=PROMPTS,
                tools=TOOLS, evaluations=EVALUATIONS,
            ),
            self.services,
        )
        self.assertEqual(dict(draft), {})

    def test_task_creation_derives_scope_owner_and_contracts_from_approved_catalog(self):
        result = self.invoke("ops.task.create_draft", {
            "task_type": "intake_triage",
            "task_type_version": "1.0.0",
            "title": "Child task",
            "objective": "Triage a new request",
            "inputs": {"request": "Review supplier lead"},
            "priority": "normal",
        })
        context, task, envelope = self.created[0]
        self.assertEqual(result.payload["task_id"], "TASK-CHILD-001")
        self.assertEqual(task.scope, execution_context().task.scope)
        self.assertEqual(task.created_by, "EMP-OPS-AGENT")
        self.assertEqual(envelope.accountable_owner_ref, "EMP-005")
        self.assertEqual(envelope.allowed_tool_refs, TASKS[0].allowed_tool_refs)

    def test_lifecycle_adapter_uses_governed_transition_service(self):
        result = self.invoke("ops.task.assign", {
            "task_id": "TASK-CHILD",
            "expected_version": 2,
            "assignee_ref": "principal:agent-002",
            "reason": "Capacity and competency match",
        })
        _, task_id, kwargs = self.calls["lifecycle"]
        self.assertEqual(task_id, "TASK-CHILD")
        self.assertEqual(kwargs["target"], AssignmentStatus.ASSIGNED)
        self.assertEqual(result.payload["status"], "assigned")

    def test_handoff_adapter_delegates_verified_evidence_and_broker_idempotency(self):
        result = self.invoke("ops.handoff.propose", {
            "handoff_id": "HANDOFF-1",
            "source_task_id": "TASK-SOURCE",
            "target_task_id": "TASK-TARGET",
            "evidence_refs": ["evidence://verified/source"],
            "acceptance_criteria": ["Review assumptions"],
            "sla_due_at": "2026-11-28T11:00:00+00:00",
        })
        _, kwargs = self.calls["handoff_create"]
        self.assertEqual(kwargs["idempotency_key"], "idem:adapter")
        self.assertEqual(kwargs["evidence_refs"], ("evidence://verified/source",))
        self.assertEqual(result.evidence_refs, ("evidence://verified/source",))

    def test_output_submission_adapter_uses_evidence_service_and_current_task_binding(self):
        current = execution_context()
        result = asyncio.run(self.adapter("ops.task.submit_output").invoke(
            {
                "task_id": current.task.task_id,
                "expected_task_version": 4,
                "payload": {"triage": "complete"},
                "evidence_refs": ["evidence://verified/intake"],
            },
            scope=current.task.scope,
            correlation_id="corr:output",
            idempotency_key="idem:output",
            execution_context=current,
        ))
        _, task_id, kwargs = self.calls["output_submit"]
        self.assertEqual(task_id, current.task.task_id)
        self.assertEqual(kwargs["expected_task_version"], 4)
        self.assertEqual(kwargs["evidence_refs"], ("evidence://verified/intake",))
        self.assertEqual(result.payload["status"], "submitted")
        self.assertEqual(result.evidence_refs, ("evidence://verified/intake",))

    def test_output_submission_cannot_target_another_task(self):
        current = execution_context()
        with self.assertRaisesRegex(ValueError, "currently assigned task"):
            asyncio.run(self.adapter("ops.task.submit_output").invoke(
                {
                    "task_id": "TASK-OTHER",
                    "expected_task_version": 4,
                    "payload": {"triage": "complete"},
                    "evidence_refs": ["evidence://verified/intake"],
                },
                scope=current.task.scope,
                correlation_id="corr:output",
                idempotency_key="idem:output-other",
                execution_context=current,
            ))


    def test_read_only_operations_adapter_executes_through_group_tool_broker(self):
        import sqlite3
        from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
        from group_operating_systems.tools.broker import (
            GroupToolBroker,
            SQLiteGroupToolInvocationLedger,
        )

        class ContextVerifier:
            def verify(inner, context):
                return context

        class Authorizer:
            def __init__(inner):
                inner.calls = []

            def require_scope(inner, actor_id, permission, scope):
                inner.calls.append((actor_id, permission, scope))

        class Audit:
            def __init__(inner):
                inner.events = []

            async def record_witnessed_attempt(inner, **event):
                inner.events.append(event)

        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        authorizer = Authorizer()
        audit = Audit()
        adapters = build_operations_tool_adapters(self.catalog, self.services)
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(self.catalog),
            context_verifier=ContextVerifier(),
            authorizer=authorizer,
            contract_validator=OperationsToolContractValidator(tuple(self.catalog.tools.values())),
            adapters=adapters,
            invocation_ledger=SQLiteGroupToolInvocationLedger(connection),
            audit_sink=audit,
        )

        current = execution_context()
        result = asyncio.run(broker.invoke(
            current,
            "ops.service_catalog.read@1.0.0",
            {},
            idempotency_key="idem:broker-operations-read",
        ))

        self.assertEqual(result.tool_id, "ops.service_catalog.read")
        self.assertEqual(result.tool_version, "1.0.0")
        self.assertEqual(result.payload, {"services": [], "tasks": []})
        self.assertEqual(len(authorizer.calls), 1)
        self.assertEqual(authorizer.calls[0][0], "EMP-OPS-AGENT")
        self.assertEqual(authorizer.calls[0][2], current.task.scope)
        self.assertEqual([event["outcome"] for event in audit.events], ["started", "completed"])

        replay = asyncio.run(broker.invoke(
            current,
            "ops.service_catalog.read@1.0.0",
            {},
            idempotency_key="idem:broker-operations-read",
        ))
        self.assertEqual(replay, result)
        self.assertEqual(len(audit.events), 3)
        self.assertEqual(audit.events[-1]["outcome"], "idempotent_replay")

    def test_report_adapter_returns_workload_and_sla_metrics(self):
        result = self.invoke("ops.report.read", {})
        self.assertEqual(result.payload["total_tasks"], 3)
        self.assertEqual(result.payload["overdue_tasks"], ["TASK-2"])
        self.assertEqual(result.payload["open_handoffs"], 1)


    def test_draft_creation_runs_through_broker_and_replay_does_not_repeat_write(self):
        import sqlite3
        from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
        from group_operating_systems.tools.broker import (
            GroupToolBroker, SQLiteGroupToolInvocationLedger,
        )

        class ContextVerifier:
            def verify(inner, value): return value

        class Authorizer:
            def __init__(inner): inner.calls = []
            def require_scope(inner, actor, permission, scope):
                inner.calls.append((actor, permission, scope))

        class Audit:
            def __init__(inner): inner.events = []
            async def record_witnessed_attempt(inner, **event): inner.events.append(event)

        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        authorizer, audit = Authorizer(), Audit()
        adapters = build_operations_tool_adapters(self.catalog, self.services)
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(self.catalog),
            context_verifier=ContextVerifier(), authorizer=authorizer,
            contract_validator=OperationsToolContractValidator(tuple(self.catalog.tools.values())),
            adapters=adapters,
            invocation_ledger=SQLiteGroupToolInvocationLedger(connection),
            audit_sink=audit,
        )
        current = execution_context()
        payload = {
            "task_type": "intake_triage", "task_type_version": "1.0.0",
            "title": "Broker-created task", "objective": "Triage supplier inquiry",
            "inputs": {"request": "Review supplied buyer request"}, "priority": "normal",
        }
        first = asyncio.run(broker.invoke(
            current, "ops.task.create_draft@1.0.0", payload,
            idempotency_key="idem:broker-draft-create",
        ))
        replay = asyncio.run(broker.invoke(
            current, "ops.task.create_draft@1.0.0", payload,
            idempotency_key="idem:broker-draft-create",
        ))
        self.assertEqual(first, replay)
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.created[0][1].status, AssignmentStatus.DRAFT)
        self.assertIsNone(self.created[0][1].assignee_id)
        self.assertEqual(authorizer.calls[0][1], "group.task.create")
        self.assertEqual([x["outcome"] for x in audit.events],
                         ["started", "completed", "idempotent_replay"])

    def test_foundation_denial_prevents_d01_write_adapter_execution(self):
        import sqlite3
        from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
        from group_operating_systems.tools.broker import (
            GroupToolAccessDenied, GroupToolBroker, SQLiteGroupToolInvocationLedger,
        )

        class ContextVerifier:
            def verify(inner, value): return value

        class DenyAll:
            def require_scope(inner, actor, permission, scope):
                raise PermissionError("synthetic Foundation denial")

        class Audit:
            async def record_witnessed_attempt(inner, **event): pass

        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(self.catalog),
            context_verifier=ContextVerifier(), authorizer=DenyAll(),
            contract_validator=OperationsToolContractValidator(tuple(self.catalog.tools.values())),
            adapters=build_operations_tool_adapters(self.catalog, self.services),
            invocation_ledger=SQLiteGroupToolInvocationLedger(connection),
            audit_sink=Audit(),
        )
        with self.assertRaises(GroupToolAccessDenied):
            asyncio.run(broker.invoke(
                execution_context(), "ops.task.create_draft@1.0.0",
                {"task_type": "intake_triage", "task_type_version": "1.0.0",
                 "title": "Denied", "objective": "Must not create",
                 "inputs": {"request": "x"}, "priority": "normal"},
                idempotency_key="idem:denied-draft-create",
            ))
        self.assertEqual(self.created, [])
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM group_tool_invocations").fetchone()[0], 0)


    def test_every_task_lifecycle_adapter_dispatches_to_its_governed_transition(self):
        expected = {
            "ops.task.assign": AssignmentStatus.ASSIGNED,
            "ops.task.accept": AssignmentStatus.ACCEPTED,
            "ops.task.start": AssignmentStatus.IN_PROGRESS,
            "ops.task.submit_review": AssignmentStatus.PENDING_REVIEW,
            "ops.task.complete": AssignmentStatus.COMPLETED,
            "ops.task.block": AssignmentStatus.BLOCKED,
            "ops.task.cancel": AssignmentStatus.CANCELLED,
            "ops.task.request_approval": AssignmentStatus.PENDING_APPROVAL,
        }
        for tool_id, target in expected.items():
            with self.subTest(tool=tool_id):
                payload = {"task_id": "TASK-TRANSITION", "expected_version": 7}
                if tool_id == "ops.task.assign":
                    payload.update(assignee_ref="principal:worker", reason="Eligible assignee")
                elif tool_id == "ops.task.request_approval":
                    payload.update(approval_request_id="APPROVAL-001", reason="Owner review required")
                elif tool_id in {"ops.task.block", "ops.task.cancel"}:
                    payload["reason"] = "Controlled lifecycle transition"
                else:
                    payload["reason"] = "Lifecycle progression"
                result = self.invoke(tool_id, payload)
                _, task_id, kwargs = self.calls["lifecycle"]
                self.assertEqual(task_id, "TASK-TRANSITION")
                self.assertEqual(kwargs["target"], target)
                self.assertEqual(kwargs["expected_version"], 7)
                self.assertEqual(result.payload["status"], target.value)

    def test_handoff_decision_and_escalation_adapters_delegate_exact_transitions(self):
        accepted = self.invoke("ops.handoff.accept", {
            "handoff_id": "HANDOFF-ACCEPT", "expected_version": 3,
            "reason": "Receiving owner accepted",
        })
        _, handoff_id, kwargs = self.calls["handoff_respond"]
        self.assertEqual(handoff_id, "HANDOFF-ACCEPT")
        self.assertEqual(kwargs["decision"], HandoffStatus.ACCEPTED)
        self.assertEqual(accepted.payload["status"], HandoffStatus.ACCEPTED.value)

        rejected = self.invoke("ops.handoff.reject", {
            "handoff_id": "HANDOFF-REJECT", "expected_version": 4,
            "reason": "Evidence is insufficient",
        })
        _, handoff_id, kwargs = self.calls["handoff_respond"]
        self.assertEqual(handoff_id, "HANDOFF-REJECT")
        self.assertEqual(kwargs["decision"], HandoffStatus.REJECTED)
        self.assertEqual(kwargs["reason"], "Evidence is insufficient")
        self.assertEqual(rejected.payload["status"], HandoffStatus.REJECTED.value)

        escalated = self.invoke("ops.handoff.escalate", {
            "handoff_id": "HANDOFF-ESCALATE", "expected_version": 5,
            "reason": "SLA breach confirmed",
        })
        _, handoff_id, kwargs = self.calls["handoff_escalate"]
        self.assertEqual(handoff_id, "HANDOFF-ESCALATE")
        self.assertEqual(kwargs["expected_version"], 5)
        self.assertEqual(kwargs["reason"], "SLA breach confirmed")
        self.assertEqual(escalated.payload["status"], HandoffStatus.ESCALATED.value)

    def test_task_and_handoff_read_adapters_preserve_source_evidence(self):
        task_result = self.invoke("ops.task.read", {"task_id": "TASK-READ"})
        self.assertEqual(self.calls["read_task"][1], "TASK-READ")
        self.assertIn("task", task_result.payload)
        self.assertIn("execution_contract", task_result.payload)

        handoff_result = self.invoke("ops.handoff.read", {"handoff_id": "HANDOFF-READ"})
        self.assertEqual(self.calls["read_handoff"][1], "HANDOFF-READ")
        self.assertEqual(handoff_result.evidence_refs, ("evidence://source",))
        self.assertEqual(handoff_result.payload["handoff"]["handoff_id"], "HANDOFF-READ")


    def test_all_18_real_d01_adapters_execute_through_broker_and_validate_contracts(self):
        import sqlite3
        from group_foundation.access_control import AccessController
        from group_foundation.models import (
            Assignment, Business, Company, Employee, Group, IdentityStatus,
            JobRole, PermissionDefinition, PermissionStatus, PrincipalIdentity,
            RolePermissionGrant,
        )
        from group_foundation.repository import InMemoryRegistryRepository, PermissionGrant
        from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
        from group_operating_systems.tools.broker import (
            GroupToolAccessDenied, GroupToolBroker, SQLiteGroupToolInvocationLedger,
        )

        class ContextVerifier:
            def verify(inner, context):
                return context

        class Audit:
            def __init__(inner):
                inner.events = []

            async def record_witnessed_attempt(inner, **event):
                inner.events.append(event)

        foundation = InMemoryRegistryRepository()
        foundation.add_group(Group("GRP-1", "Group"))
        foundation.add_company(Company("CO-1", "GRP-1", "Company 1", "active"))
        foundation.add_company(Company("CO-2", "GRP-1", "Company 2", "active"))
        foundation.add_business(Business("BUS-1", "GRP-1", "CO-1", "Business 1", "active"))
        foundation.add_business(Business("BUS-2", "GRP-1", "CO-2", "Business 2", "active"))
        foundation.add_employee(Employee("EMP-OPS", "Operations Agent"))
        foundation.add_role(JobRole("ROLE-OPS", "Operations", None))
        foundation.add_identity(PrincipalIdentity(
            "ID-OPS", "EMP-OPS", "human", IdentityStatus.ACTIVE,
        ))
        scope = Scope("GRP-1", company_id="CO-1", business_id="BUS-1")
        foundation.add_assignment(Assignment(
            "ASN-OPS", "EMP-OPS", "ROLE-OPS", scope, AssignmentStatus.ACCEPTED,
        ))
        permissions = sorted({item.required_permission_ref for item in self.catalog.tools.values()})
        for permission in permissions:
            foundation.add_permission_definition(PermissionDefinition(
                permission, "D01 Broker integration test permission", False,
                PermissionStatus.ACTIVE, "OWNER",
            ))
            foundation.add_role_permission(RolePermissionGrant(
                "RPM-" + permission, "ROLE-OPS", permission,
                Scope("GRP-1", company_id="CO-1"), "OWNER", True,
            ))
            foundation.add_grant(PermissionGrant(
                "GRANT-" + permission, "EMP-OPS", permission, "BUS-1", "OWNER", True,
            ))
        authorizer = AccessController(foundation, owner_id="OWNER")

        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        audit = Audit()
        adapters = build_operations_tool_adapters(self.catalog, self.services)
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(self.catalog),
            context_verifier=ContextVerifier(),
            authorizer=authorizer,
            contract_validator=OperationsToolContractValidator(tuple(self.catalog.tools.values())),
            adapters=adapters,
            invocation_ledger=SQLiteGroupToolInvocationLedger(connection),
            audit_sink=audit,
        )
        payloads = {
            "ops.task.read": {"task_id": "TASK-PARENT"},
            "ops.task.create_draft": {
                "task_type": "intake_triage", "task_type_version": "1.0.0",
                "title": "Broker-created task", "objective": "Exercise actual adapter",
                "inputs": {"request": "Verify the D01 adapter path"}, "priority": "normal",
            },
            "ops.service_catalog.read": {},
            "ops.task.assign": {
                "task_id": "TASK-PARENT", "expected_version": 1,
                "assignee_ref": "principal:worker", "reason": "Verified capability match",
            },
            "ops.task.accept": {"task_id": "TASK-PARENT", "expected_version": 1},
            "ops.task.start": {"task_id": "TASK-PARENT", "expected_version": 1},
            "ops.task.submit_output": {
                "task_id": "TASK-PARENT", "expected_task_version": 1,
                "payload": {"result": "complete"}, "evidence_refs": ["evidence://d01/output"],
            },
            "ops.task.submit_review": {"task_id": "TASK-PARENT", "expected_version": 1},
            "ops.task.complete": {"task_id": "TASK-PARENT", "expected_version": 1},
            "ops.task.block": {
                "task_id": "TASK-PARENT", "expected_version": 1, "reason": "Controlled test",
            },
            "ops.task.cancel": {
                "task_id": "TASK-PARENT", "expected_version": 1, "reason": "Controlled test",
            },
            "ops.task.request_approval": {
                "task_id": "TASK-PARENT", "expected_version": 1,
                "approval_request_id": "APPROVAL-D01-001",
            },
            "ops.handoff.read": {"handoff_id": "HANDOFF-READ"},
            "ops.handoff.propose": {
                "handoff_id": "HANDOFF-PROPOSE", "source_task_id": "TASK-SOURCE",
                "target_task_id": "TASK-TARGET", "evidence_refs": ["evidence://handoff/source"],
                "acceptance_criteria": ["Verify receiving owner"], "sla_due_at": "2026-11-29T12:00:00+00:00",
            },
            "ops.handoff.accept": {
                "handoff_id": "HANDOFF-ACCEPT", "expected_version": 1,
                "reason": "Receiving owner accepted",
            },
            "ops.handoff.reject": {
                "handoff_id": "HANDOFF-REJECT", "expected_version": 1,
                "reason": "Evidence insufficient",
            },
            "ops.handoff.escalate": {
                "handoff_id": "HANDOFF-ESCALATE", "expected_version": 1,
                "reason": "SLA escalation required",
            },
            "ops.report.read": {},
        }
        self.assertEqual(set(payloads), {manifest.tool_id for manifest in self.catalog.tools.values()})
        current = execution_context()
        trusted = replace(
            current.trusted_context,
            principal=replace(current.trusted_context.principal, employee_id="EMP-OPS"),
        )
        task_record = replace(current.task, scope=scope, assignee_id="EMP-OPS")
        base_envelope = replace(current.envelope, scope=scope)
        contexts = {}
        for manifest in self.catalog.tools.values():
            tool_ref = f"{manifest.tool_id}@{manifest.version}"
            definition = next(task for task in TASKS if tool_ref in task.allowed_tool_refs)
            envelope = replace(
                base_envelope,
                task_type=definition.task_type,
                task_type_version=definition.version,
                accountable_owner_ref=definition.owner_ref,
                input_contract_ref=definition.input_contract_ref,
                required_competencies=definition.required_competencies,
                required_capabilities=definition.required_capabilities,
                required_permission_refs=definition.required_permission_refs,
                allowed_tool_refs=definition.allowed_tool_refs,
                workflow_ref=definition.workflow_ref,
                output_contract_ref=definition.output_contract_ref,
                acceptance_criteria=definition.acceptance_criteria,
                approval_policy_ref=definition.approval_policy_ref,
                reviewer_ref=definition.reviewer_ref,
            )
            context = GroupToolExecutionContext(trusted, task_record, envelope)
            contexts[manifest.tool_id] = context
            with self.subTest(tool=tool_ref):
                result = asyncio.run(broker.invoke(
                    context, tool_ref, payloads[manifest.tool_id],
                    idempotency_key=f"idem:actual-d01:{manifest.tool_id}",
                ))
                self.assertEqual(result.tool_id, manifest.tool_id)
                self.assertEqual(result.tool_version, manifest.version)
                self.assertEqual(result.output_contract_ref, manifest.output_contract_ref)
                self.assertIsInstance(result.payload, Mapping)

        allowed = [event for event in foundation.audit_events if event.outcome == "allowed"]
        self.assertEqual(len(allowed), 18)
        self.assertEqual({event.action for event in allowed}, set(permissions))
        self.assertEqual(len(audit.events), 36)
        self.assertEqual([event["outcome"] for event in audit.events].count("started"), 18)
        self.assertEqual([event["outcome"] for event in audit.events].count("completed"), 18)

        service_context = contexts["ops.service_catalog.read"]
        other_scope = Scope("GRP-1", company_id="CO-2", business_id="BUS-2")
        cross_company_context = GroupToolExecutionContext(
            trusted,
            replace(service_context.task, scope=other_scope),
            replace(service_context.envelope, scope=other_scope),
        )
        prior_catalog_call = self.calls["service_catalog"]
        with self.assertRaises(GroupToolAccessDenied):
            asyncio.run(broker.invoke(
                cross_company_context, "ops.service_catalog.read@1.0.0", {},
                idempotency_key="idem:actual-d01:cross-company-denied",
            ))
        self.assertEqual(self.calls["service_catalog"], prior_catalog_call)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM group_tool_invocations").fetchone()[0], 18)

        foundation.update_identity(PrincipalIdentity(
            "ID-OPS", "EMP-OPS", "human", IdentityStatus.SUSPENDED,
        ))
        with self.assertRaises(GroupToolAccessDenied):
            asyncio.run(broker.invoke(
                service_context, "ops.service_catalog.read@1.0.0", {},
                idempotency_key="idem:actual-d01:suspended-denied",
            ))
        self.assertEqual(self.calls["service_catalog"], prior_catalog_call)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM group_tool_invocations").fetchone()[0], 18)



    def test_group_tool_broker_revalidates_foundation_session_before_each_call(self):
        import sqlite3
        import time
        from group_foundation.application import FoundationApplication
        from group_foundation.trusted_identity import (
            ExternalIdentityBinding, VerifiedIdentityClaims, AuthenticationError,
        )
        from group_foundation.models import (
            AssignmentStatus, PermissionDefinition, PermissionStatus, RolePermissionGrant,
        )
        from group_foundation.repository import InMemoryRegistryRepository, PermissionGrant
        from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
        from group_operating_systems.tools.broker import (
            GroupToolAccessDenied, GroupToolBroker, SQLiteGroupToolInvocationLedger,
        )
        from group_operating_systems.tools.foundation_context import (
            FoundationAuditAppendWitnessAuthorizer, FoundationGroupToolContextVerifier,
            FoundationWitnessedGroupToolAuditSink,
        )
        from group_operating_systems.tools.audit import SQLiteGroupToolAuditSink
        from group_operating_systems.tools.audit_witness import (
            AuditAppendWitnessCoordinator, InMemoryAuditAppendWitnessStore,
        )

        class CredentialVerifier:
            def verify(inner, credential):
                if credential != "valid-credential":
                    raise ValueError("invalid test credential")
                now = int(time.time())
                return VerifiedIdentityClaims(
                    "https://issuer.example", "ops-subject", "group-tool-api",
                    now - 60, now + 3600, now - 30,
                )

        foundation = FoundationApplication(
            InMemoryRegistryRepository(),
            credential_verifier=CredentialVerifier(),
            expected_issuer="https://issuer.example",
            expected_audience="group-tool-api",
        )
        foundation.create_group("GRP-CTX", "Context Test Group")
        foundation.create_company("CO-CTX", "GRP-CTX", "Context Test Company", "active")
        foundation.create_business("BUS-CTX", "GRP-CTX", "CO-CTX", "Context Test Business", "active")
        foundation.create_employee("EMP-CTX", "Operations Agent")
        foundation.create_role("ROLE-CTX", "Operations")
        scope = Scope("GRP-CTX", company_id="CO-CTX", business_id="BUS-CTX")
        foundation.create_assignment(
            "ASN-CTX", "EMP-CTX", "ROLE-CTX", scope, AssignmentStatus.ACCEPTED,
        )
        foundation.create_identity(
            "PRINCIPAL-CTX", "EMP-CTX", principal_type="human", status="active",
        )
        foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "ops-subject", "PRINCIPAL-CTX", "EMP-CTX",
        ))
        permission = "group.service_catalog.read"
        foundation.repository.add_permission_definition(PermissionDefinition(
            permission, "Read the Operations service catalogue", False,
            PermissionStatus.ACTIVE, "OWNER",
        ))
        foundation.repository.add_role_permission(RolePermissionGrant(
            "RPM-CTX", "ROLE-CTX", permission,
            Scope("GRP-CTX", company_id="CO-CTX"), "OWNER", True,
        ))
        foundation.repository.add_grant(PermissionGrant(
            "GRANT-CTX", "EMP-CTX", permission, "BUS-CTX", "OWNER", True,
        ))
        audit_permission = "group.tool.audit.append"
        foundation.repository.add_permission_definition(PermissionDefinition(
            audit_permission, "Append Group Tool audit evidence", False,
            PermissionStatus.ACTIVE, "OWNER",
        ))
        foundation.repository.add_role_permission(RolePermissionGrant(
            "RPM-CTX-AUDIT", "ROLE-CTX", audit_permission,
            Scope("GRP-CTX", company_id="CO-CTX"), "OWNER", True,
        ))
        foundation.repository.add_grant(PermissionGrant(
            "GRANT-CTX-AUDIT", "EMP-CTX", audit_permission, "BUS-CTX", "OWNER", True,
        ))

        trusted = foundation.authenticate("valid-credential")
        verifier = FoundationGroupToolContextVerifier(foundation)
        refreshed = verifier.verify(trusted)
        self.assertEqual(refreshed.principal, trusted.principal)
        self.assertEqual(refreshed.session_id, trusted.session_id)
        self.assertEqual(refreshed.authentication_method, "secure_session_cookie")

        tampered = replace(
            trusted,
            principal=replace(trusted.principal, employee_id="EMP-FORGED"),
        )
        with self.assertRaises(AuthenticationError):
            verifier.verify(tampered)

        current = execution_context()
        task = replace(current.task, scope=scope, assignee_id="EMP-CTX")
        envelope = replace(current.envelope, scope=scope)
        context = GroupToolExecutionContext(trusted, task, envelope)
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        audit = SQLiteGroupToolAuditSink(connection)
        witness_authorizer = FoundationAuditAppendWitnessAuthorizer(
            foundation, permission_ref=audit_permission,
        )
        witness_coordinator = AuditAppendWitnessCoordinator(
            audit, InMemoryAuditAppendWitnessStore(), witness_authorizer,
        )
        witnessed_audit = FoundationWitnessedGroupToolAuditSink(
            audit, witness_coordinator, witness_authorizer,
        )
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(self.catalog),
            context_verifier=verifier,
            authorizer=foundation.access,
            contract_validator=OperationsToolContractValidator(tuple(self.catalog.tools.values())),
            adapters=build_operations_tool_adapters(self.catalog, self.services),
            invocation_ledger=SQLiteGroupToolInvocationLedger(connection),
            audit_sink=witnessed_audit,
        )
        result = asyncio.run(broker.invoke(
            context, "ops.service_catalog.read@1.0.0", {},
            idempotency_key="idem:foundation-session:allowed",
        ))
        self.assertEqual(result.tool_id, "ops.service_catalog.read")
        audit_rows = connection.execute(
            "SELECT principal_id, employee_id, task_id, tool_ref, outcome, payload_digest "
            "FROM group_tool_audit_events ORDER BY occurred_at, rowid"
        ).fetchall()
        self.assertEqual([row[4] for row in audit_rows], ["started", "completed"])
        self.assertTrue(all(len(row[5]) == 64 for row in audit_rows))
        self.assertTrue(all(row[0] == "PRINCIPAL-CTX" and row[1] == "EMP-CTX" for row in audit_rows))
        self.assertNotIn("payload", {
            row[1] for row in connection.execute("PRAGMA table_info(group_tool_audit_events)").fetchall()
        })
        prior_catalog_call = self.calls["service_catalog"]

        foundation.sessions.revoke(trusted.session_id, reason="test_session_revocation")
        with self.assertRaises(GroupToolAccessDenied):
            asyncio.run(broker.invoke(
                context, "ops.service_catalog.read@1.0.0", {},
                idempotency_key="idem:foundation-session:revoked",
            ))
        self.assertEqual(self.calls["service_catalog"], prior_catalog_call)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM group_tool_invocations").fetchone()[0], 1)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM group_tool_audit_events").fetchone()[0], 2)



if __name__ == "__main__":
    unittest.main()
