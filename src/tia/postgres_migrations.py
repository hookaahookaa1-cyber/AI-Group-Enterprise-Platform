"""Ordered PostgreSQL migration plan for TIA's accepted business persistence.

Agent/Runtime stores are intentionally excluded while their transaction and
Foundation audit boundary remains open. The plan is explicit and opt-in: it
never runs during repository construction or application import.
"""
from __future__ import annotations

from typing import Any

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from ai_group_platform.schema_migrations import SchemaMigration, SchemaMigrationResult
from tia.requests import TRADE_REQUEST_POSTGRES_MIGRATIONS
from tia.companies import COUNTERPARTY_POSTGRES_MIGRATIONS
from tia.discovery import DISCOVERY_POSTGRES_MIGRATIONS
from tia.discovery import TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS
from tia.evidence import TIA_EVIDENCE_POSTGRES_MIGRATIONS
from tia.offers import OFFER_POSTGRES_MIGRATIONS
from tia.outreach import RFQ_POSTGRES_MIGRATIONS
from tia.analysis.postgres_repository import (
    ANALYSIS_POSTGRES_MIGRATIONS,
    RISK_REVIEW_POSTGRES_MIGRATIONS,
)
from tia.analysis.operational_postgres_repository import OPERATIONAL_ASSESSMENT_POSTGRES_MIGRATIONS
from tia.reporting import TIA_REPORT_POSTGRES_MIGRATIONS
from tia.verification import VERIFICATION_POSTGRES_MIGRATIONS
from tia.research_integration import TIA_D03_LINK_POSTGRES_MIGRATIONS
from tia.intake import POSTGRES_INTAKE_SIGNAL_MIGRATIONS
from tia.agents.postgres_intake_payload_mapping import POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS
from tia.provenance import (
    OFFER_FACT_EVIDENCE_POSTGRES_MIGRATIONS,
    ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS,
    TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS,
)


_TIA_BUSINESS_TABLES = (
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
)

TIA_BUSINESS_SECURITY_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="enable_rls_for_tia_business_tables",
        statements=tuple(
            f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY"
            for table_name in _TIA_BUSINESS_TABLES
        ) + (
            # The shared migration ledger is in the same schema as the runner.
            # It is internal metadata and must not be readable through the Data API.
            "ALTER TABLE ai_group_schema_migrations ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=tuple(
            f"""
            SELECT COALESCE((
                SELECT relrowsecurity
                  FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.{table_name}')
            ), FALSE)
            """
            for table_name in _TIA_BUSINESS_TABLES
        ) + (
            """
            SELECT COALESCE((
                SELECT relrowsecurity
                  FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.ai_group_schema_migrations')
            ), FALSE)
            """,
        ),
    ),
    SchemaMigration(
        version=2,
        name="enable_rls_for_offer_fact_evidence_links",
        statements=(
            "ALTER TABLE tia_offer_fact_evidence_links ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=(
            """
            SELECT COALESCE((
                SELECT relrowsecurity
                  FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.tia_offer_fact_evidence_links')
            ), FALSE)
            """,
        ),
    ),
    SchemaMigration(
        version=3,
        name="enable_rls_for_analysis_input_evidence_links",
        statements=(
            "ALTER TABLE tia_analysis_input_evidence_links ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=(
            """
            SELECT COALESCE((
                SELECT relrowsecurity
                  FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.tia_analysis_input_evidence_links')
            ), FALSE)
            """,
        ),
    ),
    SchemaMigration(
        version=4,
        name="enable_rls_for_tia_d03_receipt_bindings",
        statements=(
            "ALTER TABLE tia_d03_receipt_bindings ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=(
            """
            SELECT COALESCE((
                SELECT relrowsecurity
                  FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.tia_d03_receipt_bindings')
            ), FALSE)
            """,
        ),
    ),
    SchemaMigration(
        version=5,
        name="enable_rls_for_intake_mapping_revision_tables",
        statements=(
            "ALTER TABLE tia_intake_payload_mapping_sets ENABLE ROW LEVEL SECURITY",
            "ALTER TABLE tia_intake_payload_mapping_set_fields ENABLE ROW LEVEL SECURITY",
            "ALTER TABLE tia_intake_payload_mapping_audit_outbox ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=tuple(
            f"""
            SELECT COALESCE((
                SELECT relrowsecurity
                  FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.{table_name}')
            ), FALSE)
            """
            for table_name in (
                "tia_intake_payload_mapping_sets",
                "tia_intake_payload_mapping_set_fields",
                "tia_intake_payload_mapping_audit_outbox",
            )
        ),
    ),
    SchemaMigration(
        version=6,
        name="enable_rls_for_tia_research_run_attempt_events",
        statements=(
            "ALTER TABLE tia_research_run_attempt_events ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=(
            """
            SELECT COALESCE((
                SELECT relrowsecurity
                  FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.tia_research_run_attempt_events')
            ), FALSE)
            """,
        ),
    ),
)

