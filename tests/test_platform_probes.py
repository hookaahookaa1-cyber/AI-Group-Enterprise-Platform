import sqlite3
import unittest
from ai_group_platform.events import EventEnvelope,SQLiteEventOutbox
from ai_group_platform.health import HealthRegistry,HealthState,MetricRegistry
from ai_group_platform.probes import SQLiteOutboxHealthProbe

class SQLiteOutboxHealthProbeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.outbox=SQLiteEventOutbox(self.db)
        self.health=HealthRegistry()
        self.metrics=MetricRegistry()
    def tearDown(self):
        try: self.db.close()
        except sqlite3.Error: pass
    def publish(self,key):
        event=EventEnvelope("probe.test","TIA",{"key":key},f"corr-{key}")
        self.outbox.publish(event,idempotency_key=key)
    def test_healthy_probe_reports_aggregate_counts_only(self):
        self.publish("one")
        probe=SQLiteOutboxHealthProbe(self.outbox,self.health,warning_pending=2,critical_pending=4,metrics=self.metrics)
        result=probe.check()
        self.assertEqual(result.pending,1)
        self.assertEqual(result.snapshot.state,HealthState.HEALTHY)
        self.assertTrue(result.snapshot.ready)
        self.assertEqual(self.metrics.snapshot()["gauges"][("event_outbox.pending",(("service","event-outbox"),))],1.0)
    def test_backlog_thresholds_degrade_then_fail_readiness(self):
        probe=SQLiteOutboxHealthProbe(self.outbox,self.health,warning_pending=2,critical_pending=4)
        for i in range(2): self.publish(str(i))
        self.assertEqual(probe.check().snapshot.state,HealthState.DEGRADED)
        for i in range(2,4): self.publish(str(i))
        result=probe.check()
        self.assertEqual(result.snapshot.state,HealthState.UNHEALTHY)
        self.assertFalse(result.snapshot.ready)
    def test_closed_database_fails_closed_without_leaking_exception(self):
        self.db.close()
        result=SQLiteOutboxHealthProbe(self.outbox,self.health).check()
        self.assertEqual(result.snapshot.state,HealthState.UNHEALTHY)
        self.assertEqual(result.snapshot.checks[0].reason_code,"OUTBOX_UNAVAILABLE")
        self.assertIsNone(result.latency_ms)
    def test_thresholds_are_validated(self):
        with self.assertRaises(ValueError):
            SQLiteOutboxHealthProbe(self.outbox,self.health,warning_pending=5,critical_pending=5)
        with self.assertRaises(ValueError):
            SQLiteOutboxHealthProbe(self.outbox,self.health,service_id="s"*65)
        with self.assertRaises(ValueError):
            SQLiteOutboxHealthProbe(self.outbox,self.health,warning_pending=True)
    def test_probe_never_returns_event_payloads_or_identifiers(self):
        self.publish("private-opportunity")
        result=SQLiteOutboxHealthProbe(self.outbox,self.health).check()
        self.assertFalse(hasattr(result,"events"))
        self.assertFalse(hasattr(result,"event_ids"))

if __name__=="__main__": unittest.main()
