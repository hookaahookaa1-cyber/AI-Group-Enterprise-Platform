"""Focused tests for the non-persistent WP-2 capability domain slice."""

import unittest

from group_foundation.models import Scope
from tia.capabilities import (
    CapabilityAssessmentState,
    CapabilityDimension,
    CapabilityFamily,
    CapabilityGeography,
    CounterpartyCapabilityAssertion,
    GeographyPrecision,
    CapabilityReferenceError,
    validate_capability_assertion_references,
)
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.evidence.models import EvidenceItem, EvidencePolarity


def assertion(**overrides):
    values = dict(
        assertion_id="CAPA-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        counterparty_id="CP-001",
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies crude fish oil",
        claim_key="goods_supply.crude_fish_oil",
        source_wording="The company states that it supplies crude fish oil.",
        evidence_ids=("EV-001",),
        dimensions=(
            CapabilityDimension(
                key="annual_output",
                source_value="up to 12,000",
                unit="tonnes",
                period="per year",
                basis="company-stated maximum",
                location="Plant A",
                resource_holder="CP-001",
            ),
        ),
        geography=CapabilityGeography("Peru", GeographyPrecision.COUNTRY),
    )
    values.update(overrides)
    return CounterpartyCapabilityAssertion(**values)


class CapabilityDomainModelTests(unittest.TestCase):
    def test_assertion_preserves_exact_scope_and_source_wording(self):
        item = assertion()
        self.assertEqual(item.scope.business_id, "BUS-TIA")
        self.assertEqual(item.source_wording, "The company states that it supplies crude fish oil.")
        self.assertEqual(item.dimensions[0].source_value, "up to 12,000")
        self.assertEqual(item.dimensions[0].unit, "tonnes")
        self.assertEqual(item.dimensions[0].period, "per year")

    def test_new_assertion_starts_unassessed_not_verified(self):
        item = assertion()
        self.assertEqual(item.assessment_state, CapabilityAssessmentState.UNASSESSED)
        self.assertNotIn("verified", {state.value for state in CapabilityAssessmentState})

    def test_exact_business_scope_is_required(self):
        with self.assertRaises(ValueError):
            assertion(scope=Scope("GRP-001"))

    def test_evidence_reference_is_required_and_unique(self):
        with self.assertRaises(ValueError):
            assertion(evidence_ids=())
        with self.assertRaises(ValueError):
            assertion(evidence_ids=("EV-001", "EV-001"))

    def test_unknown_geography_cannot_carry_an_inferred_value(self):
        with self.assertRaises(ValueError):
            CapabilityGeography("Peru", GeographyPrecision.UNKNOWN)
        self.assertIsNone(CapabilityGeography(None, GeographyPrecision.UNKNOWN).value)

    def test_dimension_keys_must_be_unique(self):
        dimension = CapabilityDimension("capacity", "100")
        with self.assertRaises(ValueError):
            assertion(dimensions=(dimension, dimension))

    def test_boolean_or_non_integer_version_is_rejected(self):
        for invalid in (True, 1.0, "1", 0):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    assertion(version=invalid)

    def test_unknown_measurement_basis_is_not_filled_in(self):
        item = assertion(dimensions=(CapabilityDimension("capacity", "100"),))
        self.assertIsNone(item.dimensions[0].unit)
        self.assertIsNone(item.dimensions[0].period)
        self.assertIsNone(item.dimensions[0].basis)

    def test_initial_family_enum_is_bounded_to_six_selected_categories(self):
        values = {family.value for family in CapabilityFamily}
        self.assertEqual(len(values), 6)
        self.assertNotIn("insurance", values)
        self.assertNotIn("legal_authority", values)


def counterparty(**overrides):
    values = dict(
        counterparty_id="CP-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER,),
        source_refs=("https://example.org/company",),
    )
    values.update(overrides)
    return CounterpartyProfile(**values)


def capability_evidence(**overrides):
    values = dict(
        evidence_id="EV-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="goods_supply.crude_fish_oil",
        source_url="https://example.org/company/capabilities",
        source_name="Company capability page",
        collected_at="2026-12-19T08:00:00Z",
        observation="The page states that the company supplies crude fish oil.",
        polarity=EvidencePolarity.SUPPORTS,
    )
    values.update(overrides)
    return EvidenceItem(**values)


class CapabilityReferenceValidationTests(unittest.TestCase):
    def test_profile_and_evidence_references_match_exact_scope(self):
        validate_capability_assertion_references(
            assertion(), counterparty(), (capability_evidence(),)
        )

    def test_profile_identity_mismatch_is_rejected(self):
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(
                assertion(), counterparty(counterparty_id="CP-OTHER"), (capability_evidence(),)
            )

    def test_profile_scope_mismatch_is_rejected(self):
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(
                assertion(),
                counterparty(scope=Scope("GRP-001", business_id="BUS-OTHER")),
                (capability_evidence(),),
            )

    def test_cross_group_evidence_is_rejected(self):
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(
                assertion(),
                counterparty(),
                (capability_evidence(scope=Scope("GRP-OTHER", business_id="BUS-TIA")),),
            )

    def test_duplicate_supplied_evidence_ids_are_rejected(self):
        item = capability_evidence()
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(assertion(), counterparty(), (item, item))

    def test_cross_business_evidence_is_rejected(self):
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(
                assertion(),
                counterparty(),
                (capability_evidence(scope=Scope("GRP-001", business_id="BUS-OTHER")),),
            )

    def test_evidence_must_match_counterparty_and_claim_key(self):
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(
                assertion(),
                counterparty(),
                (capability_evidence(subject_id="CP-OTHER"),),
            )
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(
                assertion(),
                counterparty(),
                (capability_evidence(claim_key="different_claim"),),
            )

    def test_missing_evidence_reference_is_rejected(self):
        with self.assertRaises(CapabilityReferenceError):
            validate_capability_assertion_references(assertion(), counterparty(), ())


if __name__ == "__main__":
    unittest.main()
