"""Operational report builder, review and persistence tests."""

import sqlite3
import unittest

from group_foundation.models import Scope
from group_operating_systems.performance import TaskPerformanceSnapshot
from group_operating_systems.reports import (
    OperationalReportBuilder,
    ReportLifecyclePolicy,
    ReportStatus,
    SQLiteOperationalReportRepository,
    ReportConcurrencyConflict,
)


class OperationalReportTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteOperationalReportRepository(self.connection)
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.snapshot = TaskPerformanceSnapshot(
            scope=self.scope,
            period_start="2026-11-01T00:00:00Z",
            period_end="2026-12-01T00:00:00Z",
            as_of="2026-11-27T00:00:00Z",
            total_tasks=5,
            completed_tasks=3,
            cancelled_tasks=1,
            open_tasks=1,
            blocked_tasks=0,
            overdue_open_tasks=1,
            completed_with_due_date=2,
            on_time_completed_tasks=2,
            completion_rate=0.75,
            on_time_rate=1.0,
            source_task_ids=("TSK-001", "TSK-002", "TSK-003", "TSK-004", "TSK-005"),
            quality_notes=("missing_due_date:1",),
        )

    def tearDown(self):
        self.connection.close()

    def test_builder_preserves_sources_and_quality_notes(self):
        report = OperationalReportBuilder.from_task_performance(
            self.snapshot,
            report_id="RPT-001",
            prepared_by="EMP-005",
            generated_at="2026-11-27T08:00:00Z",
        )
        self.assertEqual(report.report_type.value, "performance")
        self.assertEqual(len(report.source_refs), 5)
        self.assertEqual(report.quality_notes, ("missing_due_date:1",))
        self.assertIn("75.0%", report.summary)

    def test_review_is_not_formal_approval_and_is_versioned(self):
        report = OperationalReportBuilder.from_task_performance(
            self.snapshot,
            report_id="RPT-002",
            prepared_by="EMP-005",
            generated_at="2026-11-27T08:00:00Z",
        )
        reviewed = ReportLifecyclePolicy.review(
            report, reviewer_id="EMP-001", occurred_at="2026-11-27T09:00:00Z"
        )
        self.assertEqual(reviewed.status, ReportStatus.REVIEWED)
        self.assertEqual(reviewed.version, 2)
        self.assertEqual(reviewed.reviewed_by, "EMP-001")
        archived = ReportLifecyclePolicy.archive(
            reviewed, actor_id="EMP-001", occurred_at="2026-12-01T09:00:00Z",
            reason="Reporting period closed",
        )
        self.assertEqual(archived.status, ReportStatus.ARCHIVED)

    def test_repository_roundtrip_scope_filter_and_version_conflict(self):
        report = OperationalReportBuilder.from_task_performance(
            self.snapshot,
            report_id="RPT-003",
            prepared_by="EMP-005",
            generated_at="2026-11-27T08:00:00Z",
        )
        self.repository.create(report)
        reviewed = ReportLifecyclePolicy.review(
            report, reviewer_id="EMP-001", occurred_at="2026-11-27T09:00:00Z"
        )
        self.repository.save(reviewed, expected_version=1)
        self.assertEqual(self.repository.get("RPT-003"), reviewed)
        self.assertEqual(self.repository.list_for_scope(self.scope), (reviewed,))
        with self.assertRaises(ReportConcurrencyConflict):
            self.repository.save(reviewed, expected_version=1)


if __name__ == "__main__":
    unittest.main()
