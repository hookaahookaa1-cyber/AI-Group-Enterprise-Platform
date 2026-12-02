import json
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
from group_foundation.models import (
    ApprovalRequestStatus,
    Business,
    Company,
    Group,
)
from group_foundation.repository import ApprovalRequest
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.usage_overrun_approval import (
    ProviderUsageOverrunApproval,
    USAGE_OVERRUN_APPROVAL_ACTION,
    UsageOverrunApprovalState,
)
from group_foundation.provider_usage_overrun_schema_migrations import (
    _canonical_provider_usage_payload,
    _provider_usage_overrun_migrations,
    prepare_provider_usage_overrun_schema,
)


CREATE_PARENT = "CREATE TABLE approval_requests(request_id TEXT PRIMARY KEY)"
CREATE_LEGACY = """
CREATE TABLE provider_usage_overrun_approvals (
    artifact_id TEXT PRIMARY KEY,
    approval_request_id TEXT NOT NULL UNIQUE,
    state TEXT NOT NULL CHECK(state IN ('pending', 'approved', 'revoked')),
    payload_json TEXT NOT NULL,
    FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
)
"""


class ProviderUsageOverrunSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.runner = SQLiteSchemaMigrationRunner(self.db)
        self.db.execute(CREATE_PARENT)
        self.db.execute("INSERT INTO approval_requests VALUES ('APR-1')")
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
            "WHERE component='group_foundation.provider_usage_overrun_approvals'"
        ).fetchall())

    def _artifact(
        self,
        *,
        artifact_id="ART-1",
        approval_request_id="APR-1",
        state=UsageOverrunApprovalState.PENDING,
    ):
        revoked_at = None
        revocation_reason = ""
        if state == UsageOverrunApprovalState.REVOKED:
            revoked_at = "2026-12-02T01:00:00+00:00"
            revocation_reason = "Owner revoked the overrun"
        return ProviderUsageOverrunApproval(
            artifact_id=artifact_id,
            approval_request_id=approval_request_id,
            group_id="G-1",
            company_id="C-1",
            business_id="B-1",
            case_id="CASE-1",
            reservation_id="RES-1",
            task_id="TASK-1",
            executor_role_id="ROLE-1",
            provider_id="PROVIDER-1",
            provider_contract_version="provider-v1",
            service_id="classification",
            tool_id="lookup",
            tool_contract_version="tool-v1",
            tool_contract_ref="contract://tool-v1",
            idempotency_key="idem-1",
            payload_digest="a" * 64,
            receipt_digest="b" * 64,
            reserved_units=10,
            reserved_cost="1.00",
            actual_units=8,
            actual_cost="0.80",
            approved_max_units=12,
            approved_max_cost="1.20",
            currency="USD",
            created_at="2026-12-02T00:00:00+00:00",
            expires_at="2026-12-03T00:00:00+00:00",
            state=state,
            revoked_at=revoked_at,
            revocation_reason=revocation_reason,
        )

    def _insert_artifact(self, artifact, *, indexed_state=None, payload_json=None,
                         indexed_artifact_id=None, indexed_request_id=None):
        self.db.execute(
            "INSERT INTO provider_usage_overrun_approvals "
            "(artifact_id, approval_request_id, state, payload_json) VALUES (?, ?, ?, ?)",
            (
                artifact.artifact_id if indexed_artifact_id is None else indexed_artifact_id,
                artifact.approval_request_id if indexed_request_id is None else indexed_request_id,
                artifact.state.value if indexed_state is None else indexed_state,
                _canonical_provider_usage_payload(artifact) if payload_json is None else payload_json,
            ),
        )

    def _create_legacy(self):
        self.db.execute(CREATE_LEGACY)

    def test_fresh_database_creates_exact_table_and_one_history_row(self):
        prepare_provider_usage_overrun_schema(self.db)

        self.assertEqual(len(self._history()), 1)
        self.assertEqual(
            [row[1] for row in self.db.execute("PRAGMA table_info(provider_usage_overrun_approvals)")],
            ["artifact_id", "approval_request_id", "state", "payload_json"],
        )
        indexes = self.db.execute("PRAGMA index_list(provider_usage_overrun_approvals)").fetchall()
        self.assertEqual(len(indexes), 2)
        self.assertEqual(
            len(self.db.execute("PRAGMA foreign_key_list(provider_usage_overrun_approvals)").fetchall()),
            1,
        )
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM provider_usage_overrun_approvals"
            ).fetchone()[0],
            0,
        )

    def test_exact_populated_legacy_payload_is_adopted_without_rewriting(self):
        self._create_legacy()
        artifact = self._artifact()
        self._insert_artifact(artifact)
        before = self.db.execute(
            "SELECT artifact_id, approval_request_id, state, payload_json "
            "FROM provider_usage_overrun_approvals"
        ).fetchall()
        self.db.commit()

        prepare_provider_usage_overrun_schema(self.db)

        after = self.db.execute(
            "SELECT artifact_id, approval_request_id, state, payload_json "
            "FROM provider_usage_overrun_approvals"
        ).fetchall()
        self.assertEqual(after, before)
        self.assertEqual(len(self._history()), 1)

    def test_all_allowed_states_are_accepted_when_payload_and_index_match(self):
        for state in UsageOverrunApprovalState:
            with self.subTest(state=state):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS provider_usage_overrun_approvals")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self._create_legacy()
                artifact = self._artifact(state=state)
                self._insert_artifact(artifact)
                self.db.commit()
                prepare_provider_usage_overrun_schema(self.db)

    def test_payload_json_must_be_valid_canonical_and_model_valid(self):
        valid_artifact = self._artifact()
        valid_payload = json.loads(_canonical_provider_usage_payload(valid_artifact))
        cases = (
            ("malformed", "{not-json"),
            ("noncanonical", json.dumps(valid_payload, sort_keys=True, indent=2)),
        )
        for name, payload in cases:
            with self.subTest(name=name):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS provider_usage_overrun_approvals")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self._create_legacy()
                artifact = self._artifact()
                self._insert_artifact(artifact, payload_json=payload)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_provider_usage_overrun_schema(self.db)
                self.assertEqual(self._history(), ())

        self.db.rollback()
        self.db.execute("DROP TABLE IF EXISTS provider_usage_overrun_approvals")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self._create_legacy()
        artifact = self._artifact()
        payload = json.loads(_canonical_provider_usage_payload(artifact))
        payload["actual_units"] = 99
        self._insert_artifact(artifact, payload_json=json.dumps(payload, sort_keys=True, separators=(",", ":")))
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_provider_usage_overrun_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_indexed_artifact_request_and_state_must_match_payload(self):
        cases = (
            {"indexed_artifact_id": "ART-OTHER"},
            {"indexed_request_id": "APR-OTHER"},
            {"indexed_state": "approved"},
        )
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS provider_usage_overrun_approvals")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self._create_legacy()
                self._insert_artifact(self._artifact(), **kwargs)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_provider_usage_overrun_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_foreign_key_orphan_fails_closed(self):
        self._create_legacy()
        artifact = self._artifact(approval_request_id="APR-MISSING")
        self._insert_artifact(artifact)
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_provider_usage_overrun_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_wrong_schema_missing_unique_or_check_or_fk_fails_closed(self):
        variants = (
            """
            CREATE TABLE provider_usage_overrun_approvals (
                artifact_id TEXT PRIMARY KEY,
                approval_request_id TEXT NOT NULL,
                state TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
            )
            """,
            """
            CREATE TABLE provider_usage_overrun_approvals (
                artifact_id TEXT PRIMARY KEY,
                approval_request_id TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
            )
            """,
            """
            CREATE TABLE provider_usage_overrun_approvals (
                artifact_id TEXT PRIMARY KEY,
                approval_request_id TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('pending', 'approved')),
                payload_json TEXT NOT NULL,
                FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
            )
            """,
            """
            CREATE TABLE provider_usage_overrun_approvals (
                artifact_id TEXT PRIMARY KEY,
                approval_request_id TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('pending', 'approved', 'revoked')),
                payload_json TEXT NOT NULL
            )
            """,
        )
        for ddl in variants:
            with self.subTest(ddl=ddl):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS provider_usage_overrun_approvals")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_provider_usage_overrun_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_extra_index_or_trigger_fails_closed(self):
        for ddl in (
            "CREATE INDEX provider_overrun_state_idx ON provider_usage_overrun_approvals(state)",
            "CREATE TRIGGER provider_overrun_guard BEFORE INSERT ON provider_usage_overrun_approvals BEGIN SELECT 1; END",
        ):
            with self.subTest(ddl=ddl):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS provider_usage_overrun_approvals")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self._create_legacy()
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_provider_usage_overrun_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_missing_parent_table_fails_before_table_creation(self):
        self.db.execute("DROP TABLE approval_requests")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_provider_usage_overrun_schema(self.db)
        self.assertEqual(self._history(), ())
        self.assertIsNone(self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='provider_usage_overrun_approvals'"
        ).fetchone())

    def test_repository_reopen_preserves_artifact_payload_and_state(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite3"
            repository = SQLiteRegistryRepository(path)
            repository.add_group(Group("G-1", "Group"))
            repository.add_company(Company("C-1", "G-1", "Company"))
            repository.add_business(Business("B-1", "G-1", "C-1", "Business"))
            repository.add_approval_request(ApprovalRequest(
                "APR-1", USAGE_OVERRUN_APPROVAL_ACTION, "business:B-1", "REQ", "PREP",
                ApprovalRequestStatus.DRAFT,
            ))
            artifact = self._artifact()
            repository.add_provider_usage_overrun_approval(artifact)
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                self.assertEqual(reopened.provider_usage_overrun_approvals["ART-1"], artifact)
                row = reopened.connection.execute(
                    "SELECT state, payload_json FROM provider_usage_overrun_approvals"
                ).fetchone()
                self.assertEqual(row["state"], artifact.state.value)
                self.assertEqual(row["payload_json"], _canonical_provider_usage_payload(artifact))
            finally:
                reopened.close()

    def test_apply_rejects_caller_transaction_without_invoking_preflight(self):
        called = []
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply(
                "group_foundation.provider_usage_overrun_approvals",
                _provider_usage_overrun_migrations(),
                preflight=lambda connection: called.append(True),
            )
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(called, [])
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_inside_caller_transaction_is_read_only_and_preserves_ownership(self):
        prepare_provider_usage_overrun_schema(self.db)
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        prepare_provider_usage_overrun_schema(self.db)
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
            prepare_provider_usage_overrun_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
