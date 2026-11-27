import sqlite3
import unittest
from datetime import datetime,timezone,timedelta
from ai_group_platform.contracts import EventContract,EventContractRegistry,JsonKind
from ai_group_platform.events import SQLiteEventOutbox
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import MisfirePolicy,RecurringSchedule,SQLiteRecurringScheduler

class RecurringSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.outbox=SQLiteEventOutbox(self.db)
        registry=EventContractRegistry()
        registry.register(EventContract("platform.tick",1,{"task":JsonKind.STRING}))
        self.publisher=ContractAwarePublisher(registry,self.outbox)
        self.scheduler=SQLiteRecurringScheduler(self.publisher)
        self.now=datetime(2026,11,27,12,0,tzinfo=timezone.utc)
    def tearDown(self): self.db.close()
    def add(self,policy,next_run=None,interval=60,schedule_id="sched-1"):
        self.scheduler.create(RecurringSchedule(schedule_id,"TIA","platform.tick",{"task":"refresh"},"corr-scheduler",interval,next_run or self.now,schema_version=1,misfire_policy=policy))
    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0]
    def test_due_interval_publishes_once_and_advances(self):
        self.add(MisfirePolicy.COALESCE)
        result=self.scheduler.tick(now=self.now)
        self.assertEqual((result.events_published,result.occurrences_skipped),(1,0))
        self.assertEqual(self.count(),1)
        self.assertEqual(self.scheduler.tick(now=self.now).events_published,0)
    def test_skip_policy_skips_missed_occurrences(self):
        self.add(MisfirePolicy.SKIP,next_run=self.now-timedelta(minutes=3))
        result=self.scheduler.tick(now=self.now)
        self.assertEqual(result.events_published,0)
        self.assertEqual(result.occurrences_skipped,4)
        self.assertEqual(self.count(),0)
    def test_coalesce_policy_emits_one_latest_occurrence(self):
        self.add(MisfirePolicy.COALESCE,next_run=self.now-timedelta(minutes=3))
        result=self.scheduler.tick(now=self.now)
        self.assertEqual((result.events_published,result.occurrences_skipped),(1,3))
        self.assertEqual(self.count(),1)
    def test_catch_up_is_bounded_and_remains_due(self):
        self.add(MisfirePolicy.CATCH_UP,next_run=self.now-timedelta(minutes=5))
        result=self.scheduler.tick(now=self.now,max_catch_up_per_schedule=2)
        self.assertEqual(result.events_published,2)
        self.assertEqual(result.still_due,1)
        second=self.scheduler.tick(now=self.now,max_catch_up_per_schedule=2)
        self.assertEqual(second.events_published,2)
        self.assertEqual(second.still_due,1)
    def test_disable_prevents_dispatch(self):
        self.add(MisfirePolicy.COALESCE)
        self.assertTrue(self.scheduler.set_enabled("sched-1",False))
        self.assertEqual(self.scheduler.tick(now=self.now).events_published,0)
    def test_contract_validation_and_schedule_input_fail_closed(self):
        with self.assertRaises(ValueError):
            self.scheduler.create(RecurringSchedule("bad","TIA","unknown.event",{},"corr",60,self.now))
        with self.assertRaises(ValueError):
            self.scheduler.create(RecurringSchedule("bad-interval","TIA","platform.tick",{"task":"refresh"},"corr",0,self.now))
    def test_tick_is_atomic_when_contract_validation_fails(self):
        self.add(MisfirePolicy.COALESCE)
        self.publisher.registry._contracts.clear()
        with self.assertRaises(Exception): self.scheduler.tick(now=self.now)
        self.assertEqual(self.count(),0)
        row=self.db.execute("SELECT next_run_at FROM platform_recurring_schedules WHERE schedule_id='sched-1'").fetchone()
        self.assertEqual(datetime.fromisoformat(row[0]),self.now)

if __name__=="__main__": unittest.main()
