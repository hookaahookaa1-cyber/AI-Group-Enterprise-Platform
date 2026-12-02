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

    def test_constructor_rejects_caller_owned_transaction_before_schema_mutation(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("CREATE TABLE sentinel(value TEXT)")
            connection.execute("INSERT INTO sentinel(value) VALUES('preserve')")
            self.assertTrue(connection.in_transaction)
            original_row_factory = connection.row_factory

            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                SQLiteIncidentRegistry(connection)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='platform_incidents'"
            ).fetchone())
            self.assertEqual(
                connection.execute("SELECT value FROM sentinel").fetchone()[0],
                "preserve",
            )
            connection.rollback()
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM sentinel").fetchone()[0], 0)
        finally:
            connection.close()

    def test_open_or_get_rolls_back_on_base_exception_during_commit(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_next_commit = False

            def commit(self):
                if self.cancel_next_commit:
                    self.cancel_next_commit = False
                    raise SimulatedCancellation("cancel incident creation commit")
                return super().commit()

        connection = sqlite3.connect(":memory:", factory=InterruptibleConnection)
        try:
            registry = SQLiteIncidentRegistry(connection)
            connection.cancel_next_commit = True

            with self.assertRaisesRegex(SimulatedCancellation, "cancel incident creation"):
                registry.open_or_get(
                    business_id="BUS-001",
                    service_id="event-outbox",
                    fingerprint="health:event-outbox:CANCELLED",
                    severity=IncidentSeverity.HIGH,
                    reason_code="OUTBOX_CANCELLED",
                    incident_id="INC-CANCELLED",
                    occurred_at=self.now,
                )

            self.assertFalse(connection.in_transaction)
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0],
                0,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incident_events").fetchone()[0],
                0,
            )
        finally:
            connection.close()

    def test_transition_rolls_back_on_base_exception_during_commit(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_next_commit = False

            def commit(self):
                if self.cancel_next_commit:
                    self.cancel_next_commit = False
                    raise SimulatedCancellation("cancel incident transition commit")
                return super().commit()

        connection = sqlite3.connect(":memory:", factory=InterruptibleConnection)
        try:
            registry = SQLiteIncidentRegistry(connection)
            incident, created = registry.open_or_get(
                business_id="BUS-001",
                service_id="event-outbox",
                fingerprint="health:event-outbox:TRANSITION",
                severity=IncidentSeverity.HIGH,
                reason_code="OUTBOX_DETECTED",
                incident_id="INC-TRANSITION",
                occurred_at=self.now,
            )
            self.assertTrue(created)
            connection.cancel_next_commit = True

            with self.assertRaisesRegex(SimulatedCancellation, "cancel incident transition"):
                registry.transition(
                    incident.incident_id,
                    business_id="BUS-001",
                    target=IncidentStatus.ACKNOWLEDGED,
                    actor_id="EMP-OPS",
                    reason_code="OPERATOR_ACKNOWLEDGED",
                    occurred_at=self.now,
                )

            self.assertFalse(connection.in_transaction)
            self.assertEqual(
                registry.get(incident.incident_id, business_id="BUS-001").status,
                IncidentStatus.OPEN,
            )
            self.assertEqual(
                [event.action for event in registry.history(
                    incident.incident_id, business_id="BUS-001"
                )],
                ["OPENED"],
            )
        finally:
            connection.close()

    def test_open_or_get_preserves_caller_owned_commit_false_transaction(self):
        connection = sqlite3.connect(":memory:")
        try:
            registry = SQLiteIncidentRegistry(connection)
            connection.execute("BEGIN IMMEDIATE")

            incident, created = registry.open_or_get(
                business_id="BUS-001",
                service_id="event-outbox",
                fingerprint="health:event-outbox:CALLER-OWNED",
                severity=IncidentSeverity.MEDIUM,
                reason_code="OUTBOX_PENDING",
                incident_id="INC-CALLER-OWNED",
                occurred_at=self.now,
                commit=False,
            )

            self.assertTrue(created)
            self.assertEqual(incident.incident_id, "INC-CALLER-OWNED")
            self.assertTrue(connection.in_transaction)
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0],
                1,
            )
            connection.rollback()
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0],
                0,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incident_events").fetchone()[0],
                0,
            )
        finally:
            connection.close()

    def test_open_or_get_commit_false_preserves_caller_transaction_on_base_exception(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_event_insert = False

            def execute(self, sql, parameters=()):
                if self.cancel_event_insert and "INSERT INTO platform_incident_events" in sql:
                    self.cancel_event_insert = False
                    raise SimulatedCancellation("cancel caller-owned incident event append")
                return super().execute(sql, parameters)

        connection = sqlite3.connect(":memory:", factory=InterruptibleConnection)
        try:
            registry = SQLiteIncidentRegistry(connection)
            connection.execute("BEGIN IMMEDIATE")
            connection.cancel_event_insert = True

            with self.assertRaisesRegex(SimulatedCancellation, "caller-owned incident event"):
                registry.open_or_get(
                    business_id="BUS-001",
                    service_id="event-outbox",
                    fingerprint="health:event-outbox:CALLER-CANCELLED",
                    severity=IncidentSeverity.MEDIUM,
                    reason_code="OUTBOX_PENDING",
                    incident_id="INC-CALLER-CANCELLED",
                    occurred_at=self.now,
                    commit=False,
                )

            self.assertTrue(connection.in_transaction)
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0],
                1,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incident_events").fetchone()[0],
                0,
            )
            connection.rollback()
            self.assertFalse(connection.in_transaction)
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0],
                0,
            )
        finally:
            connection.close()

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
            first_by_service = {incident.service_id: incident for incident in first}
            second_by_service = {incident.service_id: incident for incident in second}
            self.assertIn("event-outbox", first_by_service)
            self.assertEqual(first_by_service, second_by_service)
            self.assertEqual(
                first_by_service["event-outbox"].severity,
                IncidentSeverity.CRITICAL,
            )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
