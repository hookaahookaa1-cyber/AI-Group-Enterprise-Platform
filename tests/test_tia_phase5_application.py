"""Foundation-integrated RFQ approval request and supplier offer intake tests."""

import sqlite3
from dataclasses import replace
import time
import unittest
from decimal import Decimal

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import (
    ApprovalAuthorityRule, Assignment, AssignmentStatus, AuthorityRuleStatus,
    Business, Company, Employee, Group, IdentityStatus, JobRole,
    PermissionDefinition, PermissionStatus, PrincipalIdentity,
    RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from tia.application import TIAApplication, TIAAuthorizationError
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository
from tia.discovery import DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.offers import (
    Offer, OfferIntakeService, OfferQualitySpec, SQLiteOfferRepository,
)
from tia.outreach import RFQDraft, RFQStatus, SQLiteRFQRepository
from tia.requests import BuyerMode, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest
from tia.verification import CounterpartyVerificationService, SQLiteVerificationRepository
from tia.website_intelligence import WebsiteInspectionService


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        return self.claims


class TIAOutreachOfferApplicationTests(unittest.TestCase):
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
        )
        for permission in permissions:
            self.foundation_repo.add_permission_definition(PermissionDefinition(
                permission, "TIA phase 5 permission", False, PermissionStatus.ACTIVE, "OWNER",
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
        self.foundation = FoundationApplication(
            self.foundation_repo,
            credential_verifier=StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "subject-001", "tia-api",
                now - 60, now + 3600, now - 30,
            )),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
        )
        self.foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-001", "PRINCIPAL-001", "EMP-001",
        ))
        self.context = self.foundation.authenticate("opaque-test-credential")

        self.request_repo = SQLiteTradeRequestRepository(self.connection)
        self.counterparty_repo = SQLiteCounterpartyRepository(self.connection)
        self.evidence_repo = SQLiteTIAEvidenceRepository(self.connection)
        self.discovery_repo = SQLiteDiscoveryRepository(self.connection)
        self.verification_repo = SQLiteVerificationRepository(self.connection)
        self.rfq_repo = SQLiteRFQRepository(self.connection)
        self.offer_repo = SQLiteOfferRepository(self.connection)
        self.offer_intake = OfferIntakeService(
            requests=self.request_repo,
            counterparties=self.counterparty_repo,
            evidence=self.evidence_repo,
            offers=self.offer_repo,
        )
        self.app = TIAApplication(
            self.foundation,
            trade_requests=self.request_repo,
            counterparties=self.counterparty_repo,
            evidence=self.evidence_repo,
            discovery=DiscoveryIngestionService(self.discovery_repo),
            verification=CounterpartyVerificationService(
                self.evidence_repo, self.verification_repo,
            ),
            website_inspection=WebsiteInspectionService(self.evidence_repo),
            rfqs=self.rfq_repo,
            offer_intake=self.offer_intake,
            offers=self.offer_repo,
        )

    def tearDown(self):
        self.connection.close()

    def create_base_records(self):
        request = TradeRequest(
            request_id="REQ-P5-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            title="Crude fish oil supply",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
            target_countries=("Peru",),
            annual_quantity_tonnes=Decimal("30000"),
            created_by="CALLER",
            created_at="2026-11-27T10:00:00Z",
        )
        request = self.app.create_trade_request_as(self.context, request)
        party = CounterpartyProfile(
            counterparty_id="CP-P5-001",
            scope=request.scope,
            legal_name="Pacific Marine Oils S.A.",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER,),
            source_refs=("https://supplier.example/profile",),
            website_url="https://supplier.example",
        )
        self.app.create_counterparty_as(self.context, party)
        evidence = EvidenceItem(
            evidence_id="EV-P5-001",
            scope=request.scope,
            subject_type="counterparty",
            subject_id=party.counterparty_id,
            claim_key="export_activity",
            source_url="https://supplier.example/exports",
            source_name="Supplier export page",
            collected_at="2026-11-27T10:10:00Z",
            observation="Supplier page lists export activity.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.app.add_evidence_as(self.context, evidence)
        return request, party, evidence

    def test_add_evidence_rejects_counterparty_with_same_business_but_wrong_group(self):
        request, party, _ = self.create_base_records()
        original_get = self.counterparty_repo.get
        self.counterparty_repo.get = lambda counterparty_id, *, business_id: replace(
            party, scope=Scope("GRP-OTHER", "CO-001", "BUS-TIA"),
        )
        evidence = EvidenceItem(
            evidence_id="EV-P5-WRONG-SUBJECT-SCOPE",
            scope=request.scope,
            subject_type="counterparty",
            subject_id=party.counterparty_id,
            claim_key="export_activity",
            source_url="https://supplier.example/capacity",
            source_name="Supplier capacity page",
            collected_at="2026-11-27T10:15:00Z",
            observation="Supplier page lists capacity.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        try:
            with self.assertRaisesRegex(
                TIAAuthorizationError,
                "exact Group/Company/Business scope",
            ):
                self.app.add_evidence_as(self.context, evidence)
        finally:
            self.counterparty_repo.get = original_get
        persisted = self.evidence_repo.list_for_subject(
            party.counterparty_id, business_id=request.scope.business_id,
            subject_type="counterparty",
        )
        self.assertNotIn(evidence.evidence_id, {item.evidence_id for item in persisted})

    def test_rfq_submission_creates_and_links_foundation_approval_request(self):
        request, party, _ = self.create_base_records()
        draft = RFQDraft(
            rfq_id="RFQ-P5-001",
            request_id=request.request_id,
            counterparty_id=party.counterparty_id,
            scope=request.scope,
            subject="Request for Quotation — Crude Fish Oil",
            body="Please provide your formal quotation, availability and supporting documents.",
            requested_quantity_tonnes=Decimal("1000"),
            requested_delivery_terms="CIF",
            destination_port="Shanghai",
            requested_documents=("COA", "Certificate of Origin"),
            open_questions=("Confirm TOTOX requirement before finalization.",),
            created_by="CALLER",
            created_at="2026-11-27T10:20:00Z",
        )
        created = self.app.create_rfq_as(self.context, draft)
        self.assertEqual(created.created_by, "EMP-001")
        submitted = self.app.submit_rfq_for_approval_as(
            self.context, rfq_id=created.rfq_id,
            business_id="BUS-TIA", occurred_at="2026-11-27T10:25:00Z",
        )
        self.assertEqual(submitted.status, RFQStatus.READY_FOR_APPROVAL)
        self.assertEqual(submitted.approval_request_id, "APR-RFQ-RFQ-P5-001")
        approval = self.foundation_repo.approval_requests[submitted.approval_request_id]
        self.assertEqual(approval.status.value, "submitted")
        self.assertEqual(approval.action, "tia.rfq.dispatch")
        self.assertEqual(
            self.app.submit_rfq_for_approval_as(
                self.context, rfq_id=created.rfq_id,
                business_id="BUS-TIA", occurred_at="2026-11-27T10:26:00Z",
            ),
            submitted,
        )

    def test_rfq_submission_fails_closed_without_owner_authority_rule(self):
        request, party, _ = self.create_base_records()
        draft = RFQDraft(
            rfq_id="RFQ-P5-002",
            request_id=request.request_id,
            counterparty_id=party.counterparty_id,
            scope=request.scope,
            subject="Request for Quotation",
            body="Please quote.",
            requested_quantity_tonnes=Decimal("500"),
            requested_delivery_terms="FOB",
            destination_port="Shanghai",
            requested_documents=("COA",),
            open_questions=(),
            created_by="CALLER",
            created_at="2026-11-27T10:20:00Z",
        )
        created = self.app.create_rfq_as(self.context, draft)
        self.foundation_repo.authority_rules.clear()
        with self.assertRaises(AccessDeniedError):
            self.app.submit_rfq_for_approval_as(
                self.context, rfq_id=created.rfq_id,
                business_id="BUS-TIA", occurred_at="2026-11-27T10:25:00Z",
            )
        self.assertEqual(
            self.rfq_repo.get_for_business("RFQ-P5-002", business_id="BUS-TIA").status,
            RFQStatus.DRAFT,
        )

    def test_offer_received_via_trusted_app_uses_authenticated_actor(self):
        request, party, evidence = self.create_base_records()
        item = Offer(
            offer_id="OFF-P5-001",
            request_id=request.request_id,
            counterparty_id=party.counterparty_id,
            scope=request.scope,
            source_reference="EMAIL-001",
            quoted_at="2026-11-27T10:30:00Z",
            price_per_tonne=Decimal("1250"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Shanghai",
            quality_specs=(OfferQualitySpec("EPA+DHA", "25", "%"),),
            source_evidence_ids=(evidence.evidence_id,),
            created_by="CALLER",
            created_at="2026-11-27T10:31:00Z",
        )
        received = self.app.receive_offer_as(self.context, item)
        self.assertEqual(received.created_by, "EMP-001")
        self.assertEqual(
            self.app.list_offers_as(
                self.context, request_id=request.request_id,
                business_id="BUS-TIA",
            ),
            (received,),
        )


if __name__ == "__main__":
    unittest.main()
