"""Acceptance tests for the Owner-approved Egypt default jurisdiction policy."""
import unittest

from group_operating_systems.jurisdiction import (
    ActivityJurisdictionContext,
    CrossBorderReviewStatus,
    JurisdictionContextError,
)


class ActivityJurisdictionContextTests(unittest.TestCase):
    def test_empty_activity_defaults_to_egypt_only(self):
        context = ActivityJurisdictionContext.egypt_default()
        self.assertEqual(context.country_codes, ("EG",))
        self.assertFalse(context.cross_border)
        self.assertTrue(context.is_determined)
        self.assertTrue(context.allows_jurisdiction("EG"))
        self.assertFalse(context.allows_jurisdiction("SA"))

    def test_foreign_counterparty_does_not_silently_replace_egypt(self):
        context = ActivityJurisdictionContext.egypt_default()
        self.assertEqual(context.country_codes, ("EG",))

    def test_cross_border_requires_egypt_and_another_country(self):
        with self.assertRaisesRegex(JurisdictionContextError, "include EG"):
            ActivityJurisdictionContext.cross_border_pending(
                country_codes=("SA",), connection_type="service_delivery",
                evidence_refs=("contract:1",),
            )

    def test_cross_border_requires_explicit_connection_and_evidence(self):
        with self.assertRaisesRegex(JurisdictionContextError, "connection_type"):
            ActivityJurisdictionContext.cross_border_pending(
                country_codes=("EG", "SA"), connection_type="",
                evidence_refs=("contract:1",),
            )
        with self.assertRaisesRegex(JurisdictionContextError, "evidence_refs"):
            ActivityJurisdictionContext.cross_border_pending(
                country_codes=("EG", "SA"), connection_type="service_delivery",
                evidence_refs=(),
            )

    def test_pending_cross_border_context_blocks_legal_tax_activation(self):
        context = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "AE"), connection_type="goods_movement",
            evidence_refs=("contract:1", "shipping:1"),
        )
        self.assertEqual(context.review_status, CrossBorderReviewStatus.PENDING_REVIEW)
        self.assertFalse(context.is_determined)
        self.assertTrue(context.allows_jurisdiction("EG"))
        self.assertTrue(context.allows_jurisdiction("AE"))
        with self.assertRaisesRegex(JurisdictionContextError, "pending"):
            context.require_determined()

    def test_determined_cross_border_context_requires_review_and_owner_approval(self):
        with self.assertRaisesRegex(JurisdictionContextError, "reviewer"):
            ActivityJurisdictionContext(
                cross_border=True, country_codes=("EG", "GB"),
                connection_type="contracting_party", evidence_refs=("contract:2",),
                review_status=CrossBorderReviewStatus.DETERMINED,
            )
        context = ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG", "GB"), connection_type="contracting_party",
            evidence_refs=("contract:2",), reviewed_by="EMP-LEGAL",
            determination_ref="JUR-DEC-001", owner_approval_ref="APR-OWNER-001",
        )
        self.assertTrue(context.is_determined)
        context.require_determined()

    def test_non_cross_border_cannot_override_egypt_or_claim_cross_border_review(self):
        with self.assertRaisesRegex(JurisdictionContextError, "sole default"):
            ActivityJurisdictionContext(country_codes=("GB",))
        with self.assertRaisesRegex(JurisdictionContextError, "review status"):
            ActivityJurisdictionContext(review_status=CrossBorderReviewStatus.PENDING_REVIEW)

    def test_cross_border_evidence_references_must_be_unique(self):
        with self.assertRaisesRegex(JurisdictionContextError, "unique"):
            ActivityJurisdictionContext.cross_border_pending(
                country_codes=("EG", "SA"), connection_type="import_export",
                evidence_refs=("shipment:1", "shipment:1"),
            )

    def test_country_codes_are_unique_uppercase_alpha2(self):
        with self.assertRaisesRegex(JurisdictionContextError, "unique"):
            ActivityJurisdictionContext.cross_border_pending(
                country_codes=("EG", "EG"), connection_type="import_export",
                evidence_refs=("customs:1",),
            )
        with self.assertRaisesRegex(JurisdictionContextError, "uppercase ISO"):
            ActivityJurisdictionContext.cross_border_pending(
                country_codes=("EG", "sa"), connection_type="import_export",
                evidence_refs=("customs:1",),
            )


if __name__ == "__main__":
    unittest.main()
