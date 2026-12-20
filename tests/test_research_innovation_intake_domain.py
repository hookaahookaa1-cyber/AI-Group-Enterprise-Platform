import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.research.innovation_intake import (
    BaselineAvailability, InnovationAssessmentRecord, InnovationBenefitMeasurementPlan,
    InnovationCriterionAssessment, InnovationIntakeRecord, InnovationIntakeSource,
    InnovationIntakeStatus, InnovationStage, InnovationStageGateEvidence, StageGateEvidenceReadiness,
    InnovationScoringCriterion, MODEL_A_WEIGHTS, MODEL_A_PRIORITY_THRESHOLD,
    CriticalRiskStatus, InnovationPriorityDisposition, determine_innovation_priority,
)


class InnovationIntakeDomainTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GROUP-001", company_id="CO-001", business_id="BUS-001")
        self.now = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)

    def intake(self, **changes):
        values = dict(
            intake_id="INNO-001", scope=self.scope,
            title="Reduce internal quote preparation effort",
            problem_or_need="Current preparation requires repeated manual reconciliation",
            proposed_change="Test a structured evidence-first workflow",
            innovation_domain="process", intended_beneficiary="TIA operations",
            source_type=InnovationIntakeSource.DEPARTMENT, source_ref="D01-REQUEST-001",
            submitted_by="EMP-SUBMITTER", submitted_at=self.now,
            evidence_refs=("EVD-NEED-001",),
        )
        values.update(changes)
        return InnovationIntakeRecord(**values)

    def criterion(self, **changes):
        values = dict(
            criterion_ref="AD019-CRITERION-STRATEGIC-FIT",
            score=Decimal("3.5"), rationale="Evidence indicates alignment with the stated objective",
            evidence_refs=("EVD-ASSESS-001",),
        )
        values.update(changes)
        return InnovationCriterionAssessment(**values)

    def assessment(self, **changes):
        values = dict(
            assessment_id="ASSESS-001", intake_id="INNO-001", scope=self.scope,
            rubric_ref="AD019-RUBRIC-001", rubric_version="v2",
            rubric_approval_ref="AD017-POLICY-DECISION-001",
            criteria=(self.criterion(),), assessed_by="EMP-ASSESSOR", assessed_at=self.now,
        )
        values.update(changes)
        return InnovationAssessmentRecord(**values)

    def gate(self, **changes):
        values = dict(
            review_id="GATE-001", intake_id="INNO-001", scope=self.scope,
            stage=InnovationStage.RESEARCH,
            required_evidence_refs=("EVD-NEED-001", "EVD-MARKET-001"),
            supplied_evidence_refs=("EVD-NEED-001",),
            unresolved_questions=("Market evidence is still required",),
            risk_refs=("AD016-RISK-001",), finance_refs=("AD029-COST-UNKNOWN-001",),
            legal_ip_refs=("AD030-REVIEW-PENDING-001",),
            prepared_by="EMP-RESEARCHER", prepared_at=self.now,
        )
        values.update(changes)
        return InnovationStageGateEvidence(**values)

    def benefit_plan(self, **changes):
        values = dict(
            plan_id="BENEFIT-PLAN-001", intake_id="INNO-001", scope=self.scope,
            metric_ref="AD041-METRIC-001", metric_definition_version="v1",
            baseline_availability=BaselineAvailability.NOT_AVAILABLE,
            measurement_method="Compare approved post-adoption observations against a governed baseline",
            measurement_starts_at=self.now,
            measurement_ends_at=self.now.replace(day=27),
            accountable_owner_ref="BUSINESS-OWNER-001", prepared_by="EMP-ANALYST",
            prepared_at=self.now, finance_cost_refs=("AD029-COST-REF-001",),
        )
        values.update(changes)
        return InnovationBenefitMeasurementPlan(**values)

    def test_intake_is_distinct_scoped_and_immutable(self):
        record = self.intake()
        self.assertEqual(record.status, InnovationIntakeStatus.SUBMITTED)
        with self.assertRaises(FrozenInstanceError):
            record.title = "changed"
        with self.assertRaises(ValueError):
            self.intake(scope="BUS-001")
        with self.assertRaises(ValueError):
            self.intake(source_ref="")

    def test_external_contributor_requires_authorization_reference(self):
        with self.assertRaises(ValueError):
            self.intake(source_type=InnovationIntakeSource.AUTHORIZED_EXTERNAL_CONTRIBUTOR)
        record = self.intake(
            source_type=InnovationIntakeSource.AUTHORIZED_EXTERNAL_CONTRIBUTOR,
            source_authorization_ref="AD016-EXTERNAL-CONTRIBUTOR-AUTH-001",
        )
        self.assertFalse(record.source_authorization_verified)

    def test_intake_supports_empty_evidence_without_fabrication(self):
        record = self.intake(evidence_refs=())
        self.assertEqual(record.evidence_refs, ())
        with self.assertRaises(ValueError):
            self.intake(evidence_refs=["mutable"])

    def test_assessment_requires_explicit_rubric_approval_and_unique_criteria(self):
        self.assessment()
        with self.assertRaises(ValueError):
            self.assessment(rubric_approval_ref="")
        with self.assertRaises(ValueError):
            self.assessment(criteria=(self.criterion(), self.criterion()))

    def test_assessment_does_not_invent_aggregate_or_weights(self):
        record = self.assessment()
        self.assertIsNone(record.overall_score)
        with self.assertRaises(ValueError):
            self.assessment(aggregation_method_ref="UNAPPROVED-METHOD")
        scored = self.assessment(overall_score=Decimal("3.5"), aggregation_method_ref="APPROVED-AGGREGATION-001")
        self.assertEqual(scored.overall_score, Decimal("3.5"))

    def test_criterion_score_must_be_finite_and_evidence_is_immutable(self):
        with self.assertRaises(ValueError):
            self.criterion(score="Infinity")
        with self.assertRaises(ValueError):
            self.criterion(evidence_refs=["EVD-1"])

    def test_stage_gate_evidence_reports_gaps_without_approving(self):
        gate = self.gate()
        self.assertFalse(gate.evidence_complete)
        self.assertFalse(gate.gate_approved)
        complete = self.gate(
            supplied_evidence_refs=("EVD-NEED-001", "EVD-MARKET-001"),
            unresolved_questions=(),
        )
        self.assertTrue(complete.evidence_complete)
        self.assertFalse(complete.gate_approved)

    def test_stage_gate_decision_reference_requires_owner_reference(self):
        with self.assertRaises(ValueError):
            self.gate(decision_owner_ref="EMP-OWNER")
        linked = self.gate(canonical_decision_ref="AD017-DECISION-001", decision_owner_ref="EMP-OWNER")
        self.assertEqual(linked.canonical_decision_ref, "AD017-DECISION-001")

    def test_benefit_plan_does_not_invent_baseline_or_target(self):
        plan = self.benefit_plan()
        self.assertIsNone(plan.baseline_observation_ref)
        self.assertIsNone(plan.target_ref)
        with self.assertRaises(ValueError):
            self.benefit_plan(baseline_availability=BaselineAvailability.AVAILABLE)
        with self.assertRaises(ValueError):
            self.benefit_plan(baseline_availability=BaselineAvailability.NOT_AVAILABLE,
                              baseline_observation_ref="UNVERIFIED")
        available = self.benefit_plan(
            baseline_availability=BaselineAvailability.AVAILABLE,
            baseline_observation_ref="AD041-OBS-BASELINE-001",
        )
        self.assertEqual(available.baseline_observation_ref, "AD041-OBS-BASELINE-001")

    def test_benefit_plan_requires_exact_scope_metric_and_window(self):
        with self.assertRaises(ValueError):
            self.benefit_plan(scope="BUS-001")
        with self.assertRaises(ValueError):
            self.benefit_plan(metric_ref="")
        with self.assertRaises(ValueError):
            self.benefit_plan(measurement_ends_at=self.now)


    def test_model_a_weights_and_inclusive_priority_threshold_are_exact(self):
        self.assertEqual(
            dict(MODEL_A_WEIGHTS),
            {
                InnovationScoringCriterion.COMMERCIAL_VALUE_EXPECTED_RETURN: Decimal("0.25"),
                InnovationScoringCriterion.STRATEGIC_FIT: Decimal("0.15"),
                InnovationScoringCriterion.PROBLEM_SIZE_DEMAND: Decimal("0.15"),
                InnovationScoringCriterion.TECHNICAL_FEASIBILITY: Decimal("0.15"),
                InnovationScoringCriterion.OPERATIONAL_FEASIBILITY: Decimal("0.10"),
                InnovationScoringCriterion.RISK_COMPLIANCE: Decimal("0.10"),
                InnovationScoringCriterion.EVIDENCE_QUALITY: Decimal("0.10"),
            },
        )
        self.assertEqual(sum(weight for _, weight in MODEL_A_WEIGHTS), Decimal("1.00"))
        self.assertEqual(MODEL_A_PRIORITY_THRESHOLD, Decimal("75"))

    def test_priority_vetoes_unresolved_critical_risk_regardless_of_score(self):
        self.assertEqual(
            determine_innovation_priority(99, CriticalRiskStatus.UNRESOLVED),
            InnovationPriorityDisposition.BLOCKED_CRITICAL_RISK,
        )
        self.assertEqual(
            determine_innovation_priority(None, CriticalRiskStatus.UNRESOLVED),
            InnovationPriorityDisposition.BLOCKED_CRITICAL_RISK,
        )

    def test_priority_requires_risk_assessment_and_score(self):
        self.assertEqual(
            determine_innovation_priority(90, CriticalRiskStatus.UNASSESSED),
            InnovationPriorityDisposition.AWAITING_RISK_ASSESSMENT,
        )
        self.assertEqual(
            determine_innovation_priority(None, CriticalRiskStatus.CLEAR),
            InnovationPriorityDisposition.AWAITING_SCORE,
        )

    def test_priority_threshold_is_inclusive_and_below_threshold_is_not_priority(self):
        self.assertEqual(
            determine_innovation_priority("75", CriticalRiskStatus.CLEAR),
            InnovationPriorityDisposition.PRIORITY_ELIGIBLE,
        )
        self.assertEqual(
            determine_innovation_priority("74.99", CriticalRiskStatus.CLEAR),
            InnovationPriorityDisposition.BELOW_PRIORITY_THRESHOLD,
        )

    def test_priority_rejects_nonfinite_or_out_of_range_scores(self):
        for score in ("NaN", "Infinity", "-0.01", "100.01"):
            with self.subTest(score=score):
                with self.assertRaises(ValueError):
                    determine_innovation_priority(score, CriticalRiskStatus.CLEAR)


    def test_stage_gate_readiness_distinguishes_evidence_gaps_from_authority_review(self):
        incomplete = self.gate()
        self.assertEqual(
            incomplete.missing_evidence_refs,
            ("EVD-MARKET-001",),
        )
        self.assertEqual(
            incomplete.evidence_readiness,
            StageGateEvidenceReadiness.MISSING_EVIDENCE_AND_QUESTIONS,
        )
        no_questions = self.gate(unresolved_questions=())
        self.assertEqual(
            no_questions.evidence_readiness,
            StageGateEvidenceReadiness.MISSING_EVIDENCE,
        )
        questions_only = self.gate(
            supplied_evidence_refs=("EVD-NEED-001", "EVD-MARKET-001"),
        )
        self.assertEqual(
            questions_only.evidence_readiness,
            StageGateEvidenceReadiness.UNRESOLVED_QUESTIONS,
        )
        ready = self.gate(
            supplied_evidence_refs=("EVD-NEED-001", "EVD-MARKET-001"),
            unresolved_questions=(),
        )
        self.assertEqual(
            ready.evidence_readiness,
            StageGateEvidenceReadiness.READY_FOR_AUTHORITY_REVIEW,
        )
        self.assertTrue(ready.evidence_complete)
        self.assertFalse(ready.gate_approved)
        # Risk, finance and legal/IP references are evidence pointers, not clearance.
        self.assertEqual(ready.risk_refs, ("AD016-RISK-001",))
        self.assertFalse(ready.gate_approved)


if __name__ == "__main__":
    unittest.main()
