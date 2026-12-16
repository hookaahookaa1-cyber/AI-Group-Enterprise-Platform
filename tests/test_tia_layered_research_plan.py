"""Tests for deterministic, planning-only layered TIA research decomposition."""
import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.research_integration.layered_plan import (
    ResearchLayer,
    TIALayeredResearchPlanBuilder,
)
from tia.research_integration.planner import TIAResearchCoveragePlanBuilder


def request(**overrides):
    values = dict(
        request_id="REQ-LAYERED-1",
        scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-TIA"),
        title="Crude Fish Oil sourcing",
        buyer_mode=BuyerMode.BALANCED,
        product=ProductRequirements(product_name="Crude Fish Oil"),
        target_countries=("China",),
        supplier_countries=("Peru", "Morocco", "Mauritania"),
        origin_countries=("Peru",),
        buyer_country="China",
        destination_country="China",
        destination_ports=("Shanghai",),
        transit_countries=("Panama",),
        annual_quantity_tonnes=Decimal("1000"),
        created_by="employee:owner",
        version=5,
    )
    values.update(overrides)
    return TradeRequest(**values)


class TIALayeredResearchPlanBuilderTests(unittest.TestCase):
    def setUp(self):
        self.coverage_builder = TIAResearchCoveragePlanBuilder()
        self.builder = TIALayeredResearchPlanBuilder()

    def build(self, **overrides):
        return self.builder.build(self.coverage_builder.build(request(**overrides)))

    def test_builds_ordered_layer_dag_for_each_explicit_geography_role(self):
        plan = self.build()
        self.assertEqual(len(plan.tasks), 8 * 6)
        self.assertEqual(
            {(task.geography_role, task.country) for task in plan.tasks},
            {
                ("target_market", "China"),
                ("supplier", "Peru"),
                ("supplier", "Morocco"),
                ("supplier", "Mauritania"),
                ("origin", "Peru"),
                ("buyer", "China"),
                ("destination", "China"),
                ("transit", "Panama"),
            },
        )
        self.assertEqual(
            tuple(task.layer for task in plan.tasks[:6]),
            tuple(ResearchLayer),
        )

    def test_dependencies_encode_research_sequence_without_source_selection(self):
        plan = self.build(supplier_countries=("Peru",), origin_countries=(),
                          target_countries=(), buyer_country=None,
                          destination_country=None, transit_countries=())
        tasks = plan.tasks
        by_layer = {task.layer: task for task in tasks}
        self.assertEqual(by_layer[ResearchLayer.COVERAGE_GAP_ASSESSMENT].depends_on, ())
        self.assertEqual(
            by_layer[ResearchLayer.MARKET_CONTEXT].depends_on,
            (by_layer[ResearchLayer.COVERAGE_GAP_ASSESSMENT].task_id,),
        )
        self.assertEqual(
            by_layer[ResearchLayer.COMPANY_DISCOVERY].depends_on,
            (by_layer[ResearchLayer.COVERAGE_GAP_ASSESSMENT].task_id,),
        )
        self.assertEqual(
            by_layer[ResearchLayer.WEBSITE_INTELLIGENCE].depends_on,
            (by_layer[ResearchLayer.COMPANY_DISCOVERY].task_id,),
        )
        self.assertEqual(
            set(by_layer[ResearchLayer.EVIDENCE_REVIEW].depends_on),
            {
                by_layer[ResearchLayer.MARKET_CONTEXT].task_id,
                by_layer[ResearchLayer.COMPANY_DISCOVERY].task_id,
                by_layer[ResearchLayer.WEBSITE_INTELLIGENCE].task_id,
            },
        )
        self.assertEqual(
            by_layer[ResearchLayer.COMPLETENESS_REVIEW].depends_on,
            (by_layer[ResearchLayer.EVIDENCE_REVIEW].task_id,),
        )
        self.assertTrue(all(task.source_ids == () for task in tasks))
        self.assertTrue(all(task.execution_enabled is False for task in tasks))

    def test_task_ids_are_deterministic_and_bound_to_request_version_and_scope(self):
        first = self.build()
        same = self.build()
        changed_version = self.build(version=6)
        changed_scope = self.build(scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-OTHER"))
        self.assertEqual(
            tuple(task.task_id for task in first.tasks),
            tuple(task.task_id for task in same.tasks),
        )
        self.assertNotEqual(first.tasks[0].task_id, changed_version.tasks[0].task_id)
        self.assertNotEqual(first.tasks[0].task_id, changed_scope.tasks[0].task_id)

    def test_country_roles_remain_separate_even_for_same_country(self):
        plan = self.build(
            target_countries=("Peru",), supplier_countries=("Peru",),
            origin_countries=("Peru",), buyer_country=None,
            destination_country=None, transit_countries=(),
        )
        first_layer = tuple(
            (task.geography_role, task.country)
            for task in plan.tasks
            if task.layer is ResearchLayer.COVERAGE_GAP_ASSESSMENT
        )
        self.assertEqual(first_layer, (
            ("target_market", "Peru"),
            ("supplier", "Peru"),
            ("origin", "Peru"),
        ))

    def test_frontier_is_dependency_ordered_and_does_not_claim_execution_readiness(self):
        plan = self.build(supplier_countries=("Peru",), target_countries=(),
                          origin_countries=(), buyer_country=None,
                          destination_country=None, transit_countries=())
        first = plan.next_planning_frontier()
        self.assertEqual(len(first), 1)
        self.assertEqual(first[0].layer, ResearchLayer.COVERAGE_GAP_ASSESSMENT)

        second = plan.next_planning_frontier((first[0].task_id,))
        self.assertEqual(
            {task.layer for task in second},
            {ResearchLayer.MARKET_CONTEXT, ResearchLayer.COMPANY_DISCOVERY},
        )
        self.assertFalse(plan.execution_enabled)
        self.assertTrue(plan.is_blocked)
        self.assertIn("D03_GOVERNED_COVERAGE_UNKNOWN_SOURCE_SELECTION_DISABLED", plan.blocking_gaps)

    def test_plan_rejects_self_referential_and_cyclic_dependencies(self):
        plan = self.build(
            supplier_countries=("Peru",), target_countries=(),
            origin_countries=(), buyer_country=None,
            destination_country=None, transit_countries=(),
        )
        first, second = plan.tasks[:2]

        self_referential = tuple(
            replace(task, depends_on=(task.task_id,)) if task.task_id == first.task_id else task
            for task in plan.tasks
        )
        with self.assertRaisesRegex(ValueError, "acyclic DAG"):
            replace(plan, tasks=self_referential)

        cyclic = tuple(
            replace(task, depends_on=(second.task_id,)) if task.task_id == first.task_id
            else replace(task, depends_on=(first.task_id,)) if task.task_id == second.task_id
            else task
            for task in plan.tasks
        )
        with self.assertRaisesRegex(ValueError, "acyclic DAG"):
            replace(plan, tasks=cyclic)

    def test_plan_rejects_cross_geography_dependencies(self):
        plan = self.build(
            supplier_countries=("Peru", "Morocco"), target_countries=(),
            origin_countries=(), buyer_country=None,
            destination_country=None, transit_countries=(),
        )
        morocco_gap = next(task for task in plan.tasks
                           if task.layer is ResearchLayer.COVERAGE_GAP_ASSESSMENT
                           and task.country == "Morocco")
        peru_market = next(task for task in plan.tasks
                           if task.layer is ResearchLayer.MARKET_CONTEXT
                           and task.country == "Peru")
        changed = tuple(
            replace(task, depends_on=(morocco_gap.task_id,))
            if task.task_id == peru_market.task_id else task
            for task in plan.tasks
        )
        with self.assertRaisesRegex(ValueError, "same product and exact geography"):
            replace(plan, tasks=changed)

    def test_plan_rejects_missing_layer_task(self):
        plan = self.build(
            supplier_countries=("Peru",), target_countries=(),
            origin_countries=(), buyer_country=None,
            destination_country=None, transit_countries=(),
        )
        with self.assertRaisesRegex(ValueError, "exactly one of each research layer"):
            replace(plan, tasks=plan.tasks[:-1])

    def test_plan_rejects_product_mismatch_and_non_deterministic_task_identity(self):
        plan = self.build(
            supplier_countries=("Peru",), target_countries=(),
            origin_countries=(), buyer_country=None,
            destination_country=None, transit_countries=(),
        )
        first = plan.tasks[0]
        changed_product = tuple(
            replace(task, product_name="Other Product") if task.task_id == first.task_id else task
            for task in plan.tasks
        )
        with self.assertRaisesRegex(ValueError, "exact plan product"):
            replace(plan, tasks=changed_product)

        changed_identity = tuple(
            replace(task, task_id="f" * 64) if task.task_id == first.task_id else task
            for task in plan.tasks
        )
        with self.assertRaisesRegex(ValueError, "exact request, scope, product"):
            replace(plan, tasks=changed_identity)

    def test_frontier_rejects_unknown_or_duplicate_completed_ids(self):
        plan = self.build(supplier_countries=("Peru",), target_countries=(),
                          origin_countries=(), buyer_country=None,
                          destination_country=None, transit_countries=())
        with self.assertRaises(ValueError):
            plan.next_planning_frontier(("not-in-plan",))
        with self.assertRaises(ValueError):
            plan.next_planning_frontier((plan.tasks[0].task_id, plan.tasks[0].task_id))

    def test_frontier_rejects_completed_tasks_whose_dependencies_are_incomplete(self):
        plan = self.build(supplier_countries=("Peru",), target_countries=(),
                          origin_countries=(), buyer_country=None,
                          destination_country=None, transit_countries=())
        by_layer = {task.layer: task for task in plan.tasks}
        gap = by_layer[ResearchLayer.COVERAGE_GAP_ASSESSMENT]
        company_discovery = by_layer[ResearchLayer.COMPANY_DISCOVERY]
        website = by_layer[ResearchLayer.WEBSITE_INTELLIGENCE]
        evidence_review = by_layer[ResearchLayer.EVIDENCE_REVIEW]
        completeness = by_layer[ResearchLayer.COMPLETENESS_REVIEW]

        # Website intelligence cannot be marked complete before company discovery.
        with self.assertRaisesRegex(ValueError, "dependency-closed"):
            plan.next_planning_frontier((gap.task_id, website.task_id))

        # Completeness review cannot be marked complete before evidence review.
        with self.assertRaisesRegex(ValueError, "dependency-closed"):
            plan.next_planning_frontier((gap.task_id, by_layer[ResearchLayer.MARKET_CONTEXT].task_id,
                                         company_discovery.task_id, website.task_id,
                                         completeness.task_id))

        # Independent market-context and company-discovery branches may complete
        # in either order once their shared coverage prerequisite is complete.
        market = by_layer[ResearchLayer.MARKET_CONTEXT]
        frontier = plan.next_planning_frontier((gap.task_id, market.task_id))
        self.assertEqual({task.layer for task in frontier},
                         {ResearchLayer.COMPANY_DISCOVERY})

    def test_missing_geography_produces_no_tasks_and_explicit_blocker(self):
        plan = self.build(
            target_countries=(), supplier_countries=(), origin_countries=(),
            buyer_country=None, destination_country=None, transit_countries=(),
        )
        self.assertEqual(plan.tasks, ())
        self.assertTrue(plan.is_blocked)
        self.assertIn("LAYERED_PLAN_NOT_CREATED_WITHOUT_EXPLICIT_GEOGRAPHY", plan.blocking_gaps)

    def test_task_construction_rejects_source_selection_or_execution_enablement(self):
        from tia.research_integration.layered_plan import (
            ResearchLayerTask,
            ResearchTaskDisposition,
        )
        with self.assertRaisesRegex(ValueError, "cannot select source IDs"):
            ResearchLayerTask(
                task_id="0" * 64,
                layer=ResearchLayer.COVERAGE_GAP_ASSESSMENT,
                geography_role="supplier",
                country="Peru",
                product_name="Crude Fish Oil",
                source_ids=("SRC-1",),
            )
        with self.assertRaisesRegex(ValueError, "cannot enable execution"):
            ResearchLayerTask(
                task_id="0" * 64,
                layer=ResearchLayer.COVERAGE_GAP_ASSESSMENT,
                geography_role="supplier",
                country="Peru",
                product_name="Crude Fish Oil",
                disposition=ResearchTaskDisposition.DRAFT,
                execution_enabled=True,
            )


    def test_task_rejects_malformed_dependency_identifiers(self):
        plan = self.build(
            supplier_countries=("Peru",), target_countries=(),
            origin_countries=(), buyer_country=None,
            destination_country=None, transit_countries=(),
        )
        task = plan.tasks[1]
        for dependencies in ((None,), (" ",), ([],)):
            with self.subTest(dependencies=dependencies):
                with self.assertRaisesRegex(ValueError, "depends_on"):
                    replace(task, depends_on=dependencies)

    def test_plan_rejects_whitespace_only_blocking_gap(self):
        plan = self.build(
            supplier_countries=("Peru",), target_countries=(),
            origin_countries=(), buyer_country=None,
            destination_country=None, transit_countries=(),
        )
        with self.assertRaisesRegex(ValueError, "blocking_gaps"):
            replace(plan, blocking_gaps=(" ",))


class TIALayeredResearchPilotAcceptanceTests(unittest.TestCase):
    """Pilot fixtures prove explicit-input handling, not commercial conclusions."""

    def setUp(self):
        self.coverage_builder = TIAResearchCoveragePlanBuilder()
        self.layered_builder = TIALayeredResearchPlanBuilder()

    def build(self, **overrides):
        return self.layered_builder.build(
            self.coverage_builder.build(request(**overrides))
        )

    def assert_planning_only(self, plan):
        self.assertTrue(plan.is_blocked)
        self.assertFalse(plan.execution_enabled)
        self.assertTrue(all(task.disposition.value == "draft" for task in plan.tasks))
        self.assertTrue(all(task.execution_enabled is False for task in plan.tasks))
        self.assertTrue(all(task.source_ids == () for task in plan.tasks))
        frontier = plan.next_planning_frontier()
        self.assertTrue(all(task.disposition.value == "draft" for task in frontier))
        self.assertTrue(all(task.execution_enabled is False for task in frontier))

    def test_crude_fish_oil_cross_trade_keeps_explicit_roles_and_adds_no_transit(self):
        plan = self.build(
            request_id="REQ-PILOT-FISH-OIL",
            product=ProductRequirements(product_name="Crude Fish Oil"),
            target_countries=("China",),
            supplier_countries=("Peru", "Morocco", "Mauritania"),
            origin_countries=("Peru", "Morocco", "Mauritania"),
            buyer_country="China",
            destination_country="China",
            destination_ports=("Shenzhen", "Shanghai"),
            transit_countries=(),
        )
        geography = {
            (task.geography_role, task.country)
            for task in plan.tasks
            if task.layer is ResearchLayer.COVERAGE_GAP_ASSESSMENT
        }
        self.assertEqual(geography, {
            ("target_market", "China"),
            ("supplier", "Peru"),
            ("supplier", "Morocco"),
            ("supplier", "Mauritania"),
            ("origin", "Peru"),
            ("origin", "Morocco"),
            ("origin", "Mauritania"),
            ("buyer", "China"),
            ("destination", "China"),
        })
        self.assertNotIn(("transit", "Egypt"), geography)
        self.assertNotIn(("transit", "Panama"), geography)
        self.assertTrue(all(task.product_name == "Crude Fish Oil" for task in plan.tasks))
        self.assert_planning_only(plan)

    def test_egyptian_coal_does_not_invent_target_market_or_origin(self):
        plan = self.build(
            request_id="REQ-PILOT-EGYPTIAN-COAL",
            title="Egyptian Coal export",
            product=ProductRequirements(product_name="Egyptian Coal"),
            target_countries=(),
            supplier_countries=("Egypt",),
            origin_countries=(),
            buyer_country=None,
            destination_country=None,
            destination_ports=(),
            transit_countries=(),
        )
        geography = {
            (task.geography_role, task.country)
            for task in plan.tasks
            if task.layer is ResearchLayer.COVERAGE_GAP_ASSESSMENT
        }
        self.assertEqual(geography, {("supplier", "Egypt")})
        self.assertTrue(plan.blocking_gaps)
        self.assertTrue(all(task.product_name == "Egyptian Coal" for task in plan.tasks))
        self.assert_planning_only(plan)

    def test_polish_apples_preserves_missing_grade_and_does_not_conflate_supplier_origin(self):
        product = ProductRequirements(product_name="Polish Apples")
        plan = self.build(
            request_id="REQ-PILOT-POLISH-APPLES",
            title="Polish Apples import",
            product=product,
            target_countries=(),
            supplier_countries=("Poland",),
            origin_countries=(),
            buyer_country="Egypt",
            destination_country="Egypt",
            destination_ports=(),
            transit_countries=(),
        )
        geography = {
            (task.geography_role, task.country)
            for task in plan.tasks
            if task.layer is ResearchLayer.COVERAGE_GAP_ASSESSMENT
        }
        self.assertEqual(geography, {
            ("supplier", "Poland"),
            ("buyer", "Egypt"),
            ("destination", "Egypt"),
        })
        self.assertIsNone(product.grade_or_intended_use)
        self.assertEqual(product.other_requirements, ())
        self.assertTrue(all(task.product_name == "Polish Apples" for task in plan.tasks))
        self.assert_planning_only(plan)


if __name__ == "__main__":
    unittest.main()
