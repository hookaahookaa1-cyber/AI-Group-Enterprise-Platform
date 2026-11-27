import unittest
from datetime import datetime
from ai_group_platform.health import HealthRegistry,HealthState,MetricRegistry
class HealthRegistryTests(unittest.TestCase):
    def test_critical_health_controls_readiness(self):
        registry=HealthRegistry(); registry.record("api",HealthState.HEALTHY); registry.record("database",HealthState.UNHEALTHY,critical=True,reason_code="CONNECTION_FAILED"); snap=registry.snapshot(); self.assertFalse(snap.ready); self.assertEqual(snap.state,HealthState.UNHEALTHY)
    def test_noncritical_degradation_does_not_block_readiness(self):
        registry=HealthRegistry(); registry.record("api",HealthState.HEALTHY); registry.record("optional-search",HealthState.DEGRADED,critical=False,reason_code="QUOTA_LIMIT"); snap=registry.snapshot(); self.assertTrue(snap.ready); self.assertEqual(snap.state,HealthState.DEGRADED)
    def test_unknown_critical_service_is_not_ready(self):
        registry=HealthRegistry(); registry.record("database",HealthState.UNKNOWN); self.assertFalse(registry.snapshot().ready)
    def test_health_inputs_are_bounded_and_timezone_aware(self):
        registry=HealthRegistry()
        with self.assertRaises(ValueError): registry.record("db",HealthState.HEALTHY,reason_code="database connection failed")
        with self.assertRaises(ValueError): registry.record("db",HealthState.HEALTHY,checked_at=datetime(2026,1,1))
        with self.assertRaises(ValueError): registry.record("db",HealthState.HEALTHY,latency_ms=-1)
        with self.assertRaises(ValueError): registry.record("db",HealthState.HEALTHY,critical="false")
        with self.assertRaises(ValueError): registry.snapshot(max_age_seconds=True)


    def test_stale_critical_health_check_becomes_unknown_and_not_ready(self):
        from datetime import datetime, timezone, timedelta
        registry=HealthRegistry()
        checked=datetime(2026,11,27,10,0,tzinfo=timezone.utc)
        registry.record("database",HealthState.HEALTHY,checked_at=checked)
        snapshot=registry.snapshot(max_age_seconds=30,now=checked+timedelta(seconds=31))
        self.assertFalse(snapshot.ready)
        self.assertEqual(snapshot.state,HealthState.DEGRADED)
        self.assertEqual(snapshot.checks[0].state,HealthState.UNKNOWN)
        self.assertEqual(snapshot.checks[0].reason_code,"STALE_HEALTH_CHECK")

    def test_fresh_health_check_remains_healthy(self):
        from datetime import datetime, timezone, timedelta
        registry=HealthRegistry()
        checked=datetime(2026,11,27,10,0,tzinfo=timezone.utc)
        registry.record("database",HealthState.HEALTHY,checked_at=checked)
        snapshot=registry.snapshot(max_age_seconds=30,now=checked+timedelta(seconds=30))
        self.assertTrue(snapshot.ready)
        self.assertEqual(snapshot.state,HealthState.HEALTHY)

    def test_health_freshness_arguments_are_validated(self):
        registry=HealthRegistry()
        with self.assertRaises(ValueError):
            registry.snapshot(max_age_seconds=float("inf"))

class MetricRegistryTests(unittest.TestCase):
    def test_counter_gauge_and_observation(self):
        metrics=MetricRegistry(); self.assertEqual(metrics.increment("requests.total",labels={"service":"api","outcome":"success"}),1); self.assertEqual(metrics.increment("requests.total",2,labels={"service":"api","outcome":"success"}),3); self.assertEqual(metrics.set_gauge("queue.depth",4,labels={"service":"events"}),4.0); self.assertEqual(metrics.observe("request.latency_ms",12,labels={"operation":"lookup"})["count"],1); self.assertEqual(metrics.observe("request.latency_ms",20,labels={"operation":"lookup"})["max"],20.0)
    def test_unbounded_or_sensitive_labels_are_rejected(self):
        metrics=MetricRegistry()
        with self.assertRaises(ValueError): metrics.increment("requests.total",labels={"customer_id":"123"})
        with self.assertRaises(ValueError): metrics.increment("requests.total",labels={"service":"secret key"})
    def test_invalid_metric_values_are_rejected(self):
        metrics=MetricRegistry()
        with self.assertRaises(ValueError): metrics.increment("requests.total",0)
        with self.assertRaises(ValueError): metrics.observe("latency",float("nan"))
        with self.assertRaises(ValueError): metrics.increment("requests.total",True)
        with self.assertRaises(ValueError): metrics.set_gauge("queue.depth",True)
        with self.assertRaises(ValueError): metrics.observe("latency",True)
if __name__=="__main__": unittest.main()

