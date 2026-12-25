"""Disposable-PostgreSQL conformance for the D03 research repository."""
from __future__ import annotations

import os
import unittest
from dataclasses import replace
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from group_operating_systems.research.models import (
    ResearchSource, ResearchEvidence, ResearchCoverageAssertion, ResearchStatus,
    ResearchSourceType, ResearchTrustTier, ResearchEvidenceStatus,
    ResearchCoverageDimension, ResearchCoverageDisposition, ResearchCoverageFreshness,
)
from group_operating_systems.research.repository import (
    ResearchRecordConflict, ResearchRecordNotFound,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
)
from group_operating_systems.research.postgres_repository import (
    PostgreSQLResearchRepository,
    apply_research_postgres_migrations,
    verify_research_postgres_migrations,
)

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires disposable PostgreSQL and AI_GROUP_POSTGRES_DSN")
class PostgreSQLResearchRepositoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = "d03_research_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{cls.schema}"')
        cls.connection = psycopg.connect(DSN)
        cls.connection.execute(f'SET search_path TO "{cls.schema}"')
        cls.connection.commit()
        results = apply_research_postgres_migrations(cls.connection)
        if results.current_version != 1:
            raise AssertionError("D03 PostgreSQL migration version was not applied")
        if results.applied_versions != (1,):
            raise AssertionError("D03 PostgreSQL migration did not apply exactly once")
        cls.repository = PostgreSQLResearchRepository(cls.connection)

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{cls.schema}" CASCADE')

    def setUp(self):
        self.connection.execute("TRUNCATE group_research_records, group_research_retrieval_grants")
        self.connection.commit()
        self.scope = Scope("GRP-D03", company_id="CO-D03", business_id="BUS-D03")
        self.source = ResearchSource(
            "SRC-D03-001", self.scope, "Official registry",
            ResearchSourceType.OFFICIAL_REGISTRY, ResearchTrustTier.TIER_1,
            "https://registry.example.invalid", "Public registry research",
            "terms://registry-v1", "license://public-v1", "access://read",
            "robots://manual", "manual", 30, "EMP-RESEARCHER",
            "2026-12-24T10:00:00Z",
        )

    def test_migration_is_read_verifiable_and_rls_is_enabled(self):
        verified = verify_research_postgres_migrations(self.connection)
        self.assertEqual(verified.current_version, 1)
        with self.connection.cursor() as cur:
            cur.execute(
                """SELECT relrowsecurity FROM pg_class
                   WHERE oid = to_regclass('group_research_records')"""
            )
            self.assertTrue(cur.fetchone()[0])
            cur.execute(
                """SELECT COUNT(*) FROM pg_policies
                   WHERE schemaname = current_schema()
                     AND tablename IN ('group_research_records',
                                       'group_research_retrieval_grants')"""
            )
            self.assertEqual(cur.fetchone()[0], 0)

    def test_non_owner_runtime_role_is_default_denied_without_scope_policy(self):
        self.repository.create("source", self.source)
        self.connection.commit()

        role_name = "d03_runtime_" + uuid4().hex
        role_created = False
        try:
            with self.connection.cursor() as cur:
                cur.execute(f'CREATE ROLE "{role_name}" NOLOGIN')
                cur.execute(
                    f'GRANT USAGE ON SCHEMA "{self.schema}" TO "{role_name}"'
                )
                cur.execute(
                    f'GRANT SELECT, INSERT ON group_research_records TO "{role_name}"'
                )
            self.connection.commit()
            role_created = True

            self.connection.execute(f'SET ROLE "{role_name}"')
            self.assertEqual(
                role_name,
                self.connection.execute("SELECT current_user").fetchone()[0],
            )
            # RLS is enabled and there is deliberately no tenant policy.
            # A non-owner role with ordinary SQL privileges must see no rows.
            self.assertEqual(
                (),
                tuple(self.connection.execute(
                    "SELECT record_id FROM group_research_records"
                ).fetchall()),
            )
            # INSERT must fail closed rather than relying on caller predicates.
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                self.connection.execute(
                    """INSERT INTO group_research_records
                       (record_type, record_id, group_id, company_id, business_id,
                        project_id, status, version, record_json)
                       VALUES ('source', 'RLS-BYPASS-ATTEMPT', 'GRP-D03',
                               'CO-D03', 'BUS-D03', NULL, 'draft', 1, '{}')"""
                )
        finally:
            self.connection.rollback()
            if role_created:
                self.connection.execute("RESET ROLE")
                self.connection.execute(f'DROP OWNED BY "{role_name}"')
                self.connection.execute(f'DROP ROLE "{role_name}"')
                self.connection.commit()

    def test_round_trip_and_exact_scope_enumeration(self):
        self.repository.create("source", self.source)
        self.connection.commit()
        self.assertEqual(self.repository.get("source", self.source.source_id), self.source)
        self.assertEqual(
            self.repository.list_for_scope("source", self.scope),
            (self.source,),
        )
        other = Scope("GRP-D03", company_id="CO-D03", business_id="BUS-OTHER")
        self.assertEqual(self.repository.list_for_scope("source", other), ())

    def test_duplicate_and_missing_records_map_to_domain_errors(self):
        self.repository.create("source", self.source)
        self.connection.commit()
        with self.assertRaises(ResearchRecordConflict):
            self.repository.create("source", self.source)
        self.connection.rollback()
        with self.assertRaises(ResearchRecordNotFound):
            self.repository.get("source", "SRC-MISSING")

    def test_optimistic_version_conflict_and_caller_owned_rollback(self):
        self.repository.create("source", self.source)
        self.connection.commit()
        reviewed = replace(
            self.source, status=ResearchStatus.REVIEWED,
            reviewed_by="EMP-REVIEWER", reviewed_at="2026-12-24T11:00:00Z",
            version=2,
        )
        with self.connection.transaction():
            self.repository.save("source", reviewed, expected_version=1)
            self.assertEqual(self.repository.get("source", self.source.source_id), reviewed)
        self.assertEqual(self.repository.get("source", self.source.source_id), reviewed)
        with self.assertRaises(ResearchRecordConflict):
            self.repository.save("source", reviewed, expected_version=1)
        self.connection.rollback()

    def test_retrieval_grant_round_trip_scope_isolation_and_revocation(self):
        grant = SourceRetrievalAuthorizationGrant(
            grant_id="GRANT-D03-001",
            source_id="SRC-D03-001",
            source_version=1,
            scope=self.scope,
            origin="https://registry.example.invalid",
            path_prefix="/public",
            purpose="D03 source retrieval",
            permitted_use="TIA research analysis",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            terms_ref="terms://registry-v1",
            license_ref="license://public-v1",
            access_policy_ref="access://read",
            robots_policy_ref="robots://manual",
            approval_ref="APR-D03-GRANT-001",
            approved_by="EMP-OWNER",
            approved_at="2026-12-24T10:00:00Z",
            effective_at="2026-12-24T10:00:00Z",
            expires_at="2027-01-24T10:00:00Z",
            policy_verification_ref="policy-verification://D03-001",
        )
        self.repository.create_retrieval_grant(grant)
        self.connection.commit()
        self.assertEqual(
            self.repository.get_retrieval_grant(grant.grant_id, scope=self.scope),
            grant,
        )
        other = Scope("GRP-D03", company_id="CO-D03", business_id="BUS-OTHER")
        self.assertIsNone(
            self.repository.get_retrieval_grant(grant.grant_id, scope=other)
        )
        revoked = self.repository.revoke_retrieval_grant(grant.grant_id, scope=self.scope)
        self.assertTrue(revoked.revoked)
        self.connection.commit()
        self.assertTrue(
            self.repository.get_retrieval_grant(grant.grant_id, scope=self.scope).revoked
        )

    def test_coverage_assertion_requires_exact_approved_source_and_verified_evidence(self):
        self.repository.create("source", self.source)
        reviewed = replace(
            self.source, status=ResearchStatus.REVIEWED,
            reviewed_by="EMP-REVIEWER", reviewed_at="2026-12-24T10:30:00Z",
            version=2,
        )
        self.repository.save("source", reviewed, expected_version=1)
        approved = replace(
            reviewed, status=ResearchStatus.APPROVED,
            owner_approval_ref="APR-D03-SOURCE-001", version=3,
        )
        self.repository.save("source", approved, expected_version=2)
        evidence = ResearchEvidence(
            evidence_id="EVD-D03-001",
            project_id="PROJ-D03-001",
            source_id=approved.source_id,
            scope=self.scope,
            source_url=approved.source_locator,
            publisher="Official registry",
            title="Registry coverage record",
            published_at="2026-12-20T10:00:00Z",
            retrieved_at="2026-12-24T10:00:00Z",
            document_ref="object://d03/evidence/001",
            content_hash="a" * 64,
            source_version=str(approved.version),
            extraction_method="manual_reference_capture",
            prepared_by="EMP-RESEARCHER",
            status=ResearchEvidenceStatus.CAPTURED,
        )
        self.repository.create("evidence", evidence)
        verified_evidence = replace(
            evidence, status=ResearchEvidenceStatus.VERIFIED,
            verified_by="EMP-VERIFIER", verified_at="2026-12-24T10:45:00Z",
            version=2,
        )
        self.repository.save("evidence", verified_evidence, expected_version=1)
        assertion = ResearchCoverageAssertion(
            assertion_id="COV-D03-001",
            source_id=approved.source_id,
            source_version=approved.version,
            assertion_version=1,
            scope=self.scope,
            dimension=ResearchCoverageDimension.GEOGRAPHY,
            coverage_disposition=ResearchCoverageDisposition.SUPPORTED,
            claim_label="Registry coverage for target geography",
            evidence_refs=(evidence.evidence_id,),
            freshness_state=ResearchCoverageFreshness.FRESH,
            created_by="EMP-RESEARCHER",
            created_at="2026-12-24T11:00:00Z",
            limitations="Synthetic conformance fixture only",
        )
        self.repository.create("coverage_assertion", assertion)
        self.connection.commit()
        self.assertEqual(
            self.repository.list_coverage_for_sources(
                ((approved.source_id, approved.version),), self.scope,
            ),
            (assertion,),
        )
        wrong_scope = Scope("GRP-D03", company_id="CO-D03", business_id="BUS-OTHER")
        self.assertEqual(
            self.repository.list_coverage_for_sources(
                ((approved.source_id, approved.version),), wrong_scope,
            ),
            (),
        )

    def test_transaction_rollback_remains_with_caller(self):
        try:
            with self.connection.transaction():
                self.repository.create("source", self.source)
                raise RuntimeError("rollback probe")
        except RuntimeError:
            pass
        with self.assertRaises(ResearchRecordNotFound):
            self.repository.get("source", self.source.source_id)
        self.connection.rollback()


if __name__ == "__main__":
    unittest.main()
