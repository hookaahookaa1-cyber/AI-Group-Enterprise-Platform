import asyncio
from dataclasses import replace
import hashlib
import json
import sqlite3
from types import SimpleNamespace
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from group_foundation.secrets import SecretMaterial, SecretReference
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.invocation_ledger import (
    SQLiteTIAToolInvocationLedger, ToolIdempotencyConflict, ToolReconciliationRequired,
    UnknownTransitionResult,
)
from tia.agents.tool_broker import (
    ToolAccessDenied,
    ToolBroker,
    ToolBrokerError,
    ToolAdapterNotStarted,
    ToolCallResult,
    ToolEffect,
    ToolRegistry,
    ToolSpec,
    ToolLeaseFenceRejected,
)


class FakeToolAdapter:
    def __init__(self, result_contract, *, wrong_contract=False, fail=False):
        self.result_contract = result_contract
        self.wrong_contract = wrong_contract
        self.fail = fail
        self.calls = []

    async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
        self.calls.append((dict(payload), scope, correlation_id, idempotency_key))
        if self.fail:
            raise TimeoutError("provider response timed out")
        return ToolCallResult(
            tool_id="tool-under-test",
            output_contract="WrongContract" if self.wrong_contract else self.result_contract,
            payload={"ok": True},
            evidence_ids=("EVID-1",),
        )



class FakeDestinationFencedAdapter(FakeToolAdapter):
    supports_atomic_idempotency = True
    supports_monotonic_fencing = True

    def __init__(self, result_contract, *, current_generation):
        super().__init__(result_contract)
        self.current_generation = current_generation
        self.fence_calls = []

    async def invoke_fenced(
        self, payload, *, scope, correlation_id, idempotency_key,
        actor_id, task_id, worker_id, attempt_id, fencing_generation,
    ):
        self.fence_calls.append((worker_id, attempt_id, fencing_generation))
        if fencing_generation != self.current_generation:
            raise ToolLeaseFenceRejected("destination rejected a stale generation before effect commit")
        return await self.invoke(
            payload, scope=scope, correlation_id=correlation_id,
            idempotency_key=idempotency_key, actor_id=actor_id, task_id=task_id,
        )


class FakeSecretGateway:
    def __init__(self, material):
        self.material = material
        self.calls = []

    async def retrieve_for_adapter(self, context, alias):
        self.calls.append((context.task.task_id, alias, context.task.scope.business_id))
        return self.material


class FakeSecretAwareAdapter:
    def __init__(self, *, leak=False):
        self.calls = []
        self.leak = leak

    async def invoke_with_secret(self, payload, *, secret, scope, correlation_id, idempotency_key, actor_id, task_id):
        self.calls.append((dict(payload), secret.value, scope, correlation_id, idempotency_key))
        return ToolCallResult(
            tool_id="secret-tool",
            output_contract="ProviderResult",
            payload={"token": secret.value.decode()} if self.leak else {"sent": True},
        )

class SequenceLeaseValidator:
    def __init__(self, outcomes, *, db=None):
        self.outcomes = list(outcomes)
        self.calls = []
        self.db = db

    def is_lease_current(self, task_id, fencing_generation, *, now=None):
        self.calls.append((task_id, fencing_generation))
        return self.outcomes.pop(0) if self.outcomes else False

    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation, *, now=None):
        self.calls.append((task_id, worker_id, attempt_id, fencing_generation))
        return self.outcomes.pop(0) if self.outcomes else False


class FakeCapabilityAuthorizer:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    async def authorize_tool(self, context, capability):
        self.calls.append((context.task.task_id, capability))
        if not self.accepted:
            raise PermissionError("Foundation grant was revoked")


class FakeApprover:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    async def verify(self, approval_ref, *, task_id, action, scope, payload_digest):
        self.calls.append((approval_ref, task_id, action, scope, payload_digest))
        return self.accepted


class FakeAudit:
    def __init__(self, *, fail_outcome=None, fail_before_append=False):
        self.events = []
        self.fail_outcome = fail_outcome
        self.fail_before_append = fail_before_append

    async def record_attempt(self, **event):
        if event["outcome"] == self.fail_outcome and self.fail_before_append:
            raise RuntimeError("audit store unavailable")
        self.events.append(event)
        if event["outcome"] == self.fail_outcome:
            raise RuntimeError("audit store unavailable")


