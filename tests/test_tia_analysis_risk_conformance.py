"""Shared SQLite/PostgreSQL conformance for immutable analysis and manual risk records."""
import json
import os
import sqlite3
import unittest
from decimal import Decimal
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.analysis.landed_cost import LandedCostResult, LandedCostStatus, CostComponent
from tia.analysis.records import AnalysisScenarioSnapshot, CommercialAnalysisRecord
from tia.analysis.risk import RiskDisposition, RiskFlag, RiskReview, RiskSeverity
from tia.analysis.repository import SQLiteCommercialAnalysisRepository
from tia.analysis.risk_repository import SQLiteRiskReviewRepository
from tia.analysis.repository_port import CommercialAnalysisRepository, CommercialAnalysisAlreadyExists, CommercialAnalysisNotFound
from tia.analysis.risk_repository_port import RiskReviewRepository, RiskReviewAlreadyExists
from tia.provenance.models import AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState
from tia.analysis.commercial_codec import dump_commercial_analysis, load_commercial_analysis
from tia.analysis.postgres_repository import (
    ANALYSIS_POSTGRES_MIGRATIONS, RISK_REVIEW_POSTGRES_MIGRATIONS,
    PostgreSQLCommercialAnalysisRepository, PostgreSQLRiskReviewRepository,
)


def analysis(analysis_id="ANL-001", *, business_id="BUS-A", analyzed_at="2026-12-01T10:00:00Z", with_provenance=True):
    scope = Scope("GRP-001", "CO-001", business_id)
    snapshot = AnalysisScenarioSnapshot(
        offer_id="OFF-001",
        offer_price_per_tonne="1250.00",
        offer_currency="USD",
        offer_fx_rate_to_base="1.0000",
        required_component_keys=("freight", "insurance"),
        cost_components=(
            CostComponent("freight", Decimal("100.00"), "USD", Decimal("1.0000")),
            CostComponent("insurance", Decimal("12.50"), "USD", Decimal("1.0000")),
        ),
        selling_price_per_tonne="1500.00",
        selling_price_currency="USD",
        selling_price_fx_rate_to_base="1.0000",
        assumptions=("Analyst-supplied FX rate.",),
        excluded_costs=("No tax or duty included.",),
    )
    result = LandedCostResult(
        offer_id="OFF-001", base_currency="USD", status=LandedCostStatus.COMPLETE,
        base_price_per_tonne=Decimal("1250.000000"),
        additional_costs_per_tonne=Decimal("112.500000"),
        total_landed_cost_per_tonne=Decimal("1362.500000"),
        missing_components=(),
        gross_margin_per_tonne=Decimal("137.500000"),
        gross_margin_percent=Decimal("9.166666666666666666666666667"),
        assumptions=snapshot.assumptions, excluded_costs=snapshot.excluded_costs,
    )
    provenance = ()
    if with_provenance:
        provenance = (AnalysisInputProvenance(
            provenance_id=f"AIP-{analysis_id}-FREIGHT",
            scope=scope, analysis_id=analysis_id, offer_id="OFF-001",
            input_key="freight", input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.ASSUMPTION, value_text="100.00",
            recorded_by="EMP-001", recorded_at=analyzed_at,
            unit="per_tonne", currency="USD", base_currency="USD",
            assumption_rationale="Synthetic conformance fixture only.",
        ),)
    return CommercialAnalysisRecord(
        analysis_id=analysis_id, request_id="REQ-001", scope=scope,
        base_currency="USD", analyst_id="EMP-001", analyzed_at=analyzed_at,
        scenario_snapshots=(snapshot,), results=(result,),
        ranked_offer_ids=("OFF-001",), ranking_complete=True,
        input_provenance=provenance,
    )


def risk(review_id="RISK-001", *, business_id="BUS-A", reviewed_at="2026-12-01T11:00:00Z"):
    return RiskReview(
        review_id=review_id, offer_id="OFF-001",
        scope=Scope("GRP-001", "CO-001", business_id),
        reviewer_id="EMP-002", reviewed_at=reviewed_at,
        disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
        rationale="Independent evidence is still required.",
        flags=(RiskFlag(
            risk_key="export_activity", severity=RiskSeverity.MEDIUM,
            rationale="Supplier statement is not independent corroboration.",
            evidence_ids=("EV-001", "EV-002"),
            mitigation="Obtain registry evidence.",
        ),),
    )


