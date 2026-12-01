import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import AssignmentStatus
from group_operating_systems.tasks.outputs import TaskOutputStatus
from group_operating_systems.tasks.review_workflow import (
    SQLiteTaskReviewWorkflowRepository,
    TaskReviewWorkflowRecord,
    TaskReviewWorkflowStatus,
)


def make_workflow(
    workflow_id="REVIEW-WORKFLOW-001",
    key="idem:review-workflow-001",
    task_id="TASK-REVIEW-001",
):
    return TaskReviewWorkflowRecord(
        workflow_id=workflow_id,
        idempotency_key=key,
        request_digest="a" * 64,
        task_id=task_id,
        decision=TaskOutputStatus.ACCEPTED,
        reason="Evidence checked",
        approval_request_id=None,
        reviewer_employee_id="EMP-REVIEWER",
        reviewer_principal_ref="principal:reviewer",
        expected_task_version=4,
        expected_output_version=2,
        status=TaskReviewWorkflowStatus.STARTED,
    )


def create_legacy_table(connection, *, unique_idempotency=True):
    key_column = "idempotency_key TEXT NOT NULL UNIQUE," if unique_idempotency else "idempotency_key TEXT NOT NULL,"
    connection.execute(
        f"""
        CREATE TABLE group_task_review_workflows (
            workflow_id TEXT PRIMARY KEY,
            {key_column}
            task_id TEXT NOT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteTaskReviewWorkflowRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_repeat_construction_and_round_trip(self):
        first = SQLiteTaskReviewWorkflowRepository(self.connection)
        second = SQLiteTaskReviewWorkflowRepository(self.connection)
        record = make_workflow()
        first.create(record)
        self.assertEqual(second.get_by_idempotency_key(record.idempotency_key), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.task_review_workflows'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_data(self):
        create_legacy_table(self.connection)
        record = make_workflow()
        raw = SQLiteTaskReviewWorkflowRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_task_review_workflows
                (workflow_id, idempotency_key, task_id, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (record.workflow_id, record.idempotency_key, record.task_id,
             record.status.value, record.version, raw),
        )
        self.connection.commit()

        repository = SQLiteTaskReviewWorkflowRepository(self.connection)

        self.assertEqual(repository.get_by_idempotency_key(record.idempotency_key), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_task_review_workflows WHERE workflow_id=?",
                (record.workflow_id,),
            ).fetchone()[0],
            raw,
        )

    def test_legacy_table_without_unique_idempotency_constraint_fails_closed(self):
        create_legacy_table(self.connection, unique_idempotency=False)
        record = make_workflow()
        self.connection.execute(
            """
            INSERT INTO group_task_review_workflows
                (workflow_id, idempotency_key, task_id, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (record.workflow_id, record.idempotency_key, record.task_id,
             record.status.value, record.version, SQLiteTaskReviewWorkflowRepository._serialize(record)),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskReviewWorkflowRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM group_task_review_workflows").fetchone()[0],
            1,
        )
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_malformed_json_fails_closed_without_rewriting_existing_row(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_task_review_workflows
                (workflow_id, idempotency_key, task_id, status, version, record_json)
            VALUES ('BROKEN', 'idem:broken', 'TASK-BROKEN', 'started', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskReviewWorkflowRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_task_review_workflows WHERE workflow_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_json_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        record = make_workflow()
        raw = SQLiteTaskReviewWorkflowRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_task_review_workflows
                (workflow_id, idempotency_key, task_id, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (record.workflow_id, record.idempotency_key, "TASK-OTHER",
             record.status.value, record.version, raw),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskReviewWorkflowRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT task_id FROM group_task_review_workflows WHERE workflow_id=?",
                (record.workflow_id,),
            ).fetchone()[0],
            "TASK-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteTaskReviewWorkflowRepository(self.connection)
        self.connection.execute(
            "ALTER TABLE group_task_review_workflows ADD COLUMN unexpected TEXT"
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskReviewWorkflowRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteTaskReviewWorkflowRepository(self.connection)
        record = make_workflow()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(record)

        verified = SQLiteTaskReviewWorkflowRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get_by_idempotency_key(record.idempotency_key), record)
        self.connection.rollback()
        self.assertIsNone(repository.get_by_idempotency_key(record.idempotency_key))

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_task_review_workflows
                (workflow_id, idempotency_key, task_id, status, version, record_json)
            VALUES ('LEGACY', 'idem:legacy', 'TASK-LEGACY', 'started', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteTaskReviewWorkflowRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_workflow_checkpoint_and_version_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "review-workflow.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteTaskReviewWorkflowRepository(first)
            record = make_workflow()
            repository.create(record)
            checkpoint = replace(
                record,
                status=TaskReviewWorkflowStatus.OUTPUT_REVIEWED,
                version=2,
                resulting_output_version=3,
            )
            repository.save(checkpoint, expected_version=1)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteTaskReviewWorkflowRepository(second)
            restored = reopened.get_by_idempotency_key(record.idempotency_key)
            self.assertEqual(restored, checkpoint)
            second.close()


if __name__ == "__main__":
    unittest.main()
