"""Acceptance tests for the D01 recurring SLA scan scheduling boundary."""
import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.contracts import EventContractRegistry
from ai_group_platform.events import EventStatus, SQLiteEventOutbox
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import RecurringScheduler
from group_foundation.models import Scope
from group_operating_systems.tasks.sla_events import (
    SLA_SCAN_EVENT, build_sla_scan_schedule, register_sla_scan_contract,
)


class SLAScanScheduleAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.outbox = SQLiteEventOutbox(self.db)
        self.registry = EventContractRegistry()
        register_sla_scan_contract(self.registry)
        self.publisher = ContractAwarePublisher(self.registry, self.outbox)
        self.scheduler = RecurringScheduler(self.publisher)
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.now = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)

    def tearDown(self):
        self.db.close()

    def schedule(self):
        return build_sla_scan_schedule(
            schedule_id="sla-scan:BUS-001:OPS-SVC-001",
            scope=self.scope,
            service_id="OPS-SVC-001",
            interval_seconds=300,
            first_run_at=self.now,
            correlation_id="corr-sla-scan",
        )

    def test_factory_builds_exact_business_scoped_schedule_without_persisting(self):
        schedule = self.schedule()
        self.assertEqual(schedule.event_type, SLA_SCAN_EVENT)
        self.assertEqual(schedule.business_id, "BUS-001")
        self.assertEqual(dict(schedule.payload), {
            "group_id": "GROUP-001",
            "company_id": "COMP-001",
            "business_id": "BUS-001",
            "service_id": "OPS-SVC-001",
        })
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_recurring_schedules"
        ).fetchone()[0], 0)

    def test_scheduler_publishes_contract_valid_scan_event_once(self):
        self.scheduler.create(self.schedule())
        result = self.scheduler.tick(now=self.now)
        self.assertEqual(result.events_published, 1)
        deliveries = self.outbox.claim(now=self.now)
        self.assertEqual(len(deliveries), 1)
        event = deliveries[0].envelope
        self.assertEqual(event.event_type, SLA_SCAN_EVENT)
        self.assertEqual(event.business_id, "BUS-001")
        self.assertEqual(dict(event.payload)["service_id"], "OPS-SVC-001")
        self.assertEqual(self.scheduler.tick(now=self.now).events_published, 0)

    def test_disabled_schedule_does_not_publish(self):
        self.scheduler.create(self.schedule())
        self.assertTrue(self.scheduler.set_enabled("sla-scan:BUS-001:OPS-SVC-001", False))
        self.assertEqual(self.scheduler.tick(now=self.now).events_published, 0)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_event_outbox"
        ).fetchone()[0], 0)

    def test_schedule_requires_business_scope_and_safe_interval(self):
        with self.assertRaises(ValueError):
            build_sla_scan_schedule(
                schedule_id="group-wide", scope=Scope("GROUP-001"),
                service_id="OPS-SVC-001", interval_seconds=300,
                first_run_at=self.now, correlation_id="corr",
            )
        with self.assertRaises(ValueError):
            build_sla_scan_schedule(
                schedule_id="too-fast", scope=self.scope,
                service_id="OPS-SVC-001", interval_seconds=1,
                first_run_at=self.now, correlation_id="corr",
            )
        with self.assertRaises(ValueError):
            build_sla_scan_schedule(
                schedule_id="naive", scope=self.scope,
                service_id="OPS-SVC-001", interval_seconds=300,
                first_run_at=datetime(2026, 11, 28, 12, 0),
                correlation_id="corr",
            )

    def test_contract_rejects_unregistered_payload_shape(self):
        from ai_group_platform.events import EventEnvelope
        with self.assertRaises(ValueError):
            self.registry.validate(EventEnvelope(
                SLA_SCAN_EVENT, "BUS-001",
                {"group_id": "G", "business_id": "BUS-001", "service_id": "S", "unexpected": True},
                "corr",
            ))


if __name__ == "__main__":
    unittest.main()
