"""Tests for evidence-backed TIA entity-resolution proposals."""
import unittest

from tia.discovery.entity_resolution import (
    EntityIdentityAssertion, EntityMatchBasis, IdentityEvidenceStatus,
    build_entity_resolution_plan, normalize_entity_name,
)


def assertion(
    assertion_id, *, name="Fresh Fruit Sp. z o.o.", country="PL",
    status=IdentityEvidenceStatus.SOURCE_VERIFIED, registration_id=None,
    website="https://freshfruit.example",
):
    return EntityIdentityAssertion(
        assertion_id=assertion_id,
        source_id=f"source-{assertion_id}",
        source_version=3,
        evidence_ref=f"evidence-{assertion_id}",
        country_code=country,
        legal_name=name,
        evidence_status=status,
        registration_id=registration_id,
        website_url=website,
    )


class TiaEntityResolutionTests(unittest.TestCase):
    def test_exact_registration_identifier_proposes_reviewable_link(self):
        plan = build_entity_resolution_plan((
            assertion("a", registration_id="KRS 0000123456"),
            assertion("b", name="Fresh Fruit Holdings", registration_id="KRS 0000123456"),
        ))
        self.assertEqual(len(plan.proposals), 1)
        proposal = plan.proposals[0]
        self.assertEqual(proposal.basis, EntityMatchBasis.EXACT_REGISTRATION_ID)
        self.assertTrue(proposal.review_required)
        self.assertFalse(proposal.auto_merge_permitted)

    def test_exact_name_and_country_is_only_a_possible_duplicate(self):
        plan = build_entity_resolution_plan((
            assertion("a", name="  FRESH Fruit Sp. z o.o. "),
            assertion("b", name="fresh fruit sp. z o.o."),
        ))
        self.assertEqual(plan.proposals[0].basis, EntityMatchBasis.EXACT_LEGAL_NAME_COUNTRY)
        self.assertEqual(plan.proposals[0].confidence_class, "POSSIBLE_DUPLICATE_REQUIRES_REVIEW")

    def test_same_domain_alone_never_merges_distinct_legal_entities(self):
        plan = build_entity_resolution_plan((
            assertion("a", name="Fresh Fruit One", website="https://group.example"),
            assertion("b", name="Fresh Fruit Two", website="https://group.example"),
        ))
        self.assertEqual(plan.proposals, ())
        self.assertEqual(plan.unresolved_assertion_ids, ("a", "b"))

    def test_different_country_or_conflicting_registration_ids_do_not_match(self):
        plan = build_entity_resolution_plan((
            assertion("a", registration_id="PL-123"),
            assertion("b", registration_id="PL-456"),
            assertion("c", country="DE", registration_id="PL-123"),
        ))
        self.assertEqual(plan.proposals, ())

    def test_ai_inferred_and_unknown_claims_are_not_used_for_matching(self):
        plan = build_entity_resolution_plan((
            assertion("a", status=IdentityEvidenceStatus.AI_INFERRED),
            assertion("b", status=IdentityEvidenceStatus.UNKNOWN),
            assertion("c", name="Different company"),
        ))
        self.assertEqual(plan.ineligible_assertion_ids, ("a", "b"))
        self.assertEqual(len(plan.proposals), 0)
        self.assertEqual(plan.unresolved_assertion_ids, ("c",))

    def test_domain_is_only_corroboration_after_identity_match(self):
        plan = build_entity_resolution_plan((
            assertion("a", registration_id="KRS-1", website="https://www.freshfruit.example"),
            assertion("b", registration_id="KRS-1", website="https://freshfruit.example"),
        ))
        self.assertTrue(plan.proposals[0].corroborating_domain_match)

    def test_plan_digest_is_deterministic_and_order_independent(self):
        a = assertion("a", registration_id="KRS-1")
        b = assertion("b", registration_id="KRS-1")
        self.assertEqual(
            build_entity_resolution_plan((a, b)).content_digest,
            build_entity_resolution_plan((b, a)).content_digest,
        )

    def test_duplicate_assertion_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "assertion IDs must be unique"):
            build_entity_resolution_plan((assertion("a"), assertion("a")))

    def test_invalid_website_url_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "absolute HTTPS URL"):
            assertion("a", website="http://freshfruit.example")

    def test_name_normalization_is_conservative(self):
        self.assertEqual(normalize_entity_name("  ＦＲＥＳＨ  Fruit "), "fresh fruit")


if __name__ == "__main__":
    unittest.main()
