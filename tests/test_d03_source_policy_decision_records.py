"""Contract tests for D03 immutable source-policy decision records."""
import unittest

from group_foundation.models import Scope
from group_operating_systems.research.retrieval_policy import PolicyVerification
from group_operating_systems.research.source_policy_decisions import (
    D03SourcePolicyDecisionReceiptAdapter,
    SourcePolicyDecision,
    SourcePolicyDecisionRecord,
    SourcePolicyDimension,
    SourcePolicyDimensionDecision,
)


class DecisionReader:
    def __init__(self, record):
        self.record = record

    def find_current_decision(self, **kwargs):
        return self.record


class AuthorityVerifier:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    def verify_record(self, record):
        self.calls.append(record.decision_id)
        return self.accepted


class SourcePolicyDecisionAdapterTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-1", company_id="CO-1", business_id="BUS-1")
        dimensions = tuple(
            SourcePolicyDimensionDecision(
                dimension=dimension,
                decision=SourcePolicyDecision.APPROVED,
                policy_ref=ref,
                evidence_ref=f"evidence:{dimension.value}",
                evidence_sha256=("a" * 64),
            )
            for dimension, ref in (
                (SourcePolicyDimension.TERMS, "terms:v1"),
                (SourcePolicyDimension.LICENSE, "license:v1"),
                (SourcePolicyDimension.ACCESS, "access:v1"),
                (SourcePolicyDimension.ROBOTS, "robots:v1"),
            )
        )
        self.record = SourcePolicyDecisionRecord(
            decision_id="D03-POLICY-DECISION-1",
            source_id="SRC-1",
            source_version=4,
            scope=self.scope,
            source_locator="https://registry.example/companies",
            permitted_use="Public company research",
            retrieval_mode="automated_http_v1",
            purpose="TIA supplier verification",
            dimensions=dimensions,
            disposition=SourcePolicyDecision.APPROVED,
            reviewer_id="EMP-QUALIFIED-REVIEWER",
            reviewer_authority_ref="authority:source-policy-reviewer:v3",
            reviewed_at="2026-12-20T10:00:00Z",
            expires_at="2027-01-20T10:00:00Z",
            record_digest="b" * 64,
            signature_ref="signature:decision-1",
        )
        self.authority = AuthorityVerifier()
        self.adapter = D03SourcePolicyDecisionReceiptAdapter(
            decision_reader=DecisionReader(self.record),
            authority_verifier=self.authority,
            verifier_id="d03-decision-record-adapter:v1",
        )

    def verify(self, **overrides):
        args = dict(
            source_locator="https://registry.example/companies",
            source_id="SRC-1",
            source_version=4,
            scope=self.scope,
            permitted_use="Public company research",
            retrieval_mode="automated_http_v1",
            purpose="TIA supplier verification",
            terms_ref="terms:v1",
            license_ref="license:v1",
            access_policy_ref="access:v1",
            robots_policy_ref="robots:v1",
            now="2026-12-26T10:00:00Z",
        )
        args.update(overrides)
        return self.adapter.verify_source_policy(**args)

    def test_approved_record_maps_to_exact_typed_receipt(self):
        receipt = self.verify()
        self.assertTrue(receipt.matches(
            source_id="SRC-1", source_version=4, scope=self.scope,
            source_locator="https://registry.example/companies",
            permitted_use="Public company research",
            retrieval_mode="automated_http_v1",
            purpose="TIA supplier verification",
            terms_ref="terms:v1", license_ref="license:v1",
            access_policy_ref="access:v1", robots_policy_ref="robots:v1",
            now="2026-12-26T10:00:00Z",
        ))
        self.assertEqual(receipt.verification_ref, "D03-POLICY-DECISION-1")
        self.assertEqual(receipt.verifier_id, "d03-decision-record-adapter:v1")
        self.assertEqual(len(self.authority.calls), 1)

    def test_authority_verifier_rejection_fails_closed(self):
        self.authority.accepted = False
        with self.assertRaisesRegex(ValueError, "signature or reviewer authority"):
            self.verify()

    def test_source_version_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "binding mismatch"):
            self.verify(source_version=5)

    def test_policy_reference_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "policy reference mismatch"):
            self.verify(robots_policy_ref="robots:v2")

    def test_expired_record_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "not current"):
            self.verify(now="2027-01-20T10:00:00Z")

    def test_missing_record_fails_closed(self):
        self.adapter.decision_reader.record = None
        with self.assertRaisesRegex(ValueError, "decision record is missing"):
            self.verify()

    def test_rejected_dimension_never_maps_to_verified(self):
        from dataclasses import replace
        rejected = replace(
            self.record.dimensions[0],
            decision=SourcePolicyDecision.REJECTED,
            evidence_ref=None,
            evidence_sha256=None,
        )
        record = replace(
            self.record,
            dimensions=(rejected,) + self.record.dimensions[1:],
            disposition=SourcePolicyDecision.REJECTED,
        )
        self.adapter.decision_reader.record = record
        receipt = self.verify()
        self.assertEqual(receipt.terms_verification, PolicyVerification.REJECTED)
        self.assertIsNone(receipt.terms_evidence_ref)
        self.assertNotEqual(receipt.license_verification, PolicyVerification.VERIFIED)


if __name__ == "__main__":
    unittest.main()
