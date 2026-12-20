import unittest
from datetime import datetime, timezone

from group_foundation.models import Scope
from group_operating_systems.research.experimentation import ExperimentEnvironment, ExperimentOutcome
from group_operating_systems.research.innovation_validation import (
    CriterionDisposition, ProofOfConceptRecord, PrototypeCriterionResult, PrototypeEvaluation,
)


class InnovationValidationDomainTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GROUP-001", company_id="CO-001", business_id="BUS-001")
        self.completed = datetime(2026, 12, 22, 17, tzinfo=timezone.utc)

    def poc(self, **changes):
        values = dict(
            poc_id="POC-001", scope=self.scope, originating_experiment_id="EXP-001",
            originating_result_id="RES-001",
            feasibility_question="Can the bounded workflow be executed deterministically?",
            tested_scope="Synthetic workflow fixture only",
            environment=ExperimentEnvironment.SYNTHETIC, outcome=ExperimentOutcome.VALIDATED,
            feasibility_conclusion="The workflow completed in the synthetic fixture",
            limitations="No live data, external service or production environment",
            evidence_refs=("EVD-POC-001",), prepared_by="EMP-RESEARCHER",
            completed_at=self.completed,
        )
        values.update(changes)
        return ProofOfConceptRecord(**values)

    def criterion(self, **changes):
        values = dict(
            criterion_id="CRIT-001", expected="All required steps complete",
            observed="All steps completed in the fixture", disposition=CriterionDisposition.MET,
            evidence_refs=("EVD-CRIT-001",),
        )
        values.update(changes)
        return PrototypeCriterionResult(**values)

    def evaluation(self, **changes):
        values = dict(
            evaluation_id="PEV-001", prototype_id="PROTO-001", prototype_version="0.3.0-test",
            scope=self.scope, intended_user_or_need="Internal reviewer workflow",
            tested_scope="Synthetic fixture with two test personas",
            environment=ExperimentEnvironment.ISOLATED_NON_PRODUCTION,
            outcome=ExperimentOutcome.VALIDATED, criteria=(self.criterion(),),
            limitations="No production users or live customer data",
            evidence_refs=("EVD-EVAL-001",), prepared_by="EMP-RESEARCHER",
            evaluated_at=self.completed,
        )
        values.update(changes)
        return PrototypeEvaluation(**values)

    def test_poc_requires_exact_scope_lineage_and_evidence(self):
        for field, value in (
            ("scope", "BUS-001"), ("originating_result_id", ""), ("evidence_refs", ()),
            ("completed_at", datetime(2026, 12, 22, 17)),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.poc(**{field: value})

    def test_poc_is_non_production_and_non_commercial_proof(self):
        record = self.poc()
        self.assertTrue(record.validated_within_scope)
        self.assertFalse(record.production_readiness_proven)
        self.assertFalse(record.commercial_viability_proven)

    def test_poc_rejects_duplicate_or_mutable_evidence(self):
        with self.assertRaises(ValueError):
            self.poc(evidence_refs=("EVD-1", "EVD-1"))
        with self.assertRaises(ValueError):
            self.poc(evidence_refs=["EVD-1"])

    def test_poc_invalidation_requires_reason(self):
        with self.assertRaises(ValueError):
            self.poc(outcome=ExperimentOutcome.INVALIDATED)
        self.assertEqual(
            self.poc(outcome=ExperimentOutcome.INVALIDATED,
                     invalidation_reason="The test fixture was invalid").outcome,
            ExperimentOutcome.INVALIDATED,
        )

    def test_criterion_requires_bounded_evidence_and_identifier(self):
        with self.assertRaises(ValueError):
            self.criterion(evidence_refs=())
        with self.assertRaises(ValueError):
            self.criterion(expected="")
        self.assertEqual(self.criterion().disposition, CriterionDisposition.MET)

    def test_prototype_evaluation_requires_criteria_and_evidence(self):
        with self.assertRaises(ValueError):
            self.evaluation(criteria=())
        with self.assertRaises(ValueError):
            self.evaluation(evidence_refs=())
        with self.assertRaises(ValueError):
            self.evaluation(criteria=(self.criterion(), self.criterion()))

    def test_prototype_evaluation_requires_exact_scope_and_nonproduction_environment(self):
        with self.assertRaises(ValueError):
            self.evaluation(scope="BUS-001")
        with self.assertRaises(ValueError):
            self.evaluation(environment="production")

    def test_prototype_outcome_preserves_inconclusive_and_invalidated(self):
        inconclusive = self.evaluation(
            outcome=ExperimentOutcome.INCONCLUSIVE,
            criteria=(self.criterion(disposition=CriterionDisposition.INCONCLUSIVE),),
        )
        self.assertFalse(inconclusive.validated_within_scope)
        with self.assertRaises(ValueError):
            self.evaluation(outcome=ExperimentOutcome.INVALIDATED)
        invalidated = self.evaluation(
            outcome=ExperimentOutcome.INVALIDATED,
            invalidation_reason="Evaluation fixture was corrupted",
        )
        self.assertEqual(invalidated.outcome, ExperimentOutcome.INVALIDATED)

    def test_outcome_must_agree_with_criterion_observations(self):
        with self.assertRaises(ValueError):
            self.evaluation(criteria=(self.criterion(disposition=CriterionDisposition.NOT_MET),))
        failed = self.evaluation(
            outcome=ExperimentOutcome.FAILED,
            criteria=(self.criterion(disposition=CriterionDisposition.NOT_MET),),
        )
        self.assertEqual(failed.outcome, ExperimentOutcome.FAILED)
        with self.assertRaises(ValueError):
            self.evaluation(
                outcome=ExperimentOutcome.INCONCLUSIVE,
                criteria=(self.criterion(disposition=CriterionDisposition.MET),),
            )

    def test_prototype_evaluation_does_not_approve_product_or_prove_production_readiness(self):
        evaluation = self.evaluation()
        self.assertTrue(evaluation.validated_within_scope)
        self.assertFalse(evaluation.production_readiness_proven)
        self.assertFalse(evaluation.approved_product_or_service)

    def test_required_review_must_be_independent_and_timestamped(self):
        with self.assertRaises(ValueError):
            self.evaluation(independent_review_required=True)
        with self.assertRaises(ValueError):
            self.evaluation(reviewed_by="EMP-RESEARCHER", reviewed_at=self.completed)
        with self.assertRaises(ValueError):
            self.evaluation(reviewed_by="EMP-REVIEWER")
        reviewed = self.evaluation(
            independent_review_required=True, reviewed_by="EMP-REVIEWER",
            reviewed_at=self.completed,
        )
        self.assertEqual(reviewed.reviewed_by, "EMP-REVIEWER")


    def solution_criterion(self, **changes):
        from group_operating_systems.research.innovation_validation import SolutionValidationCriterionResult
        values = dict(
            criterion_id="SVC-001", validation_dimension="functional_fit",
            expected="The defined workflow completes", observed="Workflow completed in test fixture",
            disposition=CriterionDisposition.MET, evidence_refs=("EVD-SV-001",),
        )
        values.update(changes)
        return SolutionValidationCriterionResult(**values)

    def solution_validation(self, **changes):
        from group_operating_systems.research.innovation_validation import SolutionValidationRecord
        values = dict(
            validation_id="SV-001", solution_ref="SOLUTION-001", solution_version="0.8-test",
            scope=self.scope, validation_objective="Validate bounded functional suitability",
            intended_context="Internal controlled workflow", tested_scope="Synthetic fixture only",
            environment=ExperimentEnvironment.SYNTHETIC, outcome=ExperimentOutcome.VALIDATED,
            criteria=(self.solution_criterion(),), limitations="No live data or production use",
            evidence_refs=("EVD-SV-RESULT-001",), prepared_by="EMP-RESEARCHER",
            validated_at=self.completed,
        )
        values.update(changes)
        return SolutionValidationRecord(**values)

    def test_solution_validation_requires_scope_evidence_and_criteria(self):
        for field, value in (
            ("scope", "BUS-001"), ("evidence_refs", ()), ("criteria", ()),
            ("validated_at", datetime(2026, 12, 22, 17)),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.solution_validation(**{field: value})

    def test_solution_validation_outcome_must_match_criterion_observations(self):
        with self.assertRaises(ValueError):
            self.solution_validation(criteria=(
                self.solution_criterion(disposition=CriterionDisposition.NOT_MET),
            ))
        failed = self.solution_validation(
            outcome=ExperimentOutcome.FAILED,
            criteria=(self.solution_criterion(disposition=CriterionDisposition.NOT_MET),),
        )
        self.assertEqual(failed.outcome, ExperimentOutcome.FAILED)
        inconclusive = self.solution_validation(
            outcome=ExperimentOutcome.INCONCLUSIVE,
            criteria=(self.solution_criterion(disposition=CriterionDisposition.NOT_TESTED),),
        )
        self.assertFalse(inconclusive.validated_within_scope)

    def test_solution_validation_does_not_approve_adoption_or_production(self):
        record = self.solution_validation()
        self.assertTrue(record.validated_within_scope)
        self.assertFalse(record.production_readiness_proven)
        self.assertFalse(record.adoption_approved)

    def test_solution_validation_invalidation_and_independent_review(self):
        with self.assertRaises(ValueError):
            self.solution_validation(outcome=ExperimentOutcome.INVALIDATED)
        with self.assertRaises(ValueError):
            self.solution_validation(independent_review_required=True)
        reviewed = self.solution_validation(
            independent_review_required=True, reviewed_by="EMP-REVIEWER",
            reviewed_at=self.completed,
        )
        self.assertEqual(reviewed.reviewed_by, "EMP-REVIEWER")


if __name__ == "__main__":
    unittest.main()
