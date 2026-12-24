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
    ResearchSource, ResearchStatus, ResearchSourceType, ResearchTrustTier,
)
from group_operating_systems.research.repository import (
    ResearchRecordConflict, ResearchRecordNotFound,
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
        if not all(item.current_version == 1 for item in results):
            raise AssertionError("D03 PostgreSQL migration version was not applied")
        if not all(item.applied_versions == (1,) for item in results):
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
        self.assertTrue(all(item.current_version == 1 for item in verified))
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
