"""Tests for bounded TIA source fetch observation validation."""
import unittest

from group_foundation.models import Scope
from tia.discovery.source_evidence_acquisition import (
    EvidenceAcquisitionDisposition, SourceEvidenceAcquisitionPlan,
)
from tia.discovery.source_fetch_validation import (
    SourceFetchObservation, SourceFetchValidationError,
    validate_source_fetch_observation,
)


def plan():
    return SourceEvidenceAcquisitionPlan(
        plan_id="plan-1", lead_id="lead-1", request_id="request-1",
        request_version=1, plan_digest="digest-1", project_id="project-1",
        project_version=2, source_id="source-1", source_version=3,
        grant_id="grant-1", policy_verification_ref="policy-1",
        scope=Scope("group-1", company_id="company-1", business_id="business-1"),
        target_url="https://registry.example/companies/123",
        purpose="public supplier research", max_response_bytes=4096,
        disposition=EvidenceAcquisitionDisposition.READY_FOR_SEPARATELY_AUTHORIZED_FETCH,
        reason_code="EXACT_BINDING",
    )


def observation(**changes):
    values = dict(
        requested_url="https://registry.example/companies/123",
        final_url="https://registry.example/companies/123",
        redirect_urls=(), http_status=200, content_type="text/html; charset=utf-8",
        declared_content_length=11, body=b"hello world",
        retrieved_at="2026-12-26T12:00:00Z", extraction_method="bounded_http_html_v1",
    )
    values.update(changes)
    return SourceFetchObservation(**values)


class TiaSourceFetchValidationTests(unittest.TestCase):
    def test_valid_fetch_yields_metadata_only_candidate(self):
        candidate = validate_source_fetch_observation(plan(), observation())
        self.assertEqual(candidate.content_length, 11)
        self.assertTrue(candidate.content_hash.startswith("sha256:"))
        self.assertTrue(candidate.d03_capture_required)
        self.assertFalse(candidate.evidence_verified)
        self.assertFalse(candidate.raw_content_returned)
        self.assertFalse(candidate.persisted)
        self.assertFalse(candidate.model_transfer_authorized)

    def test_exact_requested_url_is_required(self):
        with self.assertRaisesRegex(SourceFetchValidationError, "exact plan target"):
            validate_source_fetch_observation(
                plan(), observation(requested_url="https://registry.example/companies/999")
            )

    def test_redirect_outside_origin_or_requested_directory_is_rejected(self):
        for target in (
            "https://evil.example/companies/123",
            "https://registry.example/admin/123",
            "http://registry.example/companies/123",
            "https://registry.example/companies/../admin",
            "https://registry.example/companies/999",
            "https://registry.example/companies/123?download=1",
        ):
            with self.subTest(target=target), self.assertRaisesRegex(
                SourceFetchValidationError, "redirect chain escaped"
            ):
                validate_source_fetch_observation(
                    plan(), observation(final_url=target)
                )

    def test_same_directory_redirect_is_allowed(self):
        result = validate_source_fetch_observation(
            plan(),
            observation(
                final_url="https://registry.example/companies/123/",
                redirect_urls=("https://registry.example/companies/123/",),
            ),
        )
        self.assertEqual(result.redirect_count, 1)

    def test_exactly_three_redirects_fit_d03_profile_budget(self):
        result = validate_source_fetch_observation(
            plan(),
            observation(
                final_url="https://registry.example/companies/123/final",
                redirect_urls=(
                    "https://registry.example/companies/123/step-1",
                    "https://registry.example/companies/123/step-2",
                    "https://registry.example/companies/123/final",
                ),
            ),
        )
        self.assertEqual(result.redirect_count, 3)

    def test_non_200_and_empty_body_are_rejected(self):
        with self.assertRaisesRegex(SourceFetchValidationError, "HTTP 200"):
            validate_source_fetch_observation(plan(), observation(http_status=206))
        with self.assertRaisesRegex(SourceFetchValidationError, "non-empty bytes"):
            validate_source_fetch_observation(plan(), observation(body=b"", declared_content_length=0))

    def test_body_size_and_declared_length_are_enforced(self):
        with self.assertRaisesRegex(SourceFetchValidationError, "byte limit"):
            validate_source_fetch_observation(plan(), observation(body=b"x" * 4097))
        with self.assertRaisesRegex(SourceFetchValidationError, "does not match"):
            validate_source_fetch_observation(plan(), observation(declared_content_length=10))

    def test_content_type_allowlist_is_enforced(self):
        for content_type in ("image/png", "application/octet-stream", "text/plain", "application/pdf", "application/json"):
            with self.subTest(content_type=content_type), self.assertRaisesRegex(
                SourceFetchValidationError, "allowlist"
            ):
                validate_source_fetch_observation(
                    plan(), observation(content_type=content_type)
                )

    def test_timezone_and_redirect_count_are_required(self):
        with self.assertRaisesRegex(SourceFetchValidationError, "timezone"):
            validate_source_fetch_observation(
                plan(), observation(retrieved_at="2026-12-26T12:00:00")
            )
        with self.assertRaisesRegex(SourceFetchValidationError, "maximum of 3"):
            validate_source_fetch_observation(
                plan(), observation(redirect_urls=tuple(
                    "https://registry.example/companies/123" for _ in range(11)
                ))
            )

    def test_plan_must_be_ready(self):
        from dataclasses import replace
        invalid = replace(plan(), disposition=EvidenceAcquisitionDisposition.DENIED)
        with self.assertRaisesRegex(SourceFetchValidationError, "not ready"):
            validate_source_fetch_observation(invalid, observation())


if __name__ == "__main__":
    unittest.main()
