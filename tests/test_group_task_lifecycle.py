"""Unit tests for Group Operating Systems task lifecycle domain."""

import unittest

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.tasks import (
    TaskLifecyclePolicy,
    TaskRecord,
    TaskTransitionError,
)


class TaskLifecyclePolicyTests(unittest.TestCase):
    def setUp(self):
        self.task = TaskRecord(
            task_id="TSK-001",
            scope=Scope("GRP-001", business_id="BUS-001"),
            title="Prepare supplier verification report",
            created_by="EMP-005",
            assignee_id="EMP-002",
            created_at="2026-11-27T07:00:00Z",
        )

    def transition(self, task, target, **kwargs):
        return TaskLifecyclePolicy.transition(
            task,
            target=target,
            actor_id="EMP-002",
            occurred_at="2026-11-27T07:05:00Z",
            **kwargs,
        )

    def test_valid_lifecycle_is_immutable_and_versioned(self):
        assigned = self.transition(self.task, AssignmentStatus.ASSIGNED)
        accepted = self.transition(assigned, AssignmentStatus.ACCEPTED)
        started = self.transition(accepted, AssignmentStatus.IN_PROGRESS)
        review = self.transition(started, AssignmentStatus.PENDING_REVIEW)

        self.assertEqual(self.task.status, AssignmentStatus.DRAFT)
        self.assertEqual(review.status, AssignmentStatus.PENDING_REVIEW)
        self.assertEqual(review.version, 5)
        self.assertEqual(len(review.history), 4)
        self.assertEqual(review.history[-1].from_status, AssignmentStatus.IN_PROGRESS)

    def test_assignment_requires_an_assignee(self):
        unassigned = TaskRecord(
            task_id="TSK-002",
            scope=Scope("GRP-001"),
            title="Prepare report",
            created_by="EMP-005",
        )
        with self.assertRaises(TaskTransitionError):
            self.transition(unassigned, AssignmentStatus.ASSIGNED)
        assigned = self.transition(
            unassigned, AssignmentStatus.ASSIGNED, assignee_id="EMP-003"
        )
        self.assertEqual(assigned.assignee_id, "EMP-003")

    def test_block_and_cancel_require_a_reason(self):
        assigned = self.transition(self.task, AssignmentStatus.ASSIGNED)
        with self.assertRaises(TaskTransitionError):
            self.transition(assigned, AssignmentStatus.BLOCKED)
        blocked = self.transition(
            assigned, AssignmentStatus.BLOCKED, reason="Waiting for source documents"
        )
        self.assertEqual(blocked.status, AssignmentStatus.BLOCKED)

    def test_pending_approval_requires_governed_reference(self):
        assigned = self.transition(self.task, AssignmentStatus.ASSIGNED)
        accepted = self.transition(assigned, AssignmentStatus.ACCEPTED)
        started = self.transition(accepted, AssignmentStatus.IN_PROGRESS)
        review = self.transition(started, AssignmentStatus.PENDING_REVIEW)
        with self.assertRaises(TaskTransitionError):
            self.transition(review, AssignmentStatus.PENDING_APPROVAL)
        pending = self.transition(
            review,
            AssignmentStatus.PENDING_APPROVAL,
            approval_request_id="APR-001",
        )
        with self.assertRaises(TaskTransitionError):
            self.transition(pending, AssignmentStatus.COMPLETED)
        with self.assertRaises(TaskTransitionError):
            self.transition(
                pending,
                AssignmentStatus.COMPLETED,
                approval_confirmed=True,
                approval_request_id="APR-OTHER",
            )
        completed = self.transition(
            pending,
            AssignmentStatus.COMPLETED,
            approval_confirmed=True,
            approval_request_id="APR-001",
        )
        self.assertEqual(completed.status, AssignmentStatus.COMPLETED)

    def test_terminal_tasks_cannot_be_reopened(self):
        assigned = self.transition(self.task, AssignmentStatus.ASSIGNED)
        completed = self.transition(assigned, AssignmentStatus.ACCEPTED)
        completed = self.transition(completed, AssignmentStatus.IN_PROGRESS)
        completed = self.transition(completed, AssignmentStatus.PENDING_REVIEW)
        completed = self.transition(completed, AssignmentStatus.COMPLETED)
        with self.assertRaises(TaskTransitionError):
            self.transition(completed, AssignmentStatus.IN_PROGRESS)

    def test_task_scope_and_identity_are_required(self):
        with self.assertRaises(ValueError):
            TaskRecord(
                task_id="",
                scope=Scope("GRP-001"),
                title="Invalid",
                created_by="EMP-001",
            )


if __name__ == "__main__":
    unittest.main()
