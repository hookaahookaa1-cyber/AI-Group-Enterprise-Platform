import runpy
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

from ai_group_platform.backup import SQLiteBackupManager
from ai_group_platform.consumer_uow import SQLiteConsumerUnitOfWorkFactory
from ai_group_platform.events import EventEnvelope, EventStatus, SQLiteEventOutbox
from ai_group_platform.inbox import SQLiteConsumerInbox
from ai_group_platform.broker import BrokerPublishReceipt, OutboxRelay
from ai_group_platform.worker import EventWorker


class SideEffectRepository:
    def __init__(self, connection):
        self.connection = connection

    def record(self, event):
        self.connection.execute(
            "INSERT INTO acceptance_effects(event_id, business_id) VALUES (?, ?)",
            (event.event_id, event.business_id),
        )


class AckLostOutbox(SQLiteEventOutbox):
    def __init__(self, connection, **kwargs):
        super().__init__(connection, **kwargs)
        self.fail_ack_once = True

    def acknowledge(self, event_id, claim_token, *, now=None):
        if self.fail_ack_once:
            self.fail_ack_once = False
            return False
        return super().acknowledge(event_id, claim_token, now=now)


class IdempotentFakeBroker:
    def __init__(self):
        self.messages = {}
        self.duplicate_publications = 0

    def publish(self, envelope, *, message_id):
        if message_id in self.messages:
            self.duplicate_publications += 1
            duplicate = True
        else:
            self.messages[message_id] = envelope
            duplicate = False
        return BrokerPublishReceipt(message_id, datetime.now(timezone.utc), duplicate)


