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


    def test_rls_default_denies_non_owner_role_without_policy(self):
        """Characterize PostgreSQL's default-deny behavior; do not create a policy."""
        # Each test receives a fresh schema; prepare the TIA tables explicitly.
        apply_tia_business_postgres_migrations(self.connection)
        self.connection.commit()

        role = "tia_rls_probe_" + uuid4().hex
        probe = None
        self.connection.execute(f'CREATE ROLE "{role}" NOLOGIN')
        self.connection.execute(
            f'GRANT USAGE ON SCHEMA "{self.schema}" TO "{role}"'
        )
        self.connection.execute(
            f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE tia_trade_requests TO "{role}"'
        )
        self.connection.execute(
            """
            INSERT INTO tia_trade_requests
                (request_id, group_id, company_id, business_id, status, version, record_json)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            ("REQ-RLS-PROBE", "GRP-001", "CO-001", "BUS-001", "draft", 1, "{}"),
        )
        self.connection.commit()

        try:
            with self.connection.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM pg_policies "
                    "WHERE schemaname = %s AND tablename = 'tia_trade_requests'",
                    (self.schema,),
                )
                self.assertEqual(cur.fetchone()[0], 0)

            probe = psycopg.connect(DSN)
            probe.execute(f'SET search_path TO "{self.schema}"')
            probe.commit()
            probe.execute(f'SET ROLE "{role}"')
            probe.commit()

            self.assertEqual(
                probe.execute(
                    "SELECT COUNT(*) FROM tia_trade_requests "
                    "WHERE request_id = 'REQ-RLS-PROBE'"
                ).fetchone()[0],
                0,
                "a non-owner role with table SELECT privilege must not see rows without an RLS policy",
            )
            self.assertEqual(
                probe.execute(
                    "UPDATE tia_trade_requests SET status = 'closed' "
                    "WHERE request_id = 'REQ-RLS-PROBE'"
                ).rowcount,
                0,
            )
            self.assertEqual(
                probe.execute(
                    "DELETE FROM tia_trade_requests WHERE request_id = 'REQ-RLS-PROBE'"
                ).rowcount,
                0,
            )
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                probe.execute(
                    """
                    INSERT INTO tia_trade_requests
                        (request_id, group_id, company_id, business_id, status, version, record_json)
                    VALUES ('REQ-RLS-DENIED', 'GRP-001', 'CO-001', 'BUS-001', 'draft', 1, '{}')
                    """
                )
            probe.rollback()
            probe.execute("RESET ROLE")
            probe.commit()
        finally:
            if probe is not None:
                probe.close()
            self.connection.rollback()
            self.connection.execute(
                f'REVOKE ALL PRIVILEGES ON TABLE tia_trade_requests FROM "{role}"'
            )
            self.connection.execute(
                f'REVOKE ALL PRIVILEGES ON SCHEMA "{self.schema}" FROM "{role}"'
            )
            self.connection.execute(f'DROP ROLE "{role}"')
            self.connection.commit()

        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_trade_requests WHERE request_id = %s",
                ("REQ-RLS-PROBE",),
            ).fetchone()[0],
            1,
            "the table owner should still see its own row, demonstrating the owner bypass case",
        )


if __name__ == "__main__":
    unittest.main()
