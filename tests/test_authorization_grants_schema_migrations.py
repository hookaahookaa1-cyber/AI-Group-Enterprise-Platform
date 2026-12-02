import sqlite3
import tempfile
import unittest
from pathlib import Path
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationPreconditionError,
    SchemaMigrationTransactionError,
    SQLiteSchemaMigrationRunner,
)
from group_foundation.authorization_grants_schema_migrations import (
    _authorization_grants_migrations,
    _grant_table_specs,
    prepare_authorization_grants_schema,
)
from group_foundation.models import (
    Business,
    Company,
    Group,
    JobRole,
    RolePermissionGrant,
    Scope,
)
from group_foundation.repository import PermissionGrant, ScopedPermissionGrant
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.sqlite_repository import SQLiteRegistryRepository


PARENT_DDL = (
    "CREATE TABLE IF NOT EXISTS groups(group_id TEXT PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS companies(company_id TEXT PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS businesses(business_id TEXT PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS job_roles(role_id TEXT PRIMARY KEY)",
)


class AuthorizationGrantsSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.runner = SQLiteSchemaMigrationRunner(self.db)
        self._create_parents()

    def tearDown(self):
        self.db.close()

    def _create_parents(self):
        for statement in PARENT_DDL:
            self.db.execute(statement)
        self.db.executemany("INSERT OR IGNORE INTO groups VALUES (?)", (("G-1",), ("G-2",)))
        self.db.executemany(
            "INSERT OR IGNORE INTO companies VALUES (?)", (("C-1",), ("C-2",))
        )
        self.db.executemany(
            "INSERT OR IGNORE INTO businesses VALUES (?)", (("B-1",), ("B-2",))
        )
        self.db.execute("INSERT OR IGNORE INTO job_roles VALUES ('R-1')")
        self.db.commit()

    def _history(self):
        exists = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone()
        if exists is None:
            return ()
        return tuple(self.db.execute(
            "SELECT component, version, name FROM ai_group_schema_migrations "
            "WHERE component='group_foundation.authorization_grants'"
        ).fetchall())

    def _drop_grant_tables_and_history(self):
        for spec in _grant_table_specs():
            self.db.execute(f"DROP TABLE IF EXISTS {spec['table']}")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self.db.commit()

    def _create_legacy_table(self, table):
        spec = next(item for item in _grant_table_specs() if item["table"] == table)
        self.db.execute(spec["ddl"])

    def test_fresh_database_creates_all_three_exact_tables_and_one_history_row(self):
        prepare_authorization_grants_schema(self.db)

        self.assertEqual(len(self._history()), 1)
        for spec in _grant_table_specs():
            table = spec["table"]
            columns = self.db.execute(f"PRAGMA table_info({table})").fetchall()
            self.assertEqual([row[1] for row in columns], [item[0] for item in spec["columns"]])
            self.assertEqual(len(self.db.execute(f"PRAGMA index_list({table})").fetchall()), 1)
            self.assertEqual(len(self.db.execute(f"PRAGMA foreign_key_list({table})").fetchall()), len(spec["foreign_keys"]))
            self.assertEqual(
                self.db.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND tbl_name=?",
                    (table,),
                ).fetchone()[0],
                0,
            )

    def test_all_exact_populated_legacy_tables_are_adopted_without_rewriting(self):
        for spec in _grant_table_specs():
            self._create_legacy_table(spec["table"])

        self.db.execute(
            "INSERT INTO role_permission_grants VALUES (NULL, 'R-1', 'arbitrary.permission', 'G-1', 'C-2', 'B-2', 'OWNER', 2)"
        )
        self.db.execute(
            "INSERT INTO permission_grants VALUES (NULL, 'EMP-NOT-REGISTERED', 'unregistered.permission', 'B-2', 'OWNER', -1)"
        )
        self.db.execute(
            "INSERT INTO scoped_permission_grants VALUES (NULL, 'EMP-NOT-REGISTERED', 'free.text.permission', 'G-1', 'C-2', 'B-2', 'OWNER', 7)"
        )
        before = {
            spec["table"]: self.db.execute(
                f"SELECT * FROM {spec['table']} ORDER BY rowid"
            ).fetchall()
            for spec in _grant_table_specs()
        }
        self.db.commit()

        prepare_authorization_grants_schema(self.db)

        after = {
            spec["table"]: self.db.execute(
                f"SELECT * FROM {spec['table']} ORDER BY rowid"
            ).fetchall()
            for spec in _grant_table_specs()
        }
        self.assertEqual(after, before)
        self.assertEqual(len(self._history()), 1)
        self.assertEqual(after["role_permission_grants"][0][0], None)
        self.assertEqual(after["role_permission_grants"][0][-1], 2)
        self.assertEqual(after["permission_grants"][0][-1], -1)
        self.assertEqual(after["scoped_permission_grants"][0][-1], 7)

    def test_each_partial_legacy_presence_combination_is_adopted_atomically(self):
        tables = tuple(spec["table"] for spec in _grant_table_specs())
        for mask in range(1, 1 << len(tables)):
            with self.subTest(mask=mask):
                self._drop_grant_tables_and_history()
                for index, table in enumerate(tables):
                    if mask & (1 << index):
                        self._create_legacy_table(table)
                self.db.commit()

                prepare_authorization_grants_schema(self.db)

                for table in tables:
                    self.assertIsNotNone(self.db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (table,),
                    ).fetchone())
                self.assertEqual(len(self._history()), 1)

    def test_schema_drift_in_any_existing_table_fails_without_creating_missing_tables(self):
        variants = (
            (
                "role_permission_grants",
                """
                CREATE TABLE role_permission_grants (
                    mapping_id TEXT PRIMARY KEY, role_id TEXT NOT NULL,
                    permission TEXT NOT NULL, group_id TEXT NOT NULL,
                    company_id TEXT, business_id TEXT, approved_by TEXT NOT NULL,
                    active INTEGER NOT NULL, unexpected TEXT
                )
                """,
            ),
            (
                "permission_grants",
                """
                CREATE TABLE permission_grants (
                    grant_id TEXT PRIMARY KEY, subject_id TEXT NOT NULL,
                    permission TEXT NOT NULL, business_id TEXT NOT NULL,
                    approved_by TEXT NOT NULL, active INTEGER NOT NULL,
                    FOREIGN KEY(subject_id) REFERENCES employees(employee_id)
                )
                """,
            ),
            (
                "scoped_permission_grants",
                """
                CREATE TABLE scoped_permission_grants (
                    grant_id TEXT PRIMARY KEY, subject_id TEXT NOT NULL,
                    permission TEXT NOT NULL, group_id TEXT NOT NULL,
                    company_id TEXT NOT NULL, business_id TEXT,
                    approved_by TEXT NOT NULL, active INTEGER NOT NULL
                )
                """,
            ),
        )
        for table, ddl in variants:
            with self.subTest(table=table):
                self._drop_grant_tables_and_history()
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_authorization_grants_schema(self.db)
                self.assertEqual(self._history(), ())
                for other in set(
                    item["table"] for item in _grant_table_specs()
                ) - {table}:
                    self.assertIsNone(self.db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (other,),
                    ).fetchone())

    def test_extra_index_or_trigger_on_each_table_fails_closed(self):
        for spec in _grant_table_specs():
            for kind in ("index", "trigger"):
                with self.subTest(table=spec["table"], kind=kind):
                    self._drop_grant_tables_and_history()
                    table = spec["table"]
                    self._create_legacy_table(table)
                    if kind == "index":
                        self.db.execute(
                            f"CREATE INDEX {table}_unexpected_idx ON {table}(active)"
                        )
                    else:
                        self.db.execute(
                            f"CREATE TRIGGER {table}_unexpected_trigger "
                            f"BEFORE INSERT ON {table} BEGIN SELECT 1; END"
                        )
                    self.db.commit()
                    with self.assertRaises(SchemaMigrationPreconditionError):
                        prepare_authorization_grants_schema(self.db)
                    self.assertEqual(self._history(), ())

    def test_nonzero_active_integers_are_preserved_and_wrong_storage_classes_fail(self):
        for value in (2, -1, 0, 1):
            with self.subTest(value=value):
                self._drop_grant_tables_and_history()
                self._create_legacy_table("permission_grants")
                self.db.execute(
                    "INSERT INTO permission_grants VALUES (NULL, 'subject', 'permission', 'B-1', 'OWNER', ?)",
                    (value,),
                )
                self.db.commit()
                prepare_authorization_grants_schema(self.db)
                stored = self.db.execute(
                    "SELECT active, typeof(active) FROM permission_grants"
                ).fetchone()
                self.assertEqual(stored, (value, "integer"))

        for value in ("not-an-integer", 2.5, sqlite3.Binary(b"2")):
            with self.subTest(invalid_value=value):
                self._drop_grant_tables_and_history()
                self._create_legacy_table("permission_grants")
                self.db.execute(
                    "INSERT INTO permission_grants VALUES (NULL, 'subject', 'permission', 'B-1', 'OWNER', ?)",
                    (value,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_authorization_grants_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_nullable_scope_columns_and_null_primary_keys_are_preserved(self):
        for spec in _grant_table_specs():
            self._drop_grant_tables_and_history()
            self._create_legacy_table(spec["table"])
            if spec["table"] == "role_permission_grants":
                self.db.execute(
                    "INSERT INTO role_permission_grants VALUES (NULL, 'R-1', 'p', 'G-1', NULL, NULL, 'OWNER', 1)"
                )
            elif spec["table"] == "permission_grants":
                self.db.execute(
                    "INSERT INTO permission_grants VALUES (NULL, 'unregistered-subject', 'free.permission', 'B-1', 'OWNER', 1)"
                )
            else:
                self.db.execute(
                    "INSERT INTO scoped_permission_grants VALUES (NULL, 'unregistered-subject', 'free.permission', 'G-1', NULL, NULL, 'OWNER', 1)"
                )
            before = self.db.execute(f"SELECT * FROM {spec['table']}").fetchall()
            self.db.commit()
            prepare_authorization_grants_schema(self.db)
            self.assertEqual(self.db.execute(f"SELECT * FROM {spec['table']}").fetchall(), before)

    def test_fk_orphans_fail_but_subject_and_permission_have_no_invented_fk(self):
        self._create_legacy_table("permission_grants")
        self.db.execute(
            "INSERT INTO permission_grants VALUES (NULL, 'subject-without-employee-row', 'arbitrary.permission', 'B-1', 'OWNER', 1)"
        )
        self.db.commit()
        prepare_authorization_grants_schema(self.db)
        self.assertEqual(len(self._history()), 1)

        self._drop_grant_tables_and_history()
        self._create_legacy_table("permission_grants")
        self.db.execute(
            "INSERT INTO permission_grants VALUES (NULL, 'subject', 'permission', 'MISSING-BUSINESS', 'OWNER', 1)"
        )
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_authorization_grants_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_missing_parent_table_fails_before_creating_any_grant_table(self):
        self.db.execute("DROP TABLE job_roles")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_authorization_grants_schema(self.db)
        self.assertEqual(self._history(), ())
        for spec in _grant_table_specs():
            self.assertIsNone(self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (spec["table"],),
            ).fetchone())


    def test_repository_reopen_preserves_null_ids_subjects_and_active_truthiness(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite3"
            repository = SQLiteRegistryRepository(path)
            repository.add_group(Group("G-1", "Group"))
            repository.add_company(Company("C-1", "G-1", "Company"))
            repository.add_business(Business("B-1", "G-1", "C-1", "Business"))
            repository.add_role(JobRole("R-1", "Role", None))
            repository.add_role_permission(
                RolePermissionGrant(None, "R-1", "free.role.permission", Scope("G-1"), "OWNER", 2)
            )
            repository.add_grant(
                PermissionGrant(None, "EMP-NOT-REGISTERED", "free.business.permission", "B-1", "OWNER", -1)
            )
            repository.add_scoped_grant(
                ScopedPermissionGrant(None, "EMP-NOT-REGISTERED", "free.scoped.permission", Scope("G-1"), "OWNER", 7)
            )
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                self.assertTrue(reopened.role_permissions[None].active)
                self.assertTrue(reopened.grants[None].active)
                self.assertTrue(reopened.scoped_grants[None].active)
                self.assertEqual(
                    reopened.connection.execute("SELECT active FROM role_permission_grants").fetchone()[0],
                    2,
                )
                self.assertEqual(
                    reopened.connection.execute("SELECT active FROM permission_grants").fetchone()[0],
                    -1,
                )
                self.assertEqual(
                    reopened.connection.execute("SELECT active FROM scoped_permission_grants").fetchone()[0],
                    7,
                )
            finally:
                reopened.close()

    def test_apply_rejects_caller_transaction_without_invoking_preflight(self):
        called = []
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply(
                "group_foundation.authorization_grants",
                _authorization_grants_migrations(),
                preflight=lambda connection: called.append(True),
            )
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(called, [])
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_inside_caller_transaction_is_read_only_and_preserves_ownership(self):
        prepare_authorization_grants_schema(self.db)
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        prepare_authorization_grants_schema(self.db)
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
            prepare_authorization_grants_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
