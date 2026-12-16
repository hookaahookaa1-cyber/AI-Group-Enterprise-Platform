"""Tests for deterministic TIA research coverage planning without source inference."""
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.research_integration.contracts import SourceCoverageQuery
from tia.research_integration.planner import (
    ResearchCoverageRequirement,
    ResearchCoverageState,
    ResearchGeographyRole,
    TIAResearchCoveragePlanBuilder,
)


def request(**overrides):
    values = dict(
        request_id="REQ-PLAN-1",
        scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-TIA"),
        title="Crude Fish Oil sourcing",
        buyer_mode=BuyerMode.BALANCED,
        product=ProductRequirements(product_name="Crude Fish Oil"),
        target_countries=("China",),
        annual_quantity_tonnes=Decimal("1000"),
        created_by="employee:owner",
        version=3,
    )
    values.update(overrides)
    return TradeRequest(**values)


class TIAResearchCoveragePlanBuilderTests(unittest.TestCase):
    def setUp(self):
        self.builder = TIAResearchCoveragePlanBuilder()

    def test_builds_distinct_requirements_for_each_explicit_geography_role(self):
        plan = self.builder.build(request(
            target_countries=("China",),
            supplier_countries=("Peru", "Morocco", "Mauritania"),
            origin_countries=("Peru",),
            buyer_country="China",
            destination_country="China",
            transit_countries=("Panama",),
        ))
        roles = {(item.geography_role, item.country) for item in plan.requirements}
        self.assertEqual(roles, {
            (ResearchGeographyRole.TARGET_MARKET, "China"),
            (ResearchGeographyRole.SUPPLIER, "Peru"),
            (ResearchGeographyRole.SUPPLIER, "Morocco"),
            (ResearchGeographyRole.SUPPLIER, "Mauritania"),
            (ResearchGeographyRole.ORIGIN, "Peru"),
            (ResearchGeographyRole.BUYER, "China"),
            (ResearchGeographyRole.DESTINATION, "China"),
            (ResearchGeographyRole.TRANSIT, "Panama"),
        })
        self.assertEqual(plan.scope.business_id, "BUS-TIA")
        self.assertEqual(plan.request_version, 3)

    def test_deduplicates_exact_duplicates_only_within_same_role(self):
        plan = self.builder.build(request(
            supplier_countries=("Peru", "Peru"),
            target_countries=("Peru",),
        ))
        self.assertEqual(
            sum(item.geography_role == ResearchGeographyRole.SUPPLIER for item in plan.requirements),
            1,
        )
        self.assertEqual(len(plan.requirements), 2)

    def test_preserves_country_and_product_text_without_alias_normalization(self):
        plan = self.builder.build(request(
            supplier_countries=(" PERU ", "PE"),
            target_countries=(),
        ))
        selectors = {(item.country, item.query.products) for item in plan.requirements}
        self.assertEqual(selectors, {
            (" PERU ", ("Crude Fish Oil",)),
            ("PE", ("Crude Fish Oil",)),
        })

    def test_missing_geography_returns_blocked_plan_without_default_country(self):
        plan = self.builder.build(request(target_countries=()))
        self.assertTrue(plan.is_blocked)
        self.assertEqual(plan.requirements, ())
        self.assertEqual(len(plan.blocking_gaps), 1)

    def test_coverage_stays_unknown_until_governed_d03_proof_exists(self):
        plan = self.builder.build(request(supplier_countries=("Peru",)))
        self.assertTrue(plan.coverage_is_unknown)
        item = plan.requirements[0]
        self.assertEqual(item.coverage_state, ResearchCoverageState.UNKNOWN)
        self.assertEqual(item.source_ids, ())
        self.assertEqual(item.query, SourceCoverageQuery(
            countries=("Peru",), products=("Crude Fish Oil",),
        ))

    def test_unknown_requirement_cannot_claim_selected_sources(self):
        with self.assertRaisesRegex(ValueError, "UNKNOWN coverage"):
            ResearchCoverageRequirement(
                geography_role=ResearchGeographyRole.SUPPLIER,
                country="Peru",
                query=SourceCoverageQuery(countries=("Peru",), products=("Crude Fish Oil",)),
                source_ids=("SRC-APPROVED-1",),
            )

    def test_coverage_contracts_reject_mutable_or_duplicate_collections(self):
        with self.assertRaisesRegex(ValueError, "countries must be an immutable tuple"):
            SourceCoverageQuery(countries=["Peru"], products=("Crude Fish Oil",))
        with self.assertRaisesRegex(ValueError, "evidence_types must be an immutable tuple"):
            SourceCoverageQuery(countries=("Peru",), products=("Crude Fish Oil",),
                                evidence_types=["official"])
        with self.assertRaisesRegex(ValueError, "source_ids must be an immutable tuple"):
            ResearchCoverageRequirement(
                geography_role=ResearchGeographyRole.SUPPLIER,
                country="Peru",
                query=SourceCoverageQuery(countries=("Peru",), products=("Crude Fish Oil",)),
                source_ids=[],
            )
        with self.assertRaisesRegex(ValueError, "source_ids must not contain duplicates"):
            ResearchCoverageRequirement(
                geography_role=ResearchGeographyRole.SUPPLIER,
                country="Peru",
                query=SourceCoverageQuery(countries=("Peru",), products=("Crude Fish Oil",)),
                source_ids=("SRC-1", "SRC-1"),
            )

    def test_plan_rejects_mutable_blocking_gaps(self):
        with self.assertRaisesRegex(ValueError, "blocking_gaps must be an immutable tuple"):
            self.builder.build(request(target_countries=()))
        base = self.builder.build(request(target_countries=()))
        with self.assertRaisesRegex(ValueError, "blocking_gaps must be an immutable tuple"):
            type(base)(
                request_id=base.request_id,
                request_version=base.request_version,
                scope=base.scope,
                product_name=base.product_name,
                requirements=base.requirements,
                blocking_gaps=["missing geography"],
            )

    def test_does_not_add_egypt_or_infer_activity_jurisdiction(self):
        plan = self.builder.build(request(supplier_countries=("Peru", "Morocco", "Mauritania")))
        self.assertEqual(
            {item.country for item in plan.requirements},
            {"China", "Peru", "Morocco", "Mauritania"},
        )
        self.assertNotIn("Egypt", {item.country for item in plan.requirements})


if __name__ == "__main__":
    unittest.main()
