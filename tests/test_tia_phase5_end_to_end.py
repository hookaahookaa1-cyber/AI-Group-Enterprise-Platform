"""Integrated Phase 5 TIA RFQ, offer, analysis and risk-review acceptance scenario."""

import sqlite3
import time
import unittest
from decimal import Decimal

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    ApprovalAuthorityRule, Assignment, AssignmentStatus, AuthorityRuleStatus,
    Business, Company, Employee, Group, IdentityStatus, JobRole,
    PermissionDefinition, PermissionStatus, PrincipalIdentity,
    RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from tia.application import TIAApplication
from tia.analysis import (
    CommercialAnalysisService, CostComponent, LandedCostScenario,
    RiskDisposition, RiskFlag, RiskReviewService, RiskSeverity,
    SQLiteCommercialAnalysisRepository, SQLiteRiskReviewRepository,
)
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository
from tia.discovery import DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.offers import Offer, OfferIntakeService, OfferQualitySpec, SQLiteOfferRepository
from tia.outreach import RFQDraft, RFQStatus, SQLiteRFQRepository
from tia.requests import BuyerMode, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest
from tia.verification import CounterpartyVerificationService, SQLiteVerificationRepository
from tia.website_intelligence import WebsiteInspectionService


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        return self.claims


class TIAPhase5EndToEndTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.foundation_repo = InMemoryRegistryRepository()
        self.foundation_repo.add_group(Group("GRP-001", "AI Group"))
        self.foundation_repo.add_company(Company("CO-001", "GRP-001", "TIA Company"))
        self.foundation_repo.add_business(Business("BUS-TIA", "GRP-001", "CO-001", "TIA"))
        self.foundation_repo.add_employee(Employee("EMP-001", "TIA Operator"))
        self.foundation_repo.add_role(JobRole("ROLE-001", "TIA Operator", None))
        self.foundation_repo.add_identity(PrincipalIdentity(
            "PRINCIPAL-001", "EMP-001", status=IdentityStatus.ACTIVE,
        ))
        self.foundation_repo.add_assignment(Assignment(
            "ASG-001", "EMP-001", "ROLE-001",
            Scope("GRP-001", "CO-001", "BUS-TIA"), AssignmentStatus.ASSIGNED,
        ))
        permissions = (
            "tia.request.create", "tia.counterparty.create", "tia.evidence.add",
            "tia.rfq.create", "tia.rfq.submit", "tia.offer.receive", "tia.offer.read",
            "tia.analysis.run", "tia.risk.review",
        )
        for permission in permissions:
            self.foundation_repo.add_permission_definition(PermissionDefinition(
                permission, "TIA Phase 5 permission", False, PermissionStatus.ACTIVE, "OWNER",
            ))
            self.foundation_repo.add_role_permission(RolePermissionGrant(
                f"MAP-{permission}", "ROLE-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
            self.foundation_repo.add_scoped_grant(ScopedPermissionGrant(
                f"GRANT-{permission}", "EMP-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
        self.foundation_repo.add_permission_definition(PermissionDefinition(
            "tia.rfq.dispatch", "Owner-reserved authority to dispatch RFQs",
            True, PermissionStatus.ACTIVE, "OWNER",
        ))
        self.foundation_repo.add_authority_rule(ApprovalAuthorityRule(
            "AR-RFQ-001", "tia.rfq.dispatch", "business:BUS-TIA",
            "OWNER_ONLY", True, AuthorityRuleStatus.ACTIVE, "OWNER",
        ))
        now = int(time.time())
        foundation = FoundationApplication(
            self.foundation_repo,
            credential_verifier=StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "subject-001", "tia-api",
                now - 60, now + 3600, now - 30,
            )),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
        )
        foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-001", "PRINCIPAL-001", "EMP-001",
        ))
        self.context = foundation.authenticate("opaque-test-credential")

        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.discovery = SQLiteDiscoveryRepository(self.connection)
        self.verification = SQLiteVerificationRepository(self.connection)
        self.rfqs = SQLiteRFQRepository(self.connection)
        self.offers = SQLiteOfferRepository(self.connection)
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.risk_reviews = SQLiteRiskReviewRepository(self.connection)
        offer_intake = OfferIntakeService(
            requests=self.requests, counterparties=self.counterparties,
            evidence=self.evidence, offers=self.offers,
        )
        self.app = TIAApplication(
            foundation,
            trade_requests=self.requests,
            counterparties=self.counterparties,
            evidence=self.evidence,
            discovery=DiscoveryIngestionService(self.discovery),
            verification=CounterpartyVerificationService(self.evidence, self.verification),
            website_inspection=WebsiteInspectionService(self.evidence),
            rfqs=self.rfqs,
            offer_intake=offer_intake,
            offers=self.offers,
            commercial_analysis=CommercialAnalysisService(
                offers=self.offers, analyses=self.analyses,
            ),
            risk_reviews=RiskReviewService(
                offers=self.offers, evidence=self.evidence, reviews=self.risk_reviews,
            ),
        )

    def tearDown(self):
        self.connection.close()

    def test_rfqdraft_approval_offer_analysis_and_risk_review_flow(self):
        scope = Scope("GRP-001", "CO-001", "BUS-TIA")
        request = self.app.create_trade_request_as(self.context, TradeRequest(
            request_id="REQ-P5-E2E-001",
            scope=scope,
            title="Crude Fish Oil — Food-Grade Raw Material",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(
                "Crude Fish Oil", "Food-grade raw material",
                epa_dha_min_pct=Decimal("25"),
                ffa_max_pct=Decimal("10"),
            ),
            target_countries=("Peru", "Morocco", "Mauritania"),
            annual_quantity_tonnes=Decimal("30000"),
            trial_lot_min_tonnes=Decimal("500"),
            trial_lot_max_tonnes=Decimal("1000"),
            destination_ports=("Shenzhen", "Shanghai"),
            open_questions=("Confirm buyer's TOTOX requirement.",),
            created_by="CALLER",
            created_at="2026-11-27T13:00:00Z",
        ))
        counterparty = CounterpartyProfile(
            counterparty_id="CP-P5-E2E-001",
            scope=scope,
            legal_name="Pacific Marine Oils S.A.",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
            source_refs=("https://supplier.example/profile",),
            website_url="https://supplier.example",
        )
        self.app.create_counterparty_as(self.context, counterparty)
        evidence = EvidenceItem(
            evidence_id="EV-P5-E2E-001",
            scope=scope,
            subject_type="counterparty",
            subject_id=counterparty.counterparty_id,
            claim_key="export_activity",
            source_url="https://supplier.example/exports",
            source_name="Supplier export page",
            collected_at="2026-11-27T13:05:00Z",
            observation="The company website lists export activity.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.app.add_evidence_as(self.context, evidence)

        rfq = self.app.create_rfq_as(self.context, RFQDraft(
            rfq_id="RFQ-P5-E2E-001",
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=scope,
            subject="Request for Quotation — Crude Fish Oil",
            body="Please provide a formal quote, available quantity, lead time and supporting documents.",
            requested_quantity_tonnes=Decimal("1000"),
            requested_delivery_terms="CIF",
            destination_port="Shanghai",
            requested_documents=("COA", "Certificate of Origin", "Packing List"),
            open_questions=("Confirm TOTOX with buyer before final specification.",),
            created_by="CALLER",
            created_at="2026-11-27T13:10:00Z",
        ))
        submitted_rfq = self.app.submit_rfq_for_approval_as(
            self.context, rfq_id=rfq.rfq_id, business_id="BUS-TIA",
            occurred_at="2026-11-27T13:12:00Z",
        )
        self.assertEqual(submitted_rfq.status, RFQStatus.READY_FOR_APPROVAL)
        approval = self.foundation_repo.approval_requests[submitted_rfq.approval_request_id]
        self.assertEqual(approval.status.value, "submitted")

        offer = self.app.receive_offer_as(self.context, Offer(
            offer_id="OFF-P5-E2E-001",
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=scope,
            source_reference="INBOUND-EMAIL-001",
            quoted_at="2026-11-27T13:20:00Z",
            price_per_tonne=Decimal("1250"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Shanghai",
            quality_specs=(
                OfferQualitySpec("EPA+DHA", "25", "%"),
                OfferQualitySpec("FFA", "10", "%"),
            ),
            source_evidence_ids=(evidence.evidence_id,),
            created_by="CALLER",
            created_at="2026-11-27T13:21:00Z",
            original_price_text="USD 1,250 per tonne CIF Shanghai",
            open_questions=("Confirm offer validity and payment terms.",),
        ))

        analysis = self.app.analyze_offers_as(
            self.context,
            scenarios=(LandedCostScenario(
                offer=offer,
                base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="CALLER",
                analyzed_at="CALLER",
                selling_price_per_tonne=Decimal("1600"),
                selling_price_currency="USD",
                selling_price_fx_rate_to_base=Decimal("1"),
                assumptions=("Analyst-supplied FX rate.",),
                excluded_costs=("Customs and inland delivery excluded pending data.",),
            ),),
            analyzed_at="2026-11-27T13:30:00Z",
        )
        self.assertEqual(analysis.analyst_id, "EMP-001")
        self.assertEqual(analysis.results[0].total_landed_cost_per_tonne, Decimal("1370"))
        self.assertEqual(analysis.results[0].gross_margin_per_tonne, Decimal("230"))

        risk = self.app.record_offer_risk_review_as(
            self.context,
            offer_id=offer.offer_id,
            business_id="BUS-TIA",
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Independent corroboration of export activity is still required.",
            flags=(RiskFlag(
                risk_key="export_activity",
                severity=RiskSeverity.MEDIUM,
                rationale="Website statement is not independent corroboration.",
                evidence_ids=(evidence.evidence_id,),
                mitigation="Request shipment or official registry evidence.",
            ),),
            reviewed_at="2026-11-27T13:35:00Z",
        )
        self.assertEqual(risk.reviewer_id, "EMP-001")
        self.assertEqual(risk.disposition, RiskDisposition.HOLD_FOR_CLARIFICATION)
        self.assertEqual(
            self.analyses.get_for_business(analysis.analysis_id, business_id="BUS-TIA"),
            analysis,
        )
        self.assertEqual(
            self.risk_reviews.list_for_offer(offer.offer_id, business_id="BUS-TIA"),
            (risk,),
        )
        actions = {event.action for event in self.foundation_repo.audit_events}
        self.assertTrue({
            "tia.request.create", "tia.counterparty.create", "tia.evidence.add",
            "tia.rfq.create", "tia.rfq.submit_for_approval",
            "tia.offer.receive", "tia.analysis.run", "tia.risk.review",
        }.issubset(actions))


if __name__ == "__main__":
    unittest.main()
