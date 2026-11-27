import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.health import HealthRegistry, HealthState
from ai_group_platform.incidents import (
    HealthIncidentBridge, IncidentNotFound, IncidentSeverity, IncidentStatus,
    InvalidIncidentTransition, SQLiteIncidentRegistry,
)


class IncidentRegistryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.registry = SQLiteIncidentRegistry(self.db)
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)

    def tearDown(self):
        self.db.close()

    def open(self, business_id="BUS-001", incident_id="INC-001"):
        return self.registry.open_or_get(
            business_id=business_id, service_id="event-outbox",
            fingerprint="health:event-outbox:OUTBOX_UNAVAILABLE",
            severity=IncidentSeverity.CRITICAL, reason_code="OUTBOX_UNAVAILABLE",
            incident_id=incident_id, occurred_at=self.now,
        )

    def test_active_incidents_are_deduplicated_within_business_scope(self):
        first, created = self.open()
        second, created_again = self.open(incident_id="INC-DUPLICATE")
        other_business, other_created = self.open("BUS-002", "INC-OTHER")
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(first.incident_id, second.incident_id)
        self.assertTrue(other_created)
        self.assertNotEqual(first.incident_id, other_business.incident_id)

    def test_incident_lifecycle_and_audit_history(self):
        incident, _ = self.open()
        acknowledged = self.registry.transition(
            incident.incident_id, business_id="BUS-001",
            target=IncidentStatus.ACKNOWLEDGED, actor_id="EMP-OPS",
            reason_code="OPERATOR_ACKNOWLEDGED", occurred_at=self.now,
        )
        mitigating = self.registry.transition(
            incident.incident_id, business_id="BUS-001",
            target=IncidentStatus.MITIGATING, actor_id="EMP-OPS",
            reason_code="MITIGATION_STARTED", occurred_at=self.now,
        )
        resolved = self.registry.transition(
            incident.incident_id, business_id="BUS-001",
            target=IncidentStatus.RESOLVED, actor_id="EMP-OPS",
            reason_code="SERVICE_RESTORED", occurred_at=self.now,
        )
        closed = self.registry.transition(
            incident.incident_id, business_id="BUS-001",
            target=IncidentStatus.CLOSED, actor_id="EMP-OWNER",
            reason_code="OWNER_CLOSED", occurred_at=self.now,
        )
        self.assertEqual(acknowledged.acknowledged_by, "EMP-OPS")
        self.assertEqual(mitigating.status, IncidentStatus.MITIGATING)
        self.assertEqual(resolved.resolved_by, "EMP-OPS")
        self.assertEqual(resolved.resolution_code, "SERVICE_RESTORED")
        self.assertEqual(closed.status, IncidentStatus.CLOSED)
        self.assertEqual([e.action for e in self.registry.history(incident.incident_id, business_id="BUS-001")],
                         ["OPENED", "ACKNOWLEDGED", "MITIGATING", "RESOLVED", "CLOSED"])
        self.assertEqual(self.registry.list_active(business_id="BUS-001"), ())

    def test_invalid_transitions_and_cross_business_reads_fail_closed(self):
        incident, _ = self.open()
        with self.assertRaises(InvalidIncidentTransition):
            self.registry.transition(
                incident.incident_id, business_id="BUS-001",
                target=IncidentStatus.CLOSED, actor_id="EMP-OPS",
                reason_code="CLOSE_TOO_EARLY",
            )
        with self.assertRaises(IncidentNotFound):
            self.registry.get(incident.incident_id, business_id="BUS-OTHER")
        with self.assertRaises(ValueError):
            self.registry.transition(
                incident.incident_id, business_id="BUS-001",
                target=IncidentStatus.ACKNOWLEDGED, actor_id="EMP-OPS",
                reason_code="free form explanation",
            )

    def test_health_bridge_creates_deduplicated_incident_for_nonhealthy_checks(self):
        health = HealthRegistry()
        health.record("event-outbox", HealthState.UNHEALTHY, critical=True,
                      checked_at=self.now, reason_code="OUTBOX_UNAVAILABLE")
        health.record("optional-search", HealthState.DEGRADED, critical=False,
                      checked_at=self.now, reason_code="QUOTA_LIMIT")
        health.record("database", HealthState.HEALTHY, critical=True, checked_at=self.now)
        bridge = HealthIncidentBridge(self.registry)
        first = bridge.record_snapshot("BUS-001", health.snapshot(), occurred_at=self.now)
        second = bridge.record_snapshot("BUS-001", health.snapshot(), occurred_at=self.now)
        self.assertEqual(len(first), 2)
        self.assertEqual(len(second), 2)
        self.assertEqual(first[0].severity, IncidentSeverity.CRITICAL)
        self.assertEqual(first[1].severity, IncidentSeverity.MEDIUM)
        self.assertEqual(len(self.registry.list_active(business_id="BUS-001")), 2)

    def test_runtime_records_deduplicated_outbox_health_incident(self):
        from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
        from ai_group_platform.events import EventEnvelope
        from ai_group_platform.runtime import PlatformRuntime, RuntimeOptions

        connection = sqlite3.connect(":memory:")
        try:
            contracts = EventContractRegistry()
            contracts.register(EventContract("incident.test", 1, {"task": JsonKind.STRING}))
            runtime = PlatformRuntime(
                connection, consumer_name="incident-runtime", contracts=contracts,
                handlers={}, options=RuntimeOptions(
                    outbox_warning_pending=0, outbox_critical_pending=1,
                ),
            )
            event = EventEnvelope("incident.test", "TIA", {"task": "pending"}, "incident-correlation")
            runtime.publish(event, idempotency_key="incident-pending-1")
            first = runtime.record_health_incidents("BUS-001")
            second = runtime.record_health_incidents("BUS-001")
            self.assertEqual(len(first), 1)
            self.assertEqual(len(second), 1)
            self.assertEqual(first[0].incident_id, second[0].incident_id)
            self.assertEqual(first[0].severity, IncidentSeverity.CRITICAL)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
