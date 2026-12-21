"""D03 durable source retrieval-grant lifecycle tests."""
import sqlite3
from dataclasses import replace
import unittest
from contextlib import nullcontext

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.research.models import (
    ResearchSource, ResearchSourceType, ResearchTrustTier, ResearchStatus,
)
from group_operating_systems.research.repository import (
    SQLiteResearchRepository, ResearchRecordConflict,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
    SourcePolicyVerificationReceipt,
)
from group_operating_systems.research.service import (
    ResearchIntelligenceApplicationService, ResearchServiceError,
)


def actor(employee="EMP-OWNER"):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="P-" + employee, employee_id=employee,
            issuer="https://synthetic.invalid", subject=employee,
        ),
        authenticated_at="2026-12-20T10:00:00Z",
        authentication_method="synthetic_test",
        expires_at=1797860000,
        session_id="session:" + employee,
    )


class ContextVerifier:
    def verify(self, context):
        return context


class Authorizer:
    def require_scope(self, employee, permission, scope):
        if employee == "EMP-DENIED" or not permission or not isinstance(scope, Scope):
            raise PermissionError("denied")


class QualifiedReviewer:
    def is_qualified_reviewer(self, employee, *, review_type, scope):
        return employee == "EMP-OWNER" and review_type == "source_retrieval_grant"


class SourcePolicyVerifier:
    def __init__(self, *, accepted=True):
        self.accepted = accepted
        self.calls = []

    def verify_source_policy(
        self, locator, *, source_id, source_version, scope, permitted_use,
        retrieval_mode, purpose, terms_ref, license_ref, access_policy_ref,
        robots_policy_ref, now,
    ):
        self.calls.append({
            "locator": locator, "source_id": source_id,
            "source_version": source_version, "scope": scope,
            "terms_ref": terms_ref, "license_ref": license_ref,
            "access_policy_ref": access_policy_ref,
            "robots_policy_ref": robots_policy_ref, "permitted_use": permitted_use,
            "retrieval_mode": retrieval_mode, "purpose": purpose, "now": now,
        })
        verified = self.accepted
        status = PolicyVerification.VERIFIED if verified else PolicyVerification.UNKNOWN
        return SourcePolicyVerificationReceipt(
            verification_ref="policy-verification:" + source_id,
            verifier_id="synthetic-d03-policy-verifier",
            source_id=source_id, source_version=source_version, scope=scope,
            source_locator=locator, permitted_use=permitted_use,
            retrieval_mode=retrieval_mode, purpose=purpose,
            terms_ref=terms_ref, license_ref=license_ref,
            access_policy_ref=access_policy_ref, robots_policy_ref=robots_policy_ref,
            terms_verification=status, license_verification=status,
            access_verification=status, robots_verification=status,
            terms_evidence_ref="evidence://terms" if verified else None,
            license_evidence_ref="evidence://license" if verified else None,
            access_evidence_ref="evidence://access" if verified else None,
            robots_evidence_ref="evidence://robots" if verified else None,
            verified_at=now, expires_at="2027-01-20T09:00:00Z",
        )


class ApprovalVerifier:
    def verify_approved_request(self, ref, *, task_id, scope):
        return ref == "APR-" + task_id


class AuditSink:
    def __init__(self):
        self.events = []

    def record_research_event(self, **event):
        self.events.append(event)


class RetrievalGrantLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteResearchRepository(self.connection)
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
        self.audit = AuditSink()
        # Construct the real D03 Application Service with isolated synthetic ports.
        self.service = ResearchIntelligenceApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=Authorizer(),
            source_policy_verifier=SourcePolicyVerifier(),
            evidence_capture_verifier=object(),
            document_storage_verifier=object(),
            qualified_reviewer=QualifiedReviewer(),
            finding_verifier=object(),
            report_verifier=object(),
            approval_verifier=ApprovalVerifier(),
            repository=self.repository,
            audit_sink=self.audit,
            transaction_context=nullcontext,
            permission_refs={
                key: "permission:" + key for key in (
                    "source.create", "source.review", "source.approve",
                    "project.create", "project.activate", "evidence.capture",
                    "evidence.verify", "finding.create", "finding.review",
                    "report.create", "report.review", "report.approve", "research.read",
                )
            },
            clock=lambda: "2026-12-20T10:00:00Z",
            retrieval_grant_permission_refs={
                "create": "permission:retrieval_grant.create",
                "read": "permission:retrieval_grant.read",
                "revoke": "permission:retrieval_grant.revoke",
            },
        )
        draft = ResearchSource(
            source_id="SRC-1", scope=self.scope, name="Official Registry",
            source_type=ResearchSourceType.OFFICIAL_REGISTRY,
            trust_tier=ResearchTrustTier.TIER_1,
            source_locator="https://registry.example.invalid/companies",
            permitted_use="Public company research",
            terms_ref="terms://registry-v1",
            license_ref="license://public-v1",
            access_policy_ref="access://public",
            robots_policy_ref="robots://allow",
            retrieval_mode="automated_http_v1", rate_limit_per_minute=10,
            created_by="EMP-CREATOR", created_at="2026-12-01T00:00:00Z",
        )
        self.repository.create("source", draft)
        from dataclasses import replace
        reviewed = replace(
            draft, status=ResearchStatus.REVIEWED,
            reviewed_by="EMP-REVIEWER", reviewed_at="2026-12-02T00:00:00Z",
            version=2,
        )
        self.repository.save("source", reviewed, expected_version=1)
        approved = replace(
            reviewed, status=ResearchStatus.APPROVED,
            owner_approval_ref="APR-SRC-1", version=3,
        )
        self.repository.save("source", approved, expected_version=2)

    def tearDown(self):
        self.connection.close()

    def grant(self, **overrides):
        values = dict(
            grant_id="GRANT-1", source_id="SRC-1", source_version=3,
            scope=self.scope, origin="https://registry.example.invalid",
            path_prefix="/companies", purpose="TIA supplier verification",
            permitted_use="Public company research",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            terms_ref="terms://registry-v1",
            license_ref="license://public-v1",
            access_policy_ref="access://public",
            robots_policy_ref="robots://allow",
            approval_ref="APR-GRANT-1", approved_by="EMP-OWNER",
            approved_at="2026-12-20T09:00:00Z",
            effective_at="2026-12-20T09:00:00Z",
            expires_at="2027-01-20T09:00:00Z",
        )
        values.update(overrides)
        return SourceRetrievalAuthorizationGrant(**values)

    def test_grant_creation_revalidates_all_source_policy_references(self):
        verifier = self.service.source_policy_verifier
        self.service.create_source_retrieval_grant(
            actor(), self.grant(), correlation_id="policy-verifier-positive",
        )
        self.assertEqual(len(verifier.calls), 1)
        self.assertEqual(verifier.calls[0], {
            "locator": "https://registry.example.invalid/companies",
            "source_id": "SRC-1",
            "source_version": 3,
            "scope": self.scope,
            "terms_ref": "terms://registry-v1",
            "license_ref": "license://public-v1",
            "access_policy_ref": "access://public",
            "robots_policy_ref": "robots://allow",
            "permitted_use": "Public company research",
            "retrieval_mode": "automated_http_v1",
            "purpose": "TIA supplier verification",
            "now": "2026-12-20T10:00:00Z",
        })

    def test_grant_creation_rejects_policy_verifier_negative_result(self):
        self.service.source_policy_verifier = SourcePolicyVerifier(accepted=False)
        with self.assertRaisesRegex(
            ResearchServiceError,
            "source policy receipt is unverified, stale, incomplete or mismatched",
        ):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(), correlation_id="policy-verifier-negative",
            )
        self.assertIsNone(
            self.repository.get_retrieval_grant("GRANT-1", scope=self.scope)
        )

    def test_grant_creation_rejects_legacy_boolean_verifier_result(self):
        class LegacyBooleanVerifier:
            def verify_source_policy(inner_self, *args, **kwargs):
                return True

        self.service.source_policy_verifier = LegacyBooleanVerifier()
        with self.assertRaisesRegex(
            ResearchServiceError,
            "must return a typed verification receipt",
        ):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(), correlation_id="policy-verifier-legacy-bool",
            )
        self.assertIsNone(
            self.repository.get_retrieval_grant("GRANT-1", scope=self.scope)
        )

    def test_grant_creation_rejects_receipt_bound_to_another_source_version(self):
        class WrongVersionVerifier(SourcePolicyVerifier):
            def verify_source_policy(inner_self, *args, **kwargs):
                receipt = super().verify_source_policy(*args, **kwargs)
                return replace(receipt, source_version=receipt.source_version + 1)

        self.service.source_policy_verifier = WrongVersionVerifier()
        with self.assertRaisesRegex(
            ResearchServiceError,
            "source policy receipt is unverified, stale, incomplete or mismatched",
        ):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(), correlation_id="policy-verifier-wrong-version",
            )
        self.assertIsNone(
            self.repository.get_retrieval_grant("GRANT-1", scope=self.scope)
        )

    def test_grant_creation_fails_closed_without_policy_verifier_contract(self):
        self.service.source_policy_verifier = object()
        with self.assertRaisesRegex(
            ResearchServiceError,
            "source policy verifier is required",
        ):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(), correlation_id="policy-verifier-missing",
            )
        self.assertIsNone(
            self.repository.get_retrieval_grant("GRANT-1", scope=self.scope)
        )

    def test_create_read_and_revoke_grant_persists_across_repository_restart(self):
        grant = self.grant()
        created = self.service.create_source_retrieval_grant(
            actor(), grant, correlation_id="grant-create",
        )
        self.assertEqual(created, replace(
            grant, policy_verification_ref="policy-verification:SRC-1",
        ))
        self.assertEqual(self.audit.events[-1]["action"], "research.source.retrieval_grant.created")

        reopened = SQLiteResearchRepository(self.connection)
        self.repository = reopened
        self.service.repository = reopened
        read = self.service.read_source_retrieval_grant(
            actor(), "GRANT-1", source_id="SRC-1", source_version=3,
            scope=self.scope, purpose="TIA point-of-use grant lookup",
            correlation_id="grant-read",
        )
        self.assertEqual(read, created)

        revoked = self.service.revoke_source_retrieval_grant(
            actor(), "GRANT-1", scope=self.scope, correlation_id="grant-revoke",
        )
        self.assertTrue(revoked.revoked)
        reopened_again = SQLiteResearchRepository(self.connection)
        persisted = reopened_again.get_retrieval_grant("GRANT-1", scope=self.scope)
        self.assertTrue(persisted.revoked)
        self.assertEqual(self.audit.events[-1]["status"], "revoked")

    def test_real_d03_application_service_grant_read_crosses_tia_adapter(self):
        from tia.research_integration.d03_adapter import (
            D03ResearchApplicationServiceAdapter,
        )

        grant = self.grant()
        created = self.service.create_source_retrieval_grant(
            actor(), grant, correlation_id="adapter-create",
        )
        adapter = D03ResearchApplicationServiceAdapter(self.service)

        read = adapter.read_source_retrieval_grant(
            actor(), grant_id="GRANT-1", source_id="SRC-1",
            source_version=3, scope=self.scope,
            purpose="TIA supplier website inspection",
            correlation_id="adapter-read",
        )
        self.assertEqual(read, created)
        self.assertEqual(
            self.audit.events[-1]["action"],
            "research.source.retrieval_grant.read",
        )

        revoked = self.service.revoke_source_retrieval_grant(
            actor(), "GRANT-1", scope=self.scope,
            correlation_id="adapter-revoke",
        )
        self.assertTrue(revoked.revoked)
        read_after_revoke = adapter.read_source_retrieval_grant(
            actor(), grant_id="GRANT-1", source_id="SRC-1",
            source_version=3, scope=self.scope,
            purpose="TIA supplier website inspection",
            correlation_id="adapter-read-revoked",
        )
        self.assertTrue(read_after_revoke.revoked)

    def test_manual_source_cannot_receive_an_automated_retrieval_grant(self):
        from dataclasses import replace

        draft = ResearchSource(
            source_id="SRC-MANUAL", scope=self.scope, name="Manual Registry",
            source_type=ResearchSourceType.OFFICIAL_REGISTRY,
            trust_tier=ResearchTrustTier.TIER_1,
            source_locator="https://registry.example.invalid/companies",
            permitted_use="Public company research",
            terms_ref="terms://registry-v1",
            license_ref="license://public-v1",
            access_policy_ref="access://public",
            robots_policy_ref="robots://allow",
            retrieval_mode="manual", rate_limit_per_minute=10,
            created_by="EMP-CREATOR", created_at="2026-12-01T00:00:00Z",
        )
        self.repository.create("source", draft)
        reviewed = replace(
            draft, status=ResearchStatus.REVIEWED,
            reviewed_by="EMP-REVIEWER", reviewed_at="2026-12-02T00:00:00Z",
            version=2,
        )
        self.repository.save("source", reviewed, expected_version=1)
        approved = replace(
            reviewed, status=ResearchStatus.APPROVED,
            owner_approval_ref="APR-SRC-MANUAL", version=3,
        )
        self.repository.save("source", approved, expected_version=2)

        with self.assertRaisesRegex(ResearchServiceError, "automated_http_v1"):
            self.service.create_source_retrieval_grant(
                actor(),
                self.grant(
                    grant_id="GRANT-MANUAL", source_id="SRC-MANUAL",
                    approval_ref="APR-GRANT-MANUAL",
                ),
                correlation_id="manual-source-grant",
            )

    def test_grant_path_cannot_escape_approved_source_locator_path(self):
        with self.assertRaisesRegex(ResearchServiceError, "path boundary"):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(path_prefix="/other"),
                correlation_id="grant-path-escape",
            )

    def test_unknown_retrieval_mode_is_rejected_by_d03_source_model(self):
        with self.assertRaises(ValueError):
            ResearchSource(
                source_id="SRC-UNKNOWN", scope=self.scope, name="Unknown Mode",
                source_type=ResearchSourceType.OFFICIAL_REGISTRY,
                trust_tier=ResearchTrustTier.TIER_1,
                source_locator="https://registry.example.invalid",
                permitted_use="Public company research",
                terms_ref="terms://registry-v1",
                license_ref="license://public-v1",
                access_policy_ref="access://public",
                robots_policy_ref="robots://allow",
                retrieval_mode="automatic", rate_limit_per_minute=10,
                created_by="EMP-CREATOR", created_at="2026-12-01T00:00:00Z",
            )

    def test_duplicate_grant_id_is_rejected(self):
        grant = self.grant()
        self.service.create_source_retrieval_grant(actor(), grant, correlation_id="c1")
        with self.assertRaises(ResearchRecordConflict):
            self.service.create_source_retrieval_grant(actor(), grant, correlation_id="c2")

    def test_source_version_scope_and_policy_references_are_exact(self):
        with self.assertRaisesRegex(ResearchServiceError, "exactly match"):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(source_version=2), correlation_id="wrong-version",
            )
        with self.assertRaisesRegex(ResearchServiceError, "exactly match"):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(license_ref="license://other"), correlation_id="wrong-policy",
            )

    def test_caller_supplied_policy_status_is_not_authoritative(self):
        created = self.service.create_source_retrieval_grant(
            actor(), self.grant(robots_verification=PolicyVerification.UNKNOWN),
            correlation_id="caller-status-not-authoritative",
        )
        self.assertEqual(created.robots_verification, PolicyVerification.VERIFIED)
        self.assertEqual(created.policy_verification_ref, "policy-verification:SRC-1")

    def test_missing_lifecycle_permissions_fail_closed(self):
        self.service.retrieval_grant_permission_refs = None
        with self.assertRaisesRegex(ResearchServiceError, "permissions are not configured"):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(), correlation_id="no-permissions",
            )

    def test_read_does_not_expose_grant_for_other_scope_or_source_version(self):
        self.service.create_source_retrieval_grant(
            actor(), self.grant(), correlation_id="grant-create",
        )
        other_scope = Scope("GRP-OTHER", company_id="COMP-OTHER", business_id="BUS-OTHER")
        self.assertIsNone(self.service.read_source_retrieval_grant(
            actor(), "GRANT-1", source_id="SRC-1", source_version=3,
            scope=other_scope, purpose="wrong scope", correlation_id="wrong-scope",
        ))
        self.assertIsNone(self.service.read_source_retrieval_grant(
            actor(), "GRANT-1", source_id="SRC-1", source_version=2,
            scope=self.scope, purpose="wrong version", correlation_id="wrong-version-read",
        ))


if __name__ == "__main__":
    unittest.main()
