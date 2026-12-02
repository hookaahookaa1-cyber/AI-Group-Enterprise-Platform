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
from group_foundation.approval_workflow_record_schema_migrations import (
    _approval_workflow_record_migrations,
    _approval_workflow_record_specs,
    prepare_approval_workflow_record_schema,
)
from group_foundation.models import (
    ApprovalRequestStatus,
    Business,
    Company,
    Group,
)
from group_foundation.repository import (
    ApprovalRecord,
    ApprovalRequest,
)
from group_foundation.sqlite_repository import SQLiteRegistryRepository


PARENT_DDL = (
    "CREATE TABLE IF NOT EXISTS businesses(business_id TEXT PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS groups(group_id TEXT PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS companies(company_id TEXT PRIMARY KEY)",
)


class ApprovalWorkflowRecordSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.runner = SQLiteSchemaMigrationRunner(self.db)
        for statement in PARENT_DDL:
            self.db.execute(statement)
        self.db.executemany("INSERT INTO businesses VALUES (?)", (("B-1",), ("B-2",)))
        self.db.executemany("INSERT INTO groups VALUES (?)", (("G-1",), ("G-2",)))
        self.db.executemany("INSERT INTO companies VALUES (?)", (("C-1",), ("C-2",)))
        self.db.commit()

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
            "WHERE component='group_foundation.approval_workflow_records'"
        ).fetchall())

    def _drop_tables_and_history(self):
        for spec in _approval_workflow_record_specs():
            self.db.execute(f"DROP TABLE IF EXISTS {spec['table']}")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self.db.commit()

    def _create_legacy_table(self, table):
        spec = next(item for item in _approval_workflow_record_specs() if item["table"] == table)
        self.db.execute(spec["ddl"])

    def test_fresh_database_creates_all_four_exact_tables_and_one_history_row(self):
        prepare_approval_workflow_record_schema(self.db)

        self.assertEqual(len(self._history()), 1)
        for spec in _approval_workflow_record_specs():
            table = spec["table"]
            columns = self.db.execute(f"PRAGMA table_info({table})").fetchall()
            self.assertEqual([row[1] for row in columns], [item[0] for item in spec["columns"]])
            self.assertEqual(len(self.db.execute(f"PRAGMA index_list({table})").fetchall()), 1)
            self.assertEqual(
                len(self.db.execute(f"PRAGMA foreign_key_list({table})").fetchall()),
                len(spec["foreign_keys"]),
            )
            self.assertEqual(
                self.db.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND tbl_name=?",
                    (table,),
                ).fetchone()[0],
                0,
            )

    def test_exact_populated_legacy_stores_are_adopted_without_rewriting(self):
        for spec in _approval_workflow_record_specs():
            self._create_legacy_table(spec["table"])

        self.db.execute(
            "INSERT INTO approval_requests VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("APR-B", "finance.commit", "business:B-1", "B-1", "REQ", "PREP",
             "draft", None, None, None, "", "external://legacy\\nreference", "created", "updated"),
        )
        self.db.execute(
            "INSERT INTO scoped_approval_requests VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("APR-G", "company.registry.create", "group:G-1", "G-1", None, "REQ", "PREP",
             "reviewed", "REV", "approved", None, "reviewed", "evidence://E-1", "created", "updated"),
        )
        self.db.execute(
            "INSERT INTO approvals VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("approval:APR-B", "finance.commit", "business:B-1", "B-1", "OWNER", 2, None, None),
        )
        self.db.execute(
            "INSERT INTO scoped_approvals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("approval:APR-G", "company.registry.create", "group:G-1", "G-1", None,
             "OWNER", -1, "PREP", "REV"),
        )
        before = {
            spec["table"]: self.db.execute(f"SELECT * FROM {spec['table']} ORDER BY rowid").fetchall()
            for spec in _approval_workflow_record_specs()
        }
        self.db.commit()

        prepare_approval_workflow_record_schema(self.db)

        after = {
            spec["table"]: self.db.execute(f"SELECT * FROM {spec['table']} ORDER BY rowid").fetchall()
            for spec in _approval_workflow_record_specs()
        }
        self.assertEqual(after, before)
        self.assertEqual(len(self._history()), 1)
        self.assertEqual(after["approvals"][0][5], 2)
        self.assertEqual(after["scoped_approvals"][0][6], -1)

    def test_all_fifteen_partial_legacy_presence_combinations_are_adopted(self):
        tables = tuple(spec["table"] for spec in _approval_workflow_record_specs())
        for mask in range(1, 1 << len(tables)):
            with self.subTest(mask=mask):
                self._drop_tables_and_history()
                for index, table in enumerate(tables):
                    if mask & (1 << index):
                        self._create_legacy_table(table)
                self.db.commit()

                prepare_approval_workflow_record_schema(self.db)

                for table in tables:
                    self.assertIsNotNone(self.db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (table,),
                    ).fetchone())
                self.assertEqual(len(self._history()), 1)

    def test_cross_store_duplicate_request_ids_fail_including_null_ids(self):
        for duplicate_id in ("APR-DUP", None):
            with self.subTest(duplicate_id=duplicate_id):
                self._drop_tables_and_history()
                self._create_legacy_table("approval_requests")
                self._create_legacy_table("scoped_approval_requests")
                self.db.execute(
                    "INSERT INTO approval_requests VALUES (?, 'a', 'business:B-1', 'B-1', 'r', 'p', 'draft', NULL, NULL, NULL, '', '', 'c', 'u')",
                    (duplicate_id,),
                )
                self.db.execute(
                    "INSERT INTO scoped_approval_requests VALUES (?, 'a', 'group:G-1', 'G-1', NULL, 'r', 'p', 'draft', NULL, NULL, NULL, '', '', 'c', 'u')",
                    (duplicate_id,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_workflow_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_cross_store_duplicate_approval_ids_fail_including_null_ids(self):
        for duplicate_id in ("APP-DUP", None):
            with self.subTest(duplicate_id=duplicate_id):
                self._drop_tables_and_history()
                self._create_legacy_table("approvals")
                self._create_legacy_table("scoped_approvals")
                self.db.execute(
                    "INSERT INTO approvals VALUES (?, 'a', 'business:B-1', 'B-1', 'OWNER', 1, NULL, NULL)",
                    (duplicate_id,),
                )
                self.db.execute(
                    "INSERT INTO scoped_approvals VALUES (?, 'a', 'group:G-1', 'G-1', NULL, 'OWNER', 1, NULL, NULL)",
                    (duplicate_id,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_workflow_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_same_store_null_primary_keys_and_nullable_fields_are_preserved(self):
        self._create_legacy_table("approval_requests")
        self.db.execute(
            "INSERT INTO approval_requests VALUES (NULL, 'a', 'business:B-1', 'B-1', 'r', 'p', 'draft', NULL, NULL, NULL, '', '', 'c', 'u')"
        )
        self.db.execute(
            "INSERT INTO approval_requests VALUES (NULL, 'b', 'business:B-2', 'B-2', 'r2', 'p2', 'submitted', NULL, NULL, NULL, '', '', 'c2', 'u2')"
        )
        self.db.commit()

        prepare_approval_workflow_record_schema(self.db)

        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM approval_requests WHERE request_id IS NULL").fetchone()[0],
            2,
        )
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM approval_requests WHERE reviewer_id IS NULL AND approver_id IS NULL"
            ).fetchone()[0],
            2,
        )

    def test_all_request_statuses_are_accepted_and_invalid_status_is_rejected(self):
        statuses = ("draft", "submitted", "reviewed", "approved", "rejected", "withdrawn")
        for status in statuses:
            with self.subTest(status=status):
                self._drop_tables_and_history()
                self._create_legacy_table("approval_requests")
                self.db.execute(
                    "INSERT INTO approval_requests VALUES ('APR-1', 'a', 'business:B-1', 'B-1', 'r', 'p', ?, NULL, NULL, NULL, '', '', 'c', 'u')",
                    (status,),
                )
                self.db.commit()
                prepare_approval_workflow_record_schema(self.db)
        self._drop_tables_and_history()
        self._create_legacy_table("approval_requests")
        self.db.execute(
            "INSERT INTO approval_requests VALUES ('APR-1', 'a', 'business:B-1', 'B-1', 'r', 'p', 'unknown', NULL, NULL, NULL, '', '', 'c', 'u')"
        )
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_approval_workflow_record_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_nonzero_approved_integers_are_preserved_and_wrong_storage_fails(self):
        for value in (0, 1, 2, -1):
            with self.subTest(value=value):
                self._drop_tables_and_history()
                self._create_legacy_table("approvals")
                self.db.execute(
                    "INSERT INTO approvals VALUES ('A-1', 'a', 'business:B-1', 'B-1', 'OWNER', ?, NULL, NULL)",
                    (value,),
                )
                self.db.commit()
                prepare_approval_workflow_record_schema(self.db)
                self.assertEqual(
                    self.db.execute("SELECT approved, typeof(approved) FROM approvals").fetchone(),
                    (value, "integer"),
                )

        for value in ("not-integer", 2.5, sqlite3.Binary(b"2")):
            with self.subTest(invalid=value):
                self._drop_tables_and_history()
                self._create_legacy_table("approvals")
                self.db.execute(
                    "INSERT INTO approvals VALUES ('A-1', 'a', 'business:B-1', 'B-1', 'OWNER', ?, NULL, NULL)",
                    (value,),
                )
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_workflow_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_fk_orphans_fail_but_actor_and_evidence_refs_are_not_new_fks(self):
        self._create_legacy_table("approval_requests")
        self.db.execute(
            "INSERT INTO approval_requests VALUES ('APR-1', 'a', 'business:B-1', 'B-1', 'unknown-requester', 'unknown-preparer', 'draft', NULL, NULL, NULL, '', 'evidence://not-registered', 'c', 'u')"
        )
        self.db.commit()
        prepare_approval_workflow_record_schema(self.db)
        self.assertEqual(len(self._history()), 1)

        self._drop_tables_and_history()
        self._create_legacy_table("approval_requests")
        self.db.execute(
            "INSERT INTO approval_requests VALUES ('APR-1', 'a', 'business:MISSING', 'MISSING', 'r', 'p', 'draft', NULL, NULL, NULL, '', '', 'c', 'u')"
        )
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_approval_workflow_record_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_schema_drift_in_each_store_fails_closed(self):
        variants = (
            ("approval_requests", """
                CREATE TABLE approval_requests (
                    request_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    business_id TEXT NOT NULL, requester_id TEXT NOT NULL, preparer_id TEXT NOT NULL,
                    status TEXT NOT NULL, reviewer_id TEXT, reviewer_outcome TEXT, approver_id TEXT,
                    decision_reason TEXT NOT NULL, evidence_refs TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL, extra TEXT
                )
            """),
            ("scoped_approval_requests", """
                CREATE TABLE scoped_approval_requests (
                    request_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    group_id TEXT NOT NULL, company_id TEXT NOT NULL, requester_id TEXT NOT NULL,
                    preparer_id TEXT NOT NULL, status TEXT NOT NULL, reviewer_id TEXT,
                    reviewer_outcome TEXT, approver_id TEXT, decision_reason TEXT NOT NULL,
                    evidence_refs TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                )
            """),
            ("approvals", """
                CREATE TABLE approvals (
                    approval_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    business_id TEXT NOT NULL, approver_id TEXT NOT NULL, approved TEXT NOT NULL,
                    preparer_id TEXT, reviewer_id TEXT
                )
            """),
            ("scoped_approvals", """
                CREATE TABLE scoped_approvals (
                    approval_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
                    group_id TEXT NOT NULL, company_id TEXT, approver_id TEXT NOT NULL,
                    approved INTEGER NOT NULL, preparer_id TEXT, reviewer_id TEXT,
                    FOREIGN KEY(approver_id) REFERENCES employees(employee_id)
                )
            """),
        )
        for table, ddl in variants:
            with self.subTest(table=table):
                self._drop_tables_and_history()
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_approval_workflow_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_extra_index_or_trigger_on_each_store_fails_closed(self):
        for spec in _approval_workflow_record_specs():
            for kind in ("index", "trigger"):
                with self.subTest(table=spec["table"], kind=kind):
                    self._drop_tables_and_history()
                    table = spec["table"]
                    self._create_legacy_table(table)
                    if kind == "index":
                        self.db.execute(f"CREATE INDEX {table}_extra_idx ON {table}(scope_key)")
                    else:
                        self.db.execute(
                            f"CREATE TRIGGER {table}_extra_trigger BEFORE INSERT ON {table} BEGIN SELECT 1; END"
                        )
                    self.db.commit()
                    with self.assertRaises(SchemaMigrationPreconditionError):
                        prepare_approval_workflow_record_schema(self.db)
                    self.assertEqual(self._history(), ())

    def test_missing_parent_table_fails_before_creating_any_store(self):
        self.db.execute("DROP TABLE businesses")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_approval_workflow_record_schema(self.db)
        self.assertEqual(self._history(), ())
        for spec in _approval_workflow_record_specs():
            self.assertIsNone(self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (spec["table"],),
            ).fetchone())

    def test_repository_reopen_preserves_business_and_scoped_request_approval_maps(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite3"
            repository = SQLiteRegistryRepository(path)
            repository.add_group(Group("G-1", "Group"))
            repository.add_company(Company("C-1", "G-1", "Company"))
            repository.add_business(Business("B-1", "G-1", "C-1", "Business"))
            repository.add_approval_request(ApprovalRequest(
                "APR-B", "finance.commit", "business:B-1", "REQ", "PREP",
                ApprovalRequestStatus.APPROVED, evidence_refs=("external://legacy",),
            ))
            repository.add_approval_request(ApprovalRequest(
                "APR-G", "company.registry.create", "group:G-1", "REQ", "PREP",
                ApprovalRequestStatus.REVIEWED,
            ))
            repository.add_approval(ApprovalRecord(
                "approval:APR-B", "finance.commit", "business:B-1", "OWNER", 2, "PREP", None,
            ))
            repository.add_approval(ApprovalRecord(
                "approval:APR-G", "company.registry.create", "group:G-1", "OWNER", -1, None, "REV",
            ))
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                self.assertEqual(reopened.approval_requests["APR-B"].status, ApprovalRequestStatus.APPROVED)
                self.assertEqual(reopened.approval_requests["APR-G"].status, ApprovalRequestStatus.REVIEWED)
                self.assertEqual(reopened.approval_requests["APR-B"].evidence_refs, ("external://legacy",))
                self.assertTrue(reopened.approvals["approval:APR-B"].approved)
                self.assertTrue(reopened.approvals["approval:APR-G"].approved)
                self.assertEqual(
                    reopened.connection.execute("SELECT approved FROM approvals").fetchone()[0], 2
                )
                self.assertEqual(
                    reopened.connection.execute("SELECT approved FROM scoped_approvals").fetchone()[0], -1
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
                "group_foundation.approval_workflow_records",
                _approval_workflow_record_migrations(),
                preflight=lambda connection: called.append(True),
            )
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(called, [])
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_inside_caller_transaction_is_read_only_and_preserves_ownership(self):
        prepare_approval_workflow_record_schema(self.db)
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        prepare_approval_workflow_record_schema(self.db)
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
            prepare_approval_workflow_record_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
