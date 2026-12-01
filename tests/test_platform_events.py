from concurrent.futures import ThreadPoolExecutor
import sqlite3, tempfile, unittest
from datetime import datetime,timedelta,timezone
from threading import Barrier
from ai_group_platform.events import EventEnvelope,EventOutboxIdempotencyConflict,EventStatus,SQLiteEventOutbox
class EventOutboxTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.outbox=SQLiteEventOutbox(self.db,max_attempts=3,base_backoff_seconds=2,lease_seconds=10); self.now=datetime(2026,11,27,10,0,tzinfo=timezone.utc); self.event=EventEnvelope('trade.request.created','BUS-001',{'request_id':'REQ-1'},'corr-1',occurred_at=self.now)
    def tearDown(self): self.db.close()
    def test_business_scoped_idempotent_publish(self):
        self.assertTrue(self.outbox.publish(self.event,idempotency_key='request:REQ-1')); self.assertFalse(self.outbox.publish(self.event,idempotency_key='request:REQ-1')); other=EventEnvelope('x','BUS-002',{},'c',occurred_at=self.now); self.assertTrue(self.outbox.publish(other,idempotency_key='request:REQ-1'))
    def test_same_logical_event_with_regenerated_event_id_is_an_idempotent_replay(self):
        self.assertTrue(self.outbox.publish(self.event,idempotency_key='event-replay'))
        regenerated=EventEnvelope(
            'trade.request.created','BUS-001',{'request_id':'REQ-1'},'corr-1',
            event_id='regenerated-event-id',occurred_at=self.now,
        )
        self.assertFalse(self.outbox.publish(regenerated,idempotency_key='event-replay'))
        self.assertEqual(self.outbox.get(self.event.event_id).status,EventStatus.PENDING)
        self.assertIsNone(self.outbox.get('regenerated-event-id'))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM platform_event_outbox').fetchone()[0],1)

    def test_same_business_key_with_changed_envelope_fails_closed(self):
        self.assertTrue(self.outbox.publish(self.event,idempotency_key='event-1'))
        changed=EventEnvelope('trade.request.created','BUS-001',{'request_id':'REQ-CHANGED'},'corr-1',event_id='event-2',occurred_at=self.now)
        with self.assertRaises(EventOutboxIdempotencyConflict):
            self.outbox.publish(changed,idempotency_key='event-1')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM platform_event_outbox').fetchone()[0],1)

    def test_event_id_cannot_be_rebound_to_another_idempotency_key(self):
        self.assertTrue(self.outbox.publish(self.event,idempotency_key='event-1'))
        with self.assertRaises(EventOutboxIdempotencyConflict):
            self.outbox.publish(self.event,idempotency_key='different-key')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM platform_event_outbox').fetchone()[0],1)

    def test_commit_false_conflict_preserves_caller_transaction(self):
        changed=EventEnvelope('trade.request.created','BUS-001',{'request_id':'REQ-CHANGED'},'corr-1',event_id='event-2',occurred_at=self.now)
        with self.outbox.transaction():
            self.assertTrue(self.outbox.publish(self.event,idempotency_key='atomic-key',commit=False))
            with self.assertRaises(EventOutboxIdempotencyConflict):
                self.outbox.publish(changed,idempotency_key='atomic-key',commit=False)
            self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM platform_event_outbox').fetchone()[0],1)

    def test_two_connections_publish_same_key_and_envelope_exactly_once(self):
        with tempfile.TemporaryDirectory() as directory:
            path=directory+'/event-outbox.sqlite'
            initializer=sqlite3.connect(path)
            SQLiteEventOutbox(initializer)
            initializer.close()
            barrier=Barrier(2)
            def publish_from_connection():
                connection=sqlite3.connect(path,timeout=10)
                try:
                    connection.execute('PRAGMA busy_timeout=10000')
                    outbox=SQLiteEventOutbox(connection)
                    barrier.wait(timeout=5)
                    return outbox.publish(self.event,idempotency_key='concurrent-event')
                finally:
                    connection.close()
            with ThreadPoolExecutor(max_workers=2) as executor:
                first=executor.submit(publish_from_connection)
                second=executor.submit(publish_from_connection)
                outcomes=(first.result(timeout=15),second.result(timeout=15))
            self.assertEqual(sum(outcomes),1)
            reopened=sqlite3.connect(path)
            try:
                self.assertEqual(reopened.execute('SELECT COUNT(*) FROM platform_event_outbox').fetchone()[0],1)
            finally:
                reopened.close()

    def test_claim_ack_and_state_guard(self):
        self.outbox.publish(self.event,idempotency_key='k',available_at=self.now); claimed=self.outbox.claim(now=self.now)[0]; self.assertEqual(claimed.status,EventStatus.IN_FLIGHT); self.assertTrue(self.outbox.acknowledge(self.event.event_id,claimed.claim_token,now=self.now)); self.assertFalse(self.outbox.acknowledge(self.event.event_id,claimed.claim_token,now=self.now)); self.assertEqual(self.outbox.get(self.event.event_id).status,EventStatus.ACKNOWLEDGED)
    def test_backoff_and_dead_letter(self):
        self.outbox.publish(self.event,idempotency_key='k',available_at=self.now); claim=self.outbox.claim(now=self.now)[0]; self.assertEqual(self.outbox.retry(self.event.event_id,claim_token=claim.claim_token,error_code='TEMP',now=self.now),EventStatus.PENDING); self.assertEqual(self.outbox.get(self.event.event_id).available_at,self.now+timedelta(seconds=2)); claim=self.outbox.claim(now=self.now+timedelta(seconds=2))[0]; self.outbox.retry(self.event.event_id,claim_token=claim.claim_token,error_code='TEMP',now=self.now+timedelta(seconds=2)); claim=self.outbox.claim(now=self.now+timedelta(seconds=6))[0]; self.assertEqual(self.outbox.retry(self.event.event_id,claim_token=claim.claim_token,error_code='TEMP',now=self.now+timedelta(seconds=6)),EventStatus.DEAD_LETTER)
    def test_expired_lease_recovers_and_rejects_stale_worker(self):
        self.outbox.publish(self.event,idempotency_key='k',available_at=self.now); first=self.outbox.claim(now=self.now)[0]; self.assertFalse(self.outbox.acknowledge(self.event.event_id,first.claim_token,now=self.now+timedelta(seconds=11))); self.assertEqual(self.outbox.claim(now=self.now+timedelta(seconds=11)),[]); self.assertEqual(self.outbox.get(self.event.event_id).status,EventStatus.PENDING); second=self.outbox.claim(now=self.now+timedelta(seconds=13))[0]; self.assertNotEqual(first.claim_token,second.claim_token); self.assertFalse(self.outbox.acknowledge(self.event.event_id,first.claim_token,now=self.now+timedelta(seconds=13))); self.assertTrue(self.outbox.acknowledge(self.event.event_id,second.claim_token,now=self.now+timedelta(seconds=13)))
    def test_expired_claim_exhaustion_moves_to_dead_letter(self):
        self.outbox.publish(self.event,idempotency_key='k',available_at=self.now); self.outbox.claim(now=self.now); self.outbox.claim(now=self.now+timedelta(seconds=11)); self.outbox.claim(now=self.now+timedelta(seconds=13)); self.outbox.claim(now=self.now+timedelta(seconds=24)); self.outbox.claim(now=self.now+timedelta(seconds=28)); self.outbox.claim(now=self.now+timedelta(seconds=39)); self.assertEqual(self.outbox.get(self.event.event_id).status,EventStatus.DEAD_LETTER)
    def test_delayed_event_is_not_claimed_before_due_time(self):
        due=self.now+timedelta(hours=1); self.outbox.publish(self.event,idempotency_key='scheduled:1',available_at=due); self.assertEqual(self.outbox.claim(now=self.now),[]); claimed=self.outbox.claim(now=due); self.assertEqual(len(claimed),1); self.assertEqual(claimed[0].envelope.event_id,self.event.event_id)
    def test_pending_scheduled_event_can_be_cancelled_once(self):
        self.outbox.publish(self.event,idempotency_key='scheduled:cancel',available_at=self.now+timedelta(hours=1)); self.assertTrue(self.outbox.cancel(self.event.event_id)); self.assertFalse(self.outbox.cancel(self.event.event_id)); self.assertEqual(self.outbox.get(self.event.event_id).status,EventStatus.CANCELLED); self.assertEqual(self.outbox.claim(now=self.now+timedelta(days=1)),[])
    def test_business_write_and_outbox_publish_share_transaction(self):
        self.db.execute('CREATE TABLE business_records(record_id TEXT PRIMARY KEY)'); self.db.commit()
        with self.outbox.transaction():
            self.db.execute('INSERT INTO business_records VALUES(?)',('BIZ-1',))
            self.outbox.publish(self.event,idempotency_key='atomic:1',commit=False)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM business_records').fetchone()[0],1)
        self.assertEqual(self.outbox.get(self.event.event_id).status,EventStatus.PENDING)
    def test_business_rollback_also_rolls_back_outbox_event(self):
        self.db.execute('CREATE TABLE business_records(record_id TEXT PRIMARY KEY)'); self.db.commit()
        with self.assertRaises(RuntimeError):
            with self.outbox.transaction():
                self.db.execute('INSERT INTO business_records VALUES(?)',('BIZ-2',))
                self.outbox.publish(self.event,idempotency_key='atomic:rollback',commit=False)
                raise RuntimeError('rollback test')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM business_records').fetchone()[0],0)
        self.assertIsNone(self.outbox.get(self.event.event_id))
    def test_rejects_naive_time_and_non_json_payload(self):
        with self.assertRaises(ValueError): EventEnvelope('x','b',{},'c',occurred_at=datetime(2026,1,1))
        with self.assertRaises(TypeError): EventEnvelope('x','b',{'bad':object()},'c')
    def test_invalid_claim_limit_and_missing_event(self):
        with self.assertRaises(ValueError): self.outbox.claim(limit=0)
        self.assertFalse(self.outbox.acknowledge('missing','token'))

    def test_dead_letter_read_model_returns_metadata_without_payload(self):
        self.outbox=SQLiteEventOutbox(self.db,max_attempts=1,base_backoff_seconds=0,lease_seconds=10)
        event=EventEnvelope('sensitive.event','TIA',{'private':'payload-do-not-return'},'corr-dlq')
        self.outbox.publish(event,idempotency_key='dead-letter',available_at=self.now)
        claim=self.outbox.claim(now=self.now)[0]
        self.assertEqual(self.outbox.retry(event.event_id,claim_token=claim.claim_token,error_code='HANDLER_ERROR',now=self.now),EventStatus.DEAD_LETTER)
        records=self.outbox.list_dead_letters()
        self.assertEqual(len(records),1)
        self.assertEqual(records[0].event_id,event.event_id)
        self.assertEqual(records[0].business_id,'TIA')
        self.assertFalse(hasattr(records[0],'payload'))
        self.assertFalse(hasattr(records[0],'envelope'))
        self.assertEqual(self.outbox.list_dead_letters(business_id='OTHER'),())

    def test_dead_letter_read_limit_is_bounded(self):
        with self.assertRaises(ValueError): self.outbox.list_dead_letters(limit=0)
        with self.assertRaises(ValueError): self.outbox.list_dead_letters(limit=501)

if __name__=='__main__': unittest.main()