class Phase6FailureInjectionAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.now = datetime(2026, 11, 27, 13, tzinfo=timezone.utc)

    def tearDown(self):
        self.temp.cleanup()

    def _open_database(self, name):
        connection = sqlite3.connect(self.root / name)
        connection.execute(
            "CREATE TABLE IF NOT EXISTS acceptance_effects("
            "event_id TEXT PRIMARY KEY,business_id TEXT NOT NULL)"
        )
        connection.commit()
        return connection

    @staticmethod
    def _event(event_id):
        return EventEnvelope(
            "phase6.acceptance", "B-1", {"operation": "inject-failure"},
            f"corr:{event_id}", event_id=event_id,
            occurred_at=datetime(2026, 11, 27, 13, tzinfo=timezone.utc),
        )

    def _worker(self, connection, outbox, repository, handler):
        factory = SQLiteConsumerUnitOfWorkFactory(
            connection, repositories={"effects": repository},
        )
        inbox = SQLiteConsumerInbox(connection, unit_of_work_factory=factory)
        return EventWorker("phase6-acceptance", outbox, inbox, {
            "phase6.acceptance": handler,
        }), inbox

    def test_handler_failure_rolls_back_effect_and_inbox_then_recovers_after_restart(self):
        path = "handler-failure.sqlite"
        db = self._open_database(path)
        outbox = SQLiteEventOutbox(db, max_attempts=3, base_backoff_seconds=0, lease_seconds=5)
        event = self._event("evt-handler-recovery")
        outbox.publish(event, idempotency_key="handler-recovery", available_at=self.now)
        repository = SideEffectRepository(db)
        calls = {"count": 0}

        def fail_once(unit_of_work, envelope):
            unit_of_work.repository("effects").record(envelope)
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("injected failure after repository write")

        worker, inbox = self._worker(db, outbox, repository, fail_once)
        first = worker.run_once(now=self.now)
        self.assertEqual(1, first.retried)
        self.assertEqual(0, db.execute("SELECT COUNT(*) FROM acceptance_effects").fetchone()[0])
        self.assertFalse(inbox.was_processed("phase6-acceptance", event.event_id))
        db.close()

        recovered = self._open_database(path)
        recovered_outbox = SQLiteEventOutbox(
            recovered, max_attempts=3, base_backoff_seconds=0, lease_seconds=5,
        )
        recovered_repository = SideEffectRepository(recovered)

        def succeed(unit_of_work, envelope):
            unit_of_work.repository("effects").record(envelope)

        recovered_worker, recovered_inbox = self._worker(
            recovered, recovered_outbox, recovered_repository, succeed,
        )
        second = recovered_worker.run_once(now=self.now + timedelta(seconds=1))
        self.assertEqual(1, second.acknowledged)
        self.assertTrue(recovered_inbox.was_processed("phase6-acceptance", event.event_id))
        self.assertEqual(1, recovered.execute("SELECT COUNT(*) FROM acceptance_effects").fetchone()[0])
        recovered.close()

    def test_ack_loss_after_commit_recovers_without_duplicate_business_effect(self):
        path = "ack-loss.sqlite"
        db = self._open_database(path)
        outbox = AckLostOutbox(db, max_attempts=3, base_backoff_seconds=0, lease_seconds=5)
        event = self._event("evt-ack-recovery")
        outbox.publish(event, idempotency_key="ack-recovery", available_at=self.now)
        repository = SideEffectRepository(db)

        def handle(unit_of_work, envelope):
            unit_of_work.repository("effects").record(envelope)

        worker, inbox = self._worker(db, outbox, repository, handle)
        first = worker.run_once(now=self.now)
        self.assertEqual(1, first.stale_claims)
        self.assertTrue(inbox.was_processed("phase6-acceptance", event.event_id))
        self.assertEqual(1, db.execute("SELECT COUNT(*) FROM acceptance_effects").fetchone()[0])
        db.close()

        recovered = self._open_database(path)
        recovered_outbox = SQLiteEventOutbox(
            recovered, max_attempts=3, base_backoff_seconds=0, lease_seconds=5,
        )
        recovered_repository = SideEffectRepository(recovered)
        recovered_worker, recovered_inbox = self._worker(
            recovered, recovered_outbox, recovered_repository, handle,
        )
        second = recovered_worker.run_once(now=self.now + timedelta(seconds=6))
        self.assertEqual(1, second.duplicate_skipped)
        self.assertEqual(1, second.acknowledged)
        self.assertTrue(recovered_inbox.was_processed("phase6-acceptance", event.event_id))
        self.assertEqual(1, recovered.execute("SELECT COUNT(*) FROM acceptance_effects").fetchone()[0])
        self.assertEqual(EventStatus.ACKNOWLEDGED, recovered_outbox.get(event.event_id).status)
        recovered.close()

    def test_broker_acceptance_then_ack_loss_republishes_same_stable_message_id(self):
        path = "broker-ack-loss.sqlite"
        db = sqlite3.connect(self.root / path)
        outbox = AckLostOutbox(db, max_attempts=3, base_backoff_seconds=0, lease_seconds=5)
        event = self._event("evt-broker-replay")
        outbox.publish(event, idempotency_key="broker-replay", available_at=self.now)
        broker = IdempotentFakeBroker()
        relay = OutboxRelay(outbox, broker)

        first = relay.run_once(now=self.now)
        self.assertEqual(1, first.stale_claims)
        self.assertEqual([event.event_id], list(broker.messages))
        db.close()

        recovered = sqlite3.connect(self.root / path)
        recovered_outbox = SQLiteEventOutbox(
            recovered, max_attempts=3, base_backoff_seconds=0, lease_seconds=5,
        )
        second = OutboxRelay(recovered_outbox, broker).run_once(
            now=self.now + timedelta(seconds=6),
        )
        self.assertEqual(1, second.published)
        self.assertEqual(1, broker.duplicate_publications)
        self.assertEqual(1, len(broker.messages))
        self.assertEqual(EventStatus.ACKNOWLEDGED, recovered_outbox.get(event.event_id).status)
        recovered.close()

    def test_backup_restore_preserves_pending_event_for_later_processing(self):
        source_path = self.root / "source.sqlite"
        source = sqlite3.connect(source_path)
        source.execute(
            "CREATE TABLE acceptance_effects(event_id TEXT PRIMARY KEY,business_id TEXT NOT NULL)"
        )
        source.commit()
        outbox = SQLiteEventOutbox(source, max_attempts=3, base_backoff_seconds=0, lease_seconds=5)
        event = self._event("evt-backup-restore")
        outbox.publish(event, idempotency_key="backup-restore", available_at=self.now)
        backup_path = self.root / "backup.sqlite"
        manager = SQLiteBackupManager()
        manifest = manager.create_backup(source, backup_path)
        source.close()

        restored_path = self.root / "restored.sqlite"
        manager.restore_backup(backup_path, restored_path, expected_sha256=manifest.sha256)
        restored = sqlite3.connect(restored_path)
        restored_outbox = SQLiteEventOutbox(
            restored, max_attempts=3, base_backoff_seconds=0, lease_seconds=5,
        )
        repository = SideEffectRepository(restored)

        def handle(unit_of_work, envelope):
            unit_of_work.repository("effects").record(envelope)

        worker, inbox = self._worker(restored, restored_outbox, repository, handle)
        result = worker.run_once(now=self.now)
        self.assertEqual(1, result.acknowledged)
        self.assertTrue(inbox.was_processed("phase6-acceptance", event.event_id))
        self.assertEqual(1, restored.execute("SELECT COUNT(*) FROM acceptance_effects").fetchone()[0])
        restored.close()

    def test_capacity_measurement_script_uses_the_current_unit_of_work_handler_contract(self):
        namespace = runpy.run_path("scripts/measure_platform_capacity.py")
        result = namespace["measure"](5)
        self.assertEqual(5, result["published"])
        self.assertEqual(5, result["acknowledged"])


if __name__ == "__main__":
    unittest.main()
