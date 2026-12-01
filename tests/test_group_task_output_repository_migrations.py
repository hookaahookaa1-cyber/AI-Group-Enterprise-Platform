import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.tasks.outputs import (
    SQLiteTaskOutputRepository,
    TaskOutputNotFound,
    TaskOutputRecord,
    TaskOutputStatus,
)


def make_output(task_id="TASK-OUTPUT-MIGRATION", key="idem:output-migration"):
    payload = {"decision": "verified", "supplier": "Example Co"}
    serialized = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    )
    return TaskOutputRecord(
        task_id=task_id,
        scope=Scope("GROUP-OUTPUT", company_id="COMP-OUTPUT", business_id="BUS-OUTPUT"),
        output_contract_ref="Supplier.Output@1.0.0",
        payload=payload,
        content_digest=hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
        evidence_refs=("evidence://supplier/verified",),
        idempotency_key=key,
        submitted_by_principal_ref="principal:agent",
        submitted_by_employee_id="EMP-AGENT",
        submitted_at="2026-11-28T10:00:00+00:00",
        updated_at="2026-11-28T10:00:00+00:00",
        status=TaskOutputStatus.SUBMITTED,
    )


def create_legacy_table(connection, *, unique_idempotency=True, include_key=True):
    key_column = "idempotency_key TEXT NOT NULL UNIQUE," if unique_idempotency else "idempotency_key TEXT NOT NULL,"
    if not include_key:
        key_column = ""
    connection.execute(
        f"""
        CREATE TABLE group_task_outputs (
            task_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT NULL,
            business_id TEXT NULL,
            version INTEGER NOT NULL,
            status TEXT NOT NULL,
            {key_column}
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteTaskOutputRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_and_repeat_construction_verify_versioned_schema(self):
        first = SQLiteTaskOutputRepository(self.connection)
        second = SQLiteTaskOutputRepository(self.connection)
        record = make_output()
        first.create(record)
        self.assertEqual(second.get(record.task_id), record)
        history = self.connection.execute(
            "SELECT version FROM ai_group_schema_migrations "
            "WHERE component='group_operating_systems.task_outputs' ORDER BY version"
        ).fetchall()
        self.assertEqual(history, [(1,)])

    def test_matching_legacy_table_is_adopted_without_rewriting_existing_row(self):
        create_legacy_table(self.connection)
        record = make_output()
        raw = SQLiteTaskOutputRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_task_outputs
                (task_id, group_id, company_id, business_id, version, status, idempotency_key, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.task_id, record.scope.group_id, record.scope.company_id,
                record.scope.business_id, record.version, record.status.value,
                record.idempotency_key, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteTaskOutputRepository(self.connection)

        self.assertEqual(repository.get(record.task_id), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_task_outputs WHERE task_id=?",
                (record.task_id,),
            ).fetchone()[0],
            raw,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pragma_index_list('group_task_outputs') "
                "WHERE origin='u' AND \"unique\"=1"
            ).fetchone()[0],
            1,
        )

    def test_legacy_table_without_unique_idempotency_constraint_fails_closed(self):
        create_legacy_table(self.connection, unique_idempotency=False)
        record = make_output()
        self.connection.execute(
            """
            INSERT INTO group_task_outputs
                (task_id, group_id, company_id, business_id, version, status, idempotency_key, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.task_id, record.scope.group_id, record.scope.company_id,
                record.scope.business_id, record.version, record.status.value,
                record.idempotency_key, SQLiteTaskOutputRepository._serialize(record),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskOutputRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM group_task_outputs").fetchone()[0],
            1,
        )
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_mismatched_legacy_columns_are_not_adopted_or_rewritten(self):
        create_legacy_table(self.connection, include_key=False)
        self.connection.execute(
            "INSERT INTO group_task_outputs "
            "(task_id, group_id, company_id, business_id, version, status, record_json) "
            "VALUES ('legacy', 'g', NULL, NULL, 1, 'submitted', '{}')"
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskOutputRepository(self.connection)

        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(group_task_outputs)"
            ).fetchall()
        }
        self.assertNotIn("idempotency_key", columns)
        self.assertEqual(
            self.connection.execute("SELECT record_json FROM group_task_outputs").fetchone()[0],
            "{}",
        )

    def test_malformed_or_inconsistent_json_fails_closed(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_task_outputs
                (task_id, group_id, company_id, business_id, version, status, idempotency_key, record_json)
            VALUES ('legacy', 'g', NULL, NULL, 1, 'submitted', 'idem:legacy', '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskOutputRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT record_json FROM group_task_outputs").fetchone()[0],
            "{broken",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteTaskOutputRepository(self.connection)
        self.connection.execute("ALTER TABLE group_task_outputs ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaskOutputRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteTaskOutputRepository(self.connection)
        record = make_output()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(record)

        verified = SQLiteTaskOutputRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(record.task_id), record)
        self.connection.rollback()
        with self.assertRaises(TaskOutputNotFound):
            repository.get(record.task_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            "INSERT INTO group_task_outputs "
            "(task_id, group_id, company_id, business_id, version, status, idempotency_key, record_json) "
            "VALUES ('legacy', 'g', NULL, NULL, 1, 'submitted', 'idem:legacy', '{}')"
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteTaskOutputRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_repository_data_survives_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "task-outputs.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteTaskOutputRepository(first)
            record = make_output()
            repository.create(record)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteTaskOutputRepository(second)
            self.assertEqual(reopened.get(record.task_id), record)
            second.close()


if __name__ == "__main__":
    unittest.main()
