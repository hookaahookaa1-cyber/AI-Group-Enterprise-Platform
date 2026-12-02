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
from group_foundation.application import FoundationApplication
from group_foundation.governance import (
    DecisionStatus,
    PolicyStatus,
)
from group_foundation.governance_record_schema_migrations import (
    _governance_record_migrations,
    _governance_record_specs,
    prepare_governance_record_schema,
)
from group_foundation.sqlite_repository import SQLiteRegistryRepository


CREATE_DECISIONS = """
CREATE TABLE decisions (
    decision_id TEXT PRIMARY KEY, version INTEGER NOT NULL,
    decision_type TEXT NOT NULL, status TEXT NOT NULL, scope_key TEXT NOT NULL,
    requester_id TEXT NOT NULL, preparer_id TEXT NOT NULL,
    reviewer_id TEXT, approver_id TEXT, content TEXT NOT NULL, rationale TEXT NOT NULL,
    evidence_refs TEXT NOT NULL, linked_requirement_ids TEXT NOT NULL,
    effective_at TEXT, expires_at TEXT, review_at TEXT,
    supersedes_decision_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
)
"""
CREATE_POLICIES = """
CREATE TABLE policies (
    policy_id TEXT PRIMARY KEY, version INTEGER NOT NULL, title TEXT NOT NULL,
    status TEXT NOT NULL, scope_key TEXT NOT NULL, owner_id TEXT NOT NULL,
    statement TEXT NOT NULL, rationale TEXT NOT NULL,
    effective_at TEXT, expires_at TEXT, review_at TEXT,
    supersedes_policy_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
)
"""


