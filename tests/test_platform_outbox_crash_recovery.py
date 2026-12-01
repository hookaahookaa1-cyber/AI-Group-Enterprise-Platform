"""File-backed SQLite outbox crash/restart contract tests.

These tests exercise process-boundary recovery semantics, not production database
HA, filesystem durability guarantees, or exactly-once external side effects.
"""
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ai_group_platform.events import EventEnvelope, EventStatus, SQLiteEventOutbox


class PlatformOutboxCrashRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "platform.sqlite3"
        self.now = datetime(2026, 11, 30, 10, 0, tzinfo=timezone.utc)

    def connect(self):
        return sqlite3.connect(self.path)

    def event(self, *, event_id="event-crash-1", payload=None):
        return EventEnvelope(
            event_id=event_id,
            event_type="tia.trade.opportunity.detected",
            business_id="BUS-CRASH-1",
            payload=payload or {"opportunity_ref": "OPP-1"},
            correlation_id="corr-crash-1",
            occurred_at=self.now,
        )

    def test_committed_event_survives_restart_and_publish_remains_idempotent(self):
        first_db = self.connect()
        first = SQLiteEventOutbox(first_db, lease_seconds=10)
        event = self.event()
        self.assertTrue(first.publish(event, idempotency_key="opportunity:OPP-1", available_at=self.now))
        first_db.close()

        restarted_db = self.connect()
        restarted = SQLiteEventOutbox(restarted_db, lease_seconds=10)
        duplicate = self.event(event_id="different-event-id")
        self.assertFalse(restarted.publish(duplicate, idempotency_key="opportunity:OPP-1"))
        claimed = restarted.claim(now=self.now)
        self.assertEqual(len(claimed), 1)
        self.assertEqual(claimed[0].envelope.event_id, "event-crash-1")
        self.assertTrue(restarted.acknowledge(
            "event-crash-1", claimed[0].claim_token, now=self.now,
        ))
        restarted_db.close()

        final_db = self.connect()
        final = SQLiteEventOutbox(final_db)
        self.assertEqual(final.get("event-crash-1").status, EventStatus.ACKNOWLEDGED)
        final_db.close()

    def test_uncommitted_business_write_and_outbox_publish_disappear_after_connection_loss(self):
        db = self.connect()
        outbox = SQLiteEventOutbox(db)
        db.execute("CREATE TABLE business_records(record_id TEXT PRIMARY KEY)")
        db.commit()

        # Simulate process termination after both writes but before COMMIT.
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO business_records VALUES(?)", ("BIZ-UNCOMMITTED",))
        outbox.publish(self.event(), idempotency_key="atomic:uncommitted", commit=False)
        db.close()  # SQLite rolls back the open transaction on connection close.

        recovered_db = self.connect()
        recovered = SQLiteEventOutbox(recovered_db)
        self.assertEqual(
            recovered_db.execute("SELECT COUNT(*) FROM business_records").fetchone()[0], 0,
        )
        self.assertIsNone(recovered.get("event-crash-1"))
        recovered_db.close()

    def test_worker_crash_after_claim_recovers_lease_after_restart(self):
        first_db = self.connect()
        first = SQLiteEventOutbox(
            first_db, max_attempts=3, base_backoff_seconds=2, lease_seconds=10,
        )
        first.publish(self.event(), idempotency_key="worker:crash", available_at=self.now)
        original_claim = first.claim(now=self.now)[0]
        first_db.close()  # Worker disappears without ack/retry.

        restart_db = self.connect()
        restarted = SQLiteEventOutbox(
            restart_db, max_attempts=3, base_backoff_seconds=2, lease_seconds=10,
        )
        before_expiry = restarted.claim(now=self.now + timedelta(seconds=9))
        self.assertEqual(before_expiry, [])
        after_expiry = restarted.claim(now=self.now + timedelta(seconds=10))
        # Lease expiry increments attempts and schedules the bounded backoff.
        self.assertEqual(after_expiry, [])
        pending = restarted.get("event-crash-1")
        self.assertEqual(pending.status, EventStatus.PENDING)
        self.assertEqual(pending.attempts, 1)
        self.assertEqual(pending.available_at, self.now + timedelta(seconds=12))

        recovered_claim = restarted.claim(now=self.now + timedelta(seconds=12))[0]
        self.assertNotEqual(recovered_claim.claim_token, original_claim.claim_token)
        self.assertFalse(restarted.acknowledge(
            "event-crash-1", original_claim.claim_token,
            now=self.now + timedelta(seconds=12),
        ))
        self.assertTrue(restarted.acknowledge(
            "event-crash-1", recovered_claim.claim_token,
            now=self.now + timedelta(seconds=12),
        ))
        restart_db.close()

    def test_crash_after_external_handler_before_ack_is_at_least_once_delivery(self):
        first_db = self.connect()
        first = SQLiteEventOutbox(first_db, lease_seconds=5)
        first.publish(self.event(), idempotency_key="handler:before-ack", available_at=self.now)
        first_delivery = first.claim(now=self.now)[0]
        # The external handler may have completed, but no durable ack was recorded.
        first_db.close()

        restart_db = self.connect()
        restarted = SQLiteEventOutbox(restart_db, lease_seconds=5)
        redelivery = restarted.claim(now=self.now + timedelta(seconds=5) )
        self.assertEqual(redelivery, [])  # Expiry first applies retry backoff.
        second_delivery = restarted.claim(now=self.now + timedelta(seconds=7))[0]
        self.assertEqual(second_delivery.envelope.event_id, first_delivery.envelope.event_id)
        self.assertNotEqual(second_delivery.claim_token, first_delivery.claim_token)
        # Same stable event identity enables a downstream idempotency key.
        self.assertEqual(second_delivery.envelope.event_id, "event-crash-1")
        restart_db.close()


if __name__ == "__main__":
    unittest.main()
