"""Tests for the read-only WP-1/WP-2/WP-3 intake commercial review composition."""

import unittest

from group_foundation.models import Scope
from tia.capabilities.models import CapabilityAssessmentState, CapabilityFamily, CounterpartyCapabilityAssertion
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.evidence.models import ClaimAssessment, EvidenceClassification, EvidenceItem, EvidencePolarity
from tia.intake.models import IntakeOriginKind, IntakeSignalKind, TIAIntakeSignal
from tia.intake.commercial_review import (
    IntakeCommercialReviewError,
    build_intake_commercial_review_packet,
)
from tia.products.models import ProductServiceIdentity, ProductServiceKind
from tia.verification.models import VerificationCheck, VerificationOutcome


SCOPE = Scope("GRP-001", business_id="BUS-TIA")


def product_identity(**overrides):
    values = dict(
        product_service_id="PS-COAL",
        scope=SCOPE,
        kind=ProductServiceKind.COMMODITY,
        canonical_name="Thermal Coal",
        source_refs=("owner-supplied:pilot-brief",),
        created_by="EMP-001",
        created_at="2026-12-20T10:00:00Z",
    )
    values.update(overrides)
    return ProductServiceIdentity(**values)


def capability(**overrides):
    values = dict(
        assertion_id="CAP-COAL",
        scope=SCOPE,
        counterparty_id="CP-COAL",
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies thermal coal",
        claim_key="goods_supply.thermal_coal",
        source_wording="The company states that it supplies thermal coal.",
        evidence_ids=("EV-COAL",),
        product_service_ref="PS-COAL",
        assessment_state=CapabilityAssessmentState.UNASSESSED,
    )
    values.update(overrides)
    return CounterpartyCapabilityAssertion(**values)


def signal(**overrides):
    values = dict(
        signal_id="SIG-COAL",
        scope=SCOPE,
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://supplier.example/capabilities",
        title="Thermal coal supply capability",
        statement="A public source states that the company supplies thermal coal.",
        captured_by="EMP-001",
        captured_at="2026-12-20T10:05:00Z",
        source_evidence_ids=("EV-COAL",),
        counterparty_ids=("CP-COAL",),
        capability_assertion_ids=("CAP-COAL",),
        product_service_refs=("PS-COAL",),
    )
    values.update(overrides)
    return TIAIntakeSignal(**values)


def review_inputs():
    profile = CounterpartyProfile(
        counterparty_id="CP-COAL",
        scope=SCOPE,
        legal_name="Delta Coal Exporters Ltd",
        country="Egypt",
        roles=(CounterpartyRole.EXPORTER, CounterpartyRole.SUPPLIER),
        source_refs=("https://supplier.example",),
    )
    evidence = EvidenceItem(
        evidence_id="EV-COAL",
        scope=SCOPE,
        subject_type="counterparty",
        subject_id="CP-COAL",
        claim_key="goods_supply.thermal_coal",
        source_url="https://supplier.example/capabilities",
        source_name="Supplier capability page",
        collected_at="2026-12-20T10:04:00Z",
        observation="The company states that it supplies thermal coal.",
        polarity=EvidencePolarity.SUPPORTS,
    )
    assessment = ClaimAssessment(
        assessment_id="ASSESS-COAL",
        scope=SCOPE,
        subject_type="counterparty",
        subject_id="CP-COAL",
        claim_key="goods_supply.thermal_coal",
        classification=EvidenceClassification.UNVERIFIED,
        evidence_ids=("EV-COAL",),
        rationale="Self-declared claim; independent corroboration is absent.",
        assessed_by="EMP-001",
        assessed_at="2026-12-20T10:06:00Z",
    )
    check = VerificationCheck(
        check_id="CHECK-COAL",
        scope=SCOPE,
        counterparty_id="CP-COAL",
        criterion_key="goods_supply.thermal_coal",
        outcome=VerificationOutcome.INCONCLUSIVE,
        evidence_ids=("EV-COAL",),
        rationale="No independent verification is available.",
        reviewed_by="EMP-001",
        reviewed_at="2026-12-20T10:07:00Z",
    )
    return (profile,), (evidence,), (assessment,), (check,)


