import sqlite3
import unittest

from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox
from ai_group_platform.inbox import SQLiteConsumerInbox
from ai_group_platform.ports import (
    ConsumerInboxPort,
    EventOutboxPort,
    EventDeliveryQueuePort,
    EventPublisherPort,
    TransactionBoundaryPort,
)
from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import SQLiteTransactionBoundary


class EventAdapterPortTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.outbox = SQLiteEventOutbox(self.db)
        self.inbox = SQLiteConsumerInbox(self.db)
        self.registry = EventContractRegistry()
        self.registry.register(EventContract(
            "test.event", 1, {"value": JsonKind.STRING}
        ))
        self.publisher = ContractAwarePublisher(self.registry, self.outbox)
        self.transaction_boundary = SQLiteTransactionBoundary(self.outbox)

    def tearDown(self):
        self.db.close()

    def test_sqlite_reference_adapters_satisfy_event_ports(self):
        self.assertIsInstance(self.outbox, EventOutboxPort)
        self.assertIsInstance(self.outbox, EventDeliveryQueuePort)
        self.assertIsInstance(self.inbox, ConsumerInboxPort)
        self.assertIsInstance(self.publisher, EventPublisherPort)
        self.assertIsInstance(self.transaction_boundary, TransactionBoundaryPort)

    def test_publisher_port_preserves_contract_validation_and_idempotency(self):
        event = EventEnvelope(
            "test.event", "BUS-1", {"value": "ok"}, "corr-1"
        )
        self.assertTrue(self.publisher.publish(event, idempotency_key="key-1"))
        self.assertFalse(self.publisher.publish(event, idempotency_key="key-1"))

    def test_unknown_event_contract_is_still_rejected(self):
        event = EventEnvelope("unknown.event", "BUS-1", {}, "corr-2")
        with self.assertRaises(ValueError):
            self.publisher.publish(event, idempotency_key="key-2")


if __name__ == "__main__":
    unittest.main()