class GovernanceRecordSchemaMigrationTests(unittest.TestCase):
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
            "WHERE component='group_foundation.governance_records'"
        ).fetchall())

    def _drop_tables_and_history(self):
        self.db.execute("DROP TABLE IF EXISTS decisions")
        self.db.execute("DROP TABLE IF EXISTS policies")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self.db.commit()

    def _create_legacy(self, table):
        self.db.execute(CREATE_DECISIONS if table == "decisions" else CREATE_POLICIES)

    def _insert_decision(self, *, decision_id=None, version=1, status="draft"):
        self.db.execute(
            "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                decision_id, version, "operating", status, "business:legacy-scope",
                "requester", "preparer", None, None, "decision content", "decision rationale",
                "evidence://one\nevidence://two", "REQ-1\nREQ-2",
                None, None, None, None, "created", "updated",
            ),
        )

    def _insert_policy(self, *, policy_id=None, version=1, status="draft"):
        self.db.execute(
            "INSERT INTO policies VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                policy_id, version, "Legacy policy", status, "company:legacy-scope",
                "owner", "policy statement", "policy rationale",
                None, None, None, None, "created", "updated",
            ),
        )

    def test_fresh_database_creates_both_exact_tables_and_one_history_row(self):
        prepare_governance_record_schema(self.db)

        self.assertEqual(len(self._history()), 1)
        for spec in _governance_record_specs():
            table = spec["table"]
            self.assertEqual(
                [row[1] for row in self.db.execute(f"PRAGMA table_info({table})")],
                [item[0] for item in spec["columns"]],
            )
            self.assertEqual(len(self.db.execute(f"PRAGMA index_list({table})").fetchall()), 1)
            self.assertEqual(self.db.execute(f"PRAGMA foreign_key_list({table})").fetchall(), [])

    def test_exact_populated_legacy_rows_are_adopted_without_rewriting(self):
        self._create_legacy("decisions")
        self._create_legacy("policies")
        self._insert_decision(decision_id=None, version=-3, status="deferred")
        self._insert_policy(policy_id=None, version=0, status="inactive")
        before = {
            table: self.db.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
            for table in ("decisions", "policies")
        }
        self.db.commit()

        prepare_governance_record_schema(self.db)

        after = {
            table: self.db.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
            for table in ("decisions", "policies")
        }
        self.assertEqual(after, before)
        self.assertEqual(len(self._history()), 1)
        self.assertEqual(after["decisions"][0][1], -3)
        self.assertEqual(after["policies"][0][1], 0)

    def test_partial_legacy_presence_combinations_are_adopted_atomically(self):
        for existing in (("decisions",), ("policies",), ("decisions", "policies")):
            with self.subTest(existing=existing):
                self._drop_tables_and_history()
                for table in existing:
                    self._create_legacy(table)
                self.db.commit()

                prepare_governance_record_schema(self.db)

                for table in ("decisions", "policies"):
                    self.assertIsNotNone(self.db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (table,),
                    ).fetchone())
                self.assertEqual(len(self._history()), 1)

    def test_all_decision_and_policy_statuses_are_accepted(self):
        statuses = {
            "decisions": tuple(item.value for item in DecisionStatus),
            "policies": tuple(item.value for item in PolicyStatus),
        }
        for table, values in statuses.items():
            for status in values:
                with self.subTest(table=table, status=status):
                    self._drop_tables_and_history()
                    self._create_legacy(table)
                    if table == "decisions":
                        self._insert_decision(decision_id="DEC-1", status=status)
                    else:
                        self._insert_policy(policy_id="POL-1", status=status)
                    self.db.commit()
                    prepare_governance_record_schema(self.db)

    def test_malformed_statuses_fail_before_history_commit(self):
        for table in ("decisions", "policies"):
            with self.subTest(table=table):
                self._drop_tables_and_history()
                self._create_legacy(table)
                if table == "decisions":
                    self._insert_decision(decision_id="DEC-1", status="not-a-decision-status")
                else:
                    self._insert_policy(policy_id="POL-1", status="not-a-policy-status")
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_governance_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_version_must_be_integer_but_integer_values_are_not_normalized(self):
        for value in (-4, 0, 1, 999):
            with self.subTest(value=value):
                self._drop_tables_and_history()
                self._create_legacy("decisions")
                self._insert_decision(decision_id="DEC-1", version=value)
                self.db.commit()
                prepare_governance_record_schema(self.db)
                self.assertEqual(
                    self.db.execute("SELECT version, typeof(version) FROM decisions").fetchone(),
                    (value, "integer"),
                )

        for value in ("not-integer", 2.5, sqlite3.Binary(b"2")):
            with self.subTest(invalid=value):
                self._drop_tables_and_history()
                self._create_legacy("policies")
                self._insert_policy(policy_id="POL-1", version=value)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_governance_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_null_ids_optional_fields_and_newline_text_are_preserved(self):
        self._create_legacy("decisions")
        self._insert_decision(decision_id=None)
        self.db.commit()
        prepare_governance_record_schema(self.db)
        row = self.db.execute(
            "SELECT decision_id, reviewer_id, approver_id, evidence_refs, linked_requirement_ids "
            "FROM decisions"
        ).fetchone()
        self.assertEqual(row[0], None)
        self.assertEqual(row[1:3], (None, None))
        self.assertEqual(row[3], "evidence://one\nevidence://two")
        self.assertEqual(row[4], "REQ-1\nREQ-2")

    def test_wrong_text_storage_class_fails_but_no_scope_or_actor_fk_is_invented(self):
        self._create_legacy("decisions")
        self._insert_decision(
            decision_id="DEC-1",
        )
        self.db.commit()
        prepare_governance_record_schema(self.db)
        self.assertEqual(len(self._history()), 1)

        self._drop_tables_and_history()
        self._create_legacy("policies")
        self._insert_policy(policy_id="POL-1")
        self.db.execute("UPDATE policies SET owner_id=CAST('owner' AS BLOB)")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_governance_record_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_schema_drift_in_each_table_fails_closed(self):
        variants = (
            ("decisions", """
                CREATE TABLE decisions (
                    decision_id TEXT PRIMARY KEY, version INTEGER NOT NULL,
                    decision_type TEXT NOT NULL, status TEXT NOT NULL, scope_key TEXT NOT NULL,
                    requester_id TEXT NOT NULL, preparer_id TEXT NOT NULL,
                    reviewer_id TEXT, approver_id TEXT, content TEXT NOT NULL, rationale TEXT NOT NULL,
                    evidence_refs TEXT NOT NULL, linked_requirement_ids TEXT NOT NULL,
                    effective_at TEXT, expires_at TEXT, review_at TEXT,
                    supersedes_decision_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                    extra TEXT
                )
            """),
            ("policies", """
                CREATE TABLE policies (
                    policy_id TEXT PRIMARY KEY, version TEXT NOT NULL, title TEXT NOT NULL,
                    status TEXT NOT NULL, scope_key TEXT NOT NULL, owner_id TEXT NOT NULL,
                    statement TEXT NOT NULL, rationale TEXT NOT NULL,
                    effective_at TEXT, expires_at TEXT, review_at TEXT,
                    supersedes_policy_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                )
            """),
        )
        for table, ddl in variants:
            with self.subTest(table=table):
                self._drop_tables_and_history()
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_governance_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_extra_index_or_trigger_fails_closed(self):
        for table, create in (
            ("decisions", "CREATE INDEX decisions_status_idx ON decisions(status)"),
            ("policies", "CREATE TRIGGER policies_guard BEFORE INSERT ON policies BEGIN SELECT 1; END"),
        ):
            with self.subTest(table=table):
                self._drop_tables_and_history()
                self._create_legacy(table)
                self.db.execute(create)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_governance_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_repository_reopen_preserves_decision_policy_lifecycle_and_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite3"
            repository = SQLiteRegistryRepository(path)
            app = FoundationApplication(repository)
            app.create_group("G-1", "Group")
            app.create_company("C-1", "G-1", "Company")
            app.create_business("B-1", "G-1", "C-1", "Business")
            app.create_decision(
                decision_id="DEC-1", decision_type="operating", scope_key="business:B-1",
                requester_id="REQ", preparer_id="PREP", content="Decision content",
                rationale="Decision rationale", evidence_refs=("evidence://one",),
                linked_requirement_ids=("REQ-1",),
            )
            app.transition_decision("DEC-1", target="submitted", actor_id="PREP")
            app.create_policy(
                policy_id="POL-1", title="Policy", scope_key="business:B-1",
                owner_id="OWNER", statement="Policy statement", rationale="Policy rationale",
            )
            app.transition_policy("POL-1", target="active", actor_id="OWNER")
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                self.assertEqual(reopened.decisions["DEC-1"].status, DecisionStatus.SUBMITTED)
                self.assertEqual(reopened.decisions["DEC-1"].evidence_refs, ("evidence://one",))
                self.assertEqual(reopened.decisions["DEC-1"].linked_requirement_ids, ("REQ-1",))
                self.assertEqual(reopened.policies["POL-1"].status, PolicyStatus.ACTIVE)
                self.assertTrue(any(event.action == "decision.create" for event in reopened.audit_events))
                self.assertTrue(any(event.action == "policy.transition" for event in reopened.audit_events))
            finally:
                reopened.close()

    def test_apply_rejects_caller_transaction_without_invoking_preflight(self):
        called = []
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply(
                "group_foundation.governance_records",
                _governance_record_migrations(),
                preflight=lambda connection: called.append(True),
            )
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(called, [])
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_inside_caller_transaction_is_read_only_and_preserves_ownership(self):
        prepare_governance_record_schema(self.db)
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        prepare_governance_record_schema(self.db)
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
            prepare_governance_record_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