class IntakeCommercialReviewCompositionTests(unittest.TestCase):
    def setUp(self):
        self.counterparties, self.evidence, self.assessments, self.checks = review_inputs()

    def build_packet(self, intake_signal=None, capabilities=None, identities=None, claim_assessments=None, verification_checks=None):
        return build_intake_commercial_review_packet(
            intake_signal or signal(),
            identities=identities if identities is not None else (product_identity(),),
            capabilities=capabilities if capabilities is not None else (capability(),),
            counterparties=self.counterparties,
            evidence_items=self.evidence,
            claim_assessments=claim_assessments if claim_assessments is not None else self.assessments,
            verification_checks=verification_checks if verification_checks is not None else self.checks,
        )

    def test_composes_product_candidate_and_explicit_claim_review_without_promotion(self):
        packet = self.build_packet()
        self.assertEqual(packet.signal_id, "SIG-COAL")
        self.assertTrue(packet.has_product_capability_candidates)
        self.assertTrue(packet.has_capability_reviews)
        self.assertTrue(packet.assembled)
        self.assertEqual(
            packet.product_capability_candidates[0].capability_assertions[0].assertion_id,
            "CAP-COAL",
        )
        self.assertEqual(
            packet.capability_reviews[0].capability.assertion_id,
            "CAP-COAL",
        )
        self.assertIn("product_linked_capability_candidates_are_not_supplier_qualification", packet.warnings)
        self.assertIn("capability_review_packet_assembly_is_not_supplier_qualification", packet.warnings)
        self.assertIn("claim_assessment:ASSESS-COAL:unverified", packet.warnings)
        self.assertIn("verification:CHECK-COAL:inconclusive", packet.warnings)
        self.assertIn("capability_claim_unassessed", packet.warnings)

    def test_product_linked_candidate_without_signal_claim_reference_is_a_gap(self):
        packet = self.build_packet(
            intake_signal=signal(capability_assertion_ids=()),
        )
        self.assertTrue(packet.has_product_capability_candidates)
        self.assertFalse(packet.has_capability_reviews)
        self.assertIn(
            "product_linked_capability_not_explicitly_attached_for_claim_review:CAP-COAL",
            packet.gaps,
        )
        self.assertFalse(packet.assembled)

    def test_explicit_signal_claim_without_product_reference_remains_reviewable(self):
        packet = self.build_packet(
            intake_signal=signal(product_service_refs=()),
        )
        self.assertFalse(packet.product_capability_candidates)
        self.assertTrue(packet.has_capability_reviews)
        self.assertTrue(packet.assembled)

    def test_missing_product_specific_capability_is_an_explicit_gap(self):
        packet = self.build_packet(
            intake_signal=signal(capability_assertion_ids=()),
            capabilities=(),
        )
        self.assertIn("product_specific_capability_assertion_missing", packet.gaps)
        self.assertFalse(packet.has_product_capability_candidates)
        self.assertFalse(packet.has_capability_reviews)

    def test_missing_claim_assessment_and_verification_are_explicit_gaps(self):
        packet = self.build_packet(claim_assessments=(), verification_checks=())
        self.assertIn("claim_assessment_missing", packet.gaps)
        self.assertIn("criterion_level_verification_missing", packet.gaps)

    def test_signal_without_product_or_capability_review_references_is_not_assembled(self):
        packet = self.build_packet(
            intake_signal=signal(product_service_refs=(), capability_assertion_ids=()),
        )
        self.assertIn(
            "intake_signal_has_no_explicit_product_or_capability_review_references",
            packet.gaps,
        )
        self.assertFalse(packet.assembled)

    def test_cross_scope_identity_is_rejected(self):
        with self.assertRaises(IntakeCommercialReviewError):
            self.build_packet(
                identities=(product_identity(scope=Scope("GRP-001", business_id="BUS-OTHER")),),
            )

    def test_missing_exact_product_identity_is_rejected(self):
        with self.assertRaises(IntakeCommercialReviewError):
            self.build_packet(identities=())

    def test_unassessed_and_unverified_states_are_preserved(self):
        packet = self.build_packet()
        self.assertEqual(
            packet.capability_reviews[0].capability.assessment_state,
            CapabilityAssessmentState.UNASSESSED,
        )
        self.assertEqual(
            packet.capability_reviews[0].claim_assessments[0].classification,
            EvidenceClassification.UNVERIFIED,
        )


if __name__ == "__main__":
    unittest.main()
