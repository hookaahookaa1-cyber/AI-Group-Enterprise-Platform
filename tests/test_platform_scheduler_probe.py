import sqlite3
import unittest
from datetime import datetime,timezone,timedelta
from ai_group_platform.contracts import EventContract,EventContractRegistry,JsonKind
from ai_group_platform.events import SQLiteEventOutbox
from ai_group_platform.health import HealthRegistry,HealthState,MetricRegistry
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import SQLiteRecurringScheduler,RecurringSchedule,MisfirePolicy
from ai_group_platform.scheduler_probe import SQLiteSchedulerHealthProbe

class SQLiteSchedulerHealthProbeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.outbox=SQLiteEventOutbox(self.db)
        registry=EventContractRegistry()
        registry.register(EventContract("test.tick",1,{"value":JsonKind.STRING}))
        self.scheduler=SQLiteRecurringScheduler(ContractAwarePublisher(registry,self.outbox))
        self.health=HealthRegistry()
        self.metrics=MetricRegistry()
        self.now=datetime(2026,11,27,12,tzinfo=timezone.utc)
    def tearDown(self):
        try: self.db.close()
        except sqlite3.Error: pass
    def create(self,key,next_run):
        self.scheduler.create(RecurringSchedule(key,"TIA", "test.tick",{"value":key},f"corr-{key}",60,next_run,misfire_policy=MisfirePolicy.COALESCE))
    def test_no_overdue_schedules_is_healthy(self):
        self.create("future",self.now+timedelta(minutes=5))
        result=SQLiteSchedulerHealthProbe(self.scheduler,self.health,metrics=self.metrics).check(now=self.now)
        self.assertEqual(result.enabled_schedules,1)
        self.assertEqual(result.overdue_schedules,0)
        self.assertTrue(result.snapshot.ready)
    def test_warning_and_critical_backlog_thresholds(self):
        probe=SQLiteSchedulerHealthProbe(self.scheduler,self.health,warning_overdue=1,critical_overdue=3)
        self.create("one",self.now-timedelta(minutes=1))
        self.assertEqual(probe.check(now=self.now).snapshot.state,HealthState.DEGRADED)
        self.create("two",self.now-timedelta(minutes=2))
        self.assertEqual(probe.check(now=self.now).snapshot.state,HealthState.DEGRADED)
        self.create("three",self.now-timedelta(minutes=3))
        result=probe.check(now=self.now)
        self.assertEqual(result.snapshot.state,HealthState.UNHEALTHY)
        self.assertFalse(result.snapshot.ready)
        self.assertEqual(result.overdue_schedules,3)
    def test_disabled_schedules_do_not_count_as_overdue(self):
        self.create("disabled",self.now-timedelta(minutes=5))
        self.scheduler.set_enabled("disabled",False)
        result=SQLiteSchedulerHealthProbe(self.scheduler,self.health).check(now=self.now)
        self.assertEqual(result.enabled_schedules,0)
        self.assertEqual(result.overdue_schedules,0)
    def test_probe_reports_only_aggregate_metadata(self):
        self.create("private-schedule",self.now-timedelta(minutes=4))
        result=SQLiteSchedulerHealthProbe(self.scheduler,self.health,metrics=self.metrics).check(now=self.now)
        self.assertFalse(hasattr(result,"schedule_ids"))
        self.assertFalse(hasattr(result,"payloads"))
        self.assertGreaterEqual(result.oldest_overdue_seconds,240)
        self.assertIn(("scheduler.overdue_schedules",(("service","recurring-scheduler"),)),self.metrics.snapshot()["gauges"])
    def test_database_unavailable_fails_closed(self):
        self.db.close()
        result=SQLiteSchedulerHealthProbe(self.scheduler,self.health).check(now=self.now)
        self.assertEqual(result.snapshot.state,HealthState.UNHEALTHY)
        self.assertEqual(result.snapshot.checks[0].reason_code,"SCHEDULER_UNAVAILABLE")
    def test_corrupt_stored_schedule_timestamp_fails_closed(self):
        self.create("corrupt",self.now)
        self.db.execute("UPDATE platform_recurring_schedules SET next_run_at=? WHERE schedule_id=?",("not-a-timestamp","corrupt"))
        self.db.commit()
        result=SQLiteSchedulerHealthProbe(self.scheduler,self.health).check(now=self.now)
        self.assertEqual(result.snapshot.state,HealthState.UNHEALTHY)
        self.assertEqual(result.snapshot.checks[0].reason_code,"SCHEDULER_STATE_INVALID")

    def test_invalid_threshold_and_naive_time_are_rejected(self):
        with self.assertRaises(ValueError): SQLiteSchedulerHealthProbe(self.scheduler,self.health,warning_overdue=3,critical_overdue=3)
        with self.assertRaises(ValueError): SQLiteSchedulerHealthProbe(self.scheduler,self.health,service_id="s"*65)
        with self.assertRaises(ValueError): SQLiteSchedulerHealthProbe(self.scheduler,self.health).check(now=datetime(2026,11,27))
if __name__=="__main__": unittest.main()
