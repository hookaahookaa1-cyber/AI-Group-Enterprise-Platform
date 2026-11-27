import sqlite3
import unittest
from ai_group_platform.events import EventEnvelope
from ai_group_platform.inbox import InboxError,SQLiteConsumerInbox

class ConsumerInboxTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE effects(id INTEGER PRIMARY KEY AUTOINCREMENT,event_id TEXT NOT NULL,amount INTEGER NOT NULL)")
        self.inbox=SQLiteConsumerInbox(self.db)
        self.event=EventEnvelope("trade.opportunity.created","TIA",{"id":"OP-1"},"corr-1")
    def tearDown(self): self.db.close()
    def handler(self,db,event):
        db.execute("INSERT INTO effects(event_id,amount) VALUES(?,?)",(event.event_id,1))
    def test_duplicate_delivery_commits_effect_once(self):
        self.assertTrue(self.inbox.process_once("scoring",self.event,self.handler))
        self.assertFalse(self.inbox.process_once("scoring",self.event,self.handler))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0],1)
    def test_distinct_consumers_process_same_event_independently(self):
        self.assertTrue(self.inbox.process_once("scoring",self.event,self.handler))
        self.assertTrue(self.inbox.process_once("audit",self.event,self.handler))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0],2)
    def test_handler_failure_rolls_back_effect_and_inbox_marker(self):
        def fail(db,event):
            db.execute("INSERT INTO effects(event_id,amount) VALUES(?,?)",(event.event_id,1))
            raise RuntimeError("simulated failure")
        with self.assertRaises(RuntimeError): self.inbox.process_once("scoring",self.event,fail)
        self.assertFalse(self.inbox.was_processed("scoring",self.event.event_id))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0],0)
        self.assertTrue(self.inbox.process_once("scoring",self.event,self.handler))
    def test_caller_owned_transaction_is_not_committed(self):
        self.db.execute("BEGIN")
        with self.assertRaises(InboxError): self.inbox.process_once("scoring",self.event,self.handler)
        self.db.rollback()
    def test_consumer_name_is_validated(self):
        with self.assertRaises(ValueError): self.inbox.process_once("",self.event,self.handler)
if __name__=="__main__": unittest.main()
