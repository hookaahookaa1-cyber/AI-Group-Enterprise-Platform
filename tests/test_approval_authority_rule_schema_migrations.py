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
from group_foundation.approval_authority_rule_schema_migrations import (
    _approval_authority_rule_migrations,
    prepare_approval_authority_rule_schema,
)
from group_foundation.models import (
    ApprovalAuthorityRule,
    AuthorityRuleStatus,
)
from group_foundation.sqlite_repository import SQLiteRegistryRepository


CREATE_LEGACY = """
CREATE TABLE approval_authority_rules (
    rule_id TEXT PRIMARY KEY,
    action TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    approver_type TEXT NOT NULL,
    independent_review_required INTEGER NOT NULL,
    status TEXT NOT NULL,
    approved_by TEXT NOT NULL
)
"""


class ApprovalAuthorityRuleSchemaMigrationTests(unittest.TestCase):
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
            "WHERE component='group_foundation.approval_authority_rules'"
        ).fetchall())

    def _create_legacy(self, rows=()):
        self.db.execute(CREATE_LEGACY)
        if rows:
            self.db.executemany(
                "INSERT INTO approval_authority_rules VALUES (?, ?, ?, ?, ?, ?, ?)",
                rows,
            )
        self.db.commit()

    def test_fresh_database_creates_exact_baseline_and_one_history_row(self):
        prepare_approval_authority_rule_schema(self.db)

        self.assertEqual(len(self._history()), 1)
        self.assertEqual(
            [row[1] for row in self.db.execute("PRAGMA table_info(approval_authority_rules)")],
            [
                "rule_id", "action", "scope_key", "approver_type",
                "independent_review_required", "status", "approved_by",
            ],
        )
        self.assertEqual(len(self.db.execute("PRAGMA index_list(approval_authority_rules)").fetchall()), 1)
        self.assertEqual(self.db.execute("PRAGMA foreign_key_list(approval_authority_rules)").fetchall(), [])
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND tbl_name='approval_authority_rules'"
            ).fetchone()[0],
            0,
        )

    def test_exact_populated_legacy_rows_are_adopted_without_rewriting(self):
        rows = (
            (None, "finance.commit", "business:B-1", "OWNER_ONLY", 2, "active", "OWNER"),
            ("AR-2", "company.registry.create", "group:G-1", "OWNER_ONLY", -1, "draft", "OWNER"),
        )
        self._create_legacy(rows)
        before = self.db.execute(
            "SELECT * FROM approval_authority_rules ORDER BY rowid"
        ).fetchall()

        prepare_approval_authority_rule_schema(self.db)

        after = self.db.execute(
            "SELECT * FROM approval_authority_rules ORDER BY rowid"
        ).fetchall()
        self.assertEqual(after, before)
        self.assertEqual(after, list(rows))
        self.assertEqual(len(self._history()), 1)

    def test_nonzero_integer_independent_review_values_are_preserved(self):
        for value in (0, 1, 2, -1, 9):
            with self.subTest(value=value):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS approval_authority_rules")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(CREATE_LEGACY)
                self.db.execute(
                    "INSERT INTO approval_authority_rules VALUES (NULL, 'action', 'group:G-1', 'OWNER_ONLY', ?, 'active', 'OWNER')",
                    (value,),
                )
                self.db.commit()
                prepare_approval_authority_rule_schema(self.db)
                self.assertEqual(
                    self.db.execute(
                        "SELECT independent_review_required, typeof(independent_review_required) "
                        "FROM approval_authority_rules"
                    ).fetchone(),
                    (value, "integer"),
                )

    def test_invalid_status_fails_before_migration_history(self):
        for status in ("unknown", 1):
            with self.subTest(status=status):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS approval_authority_rules")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(CREATE_LEGACY)
                self.db.execute(
                    "INSERT INTO approval_authority_rules VALUES ('AR-1', 'action', 'group:G-1', 'OWNER_ONLY', 0, ?, 'OWNER')",
                    (status,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_authority_rule_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_invalid_independent_review_storage_classes_fail_closed(self):
        for value in ("not-an-integer", 2.5, sqlite3.Binary(b"2")):
            with self.subTest(value=value):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS approval_authority_rules")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(CREATE_LEGACY)
                self.db.execute(
                    "INSERT INTO approval_authority_rules VALUES ('AR-1', 'action', 'group:G-1', 'OWNER_ONLY', ?, 'draft', 'OWNER')",
                    (value,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_authority_rule_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_text_storage_classes_are_checked_but_null_rule_id_is_allowed(self):
        self._create_legacy(((None, "action", "group:G-1", "OWNER_ONLY", 1, "active", "OWNER"),))
        self.db.execute(
            "UPDATE approval_authority_rules SET scope_key=CAST(7 AS BLOB)"
        )
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_approval_authority_rule_schema(self.db)
        self.assertEqual(self._history(), ())

        self.db.rollback()
        self.db.execute("DROP TABLE IF EXISTS approval_authority_rules")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self._create_legacy(((None, "action", "group:G-1", "OWNER_ONLY", 1, "active", "OWNER"),))
        prepare_approval_authority_rule_schema(self.db)
        self.assertIsNone(
            self.db.execute("SELECT rule_id FROM approval_authority_rules").fetchone()[0]
        )

    def test_schema_drift_is_rejected_without_row_rewrite_or_history(self):
        variants = {
            "extra_column": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required INTEGER NOT NULL,
                    status TEXT NOT NULL, approved_by TEXT NOT NULL, extra TEXT
                )
            """,
            "wrong_type": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required TEXT NOT NULL,
                    status TEXT NOT NULL, approved_by TEXT NOT NULL
                )
            """,
            "wrong_nullability": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT PRIMARY KEY, action TEXT, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required INTEGER NOT NULL,
                    status TEXT NOT NULL, approved_by TEXT NOT NULL
                )
            """,
            "default": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL, approved_by TEXT NOT NULL
                )
            """,
            "check": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required INTEGER NOT NULL,
                    status TEXT NOT NULL CHECK(status <> ''), approved_by TEXT NOT NULL
                )
            """,
            "unique": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT PRIMARY KEY, action TEXT NOT NULL UNIQUE, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required INTEGER NOT NULL,
                    status TEXT NOT NULL, approved_by TEXT NOT NULL
                )
            """,
            "foreign_key": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required INTEGER NOT NULL,
                    status TEXT NOT NULL, approved_by TEXT NOT NULL REFERENCES employees(employee_id)
                )
            """,
            "missing_primary_key": """
                CREATE TABLE approval_authority_rules (
                    rule_id TEXT, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL, independent_review_required INTEGER NOT NULL,
                    status TEXT NOT NULL, approved_by TEXT NOT NULL
                )
            """,
        }
        for name, ddl in variants.items():
            with self.subTest(name=name):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS approval_authority_rules")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(ddl)
                self.db.execute(
                    "INSERT INTO approval_authority_rules VALUES ('AR-1', 'action', 'group:G-1', 'OWNER_ONLY', 1, 'active', 'OWNER')"
                    if name != "extra_column" else
                    "INSERT INTO approval_authority_rules VALUES ('AR-1', 'action', 'group:G-1', 'OWNER_ONLY', 1, 'active', 'OWNER', NULL)"
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_authority_rule_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_extra_index_or_trigger_fails_closed(self):
        for ddl in (
            "CREATE INDEX authority_rule_status_idx ON approval_authority_rules(status)",
            "CREATE TRIGGER authority_rule_guard BEFORE INSERT ON approval_authority_rules BEGIN SELECT 1; END",
        ):
            with self.subTest(ddl=ddl):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS approval_authority_rules")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(CREATE_LEGACY)
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_authority_rule_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_repository_reopen_preserves_null_rule_id_and_boolean_hydration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite3"
            repository = SQLiteRegistryRepository(path)
            repository.add_authority_rule(ApprovalAuthorityRule(
                None, "finance.commit", "business:B-1", "OWNER_ONLY",
                2, AuthorityRuleStatus.ACTIVE, "OWNER",
            ))
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                self.assertTrue(reopened.authority_rules[None].independent_review_required)
                self.assertEqual(
                    reopened.connection.execute(
                        "SELECT independent_review_required FROM approval_authority_rules"
                    ).fetchone()[0],
                    2,
                )
            finally:
                reopened.close()

    def test_apply_rejects_caller_owned_transaction_without_invoking_preflight(self):
        called = []
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply(
                "group_foundation.approval_authority_rules",
                _approval_authority_rule_migrations(),
                preflight=lambda connection: called.append(True),
            )
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(called, [])
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_inside_caller_transaction_is_read_only_and_preserves_ownership(self):
        prepare_approval_authority_rule_schema(self.db)
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        prepare_approval_authority_rule_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_before_apply_inside_caller_transaction_fails_without_ownership_change(self):
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationNotApplied):
            prepare_approval_authority_rule_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
