import sqlite3
import unittest
import os
import tempfile
from datetime import datetime, timezone, timedelta

from ai_group_platform.consumer_uow import SQLiteConsumerUnitOfWorkFactory
from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox, EventStatus
from ai_group_platform.inbox import SQLiteConsumerInbox
from ai_group_platform.worker import EventWorker
from ai_group_platform.health import HealthRegistry, HealthState, MetricRegistry
from ai_group_platform.worker import WorkerHeartbeatTracker, SQLiteWorkerHeartbeatStore
from ai_group_platform.worker_probe import WorkerHeartbeatHealthProbe


class EffectsRepository:
    def __init__(self, connection):
        self.connection = connection

    def add(self, event):
        self.connection.execute("INSERT INTO effects(event_id) VALUES(?)", (event.event_id,))


class AckOnceFailOutbox(SQLiteEventOutbox):
    def __init__(self, db, **kwargs):
        super().__init__(db, **kwargs)
        self.fail_next_ack = True

    def acknowledge(self, event_id, claim_token, *, now=None):
        if self.fail_next_ack:
            self.fail_next_ack = False
            return False
        return super().acknowledge(event_id, claim_token, now=now)


class EventWorkerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.outbox = SQLiteEventOutbox(self.db, max_attempts=3, base_backoff_seconds=0, lease_seconds=10)
        self.db.execute("CREATE TABLE effects(id INTEGER PRIMARY KEY,event_id TEXT NOT NULL)")
        self.repository = EffectsRepository(self.db)
        factory = SQLiteConsumerUnitOfWorkFactory(self.db, repositories={"effects": self.repository})
        self.inbox = SQLiteConsumerInbox(self.db, unit_of_work_factory=factory)
        self.event = EventEnvelope("trade.opportunity.created", "TIA", {"id": "OP-1"}, "corr-1")
        self.now = datetime(2026, 11, 27, tzinfo=timezone.utc)
        self.outbox.publish(self.event, idempotency_key="create:OP-1", available_at=self.now)

    def tearDown(self):
        self.db.close()

    def handler(self, unit_of_work, event):
        unit_of_work.repository("effects").add(event)

    def test_worker_heartbeat_reports_never_run_fresh_and_stale_states(self):
        heartbeat = WorkerHeartbeatTracker()
        health = HealthRegistry()
        probe = WorkerHeartbeatHealthProbe(heartbeat, health, max_age_seconds=30)
        before = probe.check(now=self.now)
        self.assertEqual(before.snapshot.state, HealthState.DEGRADED)
        self.assertEqual(before.snapshot.checks[0].reason_code, "WORKER_NOT_RUN")
        worker = EventWorker("scoring", self.outbox, self.inbox,
                             {"trade.opportunity.created": self.handler}, heartbeat=heartbeat)
        worker.run_once(now=self.now)
        fresh = probe.check(now=self.now + timedelta(seconds=30))
        self.assertEqual(fresh.snapshot.state, HealthState.HEALTHY)
        self.assertEqual(fresh.completed_runs, 1)
        stale = probe.check(now=self.now + timedelta(seconds=31))
        self.assertEqual(stale.snapshot.state, HealthState.UNHEALTHY)
        self.assertEqual(stale.snapshot.checks[0].reason_code, "WORKER_HEARTBEAT_STALE")

    def test_sqlite_heartbeat_survives_connection_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "heartbeat.sqlite")
            first_db = sqlite3.connect(path)
            first = SQLiteWorkerHeartbeatStore(first_db, "worker-a")
            worker = EventWorker("worker-a", self.outbox, self.inbox, {}, heartbeat=first)
            # Use a genuinely empty queue on the same persistent database.
            first_db.execute("DELETE FROM platform_event_outbox")
            first_db.commit()
            worker.run_once(now=self.now)
            self.assertEqual(first.snapshot().completed_runs, 1)
            first_db.close()
            second_db = sqlite3.connect(path)
            second = SQLiteWorkerHeartbeatStore(second_db, "worker-a")
            snapshot = second.snapshot()
            self.assertEqual(snapshot.completed_runs, 1)
            self.assertEqual(snapshot.last_completed_at, self.now)
            self.assertEqual(snapshot.last_claimed, 0)
            second_db.close()

    def test_sqlite_heartbeat_isolated_by_worker_id(self):
        store = SQLiteWorkerHeartbeatStore(self.db, "worker-a")
        self.assertIsNone(store.snapshot().last_completed_at)
        self.assertEqual(SQLiteWorkerHeartbeatStore(self.db, "worker-b").snapshot().completed_runs, 0)

    def test_worker_heartbeat_records_empty_successful_poll(self):
        db = sqlite3.connect(":memory:")
        outbox = SQLiteEventOutbox(db)
        inbox = SQLiteConsumerInbox(db)
        heartbeat = WorkerHeartbeatTracker()
        worker = EventWorker("scoring", outbox, inbox, {}, heartbeat=heartbeat)
        worker.run_once(now=self.now)
        worker.run_once(now=self.now + timedelta(seconds=1))
        self.assertEqual(heartbeat.snapshot().completed_runs, 2)
        self.assertEqual(heartbeat.snapshot().last_claimed, 0)
        db.close()

    def test_worker_processes_and_acknowledges_one_batch(self):
        metrics = MetricRegistry()
        worker = EventWorker("scoring", self.outbox, self.inbox,
                             {"trade.opportunity.created": self.handler}, metrics=metrics)
        result = worker.run_once(now=self.now)
        self.assertEqual((result.claimed, result.acknowledged), (1, 1))
        self.assertEqual(self.outbox.get(self.event.event_id).status, EventStatus.ACKNOWLEDGED)
        self.assertEqual(worker.run_once(now=self.now).claimed, 0)
        snapshot = metrics.snapshot()
        self.assertEqual(sum(snapshot["counters"].values()), 2)

    def test_handler_failure_is_retried_then_succeeds(self):
        calls = {"count": 0}
        def flaky(unit_of_work, event):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("sensitive exception text must not be stored")
            self.handler(unit_of_work, event)
        worker = EventWorker("scoring", self.outbox, self.inbox,
                             {"trade.opportunity.created": flaky})
        first = worker.run_once(now=self.now)
        self.assertEqual(first.retried, 1)
        self.assertEqual(self.outbox.get(self.event.event_id).last_error, "HANDLER_ERROR")
        second = worker.run_once(now=self.now + timedelta(seconds=1))
        self.assertEqual(second.acknowledged, 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0], 1)

    def test_missing_handler_is_retried_without_exposing_payload(self):
        worker = EventWorker("scoring", self.outbox, self.inbox, {})
        result = worker.run_once(now=self.now)
        self.assertEqual(result.retried, 1)
        self.assertEqual(self.outbox.get(self.event.event_id).last_error, "NO_HANDLER")

    def test_retry_exhaustion_moves_event_to_dead_letter(self):
        db = sqlite3.connect(":memory:")
        outbox = SQLiteEventOutbox(db, max_attempts=1, base_backoff_seconds=0, lease_seconds=10)
        inbox = SQLiteConsumerInbox(db)
        event = EventEnvelope("bad.event", "TIA", {}, "corr-bad")
        outbox.publish(event, idempotency_key="bad:1", available_at=self.now)
        worker = EventWorker("scoring", outbox, inbox,
                             {"bad.event": lambda uow, e: (_ for _ in ()).throw(RuntimeError())})
        result = worker.run_once(now=self.now)
        self.assertEqual(result.dead_lettered, 1)
        self.assertEqual(outbox.get(event.event_id).status, EventStatus.DEAD_LETTER)
        db.close()

    def test_inbox_prevents_duplicate_effect_after_acknowledgement_loss(self):
        db = sqlite3.connect(":memory:")
        outbox = AckOnceFailOutbox(db, max_attempts=3, base_backoff_seconds=0, lease_seconds=10)
        db.execute("CREATE TABLE effects(id INTEGER PRIMARY KEY,event_id TEXT NOT NULL)")
        repository = EffectsRepository(db)
        factory = SQLiteConsumerUnitOfWorkFactory(db, repositories={"effects": repository})
        inbox = SQLiteConsumerInbox(db, unit_of_work_factory=factory)
        event = EventEnvelope("trade.opportunity.created", "TIA", {}, "corr-2")
        outbox.publish(event, idempotency_key="once", available_at=self.now)
        worker = EventWorker("scoring", outbox, inbox,
                             {"trade.opportunity.created": self.handler_for(repository)})
        first = worker.run_once(now=self.now)
        self.assertEqual(first.stale_claims, 1)
        second = worker.run_once(now=self.now + timedelta(seconds=11))
        self.assertEqual(second.duplicate_skipped, 1)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM effects").fetchone()[0], 1)
        self.assertEqual(outbox.get(event.event_id).status, EventStatus.ACKNOWLEDGED)
        db.close()

    @staticmethod
    def handler_for(repository):
        return lambda unit_of_work, event: unit_of_work.repository("effects").add(event)


if __name__ == "__main__":
    unittest.main()
