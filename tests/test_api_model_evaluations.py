import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from decimal import Decimal

from tia.agents.model_evaluation import (
    BenchmarkCase, EvaluationObservation, ModelEvaluationRunner,
)
from tia.agents.model_routing import DataClassification
from ai_group_platform.model_evaluation_store import SQLiteModelEvaluationReportStore
from ai_group_platform.authorized_evaluation_reports import (
    AuthorizedEvaluationReportService, EvaluationReportAccessDenied,
)
from ai_group_api.app import create_app


class FakeGuard:
    def __init__(self, actor):
        self.actor = actor

    @contextmanager
    def bind(self, request):
        yield SimpleNamespace(principal=SimpleNamespace(employee_id=self.actor))


class EvaluationReportApiTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteModelEvaluationReportStore(self.db)
        case = BenchmarkCase("case-1", "draft", DataClassification.PUBLIC,
                             {"synthetic": True}, "Draft", "v1")
        report = ModelEvaluationRunner().run(
            [case],
            lambda _: EvaluationObservation(
                provider_id="provider", model_id="model",
                structured_output_valid=True, factual_accuracy=Decimal("0.99"),
                evidence_discipline=Decimal("0.99"), language_quality=Decimal("0.99"),
                latency_ms=10, input_tokens=1, output_tokens=1,
                estimated_cost=Decimal("0"),
            ),
        )
        self.store.save(report, recorded_by="OWNER-1")

    def tearDown(self):
        self.db.close()

    def test_only_owner_can_read_archived_evaluations(self):
        service = AuthorizedEvaluationReportService(
            self.store, FakeGuard("OWNER-1"), owner_id="OWNER-1",
        )
        self.assertEqual(len(service.list_reports(object())), 1)
        denied = AuthorizedEvaluationReportService(
            self.store, FakeGuard("STAFF-2"), owner_id="OWNER-1",
        )
        with self.assertRaises(EvaluationReportAccessDenied):
            denied.list_reports(object())

    def test_api_route_is_opt_in(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn("/api/v1/ai/model-evaluations", paths)

    def test_api_route_requires_explicit_owner_service_and_foundation(self):
        app = create_app(evaluation_report_service=object(), foundation_application=object())
        routes = [route for route in app.routes if getattr(route, "path", "") == "/api/v1/ai/model-evaluations"]
        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0].methods, {"GET"})


if __name__ == "__main__":
    unittest.main()
