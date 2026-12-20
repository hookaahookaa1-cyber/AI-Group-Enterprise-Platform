"""Tests for planning-only buyer research from capability-led intake."""

import unittest
from dataclasses import replace

from group_foundation.models import Scope
from tia.intake.models import (
    HypothesisKind,
    IntakeOriginKind,
    IntakeSignalKind,
    SignalHypothesis,
    TIAIntakeSignal,
)
from tia.intake.buyer_research import (
    BuyerResearchLayer,
    IntakeBuyerResearchPlanBuilder,
)
from tia.products.models import (
    ProductServiceIdentity,
    ProductServiceKind,
    ProductServiceLifecycleState,
)


SCOPE = Scope("GRP-1", company_id="COMP-1", business_id="BUS-TIA")


def signal(**overrides):
    values = dict(
        signal_id="SIG-BUYER-001",
        scope=SCOPE,
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.OWNER_SUPPLIED,
        origin_reference="owner-note:001",
        title="Crude fish oil supply capability",
        statement="A supplier-side capability lead is being researched.",
        captured_by="EMP-001",
        captured_at="2026-12-20T10:00:00Z",
        product_service_refs=("PS-FO-001",),
        hypotheses=(
            SignalHypothesis("H-BUYER-1", HypothesisKind.BUYER_SEGMENT, "Potential industrial buyers"),
            SignalHypothesis("H-NEED-1", HypothesisKind.CUSTOMER_PROBLEM, "Potential need for crude fish oil"),
            SignalHypothesis("H-DEMAND-1", HypothesisKind.DEMAND, "Demand may exist; not yet evidenced"),
            SignalHypothesis("H-QTY-1", HypothesisKind.QUANTITY, "Potential annual volume is unknown"),
        ),
    )
    values.update(overrides)
    return TIAIntakeSignal(**values)


def product(**overrides):
    values = dict(
        product_service_id="PS-FO-001",
        scope=SCOPE,
        kind=ProductServiceKind.COMMODITY,
        canonical_name="Crude Fish Oil",
        source_refs=("source:product-identity",),
        created_by="EMP-001",
        created_at="2026-12-20T10:00:00Z",
    )
    values.update(overrides)
    return ProductServiceIdentity(**values)


