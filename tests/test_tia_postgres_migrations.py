"""Integration tests for the ordered TIA business PostgreSQL migration plan."""
from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from group_foundation.models import Scope
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.requests.postgres_repository import PostgreSQLTradeRequestRepository
from tia.intake.models import IntakeOriginKind, IntakeSignalKind, TIAIntakeSignal
from tia.intake.postgres_repository import PostgreSQLIntakeSignalRepository
from tia.agents.model_routing import DataClassification
from tia.agents.task_payload_intake_planner import (
    IntakeTaskPayloadFieldMapping,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
)
from tia.agents.postgres_intake_payload_mapping import PostgreSQLIntakePayloadMappingRepository
from tia.research_integration.contracts import D03SourcePolicyVerificationReceipt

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
        self.assertTrue(all(
            item.current_version == (
                6 if component == "tia.business-security"
                else 5 if component == "tia.research-run-coverage"
                else 3 if component == "tia.d03-receipt-bindings"
                else 2 if component == "tia.intake-payload-mappings"
                else 1
            )
            for (component, _), item in zip(TIA_BUSINESS_POSTGRES_MIGRATION_PLAN, first)
        ))
        self.assertTrue(all(
            item.applied_versions == (
                (1, 2, 3, 4, 5, 6) if component == "tia.business-security"
                else (1, 2, 3, 4, 5) if component == "tia.research-run-coverage"
                else (1, 2, 3) if component == "tia.d03-receipt-bindings"
                else (1, 2) if component == "tia.intake-payload-mappings"
                else (1,)
            )
            for (component, _), item in zip(TIA_BUSINESS_POSTGRES_MIGRATION_PLAN, first)
        ))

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
                        "tia_research_run_coverage",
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
                        "tia_intake_signals",
                        "tia_intake_signal_transitions",
                        "tia_intake_payload_field_mappings",
                        "tia_intake_payload_mapping_sets",
                        "tia_intake_payload_mapping_set_fields",
                        "tia_intake_payload_mapping_audit_outbox",
                        "tia_offer_fact_evidence_links",
                        "tia_analysis_input_evidence_links",
                        "tia_d03_receipt_bindings",
                        "tia_research_run_attempt_events",
                        "ai_group_schema_migrations",
                    ],
                ),
            )
            self.assertEqual(cur.fetchone()[0], 25)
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


    def test_rls_relations_have_explicit_direct_or_parent_scope_columns(self):
        apply_tia_business_postgres_migrations(self.connection)
        self.connection.commit()

        direct_business_scope = {
            "tia_trade_requests", "tia_counterparties", "tia_discovery_candidates",
            "tia_research_run_coverage", "tia_research_run_attempt_events",
            "tia_source_evidence", "tia_claim_assessments", "tia_supplier_offers",
            "tia_rfq_drafts", "tia_commercial_analyses", "tia_offer_risk_reviews",
            "tia_reports", "tia_operational_assessments",
            "tia_d03_research_project_links", "tia_verification_checks",
            "tia_intake_signals", "tia_intake_signal_transitions",
            "tia_intake_payload_field_mappings", "tia_offer_fact_evidence_links",
            "tia_analysis_input_evidence_links", "tia_d03_receipt_bindings",
            "tia_intake_payload_mapping_sets",
        }
        parent_scoped_children = {
            "tia_intake_payload_mapping_set_fields",
            "tia_intake_payload_mapping_audit_outbox",
        }
        group_scope = {
            "tia_trade_requests", "tia_counterparties", "tia_discovery_candidates",
            "tia_research_run_coverage", "tia_research_run_attempt_events",
            "tia_source_evidence", "tia_claim_assessments", "tia_supplier_offers",
            "tia_rfq_drafts", "tia_commercial_analyses", "tia_offer_risk_reviews",
            "tia_reports", "tia_operational_assessments",
            "tia_d03_research_project_links", "tia_verification_checks",
            "tia_intake_signals", "tia_intake_payload_mapping_sets",
            "tia_offer_fact_evidence_links", "tia_analysis_input_evidence_links",
            "tia_d03_receipt_bindings",
        }
        company_scope_nullable = {
            "tia_trade_requests", "tia_counterparties", "tia_research_run_coverage",
            "tia_research_run_attempt_events", "tia_intake_signals",
            "tia_intake_payload_mapping_sets", "tia_d03_receipt_bindings",
        }
        company_scope_required = {"tia_d03_research_project_links"}
        all_relations = direct_business_scope | parent_scoped_children

        with self.connection.cursor() as cur:
            cur.execute(
                """
                SELECT table_name, column_name, is_nullable
                  FROM information_schema.columns
                 WHERE table_schema = %s AND table_name = ANY(%s)
                """,
                (self.schema, sorted(all_relations)),
            )
            columns = {}
            for table, column, nullable in cur.fetchall():
                columns.setdefault(table, {})[column] = nullable

            self.assertEqual(set(columns), all_relations)
            for table in direct_business_scope:
                self.assertEqual(columns[table].get("business_id"), "NO", table)
            for table in parent_scoped_children:
                self.assertNotIn("business_id", columns[table], table)
                self.assertEqual(columns[table].get("mapping_set_id"), "NO", table)
            for table in group_scope:
                self.assertEqual(columns[table].get("group_id"), "NO", table)
            self.assertEqual(
                {table for table, values in columns.items() if "group_id" in values},
                group_scope,
            )
            self.assertEqual(
                {table for table, values in columns.items() if "company_id" in values},
                company_scope_nullable | company_scope_required,
            )
            for table in company_scope_nullable:
                self.assertEqual(columns[table].get("company_id"), "YES", table)
            for table in company_scope_required:
                self.assertEqual(columns[table].get("company_id"), "NO", table)

            cur.execute(
                """
                SELECT tc.table_name, kcu.column_name,
                       ccu.table_name, ccu.column_name
                  FROM information_schema.table_constraints AS tc
                  JOIN information_schema.key_column_usage AS kcu
                    ON tc.constraint_name = kcu.constraint_name
                   AND tc.table_schema = kcu.table_schema
                   AND tc.table_name = kcu.table_name
                  JOIN information_schema.constraint_column_usage AS ccu
                    ON ccu.constraint_name = tc.constraint_name
                   AND ccu.constraint_schema = tc.constraint_schema
                 WHERE tc.constraint_type = 'FOREIGN KEY'
                   AND tc.table_schema = %s
                """,
                (self.schema,),
            )
            foreign_keys = set(cur.fetchall())

        expected_scope_fks = {
            ("tia_intake_signal_transitions", "signal_id", "tia_intake_signals", "signal_id"),
            ("tia_intake_payload_field_mappings", "signal_id", "tia_intake_signals", "signal_id"),
            ("tia_intake_payload_mapping_set_fields", "mapping_set_id", "tia_intake_payload_mapping_sets", "mapping_set_id"),
            ("tia_intake_payload_mapping_audit_outbox", "mapping_set_id", "tia_intake_payload_mapping_sets", "mapping_set_id"),
        }
        self.assertTrue(expected_scope_fks.issubset(foreign_keys))

    def test_mapping_repository_rejects_locked_parent_group_company_mismatch_before_writes(self):
        apply_tia_business_postgres_migrations(self.connection)
        self.connection.commit()
        parent_scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
        request = TradeRequest(
            request_id="REQ-MAPPING-SCOPE-PARENT",
            scope=parent_scope,
            title="Mapping parent scope test",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Premium apples"),
            target_countries=("Egypt",),
            created_by="EMPLOYEE-1",
            created_at="2027-01-02T00:00:00+00:00",
            updated_at="2027-01-02T00:00:00+00:00",
        )
        signal = TIAIntakeSignal(
            signal_id="SIG-MAPPING-SCOPE-PARENT",
            scope=parent_scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.INTERNAL_RESEARCH,
            origin_reference="internal://mapping-scope-test",
            title="Mapping parent scope test",
            statement="Synthetic signal for exact parent-scope acceptance.",
            captured_by="EMPLOYEE-1",
            captured_at="2027-01-02T00:00:00+00:00",
        )
        PostgreSQLTradeRequestRepository(self.connection).create(request)
        PostgreSQLIntakeSignalRepository(self.connection).create(signal)
        self.connection.commit()

        now = datetime.now(timezone.utc)
        mapping = IntakeTaskPayloadFieldMapping(
            payload_path="/product",
            hypothesis_id="HYP-SCOPE",
            tia_evidence_ids=("TIA-EV-SCOPE",),
            d03_evidence_ids=("D03-EV-SCOPE",),
            classification=DataClassification.BUSINESS_CONFIDENTIAL,
        )
        repository = PostgreSQLIntakePayloadMappingRepository(self.connection)

        for index, mismatched_scope in enumerate((
            Scope("GROUP-OTHER", "COMPANY-1", "BUSINESS-1"),
            Scope("GROUP-1", "COMPANY-OTHER", "BUSINESS-1"),
        )):
            receipt = D03SourcePolicyVerificationReceipt(
                verification_ref=f"D03-POLICY-SCOPE-{index}",
                verifier_id="test-source-policy-verifier",
                source_id="D03-SOURCE-SCOPE",
                source_version=1,
                scope=mismatched_scope,
                source_locator="https://registry.example/source/scope",
                permitted_use="commercial_research",
                retrieval_mode="manual",
                purpose="tia.intake.payload_mapping.write",
                terms_ref="terms-v1",
                license_ref="license-v1",
                access_policy_ref="access-v1",
                robots_policy_ref="robots-v1",
                terms_verification="verified",
                license_verification="verified",
                access_verification="verified",
                robots_verification="verified",
                terms_evidence_refs=("terms-evidence-1",),
                license_evidence_refs=("license-evidence-1",),
                access_evidence_refs=("access-evidence-1",),
                robots_evidence_refs=("robots-evidence-1",),
                verified_at=(now - timedelta(minutes=1)).isoformat(),
                expires_at=(now + timedelta(hours=1)).isoformat(),
            )
            with self.assertRaisesRegex(
                Exception, "mapping write parent scope or version changed before commit",
            ):
                with self.connection.transaction():
                    repository.create_revision(
                        signal_id=signal.signal_id,
                        request_id=request.request_id,
                        scope=mismatched_scope,
                        parent_signal_version=signal.version,
                        parent_request_version=request.version,
                        payload_sha256="c" * 64,
                        field_mappings=(mapping,),
                        source_policy_receipts=(receipt,),
                        classification_policy_id=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
                        classification_policy_version=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
                        created_by="EMPLOYEE-1",
                        principal_id="PRINCIPAL-1",
                        actor_kind="employee",
                        idempotency_key_digest=("a" if index == 0 else "b") * 64,
                        created_at=now,
                    )
            with self.connection.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM tia_intake_payload_mapping_sets")
                self.assertEqual(cur.fetchone()[0], 0)
                cur.execute("SELECT COUNT(*) FROM tia_intake_payload_mapping_set_fields")
                self.assertEqual(cur.fetchone()[0], 0)
                cur.execute("SELECT COUNT(*) FROM tia_intake_payload_mapping_audit_outbox")
                self.assertEqual(cur.fetchone()[0], 0)

    def test_rls_default_denies_non_owner_role_without_policy(self):
        """Characterize default-deny across every current TIA data relation.

        FK-backed immutable mapping children use a valid owner-seeded parent so
        that non-owner INSERT denial is attributable to RLS, not a missing FK.
        """
        from psycopg import sql

        business_tables = (
            "tia_trade_requests",
            "tia_counterparties",
            "tia_discovery_candidates",
            "tia_research_run_coverage",
            "tia_research_run_attempt_events",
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
            "tia_intake_signals",
            "tia_intake_payload_mapping_sets",
            "tia_intake_signal_transitions",
            "tia_intake_payload_field_mappings",
            "tia_intake_payload_mapping_set_fields",
            "tia_intake_payload_mapping_audit_outbox",
            "tia_offer_fact_evidence_links",
            "tia_analysis_input_evidence_links",
            "tia_d03_receipt_bindings",
        )

        def insert_probe_row(connection, table, suffix):
            """Insert one minimally populated synthetic row using the table's declared columns."""
            with connection.cursor() as cur:
                cur.execute(
                    """
                    SELECT column_name, data_type, is_nullable, column_default
                      FROM information_schema.columns
                     WHERE table_schema = %s AND table_name = %s
                     ORDER BY ordinal_position
                    """,
                    (self.schema, table),
                )
                metadata = cur.fetchall()

            columns = []
            values = []
            for column, data_type, nullable, default in metadata:
                if nullable == "YES" or default is not None:
                    continue
                columns.append(column)
                if column == "group_id":
                    value = "GRP-RLS-PROBE"
                elif column == "company_id":
                    value = "COMP-RLS-PROBE"
                elif column == "business_id":
                    value = "BUS-RLS-PROBE"
                elif column in {"signal_id"} and table == "tia_intake_payload_mapping_sets":
                    value = "RLS-tia_intake_signals-signal_id-OWNER"
                elif column == "request_id" and table == "tia_intake_payload_mapping_sets":
                    value = "RLS-tia_trade_requests-request_id-OWNER"
                elif column == "mapping_set_id" and table in {
                    "tia_intake_payload_mapping_set_fields",
                    "tia_intake_payload_mapping_audit_outbox",
                }:
                    value = "RLS-tia_intake_payload_mapping_sets-mapping_set_id-OWNER"
                elif column in {"record_json", "event_json", "source_policy_receipts_json"}:
                    value = "{}"
                elif column in {"tia_evidence_ids_json", "d03_evidence_ids_json"}:
                    value = "[]"
                elif column == "classification":
                    value = "business_confidential"
                elif column == "event_type":
                    value = "STARTED"
                elif column == "delivery_state":
                    value = "PENDING"
                elif column in {
                    "payload_sha256", "payload_digest", "mapping_set_digest",
                    "source_policy_receipts_digest", "idempotency_key_digest",
                    "idempotency_key_sha256", "event_digest",
                }:
                    value = ("a" if suffix == "OWNER" else "b") * 64
                elif column in {"created_at", "occurred_at"}:
                    value = "2027-01-02T00:00:00Z"
                elif column == "mapping_set_version":
                    value = 1 if suffix == "OWNER" else 2
                elif column == "prior_version":
                    value = 1
                elif column == "next_version":
                    value = 2
                elif column.endswith("_version") or column == "version":
                    value = 1
                elif data_type in ("smallint", "integer", "bigint"):
                    value = 1
                elif data_type == "boolean":
                    value = True
                else:
                    value = f"RLS-{table}-{column}-{suffix}"
                values.append(value)

            if not columns:
                raise AssertionError(f"No required columns discovered for {table}")
            if table in {"tia_intake_signal_transitions", "tia_intake_payload_field_mappings"}:
                # Reuse the single owner-seeded Intake signal as the FK parent;
                # do not create an extra parent row that would skew row-count checks.
                values[columns.index("signal_id")] = (
                    "RLS-tia_intake_signals-signal_id-OWNER"
                )
            if table in {
                "tia_intake_payload_mapping_set_fields",
                "tia_intake_payload_mapping_audit_outbox",
            }:
                # Reuse the owner-seeded mapping-set parent. RLS WITH CHECK is
                # evaluated before uniqueness constraints, so the non-owner
                # probe must be denied by policy rather than by a duplicate FK key.
                values[columns.index("mapping_set_id")] = (
                    "RLS-tia_intake_payload_mapping_sets-mapping_set_id-OWNER"
                )
            if table == "tia_intake_payload_mapping_set_fields":
                values[columns.index("payload_path")] = f"/rls-probe/{suffix.lower()}"

            statement = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(table),
                sql.SQL(", ").join([sql.Identifier(column) for column in columns]),
                sql.SQL(", ").join([sql.Placeholder() for _ in columns]),
            )
            with connection.cursor() as cur:
                cur.execute(statement, values)

        # Every test receives a fresh schema; prepare the complete ordered plan.
        apply_tia_business_postgres_migrations(self.connection)
        self.connection.commit()

        role = "tia_rls_probe_" + uuid4().hex
        probe = None
        self.connection.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(role)))
        self.connection.execute(
            sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(
                sql.Identifier(self.schema), sql.Identifier(role),
            )
        )
        self.connection.execute(
            sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {} TO {}").format(
                sql.SQL(", ").join([sql.Identifier(table) for table in business_tables]),
                sql.Identifier(role),
            )
        )
        for table in business_tables:
            insert_probe_row(self.connection, table, "OWNER")
        self.connection.commit()

        try:
            with self.connection.cursor() as cur:
                cur.execute(
                    """
                    SELECT c.relname, c.relrowsecurity, COUNT(p.policyname)
                      FROM pg_class c
                      JOIN pg_namespace n ON n.oid = c.relnamespace
                      LEFT JOIN pg_policies p
                        ON p.schemaname = n.nspname AND p.tablename = c.relname
                     WHERE n.nspname = %s AND c.relname = ANY(%s)
                     GROUP BY c.relname, c.relrowsecurity
                    """,
                    (self.schema, list(business_tables)),
                )
                catalog = {name: (rls_enabled, policy_count) for name, rls_enabled, policy_count in cur.fetchall()}
            self.assertEqual(set(catalog), set(business_tables))
            self.assertTrue(all(rls_enabled for rls_enabled, _ in catalog.values()))
            self.assertTrue(all(policy_count == 0 for _, policy_count in catalog.values()))

            probe = psycopg.connect(DSN)
            probe.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(self.schema)))
            probe.commit()
            probe.execute(sql.SQL("SET ROLE {}").format(sql.Identifier(role)))
            probe.commit()

            for table in business_tables:
                with self.subTest(table=table):
                    self.assertEqual(
                        probe.execute(
                            sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table))
                        ).fetchone()[0],
                        0,
                        f"non-owner role must not see the owner-seeded row in {table} without a policy",
                    )
                    update_column = (
                        "mapping_set_id" if table in {
                            "tia_intake_payload_mapping_set_fields",
                            "tia_intake_payload_mapping_audit_outbox",
                        } else "business_id"
                    )
                    self.assertEqual(
                        probe.execute(
                            sql.SQL("UPDATE {} SET {} = {}").format(
                                sql.Identifier(table), sql.Identifier(update_column),
                                sql.Identifier(update_column),
                            )
                        ).rowcount,
                        0,
                    )
                    self.assertEqual(
                        probe.execute(
                            sql.SQL("DELETE FROM {}").format(sql.Identifier(table))
                        ).rowcount,
                        0,
                    )
                    with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                        insert_probe_row(probe, table, "DENIED")
                    probe.rollback()

            probe.execute("RESET ROLE")
            probe.commit()
        finally:
            if probe is not None:
                probe.close()
            self.connection.rollback()
            self.connection.execute(
                sql.SQL("REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA {} FROM {}").format(
                    sql.Identifier(self.schema), sql.Identifier(role),
                )
            )
            self.connection.execute(
                sql.SQL("REVOKE ALL PRIVILEGES ON SCHEMA {} FROM {}").format(
                    sql.Identifier(self.schema), sql.Identifier(role),
                )
            )
            self.connection.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))
            self.connection.commit()

        # The table owner retains visibility of each seeded row; this is why
        # the test is a default-deny characterization, not app-role acceptance.
        for table in business_tables:
            with self.subTest(owner_table=table):
                self.assertEqual(
                    self.connection.execute(
                        sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table))
                    ).fetchone()[0],
                    1,
                )


if __name__ == "__main__":
    unittest.main()
