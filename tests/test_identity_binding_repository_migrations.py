import sqlite3
import unittest

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.application import FoundationApplication
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import ExternalIdentityBinding, SQLiteIdentityBindingStore


LEGACY_SCHEMA = """
CREATE TABLE external_identity_bindings (
    issuer TEXT NOT NULL,
    subject TEXT NOT NULL,
    principal_id TEXT NOT NULL UNIQUE,
    employee_id TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    PRIMARY KEY (issuer, subject)
)
"""


class IdentityBindingRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_creates_exact_versioned_schema_and_preserves_store_behavior(self):
        store = SQLiteIdentityBindingStore(self.connection)
        store.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-1", "PRINCIPAL-1", "EMP-1",
        ))

        binding = store.get("https://issuer.example", "subject-1")
        self.assertIsNotNone(binding)
        self.assertEqual("PRINCIPAL-1", binding.principal_id)
        self.assertEqual("EMP-1", binding.employee_id)
        self.assertTrue(binding.active)

        history = self.connection.execute(
            """
            SELECT component, version, name
            FROM ai_group_schema_migrations
            WHERE component='group_foundation.identity_bindings'
            """
        ).fetchone()
        self.assertEqual(
            ("group_foundation.identity_bindings", 1, "baseline_external_identity_bindings"),
            history,
        )

    def test_matching_legacy_schema_is_adopted_without_rewriting_rows(self):
        self.connection.execute(LEGACY_SCHEMA)
        self.connection.execute(
            """
            INSERT INTO external_identity_bindings
                (issuer, subject, principal_id, employee_id, active, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("https://issuer.example", "legacy-subject", "LEGACY-PRINCIPAL",
             "LEGACY-EMPLOYEE", 0, "2026-01-02T03:04:05+00:00"),
        )
        self.connection.commit()
        before = self.connection.execute(
            "SELECT * FROM external_identity_bindings"
        ).fetchall()

        store = SQLiteIdentityBindingStore(self.connection)

        after = self.connection.execute(
            "SELECT * FROM external_identity_bindings"
        ).fetchall()
        self.assertEqual(before, after)
        self.assertFalse(store.get("https://issuer.example", "legacy-subject").active)

    def test_missing_unique_identity_constraints_fail_closed(self):
        self.connection.execute(
            """
            CREATE TABLE external_identity_bindings (
                issuer TEXT NOT NULL,
                subject TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                employee_id TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                PRIMARY KEY (issuer, subject)
            )
            """
        )
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteIdentityBindingStore(self.connection)
        self.assertIsNone(self.connection.execute(
            """
            SELECT 1 FROM sqlite_master
            WHERE type='table' AND name='ai_group_schema_migrations'
            """
        ).fetchone())

    def test_schema_drift_fails_closed(self):
        self.connection.execute(LEGACY_SCHEMA.replace(
            "created_at TEXT NOT NULL,",
            "created_at TEXT NOT NULL, unexpected_column TEXT,",
        ))
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteIdentityBindingStore(self.connection)

    def test_invalid_legacy_active_value_fails_closed(self):
        self.connection.execute(LEGACY_SCHEMA)
        self.connection.execute(
            """
            INSERT INTO external_identity_bindings
                (issuer, subject, principal_id, employee_id, active, created_at)
            VALUES ('issuer', 'subject', 'principal', 'employee', 2, 'created')
            """
        )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteIdentityBindingStore(self.connection)

    def test_initialized_schema_is_read_only_verified_inside_caller_transaction(self):
        SQLiteIdentityBindingStore(self.connection)
        self.connection.execute("CREATE TABLE caller_work (value TEXT NOT NULL)")
        self.connection.execute("INSERT INTO caller_work(value) VALUES ('pending')")

        SQLiteIdentityBindingStore(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(
            1, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0]
        )
        self.connection.rollback()
        self.assertEqual(
            0, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0]
        )

    def test_registry_prepares_binding_migration_before_application_unit_of_work(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        with repository.transaction():
            application = FoundationApplication(repository)
            self.assertIsNotNone(application.identity_bindings)
            self.assertTrue(self.connection.in_transaction)
            self.assertEqual(
                1,
                self.connection.execute(
                    """
                    SELECT COUNT(*) FROM ai_group_schema_migrations
                    WHERE component='group_foundation.identity_bindings' AND version=1
                    """
                ).fetchone()[0],
            )
        # SQLiteRegistryRepository's existing audit backfill may leave its
        # constructor transaction open for the caller; application composition
        # must not commit or roll it back.
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()
        self.assertEqual(
            1,
            self.connection.execute(
                """
                SELECT COUNT(*) FROM ai_group_schema_migrations
                WHERE component='group_foundation.identity_bindings' AND version=1
                """
            ).fetchone()[0],
        )

    def test_first_time_adoption_is_rejected_inside_caller_transaction(self):
        self.connection.execute("CREATE TABLE caller_work (value TEXT NOT NULL)")
        self.connection.execute("INSERT INTO caller_work(value) VALUES ('pending')")

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteIdentityBindingStore(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(
            1, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0]
        )
        self.assertIsNone(self.connection.execute(
            """
            SELECT 1 FROM sqlite_master
            WHERE type='table' AND name='external_identity_bindings'
            """
        ).fetchone())
        self.connection.rollback()


if __name__ == "__main__":
    unittest.main()
