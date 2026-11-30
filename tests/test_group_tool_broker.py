import asyncio
import sqlite3
import unittest
from dataclasses import replace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
from group_operating_systems.catalog.models import CatalogStatus
from group_operating_systems.catalog.seeds.operations import (
    EVALUATIONS, PROMPTS, SERVICES, TASKS, TOOLS,
)
from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tools.broker import (
    GroupToolAccessDenied,
    GroupToolBrokerError,
    GroupToolBroker,
    GroupToolCallResult,
    GroupToolExecutionContext,
    GroupToolIdempotencyConflict,
    GroupToolReconciliationRequired,
    SQLiteGroupToolInvocationLedger,
)


def approved_catalog():
    return DepartmentCapabilityCatalog(
        services=tuple(replace(x, status=CatalogStatus.APPROVED) for x in SERVICES),
        tasks=tuple(replace(x, status=CatalogStatus.APPROVED) for x in TASKS),
        prompts=tuple(replace(x, status=CatalogStatus.APPROVED) for x in PROMPTS),
        tools=tuple(replace(x, status=CatalogStatus.APPROVED) for x in TOOLS),
        evaluations=tuple(replace(x, status=CatalogStatus.APPROVED) for x in EVALUATIONS),
    )


def trusted_context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal:ops-agent",
            employee_id="EMP-OPS-AGENT",
            issuer="https://identity.example",
            subject="ops-agent-subject",
        ),
        authenticated_at="2026-11-28T09:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-group-tool",
    )


def execution_context(tool_ref="ops.task.read@1.0.0", task_type="intake_triage"):
    task_definition = next(x for x in TASKS if x.task_type == task_type)
    scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
    envelope = TaskExecutionEnvelope(
        task_id="TASK-GROUP-TOOL",
        task_type=task_definition.task_type,
        task_type_version=task_definition.version,
        scope=scope,
        requester_ref="principal:ops-agent",
        accountable_owner_ref=task_definition.owner_ref,
        objective="Execute an approved Operations tool",
        priority="normal",
        input_contract_ref=task_definition.input_contract_ref,
        inputs={"request": "read task status"},
        required_competencies=task_definition.required_competencies,
        required_capabilities=task_definition.required_capabilities,
        required_permission_refs=task_definition.required_permission_refs,
        allowed_tool_refs=(tool_ref,),
        workflow_ref=task_definition.workflow_ref,
        output_contract_ref=task_definition.output_contract_ref,
        acceptance_criteria=task_definition.acceptance_criteria,
        reviewer_ref=task_definition.reviewer_ref,
        idempotency_key="idem:task-group-tool",
        correlation_id="corr:task-group-tool",
        created_at="2026-11-28T09:00:00+00:00",
        updated_at="2026-11-28T09:00:00+00:00",
    )
    task = TaskRecord(
        task_id=envelope.task_id,
        scope=scope,
        title="Execute Operations tool",
        created_by="EMP-OWNER",
        assignee_id="EMP-OPS-AGENT",
        status=AssignmentStatus.IN_PROGRESS,
        created_at=envelope.created_at,
        updated_at=envelope.updated_at,
    )
    return GroupToolExecutionContext(trusted_context(), task, envelope)


class ContextVerifier:
    def __init__(self, denied=False):
        self.denied = denied
        self.calls = 0

    def verify(self, context):
        self.calls += 1
        if self.denied:
            raise PermissionError("revoked")
        return context


class Authorizer:
    def __init__(self, denied=False):
        self.denied = denied
        self.calls = []

    def require_scope(self, actor_id, permission, scope):
        self.calls.append((actor_id, permission, scope))
        if self.denied:
            raise PermissionError("denied")


class Validator:
    def __init__(self, invalid_ref=None):
        self.invalid_ref = invalid_ref
        self.calls = []

    def validate(self, contract_ref, payload):
        self.calls.append((contract_ref, dict(payload)))
        if contract_ref == self.invalid_ref:
            raise ValueError("invalid contract")


class Audit:
    def __init__(self, fail_on=None):
        self.fail_on = fail_on
        self.events = []

    async def record_witnessed_attempt(self, **event):
        if event["outcome"] == self.fail_on:
            raise RuntimeError("audit unavailable")
        self.events.append(event)


class Adapter:
    def __init__(self, tool_id, version="1.0.0", output_contract="OPS.Tool.ops.task.read.Output@1.0.0", error=None):
        self.tool_id = tool_id
        self.version = version
        self.output_contract = output_contract
        self.error = error
        self.calls = []

    async def invoke(self, payload, *, scope, correlation_id, idempotency_key, execution_context):
        self.calls.append((dict(payload), scope, correlation_id, idempotency_key, execution_context))
        if self.error:
            raise self.error
        return GroupToolCallResult(
            tool_id=self.tool_id,
            tool_version=self.version,
            output_contract_ref=self.output_contract,
            payload={"status": "ok"},
            evidence_refs=("evidence://ops/read",),
        )


