"""Checksummed migration adoption for the TIA counterparty repository."""

import json
import sqlite3
import unittest

from group_foundation.models import Scope
from ai_group_platform.schema_migrations import (
    SchemaMigrationChecksumMismatch,
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository


def party(counterparty_id="CP-MIGRATION-001"):
    return CounterpartyProfile(
        counterparty_id=counterparty_id,
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER,),
        source_refs=("https://example.org/source",),
        website_url="https://example.org",
    )


class CounterpartySchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    @staticmethod
    def create_legacy_table(connection, *, include_company_id=True):
        company_column = "company_id TEXT NULL," if include_company_id else "company_id INTEGER,"
        connection.execute(
            f"""CREATE TABLE tia_counterparties (
                counterparty_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                {company_column}
                business_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, normalized_name, country)
            )"""
        )

    @staticmethod
    def insert_legacy_party(connection, item):
        raw = SQLiteCounterpartyRepository._dump(item)
        connection.execute(
            """INSERT INTO tia_counterparties
               (counterparty_id, group_id, company_id, business_id, normalized_name, country, record_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                item.counterparty_id, item.scope.group_id, item.scope.company_id,
                item.scope.business_id, item.normalized_name, item.country, raw,
            ),
        )

    def test_fresh_install_repeat_construction_and_exact_unique_key(self):
        repository = SQLiteCounterpartyRepository(self.connection)
        SQLiteCounterpartyRepository(self.connection)
        repository.create(party())
        self.assertEqual(repository.get("CP-MIGRATION-001", business_id="BUS-TIA"), party())
        history = self.connection.execute(
            "SELECT version, name, checksum FROM ai_group_schema_migrations WHERE component=?",
            ("tia.counterparties",),
        ).fetchall()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0][0:2], (1, "baseline_tia_counterparties"))
        self.assertEqual(len(history[0][2]), 64)
        index_columns = self.connection.execute(
            "SELECT seqno, name FROM pragma_index_info('sqlite_autoindex_tia_counterparties_2') ORDER BY seqno"
        ).fetchall()
        self.assertEqual(index_columns, [(0, "business_id"), (1, "normalized_name"), (2, "country")])

    def test_matching_legacy_table_is_adopted_without_rewriting_rows(self):
        self.create_legacy_table(self.connection)
        item = party()
        self.insert_legacy_party(self.connection, item)
        self.connection.commit()
        before = self.connection.execute(
            "SELECT counterparty_id, record_json FROM tia_counterparties"
        ).fetchall()
        repository = SQLiteCounterpartyRepository(self.connection)
        after = self.connection.execute(
            "SELECT counterparty_id, record_json FROM tia_counterparties"
        ).fetchall()
        self.assertEqual(after, before)
        self.assertEqual(repository.get(item.counterparty_id, business_id="BUS-TIA"), item)

    def test_mismatched_legacy_schema_fails_closed_without_history_or_rewrite(self):
        self.create_legacy_table(self.connection, include_company_id=False)
        self.connection.execute(
            "INSERT INTO tia_counterparties VALUES ('legacy', 'GRP-001', NULL, 'BUS-TIA', 'name', 'Peru', '{}')"
        )
        self.connection.commit()
        before = self.connection.execute("SELECT * FROM tia_counterparties").fetchall()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCounterpartyRepository(self.connection)
        self.assertEqual(self.connection.execute("SELECT * FROM tia_counterparties").fetchall(), before)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_legacy_table_with_unexpected_index_fails_closed_without_history_or_rewrite(self):
        self.create_legacy_table(self.connection)
        item = party()
        self.insert_legacy_party(self.connection, item)
        self.connection.execute("CREATE INDEX unexpected_counterparty_index ON tia_counterparties(group_id)")
        self.connection.commit()
        before = self.connection.execute("SELECT * FROM tia_counterparties").fetchall()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCounterpartyRepository(self.connection)
        self.assertEqual(self.connection.execute("SELECT * FROM tia_counterparties").fetchall(), before)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_legacy_table_with_unexpected_trigger_fails_closed_without_history(self):
        self.create_legacy_table(self.connection)
        self.connection.execute(
            "CREATE TRIGGER unexpected_counterparty_trigger AFTER INSERT ON tia_counterparties BEGIN SELECT 1; END"
        )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCounterpartyRepository(self.connection)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_unexpected_index_after_adoption_is_detected(self):
        SQLiteCounterpartyRepository(self.connection)
        self.connection.execute("CREATE INDEX unexpected_counterparty_index ON tia_counterparties(group_id)")
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCounterpartyRepository(self.connection)

    def test_malformed_legacy_record_fails_closed(self):
        self.create_legacy_table(self.connection)
        self.connection.execute(
            "INSERT INTO tia_counterparties VALUES ('legacy', 'GRP-001', NULL, 'BUS-TIA', 'name', 'Peru', '{bad')"
        )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCounterpartyRepository(self.connection)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_valid_json_with_invalid_counterparty_payload_fails_closed(self):
        self.create_legacy_table(self.connection)
        item = party()
        self.insert_legacy_party(self.connection, item)
        raw = json.loads(self.connection.execute(
            "SELECT record_json FROM tia_counterparties WHERE counterparty_id=?",
            (item.counterparty_id,),
        ).fetchone()[0])
        raw["roles"] = []
        raw["status"] = "not-a-counterparty-status"
        self.connection.execute(
            "UPDATE tia_counterparties SET record_json=? WHERE counterparty_id=?",
            (json.dumps(raw), item.counterparty_id),
        )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCounterpartyRepository(self.connection)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteCounterpartyRepository(self.connection)
        self.connection.execute("ALTER TABLE tia_counterparties ADD COLUMN unexpected TEXT")
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCounterpartyRepository(self.connection)

    def test_changed_migration_checksum_fails_closed(self):
        SQLiteCounterpartyRepository(self.connection)
        self.connection.execute(
            "UPDATE ai_group_schema_migrations SET checksum=? WHERE component=? AND version=1",
            ("0" * 64, "tia.counterparties"),
        )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationChecksumMismatch):
            SQLiteCounterpartyRepository(self.connection)

    def test_existing_schema_is_read_only_verified_inside_caller_transaction(self):
        SQLiteCounterpartyRepository(self.connection)
        self.connection.execute("CREATE TABLE caller_work(value TEXT)")
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute("INSERT INTO caller_work VALUES ('caller-owned')")
        SQLiteCounterpartyRepository(self.connection)
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0], 0)

    def test_first_time_adoption_is_rejected_inside_caller_transaction(self):
        self.create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute("CREATE TABLE caller_work(value TEXT)")
        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteCounterpartyRepository(self.connection)
        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()


if __name__ == "__main__":
    unittest.main()
