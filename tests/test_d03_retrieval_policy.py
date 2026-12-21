"""Conformance tests for D03 source-specific retrieval authorization."""
import unittest
from dataclasses import replace
from dataclasses import replace

from group_foundation.models import Scope
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification,
    RetrievalAuthorizationDisposition,
    SourceRetrievalAuthorizationGrant,
    evaluate_source_retrieval_authorization,
)


class D03RetrievalPolicyTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
        self.grant = SourceRetrievalAuthorizationGrant(
            grant_id="RAG-1",
            source_id="SRC-1",
            source_version=3,
            scope=self.scope,
            origin="https://registry.example",
            path_prefix="/public/catalog",
            purpose="commercial supplier research",
            permitted_use="public research",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            terms_ref="terms://registry/v1",
            license_ref="license://registry/v1",
            access_policy_ref="access://registry/v1",
            robots_policy_ref="robots://registry/v1",
            policy_verification_ref="policy-verification://RAG-1",
            approval_ref="approval://RAG-1",
            approved_by="reviewer-1",
            approved_at="2026-12-20T10:00:00Z",
            effective_at="2026-12-20T10:00:00Z",
            expires_at="2027-01-20T10:00:00Z",
        )

    def evaluate(self, **overrides):
        args = {
            "source_id": "SRC-1",
            "source_version": 3,
            "scope": self.scope,
            "purpose": "commercial supplier research",
            "request_url": "https://registry.example/public/catalog/item-1",
            "now": "2026-12-20T11:00:00Z",
        }
        args.update(overrides)
        return evaluate_source_retrieval_authorization(self.grant, **args)

    def test_policy_receipt_reference_is_required_for_authorization(self):
        legacy_grant = replace(self.grant, policy_verification_ref=None)
        result = evaluate_source_retrieval_authorization(
            legacy_grant, source_id="SRC-1", source_version=3,
            scope=self.scope, purpose="commercial supplier research",
            request_url="https://registry.example/public/catalog/item-1",
            now="2026-12-20T11:00:00Z",
        )
        self.assertEqual(result, RetrievalAuthorizationDisposition.UNKNOWN)

    def test_legacy_contract_v1_is_not_accepted_as_policy_attested_v2(self):
        with self.assertRaisesRegex(ValueError, "unsupported retrieval authorization contract version"):
            replace(self.grant, contract_version=1)

    def test_exact_grant_authorizes_only_its_source_version_scope_purpose_and_path(self):
        self.assertEqual(self.evaluate(), RetrievalAuthorizationDisposition.AUTHORIZED)
        for changes in (
            {"source_id": "SRC-2"},
            {"source_version": 4},
            {"scope": Scope("GRP-1", company_id="COMP-OTHER", business_id="BUS-1")},
            {"purpose": "different purpose"},
            {"request_url": "https://registry.example/private/item"},
            {"request_url": "https://other.example/public/catalog/item"},
            {"request_url": "http://registry.example/public/catalog/item"},
            {"request_url": "https://registry.example.evil/public/catalog/item"},
            {"request_url": "https://registry.example/public/catalogue/item"},
            {"request_url": "https://registry.example/public/catalog/../private"},
            {"request_url": "https://registry.example/public/catalog/%2e%2e/private"},
            {"request_url": "https://registry.example/public/catalog/%2E%2E/private"},
            {"request_url": "https://registry.example/public/catalog/%2f..%2fprivate"},
            {"request_url": "https://registry.example/public/catalog/%5c..%5cprivate"},
            {"request_url": "https://registry.example/public/catalog/%252e%252e/private"},
            {"request_url": "https://registry.example/public/catalog\\..\\private"},
            {"request_url": "https://user@registry.example/public/catalog/item"},
            {"request_url": "https://registry.example/public/catalog/item?token=x"},
        ):
            with self.subTest(changes=changes):
                self.assertEqual(self.evaluate(**changes), RetrievalAuthorizationDisposition.DENIED)

    def test_policy_unknown_and_rejected_never_authorize(self):
        unknown = replace(self.grant, robots_verification=PolicyVerification.UNKNOWN)
        self.assertEqual(
            evaluate_source_retrieval_authorization(
                unknown, source_id="SRC-1", source_version=3, scope=self.scope,
                purpose="commercial supplier research",
                request_url="https://registry.example/public/catalog/item-1",
                now="2026-12-20T11:00:00Z",
            ),
            RetrievalAuthorizationDisposition.UNKNOWN,
        )

    def test_revocation_and_expiry_are_distinct_denials(self):
        revoked = replace(self.grant, revoked=True)
        self.assertEqual(
            evaluate_source_retrieval_authorization(
                revoked, source_id="SRC-1", source_version=3, scope=self.scope,
                purpose="commercial supplier research",
                request_url="https://registry.example/public/catalog/item-1",
                now="2026-12-20T11:00:00Z",
            ),
            RetrievalAuthorizationDisposition.REVOKED,
        )
        self.assertEqual(
            self.evaluate(now="2027-01-20T10:00:00Z"),
            RetrievalAuthorizationDisposition.EXPIRED,
        )

    def test_contract_rejects_wildcard_non_https_and_invalid_lifecycle(self):
        for origin in ("http://registry.example", "https://*.example", "https://registry.example/private"):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                replace(self.grant, origin=origin)
        with self.assertRaises(ValueError):
            replace(self.grant, expires_at="2026-12-20T09:00:00Z")


if __name__ == "__main__":
    unittest.main()
