import sqlite3
import unittest
from ai_group_platform.contracts import EventContract,EventContractRegistry,JsonKind,ContractError
from ai_group_platform.events import EventEnvelope,SQLiteEventOutbox
from ai_group_platform.publisher import ContractAwarePublisher

class ContractAwarePublisherTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.outbox=SQLiteEventOutbox(self.db)
        self.registry=EventContractRegistry()
        self.registry.register(EventContract("trade.opportunity.created",1,{"opportunity_id":JsonKind.STRING}))
        self.publisher=ContractAwarePublisher(self.registry,self.outbox)
        self.event=EventEnvelope("trade.opportunity.created","TIA",{"opportunity_id":"OP-1"},"corr-1")
    def tearDown(self): self.db.close()
    def test_validated_event_is_published(self):
        self.assertTrue(self.publisher.publish(self.event,idempotency_key="create:OP-1"))
        self.assertEqual(self.outbox.get(self.event.event_id).envelope.event_id,self.event.event_id)
    def test_invalid_event_is_rejected_before_persistence(self):
        invalid=EventEnvelope("trade.opportunity.created","TIA",{"opportunity_id":42},"corr-2")
        with self.assertRaises(ContractError): self.publisher.publish(invalid,idempotency_key="bad:1")
        self.assertIsNone(self.outbox.get(invalid.event_id))
    def test_contract_validation_runs_inside_caller_owned_transaction_without_committing_it(self):
        with self.outbox.transaction():
            self.publisher.publish(self.event,idempotency_key="atomic:1",commit=False)
            self.assertTrue(self.db.in_transaction)
        self.assertIsNotNone(self.outbox.get(self.event.event_id))
    def test_invalid_contract_does_not_write_inside_transaction(self):
        invalid=EventEnvelope("trade.opportunity.created","TIA",{"opportunity_id":False},"corr-3")
        with self.outbox.transaction():
            with self.assertRaises(ContractError): self.publisher.publish(invalid,idempotency_key="atomic:bad",commit=False)
            self.assertTrue(self.db.in_transaction)
        self.assertIsNone(self.outbox.get(invalid.event_id))
    def test_duplicate_publication_remains_idempotent(self):
        self.assertTrue(self.publisher.publish(self.event,idempotency_key="same"))
        duplicate=EventEnvelope("trade.opportunity.created","TIA",{"opportunity_id":"OP-1"},"corr-1")
        self.assertFalse(self.publisher.publish(duplicate,idempotency_key="same"))
if __name__=="__main__": unittest.main()
