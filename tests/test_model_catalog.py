import sqlite3
import unittest
from datetime import datetime, timezone
from decimal import Decimal

from ai_group_platform.model_catalog import (
    ModelCandidate, ModelCatalogConflict, ModelCatalogNotFound, ModelSource,
    SQLiteModelCandidateCatalog,
)


class ModelCandidateCatalogTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.catalog = SQLiteModelCandidateCatalog(self.db)
        self.candidate = ModelCandidate(
            candidate_id="google-flash-lite", provider_id="google",
            model_id="exact-model-id", tier="free",
            context_window_tokens=None,
            input_price_per_million=None, output_price_per_million=None,
            capabilities=("text", "structured-output"),
            privacy_notes=None,
            sources=(ModelSource("https://example.com/model", "Official model page",
                                 datetime.now(timezone.utc)),),
        )

    def tearDown(self):
        self.db.close()

    def test_constructor_rejects_active_caller_transaction_without_mutation(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute(
                "CREATE TABLE constructor_guard_sentinel (value TEXT PRIMARY KEY)"
            )
            connection.commit()
            original_row_factory = connection.row_factory
            connection.execute("BEGIN")
            connection.execute(
                "INSERT INTO constructor_guard_sentinel (value) VALUES (?)",
                ("preserve-me",),
            )

            with self.assertRaisesRegex(RuntimeError, "idle connection"):
                SQLiteModelCandidateCatalog(connection)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            self.assertEqual(
                "preserve-me",
                connection.execute(
                    "SELECT value FROM constructor_guard_sentinel"
                ).fetchone()[0],
            )
            for table in (
                "ai_model_candidate_versions",
                "ai_model_candidate_heads",
                "ai_model_candidate_audit",
            ):
                self.assertIsNone(connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone())

            connection.rollback()
            self.assertIsNone(connection.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone())
        finally:
            connection.close()

    def test_unknown_metadata_remains_unknown_and_round_trips(self):
        saved = self.catalog.save(
            self.candidate, actor_id="OWNER-1", change_reason="initial research",
            expected_version=0,
        )
        self.assertEqual(saved.version, 1)
        self.assertIsNone(saved.candidate.context_window_tokens)
        self.assertIsNone(saved.candidate.input_price_per_million)
        self.assertIsNone(saved.candidate.privacy_notes)
        self.assertEqual(saved.candidate.sources[0].label, "Official model page")

    def test_candidate_status_is_not_activation_or_route_selection(self):
        saved = self.catalog.save(
            self.candidate, actor_id="OWNER-1", change_reason="catalog only",
            expected_version=0,
        )
        self.assertEqual(saved.candidate.status, "candidate")
        self.assertEqual(self.catalog.list_current(status="candidate")[0].version, 1)

    def test_revisions_are_immutable_and_stale_writes_conflict(self):
        first = self.catalog.save(
            self.candidate, actor_id="OWNER-1", change_reason="initial",
            expected_version=0,
        )
        updated = ModelCandidate(
            candidate_id=self.candidate.candidate_id, provider_id="google",
            model_id="exact-model-id", tier="free", status="approved",
            context_window_tokens=100000, input_price_per_million=Decimal("0"),
            output_price_per_million=Decimal("0"),
        )
        second = self.catalog.save(
            updated, actor_id="OWNER-1", change_reason="verified metadata",
            expected_version=1,
        )
        self.assertEqual(second.version, 2)
        self.assertEqual(self.catalog.get_version(first.candidate.candidate_id, 1).candidate.context_window_tokens, None)
        with self.assertRaises(ModelCatalogConflict):
            self.catalog.save(updated, actor_id="OWNER-1", change_reason="stale", expected_version=1)

    def test_missing_candidate_and_invalid_source_are_rejected(self):
        with self.assertRaises(ModelCatalogNotFound):
            self.catalog.get_current("missing")
        with self.assertRaises(ValueError):
            ModelSource("http://insecure.example", "bad", datetime.now(timezone.utc))

    def test_audit_records_each_revision(self):
        self.catalog.save(self.candidate, actor_id="OWNER-1", change_reason="first", expected_version=0)
        self.catalog.save(self.candidate, actor_id="OWNER-1", change_reason="second", expected_version=1)
        self.assertEqual([row["version"] for row in self.catalog.list_audit(self.candidate.candidate_id)], [2, 1])


if __name__ == "__main__":
    unittest.main()
