import unittest
from decimal import Decimal

from tia.agents.model_evaluation import (
    BenchmarkCase, DEFAULT_SYNTHETIC_BENCHMARK, EvaluationObservation,
    EvaluationThresholds, ModelEvaluationError, ModelEvaluationRunner,
)
from tia.agents.model_routing import DataClassification


class ModelEvaluationRunnerTests(unittest.TestCase):
    def observation(self, **changes):
        values = dict(
            provider_id="google", model_id="gemini-flash-lite",
            structured_output_valid=True, factual_accuracy=Decimal("0.95"),
            evidence_discipline=Decimal("0.98"), language_quality=Decimal("0.90"),
            latency_ms=900, input_tokens=500, output_tokens=100,
            estimated_cost=Decimal("0.001"),
        )
        values.update(changes)
        return EvaluationObservation(**values)

    def test_default_benchmark_is_synthetic_and_covers_distinct_workloads(self):
        self.assertEqual(len(DEFAULT_SYNTHETIC_BENCHMARK), 4)
        self.assertTrue(all(case.synthetic for case in DEFAULT_SYNTHETIC_BENCHMARK))
        self.assertEqual(len({case.workload_id for case in DEFAULT_SYNTHETIC_BENCHMARK}), 4)

    def test_runner_scores_candidate_and_reports_quality_latency_and_cost(self):
        runner = ModelEvaluationRunner()
        report = runner.run(DEFAULT_SYNTHETIC_BENCHMARK, lambda case: self.observation())
        self.assertEqual(report.provider_id, "google")
        self.assertEqual(report.model_id, "gemini-flash-lite")
        self.assertEqual(report.dataset_version, "tia-synthetic-v1")
        self.assertEqual(report.pass_rate, 1.0)
        self.assertEqual(report.p95_latency_ms, 900)
        self.assertEqual(report.total_estimated_cost, Decimal("0.004"))

    def test_failed_checks_are_explicit_and_prevent_acceptance(self):
        runner = ModelEvaluationRunner()
        report = runner.run(
            DEFAULT_SYNTHETIC_BENCHMARK,
            lambda case: self.observation(
                structured_output_valid=False,
                factual_accuracy=Decimal("0.60"),
                evidence_discipline=Decimal("0.50"),
                language_quality=Decimal("0.70"),
                latency_ms=9000,
                estimated_cost=Decimal("0.10"),
            ),
        )
        self.assertEqual(report.pass_rate, 0.0)
        self.assertEqual(
            set(report.results[0].failed_checks),
            {"structured_output", "factual_accuracy", "evidence_discipline", "language_quality", "latency", "cost"},
        )

    def test_mixed_models_and_duplicate_case_ids_are_rejected(self):
        runner = ModelEvaluationRunner()
        calls = iter((self.observation(), self.observation(model_id="other")))
        with self.assertRaises(ModelEvaluationError):
            runner.run(DEFAULT_SYNTHETIC_BENCHMARK, lambda case: next(calls))
        duplicate = (DEFAULT_SYNTHETIC_BENCHMARK[0], DEFAULT_SYNTHETIC_BENCHMARK[0])
        with self.assertRaises(ValueError):
            runner.run(duplicate, lambda case: self.observation())

    def test_non_synthetic_case_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "synthetic"):
            BenchmarkCase(
                "real", "workload", DataClassification.PUBLIC, {"x": "y"},
                "Contract", "v1", synthetic=False,
            )

    def test_invalid_metric_ranges_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            self.observation(factual_accuracy=Decimal("1.1"))


if __name__ == "__main__":
    unittest.main()
