import unittest
from types import SimpleNamespace

from ai_group_platform.health import HealthRegistry, HealthState, MetricRegistry
from ai_group_platform.probes import AuditAnchorHealthProbe


class FakeCoordinator:
    def __init__(self, verification=None, error=None):
        self.verification = verification
        self.error = error
        self.calls = 0

    def verify(self, context):
        self.calls += 1
        if self.error:
            raise self.error
        return self.verification


class AuditAnchorHealthProbeTests(unittest.TestCase):
    def setUp(self):
        self.context = object()
        self.health = HealthRegistry()
        self.metrics = MetricRegistry()

    def probe(self, verification=None, error=None, warning=2, critical=5):
        return AuditAnchorHealthProbe(
            FakeCoordinator(verification, error), self.context, self.health,
            warning_unanchored=warning, critical_unanchored=critical,
            metrics=self.metrics,
        )

    @staticmethod
    def verification(*, valid=True, current=10, anchor=10, pending=0, reason=None):
        return SimpleNamespace(
            valid=valid, current_sequence=current, anchor_sequence=anchor,
            unanchored_events=pending, reason_code=reason,
        )

    def test_fully_anchored_valid_chain_is_healthy(self):
        result = self.probe(self.verification()).check()
        self.assertEqual(result.snapshot.state, HealthState.HEALTHY)
        self.assertEqual(result.unanchored_events, 0)
        gauges = self.metrics.snapshot()["gauges"]
        self.assertEqual(gauges[("audit_anchor.anchor_sequence", (("service", "audit-anchor"),))], 10.0)

    def test_unanchored_tail_degrades_at_explicit_warning_threshold(self):
        result = self.probe(self.verification(current=12, anchor=10, pending=2)).check()
        self.assertEqual(result.snapshot.state, HealthState.DEGRADED)
        self.assertEqual(result.reason_code, "AUDIT_ANCHOR_BACKLOG_HIGH")

    def test_unanchored_tail_fails_readiness_at_critical_threshold(self):
        result = self.probe(self.verification(current=15, anchor=10, pending=5)).check()
        self.assertEqual(result.snapshot.state, HealthState.UNHEALTHY)
        self.assertFalse(result.snapshot.ready)
        self.assertEqual(result.reason_code, "AUDIT_ANCHOR_BACKLOG_CRITICAL")

    def test_invalid_chain_or_external_anchor_is_unhealthy(self):
        result = self.probe(self.verification(valid=False, reason="AUDIT_ANCHOR_MISMATCH")).check()
        self.assertEqual(result.snapshot.state, HealthState.UNHEALTHY)
        self.assertEqual(result.reason_code, "AUDIT_ANCHOR_MISMATCH")

    def test_unanchored_history_is_not_reported_as_healthy(self):
        result = self.probe(self.verification(valid=False, anchor=None, pending=10,
                                              reason="AUDIT_CHAIN_NOT_ANCHORED")).check()
        self.assertEqual(result.snapshot.state, HealthState.UNHEALTHY)
        self.assertEqual(result.reason_code, "AUDIT_CHAIN_NOT_ANCHORED")

    def test_anchor_backend_or_authorization_failure_fails_closed_without_exception_leak(self):
        result = self.probe(error=RuntimeError("private backend detail")).check()
        self.assertEqual(result.snapshot.state, HealthState.UNHEALTHY)
        self.assertEqual(result.reason_code, "AUDIT_ANCHOR_CHECK_FAILED")
        self.assertNotIn("private backend detail", repr(result))
        counters = self.metrics.snapshot()["counters"]
        self.assertEqual(counters[("audit_anchor.health_probe_failures", (("service", "audit-anchor"),))], 1)

    def test_policy_thresholds_are_mandatory_and_validated(self):
        with self.assertRaises(ValueError):
            AuditAnchorHealthProbe(FakeCoordinator(), self.context, self.health,
                                   warning_unanchored=True, critical_unanchored=5)
        with self.assertRaises(ValueError):
            AuditAnchorHealthProbe(FakeCoordinator(), self.context, self.health,
                                   warning_unanchored=5, critical_unanchored=5)

    def test_probe_uses_supplied_trusted_context(self):
        coordinator = FakeCoordinator(self.verification())
        probe = AuditAnchorHealthProbe(
            coordinator, self.context, self.health,
            warning_unanchored=2, critical_unanchored=5,
        )
        probe.check()
        self.assertEqual(coordinator.calls, 1)


if __name__ == "__main__":
    unittest.main()
