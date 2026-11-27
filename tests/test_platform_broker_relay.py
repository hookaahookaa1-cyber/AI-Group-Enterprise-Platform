import sqlite3
import unittest
from datetime import datetime, timezone, timedelta

from ai_group_platform.broker import BrokerPublishReceipt, OutboxRelay
from ai_group_platform.events import EventEnvelope, EventStatus, SQLiteEventOutbox
from ai_group_platform.ports import EventBrokerPublisherPort, EventDeliveryQueuePort


class FakeBroker:
    def __init__(self):
        self.messages = {}
        self.fail_next = False

    def publish(self, envelope, *, message_id):
        if self.fail_next:
            self.fail_next = False
            raise RuntimeError("private broker diagnostic must not leak")
        self.messages.setdefault(message_id, envelope)
        return BrokerPublishReceipt(
            message_id=message_id,
            accepted_at=datetime.now(timezone.utc),
            duplicate=message_id in self.messages and self.messages[message_id] is not envelope,
        )


class AckOnceFailQueue(SQLiteEventOutbox):
    def __init__(self, connection, **kwargs):
        super().__init__(connection, **kwargs)
        self.fail_next_ack = True

    def acknowledge(self, event_id, claim_token, *, now=None):
        if self.fail_next_ack:
            self.fail_next_ack = False
            return False
        return super().acknowledge(event_id, claim_token, now=now)


class OutboxRelayTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.outbox = SQLiteEventOutbox(
            self.db, max_attempts=3, base_backoff_seconds=0, lease_seconds=10,
        )
        self.broker = FakeBroker()
        self.relay = OutboxRelay(self.outbox, self.broker)
        self.assertIsInstance(self.outbox, EventDeliveryQueuePort)
        self.assertIsInstance(self.broker, EventBrokerPublisherPort)
        self.event = EventEnvelope(
            "platform.task", "TIA", {"task": "relay"}, "corr-relay",
            event_id="evt-relay-1", occurred_at=self.now,
        )
        self.outbox.publish(self.event, idempotency_key="relay-1", available_at=self.now)

    def tearDown(self):
        self.db.close()

    def test_relay_publishes_with_stable_message_id_then_acknowledges_outbox(self):
        result = self.relay.run_once(now=self.now)
        self.assertEqual((result.claimed, result.published, result.retried), (1, 1, 0))
        self.assertIn(self.event.event_id, self.broker.messages)
        self.assertEqual(self.outbox.get(self.event.event_id).status, EventStatus.ACKNOWLEDGED)

    def test_broker_failure_retries_with_generic_error_code(self):
        self.broker.fail_next = True
        result = self.relay.run_once(now=self.now)
        self.assertEqual(result.retried, 1)
        self.assertEqual(self.outbox.get(self.event.event_id).last_error, "BROKER_PUBLISH_FAILED")
        second = self.relay.run_once(now=self.now + timedelta(seconds=1))
        self.assertEqual(second.published, 1)

    def test_acknowledgement_loss_causes_safe_at_least_once_republish(self):
        db = sqlite3.connect(":memory:")
        queue = AckOnceFailQueue(db, max_attempts=3, base_backoff_seconds=0, lease_seconds=10)
        event = EventEnvelope(
            "platform.task", "TIA", {"task": "relay"}, "corr-replay",
            event_id="evt-replay-1", occurred_at=self.now,
        )
        queue.publish(event, idempotency_key="relay-replay", available_at=self.now)
        broker = FakeBroker()
        relay = OutboxRelay(queue, broker)

        first = relay.run_once(now=self.now)
        self.assertEqual(first.stale_claims, 1)
        self.assertEqual(len(broker.messages), 1)
        second = relay.run_once(now=self.now + timedelta(seconds=11))
        self.assertEqual(second.published, 1)
        self.assertEqual(len(broker.messages), 1)
        self.assertEqual(queue.get(event.event_id).status, EventStatus.ACKNOWLEDGED)
        db.close()

    def test_broker_receipt_must_match_stable_event_id(self):
        class WrongIdBroker:
            def publish(self, envelope, *, message_id):
                return BrokerPublishReceipt("wrong-id", datetime.now(timezone.utc), False)

        relay = OutboxRelay(self.outbox, WrongIdBroker())
        result = relay.run_once(now=self.now)
        self.assertEqual(result.retried, 1)
        self.assertEqual(self.outbox.get(self.event.event_id).last_error, "BROKER_PUBLISH_FAILED")


if __name__ == "__main__":
    unittest.main()
