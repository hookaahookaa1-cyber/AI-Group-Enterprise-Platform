import asyncio
from dataclasses import replace
import sqlite3
import unittest
from datetime import datetime, timezone, timedelta

from group_foundation.models import Scope
from group_operating_systems.tools.audit import (
    AuditIntegrityError, PreparedGroupToolAuditEvent, SQLiteGroupToolAuditSink,
)


class GroupToolAuditHashChainTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.scope = Scope("G-1", company_id="C-1", business_id="B-1")
        self.base = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
        self.tick = 0

        def clock():
            self.tick += 1
            return self.base + timedelta(seconds=self.tick)

        self.clock = clock
        self.sink = SQLiteGroupToolAuditSink(self.db, clock=self.clock)

    def append(self, task_id):
        asyncio.run(self.sink.record_attempt(
            principal_id="P-1", employee_id="EMP-1", task_id=task_id,
            correlation_id="corr:" + task_id, scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:" + task_id, payload_digest="b" * 64,
            outcome="completed", approval_ref=None,
        ))

    def test_hash_chain_validates_after_multiple_appends_and_sink_reopen(self):
        self.append("TASK-1")
        self.append("TASK-2")
        reopened = SQLiteGroupToolAuditSink(self.db, clock=self.clock)
        self.assertTrue(reopened.verify_chain().valid)
        self.assertEqual(reopened.verify_chain().event_count, 2)
        self.sink = reopened
        self.append("TASK-3")
        result = self.sink.verify_chain()
        self.assertTrue(result.valid)
        self.assertEqual(result.event_count, 3)

    def test_modifying_an_event_is_detected(self):
        self.append("TASK-1")
        self.append("TASK-2")
        self.append("TASK-3")
        second_id = self.db.execute(
            "SELECT event_id FROM group_tool_audit_events ORDER BY rowid LIMIT 1 OFFSET 1"
        ).fetchone()[0]
        self.db.execute(
            "UPDATE group_tool_audit_events SET outcome='failed' WHERE event_id=?",
            (second_id,),
        )
        self.db.commit()
        result = self.sink.verify_chain()
        self.assertFalse(result.valid)
        self.assertEqual(result.first_invalid_event_id, second_id)

    def test_deleting_an_interior_event_breaks_following_chain(self):
        self.append("TASK-1")
        self.append("TASK-2")
        self.append("TASK-3")
        rows = self.db.execute(
            "SELECT event_id FROM group_tool_audit_events ORDER BY rowid"
        ).fetchall()
        self.db.execute("DELETE FROM group_tool_audit_events WHERE event_id=?", (rows[1][0],))
        self.db.commit()
        result = self.sink.verify_chain()
        self.assertFalse(result.valid)
        self.assertEqual(result.first_invalid_event_id, rows[2][0])

    def test_legacy_audit_table_is_backfilled_into_a_valid_chain(self):
        legacy = sqlite3.connect(":memory:")
        try:
            legacy.execute("""
                CREATE TABLE group_tool_audit_events (
                    event_id TEXT PRIMARY KEY, principal_id TEXT NOT NULL,
                    employee_id TEXT NOT NULL, task_id TEXT NOT NULL,
                    correlation_id TEXT NOT NULL, group_id TEXT NOT NULL,
                    company_id TEXT, business_id TEXT, tool_ref TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL, payload_digest TEXT NOT NULL,
                    outcome TEXT NOT NULL, approval_ref TEXT, occurred_at TEXT NOT NULL
                )
            """)
            for index in range(2):
                legacy.execute("""
                    INSERT INTO group_tool_audit_events VALUES (
                        ?, 'P-1', 'EMP-1', ?, ?, 'G-1', 'C-1', 'B-1',
                        'ops.service_catalog.read@1.0.0', ?, ?, 'completed', NULL, ?
                    )
                """, (
                    f"event-{index}", f"TASK-{index}", f"corr-{index}",
                    f"idem-{index}", "c" * 64,
                    (self.base + timedelta(seconds=index)).isoformat(),
                ))
            legacy.commit()
            migrated = SQLiteGroupToolAuditSink(legacy)
            self.assertTrue(migrated.verify_chain().valid)
            self.assertEqual(migrated.verify_chain().event_count, 2)
            columns = {row[1] for row in legacy.execute(
                "PRAGMA table_info(group_tool_audit_events)"
            ).fetchall()}
            self.assertIn("prev_hash", columns)
            self.assertIn("event_hash", columns)
        finally:
            legacy.close()



    def test_prepare_attempt_returns_canonical_envelope_without_local_write(self):
        event = self.sink.prepare_attempt(
            principal_id="P-1", employee_id="EMP-1", task_id="TASK-PREP",
            correlation_id="corr:TASK-PREP", scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-PREP", payload_digest="b" * 64,
            outcome="completed", approval_ref=None,
        )
        self.assertIsInstance(event, PreparedGroupToolAuditEvent)
        self.assertEqual(event.sequence, 1)
        self.assertEqual(event.previous_hash, "")
        self.assertEqual(self.sink.chain_head(), (0, ""))
        envelope = event.canonical_envelope()
        self.assertEqual(envelope["event_hash"], event.event_hash)
        self.assertEqual(envelope["stream_id"], "group-tool-audit/global-v1")
        self.assertNotIn("raw_payload", envelope)
        self.sink.append_prepared(event)
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertTrue(self.sink.verify_chain().valid)

    def test_append_prepared_rolls_back_event_and_outbox_on_base_exception(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            fail_commit = False

            def commit(self):
                if self.fail_commit:
                    raise SimulatedCancellation("cancel audit append commit")
                return super().commit()

        connection = sqlite3.connect(":memory:", factory=InterruptibleConnection)
        self.addCleanup(connection.close)
        sink = SQLiteGroupToolAuditSink(connection, clock=self.clock)
        event = sink.prepare_attempt(
            principal_id="P-1", employee_id="EMP-1", task_id="TASK-CANCEL",
            correlation_id="corr:TASK-CANCEL", scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-CANCEL", payload_digest="c" * 64,
            outcome="completed", approval_ref=None,
        )
        sink.stage_prepared_event(event)
        sink.set_outbox_state(
            event.event_id, expected_state="PENDING_WITNESS", new_state="WITNESSED",
        )

        connection.fail_commit = True
        with self.assertRaises(SimulatedCancellation):
            sink.append_prepared(event)

        self.assertFalse(connection.in_transaction)
        self.assertEqual((0, ""), sink.chain_head())
        self.assertTrue(sink.verify_chain().valid)
        self.assertEqual(
            "WITNESSED",
            sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
        )

        connection.fail_commit = False
        sink.append_prepared(event)
        self.assertEqual((1, event.event_hash), sink.chain_head())
        self.assertEqual(
            "LOCAL_COMMITTED",
            sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
        )
        self.assertTrue(sink.verify_chain().valid)

    def test_prepared_envelope_rejects_hash_tampering(self):
        event = self.sink.prepare_attempt(
            principal_id="P-1", employee_id="EMP-1", task_id="TASK-PREP",
            correlation_id="corr:TASK-PREP", scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-PREP", payload_digest="b" * 64,
            outcome="completed", approval_ref=None,
        )
        with self.assertRaises(ValueError):
            replace(event, event_hash="0" * 64)

    def test_stale_prepared_event_cannot_append_after_stream_advances(self):
        stale = self.sink.prepare_attempt(
            principal_id="P-1", employee_id="EMP-1", task_id="TASK-STALE",
            correlation_id="corr:TASK-STALE", scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-STALE", payload_digest="b" * 64,
            outcome="completed", approval_ref=None,
        )
        self.append("TASK-WINNER")
        with self.assertRaises(AuditIntegrityError):
            self.sink.append_prepared(stale)
        self.assertEqual(self.sink.chain_head()[0], 1)
        self.assertTrue(self.sink.verify_chain().valid)

if __name__ == "__main__":
    unittest.main()
