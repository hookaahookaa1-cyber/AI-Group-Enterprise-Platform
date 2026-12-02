import sqlite3
import unittest
from decimal import Decimal

from tia.agents.model_evaluation import (
    BenchmarkCase, EvaluationObservation, ModelEvaluationRunner,
)
from tia.agents.model_routing import DataClassification
from ai_group_platform.model_evaluation_store import (
    EvaluationReportConflict, EvaluationReportNotFound,
    SQLiteModelEvaluationReportStore,
)


class ModelEvaluationReportStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteModelEvaluationReportStore(self.db)
        self.cases = (
            BenchmarkCase("case-1", "drafting", DataClassification.PUBLIC,
                          {"text": "synthetic"}, "Draft", "dataset-v1"),
            BenchmarkCase("case-2", "drafting", DataClassification.PUBLIC,
                          {"text": "synthetic"}, "Draft", "dataset-v1"),
        )
        self.report = ModelEvaluationRunner().run(
            self.cases,
            lambda case: EvaluationObservation(
                provider_id="test-provider", model_id="test-model",
                structured_output_valid=True, factual_accuracy=Decimal("0.99"),
                evidence_discipline=Decimal("0.98"), language_quality=Decimal("0.95"),
                latency_ms=120, input_tokens=20, output_tokens=30,
                estimated_cost=Decimal("0.001"),
            ),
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
                SQLiteModelEvaluationReportStore(connection)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            self.assertEqual(
                "preserve-me",
                connection.execute(
                    "SELECT value FROM constructor_guard_sentinel"
                ).fetchone()[0],
            )
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='ai_model_evaluation_reports'"
            ).fetchone())
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index' "
                "AND name='idx_model_evaluation_candidate_time'"
            ).fetchone())

            connection.rollback()
            self.assertIsNone(connection.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone())
        finally:
            connection.close()

    def test_save_rejects_active_caller_transaction_without_committing_it(self):
        self.db.execute(
            "CREATE TABLE save_guard_sentinel (value TEXT PRIMARY KEY)"
        )
        self.db.commit()
        self.db.execute("BEGIN")
        self.db.execute(
            "INSERT INTO save_guard_sentinel (value) VALUES (?)",
            ("preserve-me",),
        )

        with self.assertRaisesRegex(RuntimeError, "idle connection"):
            self.store.save(self.report, recorded_by="OWNER-1")

        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            "preserve-me",
            self.db.execute(
                "SELECT value FROM save_guard_sentinel"
            ).fetchone()["value"],
        )
        self.assertEqual(
            0,
            self.db.execute(
                "SELECT COUNT(*) FROM ai_model_evaluation_reports"
            ).fetchone()[0],
        )
        self.db.rollback()
        self.assertIsNone(self.db.execute(
            "SELECT value FROM save_guard_sentinel"
        ).fetchone())

    def test_report_round_trips_without_precision_loss(self):
        saved = self.store.save(self.report, recorded_by="OWNER-1")
        self.assertEqual(saved.evaluation_id, self.report.evaluation_id)
        self.assertEqual(saved.total_estimated_cost, Decimal("0.002"))
        self.assertEqual(saved.results[0].observation.factual_accuracy, Decimal("0.99"))
        self.assertEqual(len(self.store.list_reports(provider_id="test-provider")), 1)

    def test_report_history_is_append_only_and_duplicate_ids_conflict(self):
        self.store.save(self.report, recorded_by="OWNER-1")
        with self.assertRaises(EvaluationReportConflict):
            self.store.save(self.report, recorded_by="OWNER-1")
        self.assertEqual(len(self.store.list_reports()), 1)

    def test_unknown_report_returns_not_found(self):
        with self.assertRaises(EvaluationReportNotFound):
            self.store.get("missing-report")


if __name__ == "__main__":
    unittest.main()