class AnalysisRiskConformanceMixin:
    def test_ports_round_trip_and_preserve_exact_decimals_and_provenance(self):
        item = analysis()
        self.analyses.add(item)
        loaded = self.analyses.get_for_business(item.analysis_id, business_id="BUS-A")
        self.assertEqual(loaded, item)
        self.assertEqual(loaded.results[0].gross_margin_percent, item.results[0].gross_margin_percent)
        self.assertEqual(loaded.scenario_snapshots[0].cost_components[0].amount_per_tonne, Decimal("100.00"))
        self.assertEqual(loaded.scenario_snapshots[0].offer_fx_rate_to_base, "1.0000")
        self.assertEqual(loaded.scenario_snapshots[0].assumptions, ("Analyst-supplied FX rate.",))
        self.assertEqual(loaded.input_provenance, item.input_provenance)

    def test_legacy_analysis_json_without_provenance_loads_empty(self):
        legacy = analysis(with_provenance=False)
        raw = json.loads(dump_commercial_analysis(legacy))
        raw.pop("input_provenance", None)
        loaded = load_commercial_analysis(json.dumps(raw))
        self.assertEqual(loaded.input_provenance, ())

    def test_analysis_record_rejects_provenance_for_another_scope_or_analysis(self):
        item = analysis()
        provenance = item.input_provenance[0]
        from dataclasses import replace
        with self.assertRaises(ValueError):
            replace(item, input_provenance=(replace(provenance, analysis_id="ANL-OTHER"),))
        with self.assertRaises(ValueError):
            replace(item, input_provenance=(replace(provenance, offer_id="OFF-OTHER"),))

    def test_analysis_duplicate_maps_to_domain_error_and_business_isolation(self):
        item = analysis()
        self.analyses.add(item)
        with self.assertRaises(CommercialAnalysisAlreadyExists):
            self.analyses.add(item)
        with self.assertRaises(CommercialAnalysisNotFound):
            self.analyses.get_for_business(item.analysis_id, business_id="BUS-B")
        self.analyses.add(analysis("ANL-OTHER", business_id="BUS-B"))
        self.assertEqual(
            self.analyses.list_for_request("REQ-001", business_id="BUS-B"),
            (analysis("ANL-OTHER", business_id="BUS-B"),),
        )

    def test_analysis_history_order_and_limit_are_deterministic(self):
        older = analysis("ANL-001", analyzed_at="2026-12-01T09:00:00Z")
        newer = analysis("ANL-002", analyzed_at="2026-12-01T10:00:00Z")
        self.analyses.add(older)
        self.analyses.add(newer)
        self.assertEqual(self.analyses.list_for_request("REQ-001", business_id="BUS-A", limit=1), (newer,))
        self.assertEqual(self.analyses.list_for_request("REQ-001", business_id="BUS-A"), (newer, older))

    def test_risk_review_preserves_manual_disposition_evidence_and_mitigation(self):
        item = risk()
        self.risks.add(item)
        self.assertEqual(self.risks.list_for_offer("OFF-001", business_id="BUS-A"), (item,))

    def test_risk_review_duplicate_and_cross_business_isolation(self):
        item = risk()
        self.risks.add(item)
        with self.assertRaises(RiskReviewAlreadyExists):
            self.risks.add(item)
        self.risks.add(risk("RISK-OTHER", business_id="BUS-B"))
        self.assertEqual(self.risks.list_for_offer("OFF-001", business_id="BUS-B"), (risk("RISK-OTHER", business_id="BUS-B"),))

    def test_risk_review_order_and_limit_are_deterministic(self):
        older = risk("RISK-001", reviewed_at="2026-12-01T09:00:00Z")
        newer = risk("RISK-002", reviewed_at="2026-12-01T10:00:00Z")
        self.risks.add(older)
        self.risks.add(newer)
        self.assertEqual(self.risks.list_for_offer("OFF-001", business_id="BUS-A", limit=1), (newer,))
        self.assertEqual(self.risks.list_for_offer("OFF-001", business_id="BUS-A"), (newer, older))

    def test_repositories_never_commit_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        a = analysis("ANL-ROLLBACK")
        r = risk("RISK-ROLLBACK")
        self.analyses.add(a)
        self.risks.add(r)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        with self.assertRaises(CommercialAnalysisNotFound):
            self.analyses.get_for_business(a.analysis_id, business_id="BUS-A")
        self.assertEqual(self.risks.list_for_offer("OFF-001", business_id="BUS-A"), ())


class SQLiteAnalysisRiskConformanceTests(AnalysisRiskConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.risks = SQLiteRiskReviewRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLAnalysisRiskConformanceTests(AnalysisRiskConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_analysis_risk_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        runner = PostgresSchemaMigrationRunner(self.connection)
        runner.apply("tia.commercial-analysis", ANALYSIS_POSTGRES_MIGRATIONS)
        runner.apply("tia.risk-review", RISK_REVIEW_POSTGRES_MIGRATIONS)
        self.analyses = PostgreSQLCommercialAnalysisRepository(self.connection)
        self.risks = PostgreSQLRiskReviewRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
