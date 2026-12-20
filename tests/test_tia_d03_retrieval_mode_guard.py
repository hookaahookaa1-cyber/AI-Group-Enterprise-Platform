"""Fail-closed tests for D03 retrieval modes before HTTP composition."""

import unittest

from group_foundation.models import Scope
from tia.research_integration.source_retrieval_contracts import (
    ApprovedSourceRetrievalMetadata,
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


class D03RetrievalModeGuardTests(unittest.TestCase):
    def test_only_existing_manual_mode_is_recognized_and_it_is_not_automated(self):
        self.assertEqual(
            classify_retrieval_mode("manual"),
            RetrievalModeDisposition.MANUAL_ONLY,
        )
        with self.assertRaisesRegex(PermissionError, "manual"):
            require_automated_fetch_authorization(metadata("manual"))

    def test_undefined_modes_fail_closed_without_inference(self):
        for mode in ("automatic", "http", "automated_http", "browser", "", "MANUAL"):
            with self.subTest(mode=mode):
                self.assertEqual(
                    classify_retrieval_mode(mode),
                    RetrievalModeDisposition.UNSUPPORTED,
                )
                with self.assertRaisesRegex(PermissionError, "no recognized"):
                    require_automated_fetch_authorization(metadata(mode))

    def test_guard_requires_exact_typed_d03_metadata(self):
        with self.assertRaises(TypeError):
            require_automated_fetch_authorization(object())


if __name__ == "__main__":
    unittest.main()
