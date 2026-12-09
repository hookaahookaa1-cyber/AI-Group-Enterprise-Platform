"""Tests for evidence-backed TIA counterparty verification."""

import sqlite3
import unittest

from group_foundation.models import Scope
from tia.evidence import EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.verification import (
    CounterpartyVerificationService,
    SQLiteVerificationRepository,
    VerificationError,
    VerificationOutcome,
)


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.checks = SQLiteVerificationRepository(self.connection)
        self.service = CounterpartyVerificationService(self.evidence, self.checks)
        self.evidence.add_evidence(EvidenceItem(
            evidence_id="EV-SUPPORT",
            scope=Scope("GRP-001", business_id="BUS-TIA"),
            subject_type="counterparty",
            subject_id="CP-001",
            claim_key="export_activity",
            source_url="https://example.org/export",
            source_name="Company export page",
            collected_at="2026-11-27T09:00:00Z",
            observation="Company page states that it exports this product.",
            polarity=EvidencePolarity.SUPPORTS,
        ))
        self.evidence.add_evidence(EvidenceItem(
            evidence_id="EV-CONTRA",
            scope=Scope("GRP-001", business_id="BUS-TIA"),
            subject_type="counterparty",
            subject_id="CP-001",
            claim_key="export_activity",
            source_url="https://registry.example.org/company",
            source_name="Official registry",
            collected_at="2026-11-27T09:01:00Z",
            observation="Registry record indicates export status is inactive.",
            polarity=EvidencePolarity.CONTRADICTS,
        ))

    def tearDown(self):
        self.connection.close()

    def record(self, outcome, evidence_ids=("EV-SUPPORT",), **overrides):
        values = dict(
            business_id="BUS-TIA",
            group_id="GRP-001",
            counterparty_id="CP-001",
            criterion_key="export_activity",
            outcome=outcome,
            evidence_ids=evidence_ids,
            rationale="Reviewed the linked source material and recorded the criterion outcome.",
            reviewed_by="EMP-002",
            reviewed_at="2026-11-27T09:10:00Z",
        )
        values.update(overrides)
        return self.service.record(**values)

    def test_confirmed_check_requires_supporting_evidence(self):
        result = self.record(VerificationOutcome.CONFIRMED)
        self.assertEqual(result.outcome, VerificationOutcome.CONFIRMED)
        self.assertEqual(
            self.checks.list_for_counterparty("CP-001", business_id="BUS-TIA"),
            (result,),
        )

    def test_conflicting_check_requires_both_sides(self):
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.CONFLICTING, ("EV-SUPPORT",))
        result = self.record(
            VerificationOutcome.CONFLICTING, ("EV-SUPPORT", "EV-CONTRA"),
        )
        self.assertEqual(result.outcome, VerificationOutcome.CONFLICTING)

    def test_not_confirmed_requires_contradicting_evidence(self):
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.NOT_CONFIRMED, ("EV-SUPPORT",))
        self.assertEqual(
            self.record(VerificationOutcome.NOT_CONFIRMED, ("EV-CONTRA",)).outcome,
            VerificationOutcome.NOT_CONFIRMED,
        )

    def test_evidence_must_match_counterparty_and_criterion(self):
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.CONFIRMED, ("EV-SUPPORT",), counterparty_id="CP-OTHER")
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.CONFIRMED, ("EV-SUPPORT",), criterion_key="legal_identity")

    def test_evidence_must_be_in_the_same_business(self):
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.CONFIRMED, ("EV-SUPPORT",), business_id="BUS-OTHER")

    def test_unverified_check_can_be_recorded_without_evidence(self):
        result = self.record(
            VerificationOutcome.UNVERIFIED, (),
            scope=Scope("GRP-001", business_id="BUS-TIA"),
        )
        self.assertEqual(result.outcome, VerificationOutcome.UNVERIFIED)
        self.assertEqual(result.evidence_ids, ())
        self.assertEqual(
            self.checks.list_for_counterparty("CP-001", business_id="BUS-TIA"),
            (result,),
        )

    def test_unverified_check_rejects_evidence_and_requires_exact_scope(self):
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.UNVERIFIED, ("EV-SUPPORT",), scope=Scope("GRP-001", business_id="BUS-TIA"))
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.UNVERIFIED, (), scope=Scope("GRP-OTHER", business_id="BUS-TIA"))

    def test_evidence_backed_outcomes_still_require_evidence(self):
        with self.assertRaises(VerificationError):
            self.record(VerificationOutcome.INCONCLUSIVE, ())

    def test_verification_does_not_automatically_promote_counterparty_status(self):
        self.record(VerificationOutcome.CONFIRMED)
        self.assertEqual(
            self.checks.list_for_counterparty("CP-001", business_id="BUS-TIA")[0].outcome,
            VerificationOutcome.CONFIRMED,
        )


if __name__ == "__main__":
    unittest.main()
