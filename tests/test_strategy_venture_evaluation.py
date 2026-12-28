"""Synthetic acceptance tests for venture department selection and evaluation plans."""
import unittest

from group_foundation.models import Scope
from group_operating_systems.strategy.venture_intake import VentureIntakeBrief, VentureIntakeStatus
from group_operating_systems.strategy.venture_evaluation import (
    IndependentReviewGate,
    VentureEvaluationError,
    VentureProfile,
    build_venture_evaluation_plan,
)


class VentureEvaluationPlanTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
        self.brief = VentureIntakeBrief(
            brief_id="VBI-001", scope=self.scope, title="Example venture",
            initial_description="A synthetic venture for planning tests.",
            created_by="EMP-STRATEGY", created_at="2026-11-29T09:00:00Z",
            updated_by="EMP-STRATEGY", updated_at="2026-11-29T09:00:00Z",
            problem_hypothesis="Problem hypothesis",
            target_customer_hypothesis="Customer hypothesis",
            proposed_solution_hypothesis="Solution hypothesis",
            geography_hypothesis="Geography hypothesis",
            revenue_hypothesis="Revenue hypothesis",
            status=VentureIntakeStatus.READY_FOR_DISCOVERY,
        )

    def test_required_departments_are_always_selected(self):
        plan = build_venture_evaluation_plan(self.brief, VentureProfile("physical trade"), plan_id="VEP-001")
        self.assertEqual(plan.selected_departments, ("D07", "D03", "D06", "D05", "D01"))
        self.assertEqual(plan.scope, self.scope)

    def test_conditional_departments_are_selected_by_explicit_profile_tags(self):
        plan = build_venture_evaluation_plan(
            self.brief,
            VentureProfile("digital marketplace", ("AI", "marketplace", "multi_site", "training")),
            plan_id="VEP-002",
        )
        self.assertEqual(
            plan.selected_departments,
            ("D07", "D03", "D06", "D05", "D01", "D02", "D08", "D09", "D04"),
        )
        reasons = dict(plan.selection_reasons)
        self.assertIn("Matched tags: ai.", reasons["D02"])
        self.assertIn("Matched tags: marketplace.", reasons["D08"])

    def test_conditional_departments_are_not_added_without_matching_tags(self):
        plan = build_venture_evaluation_plan(
            self.brief, VentureProfile("simple local service"), plan_id="VEP-003"
        )
        self.assertEqual(len(plan.selected_departments), 5)

    def test_finance_waits_for_research_and_synthesis_waits_for_all_work(self):
        plan = build_venture_evaluation_plan(
            self.brief, VentureProfile("software", ("software", "b2b_sales")), plan_id="VEP-004"
        )
        packages = {item.package_id: item for item in plan.work_packages}
        self.assertEqual(packages["D06-WORK"].depends_on, ("D03-WORK",))
        self.assertEqual(
            set(packages["D07-SYNTHESIS"].depends_on),
            {"D03-WORK", "D06-WORK", "D05-WORK", "D01-WORK", "D02-WORK", "D08-WORK"},
        )

    def test_independent_review_compatibility_metadata_is_non_blocking(self):
        plan = build_venture_evaluation_plan(
            self.brief, VentureProfile("consulting"), plan_id="VEP-005"
        )
        self.assertEqual(plan.independent_review, IndependentReviewGate())
        self.assertFalse(plan.independent_review.required)
        self.assertFalse(plan.independent_review.reviewer_must_be_distinct_from_preparers)
        self.assertFalse(plan.independent_review.reviewer_must_be_distinct_from_owner_decider)

    def test_non_ready_brief_is_rejected(self):
        draft = VentureIntakeBrief(
            brief_id="VBI-DRAFT", scope=self.scope, title="Draft",
            initial_description="Incomplete", created_by="EMP-STRATEGY",
            created_at="2026-11-29T09:00:00Z", updated_by="EMP-STRATEGY",
            updated_at="2026-11-29T09:00:00Z",
        )
        with self.assertRaises(VentureEvaluationError):
            build_venture_evaluation_plan(draft, VentureProfile("test"), plan_id="VEP-006")

    def test_planning_never_authorizes_dispatch_or_commitments(self):
        plan = build_venture_evaluation_plan(
            self.brief, VentureProfile("test"), plan_id="VEP-007"
        )
        self.assertFalse(plan.dispatch_authorized)
        self.assertTrue(plan.owner_approval_required_for_commitments)
        with self.assertRaises(VentureEvaluationError):
            type(plan)(
                plan_id="VEP-008", venture_brief_id=plan.venture_brief_id,
                scope=plan.scope, venture_kind=plan.venture_kind,
                selected_departments=plan.selected_departments,
                selection_reasons=plan.selection_reasons,
                work_packages=plan.work_packages,
                independent_review=plan.independent_review,
                dispatch_authorized=True,
            )

    def test_duplicate_profile_tags_are_rejected(self):
        with self.assertRaises(VentureEvaluationError):
            VentureProfile("test", ("AI", "ai"))


if __name__ == "__main__":
    unittest.main()
