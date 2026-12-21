"""D03 durable source retrieval-grant lifecycle tests."""
import sqlite3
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
            source_policy_verifier=object(),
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

    def test_create_read_and_revoke_grant_persists_across_repository_restart(self):
        grant = self.grant()
        created = self.service.create_source_retrieval_grant(
            actor(), grant, correlation_id="grant-create",
        )
        self.assertEqual(created, grant)
        self.assertEqual(self.audit.events[-1]["action"], "research.source.retrieval_grant.created")

        reopened = SQLiteResearchRepository(self.connection)
        self.repository = reopened
        self.service.repository = reopened
        read = self.service.read_source_retrieval_grant(
            actor(), "GRANT-1", source_id="SRC-1", source_version=3,
            scope=self.scope, purpose="TIA point-of-use grant lookup",
            correlation_id="grant-read",
        )
        self.assertEqual(read, grant)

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
        self.service.create_source_retrieval_grant(
            actor(), grant, correlation_id="adapter-create",
        )
        adapter = D03ResearchApplicationServiceAdapter(self.service)

        read = adapter.read_source_retrieval_grant(
            actor(), grant_id="GRANT-1", source_id="SRC-1",
            source_version=3, scope=self.scope,
            purpose="TIA supplier website inspection",
            correlation_id="adapter-read",
        )
        self.assertEqual(read, grant)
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

    def test_unverified_policy_cannot_be_persisted(self):
        with self.assertRaisesRegex(ResearchServiceError, "must be VERIFIED"):
            self.service.create_source_retrieval_grant(
                actor(), self.grant(robots_verification=PolicyVerification.UNKNOWN),
                correlation_id="unknown-policy",
            )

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
