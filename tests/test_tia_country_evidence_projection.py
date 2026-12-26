"""D03-to-TIA country-market evidence projection tests."""
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.research.models import (
    ResearchEvidence, ResearchEvidenceStatus, ResearchFinding,
    ResearchFindingStatus, ResearchSource, ResearchSourceType,
    ResearchStatus, ResearchTrustTier,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchFindingReference,
    ResearchSourceMetadata,
)
from tia.discovery.country_evidence import (
    CountryMarketEvidenceClaim, project_country_market_claim,
)


SCOPE = Scope(group_id="group-1", company_id="company-1", business_id="business-1")
NOW = "2026-12-26T12:00:00Z"


def records(*, source_type=ResearchSourceType.OFFICIAL_REGISTRY,
            trust_tier=ResearchTrustTier.TIER_1,
            source_status=ResearchStatus.APPROVED,
            evidence_status=ResearchEvidenceStatus.VERIFIED,
            finding_status=ResearchFindingStatus.REVIEWED,
            source_version=3, evidence_version=2, finding_version=4,
            scope=SCOPE, evidence_refs=("evidence-1",), source_id="source-1"):
    source = ResearchSource(
        source_id=source_id, scope=scope, name="Official trade registry",
        source_type=source_type, trust_tier=trust_tier,
        source_locator="https://registry.example", permitted_use="research",
        terms_ref="terms-1", license_ref="license-1",
        access_policy_ref="access-1", robots_policy_ref="robots-1",
        retrieval_mode="manual", rate_limit_per_minute=10,
        created_by="owner", created_at="2026-12-01T00:00:00Z",
        status=source_status, reviewed_by="reviewer",
        reviewed_at="2026-12-02T00:00:00Z",
        owner_approval_ref="owner-approval-1" if source_status == ResearchStatus.APPROVED else None,
        version=source_version,
    )
    evidence = ResearchEvidence(
        evidence_id="evidence-1", project_id="project-1", source_id=source_id,
        scope=scope, source_url="https://registry.example/report",
        publisher="Official registry", title="Country production statistics",
        published_at="2026-12-10T00:00:00Z", retrieved_at="2026-12-11T00:00:00Z",
        document_ref="document-1", content_hash="a" * 64, source_version=str(source_version),
        extraction_method="manual_review", prepared_by="researcher",
        status=evidence_status,
        verified_by="verifier" if evidence_status == ResearchEvidenceStatus.VERIFIED else None,
        verified_at="2026-12-12T00:00:00Z" if evidence_status == ResearchEvidenceStatus.VERIFIED else None,
        version=evidence_version,
    )
    finding = ResearchFinding(
        finding_id="finding-1", project_id="project-1", scope=scope,
        claim="This source establishes production in country X.",
        claim_type="country_market_role", evidence_refs=evidence_refs,
        confidence=Decimal("0.95"), confidence_rationale="Direct official evidence",
        limitations="Period-specific", prepared_by="researcher",
        created_at="2026-12-13T00:00:00Z", status=finding_status,
        reviewed_by="reviewer" if finding_status == ResearchFindingStatus.REVIEWED else None,
        reviewed_at="2026-12-14T00:00:00Z" if finding_status == ResearchFindingStatus.REVIEWED else None,
        version=finding_version,
    )
    claim = CountryMarketEvidenceClaim(
        product_key="fresh-apples", country_code="PL", country_name="Poland",
        role="production", evidence_state="SOURCE_VERIFIED",
        evidence_id="evidence-1", evidence_version=evidence_version,
        source_id=source_id, source_version=source_version,
        finding_id="finding-1", finding_version=finding_version,
        observed_at="2026-12-12T00:00:00Z",
        expires_at="2027-01-12T00:00:00Z",
        rationale="Reviewed official production evidence",
    )
    source_ref = ResearchSourceMetadata(
        source_id=source.source_id,
        source_version=source.version,
        status=source.status.value,
        scope=source.scope,
        trust_tier=source.trust_tier.value,
        permitted_use=source.permitted_use,
        coverage={},
        metadata_version=f"research-source-v{source.version}",
        source_type=source.source_type.value,
        source_locator=source.source_locator,
        reviewed_by=source.reviewed_by,
        reviewed_at=source.reviewed_at,
        owner_approval_ref=source.owner_approval_ref,
    )
    evidence_ref = ResearchEvidenceReference(
        evidence_id=evidence.evidence_id,
        project_id=evidence.project_id,
        source_id=evidence.source_id,
        version=evidence.version,
        status=D03EvidenceStatus(evidence.status.value),
        scope=evidence.scope,
        source_url=evidence.source_url,
        document_ref=evidence.document_ref,
        content_hash=evidence.content_hash,
        source_version=evidence.source_version,
        publisher=evidence.publisher,
        title=evidence.title,
        published_at=evidence.published_at,
        retrieved_at=evidence.retrieved_at,
        verified_by=evidence.verified_by,
        verified_at=evidence.verified_at,
    )
    finding_ref = ResearchFindingReference(
        finding_id=finding.finding_id,
        project_id=finding.project_id,
        scope=finding.scope,
        claim=finding.claim,
        claim_type=finding.claim_type,
        evidence_refs=finding.evidence_refs,
        confidence=finding.confidence,
        confidence_rationale=finding.confidence_rationale,
        limitations=finding.limitations,
        prepared_by=finding.prepared_by,
        created_at=finding.created_at,
        status=finding.status.value,
        reviewed_by=finding.reviewed_by or "EMP-REVIEWER",
        reviewed_at=finding.reviewed_at or "2026-12-11T11:00:00Z",
        version=finding.version,
    )
    return source_ref, evidence_ref, finding_ref, claim


