"""Tests for manual evidence-backed offer risk reviews."""

import sqlite3
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.evidence import EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.offers import Offer, SQLiteOfferRepository
from tia.analysis import (
    RiskDisposition, RiskFlag, RiskReviewService, RiskSeverity,
    SQLiteRiskReviewRepository,
)


class RiskReviewTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.offers = SQLiteOfferRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.reviews = SQLiteRiskReviewRepository(self.connection)
        self.offers.create(Offer(
            offer_id="OFF-RISK-001",
            request_id="REQ-001",
            counterparty_id="CP-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            source_reference="EMAIL-001",
            quoted_at="2026-11-27T11:00:00Z",
            price_per_tonne=Decimal("1200"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Shanghai",
            quality_specs=(),
            source_evidence_ids=("EV-RISK-001",),
            created_by="EMP-001",
            created_at="2026-11-27T11:01:00Z",
        ))
        self.evidence.add_evidence(EvidenceItem(
            evidence_id="EV-RISK-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            subject_type="counterparty",
            subject_id="CP-001",
            claim_key="export_activity",
            source_url="https://supplier.example/export",
            source_name="Supplier export page",
            collected_at="2026-11-27T11:05:00Z",
            observation="Supplier website states export activity.",
            polarity=EvidencePolarity.SUPPORTS,
        ))
        self.service = RiskReviewService(
            offers=self.offers, evidence=self.evidence, reviews=self.reviews,
        )

    def tearDown(self):
        self.connection.close()

    def test_risk_review_persists_explicit_reviewer_disposition_and_flags(self):
        flag = RiskFlag(
            risk_key="export_activity",
            severity=RiskSeverity.MEDIUM,
            rationale="The claim is supported by a company website but not yet corroborated independently.",
            evidence_ids=("EV-RISK-001",),
            mitigation="Obtain an independent registry or shipment reference.",
        )
        result = self.service.record(
            offer_id="OFF-RISK-001",
            business_id="BUS-TIA",
            reviewer_id="EMP-001",
            reviewed_at="2026-11-27T11:10:00Z",
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Hold until independent export evidence is obtained.",
            flags=(flag,),
        )
        self.assertEqual(result.disposition, RiskDisposition.HOLD_FOR_CLARIFICATION)
        self.assertEqual(
            self.reviews.list_for_offer("OFF-RISK-001", business_id="BUS-TIA"),
            (result,),
        )

    def test_every_risk_flag_requires_evidence(self):
        with self.assertRaises(ValueError):
            RiskFlag(
                risk_key="export_activity",
                severity=RiskSeverity.HIGH,
                rationale="Evidence is missing.",
                evidence_ids=(),
            )

    def test_evidence_must_match_offer_counterparty_and_risk_key(self):
        flag = RiskFlag(
            risk_key="payment_terms",
            severity=RiskSeverity.HIGH,
            rationale="Payment terms are unclear.",
            evidence_ids=("EV-RISK-001",),
        )
        with self.assertRaises(ValueError):
            self.service.record(
                offer_id="OFF-RISK-001",
                business_id="BUS-TIA",
                reviewer_id="EMP-001",
                reviewed_at="2026-11-27T11:10:00Z",
                disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
                rationale="Review is incomplete.",
                flags=(flag,),
            )

    def test_cross_business_risk_review_is_not_found(self):
        flag = RiskFlag(
            risk_key="export_activity",
            severity=RiskSeverity.MEDIUM,
            rationale="Needs corroboration.",
            evidence_ids=("EV-RISK-001",),
        )
        with self.assertRaises(ValueError):
            self.service.record(
                offer_id="OFF-RISK-001",
                business_id="BUS-OTHER",
                reviewer_id="EMP-001",
                reviewed_at="2026-11-27T11:10:00Z",
                disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
                rationale="Review is incomplete.",
                flags=(flag,),
            )


if __name__ == "__main__":
    unittest.main()
