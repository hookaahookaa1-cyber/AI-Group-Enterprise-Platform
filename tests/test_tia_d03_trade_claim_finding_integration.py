"""Integration tests for TIA trade claims against the real D03 application service.

The shared D03 acceptance fixture exercises trusted context, authorization,
project/scope checks, verified-evidence requirements, repository persistence,
audit, and the separate reviewer lifecycle. No fake create_finding service is
used in this module.
"""
import hashlib
import unittest
from decimal import Decimal

from group_operating_systems.research.models import (
    ResearchEvidence,
    ResearchEvidenceStatus,
    ResearchFindingStatus,
)
from group_operating_systems.research.service import ResearchServiceError
from test_research_intelligence_workflows import (
    ResearchIntelligenceAcceptanceTests,
    _actor,
)
from tia.discovery.d03_trade_claim_finding import (
    TradeClaimDraft,
    create_d03_trade_claim_finding,
)


class TIAClaimD03IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = ResearchIntelligenceAcceptanceTests()
        self.fixture.setUp()

    def tearDown(self):
        self.fixture.tearDown()

    def test_tia_claim_uses_real_d03_verified_evidence_and_review_lifecycle(self):
        fixture = self.fixture
        fixture.prepare_report()

        draft = TradeClaimDraft(
            claim="The supplier operates an apple packing facility in Poland.",
            claim_type="supplier_capability",
            evidence_refs=("EVD-001",),
            confidence=Decimal("0.72"),
            confidence_rationale="One current company-primary source supports the claim.",
            limitations="Facility activity and current available capacity are not independently confirmed.",
            prepared_by="EMP-RESEARCHER",
            created_at="2026-11-28T13:00:00Z",
        )
        created = create_d03_trade_claim_finding(
            fixture.service,
            _actor("EMP-RESEARCHER", "p-research"),
            draft,
            finding_id="FND-TIA-001",
            project_id="PROJ-001",
            scope=fixture.scope,
            correlation_id="tia-d03-claim-integration-001",
        )

        persisted = fixture.repo.get("finding", "FND-TIA-001")
        self.assertEqual(created, persisted)
        self.assertEqual(persisted.status, ResearchFindingStatus.DRAFT)
        self.assertEqual(persisted.evidence_refs, ("EVD-001",))
        self.assertIsNone(persisted.reviewed_by)
        create_event = next(
            event for event in fixture.audit.events
            if event.get("record_id") == "FND-TIA-001"
            and event.get("action") == "finding.created"
        )
        self.assertEqual(create_event["correlation_id"], "tia-d03-claim-integration-001")

        with self.assertRaises(ResearchServiceError):
            fixture.service.review_finding(
                _actor("EMP-RESEARCHER", "p-research"),
                "FND-TIA-001",
                correlation_id="tia-d03-self-review-denied-001",
            )
        with self.assertRaises(ResearchServiceError):
            fixture.service.review_finding(
                _actor("EMP-OTHER", "p-other"),
                "FND-TIA-001",
                correlation_id="tia-d03-unqualified-reviewer-denied-001",
            )

        reviewed = fixture.service.review_finding(
            _actor("EMP-REVIEWER", "p-reviewer"),
            "FND-TIA-001",
            correlation_id="tia-d03-claim-review-001",
        )
        self.assertEqual(reviewed.status, ResearchFindingStatus.REVIEWED)
        self.assertEqual(reviewed.reviewed_by, "EMP-REVIEWER")
        review_event = next(
            event for event in fixture.audit.events
            if event.get("record_id") == "FND-TIA-001"
            and event.get("action") == "finding.reviewed"
        )
        self.assertEqual(review_event["correlation_id"], "tia-d03-claim-review-001")

    def test_real_d03_service_rejects_tia_claim_with_unverified_evidence(self):
        fixture = self.fixture
        fixture.prepare_report()

        payload = fixture.service.document_storage_verifier.payload
        unverified = ResearchEvidence(
            "EVD-TIA-UNVERIFIED",
            "PROJ-001",
            "SRC-001",
            fixture.scope,
            "https://registry.example.invalid/entity/unverified",
            "Official registry",
            "Unreviewed company record",
            "2026-10-01",
            "2026-11-28T13:00:00Z",
            "object://verified/evidence/tia-unverified",
            hashlib.sha256(payload).hexdigest(),
            "registry-2026-10",
            "manual_reference_capture",
            "EMP-RESEARCHER",
        )
        captured = fixture.service.capture_evidence(
            _actor("EMP-RESEARCHER", "p-research"),
            unverified,
            correlation_id="tia-d03-unverified-capture-001",
        )
        self.assertEqual(captured.status, ResearchEvidenceStatus.CAPTURED)

        draft = TradeClaimDraft(
            claim="The supplier operates an apple packing facility in Poland.",
            claim_type="supplier_capability",
            evidence_refs=("EVD-TIA-UNVERIFIED",),
            confidence=Decimal("0.72"),
            confidence_rationale="A captured company-primary page appears relevant.",
            limitations="The captured evidence has not passed D03 verification.",
            prepared_by="EMP-RESEARCHER",
            created_at="2026-11-28T13:05:00Z",
        )
        with self.assertRaises(ResearchServiceError):
            create_d03_trade_claim_finding(
                fixture.service,
                _actor("EMP-RESEARCHER", "p-research"),
                draft,
                finding_id="FND-TIA-REJECTED",
                project_id="PROJ-001",
                scope=fixture.scope,
                correlation_id="tia-d03-claim-unverified-001",
            )
        self.assertNotIn(
            "FND-TIA-REJECTED",
            {
                item.finding_id
                for item in fixture.repo.list_for_scope("finding", fixture.scope)
            },
        )


    def test_real_d03_service_rejects_preparer_identity_mismatch(self):
        fixture = self.fixture
        fixture.prepare_report()
        draft = TradeClaimDraft(
            claim="The registry lists the legal entity as active at capture time.",
            claim_type="registry_fact",
            evidence_refs=("EVD-001",),
            confidence=Decimal("0.72"),
            confidence_rationale="The official registry record directly supports this narrow claim.",
            limitations="This does not establish current trading activity or available stock.",
            prepared_by="EMP-RESEARCHER",
            created_at="2026-11-28T13:10:00Z",
        )
        with self.assertRaises(ResearchServiceError):
            create_d03_trade_claim_finding(
                fixture.service,
                _actor("EMP-OTHER", "p-other"),
                draft,
                finding_id="FND-TIA-WRONG-ACTOR",
                project_id="PROJ-001",
                scope=fixture.scope,
                correlation_id="tia-d03-claim-wrong-actor-001",
            )
        self.assertNotIn(
            "FND-TIA-WRONG-ACTOR",
            {
                item.finding_id
                for item in fixture.repo.list_for_scope("finding", fixture.scope)
            },
        )


if __name__ == "__main__":
    unittest.main()
