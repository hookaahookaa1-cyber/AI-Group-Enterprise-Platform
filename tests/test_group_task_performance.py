"""Tests for observed task performance metrics."""

import unittest

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.tasks import TaskLifecyclePolicy, TaskRecord
from group_operating_systems.performance import TaskPerformanceCalculator


class TaskPerformanceCalculatorTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

    def _task(self, task_id, *, due_at=None, created_at="2026-11-02T09:00:00Z"):
        return TaskRecord(
            task_id=task_id,
            scope=self.scope,
            title=f"Task {task_id}",
            created_by="EMP-005",
            assignee_id="EMP-002",
            due_at=due_at,
            created_at=created_at,
        )

    def _move(self, task, target, at, reason=""):
        return TaskLifecyclePolicy.transition(
            task, target=target, actor_id="EMP-002",
            occurred_at=at, reason=reason,
        )

    def _complete(self, task, completed_at):
        task = self._move(task, AssignmentStatus.ASSIGNED, "2026-11-02T09:01:00Z")
        task = self._move(task, AssignmentStatus.ACCEPTED, "2026-11-02T09:02:00Z")
        task = self._move(task, AssignmentStatus.IN_PROGRESS, "2026-11-02T09:03:00Z")
        task = self._move(task, AssignmentStatus.PENDING_REVIEW, "2026-11-02T09:04:00Z")
        return self._move(task, AssignmentStatus.COMPLETED, completed_at)

    def test_counts_and_rates_are_based_on_observed_task_evidence(self):
        on_time = self._complete(
            self._task("TSK-001", due_at="2026-11-05T00:00:00Z"),
            "2026-11-04T12:00:00Z",
        )
        overdue = self._move(
            self._move(
                self._move(self._task("TSK-002", due_at="2026-11-10T00:00:00Z"),
                           AssignmentStatus.ASSIGNED, "2026-11-02T10:00:00Z"),
                AssignmentStatus.ACCEPTED, "2026-11-02T10:01:00Z"),
            AssignmentStatus.IN_PROGRESS, "2026-11-02T10:02:00Z",
        )
        cancelled = self._move(
            self._task("TSK-003"),
            AssignmentStatus.CANCELLED,
            "2026-11-03T09:00:00Z",
            reason="No longer required",
        )
        completed_without_due = self._complete(
            self._task("TSK-004"),
            "2026-11-04T12:00:00Z",
        )
        snapshot = TaskPerformanceCalculator.calculate(
            [on_time, overdue, cancelled, completed_without_due],
            scope=self.scope,
            period_start="2026-11-01T00:00:00Z",
            period_end="2026-12-01T00:00:00Z",
            as_of="2026-11-27T00:00:00Z",
        )
        self.assertEqual(snapshot.total_tasks, 4)
        self.assertEqual(snapshot.completed_tasks, 2)
        self.assertEqual(snapshot.cancelled_tasks, 1)
        self.assertEqual(snapshot.open_tasks, 1)
        self.assertEqual(snapshot.overdue_open_tasks, 1)
        self.assertEqual(snapshot.completed_with_due_date, 1)
        self.assertEqual(snapshot.on_time_completed_tasks, 1)
        self.assertAlmostEqual(snapshot.completion_rate, 2 / 3)
        self.assertEqual(snapshot.on_time_rate, 1.0)
        self.assertIn("TSK-001", snapshot.source_task_ids)

    def test_exact_scope_is_required_and_cross_business_data_is_rejected(self):
        other = TaskRecord(
            task_id="TSK-OTHER",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-002"),
            title="Other",
            created_by="EMP-005",
            created_at="2026-11-02T09:00:00Z",
        )
        with self.assertRaises(ValueError):
            TaskPerformanceCalculator.calculate(
                [other], scope=self.scope,
                period_start="2026-11-01T00:00:00Z",
                period_end="2026-12-01T00:00:00Z",
                as_of="2026-11-27T00:00:00Z",
            )

    def test_invalid_period_and_naive_timestamps_are_rejected(self):
        with self.assertRaises(ValueError):
            TaskPerformanceCalculator.calculate(
                [], scope=self.scope,
                period_start="2026-11-01T00:00:00",
                period_end="2026-12-01T00:00:00Z",
                as_of="2026-11-27T00:00:00Z",
            )


if __name__ == "__main__":
    unittest.main()
