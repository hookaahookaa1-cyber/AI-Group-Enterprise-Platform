"""Adversarial provider-neutral audit witness contract tests.

These tests exercise the current protocol boundary with the in-memory witness
conformance double. They do not establish independent durability,
authenticated receipts, or production adapter conformance.
"""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from group_foundation.models import Scope
from group_operating_systems.tools.audit import SQLiteGroupToolAuditSink
from group_operating_systems.tools.audit_witness import (
    AuditAppendWitnessCoordinator,
    AuditWitnessConflict,
    AuditWitnessUnavailable,
    InMemoryAuditAppendWitnessStore,
)


class _AllowTestAuthorizer:
    def authorize(self, context, *, operation, event):
        if context != "trusted-test-context":
            raise PermissionError("untrusted context")

    def authorize_envelope(self, context, *, operation, envelope):
        if context != "trusted-test-context":
            raise PermissionError("untrusted context")


class AuditWitnessAdversarialContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "audit.sqlite3"
        self.backup_path = Path(self.temp.name) / "audit-before-append.sqlite3"
        self.db = sqlite3.connect(self.db_path)
        self.addCleanup(lambda: self.db.close() if self.db else None)
        self.clock = lambda: datetime(2026, 12, 2, 10, tzinfo=timezone.utc)
        self.sink = SQLiteGroupToolAuditSink(self.db, clock=self.clock)
        self.witness = InMemoryAuditAppendWitnessStore()
        self.coordinator = AuditAppendWitnessCoordinator(
            self.sink, self.witness, _AllowTestAuthorizer(),
        )
        self.context = "trusted-test-context"

    def make_event(self, task_id: str, group_id: str = "G-CONFORMANCE"):
        return self.sink.prepare_attempt(
            principal_id="P-TEST",
            employee_id="EMP-TEST",
            task_id=task_id,
            correlation_id="corr:" + task_id,
            scope=Scope(group_id, company_id="C-TEST", business_id="B-TEST"),
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:" + task_id,
            payload_digest="d" * 64,
            outcome="completed",
            approval_ref=None,
        )

    def reopen_local_database(self):
        self.db.close()
        self.db = sqlite3.connect(self.db_path)
        self.sink = SQLiteGroupToolAuditSink(self.db, clock=self.clock)
        self.coordinator = AuditAppendWitnessCoordinator(
            self.sink, self.witness, _AllowTestAuthorizer(),
        )

    def test_local_database_backup_rollback_cannot_advance_past_witness_high_water(self):
        # Capture a valid local database before the first witnessed append.
        self.db.commit()
        backup = sqlite3.connect(self.backup_path)
        self.db.backup(backup)
        backup.close()

        first = self.make_event("TASK-BEFORE-ROLLBACK")
        first_receipt = self.coordinator.append(self.context, first)
        self.assertEqual(first_receipt.state, "COMMITTED")
        self.assertEqual(self.witness.read_head(first.stream_id), (1, first.event_hash))

        # Restore the older local copy while retaining the independent witness state.
        self.db.close()
        shutil.copy2(self.backup_path, self.db_path)
        self.db = sqlite3.connect(self.db_path)
        self.sink = SQLiteGroupToolAuditSink(self.db, clock=self.clock)
        self.coordinator = AuditAppendWitnessCoordinator(
            self.sink, self.witness, _AllowTestAuthorizer(),
        )
        replay = self.make_event("TASK-AFTER-ROLLBACK")
        with self.assertRaises(AuditWitnessConflict):
            self.coordinator.append(self.context, replay)

        # The stale local copy must not overwrite or rewind the witness high-water mark.
        self.assertEqual(self.witness.read_head(first.stream_id), (1, first.event_hash))
        self.assertEqual(self.sink.chain_head(), (0, ""))

    def test_witness_intent_scope_mutation_is_rejected_as_replay_mismatch(self):
        event = self.make_event("TASK-SCOPE-BOUND")
        self.witness.prepare_intent(
            intent_id=event.event_id,
            envelope=event.canonical_envelope(),
            expected_sequence=0,
            expected_hash="",
        )
        changed = dict(event.canonical_envelope())
        changed["group_id"] = "G-ATTACKER"
        with self.assertRaises(AuditWitnessConflict):
            self.witness.prepare_intent(
                intent_id=event.event_id,
                envelope=changed,
                expected_sequence=0,
                expected_hash="",
            )
        self.assertEqual(self.sink.chain_head(), (0, ""))

    def test_truncated_witness_head_blocks_next_append(self):
        first = self.make_event("TASK-WITNESS-HEAD-1")
        self.coordinator.append(self.context, first)
        self.assertEqual(self.witness.read_head(first.stream_id), (1, first.event_hash))

        # Simulate a witness history rollback/truncation in the test double.
        self.witness._heads[first.stream_id] = (0, "")
        second = self.make_event("TASK-WITNESS-HEAD-2")
        with self.assertRaises(AuditWitnessConflict):
            self.coordinator.append(self.context, second)
        self.assertEqual(self.sink.chain_head(), (1, first.event_hash))

    def test_tampered_prepared_envelope_fails_closed_before_local_append(self):
        event = self.make_event("TASK-TAMPERED-ENVELOPE")
        self.witness.prepare_intent(
            intent_id=event.event_id,
            envelope=event.canonical_envelope(),
            expected_sequence=0,
            expected_hash="",
        )
        original = self.witness._intents[event.event_id]
        from dataclasses import replace
        self.witness._intents[event.event_id] = replace(
            original,
            envelope_json=original.envelope_json.replace(
                '"group_id":"G-CONFORMANCE"', '"group_id":"G-TAMPERED"',
            ),
        )
        with self.assertRaises(AuditWitnessConflict):
            self.coordinator.append(self.context, event)
        self.assertEqual(self.sink.chain_head(), (0, ""))

    def test_cross_group_events_remain_bound_to_the_reference_global_chain(self):
        first = self.make_event("TASK-GROUP-A", group_id="G-STREAM-A")
        second = self.make_event("TASK-GROUP-B", group_id="G-STREAM-B")

        # The current reference sink is one global row-order chain, not
        # independently sequenced per-group streams.
        self.assertEqual(first.stream_id, second.stream_id)
        self.coordinator.append(self.context, first)
        with self.assertRaises(AuditWitnessConflict):
            self.witness.prepare_intent(
                intent_id=second.event_id,
                envelope=second.canonical_envelope(),
                expected_sequence=0,
                expected_hash="",
            )

        accepted = self.witness.prepare_intent(
            intent_id=second.event_id,
            envelope=second.canonical_envelope(),
            expected_sequence=1,
            expected_hash=first.event_hash,
        )
        self.assertEqual(accepted.envelope()["group_id"], "G-STREAM-B")
        self.assertEqual(self.witness.read_head(first.stream_id), (1, first.event_hash))

    def test_witness_unavailable_during_recovery_does_not_complete_local_outbox(self):
        event = self.make_event("TASK-WITNESS-OUTAGE")
        self.sink.stage_prepared_event(event)

        class UnavailableWitness(InMemoryAuditAppendWitnessStore):
            def prepare_intent(self, **kwargs):
                raise TimeoutError("simulated witness outage")

        unavailable = UnavailableWitness()
        coordinator = AuditAppendWitnessCoordinator(
            self.sink, unavailable, _AllowTestAuthorizer(),
        )
        with self.assertRaises(AuditWitnessUnavailable):
            coordinator.reconcile_outbox(self.context, event.stream_id)

        self.assertEqual(self.sink.chain_head(), (0, ""))
        self.assertEqual(
            self.sink.list_outbox_events(event.stream_id, include_completed=True)[0][1],
            "PENDING_WITNESS",
        )


if __name__ == "__main__":
    unittest.main()
