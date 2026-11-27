import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from datetime import datetime, timezone
from decimal import Decimal

import asyncio

from ai_group_api.app import create_app
from ai_group_platform.model_catalog import ModelCandidate, SQLiteModelCandidateCatalog
from ai_group_platform.model_evaluation_store import SQLiteModelEvaluationReportStore
from ai_group_platform.authorized_model_recommendations import AuthorizedModelRecommendationService
from tia.agents.model_evaluation import BenchmarkCase, EvaluationObservation, ModelEvaluationRunner
from tia.agents.model_routing import DataClassification


class RequestGuard:
    def __init__(self, employee_id):
        self.employee_id = employee_id

    @contextmanager
    def bind(self, request):
        yield SimpleNamespace(principal=SimpleNamespace(employee_id=self.employee_id))


class RecommendationApiTests(unittest.TestCase):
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
        self.foundation = object()

    def tearDown(self):
        self.db.close()

    def _route(self, actor="OWNER-EMPLOYEE"):
        service = AuthorizedModelRecommendationService(
            self.catalog, self.reports, RequestGuard(actor),
            owner_employee_id="OWNER-EMPLOYEE",
        )
        app = create_app(
            foundation_application=self.foundation,
            model_recommendation_service=service,
        )
        return next(route for route in app.routes
                    if getattr(route, "path", "") == "/api/v1/ai/model-recommendations")

    def test_route_is_opt_in(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn("/api/v1/ai/model-recommendations", paths)

    def test_owner_receives_persisted_recommendation(self):
        route = self._route()
        request = SimpleNamespace()
        result = asyncio.run(route.endpoint(request, "dataset-v1", object()))
        self.assertEqual(result["recommendation"]["candidate_id"], "candidate-a")

    def test_non_owner_is_denied(self):
        route = self._route("STAFF-2")
        with self.assertRaises(Exception) as caught:
            asyncio.run(route.endpoint(SimpleNamespace(), "dataset-v1", object()))
        from fastapi import HTTPException
        self.assertIsInstance(caught.exception, HTTPException)
        self.assertEqual(caught.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
