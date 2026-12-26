"""Evidence-led TIA Research Desk orchestration tests."""
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from tia.discovery.country_map import (
    CountryLocalizedName, CountryMarketSignal, ExplicitCountryConstraint,
)
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.discovery.research_desk import (
    CountryMarketEvidenceBundle, build_tia_research_desk_plan,
    country_market_evidence_bundles_from_d03,
    TIAResearchDeskInputs, TIAResearchDeskService,
)
from tia.discovery.country_evidence import (
    CountryMarketRoleClaimDraft, serialize_country_market_role_claim,
)
from tia.requests.models import (
    BuyerMode, ProductRequirements, TradeRequest, TradeRequestStatus,
)
from tests.test_tia_country_evidence_projection import NOW, SCOPE, records


def request(*, scope=SCOPE, version=4):
    return TradeRequest(
        request_id="REQ-RESEARCH-DESK",
        scope=scope,
        title="Source fresh apples",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements(
            product_name="Fresh apples",
            grade_or_intended_use="Premium export grade",
            other_requirements=("No bruising", "Cold-chain suitable"),
        ),
        target_countries=("Egypt",),
        status=TradeRequestStatus.IN_DISCOVERY,
        version=version,
        created_by="EMP-OWNER",
        created_at="2026-12-20T10:00:00Z",
    )


def localized_terms():
    return (
        LocalizedQueryTerms(
            language="pl",
            product_terms=("jabłka",),
            supplier_terms=("producent", "eksporter"),
            source_category_terms=(
                ("business_registry", ("rejestr firm",)),
                ("producer_packer_exporter", ("eksporter owoców",)),
            ),
        ),
    )