class ApprovalVerifier:
    async def verify(self, approval_ref, **kwargs):
        return approval_ref == "approval:valid"


class GroupToolBrokerTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.ledger = SQLiteGroupToolInvocationLedger(self.connection)
        self.context = execution_context()
        self.read_adapter = Adapter("ops.task.read")
        self.validator = Validator()
        self.authorizer = Authorizer()
        self.audit = Audit()
        self.broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(approved_catalog()),
            context_verifier=ContextVerifier(),
            authorizer=self.authorizer,
            contract_validator=self.validator,
            adapters={"ops.task.read@1.0.0": self.read_adapter},
            invocation_ledger=self.ledger,
            audit_sink=self.audit,
        )

    def tearDown(self):
        self.connection.close()

    def invoke(self, broker=None, context=None, payload=None, key="idem:call-1", tool="ops.task.read@1.0.0"):
        return asyncio.run((broker or self.broker).invoke(
            context or self.context, tool, payload or {"task_id": "TASK-123"},
            idempotency_key=key,
        ))

    def test_legacy_audit_sink_is_rejected_at_broker_construction(self):
        class LegacyAudit:
            async def record_attempt(self, **event):
                return None

        with self.assertRaisesRegex(TypeError, "witnessed audit sink"):
            GroupToolBroker(
                package_binder=TaskEnvelopeCatalogBinder(approved_catalog()),
                context_verifier=ContextVerifier(),
                authorizer=self.authorizer,
                contract_validator=self.validator,
                adapters={"ops.task.read@1.0.0": self.read_adapter},
                invocation_ledger=self.ledger,
                audit_sink=LegacyAudit(),
            )

    def test_invokes_exact_approved_tool_after_identity_scope_and_contract_checks(self):
        result = self.invoke()
        self.assertEqual(result.payload["status"], "ok")
        self.assertEqual(len(self.read_adapter.calls), 1)
        self.assertEqual(self.authorizer.calls[0][1], "group.task.read")
        self.assertEqual(len(self.validator.calls), 2)
        self.assertEqual([x["outcome"] for x in self.audit.events], ["started", "completed"])

    def test_idempotent_replay_returns_cached_result_without_second_adapter_call(self):
        first = self.invoke()
        second = self.invoke()
        self.assertEqual(first, second)
        self.assertEqual(len(self.read_adapter.calls), 1)
        self.assertEqual(self.audit.events[-1]["outcome"], "idempotent_replay")

    def test_reusing_key_with_different_payload_is_rejected(self):
        self.invoke()
        with self.assertRaises(GroupToolIdempotencyConflict):
            self.invoke(payload={"task_id": "DIFFERENT"})
        self.assertEqual(len(self.read_adapter.calls), 1)

    def test_unapproved_or_unlisted_tool_is_denied_before_adapter(self):
        with self.assertRaises(GroupToolAccessDenied):
            self.invoke(tool="ops.task.assign@1.0.0")
        self.assertEqual(self.read_adapter.calls, [])

    def test_revoked_identity_and_foundation_denial_fail_closed(self):
        revoked = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(approved_catalog()),
            context_verifier=ContextVerifier(denied=True),
            authorizer=self.authorizer,
            contract_validator=self.validator,
            adapters={"ops.task.read@1.0.0": self.read_adapter},
            invocation_ledger=self.ledger,
            audit_sink=self.audit,
        )
        with self.assertRaises(GroupToolAccessDenied):
            self.invoke(broker=revoked, key="idem:revoked")
        denied = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(approved_catalog()),
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(denied=True),
            contract_validator=self.validator,
            adapters={"ops.task.read@1.0.0": self.read_adapter},
            invocation_ledger=self.ledger,
            audit_sink=self.audit,
        )
        with self.assertRaises(GroupToolAccessDenied):
            self.invoke(broker=denied, key="idem:denied")
        self.assertEqual(self.read_adapter.calls, [])

    def test_caller_must_be_the_current_assignee_and_task_must_be_in_progress(self):
        from dataclasses import replace
        wrong = replace(self.context, task=replace(self.context.task, assignee_id="EMP-OTHER"))
        with self.assertRaises(GroupToolAccessDenied):
            self.invoke(context=wrong, key="idem:wrong-assignee")
        draft = replace(self.context, task=replace(self.context.task, status=AssignmentStatus.DRAFT))
        with self.assertRaises(GroupToolAccessDenied):
            self.invoke(context=draft, key="idem:draft")
        self.assertEqual(self.read_adapter.calls, [])

    def test_failed_internal_write_is_marked_unknown_and_never_blindly_replayed(self):
        write_context = execution_context("ops.task.create_draft@1.0.0")
        failing = Adapter(
            "ops.task.create_draft",
            output_contract="OPS.Tool.ops.task.create_draft.Output@1.0.0",
            error=RuntimeError("adapter timeout"),
        )
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(approved_catalog()),
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(),
            contract_validator=Validator(),
            adapters={"ops.task.create_draft@1.0.0": failing},
            invocation_ledger=self.ledger,
            audit_sink=self.audit,
        )
        with self.assertRaisesRegex(RuntimeError, "timeout"):
            self.invoke(broker=broker, context=write_context, key="idem:write-timeout", tool="ops.task.create_draft@1.0.0")
        with self.assertRaises(GroupToolReconciliationRequired):
            self.invoke(broker=broker, context=write_context, key="idem:write-timeout", tool="ops.task.create_draft@1.0.0")
        self.assertEqual(len(failing.calls), 1)

    def test_audit_failure_before_adapter_releases_unstarted_claim(self):
        audit = Audit(fail_on="started")
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(approved_catalog()),
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(),
            contract_validator=Validator(),
            adapters={"ops.task.read@1.0.0": self.read_adapter},
            invocation_ledger=self.ledger,
            audit_sink=audit,
        )
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.invoke(broker=broker, key="idem:audit-failure")
        self.assertEqual(self.read_adapter.calls, [])
        audit.fail_on = None
        result = self.invoke(broker=broker, key="idem:audit-failure")
        self.assertEqual(result.payload["status"], "ok")


    def test_invalid_write_result_contract_requires_reconciliation_and_blocks_replay(self):
        write_context = execution_context("ops.task.create_draft@1.0.0")
        invalid = Adapter(
            "ops.task.create_draft",
            output_contract="OPS.Tool.ops.task.read.Output@1.0.0",
        )
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(approved_catalog()),
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(),
            contract_validator=Validator(),
            adapters={"ops.task.create_draft@1.0.0": invalid},
            invocation_ledger=self.ledger,
            audit_sink=self.audit,
        )
        payload = {
            "task_type": "intake_triage", "task_type_version": "1.0.0",
            "title": "Synthetic draft", "objective": "Test output contract binding",
            "inputs": {"request": "test"}, "priority": "normal",
        }
        with self.assertRaisesRegex(GroupToolBrokerError, "output contract"):
            self.invoke(
                broker=broker, context=write_context, payload=payload,
                key="idem:invalid-write-output",
                tool="ops.task.create_draft@1.0.0",
            )
        with self.assertRaises(GroupToolReconciliationRequired):
            self.invoke(
                broker=broker, context=write_context, payload=payload,
                key="idem:invalid-write-output",
                tool="ops.task.create_draft@1.0.0",
            )
        self.assertEqual(len(invalid.calls), 1)
        self.assertEqual(self.audit.events[-1]["outcome"], "outcome_unknown")


    def test_every_d01_manifest_is_executable_only_through_its_exact_task_allowlist(self):
        catalog = approved_catalog()
        task_by_tool = {
            tool_ref: task.task_type
            for task in TASKS
            for tool_ref in task.allowed_tool_refs
        }
        adapters = {
            f"{manifest.tool_id}@{manifest.version}": Adapter(
                manifest.tool_id,
                version=manifest.version,
                output_contract=manifest.output_contract_ref,
            )
            for manifest in catalog.tools.values()
        }
        broker = GroupToolBroker(
            package_binder=TaskEnvelopeCatalogBinder(catalog),
            context_verifier=ContextVerifier(),
            authorizer=self.authorizer,
            contract_validator=self.validator,
            adapters=adapters,
            invocation_ledger=self.ledger,
            audit_sink=self.audit,
        )
        self.assertEqual(len(adapters), 18)
        for manifest in catalog.tools.values():
            tool_ref = f"{manifest.tool_id}@{manifest.version}"
            with self.subTest(tool=tool_ref):
                task_type = task_by_tool[tool_ref]
                current = execution_context(tool_ref, task_type)
                result = self.invoke(
                    broker=broker,
                    context=current,
                    payload={},
                    key="idem:manifest:" + manifest.tool_id,
                    tool=tool_ref,
                )
                self.assertEqual(result.tool_id, manifest.tool_id)
                self.assertEqual(result.tool_version, manifest.version)
                self.assertEqual(result.output_contract_ref, manifest.output_contract_ref)
                self.assertEqual(result.payload["status"], "ok")
        self.assertEqual(len(self.authorizer.calls), 18)
        self.assertEqual(len(self.audit.events), 36)


if __name__ == "__main__":
    unittest.main()