def build_broker(*args, **kwargs):
    kwargs.setdefault("invocation_ledger", SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:")))
    kwargs.setdefault("audit_sink", FakeAudit())
    return ToolBroker(*args, **kwargs)


class ToolBrokerTests(unittest.TestCase):
    def _context(self, role_id, input_contract, output_contract, capability):
        now = datetime.now(timezone.utc)
        role = TIA_ROLE_CATALOG.get_role(role_id)
        task = AgentTaskEnvelope(
            task_id="TASK-TOOL-1", role_id=role_id,
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            correlation_id="corr-tool-1", request_id="REQ-1",
            input_contract=input_contract, input_payload={"request": "REQ-1"},
            expected_output_contract=output_contract,
            idempotency_key="task-idempotency-1", created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(minutes=2), requested_capabilities=(capability,),
        )
        return AgentExecutionContext(task, role, frozenset({capability}))


    def test_secret_is_retrieved_by_registered_alias_and_passed_only_to_trusted_adapter(self):
        context = self._context("tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "secret.read")
        spec = ToolSpec("secret-tool", "secret.read", "ApprovedTradeRequest", "ProviderResult", secret_alias="mail-provider")
        reference = SecretReference("mail/token", "business:BUSINESS-TIA")
        material = SecretMaterial(reference, "v1", b"super-secret-sentinel", "2026-11-28T00:00:00Z")
        gateway = FakeSecretGateway(material)
        adapter = FakeSecretAwareAdapter()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), secret_gateway=gateway,
        )
        result = asyncio.run(broker.invoke(
            context, spec.tool_id, {"operation": "send"}, idempotency_key="secret-call-1",
        ))
        self.assertEqual(result.payload["sent"], True)
        self.assertEqual(gateway.calls, [(context.task.task_id, "mail-provider", "BUSINESS-TIA")])
        self.assertEqual(adapter.calls[0][1], b"super-secret-sentinel")
        self.assertNotIn("super-secret-sentinel", repr(result))

    def test_secret_aware_adapter_cannot_return_secret_material(self):
        context = self._context("tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "secret.read")
        spec = ToolSpec("secret-tool", "secret.read", "ApprovedTradeRequest", "ProviderResult", secret_alias="mail-provider")
        reference = SecretReference("mail/token", "business:BUSINESS-TIA")
        material = SecretMaterial(reference, "v1", b"super-secret-sentinel", "2026-11-28T00:00:00Z")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: FakeSecretAwareAdapter(leak=True)},
            capability_authorizer=FakeCapabilityAuthorizer(), secret_gateway=FakeSecretGateway(material),
        )
        with self.assertRaisesRegex(ToolBrokerError, "contained secret material"):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="secret-call-2"))

    def test_secret_aware_tool_requires_gateway_and_dedicated_adapter(self):
        spec = ToolSpec("secret-tool", "secret.read", "ApprovedTradeRequest", "ProviderResult", secret_alias="mail-provider")
        registry = ToolRegistry((spec,))
        with self.assertRaisesRegex(ValueError, "Foundation-gated secret gateway"):
            build_broker(registry, {"secret-tool": FakeSecretAwareAdapter()}, capability_authorizer=FakeCapabilityAuthorizer())
        with self.assertRaisesRegex(ValueError, "dedicated trusted adapter"):
            build_broker(registry, {"secret-tool": FakeToolAdapter("ProviderResult")}, capability_authorizer=FakeCapabilityAuthorizer(), secret_gateway=FakeSecretGateway(None))

    def test_secret_alias_cannot_be_declared_on_unrelated_capability(self):
        with self.assertRaisesRegex(ValueError, "secret.read"):
            ToolSpec("bad-secret-tool", "approved_source.search", "DiscoveryProfile", "Result", secret_alias="mail-provider")

    def test_read_only_tool_requires_task_capability_and_receives_exact_scope(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer())
        result = asyncio.run(broker.invoke(context, spec.tool_id, {"query": "fish oil"}, idempotency_key="call-1"))
        self.assertEqual(result.output_contract, "SourcedCandidateSet")
        payload, scope, correlation, idem = adapter.calls[0]
        self.assertEqual(scope, context.task.scope)
        self.assertEqual(correlation, context.task.correlation_id)
        self.assertEqual(idem, "call-1")
        self.assertEqual(payload["query"], "fish oil")

    def test_policy_bound_tool_audit_uses_worker_and_attempt_identity(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(context.task, execution_policy=policy)
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, True, True], db=ledger.connection)
        context = replace(
            context, task=task, worker_id="EMP-PRIMARY", attempt_id="attempt-123",
            fencing_generation=1, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="worker-audit-1"))
        self.assertEqual(audit.events[0]["actor_id"], "EMP-PRIMARY")
        self.assertEqual(audit.events[0]["attempt_id"], "attempt-123")


    def test_policy_bound_tool_accepts_approved_alternate_worker(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, True, True], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-ALTERNATE", attempt_id="alternate-attempt-1",
            fencing_generation=1, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        result = asyncio.run(broker.invoke(
            context, spec.tool_id, {}, idempotency_key="approved-alternate-tool-call",
        ))
        self.assertEqual(result.output_contract, "SourcedCandidateSet")
        self.assertEqual(audit.events[0]["actor_id"], "EMP-ALTERNATE")
        self.assertEqual(audit.events[0]["attempt_id"], "alternate-attempt-1")
        self.assertEqual(len(adapter.calls), 1)

    def test_policy_bound_tool_entry_rejects_wrong_attempt_before_adapter(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([False], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="wrong-attempt",
            fencing_generation=1, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger,
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {}, idempotency_key="wrong-attempt-fence",
            ))
        self.assertEqual(adapter.calls, [])

    def test_policy_bound_tool_entry_fails_closed_when_lease_changes_before_atomic_invocation_claim(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, False], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-stale",
            fencing_generation=4, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="fenced-stale-1"))
        self.assertEqual(adapter.calls, [])
        self.assertEqual([event["outcome"] for event in audit.events], ["not_executed_stale_lease"])
        self.assertIsNone(ledger.connection.execute(
            "SELECT 1 FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone())


    def test_policy_bound_tool_entry_rechecks_lease_after_atomic_claim_before_adapter(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, True, False], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-final-stale",
            fencing_generation=5, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="fenced-final-stale"))
        self.assertEqual(adapter.calls, [])
        row = ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()
        self.assertEqual(row[0], "not_executed_before_provider")
        self.assertEqual(
            [event["outcome"] for event in audit.events],
            ["started", "not_executed_stale_lease"],
        )

    def test_post_claim_stale_lease_audit_failure_preserves_nonreplayable_denial(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, True, False], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-post-claim-stale-audit-failure",
            fencing_generation=14, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        audit = FakeAudit(fail_outcome="not_executed_stale_lease", fail_before_append=True)
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )

        with self.assertRaisesRegex(
            ToolBrokerError, "Stale task lease prevented adapter entry, but terminal audit delivery is pending",
        ):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {"query": "sentinel"},
                idempotency_key="post-claim-stale-lease-audit-failure",
            ))

        self.assertEqual(adapter.calls, [])
        self.assertEqual([event["outcome"] for event in audit.events], ["started"])
        row = ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()
        self.assertEqual(row[0], "not_executed_before_provider")

    def test_policy_bound_tool_entry_requires_shared_task_and_invocation_connection(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        other_db = sqlite3.connect(":memory:")
        validator = SequenceLeaseValidator([True], db=other_db)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-123",
            fencing_generation=1, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        try:
            with self.assertRaises(ToolLeaseFenceRejected):
                asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="fenced-split-db"))
            self.assertEqual(adapter.calls, [])
            self.assertEqual([event["outcome"] for event in audit.events], ["not_executed_stale_lease"])
        finally:
            other_db.close()



    def test_task_read_only_effect_class_cannot_invoke_internal_write_even_with_fenced_adapter(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-readonly",
            fencing_generation=13, lease_validator=validator,
        )
        spec = ToolSpec(
            "tool-under-test", "candidate.create", "DiscoveryProfile",
            "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE,
        )
        adapter, audit = FakeDestinationFencedAdapter("SourcedCandidateSet", current_generation=13), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        with self.assertRaisesRegex(ToolAccessDenied, "exceeds the immutable"):
            asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="policy-ceiling"))
        self.assertEqual(adapter.calls, [])
        self.assertEqual(audit.events, [])
        self.assertIsNone(ledger.connection.execute(
            "SELECT 1 FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone())

    def test_policy_bound_internal_write_requires_destination_atomic_idempotency_and_fencing(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.IDEMPOTENT_WRITE,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, True, True], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-write",
            fencing_generation=8, lease_validator=validator,
        )
        spec = ToolSpec(
            "tool-under-test", "candidate.create", "DiscoveryProfile",
            "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE,
        )
        adapter, audit = FakeDestinationFencedAdapter("SourcedCandidateSet", current_generation=8), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="fenced-write-1"))
        self.assertEqual(adapter.fence_calls, [("EMP-PRIMARY", "attempt-write", 8)])
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual([event["outcome"] for event in audit.events], ["started", "completed"])

    def test_policy_bound_effectful_adapter_without_destination_fence_is_denied_before_ledger_claim(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.IDEMPOTENT_WRITE,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-no-destination-fence",
            fencing_generation=9, lease_validator=validator,
        )
        spec = ToolSpec(
            "tool-under-test", "candidate.create", "DiscoveryProfile",
            "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE,
        )
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="unfenced-write"))
        self.assertEqual(adapter.calls, [])
        self.assertEqual([event["outcome"] for event in audit.events], ["not_executed_destination_fence_unavailable"])
        self.assertIsNone(ledger.connection.execute(
            "SELECT 1 FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone())

    def test_destination_fence_denial_audit_failure_keeps_adapter_unentered(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.IDEMPOTENT_WRITE,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-denial-audit-failure",
            fencing_generation=11, lease_validator=validator,
        )
        spec = ToolSpec(
            "tool-under-test", "candidate.create", "DiscoveryProfile",
            "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE,
        )
        adapter = FakeToolAdapter("SourcedCandidateSet")
        audit = FakeAudit(
            fail_outcome="not_executed_destination_fence_unavailable",
            fail_before_append=True,
        )
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )

        with self.assertRaisesRegex(
            ToolBrokerError, "Destination fence is unavailable and its denial audit failed",
        ):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {"candidate": "sentinel"},
                idempotency_key="unfenced-write-audit-failure",
            ))

        self.assertEqual(adapter.calls, [])
        self.assertEqual(audit.events, [])
        self.assertIsNone(ledger.connection.execute(
            "SELECT 1 FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone())

    def test_stale_lease_denial_audit_failure_keeps_adapter_unentered(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, False], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-stale-denial-audit-failure",
            fencing_generation=12, lease_validator=validator,
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        audit = FakeAudit(
            fail_outcome="not_executed_stale_lease",
            fail_before_append=True,
        )
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )

        with self.assertRaisesRegex(
            ToolBrokerError, "Task lease fence rejected invocation entry but its denial audit failed",
        ):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {"query": "sentinel"},
                idempotency_key="stale-lease-audit-failure",
            ))

        self.assertEqual(adapter.calls, [])
        self.assertEqual(audit.events, [])
        self.assertIsNone(ledger.connection.execute(
            "SELECT 1 FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone())

    def test_missing_atomic_lease_claim_denial_audit_failure_keeps_adapter_unentered(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        inner_ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True], db=inner_ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-no-atomic-claim",
            fencing_generation=13, lease_validator=validator,
        )

        class ClaimOnlyLedger:
            def __init__(self, inner):
                self.inner = inner
                self.connection = inner.connection

            def claim(self, **kwargs):
                return self.inner.claim(**kwargs)

        ledger = ClaimOnlyLedger(inner_ledger)
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        audit = FakeAudit(
            fail_outcome="not_executed_fence_unavailable",
            fail_before_append=True,
        )
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )

        with self.assertRaisesRegex(
            ToolBrokerError, "lacks an atomic lease-claim ledger and its denial audit failed",
        ):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {"query": "sentinel"},
                idempotency_key="missing-atomic-claim-audit-failure",
            ))

        self.assertEqual(adapter.calls, [])
        self.assertEqual(audit.events, [])
        self.assertIsNone(inner_ledger.connection.execute(
            "SELECT 1 FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone())

    def test_human_approval_does_not_replace_destination_fencing_for_governed_external_effect(self):
        context = self._context("tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "message.send.after_approval")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.EXTERNAL_NON_IDEMPOTENT,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-outbound",
            fencing_generation=10, lease_validator=validator,
        )
        spec = ToolSpec(
            "tool-under-test", "message.send.after_approval", "RFQDraft",
            "DispatchReceipt", ToolEffect.EXTERNAL_SIDE_EFFECT, True,
        )
        adapter, approver, audit = FakeToolAdapter("DispatchReceipt"), FakeApprover(), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            approval_verifier=approver, audit_sink=audit, invocation_ledger=ledger,
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {"recipient": "verified@example.test", "body": "approved text"},
                idempotency_key="unfenced-dispatch", approval_ref="owner-approval-1",
            ))
        self.assertEqual(len(approver.calls), 1)
        self.assertEqual(adapter.calls, [])
        self.assertEqual([event["outcome"] for event in audit.events], ["not_executed_destination_fence_unavailable"])

    def test_destination_adapter_rejects_stale_generation_before_effect_commit(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.IDEMPOTENT_WRITE,
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        validator = SequenceLeaseValidator([True, True, True], db=ledger.connection)
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-stale-destination",
            fencing_generation=11, lease_validator=validator,
        )
        spec = ToolSpec(
            "tool-under-test", "candidate.create", "DiscoveryProfile",
            "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE,
        )
        adapter, audit = FakeDestinationFencedAdapter("SourcedCandidateSet", current_generation=12), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="stale-destination-write"))
        self.assertEqual(adapter.calls, [])
        row = ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()
        self.assertEqual(row[0], "not_executed_before_provider")
        self.assertEqual(
            [event["outcome"] for event in audit.events],
            ["started", "not_executed_stale_lease"],
        )

    def test_policy_bound_tool_call_rejects_non_primary_worker(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-ALTERNATE", attempt_id="attempt-alternate",
            fencing_generation=1, lease_validator=SequenceLeaseValidator([True]),
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="worker-alternate"))
        self.assertEqual(adapter.calls, [])

    def test_policy_bound_tool_call_without_monotonic_fence_is_rejected(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(context.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        context = replace(
            context, task=replace(context.task, execution_policy=policy),
            worker_id="EMP-PRIMARY", attempt_id="attempt-no-fence",
        )
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="worker-no-fence"))
        self.assertEqual(adapter.calls, [])

    def test_stale_fencing_generation_blocks_adapter_entry_and_is_audited(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        validator = SequenceLeaseValidator([True, False])
        context = replace(context, fencing_generation=7, lease_validator=validator)
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="fenced-call-1"))
        self.assertEqual(adapter.calls, [])
        self.assertEqual(
            [event["outcome"] for event in audit.events],
            ["started", "not_executed_stale_lease"],
        )
        self.assertEqual(
            validator.calls,
            [(context.task.task_id, 7), (context.task.task_id, 7)],
        )

    def test_fenced_context_without_validator_fails_before_adapter(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        context = replace(context, fencing_generation=3)
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="fenced-call-2"))
        self.assertEqual(adapter.calls, [])

    def test_ungranted_tool_capability_is_denied_before_adapter_call(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "candidate.create", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer())
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="call-1"))
        self.assertEqual(adapter.calls, [])

    def test_every_tool_requires_an_audit_sink_before_adapter_call(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        with self.assertRaisesRegex(ValueError, "audit sink"):
            ToolBroker(
                ToolRegistry((spec,)), {spec.tool_id: adapter},
                capability_authorizer=FakeCapabilityAuthorizer(),
                invocation_ledger=SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:")),
            )
        self.assertEqual(adapter.calls, [])

    def test_internal_write_records_start_and_completion(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        spec = ToolSpec("tool-under-test", "candidate.create", "DiscoveryProfile", "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE)
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit)
        asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="write-1"))
        self.assertEqual([event["outcome"] for event in audit.events], ["started", "completed"])
        self.assertTrue(audit.events[0]["payload_digest"])

    def test_external_side_effect_requires_owner_approval_and_audit(self):
        context = self._context("tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "message.send.after_approval")
        spec = ToolSpec("tool-under-test", "message.send.after_approval", "RFQDraft", "DispatchReceipt", ToolEffect.EXTERNAL_SIDE_EFFECT, True)
        adapter, approver, audit = FakeToolAdapter("DispatchReceipt"), FakeApprover(), FakeAudit()
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer(), approval_verifier=approver, audit_sink=audit)
        asyncio.run(broker.invoke(
            context, spec.tool_id, {"recipient": "verified@example.test", "body": "approved text"},
            idempotency_key="dispatch-1", approval_ref="APPROVAL-1",
        ))
        expected_digest = hashlib.sha256(json.dumps(
            {"recipient": "verified@example.test", "body": "approved text"},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode("utf-8")).hexdigest()
        self.assertEqual(approver.calls[0][0], "APPROVAL-1")
        self.assertEqual(approver.calls[0][2], spec.tool_id)
        self.assertEqual(approver.calls[0][4], expected_digest)
        self.assertEqual([event["outcome"] for event in audit.events], ["started", "completed"])

    def test_external_side_effect_is_denied_without_approval_verifier(self):
        context = self._context("tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "message.send.after_approval")
        spec = ToolSpec("tool-under-test", "message.send.after_approval", "RFQDraft", "DispatchReceipt", ToolEffect.EXTERNAL_SIDE_EFFECT, True)
        adapter, audit = FakeToolAdapter("DispatchReceipt"), FakeAudit()
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit)
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="dispatch-1", approval_ref="APPROVAL-1"))
        self.assertEqual(adapter.calls, [])
        self.assertEqual(audit.events, [])

    def test_rejected_approval_blocks_external_adapter(self):
        context = self._context("tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "message.send.after_approval")
        spec = ToolSpec("tool-under-test", "message.send.after_approval", "RFQDraft", "DispatchReceipt", ToolEffect.EXTERNAL_SIDE_EFFECT, True)
        adapter, approver, audit = FakeToolAdapter("DispatchReceipt"), FakeApprover(accepted=False), FakeAudit()
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer(), approval_verifier=approver, audit_sink=audit)
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="dispatch-1", approval_ref="WRONG-APPROVAL"))
        self.assertEqual(adapter.calls, [])
        self.assertEqual(audit.events, [])

    def test_adapter_timeout_is_recorded_as_unknown_side_effect_outcome(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        spec = ToolSpec("tool-under-test", "candidate.create", "DiscoveryProfile", "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE)
        adapter, audit = FakeToolAdapter("SourcedCandidateSet", fail=True), FakeAudit()
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit)
        with self.assertRaises(TimeoutError):
            asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="write-2"))
        self.assertEqual([event["outcome"] for event in audit.events], ["started", "outcome_unknown"])


    def test_reconciliation_hook_failure_does_not_suppress_terminal_unknown_audit(self):
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        audit = FakeAudit()
        hook_calls = []
        private_hook_error = RuntimeError("private-hook-error-sentinel")

        class ReconciliationHookAdapter(FakeToolAdapter):
            async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
                self.calls.append((dict(payload), scope, correlation_id, idempotency_key))
                raise TimeoutError("provider outcome uncertain")

            async def record_reconciliation_case(self, **kwargs):
                hook_calls.append(kwargs)
                raise private_hook_error

        adapter = ReconciliationHookAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger, audit_sink=audit,
        )

        with self.assertRaisesRegex(
            ToolBrokerError,
            "reconciliation_hook=UNRESOLVED; terminal_audit=ACKNOWLEDGED",
        ):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {}, idempotency_key="a9-hook-fails-audit-attempted",
            ))

        self.assertEqual(1, len(adapter.calls))
        self.assertEqual(1, len(hook_calls))
        self.assertEqual(["started", "outcome_unknown"], [
            event["outcome"] for event in audit.events
        ])
        self.assertEqual("outcome_unknown", ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()[0])
        self.assertNotIn("private-hook-error-sentinel", repr(audit.events))

    def test_reconciliation_hook_and_terminal_audit_failures_are_both_reported_without_leakage(self):
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        audit = FakeAudit(fail_outcome="outcome_unknown", fail_before_append=True)
        hook_calls = []
        private_hook_error = RuntimeError("private-hook-error-sentinel")

        class ReconciliationHookAdapter(FakeToolAdapter):
            async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
                self.calls.append((dict(payload), scope, correlation_id, idempotency_key))
                raise TimeoutError("provider outcome uncertain")

            async def record_reconciliation_case(self, **kwargs):
                hook_calls.append(kwargs)
                raise private_hook_error

        adapter = ReconciliationHookAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger, audit_sink=audit,
        )

        with self.assertRaisesRegex(
            ToolBrokerError,
            "reconciliation_hook=UNRESOLVED; terminal_audit=UNRESOLVED",
        ) as raised:
            asyncio.run(broker.invoke(
                context, spec.tool_id, {}, idempotency_key="a9-both-independent-attempts-fail",
            ))

        self.assertEqual(1, len(adapter.calls))
        self.assertEqual(1, len(hook_calls))
        self.assertEqual(["started"], [event["outcome"] for event in audit.events])
        self.assertNotIn("private-hook-error-sentinel", str(raised.exception))
        self.assertEqual("outcome_unknown", ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()[0])

    def test_already_unknown_transition_does_not_repeat_reconciliation_or_terminal_audit(self):
        # A confirmed UNKNOWN row does not prove whether downstream recovery effects ran.
        from unittest.mock import patch

        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        audit = FakeAudit()
        hook_calls = []
        sentinel = TimeoutError("provider outcome uncertain")

        class ReconciliationHookAdapter:
            def __init__(self):
                self.calls = []

            async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
                self.calls.append(idempotency_key)
                raise sentinel

            async def record_reconciliation_case(self, **kwargs):
                hook_calls.append(kwargs)

        adapter = ReconciliationHookAdapter()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger, audit_sink=audit,
        )
        original_mark_unknown = ledger.mark_unknown

        def mark_unknown_then_report_prior_commit(**kwargs):
            original_mark_unknown(**kwargs)
            return UnknownTransitionResult.ALREADY_UNKNOWN

        with patch.object(ledger, "mark_unknown", side_effect=mark_unknown_then_report_prior_commit):
            with self.assertRaisesRegex(ToolBrokerError, "duplicate reconciliation and audit"):
                asyncio.run(broker.invoke(
                    context, spec.tool_id, {}, idempotency_key="already-unknown-no-repeat",
                ))

        self.assertEqual([], hook_calls)
        self.assertEqual(["started"], [event["outcome"] for event in audit.events])
        self.assertEqual("outcome_unknown", ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()[0])
        self.assertEqual(["already-unknown-no-repeat"], adapter.calls)

    def test_unknown_transition_failure_prevents_reconciliation_hook_and_terminal_audit(self):
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        ledger.connection.execute(
            """CREATE TRIGGER reject_unknown_transition
               BEFORE UPDATE OF status ON tia_tool_invocations
               WHEN NEW.status = 'outcome_unknown'
               BEGIN SELECT RAISE(ABORT, 'unknown transition rejected'); END"""
        )
        audit = FakeAudit()
        hook_calls = []

        class ReconciliationHookAdapter(FakeToolAdapter):
            async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
                self.calls.append((dict(payload), scope, correlation_id, idempotency_key))
                raise TimeoutError("provider outcome uncertain")

            async def record_reconciliation_case(self, **kwargs):
                hook_calls.append(kwargs)

        adapter = ReconciliationHookAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger, audit_sink=audit,
        )

        with self.assertRaisesRegex(sqlite3.IntegrityError, "unknown transition rejected"):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {}, idempotency_key="unknown-transition-rejected",
            ))

        self.assertEqual(1, len(adapter.calls))
        self.assertEqual([], hook_calls)
        self.assertEqual(["started"], [event["outcome"] for event in audit.events])
        self.assertEqual("started", ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()[0])

    def test_final_audit_failure_after_tool_execution_requires_reconciliation(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        spec = ToolSpec("tool-under-test", "candidate.create", "DiscoveryProfile", "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE)
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit(fail_outcome="completed")
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit)
        with self.assertRaisesRegex(ToolBrokerError, "reconciliation is required"):
            asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="write-3"))
        self.assertEqual(len(adapter.calls), 1)


    def test_foundation_capability_is_rechecked_before_every_tool_call(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        verifier = FakeCapabilityAuthorizer(accepted=False)
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=verifier,
        )
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="call-1"))
        self.assertEqual(verifier.calls, [(context.task.task_id, spec.capability)])
        self.assertEqual(adapter.calls, [])

    def test_tool_broker_requires_a_per_call_authorizer(self):
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        with self.assertRaisesRegex(ValueError, "per-call Foundation"):
            build_broker(ToolRegistry((spec,)), {spec.tool_id: FakeToolAdapter("SourcedCandidateSet")})

    def test_external_tool_must_declare_human_approval(self):
        with self.assertRaisesRegex(ValueError, "must require human approval"):
            ToolSpec("tool-under-test", "message.send.after_approval", "RFQDraft", "DispatchReceipt", ToolEffect.EXTERNAL_SIDE_EFFECT)

    def test_adapter_result_must_match_declared_output_contract(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet", wrong_contract=True)
        broker = build_broker(ToolRegistry((spec,)), {spec.tool_id: adapter}, capability_authorizer=FakeCapabilityAuthorizer())
        with self.assertRaisesRegex(ToolBrokerError, "output contract"):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="call-1"))


    def test_read_only_call_is_audited_and_completed_result_replays_without_second_call(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        first = asyncio.run(broker.invoke(context, spec.tool_id, {"q": "x"}, idempotency_key="read-1"))
        second = asyncio.run(broker.invoke(context, spec.tool_id, {"q": "x"}, idempotency_key="read-1"))
        self.assertEqual(first, second)
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual([x["outcome"] for x in audit.events], ["started", "completed", "idempotent_replay"])

    def test_read_only_replay_audit_failure_blocks_cached_return_without_reinvocation(self):
        for fail_before_append in (True, False):
            with self.subTest(fail_before_append=fail_before_append):
                context = self._context(
                    "tia.agent.discovery", "DiscoveryProfile",
                    "SourcedCandidateSet", "approved_source.search",
                )
                spec = ToolSpec(
                    "tool-under-test", "approved_source.search",
                    "DiscoveryProfile", "SourcedCandidateSet",
                )
                ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
                adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit()
                broker = build_broker(
                    ToolRegistry((spec,)), {spec.tool_id: adapter},
                    capability_authorizer=FakeCapabilityAuthorizer(),
                    audit_sink=audit, invocation_ledger=ledger,
                )
                first = asyncio.run(broker.invoke(
                    context, spec.tool_id, {"query": "same-query"},
                    idempotency_key="replay-audit-failure",
                ))
                self.assertEqual(len(adapter.calls), 1)

                audit.fail_outcome = "idempotent_replay"
                audit.fail_before_append = fail_before_append
                with self.assertRaisesRegex(
                    ToolBrokerError, "Cached read result exists but replay audit failed",
                ):
                    asyncio.run(broker.invoke(
                        context, spec.tool_id, {"query": "same-query"},
                        idempotency_key="replay-audit-failure",
                    ))

                self.assertEqual(len(adapter.calls), 1)
                self.assertEqual(
                    ledger.connection.execute(
                        "SELECT status FROM tia_tool_invocations WHERE task_id=?",
                        (context.task.task_id,),
                    ).fetchone()[0],
                    "completed",
                )
                replay_events = [
                    event for event in audit.events
                    if event["outcome"] == "idempotent_replay"
                ]
                self.assertEqual(len(replay_events), 0 if fail_before_append else 1)

    def test_reusing_invocation_key_with_different_payload_is_rejected(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
        )
        asyncio.run(broker.invoke(context, spec.tool_id, {"q": "one"}, idempotency_key="read-2"))
        with self.assertRaises(ToolIdempotencyConflict):
            asyncio.run(broker.invoke(context, spec.tool_id, {"q": "two"}, idempotency_key="read-2"))
        self.assertEqual(len(adapter.calls), 1)

    def test_write_completion_is_never_blindly_replayed(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "candidate.create")
        spec = ToolSpec("tool-under-test", "candidate.create", "DiscoveryProfile", "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE)
        adapter = FakeToolAdapter("SourcedCandidateSet")
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
        )
        asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="write-4"))
        with self.assertRaises(ToolReconciliationRequired):
            asyncio.run(broker.invoke(context, spec.tool_id, {"candidate": "x"}, idempotency_key="write-4"))
        self.assertEqual(len(adapter.calls), 1)

    def test_start_audit_lost_ack_retains_claim_and_blocks_same_identity_replay(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter, audit = FakeToolAdapter("SourcedCandidateSet"), FakeAudit(fail_outcome="started")
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )
        with self.assertRaisesRegex(ToolBrokerError, "claim is retained"):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="read-3"))

        self.assertEqual(adapter.calls, [])
        self.assertEqual([event["outcome"] for event in audit.events], ["started"])
        row = ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=? AND tool_ref=? AND idempotency_key=?",
            (context.task.task_id, "tool-under-test|DiscoveryProfile|SourcedCandidateSet", "read-3"),
        ).fetchone()
        self.assertEqual("started", row[0])

        audit.fail_outcome = None
        with self.assertRaises(ToolReconciliationRequired):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="read-3"))
        self.assertEqual(adapter.calls, [])
        self.assertEqual([event["outcome"] for event in audit.events], ["started"])

    def test_start_audit_definite_rejection_also_retains_claim_without_typed_ack_contract(self):
        context = self._context("tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet", "approved_source.search")
        spec = ToolSpec("tool-under-test", "approved_source.search", "DiscoveryProfile", "SourcedCandidateSet")
        adapter = FakeToolAdapter("SourcedCandidateSet")
        audit = FakeAudit(fail_outcome="started", fail_before_append=True)
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
            invocation_ledger=ledger,
        )

        with self.assertRaisesRegex(ToolBrokerError, "claim is retained"):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="read-rejected"))

        self.assertEqual(audit.events, [])
        self.assertEqual(adapter.calls, [])
        row = ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=? AND tool_ref=? AND idempotency_key=?",
            (context.task.task_id, "tool-under-test|DiscoveryProfile|SourcedCandidateSet", "read-rejected"),
        ).fetchone()
        self.assertEqual("started", row[0])
        audit.fail_outcome = None
        with self.assertRaises(ToolReconciliationRequired):
            asyncio.run(broker.invoke(context, spec.tool_id, {}, idempotency_key="read-rejected"))
        self.assertEqual(adapter.calls, [])



    def test_ledger_duplicate_claim_and_scope_mismatch_fail_closed(self):
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        args = dict(
            task_id="TASK-LEDGER-1", scope=scope, tool_ref="search|InputV1|OutputV1",
            idempotency_key="idem-1", payload_digest="digest-1",
            allow_completed_replay=True,
        )
        self.assertIsNone(ledger.claim(**args))
        with self.assertRaises(ToolReconciliationRequired):
            ledger.claim(**args)
        wrong_scope = dict(args)
        wrong_scope["scope"] = Scope("GROUP-1", "COMPANY-1", "BUSINESS-OTHER")
        with self.assertRaises(ToolIdempotencyConflict):
            ledger.claim(**wrong_scope)




    def test_mark_unknown_requires_exact_single_transition_and_confirms_same_unknown_row(self):
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        args = dict(task_id="TASK-UNKNOWN-1", tool_ref="tool|Input|Output", idempotency_key="idem-unknown-1")
        ledger.connection.execute(
            """INSERT INTO tia_tool_invocations
               (task_id, tool_ref, idempotency_key, group_id, company_id, business_id,
                payload_digest, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'started')""",
            (args["task_id"], args["tool_ref"], args["idempotency_key"],
             "GROUP-1", "COMPANY-1", "BUSINESS-1", "digest-1"),
        )

        self.assertIs(ledger.mark_unknown(**args), UnknownTransitionResult.TRANSITIONED)
        self.assertIs(ledger.mark_unknown(**args), UnknownTransitionResult.ALREADY_UNKNOWN)
        self.assertEqual(
            "outcome_unknown",
            ledger.connection.execute(
                "SELECT status FROM tia_tool_invocations WHERE task_id=? AND tool_ref=? AND idempotency_key=?",
                (args["task_id"], args["tool_ref"], args["idempotency_key"]),
            ).fetchone()[0],
        )

    def test_mark_unknown_missing_exact_invocation_fails_closed(self):
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        ledger.connection.execute(
            """INSERT INTO tia_tool_invocations
               (task_id, tool_ref, idempotency_key, group_id, company_id, business_id,
                payload_digest, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'outcome_unknown')""",
            ("TASK-MISSING", "tool|Input|Output", "different-key",
             "GROUP-1", "COMPANY-1", "BUSINESS-1", "digest-1"),
        )
        with self.assertRaisesRegex(ToolReconciliationRequired, "record is missing"):
            ledger.mark_unknown(
                task_id="TASK-MISSING", tool_ref="tool|Input|Output", idempotency_key="missing-key",
            )

    def test_mark_unknown_conflicting_terminal_state_fails_closed(self):
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        args = dict(task_id="TASK-CONFLICT", tool_ref="tool|Input|Output", idempotency_key="conflict-key")
        ledger.connection.execute(
            """INSERT INTO tia_tool_invocations
               (task_id, tool_ref, idempotency_key, group_id, company_id, business_id,
                payload_digest, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'completed')""",
            (args["task_id"], args["tool_ref"], args["idempotency_key"],
             "GROUP-1", "COMPANY-1", "BUSINESS-1", "digest-1"),
        )
        with self.assertRaisesRegex(ToolReconciliationRequired, "conflicting state"):
            ledger.mark_unknown(**args)

    def test_mark_unknown_lost_commit_ack_reads_back_exact_unknown_record(self):
        class CommitAckLostConnection(sqlite3.Connection):
            lose_next_commit_ack = False

            def __exit__(self, exc_type, exc_value, traceback):
                result = super().__exit__(exc_type, exc_value, traceback)
                if exc_type is None and self.lose_next_commit_ack:
                    self.lose_next_commit_ack = False
                    raise sqlite3.OperationalError("simulated lost commit acknowledgement")
                return result

        connection = sqlite3.connect(":memory:", factory=CommitAckLostConnection)
        ledger = SQLiteTIAToolInvocationLedger(connection)
        args = dict(task_id="TASK-LOST-ACK", tool_ref="tool|Input|Output", idempotency_key="lost-ack-key")
        connection.execute(
            """INSERT INTO tia_tool_invocations
               (task_id, tool_ref, idempotency_key, group_id, company_id, business_id,
                payload_digest, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'started')""",
            (args["task_id"], args["tool_ref"], args["idempotency_key"],
             "GROUP-1", "COMPANY-1", "BUSINESS-1", "digest-1"),
        )
        connection.lose_next_commit_ack = True
        self.assertIs(ledger.mark_unknown(**args), UnknownTransitionResult.ALREADY_UNKNOWN)

        self.assertIs(ledger.mark_unknown(**args), UnknownTransitionResult.ALREADY_UNKNOWN)
        self.assertEqual(
            "outcome_unknown",
            connection.execute(
                "SELECT status FROM tia_tool_invocations WHERE task_id=? AND tool_ref=? AND idempotency_key=?",
                (args["task_id"], args["tool_ref"], args["idempotency_key"]),
            ).fetchone()[0],
        )

    def test_concurrent_duplicate_claims_have_exactly_one_winner(self):
        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        with tempfile.TemporaryDirectory() as directory:
            database = directory + "/tia-ledger.sqlite3"
            bootstrap = sqlite3.connect(database)
            SQLiteTIAToolInvocationLedger(bootstrap)
            bootstrap.close()
            barrier = threading.Barrier(2)

            def attempt_claim():
                connection = sqlite3.connect(database, timeout=5)
                try:
                    ledger = SQLiteTIAToolInvocationLedger(connection)
                    barrier.wait(timeout=5)
                    try:
                        ledger.claim(
                            task_id="TASK-CONCURRENT", scope=scope,
                            tool_ref="search|InputV1|OutputV1", idempotency_key="same-key",
                            payload_digest="same-digest", allow_completed_replay=True,
                        )
                        return "claimed"
                    except ToolReconciliationRequired:
                        return "reconciliation_required"
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lambda _index: attempt_claim(), range(2)))
        self.assertCountEqual(outcomes, ["claimed", "reconciliation_required"])




    def test_unbound_tool_audit_preserves_role_id_as_role_reference(self):
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        audit = FakeAudit()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: FakeToolAdapter("SourcedCandidateSet")},
            capability_authorizer=FakeCapabilityAuthorizer(), audit_sink=audit,
        )

        asyncio.run(broker.invoke(
            context, spec.tool_id, {}, idempotency_key="unbound-role-audit-1",
        ))

        self.assertIsNone(context.worker_id)
        self.assertEqual(audit.events[0]["actor_id"], context.role.role_id)
        self.assertEqual(audit.events[0]["actor_id"], context.role.role_id)


    def test_pre_provider_ledger_transition_failure_logs_only_fixed_diagnostic_fields(self):
        from unittest.mock import patch

        context = self._context(
            "tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "secret.read",
        )
        spec = ToolSpec(
            "secret-tool", "secret.read", "ApprovedTradeRequest",
            "ProviderResult", secret_alias="mail-provider",
        )

        class DenyingGateway:
            async def retrieve_for_adapter(self, context, alias):
                raise ToolAdapterNotStarted("normalized pre-provider denial")

        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        audit = FakeAudit()
        adapter = FakeSecretAwareAdapter()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            secret_gateway=DenyingGateway(), invocation_ledger=ledger,
            audit_sink=audit,
        )

        with patch.object(
            ledger, "mark_not_executed",
            side_effect=RuntimeError("private-ledger-exception-sentinel"),
        ):
            with self.assertLogs("tia.agents.tool_broker", level="ERROR") as captured:
                with self.assertRaises(ToolAdapterNotStarted):
                    asyncio.run(broker.invoke(
                        context, spec.tool_id, {}, idempotency_key="a9-ledger-log-1",
                    ))

        self.assertEqual(1, len(captured.records))
        record = captured.records[0]
        self.assertEqual("tia_pre_provider_denial_ledger_transition_failed", record.failure_code)
        self.assertEqual("RuntimeError", record.failure_type)
        self.assertNotIn("private-ledger-exception-sentinel", repr(record.__dict__))
        self.assertEqual(["started"], [event["outcome"] for event in audit.events])
        self.assertEqual("started", ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()[0])
        self.assertEqual([], adapter.calls)

    def test_pre_provider_terminal_audit_failure_logs_only_fixed_diagnostic_fields(self):
        context = self._context(
            "tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "secret.read",
        )
        spec = ToolSpec(
            "secret-tool", "secret.read", "ApprovedTradeRequest",
            "ProviderResult", secret_alias="mail-provider",
        )

        class DenyingGateway:
            async def retrieve_for_adapter(self, context, alias):
                raise ToolAdapterNotStarted("normalized pre-provider denial")

        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        audit = FakeAudit()
        adapter = FakeSecretAwareAdapter()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            secret_gateway=DenyingGateway(), invocation_ledger=ledger,
            audit_sink=audit,
        )

        async def fail_terminal_append(**event):
            if event["outcome"] == "not_executed_before_provider":
                raise RuntimeError("private-audit-exception-sentinel")
            audit.events.append(event)

        audit.record_attempt = fail_terminal_append
        with self.assertLogs("tia.agents.tool_broker", level="ERROR") as captured:
            with self.assertRaises(ToolAdapterNotStarted):
                asyncio.run(broker.invoke(
                    context, spec.tool_id, {}, idempotency_key="a9-audit-log-1",
                ))

        self.assertEqual(1, len(captured.records))
        record = captured.records[0]
        self.assertEqual("tia_pre_provider_denial_audit_append_failed", record.failure_code)
        self.assertEqual("RuntimeError", record.failure_type)
        self.assertNotIn("private-audit-exception-sentinel", repr(record.__dict__))
        self.assertEqual("not_executed_before_provider", ledger.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            (context.task.task_id,),
        ).fetchone()[0])
        self.assertEqual([], adapter.calls)



    def test_pre_provider_denial_survives_diagnostic_logger_failure(self):
        from unittest.mock import patch
        from tia.agents.tool_broker import ToolAdapterNotStarted

        class DenyingGateway:
            async def retrieve_for_adapter(self, context, alias):
                raise ToolAdapterNotStarted("normalized pre-provider denial")

        for failure_mode, expected_status in (
            ("ledger", "started"),
            ("audit", "not_executed_before_provider"),
        ):
            with self.subTest(failure_mode=failure_mode):
                context = self._context(
                    "tia.agent.outreach", "ApprovedTradeRequest", "RFQDraft", "secret.read",
                )
                spec = ToolSpec(
                    "secret-tool", "secret.read", "ApprovedTradeRequest",
                    "ProviderResult", secret_alias="mail-provider",
                )
                ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
                audit = FakeAudit()
                adapter = FakeSecretAwareAdapter()
                broker = build_broker(
                    ToolRegistry((spec,)), {spec.tool_id: adapter},
                    capability_authorizer=FakeCapabilityAuthorizer(),
                    secret_gateway=DenyingGateway(), invocation_ledger=ledger,
                    audit_sink=audit,
                )

                if failure_mode == "ledger":
                    failure_patch = patch.object(
                        ledger, "mark_not_executed",
                        side_effect=RuntimeError("ledger transition sentinel"),
                    )
                else:
                    async def fail_terminal_append(**event):
                        if event["outcome"] == "not_executed_before_provider":
                            raise RuntimeError("terminal audit sentinel")
                        audit.events.append(event)
                    failure_patch = patch.object(audit, "record_attempt", new=fail_terminal_append)

                with patch(
                    "tia.agents.tool_broker._logger.error",
                    side_effect=RuntimeError("diagnostic logger sentinel"),
                ):
                    with failure_patch:
                        with self.assertRaises(ToolAdapterNotStarted):
                            asyncio.run(broker.invoke(
                                context, spec.tool_id, {},
                                idempotency_key=f"a9-logger-failure-{failure_mode}",
                            ))

                status = ledger.connection.execute(
                    "SELECT status FROM tia_tool_invocations WHERE task_id=?",
                    (context.task.task_id,),
                ).fetchone()[0]
                self.assertEqual(expected_status, status)
                self.assertEqual([], adapter.calls)


    def test_post_entry_reconciliation_hook_receives_raw_exception_object_characterization(self):
        # Characterization only: this records the current structural hook behavior.
        # It is not approval to expose arbitrary exception objects to future adapters.
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        ledger = SQLiteTIAToolInvocationLedger(sqlite3.connect(":memory:"))
        audit = FakeAudit()
        sentinel = RuntimeError("private-provider-error-sentinel")
        observations = []

        class ReconciliationHookAdapter:
            async def invoke(
                self, payload, *, scope, correlation_id, idempotency_key,
                actor_id, task_id,
            ):
                raise sentinel

            async def record_reconciliation_case(
                self, *, context, tool_ref, idempotency_key, payload_digest, error,
            ):
                status = ledger.connection.execute(
                    "SELECT status FROM tia_tool_invocations WHERE task_id=?",
                    (context.task.task_id,),
                ).fetchone()[0]
                observations.append((error, status))

        adapter = ReconciliationHookAdapter()
        broker = build_broker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger, audit_sink=audit,
        )

        with self.assertRaises(RuntimeError) as raised:
            asyncio.run(broker.invoke(
                context, spec.tool_id, {}, idempotency_key="a9-raw-hook-characterization-1",
            ))

        self.assertIs(raised.exception, sentinel)
        self.assertEqual(1, len(observations))
        self.assertIs(observations[0][0], sentinel)
        self.assertEqual("outcome_unknown", observations[0][1])
        self.assertEqual(["started", "outcome_unknown"], [
            event["outcome"] for event in audit.events
        ])
        self.assertNotIn(
            "private-provider-error-sentinel",
            repr(audit.events),
        )


    def test_typed_audit_start_is_committed_before_adapter_and_completion_is_atomic(self):
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        outbox = object()
        order = []

        class TypedLedger:
            audit_outbox = outbox

            def claim(self, **kwargs):
                self.claim_args = kwargs
                return None

            def complete(self, **kwargs):
                self.complete_args = kwargs
                order.append("complete-transaction")

        class TypedRelay:
            def __init__(self):
                self.outbox = outbox
                self.states = ["DELIVERED", "DELIVERED"]

            def deliver_one(self, outbox_id):
                order.append("foundation-committed")
                return SimpleNamespace(
                    delivery_state=SimpleNamespace(value=self.states.pop(0)),
                )

        class OrderedAdapter(FakeToolAdapter):
            async def invoke(self, *args, **kwargs):
                order.append("adapter")
                return await super().invoke(*args, **kwargs)

        ledger = TypedLedger()
        relay = TypedRelay()
        adapter = OrderedAdapter(spec.output_contract)
        broker = ToolBroker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger, audit_sink=FakeAudit(),
            typed_audit_relay=relay,
        )
        result = asyncio.run(broker.invoke(
            context, spec.tool_id, {}, idempotency_key="typed-order-1",
        ))

        self.assertEqual(result.tool_id, spec.tool_id)
        self.assertEqual(order, [
            "foundation-committed", "adapter",
            "complete-transaction", "foundation-committed",
        ])
        self.assertEqual(ledger.claim_args["audit_intent"].envelope.outcome, "started")
        self.assertEqual(ledger.complete_args["audit_intent"].envelope.outcome, "completed")
        self.assertNotIn(
            "payload_digest",
            ledger.claim_args["audit_intent"].envelope.canonical_immutable_content(),
        )

    def test_typed_start_non_committed_receipt_blocks_adapter(self):
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        outbox = object()

        class TypedLedger:
            audit_outbox = outbox

            def claim(self, **kwargs):
                self.claim_args = kwargs
                return None

        class HeldRelay:
            def __init__(self):
                self.outbox = outbox

            def deliver_one(self, outbox_id):
                return SimpleNamespace(
                    delivery_state=SimpleNamespace(value="QUARANTINED"),
                )

        adapter = FakeToolAdapter(spec.output_contract)
        broker = ToolBroker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=TypedLedger(), audit_sink=FakeAudit(),
            typed_audit_relay=HeldRelay(),
        )
        with self.assertRaisesRegex(ToolBrokerError, "not durably COMMITTED"):
            asyncio.run(broker.invoke(
                context, spec.tool_id, {}, idempotency_key="typed-held-1",
            ))
        self.assertEqual(adapter.calls, [])

    def test_typed_cached_read_replay_uses_relay_and_never_calls_adapter(self):
        context = self._context(
            "tia.agent.discovery", "DiscoveryProfile", "SourcedCandidateSet",
            "approved_source.search",
        )
        spec = ToolSpec(
            "tool-under-test", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        cached = ToolCallResult(
            tool_id=spec.tool_id, output_contract=spec.output_contract,
            payload={"cached": True},
        )
        outbox = object()

        class TypedLedger:
            audit_outbox = outbox

            def claim(self, **kwargs):
                self.claim_args = kwargs
                return cached

        class TypedRelay:
            def __init__(self):
                self.outbox = outbox

            def deliver_one(self, outbox_id):
                self.outbox_id = outbox_id
                return SimpleNamespace(
                    delivery_state=SimpleNamespace(value="DELIVERED"),
                )

        ledger = TypedLedger()
        relay = TypedRelay()
        adapter = FakeToolAdapter(spec.output_contract)
        broker = ToolBroker(
            ToolRegistry((spec,)), {spec.tool_id: adapter},
            capability_authorizer=FakeCapabilityAuthorizer(),
            invocation_ledger=ledger, audit_sink=FakeAudit(),
            typed_audit_relay=relay,
        )
        result = asyncio.run(broker.invoke(
            context, spec.tool_id, {}, idempotency_key="typed-replay-1",
        ))
        self.assertIs(result, cached)
        self.assertEqual(ledger.claim_args["replay_audit_intent"].envelope.outcome, "idempotent_replay")
        self.assertEqual(ledger.claim_args["audit_intent"].envelope.outcome, "started")
        self.assertEqual(adapter.calls, [])



if __name__ == "__main__":
    unittest.main()
