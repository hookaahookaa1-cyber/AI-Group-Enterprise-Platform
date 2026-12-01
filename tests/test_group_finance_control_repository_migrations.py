import sqlite3
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.finance import (
    FinanceControlPolicy,
    FinanceControlRecord,
    FinanceRecordType,
    FinanceStatus,
    SQLiteFinanceRepository,
)
from group_operating_systems.finance.sqlite_repository import FinanceRecordNotFound


def make_finance_record(
    record_id="FINANCE-MIGRATION-001",
    record_type=FinanceRecordType.COMMITMENT_REQUEST,
):
    return FinanceControlRecord(
        record_id=record_id,
        scope=Scope("GROUP-FINANCE", company_id="COMP-FINANCE", business_id="BUS-FINANCE"),
        record_type=record_type,
        description="Supplier onboarding service commitment",
        amount=Decimal("1500.000000000000000001"),
        currency="USD",
        created_by="EMP-FINANCE-PREPARER",
        category="professional_services",
        status=FinanceStatus.DRAFT,
        vendor_ref="SUPPLIER-001",
        period_start="2026-11-01",
        period_end="2026-11-30",
        evidence_refs=("evidence://supplier/quote-001",),
        created_at="2026-11-01T09:00:00Z",
        cost_center_ref="CC-OPS",
    )


def create_legacy_table(connection, *, include_business_id=True):
    business_column = "business_id TEXT NULL," if include_business_id else ""
    connection.execute(
        f"""
        CREATE TABLE group_finance_control_records (
            record_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT NULL,
            {business_column}
            record_type TEXT NOT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteFinanceRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_round_trips_all_finance_record_types(self):
        repository = SQLiteFinanceRepository(self.connection)
        records = (
            make_finance_record("FIN-BUDGET", FinanceRecordType.BUDGET_REQUEST),
            make_finance_record("FIN-COMMIT", FinanceRecordType.COMMITMENT_REQUEST),
            make_finance_record("FIN-COST", FinanceRecordType.COST_RECORD),
        )
        for record in records:
            repository.create(record)
            self.assertEqual(repository.get(record.record_id), record)
        self.assertEqual(repository.list_for_scope(records[0].scope), records)
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.finance_control_records'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_finance_json(self):
        create_legacy_table(self.connection)
        record = make_finance_record()
        raw = SQLiteFinanceRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_finance_control_records
                (record_id, group_id, company_id, business_id, record_type, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.record_id, record.scope.group_id, record.scope.company_id,
                record.scope.business_id, record.record_type.value, record.status.value,
                record.version, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteFinanceRepository(self.connection)

        self.assertEqual(repository.get(record.record_id), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_finance_control_records WHERE record_id=?",
                (record.record_id,),
            ).fetchone()[0],
            raw,
        )

    def test_mismatched_legacy_columns_fail_closed_without_rewriting(self):
        create_legacy_table(self.connection, include_business_id=False)
        self.connection.execute(
            """
            INSERT INTO group_finance_control_records
                (record_id, group_id, company_id, record_type, status, version, record_json)
            VALUES ('LEGACY', 'g', NULL, 'commitment_request', 'draft', 1, '{}')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteFinanceRepository(self.connection)

        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(group_finance_control_records)"
            ).fetchall()
        }
        self.assertNotIn("business_id", columns)
        self.assertEqual(
            self.connection.execute("SELECT record_json FROM group_finance_control_records").fetchone()[0],
            "{}",
        )

    def test_malformed_json_fails_closed_without_rewriting_existing_record(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_finance_control_records
                (record_id, group_id, company_id, business_id, record_type, status, version, record_json)
            VALUES ('BROKEN', 'g', NULL, NULL, 'commitment_request', 'draft', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteFinanceRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_finance_control_records WHERE record_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_type_status_or_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        record = make_finance_record()
        self.connection.execute(
            """
            INSERT INTO group_finance_control_records
                (record_id, group_id, company_id, business_id, record_type, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.record_id, "GROUP-OTHER", record.scope.company_id,
                record.scope.business_id, record.record_type.value, record.status.value,
                record.version, SQLiteFinanceRepository._serialize(record),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteFinanceRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT group_id FROM group_finance_control_records WHERE record_id=?",
                (record.record_id,),
            ).fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteFinanceRepository(self.connection)
        self.connection.execute("ALTER TABLE group_finance_control_records ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteFinanceRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_budget_transaction(self):
        repository = SQLiteFinanceRepository(self.connection)
        record = make_finance_record()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(record)

        verified = SQLiteFinanceRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(record.record_id), record)
        self.connection.rollback()
        with self.assertRaises(FinanceRecordNotFound):
            repository.get(record.record_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_finance_control_records
                (record_id, group_id, company_id, business_id, record_type, status, version, record_json)
            VALUES ('LEGACY', 'g', NULL, NULL, 'commitment_request', 'draft', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteFinanceRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_approval_and_historical_cost_decimal_history_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "finance-controls.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteFinanceRepository(first)
            commitment = make_finance_record()
            repository.create(commitment)
            pending = FinanceControlPolicy.submit_for_approval(
                commitment,
                actor_id="EMP-FINANCE-PREPARER",
                occurred_at="2026-11-02T09:00:00Z",
                approval_request_id="APR-FINANCE-001",
                evidence_refs=("evidence://supplier/approval-001",),
            )
            repository.save(pending, expected_version=1)
            approved = FinanceControlPolicy.record_approval(
                pending,
                actor_id="EMP-FINANCE-OWNER",
                occurred_at="2026-11-03T09:00:00Z",
                approval_request_id="APR-FINANCE-001",
                approval_verified=True,
            )
            repository.save(approved, expected_version=2)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteFinanceRepository(second)
            restored = reopened.get(commitment.record_id)
            self.assertEqual(restored, approved)
            self.assertEqual(restored.amount, Decimal("1500.000000000000000001"))
            self.assertEqual(len(restored.history), 2)
            second.close()


if __name__ == "__main__":
    unittest.main()
