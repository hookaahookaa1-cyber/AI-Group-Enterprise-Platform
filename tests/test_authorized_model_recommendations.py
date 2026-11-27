import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from datetime import datetime, timezone
from decimal import Decimal

from ai_group_platform.model_catalog import ModelCandidate, SQLiteModelCandidateCatalog
from ai_group_platform.model_evaluation_store import SQLiteModelEvaluationReportStore
from ai_group_platform.authorized_model_recommendations import (
    AuthorizedModelRecommendationService, ModelRecommendationAccessDenied,
)
from tia.agents.model_evaluation import BenchmarkCase, EvaluationObservation, ModelEvaluationRunner
from tia.agents.model_routing import DataClassification


class Guard:
    def __init__(self, employee_id):
        self.employee_id = employee_id

    @contextmanager
    def bind(self, request):
        yield SimpleNamespace(principal=SimpleNamespace(employee_id=self.employee_id))


class AuthorizedModelRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.catalog = SQLiteModelCandidateCatalog(self.db)
        self.reports = SQLiteModelEvaluationReportStore(self.db)
        self.catalog.save(
            ModelCandidate(candidate_id="candidate-a", provider_id="provider-a",
                           model_id="model-a", tier="unknown"),
            actor_id="OWNER-EMPLOYEE", change_reason="candidate", expected_version=0,
        )
        case = BenchmarkCase(
            "case-1", "draft", DataClassification.PUBLIC, {"synthetic": True},
            "Draft", "dataset-v1",
        )
        report = ModelEvaluationRunner().run(
            [case],
            lambda _: EvaluationObservation(
                provider_id="provider-a", model_id="model-a",
                structured_output_valid=True, factual_accuracy=Decimal("0.99"),
                evidence_discipline=Decimal("0.99"), language_quality=Decimal("0.99"),
                latency_ms=10, input_tokens=1, output_tokens=1,
                estimated_cost=Decimal("0.001"),
            ),
        )
        self.reports.save(report, recorded_by="OWNER-EMPLOYEE")

    def tearDown(self):
        self.db.close()

    def test_owner_reads_recommendations_from_persisted_reports(self):
        service = AuthorizedModelRecommendationService(
            self.catalog, self.reports, Guard("OWNER-EMPLOYEE"),
            owner_employee_id="OWNER-EMPLOYEE",
        )
        result = service.get_recommendations(object(), dataset_version="dataset-v1")
        self.assertEqual(result.recommendation.candidate_id, "candidate-a")
        self.assertEqual(result.comparisons[0].evaluation_id, self.reports.list_reports()[0].evaluation_id)

    def test_non_owner_is_denied(self):
        service = AuthorizedModelRecommendationService(
            self.catalog, self.reports, Guard("STAFF-2"),
            owner_employee_id="OWNER-EMPLOYEE",
        )
        with self.assertRaises(ModelRecommendationAccessDenied):
            service.get_recommendations(object(), dataset_version="dataset-v1")

    def test_dataset_version_is_required(self):
        service = AuthorizedModelRecommendationService(
            self.catalog, self.reports, Guard("OWNER-EMPLOYEE"),
            owner_employee_id="OWNER-EMPLOYEE",
        )
        with self.assertRaises(ValueError):
            service.get_recommendations(object(), dataset_version=" ")

if __name__ == "__main__":
    unittest.main()
