import sqlite3
import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from ai_group_platform.model_catalog import ModelCandidate, SQLiteModelCandidateCatalog
from ai_group_platform.model_recommendations import (
    RecommendationPolicy, recommend_models,
)
from tia.agents.model_evaluation import (
    BenchmarkCase, EvaluationObservation, ModelEvaluationRunner,
)
from tia.agents.model_routing import DataClassification


class ModelRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.catalog = SQLiteModelCandidateCatalog(self.db)
        self.snapshots = []
        for provider, model, candidate in (
            ("provider-a", "model-a", "candidate-a"),
            ("provider-b", "model-b", "candidate-b"),
            ("provider-c", "model-c", "candidate-c"),
        ):
            self.snapshots.append(self.catalog.save(
                ModelCandidate(
                    candidate_id=candidate, provider_id=provider,
                    model_id=model, tier="unknown",
                ),
                actor_id="OWNER-1", change_reason="test candidate",
                expected_version=0,
            ))

    def tearDown(self):
        self.db.close()

    @staticmethod
    def report(provider, model, *, version="dataset-v1", factual="0.98",
               evidence="0.99", language="0.95", latency=100,
               cost="0.02", cases=6):
        benchmark = [
            BenchmarkCase(
                f"{provider}-{index}", "test.workload",
                DataClassification.PUBLIC, {"synthetic": True},
                "Output", version,
            )
            for index in range(cases)
        ]
        return ModelEvaluationRunner().run(
            benchmark,
            lambda _: EvaluationObservation(
                provider_id=provider, model_id=model,
                structured_output_valid=True,
                factual_accuracy=Decimal(factual),
                evidence_discipline=Decimal(evidence),
                language_quality=Decimal(language),
                latency_ms=latency, input_tokens=10, output_tokens=10,
                estimated_cost=Decimal(cost),
            ),
        )

    def test_only_exact_dataset_version_is_compared(self):
        reports = [
            self.report("provider-a", "model-a", version="dataset-v1"),
            self.report("provider-b", "model-b", version="dataset-v2"),
        ]
        result = recommend_models(self.snapshots, reports, dataset_version="dataset-v1")
        self.assertEqual(len(result.comparisons), 1)
        self.assertEqual(result.recommendation.provider_id, "provider-a")

    def test_latest_report_per_candidate_is_used(self):
        older = self.report("provider-a", "model-a", factual="0.91")
        newer = self.report("provider-a", "model-a", factual="0.99")
        object.__setattr__(newer, "completed_at", older.completed_at + timedelta(seconds=1))
        result = recommend_models(self.snapshots, [older, newer], dataset_version="dataset-v1")
        self.assertEqual(result.comparisons[0].evaluation_id, newer.evaluation_id)

    def test_quality_gate_can_produce_no_recommendation(self):
        report = self.report(
            "provider-a", "model-a", factual="0.50",
            evidence="0.99", language="0.99",
        )
        result = recommend_models(self.snapshots, [report], dataset_version="dataset-v1")
        self.assertIsNone(result.recommendation)
        self.assertIn("below_minimum_factual_accuracy", result.comparisons[0].reasons)

    def test_cost_and_latency_affect_advisory_ranking(self):
        reports = [
            self.report("provider-a", "model-a", latency=100, cost="0.01"),
            self.report("provider-b", "model-b", latency=500, cost="0.04"),
        ]
        result = recommend_models(self.snapshots, reports, dataset_version="dataset-v1")
        self.assertEqual(result.recommendation.provider_id, "provider-a")
        self.assertIn("advisory_only_no_route_or_provider_activation", result.limitations)

    def test_invalid_weight_sum_is_rejected(self):
        with self.assertRaises(ValueError):
            RecommendationPolicy(
                quality_weight=Decimal("0.5"),
                latency_weight=Decimal("0.2"),
                cost_weight=Decimal("0.2"),
            )

    def test_retired_candidates_are_not_recommended(self):
        retired = self.catalog.save(
            ModelCandidate(
                candidate_id="candidate-a", provider_id="provider-a",
                model_id="model-a", tier="unknown", status="retired",
            ),
            actor_id="OWNER-1", change_reason="retire", expected_version=1,
        )
        snapshots = [retired, *self.snapshots[1:]]
        report = self.report("provider-a", "model-a")
        result = recommend_models(snapshots, [report], dataset_version="dataset-v1")
        self.assertEqual(result.comparisons, ())


if __name__ == "__main__":
    unittest.main()