# Component identifiers intentionally match the identifiers used by the
# existing PostgreSQL conformance suites, preserving one history per store.
TIA_BUSINESS_POSTGRES_MIGRATION_PLAN = (
    ("tia.trade-requests", TRADE_REQUEST_POSTGRES_MIGRATIONS),
    ("tia.counterparties", COUNTERPARTY_POSTGRES_MIGRATIONS),
    ("tia.discovery", DISCOVERY_POSTGRES_MIGRATIONS),
    ("tia.research-run-coverage", TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS),
    ("tia.evidence-associations", TIA_EVIDENCE_POSTGRES_MIGRATIONS),
    ("tia.offers", OFFER_POSTGRES_MIGRATIONS),
    ("tia.rfq-drafts", RFQ_POSTGRES_MIGRATIONS),
    ("tia.commercial-analysis", ANALYSIS_POSTGRES_MIGRATIONS),
    ("tia.risk-review", RISK_REVIEW_POSTGRES_MIGRATIONS),
    ("tia.reports", TIA_REPORT_POSTGRES_MIGRATIONS),
    ("tia.operational-assessments", OPERATIONAL_ASSESSMENT_POSTGRES_MIGRATIONS),
    ("tia.d03-project-links", TIA_D03_LINK_POSTGRES_MIGRATIONS),
    ("tia.verification", VERIFICATION_POSTGRES_MIGRATIONS),
    ("tia.intake-signals", POSTGRES_INTAKE_SIGNAL_MIGRATIONS),
    ("tia.intake-payload-mappings", POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS),
    ("tia.offer-fact-evidence-links", OFFER_FACT_EVIDENCE_POSTGRES_MIGRATIONS),
    ("tia.analysis-input-evidence-links", ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS),
    ("tia.d03-receipt-bindings", TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS),
    ("tia.business-security", TIA_BUSINESS_SECURITY_POSTGRES_MIGRATIONS),
)


def apply_tia_business_postgres_migrations(connection: Any) -> tuple[SchemaMigrationResult, ...]:
    """Apply accepted TIA business stores in dependency order on one database.

    Each component is applied atomically by PostgresSchemaMigrationRunner.
    The supplied connection must be idle and caller-owned. This function does
    not close it, configure provider settings, seed data, or activate runtime
    composition. Agent/Runtime persistence is deliberately not included.
    """
    runner = PostgresSchemaMigrationRunner(connection)
    results: list[SchemaMigrationResult] = []
    for component, migrations in TIA_BUSINESS_POSTGRES_MIGRATION_PLAN:
        results.append(runner.apply(component, migrations))
    return tuple(results)


def verify_tia_business_postgres_migrations(connection: Any) -> tuple[SchemaMigrationResult, ...]:
    """Read-only verification of every component in the accepted business plan."""
    runner = PostgresSchemaMigrationRunner(connection)
    results: list[SchemaMigrationResult] = []
    for component, migrations in TIA_BUSINESS_POSTGRES_MIGRATION_PLAN:
        results.append(runner.verify(component, migrations))
    return tuple(results)
