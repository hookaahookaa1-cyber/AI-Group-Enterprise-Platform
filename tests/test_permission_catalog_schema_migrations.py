import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationPreconditionError,
    SchemaMigrationTransactionError,
    SQLiteSchemaMigrationRunner,
)
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.permission_catalog_schema_migrations import (
    _permission_catalog_migrations,
    _permission_catalog_preflight,
    prepare_permission_catalog_schema,
)


CREATE_LEGACY = """
CREATE TABLE permission_catalog (
    permission_id TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    owner_reserved INTEGER NOT NULL,
    status TEXT NOT NULL,
    approved_by TEXT NOT NULL
)
"""


class PermissionCatalogSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.runner = SQLiteSchemaMigrationRunner(self.db)

    def tearDown(self):
        self.db.close()

    def _history(self):
        exists = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone()
        if exists is None:
            return ()
        return tuple(self.db.execute(
            "SELECT component, version, name FROM ai_group_schema_migrations "
            "WHERE component='group_foundation.permission_catalog'"
        ).fetchall())

    def _create_legacy(self, rows=()):
        self.db.execute(CREATE_LEGACY)
        if rows:
            self.db.executemany(
                "INSERT INTO permission_catalog VALUES (?, ?, ?, ?, ?)", rows
            )
        self.db.commit()

    def test_fresh_database_creates_exact_baseline_and_one_history_row(self):
        result = prepare_permission_catalog_schema(self.db)

        self.assertEqual(result.applied_versions, (1,))
        self.assertEqual(result.current_version, 1)
        self.assertEqual(len(self._history()), 1)
        self.assertEqual(
            [row[1] for row in self.db.execute("PRAGMA table_info(permission_catalog)")],
            ["permission_id", "description", "owner_reserved", "status", "approved_by"],
        )
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM permission_catalog").fetchone()[0], 0
        )
        self.assertEqual(len(self.db.execute("PRAGMA index_list(permission_catalog)").fetchall()), 1)
        self.assertEqual(self.db.execute("PRAGMA foreign_key_list(permission_catalog)").fetchall(), [])

    def test_exact_populated_legacy_table_is_adopted_without_rewriting_rows(self):
        rows = (
            ("permission.read", "Read permission", 0, "active", "OWNER"),
            ("permission.special", "Special permission", 2, "draft", "OWNER"),
            ("permission.retired", "Retired permission", 7, "retired", "OWNER"),
        )
        self._create_legacy(rows)
        before = self.db.execute(
            "SELECT permission_id, description, owner_reserved, status, approved_by "
            "FROM permission_catalog ORDER BY permission_id"
        ).fetchall()

        prepare_permission_catalog_schema(self.db)

        after = self.db.execute(
            "SELECT permission_id, description, owner_reserved, status, approved_by "
            "FROM permission_catalog ORDER BY permission_id"
        ).fetchall()
        self.assertEqual(after, before)
        self.assertEqual(after, sorted(rows))
        self.assertEqual(len(self._history()), 1)
        self.assertEqual(
            self.db.execute(
                "SELECT owner_reserved, typeof(owner_reserved) FROM permission_catalog "
                "WHERE permission_id='permission.special'"
            ).fetchone(),
            (2, "integer"),
        )

    def test_exact_empty_legacy_table_is_adopted(self):
        self._create_legacy()
        prepare_permission_catalog_schema(self.db)
        self.assertEqual(len(self._history()), 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM permission_catalog").fetchone()[0], 0)

    def test_nonzero_integer_owner_reserved_is_accepted_without_normalization(self):
        self._create_legacy((("permission.nonzero", "Legacy", 9, "active", "OWNER"),))
        prepare_permission_catalog_schema(self.db)
        self.assertEqual(
            self.db.execute(
                "SELECT owner_reserved FROM permission_catalog WHERE permission_id='permission.nonzero'"
            ).fetchone()[0],
            9,
        )

    def test_invalid_owner_reserved_storage_classes_fail_before_schema_history(self):
        for value in ("not-an-integer", 2.5, sqlite3.Binary(b"2"), None):
            with self.subTest(value=value):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS permission_catalog")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(CREATE_LEGACY)
                self.db.execute(
                    "INSERT INTO permission_catalog VALUES ('p', 'description', ?, 'draft', 'OWNER')",
                    (value,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_permission_catalog_schema(self.db)
                self.assertEqual(self.db.execute("SELECT COUNT(*) FROM permission_catalog").fetchone()[0], 1)
                self.assertEqual(self._history(), ())
                self.assertIsNone(self.db.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='ai_group_schema_migrations'"
                ).fetchone())

    def test_invalid_status_values_fail_before_schema_history(self):
        for status in ("unknown", None, 1):
            with self.subTest(status=status):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS permission_catalog")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(CREATE_LEGACY)
                self.db.execute(
                    "INSERT INTO permission_catalog VALUES ('p', 'description', 0, ?, 'OWNER')",
                    (status,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_permission_catalog_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_text_columns_with_wrong_storage_class_fail_closed(self):
        self._create_legacy((("p", "description", 0, "draft", "OWNER"),))
        self.db.execute(
            "UPDATE permission_catalog SET description=CAST(7 AS BLOB) WHERE permission_id='p'"
        )
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_permission_catalog_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_schema_drift_is_rejected_without_rewrite_or_history(self):
        variants = {
            "missing_primary_key": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT, description TEXT NOT NULL,
                    owner_reserved INTEGER NOT NULL, status TEXT NOT NULL,
                    approved_by TEXT NOT NULL
                )
            """,
            "extra_column": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT PRIMARY KEY, description TEXT NOT NULL,
                    owner_reserved INTEGER NOT NULL, status TEXT NOT NULL,
                    approved_by TEXT NOT NULL, extra TEXT
                )
            """,
            "wrong_type": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT PRIMARY KEY, description TEXT NOT NULL,
                    owner_reserved TEXT NOT NULL, status TEXT NOT NULL,
                    approved_by TEXT NOT NULL
                )
            """,
            "wrong_nullability": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT PRIMARY KEY, description TEXT,
                    owner_reserved INTEGER NOT NULL, status TEXT NOT NULL,
                    approved_by TEXT NOT NULL
                )
            """,
            "default": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT PRIMARY KEY, description TEXT NOT NULL,
                    owner_reserved INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL,
                    approved_by TEXT NOT NULL
                )
            """,
            "check": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT PRIMARY KEY, description TEXT NOT NULL,
                    owner_reserved INTEGER NOT NULL, status TEXT NOT NULL CHECK(status <> ''),
                    approved_by TEXT NOT NULL
                )
            """,
            "foreign_key": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT PRIMARY KEY, description TEXT NOT NULL,
                    owner_reserved INTEGER NOT NULL, status TEXT NOT NULL,
                    approved_by TEXT NOT NULL REFERENCES owners(owner_id)
                )
            """,
            "unique_constraint": """
                CREATE TABLE permission_catalog (
                    permission_id TEXT PRIMARY KEY, description TEXT NOT NULL UNIQUE,
                    owner_reserved INTEGER NOT NULL, status TEXT NOT NULL,
                    approved_by TEXT NOT NULL
                )
            """,
        }
        for name, ddl in variants.items():
            with self.subTest(name=name):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS permission_catalog")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(ddl)
                self.db.execute(
                    "INSERT INTO permission_catalog VALUES ('p', 'description', 0, 'draft', 'OWNER')"
                    if name != "extra_column" else
                    "INSERT INTO permission_catalog VALUES ('p', 'description', 0, 'draft', 'OWNER', NULL)"
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_permission_catalog_schema(self.db)
                self.assertEqual(self._history(), ())
                self.assertEqual(self.db.execute("SELECT permission_id FROM permission_catalog").fetchone()[0], "p")

    def test_extra_index_or_trigger_is_rejected(self):
        for ddl in (
            "CREATE INDEX permission_catalog_status_idx ON permission_catalog(status)",
            "CREATE TRIGGER permission_catalog_guard BEFORE INSERT ON permission_catalog BEGIN SELECT 1; END",
        ):
            with self.subTest(ddl=ddl):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS permission_catalog")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(CREATE_LEGACY)
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_permission_catalog_schema(self.db)
                self.assertEqual(self._history(), ())


    def test_repository_startup_and_reopen_preserve_catalogue_hydration(self):
        with tempfile.TemporaryDirectory() as directory:
            database = str(Path(directory) / "foundation.sqlite3")
            repository = SQLiteRegistryRepository(database)
            repository.connection.execute(
                "INSERT INTO permission_catalog VALUES (?, ?, ?, ?, ?)",
                ("permission.legacy", "Legacy permission", 2, "active", "OWNER"),
            )
            repository.connection.commit()
            repository.close()

            reopened = SQLiteRegistryRepository(database)
            try:
                definition = reopened.permission_catalog["permission.legacy"]
                self.assertTrue(definition.owner_reserved)
                self.assertEqual(definition.status.value, "active")
                self.assertEqual(
                    reopened.connection.execute(
                        "SELECT owner_reserved FROM permission_catalog WHERE permission_id=?",
                        ("permission.legacy",),
                    ).fetchone()[0],
                    2,
                )
            finally:
                reopened.close()

    def test_apply_rejects_caller_owned_transaction_without_invoking_preflight(self):
        called = []
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('uncommitted')")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply(
                "group_foundation.permission_catalog",
                _permission_catalog_migrations(),
                preflight=lambda connection: called.append(True),
            )
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(called, [])
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_inside_caller_transaction_is_read_only_and_preserves_ownership(self):
        prepare_permission_catalog_schema(self.db)
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        result = prepare_permission_catalog_schema(self.db)
        self.assertEqual(result.applied_versions, ())
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute("SELECT value FROM caller_state").fetchone()[0], "caller-owned")
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_before_apply_inside_caller_transaction_fails_without_ownership_change(self):
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationNotApplied):
            prepare_permission_catalog_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute("SELECT value FROM caller_state").fetchone()[0], "caller-owned")
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
