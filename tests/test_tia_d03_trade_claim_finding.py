"""Tests for TIA trade-claim mapping to canonical D03 findings."""
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.research.models import ResearchFindingStatus
from tia.discovery.d03_trade_claim_finding import (
    D03ClaimFindingError,
    TradeClaimDraft,
    build_d03_trade_claim_finding,
    create_d03_trade_claim_finding,
)


SCOPE = Scope("group-1", company_id="company-1", business_id="business-1")


def draft(**changes):
    values = dict(
        claim="The supplier operates an apple packing facility in Poland.",
        claim_type="supplier_capability",
        evidence_refs=("evidence-1",),
        confidence=Decimal("0.72"),
        confidence_rationale="One current company-primary source supports the claim.",
        limitations="Facility activity and current available capacity are not independently confirmed.",
        prepared_by="researcher-1",
        created_at="2026-12-26T18:00:00Z",
    )
    values.update(changes)
    return TradeClaimDraft(**values)


class D03TradeClaimFindingTests(unittest.TestCase):
    def test_maps_to_draft_finding_without_claiming_verification(self):
        finding = build_d03_trade_claim_finding(
            draft(), finding_id="finding-1", project_id="project-1", scope=SCOPE,
        )
        self.assertEqual(finding.status, ResearchFindingStatus.DRAFT)
        self.assertEqual(finding.evidence_refs, ("evidence-1",))
        self.assertIsNone(finding.reviewed_by)

    def test_requires_exact_unique_evidence_refs(self):
        with self.assertRaises(D03ClaimFindingError):
            draft(evidence_refs=())
        with self.assertRaises(D03ClaimFindingError):
            draft(evidence_refs=("evidence-1", "evidence-1"))

    def test_confidence_is_bounded_decimal(self):
        with self.assertRaises(D03ClaimFindingError):
            draft(confidence=Decimal("1.01"))
        with self.assertRaises(D03ClaimFindingError):
            draft(confidence=0.72)

    def test_creation_delegates_to_canonical_d03_service(self):
        class Service:
            def __init__(self):
                self.calls = []

            def create_finding(self, context, finding, *, correlation_id):
                self.calls.append((context, finding, correlation_id))
                return finding

        service = Service()
        context = object()
        result = create_d03_trade_claim_finding(
            service, context, draft(), finding_id="finding-1",
            project_id="project-1", scope=SCOPE, correlation_id="corr-1",
        )
        self.assertEqual(result.finding_id, "finding-1")
        self.assertEqual(service.calls[0][0], context)
        self.assertEqual(service.calls[0][2], "corr-1")

    def test_d03_denial_is_not_suppressed(self):
        class DenyingService:
            def create_finding(self, context, finding, *, correlation_id):
                raise PermissionError("D03 denied")

        with self.assertRaisesRegex(PermissionError, "D03 denied"):
            create_d03_trade_claim_finding(
                DenyingService(), object(), draft(), finding_id="finding-1",
                project_id="project-1", scope=SCOPE, correlation_id="corr-1",
            )


if __name__ == "__main__":
    unittest.main()
