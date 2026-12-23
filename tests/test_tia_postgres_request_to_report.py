"""Disposable PostgreSQL TIA request-to-report business-domain vertical slice.

The test exercises the composed PostgreSQL repositories and services. It does
not claim HTTP/Foundation authentication or production RLS acceptance.
"""
from __future__ import annotations
import os
import unittest
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from tia.analysis import CostComponent, LandedCostScenario, RiskDisposition, RiskFlag, RiskSeverity
from tia.companies import CounterpartyProfile, CounterpartyRole
from tia.discovery import CandidateSeed
from tia.evidence import EvidenceItem, EvidencePolarity
from tia.offers import Offer
from tia.outreach import RFQDraft
from tia.requests import BuyerMode, ProductRequirements, TradeRequest, TradeRequestLifecycle, TradeRequestStatus
from tia.verification import VerificationOutcome
from tia.postgres_migrations import apply_tia_business_postgres_migrations

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires disposable PostgreSQL 17 and AI_GROUP_POSTGRES_DSN")
class TIARequestToReportPostgreSQLVerticalSliceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = "tia_request_report_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{cls.schema}"')
        cls.connection = psycopg.connect(DSN)
        cls.connection.execute(f'SET search_path TO "{cls.schema}"')
        cls.connection.commit()
        apply_tia_business_postgres_migrations(cls.connection)
        cls.connection.commit()
        # This minimal fixture proves connection-bound business composition only.
        # It deliberately does not impersonate Foundation authentication.
        foundation = SimpleNamespace(repository=SimpleNamespace(connection=cls.connection))
        from tia.postgres_runtime import build_postgres_tia_composition
        cls.composition = build_postgres_tia_composition(
            cls.connection, foundation_application=foundation,
        )

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{cls.schema}" CASCADE')

    def test_request_discovery_evidence_verification_rfq_offer_analysis_risk_report(self):
        app = self.composition.tia_application
        repos = self.composition.repositories
        scope = Scope("GRP-PG-E2E", "CO-PG-E2E", "BUS-PG-E2E")
        now = "2026-12-22T10:00:00Z"

        request = TradeRequest(
            request_id="REQ-PG-E2E-001", scope=scope,
            title="Crude fish oil supplier qualification",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
            target_countries=("Peru",), annual_quantity_tonnes=Decimal("12000"),
            open_questions=("Confirm buyer TOTOX requirement.",),
            created_by="TEST-OWNER", created_at=now,
        )
        repos["trade_requests"].create(request)
        ready = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="TEST-OWNER", occurred_at=now,
        )
        repos["trade_requests"].save(ready, expected_version=request.version)
        discovering = TradeRequestLifecycle.transition(
            ready, target=TradeRequestStatus.IN_DISCOVERY,
            actor_id="TEST-OWNER", occurred_at=now,
        )
        repos["trade_requests"].save(discovering, expected_version=ready.version)

        class DiscoveryFixture:
            def discover(self, _request):
                return (CandidateSeed(
                    legal_name="Pacific Marine Oils S.A.", country="Peru",
                    roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
                    source_url="https://directory.example.test/pacific",
                    source_name="Synthetic acceptance directory",
                    discovered_at=now, website_url="https://supplier.example.test",
                ),)

        discovery_result = app.discovery.run(discovering, DiscoveryFixture())
        self.assertEqual(discovery_result.accepted_count, 1)
        candidate = repos["discovery"].list_for_request(
            request.request_id, business_id=scope.business_id,
        )[0]
        counterparty = CounterpartyProfile(
            counterparty_id="CP-PG-E2E-001", scope=scope,
            legal_name=candidate.legal_name, country=candidate.country,
            roles=candidate.roles, source_refs=(candidate.source_url,),
            website_url=candidate.website_url,
        )
        repos["counterparties"].create(counterparty)

        evidence = EvidenceItem(
            evidence_id="EV-PG-E2E-001", scope=scope,
            subject_type="counterparty", subject_id=counterparty.counterparty_id,
            claim_key="export_activity",
            source_url="https://supplier.example.test/exports",
            source_name="Synthetic supplier page fixture", collected_at=now,
            observation="Fixture statement: supplier website lists export activity.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        repos["evidence"].add_evidence(evidence)
        check = app.verification.record(
            business_id=scope.business_id, group_id=scope.group_id,
            counterparty_id=counterparty.counterparty_id,
            criterion_key="export_activity", outcome=VerificationOutcome.CONFIRMED,
            evidence_ids=(evidence.evidence_id,),
            rationale="Synthetic fixture only; independent corroboration remains open.",
            reviewed_by="TEST-OWNER", reviewed_at=now, scope=scope,
        )

        rfq = RFQDraft(
            rfq_id="RFQ-PG-E2E-001", request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id, scope=scope,
            subject="Request for quotation — crude fish oil",
            body="Please provide formal price, available quantity, lead time and supporting documents.",
            requested_quantity_tonnes=Decimal("500"),
            requested_delivery_terms="CIF", destination_port="Shanghai",
            requested_documents=("COA", "Certificate of Origin"),
            open_questions=("Confirm offer validity and payment terms.",),
            created_by="TEST-OWNER", created_at=now,
        )
        repos["rfqs"].create(rfq)

        offer = Offer(
            offer_id="OFF-PG-E2E-001", request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id, scope=scope,
            source_reference="SYNTHETIC-INBOUND-001", quoted_at=now,
            price_per_tonne=Decimal("1250"), currency="USD",
            quantity_min_tonnes=Decimal("500"), quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF", delivery_port="Shanghai", quality_specs=(),
            source_evidence_ids=(evidence.evidence_id,),
            created_by="TEST-OWNER", created_at=now,
            open_questions=("Confirm payment terms and quote validity.",),
        )
        stored_offer = app.offer_intake.receive(offer)
        analysis = app.commercial_analysis.analyze(
            (LandedCostScenario(
                offer=stored_offer, base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance", "customs", "inland_delivery"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="TEST-OWNER", analyzed_at=now,
                assumptions=("Synthetic test inputs; not a market quote.",),
                excluded_costs=("Customs, tax and inland delivery not supplied.",),
            ),),
            analyst_id="TEST-OWNER", analyzed_at=now,
        )
        self.assertFalse(analysis.ranking_complete)

        risk = app.risk_reviews.record(
            offer_id=offer.offer_id, business_id=scope.business_id,
            reviewer_id="TEST-OWNER", reviewed_at=now,
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Synthetic evidence is not independent supplier corroboration.",
            flags=(RiskFlag(
                risk_key="export_activity", severity=RiskSeverity.MEDIUM,
                rationale="Supplier statement requires independent corroboration.",
                evidence_ids=(evidence.evidence_id,),
                mitigation="Obtain independent registry or shipment evidence.",
            ),),
        )
        report = app.reporting.generate(
            request_id=request.request_id, business_id=scope.business_id,
            generated_by="TEST-OWNER", generated_at=now,
        )
        persisted = repos["reports"].get_for_business(
            report.report_id, business_id=scope.business_id,
        )
        self.assertEqual(persisted, report)
        self.assertEqual(report.discovery_candidate_ids, (candidate.candidate_id,))
        self.assertEqual(report.counterparty_ids, (counterparty.counterparty_id,))
        self.assertEqual(report.verification_check_ids, (check.check_id,))
        self.assertEqual(report.rfq_ids, (rfq.rfq_id,))
        self.assertEqual(report.offer_ids, (offer.offer_id,))
        self.assertEqual(report.analysis_ids, (analysis.analysis_id,))
        self.assertEqual(report.risk_review_ids, (risk.review_id,))
        self.assertEqual(report.evidence_ids, (evidence.evidence_id,))
        self.assertIn("Confirm buyer TOTOX requirement.", report.open_items)
        self.assertIn("Confirm offer validity and payment terms.", report.open_items)
        self.assertIn("No offer is accepted", report.markdown)
        self.assertIn("Synthetic acceptance directory", report.markdown)
        self.assertIn("Synthetic fixture only", report.markdown)
        self.assertIn("ranking complete: False", report.markdown)
        self.assertIn("missing: customs, inland_delivery", report.markdown)


if __name__ == "__main__":
    unittest.main()
