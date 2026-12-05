"""Characterize ToolBroker rejection branches before TIA invocation start.

These probes document current source behavior only. They do not define an
accepted D02 audit contract or claim durable denial evidence: the branches
under test reject before the broker writes its TIA started event.
"""
import asyncio
import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.tool_broker import (
    ToolAccessDenied, ToolBroker, ToolBrokerError, ToolCallResult,
    ToolEffect, ToolLeaseFenceRejected, ToolRegistry, ToolSpec,
)


class RecordingAuthorizer:
    def __init__(self):
        self.calls = []

    async def authorize_tool(self, context, capability):
        self.calls.append((context.task.task_id, capability))


class RecordingAudit:
    def __init__(self):
        self.events = []

    async def record_attempt(self, **event):
        self.events.append(dict(event))


class RecordingAdapter:
    def __init__(self, *, output_contract="SourcedCandidateSet"):
        self.calls = []
        self.output_contract = output_contract

    async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
        self.calls.append(dict(payload))
        return ToolCallResult(
            tool_id="prestart-tool", output_contract=self.output_contract,
            payload={"ok": True},
        )


class FixedApprovalVerifier:
    def __init__(self, accepted):
        self.accepted = accepted
        self.calls = []

    async def verify(self, approval_ref, **kwargs):
        self.calls.append((approval_ref, kwargs))
        return self.accepted


class FixedLeaseValidator:
    def __init__(self, accepted):
        self.accepted = accepted

    def is_lease_current(self, task_id, fencing_generation, *, now=None):
        return self.accepted

    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation, *, now=None):
        return self.accepted


