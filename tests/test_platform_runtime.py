import sqlite3
import unittest
from datetime import datetime,timezone
from ai_group_platform.contracts import EventContract,EventContractRegistry,JsonKind
from ai_group_platform.events import EventEnvelope,EventStatus
from ai_group_platform.runtime import PlatformRuntime,RuntimeOptions

class PlatformRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE handled(event_id TEXT PRIMARY KEY, business_id TEXT NOT NULL)")
        registry=EventContractRegistry()
        registry.register(EventContract("platform.task",1,{"task":JsonKind.STRING}))
        def handler(db,event):
            db.execute("INSERT INTO handled(event_id,business_id) VALUES(?,?)",(event.event_id,event.business_id))
        self.runtime=PlatformRuntime(self.db,consumer_name="runtime-test",contracts=registry,handlers={"platform.task":handler},options=RuntimeOptions(base_backoff_seconds=0))
        self.now=datetime(2026,11,27,12,0,tzinfo=timezone.utc)
    def tearDown(self): self.db.close()
    def test_runtime_wires_publish_worker_and_inbox_end_to_end(self):
        event=EventEnvelope("platform.task","TIA",{"task":"verify"},"corr-runtime")
        self.assertTrue(self.runtime.publish(event,idempotency_key="task-1",available_at=self.now))
        result=self.runtime.run_worker_once(now=self.now)
        self.assertEqual(result.acknowledged,1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM handled").fetchone()[0],1)
        self.assertEqual(self.runtime.outbox.get(event.event_id).status,EventStatus.ACKNOWLEDGED)
    def test_runtime_rejects_handlers_without_registered_event_contracts(self):
        with self.assertRaises(ValueError):
            PlatformRuntime(self.db,consumer_name="invalid",contracts=self.runtime.contracts,handlers={"unknown.event":lambda db,event:None})

    def test_runtime_rejects_unregistered_events_before_persistence(self):
        event=EventEnvelope("unregistered","TIA",{},"corr-runtime")
        with self.assertRaises(ValueError): self.runtime.publish(event,idempotency_key="bad")
        self.assertIsNone(self.runtime.outbox.get(event.event_id))
    def test_runtime_health_probe_reports_ready(self):
        result=self.runtime.check_health()
        self.assertTrue(result.snapshot.ready)
    def test_runtime_components_share_the_supplied_connection(self):
        self.assertIs(self.runtime.outbox.db,self.db)
        self.assertIs(self.runtime.inbox.db,self.db)
        self.assertIs(self.runtime.scheduler.db,self.db)
    def test_metrics_can_be_disabled_without_disabling_health(self):
        self.db.close()
        other=sqlite3.connect(":memory:")
        registry=EventContractRegistry()
        registry.register(EventContract("platform.task",1,{"task":JsonKind.STRING}))
        runtime=PlatformRuntime(other,consumer_name="no-metrics",contracts=registry,handlers={},options=RuntimeOptions(metrics_enabled=False))
        self.assertIsNone(runtime.metrics)
        self.assertTrue(runtime.check_health().snapshot.ready)
        other.close()
if __name__=="__main__": unittest.main()
