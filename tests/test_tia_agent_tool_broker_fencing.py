import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.tool_broker import (
    ToolAccessDenied, ToolBroker, ToolCallResult, ToolRegistry, ToolSpec,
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
