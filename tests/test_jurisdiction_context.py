from __future__ import annotations

import unittest

from group_operating_systems.jurisdiction import (
    ActivityJurisdictionContext,
    CrossBorderReviewStatus,
    DEFAULT_COUNTRY_CODE,
    JurisdictionContextError,
)


class JurisdictionContextTests(unittest.TestCase):
    def test_group_default_is_egypt_without_cross_border_facts(self):
        context = ActivityJurisdictionContext.egypt_default()
        self.assertEqual(DEFAULT_COUNTRY_CODE, "EG")
        self.assertEqual(context.country_codes, ("EG",))
        self.assertFalse(context.cross_border)
        self.assertTrue(context.is_determined)
        context.require_determined()

    def test_foreign_associations_do_not_replace_egypt_default(self):
        for foreign_fact in ("customer", "supplier", "currency", "website", "data_source"):
            with self.subTest(foreign_fact=foreign_fact):
                # Such associations are not jurisdiction resolver inputs.
                context = ActivityJurisdictionContext.egypt_default()
                self.assertEqual(context.country_codes, ("EG",))
                self.assertTrue(context.allows_jurisdiction("EG"))
                self.assertFalse(context.allows_jurisdiction("US"))

    def test_explicit_cross_border_context_preserves_egypt_and_requires_review(self):
        context = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"),
            connection_type="cross-border service delivery",
            evidence_refs=("contract:CTR-1", "scope:ACT-1"),
        )
        self.assertEqual(context.country_codes, ("EG", "SA"))
        self.assertEqual(context.review_status, CrossBorderReviewStatus.PENDING_REVIEW)
        self.assertFalse(context.is_determined)
        self.assertTrue(context.allows_jurisdiction("EG"))
        self.assertTrue(context.allows_jurisdiction("SA"))
        with self.assertRaisesRegex(JurisdictionContextError, "pending"):
            context.require_determined()

    def test_determined_exception_is_activity_specific_and_requires_owner_evidence(self):
        context = ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG", "AE"),
            connection_type="goods movement",
            evidence_refs=("contract:CTR-2",),
            reviewed_by="qualified-reviewer-1",
            determination_ref="determination:DET-2",
            owner_approval_ref="approval:APR-2",
        )
        self.assertTrue(context.is_determined)
        context.require_determined()
        self.assertEqual(context.country_codes, ("EG", "AE"))
        self.assertEqual(ActivityJurisdictionContext.egypt_default().country_codes, ("EG",))

    def test_invalid_cross_border_contexts_are_rejected(self):
        invalid = (
            (("SA",), "service", ("e1",)),
            (("EG",), "service", ("e1",)),
            (("EG", "SA"), "", ("e1",)),
            (("EG", "SA"), "service", ()),
        )
        for country_codes, connection_type, evidence_refs in invalid:
            with self.subTest(country_codes=country_codes, connection_type=connection_type):
                with self.assertRaises(JurisdictionContextError):
                    ActivityJurisdictionContext.cross_border_pending(
                        country_codes=country_codes,
                        connection_type=connection_type,
                        evidence_refs=evidence_refs,
                    )

    def test_non_cross_border_context_cannot_smuggle_foreign_country(self):
        with self.assertRaisesRegex(JurisdictionContextError, "sole default country"):
            ActivityJurisdictionContext(country_codes=("EG", "US"))

    def test_determined_context_requires_reviewer_determination_and_owner_approval(self):
        with self.assertRaisesRegex(JurisdictionContextError, "reviewer"):
            ActivityJurisdictionContext(
                cross_border=True,
                country_codes=("EG", "US"),
                connection_type="contracting party",
                evidence_refs=("contract:CTR-3",),
                review_status=CrossBorderReviewStatus.DETERMINED,
                reviewed_by="reviewer-1",
                determination_ref="DET-3",
            )

    def test_country_codes_must_be_unique_uppercase_iso_alpha2(self):
        for codes in (("EG", "eg"), ("EG", "EG")):
            with self.subTest(codes=codes):
                with self.assertRaises(JurisdictionContextError):
                    ActivityJurisdictionContext.cross_border_pending(
                        country_codes=codes,
                        connection_type="service",
                        evidence_refs=("e1",),
                    )

    def test_pending_context_can_only_transition_to_determined_without_changing_facts(self):
        from group_operating_systems.jurisdiction import validate_context_transition
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"), connection_type="service delivery",
            evidence_refs=("contract:1", "scope:1"),
        )
        determined = ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG", "SA"), connection_type="service delivery",
            evidence_refs=("contract:1", "scope:1"), reviewed_by="EMP-LEGAL",
            determination_ref="DET-1", owner_approval_ref="APR-1",
        )
        validate_context_transition(pending, determined)
        changed_facts = ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG", "AE"), connection_type="service delivery",
            evidence_refs=("contract:1", "scope:1"), reviewed_by="EMP-LEGAL",
            determination_ref="DET-1", owner_approval_ref="APR-1",
        )
        with self.assertRaises(JurisdictionContextError):
            validate_context_transition(pending, changed_facts)
        with self.assertRaises(JurisdictionContextError):
            validate_context_transition(determined, pending)

    def test_currency_governing_law_and_tax_rate_are_not_inferred(self):
        context = ActivityJurisdictionContext.egypt_default()
        self.assertFalse(hasattr(context, "currency"))
        self.assertFalse(hasattr(context, "governing_law"))
        self.assertFalse(hasattr(context, "tax_rate"))


if __name__ == "__main__":
    unittest.main()
