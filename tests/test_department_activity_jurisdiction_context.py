"""Cross-department activity jurisdiction context acceptance cases."""
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from group_operating_systems.marketing.models import (
    CampaignChannel, CampaignPlan, MarketplaceListing,
)
from group_operating_systems.research.models import ResearchProject
from group_operating_systems.strategy.models import OpportunityRecord
from group_operating_systems.technology.models import TechnologyServiceRecord


class DepartmentActivityJurisdictionContextTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

    def test_marketing_campaign_defaults_to_egypt(self):
        record = CampaignPlan(
            "CMP-001", self.scope, "BRAND-001", "lead generation", "Egypt SMEs",
            CampaignChannel.ORGANIC_SOCIAL, "2026-12-01", "2026-12-31",
            Decimal("1000"), "EGP", "BUDGET-001", ("ASSET-001",),
            "EMP-MKT", "2026-11-28T10:00:00Z",
        )
        self.assertEqual(record.jurisdiction_context.country_codes, ("EG",))

    def test_marketplace_listing_defaults_to_egypt(self):
        record = MarketplaceListing(
            "LIST-001", self.scope, "local-marketplace", "BRAND-001", "PROD-001",
            "Product title", "Description", "category", Decimal("250"), "EGP",
            ("ASSET-001",), ("CLAIM-001",), "EMP-MKT", "2026-11-28T10:00:00Z",
        )
        self.assertEqual(record.jurisdiction_context.country_codes, ("EG",))

    def test_research_project_defaults_to_egypt(self):
        record = ResearchProject(
            "RSH-001", self.scope, "Egypt market study", "What is demand?",
            "investment decision", "industrial goods", "Egypt", "2026-01-01",
            "2026-12-31", "desk research", ("SRC-001",), "EMP-RES",
            "2026-11-28T10:00:00Z",
        )
        self.assertEqual(record.jurisdiction_context.country_codes, ("EG",))

    def test_opportunity_defaults_to_egypt(self):
        record = OpportunityRecord(
            "OPP-001", self.scope, "Egypt buyer opportunity", "industrial",
            "Egypt", "supply gap", "manufacturers", "sourcing service",
            ("SRC-001",), ("EVD-001",), Decimal("10000"), "EGP",
            "EMP-BD", "2026-11-28T10:00:00Z",
        )
        self.assertEqual(record.jurisdiction_context.country_codes, ("EG",))

    def test_technology_service_defaults_to_egypt(self):
        record = TechnologyServiceRecord(
            "SVC-001", self.scope, "Internal service", "Description", "EMP-TECH",
            "high", "confidential", (), "RUNBOOK-001", 60, 30,
            "EMP-TECH", "2026-11-28T10:00:00Z",
        )
        self.assertEqual(record.jurisdiction_context.country_codes, ("EG",))

    def test_explicit_cross_border_context_is_preserved_by_activity_records(self):
        context = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"), connection_type="campaign_targeting",
            evidence_refs=("campaign-brief:1",),
        )
        record = CampaignPlan(
            "CMP-XB", self.scope, "BRAND-001", "cross-border campaign", "Egypt and KSA",
            CampaignChannel.ORGANIC_SOCIAL, "2026-12-01", "2026-12-31",
            Decimal("1000"), "EGP", "BUDGET-001", ("ASSET-001",),
            "EMP-MKT", "2026-11-28T10:00:00Z", jurisdiction_context=context,
        )
        self.assertEqual(record.jurisdiction_context.country_codes, ("EG", "SA"))
        self.assertFalse(record.jurisdiction_context.is_determined)


if __name__ == "__main__":
    unittest.main()
