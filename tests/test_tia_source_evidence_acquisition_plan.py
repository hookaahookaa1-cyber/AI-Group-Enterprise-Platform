"""Tests for D03-bound, plan-only TIA source evidence acquisition."""
import unittest

from group_foundation.models import Scope
from group_operating_systems.research.models import ResearchProject, ResearchSource
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
)
from tia.discovery.search_results import CountryDeskSearchLead
from tia.discovery.source_evidence_acquisition import (
    EvidenceAcquisitionDisposition, SourceEvidenceAcquisitionError,
    build_source_evidence_acquisition_plan,
)


NOW = "2026-12-26T12:00:00Z"
SCOPE = Scope("group-1", company_id="company-1", business_id="business-1")


def make_lead(url="https://registry.example/companies/123"):
    return CountryDeskSearchLead(
        lead_id="lead-1", request_id="request-1", request_version=2,
        plan_digest="plan-sha256", query_id="query-1", rank=1, url=url,
        title="Company registry entry", snippet="Registry listing",
        observed_at="2026-12-26T11:00:00Z", language="pl",
        country_code="PL", country_role="supplier_market",
        source_category="business_registry", provider_id="test-provider",
        provider_version="1",
    )


def make_source(status="approved"):
    return ResearchSource(
        source_id="source-1", scope=SCOPE, name="Official registry",
        source_type="official_registry", trust_tier="tier_1_primary",
        source_locator="https://registry.example/companies",
        permitted_use="public supplier research",
        terms_ref="terms-v1", license_ref="license-v1",
        access_policy_ref="access-v1", robots_policy_ref="robots-v1",
        retrieval_mode="automated_http_v1", rate_limit_per_minute=10,
        created_by="owner", created_at="2026-12-01T00:00:00Z",
        status=status, reviewed_by="reviewer", reviewed_at="2026-12-02T00:00:00Z",
        owner_approval_ref="owner-approval-1" if status == "approved" else None,
        version=4,
    )


def make_project(status="active", source_ids=("source-1",)):
    return ResearchProject(
        project_id="project-1", scope=SCOPE, title="Supplier research",
        research_question="Identify exporters", decision_context="TIA sourcing",
        market="Egypt", geography="Poland", period_start="2026-12-01",
        period_end="2026-12-31", methodology="Official registry review",
        source_ids=source_ids, created_by="owner",
        created_at="2026-12-01T00:00:00Z", status=status,
        approval_ref="project-approval-1" if status == "active" else None,
        version=2,
    )


def make_grant(**changes):
    values = dict(
        grant_id="grant-1", source_id="source-1", source_version=4,
        scope=SCOPE, origin="https://registry.example",
        path_prefix="/companies", purpose="public supplier research",
        permitted_use="public supplier research",
        terms_verification=PolicyVerification.VERIFIED,
        license_verification=PolicyVerification.VERIFIED,
        access_verification=PolicyVerification.VERIFIED,
        robots_verification=PolicyVerification.VERIFIED,
        terms_ref="terms-v1", license_ref="license-v1",
        access_policy_ref="access-v1", robots_policy_ref="robots-v1",
        approval_ref="grant-owner-approval", approved_by="owner",
        approved_at="2026-12-01T00:00:00Z",
        effective_at="2026-12-01T00:00:00Z",
        expires_at="2027-01-01T00:00:00Z",
        policy_verification_ref="policy-receipt-1",
    )
    values.update(changes)
    return SourceRetrievalAuthorizationGrant(**values)


def build(**overrides):
    args = dict(
        lead=make_lead(), project=make_project(), source=make_source(),
        grant=make_grant(), purpose="public supplier research", now=NOW,
    )
    args.update(overrides)
    return build_source_evidence_acquisition_plan(**args)


class TiaSourceEvidenceAcquisitionTests(unittest.TestCase):
    def test_exact_live_d03_binding_produces_plan_only(self):
        plan = build()
        self.assertEqual(
            plan.disposition,
            EvidenceAcquisitionDisposition.READY_FOR_SEPARATELY_AUTHORIZED_FETCH,
        )
        self.assertFalse(plan.network_fetch_performed)
        self.assertFalse(plan.evidence_persisted)
        self.assertFalse(plan.model_transfer_authorized)
        self.assertFalse(plan.content_retention_authorized)

    def test_non_lead_only_result_is_rejected(self):
        lead = make_lead()
        from dataclasses import replace
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "LEAD_ONLY"):
            build(lead=replace(lead, evidence_status="VERIFIED"))

    def test_unapproved_source_is_rejected(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "APPROVED"):
            build(source=make_source(status="reviewed"))

    def test_inactive_project_is_rejected(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "ACTIVE"):
            build(project=make_project(status="draft"))

    def test_source_not_in_project_allowlist_is_rejected(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "allowlist"):
            build(project=make_project(source_ids=("another-source",)))

    def test_expired_or_revoked_grant_is_rejected(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "expired"):
            build(grant=make_grant(expires_at="2026-12-26T11:59:59Z"))
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "revoked"):
            build(grant=make_grant(revoked=True))

    def test_wrong_origin_or_path_is_rejected(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "not affirmative"):
            build(lead=make_lead("https://evil.example/companies/123"))
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "not affirmative"):
            build(lead=make_lead("https://registry.example/admin/123"))

    def test_query_fragment_and_non_https_are_rejected(self):
        for url in (
            "https://registry.example/companies/123?download=1",
            "https://registry.example/companies/123#record",
            "http://registry.example/companies/123",
        ):
            with self.subTest(url=url), self.assertRaises(SourceEvidenceAcquisitionError):
                build(lead=make_lead(url))

    def test_source_version_and_policy_binding_must_be_exact(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "exact approved source"):
            build(grant=make_grant(source_version=3))
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "policy references"):
            build(grant=make_grant(license_ref="different-license"))

    def test_purpose_and_response_size_are_bounded(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "not affirmative"):
            build(purpose="different purpose")
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "max_response_bytes"):
            build(max_response_bytes=0)
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "max_response_bytes"):
            build(max_response_bytes=2_000_001)
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "HTTPS URL"):
            build(lead=make_lead("https://registry.example/companies/" + "x" * 2050))


    def test_grant_path_cannot_escape_source_locator(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "within the approved D03 source locator"):
            build(grant=make_grant(path_prefix="/admin"))

    def test_unknown_policy_outcome_fails_closed(self):
        with self.assertRaisesRegex(SourceEvidenceAcquisitionError, "not affirmative"):
            build(grant=make_grant(robots_verification=PolicyVerification.UNKNOWN))

    def test_plan_identity_is_deterministic_and_target_bound(self):
        first = build()
        second = build()
        changed = build(lead=make_lead("https://registry.example/companies/456"))
        self.assertEqual(first.plan_id, second.plan_id)
        self.assertNotEqual(first.plan_id, changed.plan_id)


if __name__ == "__main__":
    unittest.main()