class TIAEC12BrokerPrestartRejectionTests(unittest.TestCase):
    def setUp(self):
        now = datetime.now(timezone.utc)
        self.role = TIA_ROLE_CATALOG.get_role("tia.agent.discovery")
        self.scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
        self.task = AgentTaskEnvelope(
            task_id="TASK-EC12-PRESTART", role_id=self.role.role_id,
            scope=self.scope, correlation_id="corr-ec12-prestart",
            request_id="REQ-EC12-PRESTART", input_contract="DiscoveryProfile",
            input_payload={"request_id": "REQ-EC12-PRESTART"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="task-ec12-prestart",
            created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(minutes=2),
            requested_capabilities=("approved_source.search",),
        )
        self.context = AgentExecutionContext(
            self.task, self.role, frozenset({"approved_source.search"})
        )
        self.spec = ToolSpec(
            "prestart-tool", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet",
        )
        self.authorizer = RecordingAuthorizer()
        self.audit = RecordingAudit()
        self.adapter = RecordingAdapter()
        self.connection = sqlite3.connect(":memory:")
        self.ledger = SQLiteTIAToolInvocationLedger(self.connection)
        self.broker = self._broker()

    def _broker(self, *, spec=None, adapter=True, approver=None):
        selected_spec = spec or self.spec
        adapters = {selected_spec.tool_id: self.adapter} if adapter else {}
        return ToolBroker(
            ToolRegistry((selected_spec,)), adapters,
            capability_authorizer=self.authorizer,
            approval_verifier=approver, audit_sink=self.audit,
            invocation_ledger=self.ledger,
        )

    def _assert_no_invocation_evidence_or_effect(self):
        self.assertEqual([], self.audit.events)
        self.assertEqual([], self.adapter.calls)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM tia_tool_invocations WHERE task_id=?",
            (self.task.task_id,),
        ).fetchone())

    def test_stale_lease_rejects_before_authorizer_audit_or_ledger(self):
        context = replace(
            self.context, fencing_generation=7,
            lease_validator=FixedLeaseValidator(False),
        )
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(self.broker.invoke(
                context, self.spec.tool_id, {}, idempotency_key="stale-lease",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_unknown_tool_rejects_before_authorizer_audit_or_ledger(self):
        with self.assertRaises(ToolBrokerError):
            asyncio.run(self.broker.invoke(
                self.context, "not-registered", {}, idempotency_key="unknown-tool",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_missing_task_capability_rejects_before_authorizer_audit_or_ledger(self):
        context = replace(self.context, authorized_capabilities=frozenset())
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(self.broker.invoke(
                context, self.spec.tool_id, {}, idempotency_key="missing-capability",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_effect_class_mismatch_rejects_before_authorizer_audit_or_ledger(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-1",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=(self.role.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        context = replace(
            self.context,
            task=replace(self.task, execution_policy=policy),
            worker_id="EMP-1", attempt_id="attempt-1",
            fencing_generation=1, lease_validator=FixedLeaseValidator(True),
        )
        write_spec = ToolSpec(
            "prestart-tool", "approved_source.search",
            "DiscoveryProfile", "SourcedCandidateSet", ToolEffect.INTERNAL_WRITE,
        )
        broker = self._broker(spec=write_spec)
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(broker.invoke(
                context, write_spec.tool_id, {}, idempotency_key="effect-mismatch",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_invalid_idempotency_key_rejects_before_authorizer_audit_or_ledger(self):
        with self.assertRaises(ToolBrokerError):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {}, idempotency_key=" ",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_non_json_payload_rejects_before_authorizer_audit_or_ledger(self):
        with self.assertRaises(ToolBrokerError):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"not_json": object()},
                idempotency_key="non-json-payload",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_missing_adapter_rejects_before_authorizer_audit_or_ledger(self):
        broker = self._broker(adapter=False)
        with self.assertRaises(ToolBrokerError):
            asyncio.run(broker.invoke(
                self.context, self.spec.tool_id, {}, idempotency_key="missing-adapter",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_external_effect_without_approval_verifier_rejects_prestart(self):
        outreach_role = TIA_ROLE_CATALOG.get_role("tia.agent.outreach")
        now = datetime.now(timezone.utc)
        outreach_task = AgentTaskEnvelope(
            task_id="TASK-EC12-PRESTART-OUTREACH",
            role_id=outreach_role.role_id, scope=self.scope,
            correlation_id="corr-ec12-prestart-outreach",
            request_id="REQ-EC12-PRESTART-OUTREACH",
            input_contract="ApprovedTradeRequest",
            input_payload={"request_id": "REQ-EC12-PRESTART-OUTREACH"},
            expected_output_contract="RFQDraft",
            idempotency_key="task-ec12-prestart-outreach",
            created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(minutes=2),
            requested_capabilities=("message.send.after_approval",),
        )
        context = AgentExecutionContext(
            outreach_task, outreach_role, frozenset({"message.send.after_approval"})
        )
        external_spec = ToolSpec(
            "prestart-tool", "message.send.after_approval",
            "RFQDraft", "DispatchReceipt",
            ToolEffect.EXTERNAL_SIDE_EFFECT, True,
        )
        broker = self._broker(spec=external_spec, approver=None)
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(broker.invoke(
                context, external_spec.tool_id, {},
                idempotency_key="no-approval-verifier", approval_ref="APPROVAL-1",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_rejected_external_approval_rejects_prestart(self):
        context = replace(
            self.context,
            authorized_capabilities=frozenset({"message.send.after_approval"}),
        )
        external_spec = ToolSpec(
            "prestart-tool", "message.send.after_approval",
            "DiscoveryProfile", "PrestartResult",
            ToolEffect.EXTERNAL_SIDE_EFFECT, True,
        )
        verifier = FixedApprovalVerifier(False)
        broker = self._broker(spec=external_spec, approver=verifier)
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(broker.invoke(
                context, external_spec.tool_id, {},
                idempotency_key="rejected-approval",
                approval_ref="APPROVAL-REJECTED",
            ))
        self.assertEqual(1, len(verifier.calls))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()

    def test_unexpected_approval_reference_on_non_external_tool_rejects_prestart(self):
        with self.assertRaises(ToolBrokerError):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {},
                idempotency_key="unexpected-approval",
                approval_ref="APPROVAL-UNEXPECTED",
            ))
        self.assertEqual([], self.authorizer.calls)
        self._assert_no_invocation_evidence_or_effect()


if __name__ == "__main__":
    unittest.main()
