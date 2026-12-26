"""D03-to-TIA country-market evidence projection tests over read DTOs."""
import json
import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchFindingReference,
    ResearchSourceReference,
)
from tia.discovery.country_evidence import (
    CountryMarketEvidenceClaim, parse_country_market_claim_payload,
    project_country_market_claim,
)


SCOPE = Scope(group_id="group-1", company_id="company-1", business_id="business-1")
NOW = "2026-12-26T12:00:00Z"


def payload(**overrides):
    data = {
        "schema": "tia.country-market-role.v1",
        "product_key": "fresh-apples",
        "country_code": "PL",
        "country_name": "Poland",
        "role": "production",
        "evidence_state": "SOURCE_VERIFIED",
        "evidence_id": "evidence-1",
        "observed_at": "2026-12-12T00:00:00Z",
        "expires_at": "2027-01-12T00:00:00Z",
        "rationale": "Reviewed official production evidence",
    }
    data.update(overrides)
    return data


def records(*, source_type="official_registry", trust_tier="tier_1_primary",
            source_status="approved", evidence_status=D03EvidenceStatus.VERIFIED,
            finding_status="reviewed", source_version=3, evidence_version=2,
            finding_version=4, scope=SCOPE, evidence_refs=("evidence-1",),
            source_id="source-1", claim_payload=None):
    source = ResearchSourceReference(
        source_id=source_id, source_version=source_version, status=source_status,
        scope=scope, source_type=source_type, trust_tier=trust_tier,
    )
    evidence = ResearchEvidenceReference(
        evidence_id="evidence-1", project_id="project-1", source_id=source_id,
        version=evidence_version, status=evidence_status, scope=scope,
        source_url="https://registry.example/report", document_ref="document-1",
        content_hash="a" * 64, source_version=str(source_version),
        publisher="Official registry", title="Country production statistics",
        published_at="2026-12-10T00:00:00Z", retrieved_at="2026-12-11T00:00:00Z",
        verified_by="verifier" if evidence_status == D03EvidenceStatus.VERIFIED else None,
        verified_at="2026-12-12T00:00:00Z" if evidence_status == D03EvidenceStatus.VERIFIED else None,
    )
    finding = ResearchFindingReference(
        finding_id="finding-1", project_id="project-1", scope=scope,
        claim=json.dumps(claim_payload or payload(), separators=(",", ":")),
        claim_type="country_market_role", evidence_refs=evidence_refs,
        confidence=Decimal("0.95"), confidence_rationale="Direct official evidence",
        limitations="Period-specific", prepared_by="researcher",
        created_at="2026-12-13T00:00:00Z", reviewed_by="reviewer",
        reviewed_at="2026-12-14T00:00:00Z", version=finding_version,
        status=finding_status,
    )
    claim = parse_country_market_claim_payload(finding, source=source, evidence=evidence)
    return source, evidence, finding, claim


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
        data = records(evidence_status=D03EvidenceStatus.CAPTURED)
        with self.assertRaisesRegex(ValueError, "evidence is not verified"):
            self.project(data)

    def test_read_contract_rejects_unreviewed_finding(self):
        with self.assertRaisesRegex(ValueError, "only independently REVIEWED"):
            records(finding_status="draft")

    def test_rejects_wrong_evidence_reference(self):
        source, evidence, finding, claim = records()
        claim = replace(claim, evidence_id="another-evidence")
        with self.assertRaisesRegex(ValueError, "exact evidence version"):
            project_country_market_claim(claim, source=source, evidence=evidence, finding=finding, now=NOW)

    def test_rejects_source_version_mismatch(self):
        source, evidence, finding, claim = records()
        source = replace(source, source_version=2)
        with self.assertRaisesRegex(ValueError, "exact current source version"):
            project_country_market_claim(claim, source=source, evidence=evidence, finding=finding, now=NOW)

    def test_rejects_evidence_record_bound_to_another_source_version(self):
        source, evidence, finding, claim = records()
        evidence = replace(evidence, source_version="2")
        with self.assertRaisesRegex(ValueError, "exact source record version"):
            project_country_market_claim(claim, source=source, evidence=evidence, finding=finding, now=NOW)

    def test_rejects_future_evidence_verification_timestamp(self):
        source, evidence, finding, claim = records()
        evidence = replace(evidence, verified_at="2027-01-01T00:00:00Z")
        with self.assertRaisesRegex(ValueError, "missing or in the future"):
            project_country_market_claim(claim, source=source, evidence=evidence, finding=finding, now=NOW)

    def test_rejects_scope_mismatch(self):
        source, evidence, finding, claim = records()
        other_scope = Scope(group_id="another-group")
        finding = replace(finding, scope=other_scope)
        with self.assertRaisesRegex(ValueError, "scopes do not match"):
            project_country_market_claim(claim, source=source, evidence=evidence, finding=finding, now=NOW)

    def test_rejects_expired_evidence(self):
        with self.assertRaisesRegex(ValueError, "not current"):
            self.project(records(), now="2027-02-01T00:00:00Z")

    def test_source_verified_requires_owner_approved_official_tier_one_source(self):
        data = records(source_status="reviewed")
        with self.assertRaisesRegex(ValueError, "Owner-approved"):
            self.project(data)
        data = records(source_type="company_primary")
        with self.assertRaisesRegex(ValueError, "official registry or regulator"):
            self.project(data)
        data = records(trust_tier="tier_2_reliable_secondary")
        with self.assertRaisesRegex(ValueError, "tier-1"):
            self.project(data)

    def test_supplier_confirmed_requires_company_primary_source(self):
        data = records(
            source_type="company_primary",
            trust_tier="tier_2_reliable_secondary",
            source_status="reviewed",
            claim_payload=payload(evidence_state="SUPPLIER_CONFIRMED"),
        )
        signal = self.project(data)
        self.assertEqual(signal.evidence_state, "SUPPLIER_CONFIRMED")
        data = records(claim_payload=payload(evidence_state="SUPPLIER_CONFIRMED"))
        with self.assertRaisesRegex(ValueError, "company-primary"):
            self.project(data)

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

    def test_parser_rejects_unknown_schema_and_extra_fields(self):
        source, evidence, finding, _ = records()
        wrong_schema = replace(finding, claim=json.dumps(payload(schema="tia.country-market-role.v2")))
        with self.assertRaisesRegex(ValueError, "unsupported"):
            parse_country_market_claim_payload(wrong_schema, source=source, evidence=evidence)
        extra = payload(unreviewed_boolean=True)
        malformed = replace(finding, claim=json.dumps(extra))
        with self.assertRaisesRegex(ValueError, "fields do not match"):
            parse_country_market_claim_payload(malformed, source=source, evidence=evidence)

    def test_parser_rejects_duplicate_json_keys(self):
        source, evidence, finding, _ = records()
        duplicate = finding.claim[:-1] + ',"role":"destination"}'
        malformed = replace(finding, claim=duplicate)
        with self.assertRaisesRegex(ValueError, "duplicate keys"):
            parse_country_market_claim_payload(malformed, source=source, evidence=evidence)

    def test_parser_derives_source_evidence_and_finding_identity_from_d03_records(self):
        source, evidence, finding, claim = records()
        self.assertEqual(claim.source_id, source.source_id)
        self.assertEqual(claim.source_version, source.source_version)
        self.assertEqual(claim.evidence_id, evidence.evidence_id)
        self.assertEqual(claim.evidence_version, evidence.version)
        self.assertEqual(claim.finding_id, finding.finding_id)
        self.assertEqual(claim.finding_version, finding.version)


if __name__ == "__main__":
    unittest.main()
