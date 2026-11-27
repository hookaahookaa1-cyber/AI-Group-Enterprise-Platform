"""Tests for the mobile dashboard projection builder."""

import unittest

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.mobile import MobileDashboardBuilder
from group_operating_systems.tasks import TaskLifecyclePolicy, TaskRecord


class MobileDashboardBuilderTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

    def test_builds_compact_dashboard_from_exact_scope_tasks(self):
        open_task = TaskRecord(
            task_id="TSK-001",
            scope=self.scope,
            title="Overdue task",
            created_by="EMP-005",
            assignee_id="EMP-002",
            due_at="2026-11-26T00:00:00Z",
        )
        completed = TaskLifecyclePolicy.transition(
            open_task,
            target=AssignmentStatus.ASSIGNED,
            actor_id="EMP-005",
            occurred_at="2026-11-25T10:00:00Z",
        )
        completed = TaskLifecyclePolicy.transition(
            completed,
            target=AssignmentStatus.ACCEPTED,
            actor_id="EMP-002",
            occurred_at="2026-11-25T10:05:00Z",
        )
        completed = TaskLifecyclePolicy.transition(
            completed,
            target=AssignmentStatus.IN_PROGRESS,
            actor_id="EMP-002",
            occurred_at="2026-11-25T10:10:00Z",
        )
        completed = TaskLifecyclePolicy.transition(
            completed,
            target=AssignmentStatus.PENDING_REVIEW,
            actor_id="EMP-002",
            occurred_at="2026-11-25T10:20:00Z",
        )
        completed = TaskLifecyclePolicy.transition(
            completed,
            target=AssignmentStatus.COMPLETED,
            actor_id="EMP-001",
            occurred_at="2026-11-25T10:30:00Z",
        )
        snapshot = MobileDashboardBuilder.build(
            [open_task, completed],
            scope=self.scope,
            generated_at="2026-11-27T08:00:00Z",
            as_of="2026-11-27T08:00:00Z",
            pending_approvals=2,
            active_incidents=1,
            recent_report_refs=("RPT-001",),
        )
        self.assertEqual(snapshot.open_tasks, 1)
        self.assertEqual(snapshot.overdue_tasks, 1)
        self.assertEqual(snapshot.pending_approvals, 2)
        self.assertEqual(snapshot.active_incidents, 1)
        self.assertEqual(snapshot.recent_report_refs, ("RPT-001",))

    def test_rejects_cross_scope_tasks_and_invalid_counts(self):
        other = TaskRecord(
            task_id="TSK-OTHER",
            scope=Scope("GRP-001", business_id="BUS-002"),
            title="Other business",
            created_by="EMP-005",
        )
        with self.assertRaises(ValueError):
            MobileDashboardBuilder.build(
                [other], scope=self.scope,
                generated_at="2026-11-27T08:00:00Z",
                as_of="2026-11-27T08:00:00Z",
                pending_approvals=0, active_incidents=0,
            )
        with self.assertRaises(ValueError):
            MobileDashboardBuilder.build(
                [], scope=self.scope,
                generated_at="2026-11-27T08:00:00Z",
                as_of="2026-11-27T08:00:00Z",
                pending_approvals=True, active_incidents=0,
            )


if __name__ == "__main__":
    unittest.main()
