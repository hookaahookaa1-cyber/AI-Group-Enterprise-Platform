import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

from group_foundation.models import Scope
from group_operating_systems.research.experimentation import (
    ExperimentDesign,
    ExperimentDesignStatus,
    ExperimentEnvironment,
    ExperimentOutcome,
    ExperimentResult,
)


class ExperimentDomainReferenceTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GROUP-001", company_id="CO-001", business_id="BUS-001")
        self.starts = datetime(2026, 12, 20, 9, tzinfo=timezone.utc)
        self.ends = datetime(2026, 12, 22, 17, tzinfo=timezone.utc)

    def design(self, **changes):
        values = dict(
            experiment_id="EXP-001",
            scope=self.scope,
            title="Synthetic workflow hypothesis",
            objective="Determine whether the bounded workflow reduces rework",
            hypothesis="The proposed sequence reduces rework in the test cohort",
            tested_scope="Synthetic tasks in an isolated test fixture only",
            baseline="Baseline cohort has 12 recorded rework events",
            method="Run the same deterministic fixture against both sequences",
            success_criteria=("Rework decreases by at least 20 percent",),
            failure_criteria=("Rework does not decrease",),
            starts_at=self.starts,
            ends_at=self.ends,
            accountable_owner_id="EMP-OWNER",
            prepared_by="EMP-RESEARCHER",
            baseline_evidence_refs=("EVD-BASELINE-001",),
        )
        values.update(changes)
        return ExperimentDesign(**values)

    def result(self, **changes):
        values = dict(
            result_id="RES-001",
            experiment_id="EXP-001",
            experiment_version=1,
            scope=self.scope,
            outcome=ExperimentOutcome.VALIDATED,
            tested_scope="Synthetic tasks in an isolated test fixture only",
            conditions="Fixed fixture and deterministic inputs",
            observed_results="Rework decreased by 25 percent in this fixture",
            limitations="No production workload or live user data was used",
            evidence_refs=("EVD-RESULT-001",),
            prepared_by="EMP-RESEARCHER",
            completed_at=datetime(2026, 12, 22, 17, tzinfo=timezone.utc),
        )
        values.update(changes)
        return ExperimentResult(**values)

    def test_design_requires_hypothesis_baseline_method_and_criteria(self):
        for field, value in (
            ("hypothesis", ""),
            ("baseline", ""),
            ("method", ""),
            ("success_criteria", ()),
            ("failure_criteria", ()),
            ("baseline_evidence_refs", ()),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.design(**{field: value})

    def test_design_is_immutable_and_versioned(self):
        design = self.design(status=ExperimentDesignStatus.PENDING_APPROVAL, version=2)
        self.assertEqual(design.version, 2)
        self.assertEqual(design.status, ExperimentDesignStatus.PENDING_APPROVAL)
        with self.assertRaises(FrozenInstanceError):
            design.title = "changed"

    def test_design_rejects_invalid_scope_window_and_non_utc_time(self):
        with self.assertRaises(ValueError):
            self.design(scope="BUS-001")
        with self.assertRaises(ValueError):
            self.design(ends_at=self.starts)
        with self.assertRaises(ValueError):
            self.design(starts_at=datetime(2026, 12, 20, 9))

    def test_design_rejects_duplicate_evidence_and_criteria(self):
        with self.assertRaises(ValueError):
            self.design(baseline_evidence_refs=("EVD-1", "EVD-1"))
        with self.assertRaises(ValueError):
            self.design(success_criteria=("same", "same"))

    def test_design_defaults_to_synthetic_and_never_models_execution_approval(self):
        design = self.design()
        self.assertEqual(design.environment, ExperimentEnvironment.SYNTHETIC)
        self.assertEqual(set(ExperimentDesignStatus), {
            ExperimentDesignStatus.DRAFT,
            ExperimentDesignStatus.PENDING_APPROVAL,
        })

    def test_result_preserves_all_four_outcomes(self):
        for outcome in ExperimentOutcome:
            with self.subTest(outcome=outcome):
                extra = {"invalidation_reason": "Baseline evidence was later invalidated"} if (
                    outcome == ExperimentOutcome.INVALIDATED
                ) else {}
                result = self.result(outcome=outcome, **extra)
                self.assertEqual(result.outcome, outcome)

    def test_validated_means_within_scope_not_production_readiness(self):
        result = self.result()
        self.assertTrue(result.validated_within_scope)
        self.assertFalse(result.production_readiness_proven)
        failed = self.result(outcome=ExperimentOutcome.FAILED)
        self.assertFalse(failed.validated_within_scope)

    def test_result_requires_evidence_and_positive_design_version(self):
        with self.assertRaises(ValueError):
            self.result(evidence_refs=())
        with self.assertRaises(ValueError):
            self.result(experiment_version=0)

    def test_invalidated_result_requires_reason_and_other_results_reject_it(self):
        with self.assertRaises(ValueError):
            self.result(outcome=ExperimentOutcome.INVALIDATED)
        with self.assertRaises(ValueError):
            self.result(invalidation_reason="not invalidated")

    def test_required_review_must_be_independent_and_timestamped(self):
        with self.assertRaises(ValueError):
            self.result(independent_review_required=True)
        with self.assertRaises(ValueError):
            self.result(reviewed_by="EMP-RESEARCHER",
                        reviewed_at=datetime(2026, 12, 23, 9, tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            self.result(reviewed_by="EMP-REVIEWER")
        reviewed = self.result(
            independent_review_required=True,
            reviewed_by="EMP-REVIEWER",
            reviewed_at=datetime(2026, 12, 23, 9, tzinfo=timezone.utc),
        )
        self.assertEqual(reviewed.reviewed_by, "EMP-REVIEWER")

    def test_result_rejects_naive_timestamp_and_mutable_reference_list(self):
        with self.assertRaises(ValueError):
            self.result(completed_at=datetime(2026, 12, 22, 17))
        with self.assertRaises(ValueError):
            self.result(evidence_refs=["EVD-RESULT-001"])


if __name__ == "__main__":
    unittest.main()
