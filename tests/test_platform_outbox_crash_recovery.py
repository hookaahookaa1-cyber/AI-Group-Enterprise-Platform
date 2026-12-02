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


    def test_constructor_rejects_caller_transaction_before_schema_or_row_factory_change(self):
        db = self.connect()
        try:
            db.execute("CREATE TABLE sentinel(value TEXT)")
            db.execute("INSERT INTO sentinel VALUES('preserve')")
            self.assertTrue(db.in_transaction)
            original_row_factory = db.row_factory

            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                SQLiteEventOutbox(db)

            self.assertTrue(db.in_transaction)
            self.assertIs(db.row_factory, original_row_factory)
            self.assertIsNone(db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='platform_event_outbox'"
            ).fetchone())
            self.assertEqual(db.execute("SELECT value FROM sentinel").fetchone()[0], "preserve")
            db.rollback()
        finally:
            db.close()

    def test_constructor_rolls_back_schema_when_commit_is_cancelled(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_next_commit = False

            def commit(self):
                if self.cancel_next_commit:
                    self.cancel_next_commit = False
                    raise SimulatedCancellation("cancel outbox schema commit")
                return super().commit()

        db = sqlite3.connect(self.path, factory=InterruptibleConnection)
        try:
            original_row_factory = db.row_factory
            db.cancel_next_commit = True
            with self.assertRaisesRegex(SimulatedCancellation, "schema commit"):
                SQLiteEventOutbox(db)

            self.assertFalse(db.in_transaction)
            self.assertIs(db.row_factory, original_row_factory)
            self.assertIsNone(db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='platform_event_outbox'"
            ).fetchone())
        finally:
            db.close()

    def test_outbox_transaction_rolls_back_on_base_exception(self):
        class SimulatedCancellation(BaseException):
            pass

        db = self.connect()
        try:
            outbox = SQLiteEventOutbox(db)
            db.execute("CREATE TABLE business_records(record_id TEXT PRIMARY KEY)")
            db.commit()

            with self.assertRaisesRegex(SimulatedCancellation, "cancel business transaction"):
                with outbox.transaction():
                    db.execute("INSERT INTO business_records VALUES(?)", ("BIZ-CANCELLED",))
                    raise SimulatedCancellation("cancel business transaction")

            self.assertFalse(db.in_transaction)
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM business_records").fetchone()[0],
                0,
            )
        finally:
            db.close()

    def test_publish_owned_rollback_and_caller_owned_cancellation_semantics(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_next_commit = False
            cancel_outbox_insert = False

            def commit(self):
                if self.cancel_next_commit:
                    self.cancel_next_commit = False
                    raise SimulatedCancellation("cancel outbox publish commit")
                return super().commit()

            def execute(self, sql, parameters=()):
                if self.cancel_outbox_insert and "INSERT OR IGNORE INTO platform_event_outbox" in sql:
                    self.cancel_outbox_insert = False
                    raise SimulatedCancellation("cancel caller-owned publish")
                return super().execute(sql, parameters)

        db = sqlite3.connect(self.path, factory=InterruptibleConnection)
        try:
            outbox = SQLiteEventOutbox(db)
            db.cancel_next_commit = True
            with self.assertRaisesRegex(SimulatedCancellation, "publish commit"):
                outbox.publish(self.event(), idempotency_key="publish:owned")
            self.assertFalse(db.in_transaction)
            self.assertIsNone(outbox.get("event-crash-1"))

            db.execute("CREATE TABLE caller_sentinel(value TEXT)")
            db.commit()
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO caller_sentinel VALUES('caller-owned')")
            db.cancel_outbox_insert = True
            with self.assertRaisesRegex(SimulatedCancellation, "caller-owned publish"):
                outbox.publish(
                    self.event(event_id="event-caller-owned"),
                    idempotency_key="publish:caller-owned",
                    commit=False,
                )
            self.assertTrue(db.in_transaction)
            self.assertEqual(
                db.execute("SELECT value FROM caller_sentinel").fetchone()[0],
                "caller-owned",
            )
            self.assertIsNone(outbox.get("event-caller-owned"))
            db.rollback()
            self.assertEqual(db.execute("SELECT COUNT(*) FROM caller_sentinel").fetchone()[0], 0)
        finally:
            db.close()

    def test_claim_rolls_back_on_base_exception_and_rejects_caller_transaction(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_claim_update = False

            def execute(self, sql, parameters=()):
                if self.cancel_claim_update and "UPDATE platform_event_outbox SET status=?" in sql:
                    self.cancel_claim_update = False
                    raise SimulatedCancellation("cancel claim update")
                return super().execute(sql, parameters)

        db = sqlite3.connect(self.path, factory=InterruptibleConnection)
        try:
            outbox = SQLiteEventOutbox(db)
            outbox.publish(self.event(), idempotency_key="claim:cancel", available_at=self.now)
            db.cancel_claim_update = True
            with self.assertRaisesRegex(SimulatedCancellation, "claim update"):
                outbox.claim(now=self.now)
            self.assertFalse(db.in_transaction)
            self.assertEqual(outbox.get("event-crash-1").status, EventStatus.PENDING)
            self.assertIsNone(outbox.get("event-crash-1").claim_token)

            db.execute("BEGIN IMMEDIATE")
            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                outbox.claim(now=self.now)
            self.assertTrue(db.in_transaction)
            db.rollback()
        finally:
            db.close()

    def test_cancel_acknowledge_and_retry_rollback_on_base_exception(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_next_commit = False

            def commit(self):
                if self.cancel_next_commit:
                    self.cancel_next_commit = False
                    raise SimulatedCancellation("cancel outbox state commit")
                return super().commit()

        db = sqlite3.connect(self.path, factory=InterruptibleConnection)
        try:
            outbox = SQLiteEventOutbox(db, max_attempts=3, base_backoff_seconds=0)
            cancel_event = self.event(event_id="event-cancel")
            outbox.publish(cancel_event, idempotency_key="state:cancel", available_at=self.now)
            db.cancel_next_commit = True
            with self.assertRaisesRegex(SimulatedCancellation, "state commit"):
                outbox.cancel(cancel_event.event_id)
            self.assertFalse(db.in_transaction)
            self.assertEqual(outbox.get(cancel_event.event_id).status, EventStatus.PENDING)
            self.assertTrue(outbox.cancel(cancel_event.event_id))
            self.assertEqual(outbox.get(cancel_event.event_id).status, EventStatus.CANCELLED)

            ack_event = self.event(event_id="event-ack")
            outbox.publish(ack_event, idempotency_key="state:ack", available_at=self.now)
            ack_claim = outbox.claim(now=self.now)[0]
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                outbox.acknowledge(ack_event.event_id, ack_claim.claim_token, now=self.now)
            self.assertTrue(db.in_transaction)
            db.rollback()
            db.cancel_next_commit = True
            with self.assertRaisesRegex(SimulatedCancellation, "state commit"):
                outbox.acknowledge(ack_event.event_id, ack_claim.claim_token, now=self.now)
            self.assertFalse(db.in_transaction)
            self.assertEqual(outbox.get(ack_event.event_id).status, EventStatus.IN_FLIGHT)
            self.assertTrue(outbox.acknowledge(ack_event.event_id, ack_claim.claim_token, now=self.now))

            retry_event = self.event(event_id="event-retry")
            outbox.publish(retry_event, idempotency_key="state:retry", available_at=self.now)
            retry_claim = outbox.claim(now=self.now)[0]
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                outbox.retry(
                    retry_event.event_id, claim_token=retry_claim.claim_token,
                    error_code="FIXTURE_FAILURE", now=self.now,
                )
            self.assertTrue(db.in_transaction)
            db.rollback()
            db.cancel_next_commit = True
            with self.assertRaisesRegex(SimulatedCancellation, "state commit"):
                outbox.retry(
                    retry_event.event_id, claim_token=retry_claim.claim_token,
                    error_code="FIXTURE_FAILURE", now=self.now,
                )
            self.assertFalse(db.in_transaction)
            delivery = outbox.get(retry_event.event_id)
            self.assertEqual(delivery.status, EventStatus.IN_FLIGHT)
            self.assertEqual(delivery.attempts, 0)
            self.assertEqual(
                outbox.retry(
                    retry_event.event_id, claim_token=retry_claim.claim_token,
                    error_code="FIXTURE_FAILURE", now=self.now,
                ),
                EventStatus.PENDING,
            )
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