class TIAResearchDeskOrchestratorTests(unittest.TestCase):
    def test_builds_country_map_and_search_queries_even_with_zero_catalogue_targets(self):
        source, evidence, finding, claim = records()
        bundle = CountryMarketEvidenceBundle(claim, source, evidence, finding)
        hypothesis = CountryMarketSignal(
            product_key="fresh-apples", country_code="IT", country_name="Italy",
            role="production", evidence_state="AI_INFERRED",
            rationale="Unverified market hypothesis",
        )
        plan = build_tia_research_desk_plan(
            request(),
            product_key="fresh-apples",
            now=NOW,
            explicit_constraints=(
                ExplicitCountryConstraint(
                    "EG", "Egypt", "destination", "User specified destination",
                ),
            ),
            country_market_evidence=(bundle,),
            exploratory_signals=(hypothesis,),
            localized_terms=localized_terms(),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry", "producer_packer_exporter"),
            localized_country_names=(
                CountryLocalizedName("PL", "pl", "Polska"),
                CountryLocalizedName("EG", "pl", "Egipt"),
            ),
            catalogue_profiles=(),
            catalogue_sources=(),
        )
        self.assertEqual(plan.disposition, "READY")
        self.assertEqual(plan.adaptive_country_map.selected_count, 2)
        self.assertEqual(plan.adaptive_country_map.exploratory_count, 1)
        self.assertEqual(plan.query_count, 4)
        self.assertEqual(plan.source_target_count, 0)
        self.assertEqual(plan.coverage_denominator, 4)
        self.assertEqual(plan.uncovered_cells, 4)
        self.assertEqual(plan.query_handoff.catalogue_covered_query_cell_count, 0)
        roles = {(item.country_code, item.country_role) for item in plan.discovery_plan.coverage}
        self.assertEqual(
            roles,
            {("PL", "production"), ("EG", "destination")},
        )
        self.assertIn("grade or intended use: Premium export grade", plan.specification_terms)
        self.assertIn("No bruising", plan.specification_terms)
        self.assertTrue(all(query.language == "pl" for query in plan.query_handoff.query_plan.queries))

    def test_tia_research_desk_service_uses_trusted_inputs_provider(self):
        source, evidence, finding, claim = records()
        inputs = TIAResearchDeskInputs(
            product_key="fresh-apples",
            explicit_constraints=(
                ExplicitCountryConstraint(
                    "EG", "Egypt", "destination", "User specified destination",
                ),
            ),
            country_market_evidence=(
                CountryMarketEvidenceBundle(claim, source, evidence, finding),
            ),
            exploratory_signals=(),
            localized_terms=localized_terms(),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry", "producer_packer_exporter"),
            localized_country_names=(
                CountryLocalizedName("PL", "pl", "Polska"),
                CountryLocalizedName("EG", "pl", "Egipt"),
            ),
            catalogue_profiles=(),
            catalogue_sources=(),
        )

        class InputsProvider:
            def __init__(self):
                self.calls = []
            def load(self, supplied_request, *, now):
                self.calls.append((supplied_request, now))
                return inputs

        provider = InputsProvider()
        service = TIAResearchDeskService(provider)
        current_request = request()
        plan = service.plan(current_request, now=NOW)
        self.assertIs(provider.calls[0][0], current_request)
        self.assertEqual(provider.calls[0][1], NOW)
        self.assertEqual(plan.disposition, "READY")
        self.assertEqual(plan.query_count, 4)
        self.assertEqual(plan.source_target_count, 0)

    def test_d03_reviewed_findings_join_only_exact_source_and_evidence_versions(self):
        source, evidence, finding, _ = records()
        payload = CountryMarketRoleClaimDraft(
            product_key="fresh-apples", country_code="PL", country_name="Poland",
            role="production", evidence_state="SOURCE_VERIFIED",
            evidence_id=evidence.evidence_id, evidence_version=evidence.version,
            source_id=source.source_id, source_version=source.source_version,
            observed_at=NOW, expires_at="2027-01-12T00:00:00Z",
            rationale="Reviewed official registry claim",
        )
        structured_finding = replace(
            finding, claim=serialize_country_market_role_claim(payload),
        )
        bundles = country_market_evidence_bundles_from_d03(
            (structured_finding,), sources=(source,), evidence=(evidence,),
        )
        self.assertEqual(len(bundles), 1)
        self.assertEqual(bundles[0].claim.product_key, "fresh-apples")
        self.assertEqual(bundles[0].finding.finding_id, finding.finding_id)

    def test_d03_reviewed_findings_fail_closed_when_exact_source_or_evidence_is_missing(self):
        source, evidence, finding, _ = records()
        payload = CountryMarketRoleClaimDraft(
            product_key="fresh-apples", country_code="PL", country_name="Poland",
            role="production", evidence_state="SOURCE_VERIFIED",
            evidence_id=evidence.evidence_id, evidence_version=evidence.version,
            source_id=source.source_id, source_version=source.source_version,
            observed_at=NOW, expires_at="2027-01-12T00:00:00Z",
            rationale="Reviewed official registry claim",
        )
        structured_finding = replace(
            finding, claim=serialize_country_market_role_claim(payload),
        )
        with self.assertRaisesRegex(ValueError, "missing exact D03"):
            country_market_evidence_bundles_from_d03(
                (structured_finding,), sources=(), evidence=(evidence,),
            )
        with self.assertRaisesRegex(ValueError, "missing exact D03"):
            country_market_evidence_bundles_from_d03(
                (structured_finding,), sources=(source,), evidence=(),
            )

    def test_ai_inferred_hypotheses_never_create_a_search_frontier_alone(self):
        hypothesis = CountryMarketSignal(
            product_key="fresh-apples", country_code="IT", country_name="Italy",
            role="production", evidence_state="AI_INFERRED",
            rationale="Model hypothesis only",
        )
        plan = build_tia_research_desk_plan(
            request(), product_key="fresh-apples", now=NOW,
            exploratory_signals=(hypothesis,),
            localized_terms=localized_terms(),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry", "producer_packer_exporter"),
        )
        self.assertEqual(plan.disposition, "NO_SELECTED_COUNTRY_ROLES")
        self.assertEqual(plan.adaptive_country_map.exploratory_count, 1)
        self.assertIsNone(plan.discovery_plan)
        self.assertIsNone(plan.query_handoff)
        self.assertEqual(plan.query_count, 0)

    def test_rejects_caller_asserted_verified_signal_without_d03_record_bundle(self):
        forged = CountryMarketSignal(
            product_key="fresh-apples", country_code="IT", country_name="Italy",
            role="production", evidence_state="SOURCE_VERIFIED",
            rationale="Caller says this is verified",
            evidence_ref="fake-evidence", source_id="fake-source",
            source_version=1, observed_at=NOW, expires_at="2027-01-20T00:00:00Z",
        )
        with self.assertRaisesRegex(ValueError, "cannot claim SOURCE_VERIFIED"):
            build_tia_research_desk_plan(
                request(), product_key="fresh-apples", now=NOW,
                exploratory_signals=(forged,),
                localized_terms=localized_terms(),
                commodity_categories=("fresh_fruit",),
                source_categories=("business_registry", "producer_packer_exporter"),
            )

    def test_rejects_d03_country_evidence_outside_request_scope(self):
        other_scope = Scope("other-group", company_id="other-company", business_id="other-business")
        source, evidence, finding, claim = records(scope=other_scope)
        with self.assertRaisesRegex(ValueError, "outside the exact TradeRequest"):
            build_tia_research_desk_plan(
                request(), product_key="fresh-apples", now=NOW,
                country_market_evidence=(CountryMarketEvidenceBundle(
                    claim, source, evidence, finding,
                ),),
                localized_terms=localized_terms(),
                commodity_categories=("fresh_fruit",),
                source_categories=("business_registry", "producer_packer_exporter"),
            )

    def test_rejects_stale_trade_request_lifecycle(self):
        draft = request()
        from dataclasses import replace
        draft = replace(draft, status=TradeRequestStatus.DRAFT)
        with self.assertRaisesRegex(ValueError, "IN_DISCOVERY"):
            build_tia_research_desk_plan(
                draft, product_key="fresh-apples", now=NOW,
                explicit_constraints=(ExplicitCountryConstraint(
                    "EG", "Egypt", "destination", "User specified destination",
                ),),
                localized_terms=localized_terms(),
                commodity_categories=("fresh_fruit",),
                source_categories=("business_registry", "producer_packer_exporter"),
            )


if __name__ == "__main__":
    unittest.main()
