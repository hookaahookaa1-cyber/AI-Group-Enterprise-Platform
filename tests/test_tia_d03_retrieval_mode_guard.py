"""Conformance tests for the versioned D03 retrieval contract."""
import unittest

from group_foundation.models import Scope
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification,
    RetrievalAuthorizationDisposition,
    SourceRetrievalAuthorizationGrant,
)
from tia.research_integration.source_retrieval_contracts import (
    ApprovedSourceRetrievalMetadata,
    AutomatedHTTPRetrievalProfileV1,
    RetrievalModeDisposition,
    classify_retrieval_mode,
    require_automated_fetch_authorization,
)


def metadata(retrieval_mode="manual"):
    return ApprovedSourceRetrievalMetadata(
        source_id="SRC-1",
        source_version=3,
        scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-1"),
        source_locator="https://registry.example/public",
        retrieval_mode=retrieval_mode,
        rate_limit_per_minute=10,
        permitted_use="public research",
        terms_ref="terms://registry/v1",
        license_ref="license://registry/v1",
        access_policy_ref="access://registry/v1",
        robots_policy_ref="robots://registry/v1",
        trust_tier="tier_1_primary",
        reviewed_by="reviewer-1",
        reviewed_at="2026-12-10T10:00:00Z",
        owner_approval_ref="approval-1",
    )


def grant(**overrides):
    values = dict(
        grant_id="GRANT-1",
        source_id="SRC-1",
        source_version=3,
        scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-1"),
        origin="https://registry.example",
        path_prefix="/public",
        purpose="public research",
        permitted_use="public research",
        terms_verification=PolicyVerification.VERIFIED,
        license_verification=PolicyVerification.VERIFIED,
        access_verification=PolicyVerification.VERIFIED,
        robots_verification=PolicyVerification.VERIFIED,
        terms_ref="terms://registry/v1",
        license_ref="license://registry/v1",
        access_policy_ref="access://registry/v1",
        robots_policy_ref="robots://registry/v1",
        policy_verification_ref="policy-verification://synthetic",
        approval_ref="approval-1",
        approved_by="reviewer-1",
        approved_at="2026-12-10T10:00:00Z",
        effective_at="2026-12-10T10:00:00Z",
        expires_at="2027-01-10T10:00:00Z",
    )
    values.update(overrides)
    return SourceRetrievalAuthorizationGrant(**values)


class D03RetrievalModeGuardTests(unittest.TestCase):
    def test_closed_retrieval_vocabulary(self):
        self.assertEqual(
            classify_retrieval_mode("manual"),
            RetrievalModeDisposition.MANUAL_ONLY,
        )
        self.assertEqual(
            classify_retrieval_mode("automated_http_v1"),
            RetrievalModeDisposition.AUTOMATED_HTTP_V1,
        )
        for mode in ("automatic", "http", "automated_http", "browser", "", "MANUAL"):
            with self.subTest(mode=mode):
                self.assertEqual(
                    classify_retrieval_mode(mode),
                    RetrievalModeDisposition.UNSUPPORTED,
                )

    def test_manual_mode_never_authorizes_automated_fetch(self):
        with self.assertRaisesRegex(PermissionError, "manual"):
            require_automated_fetch_authorization(
                metadata("manual"), grant=grant(), purpose="public research",
                request_url="https://registry.example/public/entity/1",
                now="2026-12-20T10:00:00Z",
            )

    def test_automated_mode_requires_exact_live_source_grant(self):
        result = require_automated_fetch_authorization(
            metadata("automated_http_v1"), grant=grant(),
            purpose="public research",
            request_url="https://registry.example/public/entity/1",
            now="2026-12-20T10:00:00Z",
        )
        self.assertEqual(result, RetrievalAuthorizationDisposition.AUTHORIZED)
        cases = (
            (grant(source_version=4), "public research",
             "https://registry.example/public/entity/1", "2026-12-20T10:00:00Z"),
            (grant(scope=Scope("GRP-OTHER", company_id="COMP-1", business_id="BUS-1")),
             "public research", "https://registry.example/public/entity/1", "2026-12-20T10:00:00Z"),
            (grant(), "different purpose",
             "https://registry.example/public/entity/1", "2026-12-20T10:00:00Z"),
            (grant(), "public research",
             "https://registry.example/private/entity/1", "2026-12-20T10:00:00Z"),
            (grant(revoked=True), "public research",
             "https://registry.example/public/entity/1", "2026-12-20T10:00:00Z"),
        )
        for changed_grant, purpose, url, now in cases:
            with self.subTest(grant=changed_grant, purpose=purpose, url=url):
                with self.assertRaises(PermissionError):
                    require_automated_fetch_authorization(
                        metadata("automated_http_v1"), grant=changed_grant,
                        purpose=purpose, request_url=url, now=now,
                    )

    def test_source_metadata_must_match_grant_policy_and_origin(self):
        with self.assertRaisesRegex(PermissionError, "exact source contract"):
            require_automated_fetch_authorization(
                metadata("automated_http_v1"), grant=grant(license_ref="license://other"),
                purpose="public research",
                request_url="https://registry.example/public/entity/1",
                now="2026-12-20T10:00:00Z",
            )

    def test_profile_v1_has_fixed_conservative_numeric_bounds(self):
        profile = AutomatedHTTPRetrievalProfileV1
        self.assertEqual(profile.CONTRACT_VERSION, 1)
        self.assertEqual(profile.TIMEOUT_SECONDS, 10.0)
        self.assertEqual(profile.MAX_RESPONSE_BYTES, 2_000_000)
        self.assertEqual(profile.MAX_REDIRECTS, 3)
        self.assertEqual(profile.MAX_DEPTH, 1)
        self.assertEqual(profile.MAX_URL_LENGTH, 2048)
        self.assertEqual(profile.MAX_CONCURRENCY_PER_SOURCE, 1)
        self.assertEqual(profile.MAX_REQUESTS_PER_MINUTE, 10)
        self.assertEqual(
            profile.ALLOWED_CONTENT_TYPES,
            ("text/html", "application/xhtml+xml"),
        )

    def test_guard_requires_exact_typed_d03_metadata(self):
        with self.assertRaises(TypeError):
            require_automated_fetch_authorization(
                object(), grant=grant(), purpose="public research",
                request_url="https://registry.example/public/entity/1",
                now="2026-12-20T10:00:00Z",
            )


if __name__ == "__main__":
    unittest.main()
