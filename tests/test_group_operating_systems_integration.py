"""Cross-module Group Operating Systems integration test.

This validates domain/persistence composition only. Production authorization,
identity transport and service hosting remain separate integration work.
"""

import sqlite3
import unittest
from decimal import Decimal

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.finance import (
    FinanceControlPolicy, FinanceControlRecord, FinanceRecordType,
    FinanceStatus, SQLiteFinanceRepository,
)
from group_operating_systems.knowledge import (
    KnowledgeLifecyclePolicy, KnowledgeRecord, SQLiteKnowledgeRepository,
)
from group_operating_systems.meetings import (
    MeetingLifecyclePolicy, MeetingRecord, SQLiteMeetingRepository,
)
from group_operating_systems.mobile import MobileDashboardBuilder
from group_operating_systems.performance import TaskPerformanceCalculator
from group_operating_systems.reports import (
    OperationalReportBuilder, ReportLifecyclePolicy,
    SQLiteOperationalReportRepository,
)
from group_operating_systems.tasks import (
    TaskLifecyclePolicy, TaskRecord, SQLiteTaskRepository,
)


class GroupOperatingSystemsIntegrationTests(unittest.TestCase):
    def test_task_to_performance_report_meeting_knowledge_finance_and_mobile(self):
        connection = sqlite3.connect(":memory:")
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        # Task lifecycle and durable reference persistence.
        tasks = SQLiteTaskRepository(connection)
        # Compose repositories before the integration flow opens its Unit of Work.
        meetings = SQLiteMeetingRepository(connection)
        reports = SQLiteOperationalReportRepository(connection)
        knowledge_repo = SQLiteKnowledgeRepository(connection)
        # Compose finance persistence before the cross-module Unit of Work begins.
        finance_repo = SQLiteFinanceRepository(connection)
        task = TaskRecord(
            task_id="TSK-INT-001",
            scope=scope,
            title="Complete supplier verification",
            created_by="EMP-005",
            assignee_id="EMP-002",
            due_at="2026-11-30T00:00:00Z",
            created_at="2026-11-27T07:00:00Z",
        )
        tasks.create(task)
        for status, actor, timestamp in (
            (AssignmentStatus.ASSIGNED, "EMP-005", "2026-11-27T07:05:00Z"),
            (AssignmentStatus.ACCEPTED, "EMP-002", "2026-11-27T07:10:00Z"),
            (AssignmentStatus.IN_PROGRESS, "EMP-002", "2026-11-27T07:15:00Z"),
            (AssignmentStatus.PENDING_REVIEW, "EMP-002", "2026-11-27T08:00:00Z"),
            (AssignmentStatus.COMPLETED, "EMP-001", "2026-11-27T08:30:00Z"),
        ):
            task = TaskLifecyclePolicy.transition(
                task, target=status, actor_id=actor, occurred_at=timestamp,
            )
            tasks.save(task, expected_version=task.version - 1)
        self.assertEqual(tasks.get(task.task_id).status, AssignmentStatus.COMPLETED)

        # Performance metrics are derived from task history, not manual scores.
        snapshot = TaskPerformanceCalculator.calculate(
            [task], scope=scope,
            period_start="2026-11-01T00:00:00Z",
            period_end="2026-12-01T00:00:00Z",
            as_of="2026-11-27T09:00:00Z",
        )
        self.assertEqual(snapshot.completion_rate, 1.0)
        self.assertEqual(snapshot.on_time_rate, 1.0)

        # Reports preserve traceable source references and explicit review state.
        report = OperationalReportBuilder.from_task_performance(
            snapshot, report_id="RPT-INT-001", prepared_by="EMP-005",
            generated_at="2026-11-27T09:00:00Z",
        )
        reports.create(report)
        report = ReportLifecyclePolicy.review(
            report, reviewer_id="EMP-001", occurred_at="2026-11-27T09:05:00Z",
        )
        reports.save(report, expected_version=1)
        self.assertEqual(reports.get(report.report_id).status.value, "reviewed")

        # Meeting outcomes link to task/decision records without duplicating them.
        meeting = MeetingRecord(
            meeting_id="MTG-INT-001", scope=scope,
            title="Supplier Verification Review", organizer_id="EMP-005",
            scheduled_at="2026-11-27T08:00:00Z",
            participants=("EMP-001", "EMP-002", "EMP-005"),
            agenda=("Review verification outcome",),
        )
        meetings.create(meeting)
        meeting = MeetingLifecyclePolicy.start(
            meeting, actor_id="EMP-005", occurred_at="2026-11-27T08:00:00Z",
        )
        meetings.save(meeting, expected_version=1)
        meeting = MeetingLifecyclePolicy.complete(
            meeting, actor_id="EMP-005", occurred_at="2026-11-27T09:10:00Z",
            minutes="Supplier verification completed and recorded.",
            task_refs=(task.task_id,), decision_refs=("DEC-INT-001",),
        )
        meetings.save(meeting, expected_version=2)
        self.assertEqual(meetings.get(meeting.meeting_id).task_refs, (task.task_id,))

        # Knowledge records retain evidence references, not document bytes.
        knowledge = KnowledgeRecord(
            record_id="KNW-INT-001", scope=scope,
            title="Supplier Verification Result", category="supplier_intelligence",
            owner_id="EMP-006", source_refs=("SRC-INT-001",),
            evidence_refs=("EVD-INT-001",), created_at="2026-11-27T09:00:00Z",
        )
        knowledge_repo.create(knowledge)
        knowledge = KnowledgeLifecyclePolicy.review(
            knowledge, reviewer_id="EMP-007", occurred_at="2026-11-27T09:15:00Z",
        )
        knowledge_repo.save(knowledge, expected_version=1)
        self.assertEqual(knowledge_repo.get(knowledge.record_id).status.value, "reviewed")

        # Finance approval records approval only; it does not execute a commitment.
        finance_repo = SQLiteFinanceRepository(connection)
        finance = FinanceControlRecord(
            record_id="FIN-INT-001", scope=scope,
            record_type=FinanceRecordType.COMMITMENT_REQUEST,
            description="Proposed supplier verification service",
            amount=Decimal("100.00"), currency="USD",
            created_by="EMP-003", category="professional_services",
            created_at="2026-11-27T09:00:00Z",
        )
        finance_repo.create(finance)
        finance = FinanceControlPolicy.submit_for_approval(
            finance, actor_id="EMP-003", occurred_at="2026-11-27T09:20:00Z",
            approval_request_id="APR-INT-001", evidence_refs=("EVD-INT-001",),
        )
        finance_repo.save(finance, expected_version=1)
        finance = FinanceControlPolicy.record_approval(
            finance, actor_id="EMP-001", occurred_at="2026-11-27T09:30:00Z",
            approval_request_id="APR-INT-001", approval_verified=True,
        )
        finance_repo.save(finance, expected_version=2)
        self.assertEqual(finance_repo.get(finance.record_id).status, FinanceStatus.APPROVED)

        # Mobile read model composes only authorized snapshots supplied by caller.
        dashboard = MobileDashboardBuilder.build(
            [task], scope=scope,
            generated_at="2026-11-27T09:40:00Z",
            as_of="2026-11-27T09:40:00Z",
            pending_approvals=0, active_incidents=0,
            recent_report_refs=(report.report_id,),
        )
        self.assertEqual(dashboard.open_tasks, 0)
        self.assertEqual(dashboard.overdue_tasks, 0)
        self.assertEqual(dashboard.recent_report_refs, (report.report_id,))
        connection.close()


if __name__ == "__main__":
    unittest.main()
