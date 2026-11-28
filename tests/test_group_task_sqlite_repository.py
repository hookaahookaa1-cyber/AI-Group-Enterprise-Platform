"""Tests for the local/reference task persistence adapter."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.tasks import TaskLifecyclePolicy, TaskRecord
from group_operating_systems.tasks.sqlite_repository import (
    SQLiteTaskRepository,
    TaskAlreadyExists,
    TaskConcurrencyConflict,
    TaskNotFound,
    TaskScopeChangeRejected,
)


class SQLiteTaskRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTaskRepository(self.connection)
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.task = TaskRecord(
            task_id="TSK-001",
            scope=self.scope,
            title="Prepare task report",
            created_by="EMP-005",
            assignee_id="EMP-002",
        )

    def tearDown(self):
        self.connection.close()

    def test_create_get_and_duplicate_protection(self):
        self.repository.create(self.task)
        self.assertEqual(self.repository.get("TSK-001"), self.task)
        with self.assertRaises(TaskAlreadyExists):
            self.repository.create(self.task)

    def test_get_scope_returns_only_exact_scope_metadata(self):
        self.repository.create(self.task)
        self.assertEqual(self.repository.get_scope("TSK-001"), self.scope)
        with self.assertRaises(TaskNotFound):
            self.repository.get_scope("missing")
        with self.assertRaises(ValueError):
            self.repository.get_scope(" ")

    def test_exact_scope_filter_does_not_mix_businesses(self):
        self.repository.create(self.task)
        other = TaskRecord(
            task_id="TSK-002",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-002"),
            title="Other business task",
            created_by="EMP-005",
        )
        self.repository.create(other)
        results = self.repository.list_for_scope(self.scope)
        self.assertEqual([item.task_id for item in results], ["TSK-001"])

    def test_optimistic_version_prevents_lost_update(self):
        self.repository.create(self.task)
        updated = TaskLifecyclePolicy.transition(
            self.task,
            target=AssignmentStatus.ASSIGNED,
            actor_id="EMP-005",
            occurred_at="2026-11-27T08:00:00Z",
        )
        self.repository.save(updated, expected_version=1)
        self.assertEqual(self.repository.get("TSK-001"), updated)
        with self.assertRaises(TaskConcurrencyConflict):
            self.repository.save(updated, expected_version=1)

    def test_history_and_state_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "tasks.sqlite"
            first = sqlite3.connect(db_path)
            repository = SQLiteTaskRepository(first)
            repository.create(self.task)
            first.commit()
            first.close()

            second = sqlite3.connect(db_path)
            reopened = SQLiteTaskRepository(second)
            saved = reopened.get("TSK-001")
            saved = TaskLifecyclePolicy.transition(
                saved,
                target=AssignmentStatus.ASSIGNED,
                actor_id="EMP-005",
                occurred_at="2026-11-27T08:05:00Z",
            )
            reopened.save(saved, expected_version=1)
            second.commit()
            second.close()

            third = sqlite3.connect(db_path)
            restored = SQLiteTaskRepository(third).get("TSK-001")
            self.assertEqual(restored.status, AssignmentStatus.ASSIGNED)
            self.assertEqual(restored.version, 2)
            self.assertEqual(len(restored.history), 1)
            third.close()

    def test_scope_and_creator_are_immutable_after_creation(self):
        self.repository.create(self.task)
        moved = TaskRecord(
            task_id=self.task.task_id,
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-002"),
            title=self.task.title,
            created_by=self.task.created_by,
            assignee_id=self.task.assignee_id,
            status=AssignmentStatus.ASSIGNED,
            version=2,
        )
        with self.assertRaises(TaskScopeChangeRejected):
            self.repository.save(moved, expected_version=1)

        reassigned_creator = TaskRecord(
            task_id=self.task.task_id,
            scope=self.scope,
            title=self.task.title,
            created_by="EMP-001",
            assignee_id=self.task.assignee_id,
            status=AssignmentStatus.ASSIGNED,
            version=2,
        )
        with self.assertRaises(TaskScopeChangeRejected):
            self.repository.save(reassigned_creator, expected_version=1)

    def test_missing_task_and_invalid_limits_are_rejected(self):
        with self.assertRaises(TaskNotFound):
            self.repository.get("missing")
        with self.assertRaises(ValueError):
            self.repository.list_for_scope(self.scope, limit=True)
        with self.assertRaises(ValueError):
            self.repository.list_for_scope(self.scope, limit=501)


if __name__ == "__main__":
    unittest.main()
