"""Synthetic acceptance tests for evidence-traceable venture recommendation reports."""
import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.strategy.venture_intake import VentureIntakeBrief, VentureIntakeStatus
from group_operating_systems.strategy.venture_evaluation import VentureProfile, build_venture_evaluation_plan
from group_operating_systems.strategy.venture_evaluation_report import (
    REQUIRED_REPORT_SECTIONS,
    ClaimClassification,
    VentureEvaluationClaim,
    VentureRecommendation,
    VentureReportError,
    VentureReportSection,
    build_venture_evaluation_report,
)


class VentureEvaluationReportTests(unittest.TestCase):
    def setUp(self):
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
        brief = VentureIntakeBrief(
            brief_id="VBI-001", scope=scope, title="Example venture",
            initial_description="Synthetic report fixture.",
            created_by="EMP-STRATEGY", created_at="2026-11-29T09:00:00Z",
            updated_by="EMP-STRATEGY", updated_at="2026-11-29T09:00:00Z",
            problem_hypothesis="Problem", target_customer_hypothesis="Customer",
            proposed_solution_hypothesis="Solution", geography_hypothesis="Geography",
            revenue_hypothesis="Revenue", status=VentureIntakeStatus.READY_FOR_DISCOVERY,
        )
        self.plan = build_venture_evaluation_plan(
            brief, VentureProfile("digital B2B service", ("software", "b2b_sales")),
            plan_id="VEP-001",
        )
        self.claims = (
            VentureEvaluationClaim(
                "CLM-FACT", "A sourced market fact", ClaimClassification.SOURCED_FACT,
                evidence_refs=("EV-001",),
            ),
            VentureEvaluationClaim(
                "CLM-EST", "A scenario estimate", ClaimClassification.ESTIMATE,
                assumption_refs=("ASM-001",), rationale="Modelled from stated assumptions",
            ),
            VentureEvaluationClaim(
                "CLM-ASM", "A demand hypothesis", ClaimClassification.ASSUMPTION,
                assumption_refs=("ASM-001",),
            ),
            VentureEvaluationClaim(
                "CLM-REC", "Test a limited pilot", ClaimClassification.RECOMMENDATION,
                rationale="Demand remains unvalidated",
            ),
        )
        self.sections = tuple(
            VentureReportSection(
                section_key=key,
                narrative="Assessment narrative for " + key,
                claim_refs=("CLM-FACT", "CLM-EST", "CLM-ASM", "CLM-REC"),
                evidence_refs=("EV-001",),
                assumptions=("ASM-001",),
                unknowns=("Customer willingness to pay remains unvalidated.",),
                confidence=Decimal("0.65"),
                confidence_rationale="Evidence is partial and the principal demand assumption is untested.",
                source_quality_notes="One primary source and one secondary source; corroboration remains incomplete.",
                source_freshness_notes="Retrieval dates are recorded; refresh required before a live decision.",
            )
            for key in REQUIRED_REPORT_SECTIONS
        )
        self.outputs = tuple(
            (department, ("OUT-" + department + "-001",))
            for department in self.plan.selected_departments
        )

    def build(self, **overrides):
        args = {
            "report_id": "VER-001",
            "recommendation": VentureRecommendation.LIMITED_PILOT,
            "recommendation_rationale": "A limited pilot can test the highest-impact demand assumption.",
            "sections": self.sections,
            "claims": self.claims,
            "department_output_refs": self.outputs,
            "independent_review_ref": "REV-001",
            "independent_reviewer_employee_ref": "EMP-INDEPENDENT",
            "preparer_employee_refs": ("EMP-STRATEGY", "EMP-RESEARCH", "EMP-FINANCE"),
            "pilot_success_criteria": ("At least 5 paid pilot customers", "Stop if unit contribution remains negative"),
        }
        args.update(overrides)
        return build_venture_evaluation_report(self.plan, **args)

    def test_complete_report_is_a_recommendation_not_an_owner_decision(self):
        report = self.build()
        self.assertEqual(report.plan_id, self.plan.plan_id)
        self.assertEqual(report.venture_brief_id, self.plan.venture_brief_id)
        self.assertEqual(report.recommendation, VentureRecommendation.LIMITED_PILOT)
        self.assertTrue(report.owner_decision_required)
        self.assertFalse(report.formation_authorized)
        self.assertFalse(report.external_commitments_authorized)
        self.assertEqual({item.section_key for item in report.sections}, set(REQUIRED_REPORT_SECTIONS))

    def test_all_selected_departments_must_supply_output_references(self):
        with self.assertRaises(VentureReportError):
            self.build(department_output_refs=self.outputs[:-1])

    def test_report_must_contain_all_required_sections(self):
        with self.assertRaises(VentureReportError):
            self.build(sections=self.sections[:-1])

    def test_sourced_fact_requires_evidence(self):
        with self.assertRaises(VentureReportError):
            VentureEvaluationClaim(
                "CLM-BAD", "Unsupported fact", ClaimClassification.SOURCED_FACT
            )

    def test_estimate_requires_evidence_or_explicit_assumption(self):
        with self.assertRaises(VentureReportError):
            VentureEvaluationClaim(
                "CLM-BAD", "Unsupported estimate", ClaimClassification.ESTIMATE
            )

    def test_assumption_requires_explicit_assumption_reference(self):
        with self.assertRaises(VentureReportError):
            VentureEvaluationClaim(
                "CLM-BAD", "Untracked assumption", ClaimClassification.ASSUMPTION
            )

    def test_limited_pilot_requires_measurable_success_or_stop_criteria(self):
        with self.assertRaises(VentureReportError):
            self.build(pilot_success_criteria=())

    def test_independent_reviewer_must_be_outside_preparation_team(self):
        with self.assertRaises(VentureReportError):
            self.build(independent_reviewer_employee_ref="EMP-STRATEGY")

    def test_sections_cannot_reference_unknown_claims(self):
        broken = list(self.sections)
        first = broken[0]
        broken[0] = VentureReportSection(
            section_key=first.section_key, narrative=first.narrative,
            claim_refs=("UNKNOWN-CLAIM",), evidence_refs=first.evidence_refs,
            assumptions=first.assumptions, unknowns=first.unknowns,
            confidence=first.confidence, confidence_rationale=first.confidence_rationale,
            source_quality_notes=first.source_quality_notes,
            source_freshness_notes=first.source_freshness_notes,
        )
        with self.assertRaises(VentureReportError):
            self.build(sections=tuple(broken))

    def test_critical_veto_requires_owner_risk_acceptance(self):
        report = self.build(critical_vetoes=("Unresolved licensing barrier",))
        self.assertTrue(report.requires_owner_risk_acceptance)

    def test_report_never_authorizes_company_formation_or_external_commitments(self):
        report = self.build()
        with self.assertRaises(VentureReportError):
            replace(report, formation_authorized=True)


if __name__ == "__main__":
    unittest.main()