class CountryEvidenceProjectionTests(unittest.TestCase):
    def project(self, records_tuple, now=NOW):
        source, evidence, finding, claim = records_tuple
        return project_country_market_claim(
            claim, source=source, evidence=evidence, finding=finding, now=now,
        )

    def test_projects_exact_current_official_evidence_to_source_verified_signal(self):
        signal = self.project(records())
        self.assertEqual(signal.product_key, "fresh-apples")
        self.assertEqual(signal.country_code, "PL")
        self.assertEqual(signal.role, "production")
        self.assertEqual(signal.evidence_state, "SOURCE_VERIFIED")
        self.assertEqual(signal.evidence_ref, "evidence-1")
        self.assertEqual(signal.source_version, 3)

    def test_rejects_unverified_evidence(self):
        data = records(evidence_status=ResearchEvidenceStatus.CAPTURED)
        with self.assertRaisesRegex(ValueError, "evidence is not verified"):
            self.project(data)

    def test_rejects_unreviewed_finding(self):
        data = records(finding_status=ResearchFindingStatus.DRAFT)
        with self.assertRaisesRegex(ValueError, "reviewed structured"):
            self.project(data)

    def test_rejects_wrong_evidence_reference(self):
        data = records(evidence_refs=("another-evidence",))
        with self.assertRaisesRegex(ValueError, "does not cite the exact evidence"):
            self.project(data)

    def test_rejects_source_version_mismatch(self):
        source, evidence, finding, claim = records()
        from dataclasses import replace
        claim = replace(claim, source_version=2)
        with self.assertRaisesRegex(ValueError, "exact current source version"):
            project_country_market_claim(claim, source=source, evidence=evidence, finding=finding, now=NOW)

    def test_rejects_evidence_record_bound_to_another_source_version(self):
        from dataclasses import replace
        source, evidence, finding, claim = records()
        evidence = replace(evidence, source_version="2")
        with self.assertRaisesRegex(ValueError, "exact source record version"):
            project_country_market_claim(
                claim, source=source, evidence=evidence, finding=finding, now=NOW,
            )

    def test_rejects_future_evidence_verification_timestamp(self):
        from dataclasses import replace
        source, evidence, finding, claim = records()
        evidence = replace(evidence, verified_at="2027-01-01T00:00:00Z")
        with self.assertRaisesRegex(ValueError, "missing or in the future"):
            project_country_market_claim(
                claim, source=source, evidence=evidence, finding=finding, now=NOW,
            )

    def test_rejects_scope_mismatch(self):
        from dataclasses import replace
        source, evidence, finding, claim = records()
        other_scope = Scope(group_id="another-group")
        finding = replace(finding, scope=other_scope)
        with self.assertRaisesRegex(ValueError, "scopes do not match"):
            project_country_market_claim(claim, source=source, evidence=evidence, finding=finding, now=NOW)

    def test_rejects_expired_evidence(self):
        with self.assertRaisesRegex(ValueError, "not current"):
            self.project(records(), now="2027-02-01T00:00:00Z")

    def test_source_verified_requires_owner_approved_official_tier_one_source(self):
        data = records(source_status=ResearchStatus.REVIEWED)
        with self.assertRaisesRegex(ValueError, "Owner-approved"):
            self.project(data)
        data = records(source_type=ResearchSourceType.COMPANY_PRIMARY)
        with self.assertRaisesRegex(ValueError, "official registry or regulator"):
            self.project(data)
        data = records(trust_tier=ResearchTrustTier.TIER_2)
        with self.assertRaisesRegex(ValueError, "tier-1"):
            self.project(data)

    def test_supplier_confirmed_requires_company_primary_source(self):
        source, evidence, finding, claim = records(
            source_type=ResearchSourceType.COMPANY_PRIMARY,
            trust_tier=ResearchTrustTier.TIER_2,
            source_status=ResearchStatus.REVIEWED,
        )
        from dataclasses import replace
        claim = replace(claim, evidence_state="SUPPLIER_CONFIRMED")
        signal = project_country_market_claim(
            claim, source=source, evidence=evidence, finding=finding, now=NOW,
        )
        self.assertEqual(signal.evidence_state, "SUPPLIER_CONFIRMED")
        source, evidence, finding, claim = records()
        claim = replace(claim, evidence_state="SUPPLIER_CONFIRMED")
        with self.assertRaisesRegex(ValueError, "company-primary"):
            project_country_market_claim(
                claim, source=source, evidence=evidence, finding=finding, now=NOW,
            )

    def test_claim_requires_valid_time_window_and_typed_versions(self):
        with self.assertRaisesRegex(ValueError, "expires_at must be later"):
            CountryMarketEvidenceClaim(
                product_key="apples", country_code="PL", country_name="Poland",
                role="production", evidence_state="SOURCE_VERIFIED",
                evidence_id="e", evidence_version=1, source_id="s", source_version=1,
                finding_id="f", finding_version=1,
                observed_at="2026-12-20T00:00:00Z", expires_at="2026-12-20T00:00:00Z",
                rationale="test",
            )


if __name__ == "__main__":
    unittest.main()
