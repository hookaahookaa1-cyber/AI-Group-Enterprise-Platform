import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.effect_journal import ToolEffectReconciliationRequired
from tia.agents.tool_broker import (
    ToolAccessDenied, ToolBroker, ToolCallResult, ToolEffect, ToolRegistry, ToolSpec,
)


class _Authorizer:
    async def authorize_tool(self, context, capability):
        return None


class _Adapter:
    def __init__(self):
        self.called = False

    async def invoke(self, payload, *, scope, correlation_id, idempotency_key):
        self.called = True
        return ToolCallResult("read-source", "SourceResult", {"items": []})


class _AuditSink:
    def __init__(self):
        self.outcomes = []

    async def record_attempt(self, **event):
        self.outcomes.append(event["outcome"])


class _FailingWriteAdapter:
    async def invoke(self, payload, *, scope, correlation_id, idempotency_key):
        raise RuntimeError("remote write timed out after request submission")


class ToolBrokerLeaseFenceTests(unittest.IsolatedAsyncioTestCase):
    def _context(self):
        now = datetime.now(timezone.utc)
        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        task = AgentTaskEnvelope(
            task_id="TASK-TOOL-FENCE", role_id="tia.agent.discovery", scope=scope,
            correlation_id="CORR-TOOL", request_id="REQ-TOOL",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet", idempotency_key="tool-fence",
            created_at=now, deadline_at=now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
        )
        return AgentExecutionContext(
            task=task, role=TIA_ROLE_CATALOG.get_role(task.role_id),
            authorized_capabilities=frozenset({"approved_source.search"}),
            attempt_id="ATTEMPT-1", fencing_generation=3,
        )

    async def test_stale_attempt_is_rejected_before_adapter_invocation(self):
        adapter = _Adapter()
        broker = ToolBroker(
            ToolRegistry((ToolSpec(
                "read-source", "approved_source.search", "SourceQuery", "SourceResult",
            ),)),
            {"read-source": adapter},
            capability_authorizer=_Authorizer(),
            lease_validator=lambda task_id, attempt_id, generation: False,
        )
        with self.assertRaises(ToolAccessDenied):
            await broker.invoke(
                self._context(), "read-source", {"query": "test"},
                idempotency_key="read:1",
            )
        self.assertFalse(adapter.called)

    async def test_unknown_write_outcome_is_escalated_for_reconciliation(self):
        audit = _AuditSink()
        broker = ToolBroker(
            ToolRegistry((ToolSpec(
                "write-record", "approved_source.search", "WriteInput", "WriteResult",
                effect=ToolEffect.INTERNAL_WRITE,
            ),)),
            {"write-record": _FailingWriteAdapter()},
            capability_authorizer=_Authorizer(),
            audit_sink=audit,
            lease_validator=lambda task_id, attempt_id, generation: True,
        )
        with self.assertRaises(ToolEffectReconciliationRequired):
            await broker.invoke(
                self._context(), "write-record", {"record": "value"},
                idempotency_key="write:1",
            )
        self.assertEqual(audit.outcomes, ["started", "outcome_unknown"])

    async def test_current_attempt_is_validated_before_read_adapter_call(self):
        adapter = _Adapter()
        broker = ToolBroker(
            ToolRegistry((ToolSpec(
                "read-source", "approved_source.search", "SourceQuery", "SourceResult",
            ),)),
            {"read-source": adapter},
            capability_authorizer=_Authorizer(),
            lease_validator=lambda task_id, attempt_id, generation: (
                task_id == "TASK-TOOL-FENCE" and attempt_id == "ATTEMPT-1" and generation == 3
            ),
        )
        result = await broker.invoke(
            self._context(), "read-source", {"query": "test"},
            idempotency_key="read:1",
        )
        self.assertTrue(adapter.called)
        self.assertEqual(result.payload["items"], [])


if __name__ == "__main__":
    unittest.main()
