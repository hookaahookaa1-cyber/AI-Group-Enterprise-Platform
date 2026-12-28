import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.research.experimentation import ExperimentEnvironment, ExperimentDesignStatus
from group_operating_systems.research.benchmarking import (
    BenchmarkDataClassification, BenchmarkDatasetSnapshot, BenchmarkDefinition,
    BenchmarkMetricObservation, BenchmarkRunRecord, BenchmarkSubjectType,
)


class BenchmarkDomainReferenceTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GROUP-001", company_id="CO-001", business_id="BUS-001")
        self.started = datetime(2026, 12, 20, 9, tzinfo=timezone.utc)
        self.completed = datetime(2026, 12, 20, 10, tzinfo=timezone.utc)

    def dataset(self, **changes):
        values = dict(
            dataset_ref="DATASET-001", dataset_version="v3",
            content_sha256="a" * 64,
            classification=BenchmarkDataClassification.SYNTHETIC,
            task_representativeness="Represents the defined internal task family",
            governance_ref="AD036-DATASET-REVIEW-001",
        )
        values.update(changes)
        return BenchmarkDatasetSnapshot(**values)

    def definition(self, **changes):
        values = dict(
            benchmark_id="BENCH-001", version=2, scope=self.scope,
            title="Structured response benchmark",
            objective="Measure evidence discipline and structured-output validity",
            task_domain="Internal research assistant tasks",
            method="Run pinned cases using the declared evaluator",
            dataset_snapshots=(self.dataset(),),
            metric_ids=("evidence_discipline", "structured_validity"),
            acceptance_criteria=("All observations are retained with evidence",),
            evaluator_version="EVAL-4",
            environment=ExperimentEnvironment.SYNTHETIC,
            status=ExperimentDesignStatus.PENDING_APPROVAL,
            accountable_owner_id="EMP-OWNER", prepared_by="EMP-RESEARCHER",
            created_at=self.started,
        )
        values.update(changes)
        return BenchmarkDefinition(**values)

    def observation(self, **changes):
        values = dict(
            metric_id="evidence_discipline", value=Decimal("0.92"),
            unit="ratio", sample_size=25, evidence_refs=("EVD-METRIC-001",),
        )
        values.update(changes)
        return BenchmarkMetricObservation(**values)

    def make_run(self, **changes):
        values = dict(
            run_id="BRUN-001", benchmark_id="BENCH-001", benchmark_version=2,
            scope=self.scope, subject_type=BenchmarkSubjectType.WORKFLOW,
            subject_ref="WORKFLOW-001", subject_version="1.4.0",
            dataset_snapshot_refs=("DATASET-001@v3#sha256:" + "a" * 64,),
            metric_ids=("evidence_discipline",),
            method_snapshot_ref="METHOD-SNAPSHOT-001",
            environment_fingerprint="PY312-LINUX-X86_64-LOCK-001",
            execution_authorization_ref="AD016-APPROVAL-001",
            metric_observations=(self.observation(),),
            started_at=self.started, completed_at=self.completed,
            evidence_refs=("EVD-BENCH-RUN-001",), executed_by="EMP-EXECUTOR",
        )
        values.update(changes)
        return BenchmarkRunRecord(**values)

    def test_dataset_snapshot_is_versioned_governed_and_nonproduction(self):
        record = self.dataset()
        self.assertEqual(record.classification, BenchmarkDataClassification.SYNTHETIC)
        with self.assertRaises(FrozenInstanceError):
            record.dataset_version = "v4"
        with self.assertRaises(ValueError):
            self.dataset(content_sha256="not-a-digest")
        with self.assertRaises(ValueError):
            self.dataset(governance_ref="")

    def test_definition_requires_scope_datasets_metrics_and_criteria(self):
        with self.assertRaises(ValueError):
            self.definition(scope="BUS-001")
        with self.assertRaises(ValueError):
            self.definition(dataset_snapshots=())
        with self.assertRaises(ValueError):
            self.definition(metric_ids=())
        with self.assertRaises(ValueError):
            self.definition(metric_ids=("same", "same"))
        with self.assertRaises(ValueError):
            self.definition(acceptance_criteria=())
        with self.assertRaises(ValueError):
            self.definition(environment="production")

    def test_definition_is_immutable_and_pending_is_not_execution_approval(self):
        definition = self.definition()
        self.assertEqual(definition.status, ExperimentDesignStatus.PENDING_APPROVAL)
        with self.assertRaises(FrozenInstanceError):
            definition.title = "changed"

    def test_metric_observation_requires_finite_value_sample_and_evidence(self):
        with self.assertRaises(ValueError):
            self.observation(value="NaN")
        with self.assertRaises(ValueError):
            self.observation(sample_size=0)
        with self.assertRaises(ValueError):
            self.observation(evidence_refs=())

    def test_run_requires_authorization_reference_and_reproducibility_metadata(self):
        record = self.make_run()
        self.assertEqual(record.subject_type, BenchmarkSubjectType.WORKFLOW)
        self.assertFalse(record.authorization_verified)
        with self.assertRaises(ValueError):
            self.make_run(execution_authorization_ref="")
        with self.assertRaises(ValueError):
            self.make_run(dataset_snapshot_refs=())
        with self.assertRaises(ValueError):
            self.make_run(method_snapshot_ref="")
        with self.assertRaises(ValueError):
            self.make_run(environment_fingerprint="")

    def test_run_rejects_scope_time_duplicate_metric_and_mutable_evidence(self):
        with self.assertRaises(ValueError):
            self.make_run(scope="BUS-001")
        with self.assertRaises(ValueError):
            self.make_run(completed_at=self.started.replace(hour=8))
        with self.assertRaises(ValueError):
            self.make_run(metric_observations=(self.observation(), self.observation()))
        with self.assertRaises(ValueError):
            self.make_run(metric_ids=("evidence_discipline", "structured_validity"))
        with self.assertRaises(ValueError):
            self.make_run(evidence_refs=["EVD-1"])

    def test_legacy_independent_review_flag_is_non_blocking_and_assessment_is_timestamped(self):
        legacy = self.make_run(independent_review_required=True)
        self.assertTrue(legacy.independent_review_required)
        assessed = self.make_run(
            independent_review_required=True, reviewed_by="EMP-EXECUTOR",
            reviewed_at=self.completed,
        )
        self.assertEqual(assessed.reviewed_by, "EMP-EXECUTOR")
        with self.assertRaises(ValueError):
            self.make_run(reviewed_by="EMP-REVIEWER")


if __name__ == "__main__":
    unittest.main()
