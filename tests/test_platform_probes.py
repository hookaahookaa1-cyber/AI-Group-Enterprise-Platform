import sqlite3
import unittest
from datetime import datetime, timezone, timedelta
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
    def test_oldest_pending_age_uses_created_timestamp_and_excludes_claimed_events(self):
        self.publish("old-pending")
        self.publish("claimed")
        now = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
        self.db.execute(
            "UPDATE platform_event_outbox SET created_at=?, available_at=? WHERE idempotency_key=?",
            ((now - timedelta(seconds=120)).isoformat(),
             (now - timedelta(seconds=120)).isoformat(), "old-pending"),
        )
        self.db.execute(
            "UPDATE platform_event_outbox SET created_at=?, available_at=? WHERE idempotency_key=?",
            ((now - timedelta(seconds=300)).isoformat(),
             (now - timedelta(seconds=300)).isoformat(), "claimed"),
        )
        self.db.commit()
        delivery = self.outbox.claim(limit=1, now=now)
        self.assertEqual(len(delivery), 1)
        result = SQLiteOutboxHealthProbe(self.outbox, self.health, metrics=self.metrics).check(now=now)
        self.assertEqual(result.pending, 1)
        self.assertAlmostEqual(result.oldest_pending_age_seconds, 120.0)
        self.assertEqual(
            self.metrics.snapshot()["gauges"][(
                "event_outbox.oldest_pending_age_seconds", (("service", "event-outbox"),)
            )], 120.0,
        )

    def test_malformed_pending_timestamp_fails_closed(self):
        self.publish("corrupt")
        self.db.execute(
            "UPDATE platform_event_outbox SET created_at=? WHERE idempotency_key=?",
            ("not-a-timestamp", "corrupt"),
        )
        self.db.commit()
        result = SQLiteOutboxHealthProbe(self.outbox, self.health).check(
            now=datetime(2026, 11, 29, 12, tzinfo=timezone.utc),
        )
        self.assertEqual(result.snapshot.state, HealthState.UNHEALTHY)
        self.assertEqual(result.snapshot.checks[0].reason_code, "OUTBOX_STATE_INVALID")

    def test_naive_probe_time_is_rejected(self):
        with self.assertRaises(ValueError):
            SQLiteOutboxHealthProbe(self.outbox, self.health).check(now=datetime(2026, 11, 29, 12))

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
