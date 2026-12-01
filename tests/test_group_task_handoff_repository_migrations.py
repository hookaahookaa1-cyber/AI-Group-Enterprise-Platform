import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.tasks.handoffs import (
    HandoffLifecyclePolicy,
    HandoffNotFound,
    HandoffRecord,
    HandoffStatus,
    SQLiteHandoffRepository,
)


def make_handoff(handoff_id="HANDOFF-MIGRATION-001", key="idem:handoff-migration-001"):
    return HandoffRecord(
        handoff_id=handoff_id,
        scope=Scope("GROUP-HANDOFF", company_id="COMP-HANDOFF", business_id="BUS-HANDOFF"),
        source_task_id="TASK-SOURCE",
        target_task_id="TASK-TARGET",
        source_department_id="D07",
        target_department_id="D01",
        target_service_id="OPS-SVC-001",
        sender_principal_ref="principal:sender",
        sender_employee_id="EMP-SENDER",
        recipient_owner_ref="EMP-RECIPIENT",
        evidence_refs=("evidence://source/output",),
        acceptance_criteria=("Validate assumptions",),
        sla_due_at="2026-11-28T11:00:00+00:00",
        idempotency_key=key,
        correlation_id="corr:handoff-migration",
        created_at="2026-11-28T10:00:00+00:00",
        updated_at="2026-11-28T10:00:00+00:00",
    )


def create_legacy_table(connection, *, unique_idempotency=True):
    key_column = "idempotency_key TEXT NOT NULL UNIQUE," if unique_idempotency else "idempotency_key TEXT NOT NULL,"
    connection.execute(
        f"""
        CREATE TABLE group_task_handoffs (
            handoff_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT NULL,
            business_id TEXT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            {key_column}
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteHandoffRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_repeat_construction_and_round_trip(self):
        first = SQLiteHandoffRepository(self.connection)
        second = SQLiteHandoffRepository(self.connection)
        record = make_handoff()
        first.create(record)
        self.assertEqual(second.get(record.handoff_id), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.task_handoffs'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_record(self):
        create_legacy_table(self.connection)
        record = make_handoff()
        raw = SQLiteHandoffRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_task_handoffs
                (handoff_id, group_id, company_id, business_id, status, version, idempotency_key, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.handoff_id, record.scope.group_id, record.scope.company_id,
                record.scope.business_id, record.status.value, record.version,
                record.idempotency_key, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteHandoffRepository(self.connection)

        self.assertEqual(repository.get(record.handoff_id), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_task_handoffs WHERE handoff_id=?",
                (record.handoff_id,),
            ).fetchone()[0],
            raw,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pragma_index_list('group_task_handoffs') "
                "WHERE origin='u' AND \"unique\"=1"
            ).fetchone()[0],
            1,
        )

    def test_legacy_table_without_unique_idempotency_constraint_fails_closed(self):
        create_legacy_table(self.connection, unique_idempotency=False)
        record = make_handoff()
        self.connection.execute(
            """
            INSERT INTO group_task_handoffs
                (handoff_id, group_id, company_id, business_id, status, version, idempotency_key, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.handoff_id, record.scope.group_id, record.scope.company_id,
                record.scope.business_id, record.status.value, record.version,
                record.idempotency_key, SQLiteHandoffRepository._serialize(record),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteHandoffRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM group_task_handoffs").fetchone()[0],
            1,
        )
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_malformed_json_fails_closed_without_rewriting_existing_record(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_task_handoffs
                (handoff_id, group_id, company_id, business_id, status, version, idempotency_key, record_json)
            VALUES ('BROKEN', 'g', NULL, NULL, 'proposed', 1, 'idem:broken', '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteHandoffRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_task_handoffs WHERE handoff_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_or_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        record = make_handoff()
        raw = SQLiteHandoffRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_task_handoffs
                (handoff_id, group_id, company_id, business_id, status, version, idempotency_key, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.handoff_id, "GROUP-OTHER", record.scope.company_id,
                record.scope.business_id, record.status.value, record.version,
                record.idempotency_key, raw,
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteHandoffRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT group_id FROM group_task_handoffs WHERE handoff_id=?",
                (record.handoff_id,),
            ).fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteHandoffRepository(self.connection)
        self.connection.execute("ALTER TABLE group_task_handoffs ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteHandoffRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteHandoffRepository(self.connection)
        record = make_handoff()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(record)

        verified = SQLiteHandoffRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(record.handoff_id), record)
        self.connection.rollback()
        with self.assertRaises(HandoffNotFound):
            repository.get(record.handoff_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_task_handoffs
                (handoff_id, group_id, company_id, business_id, status, version, idempotency_key, record_json)
            VALUES ('LEGACY', 'g', NULL, NULL, 'proposed', 1, 'idem:legacy', '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteHandoffRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_transition_history_and_idempotency_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "handoffs.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteHandoffRepository(first)
            record = make_handoff()
            repository.create(record)
            accepted = HandoffLifecyclePolicy.transition(
                record,
                target=HandoffStatus.ACCEPTED,
                actor_principal_ref="principal:recipient",
                actor_employee_id="EMP-RECIPIENT",
                occurred_at="2026-11-28T10:30:00+00:00",
            )
            repository.save(accepted, expected_version=1)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteHandoffRepository(second)
            restored = reopened.get(record.handoff_id)
            self.assertEqual(restored, accepted)
            self.assertEqual(len(restored.history), 1)
            second.close()


if __name__ == "__main__":
    unittest.main()
