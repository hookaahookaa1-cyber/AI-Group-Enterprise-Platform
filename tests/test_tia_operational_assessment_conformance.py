"""Shared SQLite/PostgreSQL conformance for versioned operational assessment history."""
import os
import sqlite3
import unittest
from dataclasses import replace
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.requests import BuyerMode, OperationalModule, ProductRequirements, TradeRequest, TradeType
from tia.analysis.operational import OperationalAnalysisEngine, OperationalInput
from tia.analysis.operational_records import OperationalAssessmentRecord
from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
from tia.analysis.operational_repository_port import OperationalAssessmentRepository, OperationalAssessmentAlreadyExists
from tia.analysis.operational_postgres_repository import (
    OPERATIONAL_ASSESSMENT_POSTGRES_MIGRATIONS, PostgreSQLOperationalAssessmentRepository,
)


def make_request():
    return TradeRequest(
        request_id="REQ-OPS-001", scope=Scope("GRP-001", business_id="BUS-A"),
        title="Operational readiness", buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements("Crude Fish Oil"), target_countries=(),
        created_by="EMP-001", created_at="2026-12-10T10:00:00Z",
        trade_type=TradeType.CROSS_TRADE,
        selected_operational_modules=(OperationalModule.SHIPPING_FEASIBILITY, OperationalModule.LANDED_COST),
    )


def input_set(quantity="500"):
    return (
        OperationalInput("origin_port", "Callao"),
        OperationalInput("destination_port", "Shenzhen"),
        OperationalInput("cargo_description", "Crude fish oil"),
        OperationalInput("cargo_quantity", quantity, "SRC-QTY", "2026-12-10"),
        OperationalInput("ready_date", "2027-01-15"),
        OperationalInput("transport_mode", "ocean"),
        OperationalInput("offer_price", "1250", "SRC-OFFER", "2026-12-10"),
        OperationalInput("offer_currency", "USD"),
        OperationalInput("offer_fx_rate", "1"),
        OperationalInput("required_cost_components", "freight,insurance"),
    )


def record(assessment_id="OPS-001", *, version=1, quantity="500", assessed_at="2026-12-10T11:00:00Z", business_id="BUS-A"):
    request = replace(make_request(), scope=Scope("GRP-001", business_id=business_id))
    inputs = tuple(sorted(input_set(quantity), key=lambda item: item.key))
    assessment = OperationalAnalysisEngine.assess(request, inputs, assessed_at=assessed_at)
    fingerprints = tuple((module.value, f"fp-{module.value}-{quantity}") for module in OperationalModule)
    return OperationalAssessmentRecord(
        assessment_id=assessment_id, request_id=request.request_id, scope=request.scope,
        version=version, assessed_at=assessed_at, inputs=inputs,
        results=assessment.results, module_fingerprints=fingerprints,
        input_fingerprint=f"fingerprint-{quantity}",
    )


class OperationalAssessmentConformanceMixin:
    def test_repository_port_round_trip_preserves_all_inputs_results_and_fingerprints(self):
        item = record()
        self.repository.add(item)
        self.assertIsInstance(self.repository, OperationalAssessmentRepository)
        self.assertEqual(self.repository.latest_for_request("REQ-OPS-001", business_id="BUS-A"), item)
        self.assertEqual(self.repository.list_for_request("REQ-OPS-001", business_id="BUS-A"), (item,))
        loaded = self.repository.latest_for_request("REQ-OPS-001", business_id="BUS-A")
        self.assertEqual(next(item for item in loaded.inputs if item.key == "cargo_quantity").source_reference, "SRC-QTY")
        self.assertEqual(loaded.module_fingerprints, item.module_fingerprints)
        self.assertEqual(loaded.results, item.results)

    def test_duplicate_assessment_id_and_request_version_map_to_domain_error(self):
        first = record()
        self.repository.add(first)
        with self.assertRaises(OperationalAssessmentAlreadyExists):
            self.repository.add(first)
        with self.assertRaises(OperationalAssessmentAlreadyExists):
            self.repository.add(record("OPS-DUP-VERSION"))
        self.repository.add(record("OPS-OTHER-BUS", business_id="BUS-B"))
        self.assertEqual(self.repository.latest_for_request("REQ-OPS-001", business_id="BUS-B").scope.business_id, "BUS-B")

    def test_history_is_version_ordered_and_business_scoped(self):
        first = record("OPS-001", version=1)
        second = record("OPS-002", version=2, quantity="750", assessed_at="2026-12-10T12:00:00Z")
        self.repository.add(first)
        self.repository.add(second)
        self.assertEqual(self.repository.latest_for_request("REQ-OPS-001", business_id="BUS-A"), second)
        self.assertEqual(self.repository.list_for_request("REQ-OPS-001", business_id="BUS-A", limit=1), (second,))
        self.assertEqual(self.repository.list_for_request("REQ-OPS-001", business_id="BUS-A"), (second, first))
        self.assertIsNone(self.repository.latest_for_request("REQ-OPS-001", business_id="BUS-OTHER"))

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = record("OPS-ROLLBACK")
        self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        self.assertIsNone(self.repository.latest_for_request("REQ-OPS-001", business_id="BUS-A"))


class SQLiteOperationalAssessmentConformanceTests(OperationalAssessmentConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteOperationalAssessmentRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLOperationalAssessmentConformanceTests(OperationalAssessmentConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_ops_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.operational-assessments", OPERATIONAL_ASSESSMENT_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLOperationalAssessmentRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
