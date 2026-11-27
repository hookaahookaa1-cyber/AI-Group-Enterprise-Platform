"""Trusted, Business-scoped TIA report generation application tests."""

import sqlite3
import time
import unittest
from decimal import Decimal

from group_foundation.application import FoundationApplication
from group_foundation.errors import RecordNotFoundError
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PermissionDefinition, PermissionStatus,
    PrincipalIdentity, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from tia.application import TIAApplication
from tia.analysis import (
    CommercialAnalysisService, RiskReviewService,
    SQLiteCommercialAnalysisRepository, SQLiteRiskReviewRepository,
)
from tia.companies import SQLiteCounterpartyRepository
from tia.discovery import DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import SQLiteTIAEvidenceRepository
from tia.offers import OfferIntakeService, SQLiteOfferRepository
from tia.outreach import SQLiteRFQRepository
from tia.reporting import TIAReportService, SQLiteTIAReportRepository
from tia.requests import BuyerMode, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest
from tia.verification import CounterpartyVerificationService, SQLiteVerificationRepository
from tia.website_intelligence import WebsiteInspectionService


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        return self.claims


class TIAReportingApplicationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        foundation_repo = InMemoryRegistryRepository()
        foundation_repo.add_group(Group("GRP-001", "AI Group"))
        foundation_repo.add_company(Company("CO-001", "GRP-001", "TIA Company"))
        foundation_repo.add_business(Business("BUS-TIA", "GRP-001", "CO-001", "TIA"))
        foundation_repo.add_employee(Employee("EMP-001", "TIA Operator"))
        foundation_repo.add_role(JobRole("ROLE-001", "TIA Operator", None))
        foundation_repo.add_identity(PrincipalIdentity(
            "PRINCIPAL-001", "EMP-001", status=IdentityStatus.ACTIVE,
        ))
        foundation_repo.add_assignment(Assignment(
            "ASG-001", "EMP-001", "ROLE-001",
            Scope("GRP-001", "CO-001", "BUS-TIA"), AssignmentStatus.ASSIGNED,
        ))
        permission = "tia.report.generate"
        foundation_repo.add_permission_definition(PermissionDefinition(
            permission, "Generate TIA reports", False, PermissionStatus.ACTIVE, "OWNER",
        ))
        foundation_repo.add_role_permission(RolePermissionGrant(
            "MAP-REPORT", "ROLE-001", permission,
            Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
        ))
        foundation_repo.add_scoped_grant(ScopedPermissionGrant(
            "GRANT-REPORT", "EMP-001", permission,
            Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
        ))
        now = int(time.time())
        foundation = FoundationApplication(
            foundation_repo,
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
        self.verifications = SQLiteVerificationRepository(self.connection)
        self.offers = SQLiteOfferRepository(self.connection)
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.risks = SQLiteRiskReviewRepository(self.connection)
        self.rfqs = SQLiteRFQRepository(self.connection)
        self.reports = SQLiteTIAReportRepository(self.connection)
        report_service = TIAReportService(
            requests=self.requests, discovery=self.discovery,
            counterparties=self.counterparties, evidence=self.evidence,
            verifications=self.verifications, offers=self.offers,
            analyses=self.analyses, risk_reviews=self.risks,
            rfqs=self.rfqs, reports=self.reports,
        )
        offer_intake = OfferIntakeService(
            requests=self.requests, counterparties=self.counterparties,
            evidence=self.evidence, offers=self.offers,
        )
        self.foundation_repo = foundation_repo
        self.app = TIAApplication(
            foundation,
            trade_requests=self.requests,
            counterparties=self.counterparties,
            evidence=self.evidence,
            discovery=DiscoveryIngestionService(self.discovery),
            verification=CounterpartyVerificationService(self.evidence, self.verifications),
            website_inspection=WebsiteInspectionService(self.evidence),
            rfqs=self.rfqs,
            offer_intake=offer_intake,
            offers=self.offers,
            commercial_analysis=CommercialAnalysisService(
                offers=self.offers, analyses=self.analyses,
            ),
            risk_reviews=RiskReviewService(
                offers=self.offers, evidence=self.evidence, reviews=self.risks,
            ),
            reporting=report_service,
        )
        self.requests.create(TradeRequest(
            request_id="REQ-REPORT-APP-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            title="Crude Fish Oil Supply",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
            target_countries=("Peru",),
            annual_quantity_tonnes=Decimal("30000"),
            open_questions=("Confirm buyer quality clarifications.",),
            created_by="EMP-001",
            created_at="2026-11-27T15:00:00Z",
        ))

    def tearDown(self):
        self.connection.close()

    def test_report_generation_uses_trusted_actor_and_business_permission(self):
        report = self.app.generate_report_as(
            self.context,
            request_id="REQ-REPORT-APP-001",
            business_id="BUS-TIA",
            generated_at="2026-11-27T15:10:00Z",
        )
        self.assertEqual(report.generated_by, "EMP-001")
        self.assertIn("Crude Fish Oil Supply", report.markdown)
        self.assertIn("Confirm buyer quality clarifications.", report.open_items)
        self.assertEqual(
            self.reports.get_for_business(report.report_id, business_id="BUS-TIA"),
            report,
        )
        self.assertIn(
            "tia.report.generate",
            {event.action for event in self.foundation_repo.audit_events},
        )

    def test_report_cannot_be_generated_for_another_business(self):
        with self.assertRaises(RecordNotFoundError):
            self.app.generate_report_as(
                self.context,
                request_id="REQ-REPORT-APP-001",
                business_id="BUS-OTHER",
                generated_at="2026-11-27T15:10:00Z",
            )


if __name__ == "__main__":
    unittest.main()
