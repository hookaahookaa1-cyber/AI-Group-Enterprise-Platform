"""Focused tests for the read-only WP-3 intake capability review composition."""

import unittest

from group_foundation.models import Scope
from tia.capabilities import CapabilityAssessmentState, CapabilityFamily, CounterpartyCapabilityAssertion
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.evidence.models import ClaimAssessment, EvidenceClassification, EvidenceItem, EvidencePolarity
from tia.intake import (
    IntakeOriginKind,
    IntakeSignalKind,
    IntakeReviewError,
    TIAIntakeSignal,
    build_intake_capability_review_packets,
)
from tia.verification.models import VerificationCheck, VerificationOutcome


class IntakeCapabilityReviewTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", business_id="BUS-TIA")
        self.profile = CounterpartyProfile(
            counterparty_id="CP-001",
            scope=self.scope,
            legal_name="Pacific Marine Oils S.A.",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER,),
            source_refs=("https://example.org/company",),
        )
        self.evidence = EvidenceItem(
            evidence_id="EV-001",
            scope=self.scope,
            subject_type="counterparty",
            subject_id="CP-001",
            claim_key="goods_supply.crude_fish_oil",
            source_url="https://example.org/company/capabilities",
            source_name="Company capability page",
            collected_at="2026-12-19T08:00:00Z",
            observation="The company states that it supplies crude fish oil.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.capability = CounterpartyCapabilityAssertion(
            assertion_id="CAPA-001",
            scope=self.scope,
            counterparty_id="CP-001",
            family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
            activity="supplies crude fish oil",
            claim_key="goods_supply.crude_fish_oil",
            source_wording="The company states that it supplies crude fish oil.",
            evidence_ids=("EV-001",),
        )
        self.signal = TIAIntakeSignal(
            signal_id="SIG-001",
            scope=self.scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
            origin_reference="https://example.org/company/capabilities",
            title="Potential crude fish oil supply capability",
            statement="A public source states that the company supplies crude fish oil.",
            captured_by="operator",
            captured_at="2026-12-19T08:10:00Z",
            source_evidence_ids=("EV-001",),
            counterparty_ids=("CP-001",),
            capability_assertion_ids=("CAPA-001",),
        )
        self.assessment = ClaimAssessment(
            assessment_id="ASSESS-001",
            scope=self.scope,
            subject_type="counterparty",
            subject_id="CP-001",
            claim_key="goods_supply.crude_fish_oil",
            classification=EvidenceClassification.UNVERIFIED,
            evidence_ids=("EV-001",),
            rationale="Source claim has not been independently corroborated.",
            assessed_by="operator",
            assessed_at="2026-12-19T08:20:00Z",
        )
        self.check = VerificationCheck(
            check_id="CHECK-001",
            scope=self.scope,
            counterparty_id="CP-001",
            criterion_key="goods_supply.crude_fish_oil",
            outcome=VerificationOutcome.INCONCLUSIVE,
            evidence_ids=("EV-001",),
            rationale="No independent verification is available.",
            reviewed_by="operator",
            reviewed_at="2026-12-19T08:30:00Z",
        )

    def test_composes_only_explicit_signal_capability_and_preserves_unverified_state(self):
        packets = build_intake_capability_review_packets(
            self.signal,
            capabilities=(self.capability,),
            counterparties=(self.profile,),
            evidence_items=(self.evidence,),
            claim_assessments=(self.assessment,),
            verification_checks=(self.check,),
        )
        self.assertEqual(len(packets), 1)
        packet = packets[0]
        self.assertEqual(packet.signal_id, "SIG-001")
        self.assertEqual(packet.capability.assertion_id, "CAPA-001")
        self.assertEqual(packet.counterparty.counterparty_id, "CP-001")
        self.assertEqual(tuple(item.evidence_id for item in packet.evidence), ("EV-001",))
        self.assertIn("claim_assessment:ASSESS-001:unverified", packet.warnings)
        self.assertIn("verification:CHECK-001:inconclusive", packet.warnings)
        self.assertIn("capability_claim_unassessed", packet.warnings)
        self.assertTrue(packet.assembled)  # Complete references do not mean verified or qualified.

    def test_missing_claim_assessment_and_verification_are_explicit_gaps(self):
        packet = build_intake_capability_review_packets(
            self.signal,
            capabilities=(self.capability,),
            counterparties=(self.profile,),
            evidence_items=(self.evidence,),
        )[0]
        self.assertIn("claim_assessment_missing", packet.gaps)
        self.assertIn("criterion_level_verification_missing", packet.gaps)

    def test_no_capability_is_inferred_from_signal_text_or_counterparty_alone(self):
        empty = TIAIntakeSignal(
            signal_id="SIG-EMPTY",
            scope=self.scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.INTERNAL_RESEARCH,
            origin_reference="research-note:RN-001",
            title="Possible capability",
            statement="Research hypothesis only.",
            captured_by="operator",
            captured_at="2026-12-19T08:10:00Z",
            counterparty_ids=("CP-001",),
        )
        packets = build_intake_capability_review_packets(
            empty,
            capabilities=(self.capability,),
            counterparties=(self.profile,),
            evidence_items=(self.evidence,),
        )
        self.assertEqual(packets, ())

    def test_capability_must_be_explicitly_attached_to_signal_counterparty(self):
        detached = TIAIntakeSignal(
            signal_id="SIG-DETACHED",
            scope=self.scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
            origin_reference="https://example.org/company/capabilities",
            title="Detached capability",
            statement="Source statement.",
            captured_by="operator",
            captured_at="2026-12-19T08:10:00Z",
            source_evidence_ids=("EV-001",),
            counterparty_ids=("CP-OTHER",),
            capability_assertion_ids=("CAPA-001",),
        )
        with self.assertRaises(IntakeReviewError):
            build_intake_capability_review_packets(
                detached,
                capabilities=(self.capability,),
                counterparties=(self.profile,),
                evidence_items=(self.evidence,),
            )

    def test_evidence_must_match_exact_claim_and_scope(self):
        wrong_evidence = EvidenceItem(
            evidence_id="EV-001",
            scope=self.scope,
            subject_type="counterparty",
            subject_id="CP-001",
            claim_key="goods_supply.other_product",
            source_url="https://example.org/company/capabilities",
            source_name="Company capability page",
            collected_at="2026-12-19T08:00:00Z",
            observation="A different claim.",
        )
        with self.assertRaises(IntakeReviewError):
            build_intake_capability_review_packets(
                self.signal,
                capabilities=(self.capability,),
                counterparties=(self.profile,),
                evidence_items=(wrong_evidence,),
            )

    def test_missing_profile_is_not_promoted_to_a_qualified_supplier(self):
        packet = build_intake_capability_review_packets(
            self.signal,
            capabilities=(self.capability,),
            counterparties=(),
            evidence_items=(self.evidence,),
            claim_assessments=(self.assessment,),
            verification_checks=(self.check,),
        )[0]
        self.assertIsNone(packet.counterparty)
        self.assertIn("counterparty_profile_missing", packet.gaps)
        self.assertFalse(packet.assembled)


if __name__ == "__main__":
    unittest.main()