class IntakeBuyerResearchPlanTests(unittest.TestCase):
    def setUp(self):
        self.builder = IntakeBuyerResearchPlanBuilder()

    def build(self, intake_signal=None, identity=None, countries=("China",)):
        return self.builder.build(
            intake_signal or signal(),
            product_identity=identity or product(),
            buyer_market_countries=countries,
        )

    def test_builds_four_ordered_draft_layers_per_explicit_market(self):
        plan = self.build(countries=("China", "India"))
        self.assertEqual(len(plan.tasks), 8)
        china = [task for task in plan.tasks if task.buyer_market_country == "China"]
        self.assertEqual(tuple(task.layer for task in china), tuple(BuyerResearchLayer))
        self.assertEqual(china[0].depends_on, ())
        self.assertEqual(china[1].depends_on, (china[0].task_id,))
        self.assertEqual(china[2].depends_on, (china[1].task_id,))
        self.assertEqual(china[3].depends_on, (china[2].task_id,))

    def test_tasks_preserve_only_explicit_buyer_hypothesis_references(self):
        plan = self.build()
        self.assertEqual(
            plan.tasks[0].hypothesis_ids,
            ("H-BUYER-1", "H-NEED-1", "H-DEMAND-1"),
        )
        self.assertEqual(plan.hypotheses, signal().hypotheses)
        self.assertNotIn("H-QTY-1", plan.tasks[0].hypothesis_ids)

    def test_plan_is_deterministic_and_bound_to_signal_version_scope_product_and_market(self):
        first = self.build()
        self.assertEqual(first.tasks, self.build().tasks)
        changed_version = self.build(intake_signal=signal(version=2))
        changed_scope = self.build(intake_signal=signal(
            scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-OTHER")
        ), identity=product(scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-OTHER")))
        changed_product = self.build(identity=product(canonical_name="Fish Oil"))
        changed_market = self.build(countries=("India",))
        self.assertNotEqual(first.tasks[0].task_id, changed_version.tasks[0].task_id)
        self.assertNotEqual(first.tasks[0].task_id, changed_scope.tasks[0].task_id)
        self.assertNotEqual(first.tasks[0].task_id, changed_product.tasks[0].task_id)
        self.assertNotEqual(first.tasks[0].task_id, changed_market.tasks[0].task_id)

    def test_plan_is_always_blocked_and_never_selects_sources_or_enables_execution(self):
        plan = self.build()
        self.assertTrue(plan.is_blocked)
        self.assertFalse(plan.execution_enabled)
        self.assertTrue(all(task.source_ids == () for task in plan.tasks))
        self.assertTrue(all(task.execution_enabled is False for task in plan.tasks))
        self.assertIn("D03_SOURCE_COVERAGE_NOT_RESOLVED_SOURCE_SELECTION_DISABLED", plan.blocking_gaps)
        self.assertIn("PLANNING_ONLY_NO_EXTERNAL_RESEARCH_OR_OUTREACH_AUTHORIZED", plan.blocking_gaps)

    def test_missing_buyer_market_selector_creates_no_tasks_and_explicit_gap(self):
        plan = self.build(countries=())
        self.assertEqual(plan.tasks, ())
        self.assertIn("NO_EXPLICIT_BUYER_MARKET_COUNTRY_SELECTOR", plan.blocking_gaps)

    def test_missing_buyer_segment_and_demand_remain_explicit_gaps(self):
        intake_signal = signal(hypotheses=(
            SignalHypothesis("H-QTY-1", HypothesisKind.QUANTITY, "Quantity unknown"),
        ))
        plan = self.build(intake_signal=intake_signal)
        self.assertIn("BUYER_SEGMENT_HYPOTHESIS_NOT_YET_RECORDED", plan.blocking_gaps)
        self.assertIn("BUYER_DEMAND_REMAINS_UNHYPOTHESIZED", plan.blocking_gaps)

    def test_product_must_be_explicitly_referenced_by_signal(self):
        with self.assertRaisesRegex(ValueError, "explicitly referenced"):
            self.build(identity=product(product_service_id="PS-OTHER"))

    def test_product_and_signal_must_have_exact_scope(self):
        other = Scope("GRP-1", company_id="COMP-1", business_id="BUS-OTHER")
        with self.assertRaisesRegex(ValueError, "exact intake signal scope"):
            self.build(identity=product(scope=other))

    def test_deprecated_or_replaced_product_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ACTIVE"):
            self.build(identity=product(lifecycle_state=ProductServiceLifecycleState.DEPRECATED))

    def test_market_selectors_must_be_exact_unique_non_empty_strings(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            self.build(countries=("China", "China"))
        with self.assertRaisesRegex(ValueError, "explicit non-empty"):
            self.build(countries=(" ",))

    def test_plan_rejects_dependency_graph_that_breaks_the_fixed_sequence(self):
        plan = self.build()
        tasks = list(plan.tasks)
        tasks[2] = replace(tasks[2], depends_on=(tasks[0].task_id,))
        with self.assertRaisesRegex(ValueError, "fixed four-layer sequence"):
            replace(plan, tasks=tuple(tasks))

    def test_task_constructor_rejects_source_selection_and_execution(self):
        task = self.build().tasks[0]
        with self.assertRaisesRegex(ValueError, "cannot select source"):
            replace(task, source_ids=("D03-SRC-1",))
        with self.assertRaisesRegex(ValueError, "cannot enable execution"):
            replace(task, execution_enabled=True)

    def test_egyptian_grp_manufacturer_is_a_bounded_supplier_led_pilot(self):
        grp_signal = signal(
            signal_id="SIG-EG-GRP-001",
            origin_reference="synthetic-pilot:egyptian-grp-manufacturer",
            title="Egyptian manufacturer — GRP pipes",
            statement="Synthetic supplier capability lead for one GRP pipe product family.",
            product_service_refs=("PS-EG-GRP-PIPE-001",),
            hypotheses=(
                SignalHypothesis("H-GRP-SEG-1", HypothesisKind.BUYER_SEGMENT, "Potential water and wastewater infrastructure buyers"),
                SignalHypothesis("H-GRP-NEED-1", HypothesisKind.CUSTOMER_PROBLEM, "Potential need for GRP pipe systems"),
                SignalHypothesis("H-GRP-DEMAND-1", HypothesisKind.DEMAND, "Egyptian market demand is a hypothesis, not an evidenced fact"),
                SignalHypothesis("H-GRP-CAP-1", HypothesisKind.CAPACITY, "Production capacity is not supplied in this fixture"),
            ),
        )
        grp_identity = ProductServiceIdentity(
            product_service_id="PS-EG-GRP-PIPE-001",
            scope=SCOPE,
            kind=ProductServiceKind.PRODUCT,
            canonical_name="GRP pipes",
            source_refs=("synthetic-pilot:product-identity",),
            created_by="EMP-001",
            created_at="2026-12-20T10:00:00Z",
        )
        plan = self.builder.build(
            grp_signal,
            product_identity=grp_identity,
            buyer_market_countries=("Egypt",),
        )
        self.assertEqual(plan.product_name, "GRP pipes")
        self.assertEqual(plan.product_service_id, "PS-EG-GRP-PIPE-001")
        self.assertEqual(tuple(task.layer for task in plan.tasks), tuple(BuyerResearchLayer))
        self.assertTrue(plan.is_blocked)
        self.assertFalse(plan.execution_enabled)
        self.assertTrue(all(task.source_ids == () for task in plan.tasks))
        self.assertIn("D03_SOURCE_COVERAGE_NOT_RESOLVED_SOURCE_SELECTION_DISABLED", plan.blocking_gaps)
        self.assertIn("PLANNING_ONLY_NO_EXTERNAL_RESEARCH_OR_OUTREACH_AUTHORIZED", plan.blocking_gaps)
        self.assertEqual(grp_signal.hypotheses[-1].hypothesis_id, "H-GRP-CAP-1")
        self.assertNotIn("H-GRP-CAP-1", plan.tasks[0].hypothesis_ids)


if __name__ == "__main__":
    unittest.main()
