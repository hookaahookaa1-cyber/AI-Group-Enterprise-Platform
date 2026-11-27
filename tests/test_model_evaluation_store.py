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
