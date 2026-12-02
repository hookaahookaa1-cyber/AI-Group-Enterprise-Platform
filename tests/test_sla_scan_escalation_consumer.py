"""End-to-end synthetic acceptance for SLA scan → internal review cases."""
import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.consumer_uow import SQLiteConsumerUnitOfWorkFactory
from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox
from ai_group_platform.inbox import SQLiteConsumerInbox
from ai_group_platform.worker import EventWorker
from ai_group_platform.schedule_store import RecurringSchedule
from group_foundation.models import Scope
from group_operating_systems.tasks.sla_models import TaskSLARecord
from group_operating_systems.tasks.sla_repository import SQLiteSLARepository
from group_operating_systems.tasks.sla_events import (
    SLA_SCAN_EVENT, build_sla_scan_schedule,
)
from group_operating_systems.tasks.sla_runtime import build_sla_scan_reference_runtime
from group_operating_systems.tasks.sla_escalation import (
    SLAScanEventHandler, SQLiteSLAReviewCaseRepository,
)


class SLAScanEscalationConsumerAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.sla = SQLiteSLARepository(self.db)
        self.review = SQLiteSLAReviewCaseRepository(self.db)
        self.outbox = SQLiteEventOutbox(self.db)
        self.inbox = SQLiteConsumerInbox(
            self.db,
            unit_of_work_factory=SQLiteConsumerUnitOfWorkFactory(
                self.db,
                repositories={
                    "sla_repository": self.sla,
                    "sla_review_repository": self.review,
                },
            ),
        )
        self.handler = SLAScanEventHandler(expected_scope=self.scope)
        self.worker = EventWorker(
            "d01-sla-review-consumer", self.outbox, self.inbox,
            {SLA_SCAN_EVENT: self.handler},
        )
        self.now = datetime(2026, 11, 28, 16, 0, tzinfo=timezone.utc)

    def tearDown(self):
        self.db.close()

    def test_review_case_constructor_rejects_active_caller_transaction_without_mutation(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute(
                "CREATE TABLE constructor_guard_sentinel (value TEXT PRIMARY KEY)"
            )
            connection.commit()
            original_row_factory = connection.row_factory
            connection.execute("BEGIN")
            connection.execute(
                "INSERT INTO constructor_guard_sentinel (value) VALUES (?)",
                ("preserve-me",),
            )

            with self.assertRaisesRegex(RuntimeError, "idle connection"):
                SQLiteSLAReviewCaseRepository(connection)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            self.assertEqual(
                "preserve-me",
                connection.execute(
                    "SELECT value FROM constructor_guard_sentinel"
                ).fetchone()[0],
            )
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='operations_sla_review_cases'"
            ).fetchone())
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index' "
                "AND name='idx_sla_review_cases_business_status'"
            ).fetchone())

            connection.rollback()
            self.assertIsNone(connection.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone())
        finally:
            connection.close()

    def test_reference_runtime_rejects_caller_transaction_before_composition(self):
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS constructor_guard_sentinel (value TEXT PRIMARY KEY)"
        )
        self.db.commit()
        self.db.execute("BEGIN")
        self.db.execute(
            "INSERT INTO constructor_guard_sentinel (value) VALUES (?)", ("preserve-me",)
        )

        with self.assertRaisesRegex(RuntimeError, "idle connection"):
            build_sla_scan_reference_runtime(
                connection=self.db, scope=self.scope,
            )

        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            "preserve-me",
            self.db.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone()[0],
        )
        self.db.rollback()
        self.assertIsNone(self.db.execute(
            "SELECT value FROM constructor_guard_sentinel"
        ).fetchone())

    def add_sla(self, sla_id, *, due, escalation, status="on_track"):
        record = TaskSLARecord(
            sla_id=sla_id, task_id="TASK-" + sla_id, scope=self.scope,
            service_id="OPS-SVC-001", priority="HIGH",
            started_at="2026-11-28T10:00:00+00:00",
            due_at=due, escalation_at=escalation,
            status=status,
        )
        self.sla.create_record(record)
        self.db.commit()

    def publish_scan(self, *, business_id="BUS-001", payload_business="BUS-001",
                     event_id="scan-event-1", occurred_at=None):
        event = EventEnvelope(
            SLA_SCAN_EVENT, business_id,
            {"group_id":"GROUP-001","company_id":"COMP-001",
             "business_id":payload_business,"service_id":"OPS-SVC-001"},
            "corr-sla-scan", event_id=event_id,
            occurred_at=occurred_at or self.now,
        )
        self.outbox.publish(event, idempotency_key="scan:" + event_id, available_at=event.occurred_at)

    def test_worker_creates_internal_target_review_without_declaring_breach(self):
        self.add_sla("SLA-001", due="2026-11-28T15:00:00+00:00",
                     escalation="2026-11-28T17:00:00+00:00")
        self.publish_scan()
        result = self.worker.run_once(now=self.now)
        self.assertEqual(result.acknowledged, 1)
        cases = self.review.list_open(business_id="BUS-001")
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].review_type, "TARGET_DUE_REVIEW")
        self.assertEqual(self.sla.get_record("SLA-001").status.value, "on_track")

    def test_escalation_due_creates_escalation_review_and_replay_is_idempotent(self):
        self.add_sla("SLA-002", due="2026-11-28T14:00:00+00:00",
                     escalation="2026-11-28T15:00:00+00:00")
        self.publish_scan()
        first = self.worker.run_once(now=self.now)
        self.assertEqual(first.acknowledged, 1)
        # A second event for the same scan window cannot create a duplicate case.
        self.publish_scan(event_id="scan-event-2")
        second = self.worker.run_once(now=self.now)
        self.assertEqual(second.acknowledged, 1)
        cases = self.review.list_open(business_id="BUS-001")
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].review_type, "ESCALATION_DUE_REVIEW")
        self.assertEqual(cases[0].source_event_id, "scan-event-1")

    def test_business_scope_mismatch_is_retried_and_no_case_is_created(self):
        self.add_sla("SLA-003", due="2026-11-28T14:00:00+00:00",
                     escalation="2026-11-28T15:00:00+00:00")
        self.publish_scan(business_id="BUS-OTHER", payload_business="BUS-001")
        result = self.worker.run_once(now=self.now)
        self.assertEqual(result.retried, 1)
        self.assertEqual(self.review.list_open(business_id="BUS-001"), ())

    def test_expected_scope_is_enforced(self):
        self.add_sla("SLA-004", due="2026-11-28T14:00:00+00:00",
                     escalation="2026-11-28T15:00:00+00:00")
        other = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-OTHER")
        worker = EventWorker(
            "wrong-scope-consumer", self.outbox, self.inbox,
            {SLA_SCAN_EVENT: SLAScanEventHandler(expected_scope=other)},
        )
        self.publish_scan()
        result = worker.run_once(now=self.now)
        self.assertEqual(result.retried, 1)
        self.assertEqual(self.review.list_open(business_id="BUS-001"), ())


    def test_scheduler_to_worker_reference_composition_runs_full_path(self):
        runtime = build_sla_scan_reference_runtime(
            connection=self.db, scope=self.scope,
        )
        record = TaskSLARecord(
            sla_id="SLA-FULL-PATH", task_id="TASK-FULL-PATH",
            scope=self.scope, service_id="OPS-SVC-001", priority="HIGH",
            started_at="2026-11-28T10:00:00+00:00",
            due_at="2026-11-28T15:00:00+00:00",
            escalation_at="2026-11-28T17:00:00+00:00",
            status="on_track",
        )
        runtime.sla_repository.create_record(record)
        self.db.commit()
        schedule = build_sla_scan_schedule(
            schedule_id="sla-scan:BUS-001:OPS-SVC-001",
            scope=self.scope, service_id="OPS-SVC-001",
            interval_seconds=300, first_run_at=self.now,
            correlation_id="corr-full-path",
        )
        runtime.register_schedule(schedule)
        self.assertEqual(runtime.scheduler.tick(now=self.now).events_published, 0)
        enabled = self.db.execute(
            "SELECT enabled FROM platform_recurring_schedules WHERE schedule_id=?",
            (schedule.schedule_id,),
        ).fetchone()[0]
        self.assertEqual(enabled, 0)
        self.assertTrue(runtime.scheduler.set_enabled(schedule.schedule_id, True))

        cycle = runtime.run_cycle(now=self.now)
        self.assertEqual(cycle.schedule.events_published, 1)
        self.assertEqual((cycle.worker.claimed, cycle.worker.acknowledged, cycle.worker.retried), (1, 1, 0))
        cases = runtime.review_repository.list_open(business_id="BUS-001")
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].sla_id, "SLA-FULL-PATH")
        self.assertEqual(cases[0].review_type, "TARGET_DUE_REVIEW")
        self.assertEqual(runtime.sla_repository.get_record("SLA-FULL-PATH").status.value, "on_track")

        # A later scheduled scan is delivered, but the review case remains unique.
        later = self.now.replace(minute=5)
        next_cycle = runtime.run_cycle(now=later)
        self.assertEqual(next_cycle.schedule.events_published, 1)
        self.assertEqual(next_cycle.worker.acknowledged, 1)
        self.assertEqual(len(runtime.review_repository.list_open(business_id="BUS-001")), 1)


    def test_composed_runtime_rolls_back_review_and_inbox_then_recovers(self):
        runtime = build_sla_scan_reference_runtime(
            connection=self.db, scope=self.scope,
        )
        record = TaskSLARecord(
            sla_id="SLA-RECOVERY", task_id="TASK-RECOVERY",
            scope=self.scope, service_id="OPS-SVC-001", priority="HIGH",
            started_at="2026-11-28T10:00:00+00:00",
            due_at="2026-11-28T15:00:00+00:00",
            escalation_at="2026-11-28T17:00:00+00:00",
            status="on_track",
        )
        runtime.sla_repository.create_record(record)
        self.db.commit()
        recovery_schedule = build_sla_scan_schedule(
            schedule_id="sla-scan:BUS-001:RECOVERY",
            scope=self.scope, service_id="OPS-SVC-001",
            interval_seconds=300, first_run_at=self.now,
            correlation_id="corr-sla-recovery",
        )
        runtime.register_schedule(recovery_schedule)
        self.assertEqual(runtime.scheduler.tick(now=self.now).events_published, 0)
        runtime.scheduler.set_enabled(recovery_schedule.schedule_id, True)

        self.db.execute("""
            CREATE TRIGGER fail_sla_review_insert
            BEFORE INSERT ON operations_sla_review_cases
            BEGIN
                SELECT RAISE(ABORT, 'synthetic review persistence failure');
            END
        """)
        self.db.commit()
        failed_cycle = runtime.run_cycle(now=self.now)
        self.assertEqual(failed_cycle.schedule.events_published, 1)
        self.assertEqual((failed_cycle.worker.retried, failed_cycle.worker.acknowledged), (1, 0))
        self.assertEqual(runtime.review_repository.list_open(business_id="BUS-001"), ())
        inbox_count = self.db.execute(
            "SELECT COUNT(*) FROM platform_consumer_inbox"
        ).fetchone()[0]
        self.assertEqual(inbox_count, 0)

        self.db.execute("DROP TRIGGER fail_sla_review_insert")
        self.db.commit()
        recovered_cycle = runtime.run_cycle(now=self.now.replace(second=3))
        self.assertEqual(recovered_cycle.schedule.events_published, 0)
        self.assertEqual((recovered_cycle.worker.acknowledged, recovered_cycle.worker.retried), (1, 0))
        cases = runtime.review_repository.list_open(business_id="BUS-001")
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].sla_id, "SLA-RECOVERY")
        inbox_count_after = self.db.execute(
            "SELECT COUNT(*) FROM platform_consumer_inbox"
        ).fetchone()[0]
        self.assertEqual(inbox_count_after, 1)

    def test_schedule_registration_rejects_short_interval_and_missing_service(self):
        runtime = build_sla_scan_reference_runtime(
            connection=self.db, scope=self.scope,
        )
        base_payload = {
            "group_id": "GROUP-001",
            "company_id": "COMP-001",
            "business_id": "BUS-001",
            "service_id": "OPS-SVC-001",
        }
        too_fast = RecurringSchedule(
            "too-fast", "BUS-001", SLA_SCAN_EVENT, base_payload,
            "corr-too-fast", 30, self.now,
        )
        with self.assertRaisesRegex(ValueError, "at least 60 seconds"):
            runtime.register_schedule(too_fast)
        no_service = RecurringSchedule(
            "no-service", "BUS-001", SLA_SCAN_EVENT,
            {**base_payload, "service_id": ""},
            "corr-no-service", 300, self.now,
        )
        with self.assertRaisesRegex(ValueError, "service_id"):
            runtime.register_schedule(no_service)
        count = self.db.execute(
            "SELECT COUNT(*) FROM platform_recurring_schedules"
        ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_reference_runtime_rejects_non_business_scope(self):
        with self.assertRaises(ValueError):
            build_sla_scan_reference_runtime(
                connection=self.db, scope=Scope("GROUP-001"),
            )

    def test_duplicate_event_delivery_does_not_duplicate_case(self):
        self.add_sla("SLA-005", due="2026-11-28T14:00:00+00:00",
                     escalation="2026-11-28T15:00:00+00:00")
        self.publish_scan()
        first = self.worker.run_once(now=self.now)
        self.assertEqual(first.acknowledged, 1)
        # Directly replaying the same event uses the transactional inbox marker.
        event = self.outbox.get("scan-event-1").envelope
        processed = self.inbox.process_once(
            "d01-sla-review-consumer", event, self.handler,
        )
        self.assertFalse(processed)
        self.assertEqual(len(self.review.list_open(business_id="BUS-001")), 1)


if __name__ == "__main__":
    unittest.main()
