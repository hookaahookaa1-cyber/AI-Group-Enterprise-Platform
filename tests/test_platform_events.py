import sqlite3, unittest
from datetime import datetime,timedelta,timezone
from ai_group_platform.events import EventEnvelope,EventStatus,SQLiteEventOutbox
class EventOutboxTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.outbox=SQLiteEventOutbox(self.db,max_attempts=3,base_backoff_seconds=2); self.now=datetime(2026,11,27,10,0,tzinfo=timezone.utc); self.event=EventEnvelope('trade.request.created','BUS-001',{'request_id':'REQ-1'},'corr-1',occurred_at=self.now)
    def tearDown(self): self.db.close()
    def test_business_scoped_idempotent_publish(self):
        self.assertTrue(self.outbox.publish(self.event,idempotency_key='request:REQ-1')); self.assertFalse(self.outbox.publish(self.event,idempotency_key='request:REQ-1')); other=EventEnvelope('x','BUS-002',{},'c',occurred_at=self.now); self.assertTrue(self.outbox.publish(other,idempotency_key='request:REQ-1'))
    def test_claim_ack_and_state_guard(self):
        self.outbox.publish(self.event,idempotency_key='k'); self.assertEqual(len(self.outbox.claim(now=self.now)),1); self.assertTrue(self.outbox.acknowledge(self.event.event_id)); self.assertFalse(self.outbox.acknowledge(self.event.event_id)); self.assertEqual(self.outbox.get(self.event.event_id).status,EventStatus.ACKNOWLEDGED)
    def test_backoff_and_dead_letter(self):
        self.outbox.publish(self.event,idempotency_key='k'); self.outbox.claim(now=self.now); self.assertEqual(self.outbox.retry(self.event.event_id,error_code='TEMP',now=self.now),EventStatus.PENDING); self.assertEqual(self.outbox.get(self.event.event_id).available_at,self.now+timedelta(seconds=2)); self.outbox.claim(now=self.now+timedelta(seconds=2)); self.outbox.retry(self.event.event_id,error_code='TEMP',now=self.now); self.outbox.claim(now=self.now+timedelta(seconds=6)); self.assertEqual(self.outbox.retry(self.event.event_id,error_code='TEMP',now=self.now),EventStatus.DEAD_LETTER)
    def test_rejects_naive_time_and_non_json_payload(self):
        with self.assertRaises(ValueError): EventEnvelope('x','b',{},'c',occurred_at=datetime(2026,1,1))
        with self.assertRaises(TypeError): EventEnvelope('x','b',{'bad':object()},'c')
    def test_invalid_claim_limit_and_missing_event(self):
        with self.assertRaises(ValueError): self.outbox.claim(limit=0)
        self.assertFalse(self.outbox.acknowledge('missing'))
if __name__=='__main__': unittest.main()
