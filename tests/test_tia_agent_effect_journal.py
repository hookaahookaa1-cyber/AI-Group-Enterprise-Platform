import sqlite3
import unittest

from group_foundation.models import Scope
from tia.agents.effect_journal import (
    SQLiteToolEffectJournal,
    ToolEffectJournalError, ToolEffectReconciliationRequired,
)
from tia.agents.runtime import build_tia_agent_runtime
from tia.agents.task_store import SQLiteAgentTaskStore
from tia.agents.tool_broker import ToolRegistry


class _AllowReconciliation:
    def authorize_reconciliation(self, **decision):
        return bool(decision.get("actor_ref") and decision.get("evidence_ref"))


class SQLiteToolEffectJournalTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.journal = SQLiteToolEffectJournal(
            self.db, resolution_authorizer=_AllowReconciliation(),
        )
        self.scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        self.common = dict(
            task_id="TASK-1", correlation_id="CORR-1", scope=self.scope,
            tool_id="tia.tool.send_rfq", idempotency_key="send:RFQ-1",
            approval_ref="APPROVAL-1", payload_digest="a" * 64,
        )

    def tearDown(self):
        self.db.close()

    async def test_unknown_effect_blocks_replay_until_evidence_backed_reconciliation(self):
        await self.journal.record_attempt(**self.common, outcome="started")
        await self.journal.record_attempt(**self.common, outcome="outcome_unknown")

        uncertain = self.journal.list_uncertain(business_id="BUSINESS-TIA")
        self.assertEqual(len(uncertain), 1)
        self.assertEqual(uncertain[0].state, "OUTCOME_UNKNOWN")

        with self.assertRaises(ToolEffectReconciliationRequired):
            await self.journal.record_attempt(**self.common, outcome="started")

        resolved = self.journal.resolve(
            task_id="TASK-1", tool_id="tia.tool.send_rfq",
            idempotency_key="send:RFQ-1", expected_state="OUTCOME_UNKNOWN",
            resolution="confirmed_not_applied", actor_ref="owner:approved-review",
            evidence_ref="evidence:provider-status-checked",
        )
        self.assertEqual(resolved.state, "RECONCILED_NOT_APPLIED")
        self.assertEqual(resolved.resolution_actor_ref, "owner:approved-review")
        self.assertEqual(resolved.resolution_evidence_ref, "evidence:provider-status-checked")
        self.assertEqual(self.journal.list_uncertain(), ())

        # Reconciliation is a terminal record, not permission to replay the same key.
        with self.assertRaises(ToolEffectReconciliationRequired):
            await self.journal.record_attempt(**self.common, outcome="started")

    async def test_stale_fencing_generation_cannot_append_effect_outcome(self):
        fenced = SQLiteToolEffectJournal(
            self.db, lease_validator=lambda task_id, attempt_id, generation:
                task_id == "TASK-1" and attempt_id == "ATTEMPT-CURRENT" and generation == 7,
        )
        event = dict(self.common, attempt_id="ATTEMPT-CURRENT", fencing_generation=7)
        await fenced.record_attempt(**event, outcome="started")
        stale = dict(event, attempt_id="ATTEMPT-STALE", fencing_generation=6)
        with self.assertRaises(ToolEffectJournalError):
            await fenced.record_attempt(**stale, outcome="completed")
        self.assertEqual(
            fenced.get("TASK-1", "tia.tool.send_rfq", "send:RFQ-1").state,
            "STARTED",
        )
        await fenced.record_attempt(**event, outcome="completed")
        self.assertEqual(
            fenced.get("TASK-1", "tia.tool.send_rfq", "send:RFQ-1").state,
            "COMPLETED",
        )

    async def test_reconciliation_is_denied_without_foundation_authorizer(self):
        await self.journal.record_attempt(**self.common, outcome="started")
        unconfigured = SQLiteToolEffectJournal(self.db)
        with self.assertRaises(ToolEffectJournalError):
            unconfigured.resolve(
                task_id="TASK-1", tool_id="tia.tool.send_rfq",
                idempotency_key="send:RFQ-1", expected_state="STARTED",
                resolution="confirmed_not_applied", actor_ref="owner:review",
                evidence_ref="evidence:provider-checked",
            )

    async def test_idempotency_key_is_unique_across_tasks_in_same_business(self):
        await self.journal.record_attempt(**self.common, outcome="started")
        second_task = dict(self.common)
        second_task["task_id"] = "TASK-2"
        with self.assertRaises(ToolEffectReconciliationRequired):
            await self.journal.record_attempt(**second_task, outcome="started")

    async def test_completed_effect_cannot_be_replayed_with_same_key(self):
        await self.journal.record_attempt(**self.common, outcome="started")
        await self.journal.record_attempt(**self.common, outcome="completed")
        record = self.journal.get("TASK-1", "tia.tool.send_rfq", "send:RFQ-1")
        self.assertEqual(record.state, "COMPLETED")
        with self.assertRaises(ToolEffectReconciliationRequired):
            await self.journal.record_attempt(**self.common, outcome="started")

    async def test_reference_runtime_wires_effect_journal_as_tool_audit_sink(self):
        store = SQLiteAgentTaskStore(self.db)
        runtime = build_tia_agent_runtime(
            store,
            foundation=object(),
            credential_provider=object(),
            executor=object(),
            tool_registry=ToolRegistry(()),
            tool_adapters={},
        )
        self.assertIsInstance(runtime.effect_journal, SQLiteToolEffectJournal)
        self.assertIs(runtime.tool_broker.audit_sink, runtime.effect_journal)

    async def test_payload_or_scope_cannot_change_during_effect_lifecycle(self):
        await self.journal.record_attempt(**self.common, outcome="started")
        changed = dict(self.common)
        changed["payload_digest"] = "b" * 64
        with self.assertRaises(Exception):
            await self.journal.record_attempt(**changed, outcome="completed")
        self.assertEqual(
            self.journal.get("TASK-1", "tia.tool.send_rfq", "send:RFQ-1").state,
            "STARTED",
        )


if __name__ == "__main__":
    unittest.main()
