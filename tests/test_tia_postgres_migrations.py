"""Integration tests for the ordered TIA business PostgreSQL migration plan."""
from __future__ import annotations

import os
import unittest
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from tia.postgres_migrations import (
    TIA_BUSINESS_POSTGRES_MIGRATION_PLAN,
    apply_tia_business_postgres_migrations,
    verify_tia_business_postgres_migrations,
)


@unittest.skipUnless(DSN and psycopg, "requires disposable PostgreSQL 17 and AI_GROUP_POSTGRES_DSN")
class TIABusinessPostgresMigrationTests(unittest.TestCase):
    def setUp(self):
        self.schema = "tia_migrations_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def test_ordered_plan_applies_verifies_and_is_idempotent(self):
        first = apply_tia_business_postgres_migrations(self.connection)
        self.assertEqual(len(first), len(TIA_BUSINESS_POSTGRES_MIGRATION_PLAN))
        self.assertTrue(all(item.current_version == 1 for item in first))
        self.assertTrue(all(item.applied_versions == (1,) for item in first))

        verified = verify_tia_business_postgres_migrations(self.connection)
        self.assertEqual(len(verified), len(TIA_BUSINESS_POSTGRES_MIGRATION_PLAN))
        self.assertTrue(all(item.applied_versions == () for item in verified))

        second = apply_tia_business_postgres_migrations(self.connection)
        self.assertTrue(all(item.applied_versions == () for item in second))

        with self.connection.cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*)
                  FROM pg_class c
                  JOIN pg_namespace n ON n.oid = c.relnamespace
                 WHERE n.nspname = %s
                   AND c.relkind = 'r'
                   AND c.relrowsecurity
                   AND c.relname = ANY(%s)
                """,
                (
                    self.schema,
                    [
                        "tia_trade_requests",
                        "tia_counterparties",
                        "tia_discovery_candidates",
                        "tia_source_evidence",
                        "tia_claim_assessments",
                        "tia_supplier_offers",
                        "tia_rfq_drafts",
                        "tia_commercial_analyses",
                        "tia_offer_risk_reviews",
                        "tia_reports",
                        "tia_operational_assessments",
                        "tia_d03_research_project_links",
                        "tia_verification_checks",
                        "ai_group_schema_migrations",
                    ],
                ),
            )
            self.assertEqual(cur.fetchone()[0], 14)
            cur.execute(
                """
                SELECT to_regclass(%s), to_regclass(%s)
                """,
                (
                    f"{self.schema}.tia_agent_tasks",
                    f"{self.schema}.tia_model_invocations",
                ),
            )
            self.assertEqual(cur.fetchone(), (None, None))


if __name__ == "__main__":
    unittest.main()
