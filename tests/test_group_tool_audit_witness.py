import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from group_foundation.models import Scope
from group_operating_systems.tools.audit import AuditIntegrityError, SQLiteGroupToolAuditSink
from group_operating_systems.tools.audit_witness import (
    AuditAppendWitnessCoordinator, AuditAppendWitnessIntent, AuditAppendWitnessReceipt, AuditWitnessConflict,
    AuditWitnessUnavailable, InMemoryAuditAppendWitnessStore,
)


class AllowAllTestAuthorizer:
    def __init__(self):
        self.calls = []

    def authorize(self, context, *, operation, event):
        if context != "trusted-test-context":
            raise PermissionError("untrusted test context")
        self.calls.append(operation)

    def authorize_envelope(self, context, *, operation, envelope):
        if context != "trusted-test-context":
            raise PermissionError("untrusted test context")
        self.calls.append(operation)


class SQLiteDurableTestAuditAppendWitnessStore:
    """Test-only SQLite protocol adapter; not a production witness service."""

    def __init__(self, connection):
        self.connection = connection
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS test_witness_intents (
                intent_id TEXT PRIMARY KEY, stream_id TEXT NOT NULL,
                sequence INTEGER NOT NULL, event_id TEXT NOT NULL,
                previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL,
                envelope_json TEXT NOT NULL, state TEXT NOT NULL,
                witness_version INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS test_witness_heads (
                stream_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL,
                event_hash TEXT NOT NULL
            );
        """)
        self.connection.commit()

    @staticmethod
    def _from_row(row):
        return None if row is None else AuditAppendWitnessIntent(*row)

    def read_intent(self, intent_id):
        row = self.connection.execute(
            """SELECT intent_id, stream_id, sequence, event_id, previous_hash,
                      event_hash, envelope_json, state, witness_version
               FROM test_witness_intents WHERE intent_id=?""", (intent_id,),
        ).fetchone()
        return self._from_row(row)

    def read_head(self, stream_id):
        row = self.connection.execute(
            "SELECT sequence, event_hash FROM test_witness_heads WHERE stream_id=?",
            (stream_id,),
        ).fetchone()
        return (int(row[0]), row[1]) if row else (0, "")

    def prepare_intent(self, *, intent_id, envelope, expected_sequence, expected_hash):
        encoded = json.dumps(dict(envelope), sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False)
        required = ("intent_id", "event_id", "stream_id", "sequence",
                    "previous_hash", "event_hash")
        if any(k not in envelope for k in required):
            raise AuditWitnessConflict("test witness envelope is incomplete")
        seq = envelope["sequence"]
        if (intent_id != envelope["intent_id"] or intent_id != envelope["event_id"]
                or isinstance(seq, bool) or not isinstance(seq, int) or seq < 1):
            raise AuditWitnessConflict("test witness intent metadata is invalid")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            existing = self.read_intent(intent_id)
            if existing is not None:
                if existing.envelope_json != encoded:
                    raise AuditWitnessConflict("intent ID is bound to different envelope bytes")
                result = existing
            else:
                pending = self.connection.execute(
                    """SELECT 1 FROM test_witness_intents
                       WHERE stream_id=? AND state='PREPARED' LIMIT 1""",
                    (envelope["stream_id"],),
                ).fetchone()
                head = self.read_head(envelope["stream_id"])
                if (pending or head != (expected_sequence, expected_hash)
                        or seq != expected_sequence + 1
                        or envelope["previous_hash"] != expected_hash):
                    raise AuditWitnessConflict("test witness head compare-and-set failed")
                self.connection.execute(
                    """INSERT INTO test_witness_intents VALUES (?, ?, ?, ?, ?, ?, ?, 'PREPARED', 1)""",
                    (intent_id, envelope["stream_id"], seq, envelope["event_id"],
                     envelope["previous_hash"], envelope["event_hash"], encoded),
                )
                result = self.read_intent(intent_id)
            self.connection.commit()
            return result
        except Exception:
            self.connection.rollback()
            raise

    def finalize_intent(self, *, intent_id, event_hash):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            intent = self.read_intent(intent_id)
            if intent is None or intent.event_hash != event_hash:
                raise AuditWitnessConflict("cannot finalize unknown or mismatched intent")
            if intent.state == "PREPARED":
                if self.read_head(intent.stream_id) != (intent.sequence - 1, intent.previous_hash):
                    raise AuditWitnessConflict("witness head changed before finalize")
                self.connection.execute(
                    """UPDATE test_witness_intents
                       SET state='COMMITTED', witness_version=witness_version+1
                       WHERE intent_id=? AND state='PREPARED'""", (intent_id,),
                )
                self.connection.execute(
                    """INSERT INTO test_witness_heads VALUES (?, ?, ?)
                       ON CONFLICT(stream_id) DO UPDATE SET
                       sequence=excluded.sequence, event_hash=excluded.event_hash""",
                    (intent.stream_id, intent.sequence, intent.event_hash),
                )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        committed = self.read_intent(intent_id)
        return AuditAppendWitnessReceipt(
            committed.intent_id, committed.stream_id, committed.sequence,
            committed.event_hash, committed.state, committed.witness_version,
        )

    def list_prepared(self, stream_id):
        rows = self.connection.execute(
            """SELECT intent_id, stream_id, sequence, event_id, previous_hash,
                      event_hash, envelope_json, state, witness_version
               FROM test_witness_intents
               WHERE stream_id=? AND state='PREPARED' ORDER BY sequence, intent_id""",
            (stream_id,),
        ).fetchall()
        return tuple(self._from_row(row) for row in rows)



class AuditAppendWitnessProtocolTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.sink = SQLiteGroupToolAuditSink(
            self.db, clock=lambda: datetime(2026, 11, 30, 2, tzinfo=timezone.utc),
        )
        self.store = InMemoryAuditAppendWitnessStore()
        self.auth = AllowAllTestAuthorizer()
        self.coordinator = AuditAppendWitnessCoordinator(self.sink, self.store, self.auth)
        self.context = "trusted-test-context"
        self.scope = Scope("G-WITNESS", company_id="C-1", business_id="B-1")

    def event(self, task="TASK-1"):
        return self.sink.prepare_attempt(
            principal_id="P-1", employee_id="EMP-1", task_id=task,
            correlation_id="corr:" + task, scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:" + task, payload_digest="a" * 64,
            outcome="completed", approval_ref=None,
        )

    def test_happy_path_witnesses_before_local_commit_and_finalizes(self):
        event = self.event()
        receipt = self.coordinator.append(self.context, event)
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(receipt.sequence, 1)
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertEqual(self.store.read_head(event.stream_id), (1, event.event_hash))
        self.assertEqual(self.store.read_intent(event.event_id).state, "COMMITTED")
        self.assertEqual(self.auth.calls, ["stage", "prepare", "finalize"])

    def test_unknown_prepare_response_resolves_same_intent(self):
        event = self.event()
        self.store.lose_prepare_response_once = True
        receipt = self.coordinator.append(self.context, event)
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(self.sink.chain_head()[0], 1)
        self.assertEqual(len(self.store._intents), 1)

    def test_unknown_finalize_response_resolves_same_intent(self):
        event = self.event()
        self.store.lose_finalize_response_once = True
        receipt = self.coordinator.append(self.context, event)
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(self.store.read_head(event.stream_id), (1, event.event_hash))
        self.assertEqual(len(self.store._intents), 1)

    def test_crash_after_prepare_leaves_quarantined_intent_until_same_event_retried(self):
        event = self.event()
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(), expected_sequence=0, expected_hash="",
        )
        self.assertEqual(self.sink.chain_head(), (0, ""))
        with self.assertRaises(AuditWitnessUnavailable):
            self.coordinator.reconcile_prepared(self.context, event.stream_id)
        receipt = self.coordinator.append(self.context, event)
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))

    def test_crash_after_local_commit_before_finalize_is_reconciled(self):
        event = self.event()
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(), expected_sequence=0, expected_hash="",
        )
        self.sink.append_prepared(event)
        resolved = self.coordinator.reconcile_prepared(self.context, event.stream_id)
        self.assertEqual(resolved, (event.event_id,))
        self.assertEqual(self.store.read_intent(event.event_id).state, "COMMITTED")
        self.assertEqual(self.store.read_head(event.stream_id), (1, event.event_hash))

    def test_recovery_refuses_to_finalize_when_local_chain_is_corrupt(self):
        event = self.event()
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(), expected_sequence=0, expected_hash="",
        )
        self.sink.append_prepared(event)
        self.db.execute(
            "UPDATE group_tool_audit_events SET outcome='failed' WHERE event_id=?",
            (event.event_id,),
        )
        self.db.commit()
        with self.assertRaises(AuditIntegrityError):
            self.coordinator.reconcile_prepared(self.context, event.stream_id)
        self.assertEqual(self.store.read_intent(event.event_id).state, "PREPARED")


    def test_invalid_intent_version_fails_closed_before_local_append(self):
        from dataclasses import replace

        class InvalidVersionStore(InMemoryAuditAppendWitnessStore):
            def prepare_intent(self, **kwargs):
                intent = super().prepare_intent(**kwargs)
                return replace(intent, witness_version=True)

        store = InvalidVersionStore()
        coordinator = AuditAppendWitnessCoordinator(self.sink, store, self.auth)
        event = self.event()
        with self.assertRaises(AuditWitnessConflict):
            coordinator.append(self.context, event)
        self.assertEqual(self.sink.chain_head(), (0, ""))
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "PENDING_WITNESS",
        )

    def test_witness_unavailable_before_prepare_never_writes_locally(self):
        class UnavailableStore(InMemoryAuditAppendWitnessStore):
            def prepare_intent(self, **kwargs):
                raise TimeoutError("witness unavailable")
        store = UnavailableStore()
        coordinator = AuditAppendWitnessCoordinator(self.sink, store, self.auth)
        event = self.event()
        with self.assertRaises(AuditWitnessUnavailable):
            coordinator.append(self.context, event)
        self.assertEqual(self.sink.chain_head(), (0, ""))

    def test_same_intent_cannot_be_replayed_with_different_envelope(self):
        event = self.event()
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(), expected_sequence=0, expected_hash="",
        )
        different = self.sink.prepare_attempt(
            principal_id="P-1", employee_id="EMP-1", task_id="TASK-DIFFERENT",
            correlation_id="corr:TASK-DIFFERENT", scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-DIFFERENT", payload_digest="b" * 64,
            outcome="completed", approval_ref=None,
        )
        from dataclasses import replace
        altered_fields = (event.event_id, *different.fields[1:])
        altered = replace(
            different, event_id=event.event_id,
            event_hash=SQLiteGroupToolAuditSink._hash_record(different.previous_hash, altered_fields),
        )
        with self.assertRaises(AuditWitnessConflict):
            self.coordinator.append(self.context, altered)
        self.assertEqual(self.sink.chain_head(), (0, ""))

    def test_stale_expected_head_is_rejected_without_creating_intent(self):
        first = self.event("TASK-HEAD-FIRST")
        self.coordinator.append(self.context, first)
        second = self.event("TASK-HEAD-SECOND")

        with self.assertRaises(AuditWitnessConflict):
            self.store.prepare_intent(
                intent_id=second.event_id, envelope=second.canonical_envelope(),
                expected_sequence=0, expected_hash="",
            )

        self.assertIsNone(self.store.read_intent(second.event_id))
        self.assertEqual(self.store.read_head(first.stream_id), (1, first.event_hash))
        self.assertEqual(self.sink.chain_head(), (1, first.event_hash))

    def test_concurrent_prepare_attempts_have_one_winner(self):
        first, second = self.event("TASK-A"), self.event("TASK-B")
        def prepare(event):
            try:
                self.store.prepare_intent(
                    intent_id=event.event_id, envelope=event.canonical_envelope(),
                    expected_sequence=0, expected_hash="",
                )
                return "accepted"
            except AuditWitnessConflict:
                return "conflict"
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(prepare, (first, second)))
        self.assertCountEqual(results, ["accepted", "conflict"])
        self.assertEqual(len(self.store.list_prepared(first.stream_id)), 1)

    def test_payload_free_witness_envelope_and_idempotent_completed_retry(self):
        event = self.event()
        first = self.coordinator.append(self.context, event)
        second = self.coordinator.append(self.context, event)
        witness = self.store.read_intent(event.event_id)
        envelope = witness.envelope()
        self.assertEqual(first, second)
        self.assertNotIn("raw_payload", envelope)
        self.assertNotIn("credential", envelope)
        self.assertNotIn("principal_id", envelope)
        self.assertNotIn("employee_id", envelope)
        self.assertNotIn("task_id", envelope)
        self.assertNotIn("payload_digest", envelope)
        self.assertNotIn("idempotency_key", envelope)
        self.assertEqual(len(envelope["idempotency_key_digest"]), 64)
        self.assertEqual(self.sink.chain_head()[0], 1)

    def test_witness_store_receives_only_minimized_mapping_not_local_audit_event(self):
        from collections.abc import Mapping
        from group_operating_systems.tools.audit import PreparedGroupToolAuditEvent

        class InspectingStore(InMemoryAuditAppendWitnessStore):
            def prepare_intent(self, *, intent_id, envelope, expected_sequence, expected_hash):
                self.assert_mapping = isinstance(envelope, Mapping)
                self.assert_not_event = not isinstance(envelope, PreparedGroupToolAuditEvent)
                self.keys = set(envelope)
                return super().prepare_intent(
                    intent_id=intent_id, envelope=envelope,
                    expected_sequence=expected_sequence, expected_hash=expected_hash,
                )

        store = InspectingStore()
        coordinator = AuditAppendWitnessCoordinator(self.sink, store, self.auth)
        event = self.event()
        coordinator.append(self.context, event)
        self.assertTrue(store.assert_mapping)
        self.assertTrue(store.assert_not_event)
        self.assertNotIn("principal_id", store.keys)
        self.assertNotIn("employee_id", store.keys)
        self.assertNotIn("task_id", store.keys)
        self.assertNotIn("payload_digest", store.keys)
        self.assertNotIn("idempotency_key", store.keys)

    def test_mismatched_witness_intent_metadata_blocks_local_append(self):
        from dataclasses import replace

        class MismatchedIntentStore(InMemoryAuditAppendWitnessStore):
            def prepare_intent(self, **kwargs):
                intent = super().prepare_intent(**kwargs)
                return replace(intent, sequence=intent.sequence + 1)

        store = MismatchedIntentStore()
        coordinator = AuditAppendWitnessCoordinator(self.sink, store, self.auth)
        event = self.event()
        with self.assertRaises(AuditWitnessConflict):
            coordinator.append(self.context, event)
        self.assertEqual(self.sink.chain_head(), (0, ""))
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "PENDING_WITNESS",
        )

    def test_outbox_is_not_completed_without_an_exact_committed_receipt(self):
        from dataclasses import replace

        class IncorrectReceiptStore(InMemoryAuditAppendWitnessStore):
            def finalize_intent(self, **kwargs):
                receipt = super().finalize_intent(**kwargs)
                return replace(receipt, state="PREPARED")

        store = IncorrectReceiptStore()
        coordinator = AuditAppendWitnessCoordinator(self.sink, store, self.auth)
        event = self.event()
        with self.assertRaises(AuditWitnessUnavailable):
            coordinator.append(self.context, event)
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertEqual(store.read_intent(event.event_id).state, "COMMITTED")
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "LOCAL_COMMITTED",
        )

    def test_witness_envelope_binds_scope_and_hash_version_without_local_identifiers(self):
        event = self.event()
        envelope = event.canonical_envelope()
        self.assertEqual(envelope["intent_id"], event.event_id)
        self.assertEqual(envelope["group_id"], "G-WITNESS")
        self.assertEqual(envelope["company_id"], "C-1")
        self.assertEqual(envelope["business_id"], "B-1")
        self.assertEqual(envelope["hash_algorithm"], "sha-256")
        self.assertEqual(envelope["hash_version"], 1)
        self.assertEqual(envelope["event_hash"], event.event_hash)
        self.assertEqual(envelope["previous_hash"], "")

    def test_invalid_receipt_type_fails_closed_with_witness_error(self):
        class InvalidReceiptStore(InMemoryAuditAppendWitnessStore):
            def finalize_intent(self, **kwargs):
                super().finalize_intent(**kwargs)
                return object()

        store = InvalidReceiptStore()
        coordinator = AuditAppendWitnessCoordinator(self.sink, store, self.auth)
        event = self.event()
        with self.assertRaisesRegex(AuditWitnessUnavailable, "invalid receipt record"):
            coordinator.append(self.context, event)
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertEqual(store.read_intent(event.event_id).state, "COMMITTED")
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "LOCAL_COMMITTED",
        )

    def test_wrong_context_is_rejected_before_witness_write(self):
        event = self.event()
        with self.assertRaises(PermissionError):
            self.coordinator.append("untrusted", event)
        self.assertIsNone(self.store.read_intent(event.event_id))
        self.assertEqual(self.sink.chain_head(), (0, ""))
        self.assertEqual(self.sink.list_outbox_events(event.stream_id, include_completed=True), ())


    def test_concurrent_identical_prepare_is_idempotent(self):
        event = self.event("TASK-SAME-INTENT")

        def prepare(_):
            return self.store.prepare_intent(
                intent_id=event.event_id, envelope=event.canonical_envelope(),
                expected_sequence=0, expected_hash="",
            )

        with ThreadPoolExecutor(max_workers=8) as pool:
            intents = list(pool.map(prepare, range(16)))

        self.assertTrue(all(intent == intents[0] for intent in intents))
        self.assertEqual(len(self.store.list_prepared(event.stream_id)), 1)
        self.assertEqual(self.store.read_head(event.stream_id), (0, ""))

    def test_concurrent_finalize_of_same_intent_advances_head_once(self):
        event = self.event("TASK-CONCURRENT-FINALIZE")
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(),
            expected_sequence=0, expected_hash="",
        )

        def finalize(_):
            return self.store.finalize_intent(
                intent_id=event.event_id, event_hash=event.event_hash,
            )

        with ThreadPoolExecutor(max_workers=8) as pool:
            receipts = list(pool.map(finalize, range(16)))

        self.assertTrue(all(receipt == receipts[0] for receipt in receipts))
        self.assertEqual(receipts[0].state, "COMMITTED")
        self.assertEqual(self.store.read_head(event.stream_id), (1, event.event_hash))
        self.assertEqual(self.store.list_prepared(event.stream_id), ())


    def test_existing_intent_cannot_be_rebound_to_another_stream(self):
        event = self.event("TASK-STREAM-REBIND")
        original = event.canonical_envelope()
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=original,
            expected_sequence=0, expected_hash="",
        )

        changed = dict(original, stream_id="attacker-selected-stream")
        with self.assertRaises(AuditWitnessConflict):
            self.store.prepare_intent(
                intent_id=event.event_id, envelope=changed,
                expected_sequence=0, expected_hash="",
            )

        self.assertEqual(self.store.read_head(event.stream_id), (0, ""))
        self.assertEqual(self.store.read_head("attacker-selected-stream"), (0, ""))




class AuditDurableOutboxRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = self.temp.name + "/audit.sqlite3"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(lambda: self.db.close() if self.db else None)
        self.clock = lambda: datetime(2026, 11, 30, 3, tzinfo=timezone.utc)
        self.sink = SQLiteGroupToolAuditSink(self.db, clock=self.clock)
        self.store = InMemoryAuditAppendWitnessStore()
        self.auth = AllowAllTestAuthorizer()
        self.context = "trusted-test-context"
        self.scope = Scope("G-OUTBOX", company_id="C-OUTBOX", business_id="B-OUTBOX")
        self.coordinator = AuditAppendWitnessCoordinator(self.sink, self.store, self.auth)

    def make_event(self, task="TASK-OUTBOX"):
        return self.sink.prepare_attempt(
            principal_id="P-OUTBOX", employee_id="EMP-OUTBOX", task_id=task,
            correlation_id="corr:" + task, scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:" + task, payload_digest="c" * 64,
            outcome="completed", approval_ref=None,
        )

    def restart(self):
        self.db.close()
        self.db = sqlite3.connect(self.path)
        self.sink = SQLiteGroupToolAuditSink(self.db, clock=self.clock)
        self.coordinator = AuditAppendWitnessCoordinator(self.sink, self.store, self.auth)

    def test_prepared_witness_without_local_event_is_quarantined(self):
        event = self.make_event("TASK-ORPHAN-PREPARED")
        intent = self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(),
            expected_sequence=0, expected_hash="",
        )

        with self.assertRaisesRegex(
            AuditWitnessUnavailable, "prepared witness intent has no exact local event",
        ):
            self.coordinator.reconcile_prepared(self.context, event.stream_id)

        self.assertEqual(self.store.read_intent(event.event_id), intent)
        self.assertEqual(self.store.read_intent(event.event_id).state, "PREPARED")
        self.assertEqual(self.store.read_head(event.stream_id), (0, ""))
        self.assertEqual(self.sink.chain_head(), (0, ""))

    def test_restart_recovers_crash_after_outbox_stage_before_witness_prepare(self):
        event = self.make_event()
        self.sink.stage_prepared_event(event)
        self.restart()
        completed = self.coordinator.reconcile_outbox(self.context, event.stream_id)
        self.assertEqual(completed, (event.event_id,))
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertEqual(self.store.read_intent(event.event_id).state, "COMMITTED")
        self.assertEqual(self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
                         "COMPLETED")

    def test_restart_recovers_crash_after_witness_prepare_before_local_append(self):
        event = self.make_event()
        self.sink.stage_prepared_event(event)
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(),
            expected_sequence=0, expected_hash="",
        )
        self.restart()
        completed = self.coordinator.reconcile_outbox(self.context, event.stream_id)
        self.assertEqual(completed, (event.event_id,))
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertEqual(self.store.read_intent(event.event_id).state, "COMMITTED")

    def test_restart_recovers_crash_after_local_commit_before_witness_finalize(self):
        event = self.make_event()
        self.sink.stage_prepared_event(event)
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(),
            expected_sequence=0, expected_hash="",
        )
        self.sink.set_outbox_state(
            event.event_id, expected_state="PENDING_WITNESS", new_state="WITNESSED",
        )
        self.sink.append_prepared(event)
        self.assertEqual(self.sink.list_outbox_events(event.stream_id)[0][1], "LOCAL_COMMITTED")
        self.restart()
        completed = self.coordinator.reconcile_outbox(self.context, event.stream_id)
        self.assertEqual(completed, (event.event_id,))
        self.assertEqual(self.store.read_intent(event.event_id).state, "COMMITTED")
        self.assertEqual(self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
                         "COMPLETED")

    def test_recovery_fails_closed_when_witness_history_is_missing_after_local_commit(self):
        event = self.make_event("TASK-MISSING-WITNESS-HISTORY")
        self.sink.stage_prepared_event(event)
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(),
            expected_sequence=0, expected_hash="",
        )
        self.sink.set_outbox_state(
            event.event_id, expected_state="PENDING_WITNESS", new_state="WITNESSED",
        )
        self.sink.append_prepared(event)
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "LOCAL_COMMITTED",
        )

        # Simulate loss or rollback of the independent witness history.
        with self.store._lock:
            del self.store._intents[event.event_id]

        self.restart()
        with self.assertRaisesRegex(AuditWitnessUnavailable, "no matching witness intent"):
            self.coordinator.reconcile_outbox(self.context, event.stream_id)

        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "LOCAL_COMMITTED",
        )

    def test_outbox_rejects_two_unresolved_prepared_events_on_same_stream(self):
        first = self.make_event("TASK-OUTBOX-1")
        self.sink.stage_prepared_event(first)
        second = self.make_event("TASK-OUTBOX-2")
        with self.assertRaises(AuditIntegrityError):
            self.sink.stage_prepared_event(second)
        self.assertEqual(len(self.sink.list_outbox_events(first.stream_id)), 1)

    def test_outbox_rejects_event_id_rebinding(self):
        event = self.make_event()
        self.sink.stage_prepared_event(event)
        from dataclasses import replace
        altered_fields = (event.event_id, *event.fields[1:])
        altered = replace(
            event, outcome="failed",
            event_hash=SQLiteGroupToolAuditSink._hash_record(event.previous_hash, (
                event.event_id, event.principal_id, event.employee_id, event.task_id,
                event.correlation_id, event.group_id, event.company_id, event.business_id,
                event.tool_ref, event.idempotency_key, event.payload_digest, "failed",
                event.approval_ref, event.occurred_at,
            )),
        )
        with self.assertRaises(AuditIntegrityError):
            self.sink.stage_prepared_event(altered)


    def test_restart_recovers_lost_finalize_response_from_local_committed_state(self):
        event = self.make_event("TASK-LOST-FINALIZE-RESPONSE")
        self.sink.stage_prepared_event(event)
        self.store.prepare_intent(
            intent_id=event.event_id, envelope=event.canonical_envelope(),
            expected_sequence=0, expected_hash="",
        )
        self.sink.set_outbox_state(
            event.event_id, expected_state="PENDING_WITNESS", new_state="WITNESSED",
        )
        self.sink.append_prepared(event)
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id)[0][1], "LOCAL_COMMITTED",
        )

        # The witness commits, but the response is lost after the local process restarts.
        self.store.lose_finalize_response_once = True
        self.restart()
        completed = self.coordinator.reconcile_outbox(self.context, event.stream_id)

        self.assertEqual(completed, (event.event_id,))
        self.assertEqual(self.store.read_intent(event.event_id).state, "COMMITTED")
        self.assertEqual(self.store.read_head(event.stream_id), (1, event.event_hash))
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "COMPLETED",
        )
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))



class AuditDurableWitnessAdapterRestartTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = self.temp.name + "/witness.sqlite3"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(lambda: self.db.close() if self.db else None)
        self.store = SQLiteDurableTestAuditAppendWitnessStore(self.db)

    def restart(self):
        self.db.close()
        self.db = sqlite3.connect(self.path)
        self.store = SQLiteDurableTestAuditAppendWitnessStore(self.db)

    def test_prepared_intent_survives_restart(self):
        envelope = {"intent_id":"i1","event_id":"i1","stream_id":"s1",
                    "sequence":1,"previous_hash":"","event_hash":"a"*64}
        before = self.store.prepare_intent(intent_id="i1", envelope=envelope,
                                           expected_sequence=0, expected_hash="")
        self.restart()
        self.assertEqual(self.store.read_intent("i1"), before)
        self.assertEqual(self.store.read_head("s1"), (0, ""))

    def test_committed_receipt_and_head_survive_restart_and_retry(self):
        envelope = {"intent_id":"i2","event_id":"i2","stream_id":"s2",
                    "sequence":1,"previous_hash":"","event_hash":"b"*64}
        self.store.prepare_intent(intent_id="i2", envelope=envelope,
                                  expected_sequence=0, expected_hash="")
        receipt = self.store.finalize_intent(intent_id="i2", event_hash="b"*64)
        self.restart()
        self.assertEqual(self.store.read_head("s2"), (1, "b"*64))
        self.assertEqual(self.store.read_intent("i2").state, "COMMITTED")
        self.assertEqual(self.store.finalize_intent(intent_id="i2", event_hash="b"*64), receipt)

    def test_intent_cannot_be_rebound_after_restart(self):
        envelope = {"intent_id":"i3","event_id":"i3","stream_id":"s3",
                    "sequence":1,"previous_hash":"","event_hash":"c"*64}
        self.store.prepare_intent(intent_id="i3", envelope=envelope,
                                  expected_sequence=0, expected_hash="")
        self.restart()
        with self.assertRaises(AuditWitnessConflict):
            self.store.prepare_intent(
                intent_id="i3", envelope=dict(envelope, event_hash="d"*64),
                expected_sequence=0, expected_hash="",
            )




    def test_prepare_response_lost_after_durable_commit_reopens_and_confirms_same_intent(self):
        envelope = {"intent_id":"lost-prepare","event_id":"lost-prepare",
                    "stream_id":"lost-prepare-stream","sequence":1,
                    "previous_hash":"","event_hash":"e"*64}

        class CommitThenLosePrepareResponse:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.lose_once = True

            def prepare_intent(self, **kwargs):
                result = self.wrapped.prepare_intent(**kwargs)
                if self.lose_once:
                    self.lose_once = False
                    raise TimeoutError("simulated lost prepare response after durable commit")
                return result

        uncertain = CommitThenLosePrepareResponse(self.store)
        with self.assertRaisesRegex(TimeoutError, "lost prepare response"):
            uncertain.prepare_intent(
                intent_id="lost-prepare", envelope=envelope,
                expected_sequence=0, expected_hash="",
            )

        self.restart()
        persisted = self.store.read_intent("lost-prepare")
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.state, "PREPARED")
        self.assertEqual(self.store.read_head("lost-prepare-stream"), (0, ""))

        retry = self.store.prepare_intent(
            intent_id="lost-prepare", envelope=envelope,
            expected_sequence=0, expected_hash="",
        )
        self.assertEqual(retry, persisted)
        self.assertEqual(len(self.store.list_prepared("lost-prepare-stream")), 1)

    def test_finalize_response_lost_after_durable_commit_reopens_and_confirms_same_receipt(self):
        envelope = {"intent_id":"lost-finalize","event_id":"lost-finalize",
                    "stream_id":"lost-finalize-stream","sequence":1,
                    "previous_hash":"","event_hash":"d"*64}
        self.store.prepare_intent(
            intent_id="lost-finalize", envelope=envelope,
            expected_sequence=0, expected_hash="",
        )

        class CommitThenLoseFinalizeResponse:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.lose_once = True

            def finalize_intent(self, **kwargs):
                receipt = self.wrapped.finalize_intent(**kwargs)
                if self.lose_once:
                    self.lose_once = False
                    raise TimeoutError("simulated lost finalize response after durable commit")
                return receipt

        uncertain = CommitThenLoseFinalizeResponse(self.store)
        with self.assertRaisesRegex(TimeoutError, "lost finalize response"):
            uncertain.finalize_intent(
                intent_id="lost-finalize", event_hash="d"*64,
            )

        self.restart()
        persisted = self.store.read_intent("lost-finalize")
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.state, "COMMITTED")
        self.assertEqual(self.store.read_head("lost-finalize-stream"), (1, "d"*64))

        receipt = self.store.finalize_intent(
            intent_id="lost-finalize", event_hash="d"*64,
        )
        self.assertEqual(
            receipt,
            AuditAppendWitnessReceipt(
                "lost-finalize", "lost-finalize-stream", 1, "d"*64, "COMMITTED", 2,
            ),
        )
        self.assertEqual(self.store.read_head("lost-finalize-stream"), (1, "d"*64))

    def test_concurrent_writers_on_separate_connections_have_one_stream_winner(self):
        first_envelope = {"intent_id":"race-1","event_id":"race-1","stream_id":"shared-stream",
                          "sequence":1,"previous_hash":"","event_hash":"1"*64}
        second_envelope = {"intent_id":"race-2","event_id":"race-2","stream_id":"shared-stream",
                           "sequence":1,"previous_hash":"","event_hash":"2"*64}
        envelopes = (first_envelope, second_envelope)

        def prepare(envelope):
            connection = sqlite3.connect(self.path, timeout=10)
            try:
                store = SQLiteDurableTestAuditAppendWitnessStore(connection)
                store.prepare_intent(
                    intent_id=envelope["intent_id"], envelope=envelope,
                    expected_sequence=0, expected_hash="",
                )
                return ("accepted", envelope["intent_id"])
            except AuditWitnessConflict:
                return ("conflict", envelope["intent_id"])
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(prepare, envelopes))

        self.assertCountEqual([state for state, _ in results], ["accepted", "conflict"])
        winner = next(intent_id for state, intent_id in results if state == "accepted")
        reader = sqlite3.connect(self.path)
        try:
            persisted = SQLiteDurableTestAuditAppendWitnessStore(reader)
            self.assertEqual(len(persisted.list_prepared("shared-stream")), 1)
            self.assertEqual(persisted.list_prepared("shared-stream")[0].intent_id, winner)
            self.assertEqual(persisted.read_head("shared-stream"), (0, ""))
        finally:
            reader.close()

    def test_concurrent_finalize_on_separate_connections_advances_head_once(self):
        envelope = {"intent_id":"race-finalize","event_id":"race-finalize",
                    "stream_id":"finalize-stream","sequence":1,
                    "previous_hash":"","event_hash":"f"*64}
        self.store.prepare_intent(
            intent_id="race-finalize", envelope=envelope,
            expected_sequence=0, expected_hash="",
        )

        def finalize(_):
            connection = sqlite3.connect(self.path, timeout=10)
            try:
                store = SQLiteDurableTestAuditAppendWitnessStore(connection)
                return store.finalize_intent(
                    intent_id="race-finalize", event_hash="f"*64,
                )
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=8) as pool:
            receipts = list(pool.map(finalize, range(16)))

        self.assertTrue(all(receipt == receipts[0] for receipt in receipts))
        self.assertEqual(receipts[0].state, "COMMITTED")
        reader = sqlite3.connect(self.path)
        try:
            persisted = SQLiteDurableTestAuditAppendWitnessStore(reader)
            self.assertEqual(persisted.read_head("finalize-stream"), (1, "f"*64))
            self.assertEqual(persisted.read_intent("race-finalize").state, "COMMITTED")
            self.assertEqual(persisted.list_prepared("finalize-stream"), ())
        finally:
            reader.close()


    def test_concurrent_writers_on_distinct_streams_keep_independent_heads(self):
        envelopes = (
            {"intent_id":"stream-a-1","event_id":"stream-a-1","stream_id":"stream-a",
             "sequence":1,"previous_hash":"","event_hash":"a"*64},
            {"intent_id":"stream-b-1","event_id":"stream-b-1","stream_id":"stream-b",
             "sequence":1,"previous_hash":"","event_hash":"b"*64},
        )

        def prepare(envelope):
            connection = sqlite3.connect(self.path, timeout=10)
            try:
                store = SQLiteDurableTestAuditAppendWitnessStore(connection)
                store.prepare_intent(
                    intent_id=envelope["intent_id"], envelope=envelope,
                    expected_sequence=0, expected_hash="",
                )
                return "accepted"
            except AuditWitnessConflict:
                return "conflict"
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(prepare, envelopes))

        self.assertEqual(results, ["accepted", "accepted"])

        def finalize(envelope):
            connection = sqlite3.connect(self.path, timeout=10)
            try:
                store = SQLiteDurableTestAuditAppendWitnessStore(connection)
                return store.finalize_intent(
                    intent_id=envelope["intent_id"], event_hash=envelope["event_hash"],
                )
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            receipts = list(pool.map(finalize, envelopes))
        self.assertTrue(all(receipt.state == "COMMITTED" for receipt in receipts))

        reader = sqlite3.connect(self.path)
        try:
            store = SQLiteDurableTestAuditAppendWitnessStore(reader)
            self.assertEqual(store.read_head("stream-a"), (1, "a"*64))
            self.assertEqual(store.read_head("stream-b"), (1, "b"*64))
            self.assertEqual(store.list_prepared("stream-a"), ())
            self.assertEqual(store.list_prepared("stream-b"), ())
        finally:
            reader.close()




if __name__ == "__main__":
    unittest.main()
