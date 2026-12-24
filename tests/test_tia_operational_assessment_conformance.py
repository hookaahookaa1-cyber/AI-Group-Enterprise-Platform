"""Shared SQLite/PostgreSQL conformance for versioned operational assessment history."""
import os
import json
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from dataclasses import replace
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.requests import (
    BuyerMode, OperationalModule, ProductRequirements, TradeRequest, TradeType,
    PostgreSQLTradeRequestRepository, TRADE_REQUEST_POSTGRES_MIGRATIONS,
)
from tia.analysis.operational import OperationalAnalysisEngine, OperationalInput
from tia.analysis.operational_records import OperationalAssessmentRecord
from tia.analysis.operational_service import OperationalAssessmentService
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
    def test_legacy_assessment_json_without_provenance_fields_remains_readable(self):
        from tia.analysis.operational_codec import dump_operational_assessment, load_operational_assessment

        original = record()
        payload = json.loads(dump_operational_assessment(original))
        for item in payload["inputs"]:
            for key in (
                "origin", "verification_state", "source_evidence_ids",
                "source_published_at", "collected_at", "valid_until",
                "confidence_note", "assumption_rationale",
            ):
                item.pop(key, None)
        restored = load_operational_assessment(json.dumps(payload))
        self.assertEqual(restored, original)

    def test_stale_input_status_round_trips_through_json_codec(self):
        from tia.analysis.operational import OperationalAnalysisStatus
        from tia.analysis.operational_codec import dump_operational_assessment, load_operational_assessment

        original = record()
        results = tuple(
            replace(
                item,
                status=OperationalAnalysisStatus.STALE_INPUTS,
                stale_inputs=("cargo_quantity",),
            ) if item.module is OperationalModule.SHIPPING_FEASIBILITY else item
            for item in original.results
        )
        stale_record = replace(original, results=results)
        restored = load_operational_assessment(dump_operational_assessment(stale_record))
        self.assertEqual(restored, stale_record)

    def test_legacy_result_json_without_stale_inputs_remains_readable(self):
        from tia.analysis.operational_codec import dump_operational_assessment, load_operational_assessment

        original = record()
        payload = json.loads(dump_operational_assessment(original))
        for result in payload["results"]:
            result.pop("stale_inputs", None)
        restored = load_operational_assessment(json.dumps(payload))
        self.assertEqual(restored, original)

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
        runner = PostgresSchemaMigrationRunner(self.connection)
        runner.apply("tia.trade-requests", TRADE_REQUEST_POSTGRES_MIGRATIONS)
        runner.apply(
            "tia.operational-assessments", OPERATIONAL_ASSESSMENT_POSTGRES_MIGRATIONS,
        )
        self.request_repository = PostgreSQLTradeRequestRepository(self.connection)
        self.request_repository.create(make_request())
        self.connection.commit()
        self.repository = PostgreSQLOperationalAssessmentRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')


    def test_two_postgres_connections_concurrent_same_inputs_create_one_version(self):
        connections = []
        try:
            for _ in range(2):
                connection = psycopg.connect(DSN)
                connection.execute(f'SET search_path TO "{self.schema}"')
                connection.commit()
                connections.append(connection)

            barrier = Barrier(2)

            class BarrierFirstRead:
                def __init__(self, repository):
                    self.repository = repository
                    self.first_read = True

                def latest_for_request(self, request_id, *, business_id):
                    result = self.repository.latest_for_request(
                        request_id, business_id=business_id,
                    )
                    if self.first_read:
                        self.first_read = False
                        barrier.wait(timeout=10)
                    return result

                def add(self, item):
                    return self.repository.add(item)

                def list_for_request(self, request_id, *, business_id, limit=100):
                    return self.repository.list_for_request(
                        request_id, business_id=business_id, limit=limit,
                    )

            def run_assessment(connection):
                request_repository = PostgreSQLTradeRequestRepository(connection)
                assessment_repository = BarrierFirstRead(
                    PostgreSQLOperationalAssessmentRepository(connection),
                )
                service = OperationalAssessmentService(
                    requests=request_repository, assessments=assessment_repository,
                )
                result = service.assess(
                    request_id="REQ-OPS-001", business_id="BUS-A",
                    inputs=input_set(), assessed_at="2026-12-10T11:00:00Z",
                )
                connection.commit()
                return result

            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(run_assessment, connection) for connection in connections]
                results = [future.result(timeout=20) for future in futures]

            self.assertEqual(sorted(result.reused for result in results), [False, True])
            history = self.repository.list_for_request(
                "REQ-OPS-001", business_id="BUS-A",
            )
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0].version, 1)
        finally:
            for connection in connections:
                connection.close()


    def test_two_postgres_connections_concurrent_different_inputs_preserve_both_versions(self):
        connections = []
        try:
            for _ in range(2):
                connection = psycopg.connect(DSN)
                connection.execute(f'SET search_path TO "{self.schema}"')
                connection.commit()
                connections.append(connection)

            barrier = Barrier(2)

            class BarrierAfterInitialRead:
                def __init__(self, repository):
                    self.repository = repository
                    self.first_read = True

                def latest_for_request(self, request_id, *, business_id):
                    result = self.repository.latest_for_request(
                        request_id, business_id=business_id,
                    )
                    if self.first_read:
                        self.first_read = False
                        barrier.wait(timeout=10)
                    return result

                def add(self, item):
                    return self.repository.add(item)

                def list_for_request(self, request_id, *, business_id, limit=100):
                    return self.repository.list_for_request(
                        request_id, business_id=business_id, limit=limit,
                    )

            quantities = ("500", "750")

            def run_assessment(connection, quantity):
                request_repository = PostgreSQLTradeRequestRepository(connection)
                assessment_repository = BarrierAfterInitialRead(
                    PostgreSQLOperationalAssessmentRepository(connection),
                )
                service = OperationalAssessmentService(
                    requests=request_repository, assessments=assessment_repository,
                )
                result = service.assess(
                    request_id="REQ-OPS-001", business_id="BUS-A",
                    inputs=input_set(quantity=quantity),
                    assessed_at=f"2026-12-10T11:{'00' if quantity == '500' else '01'}:00Z",
                )
                connection.commit()
                return result

            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [
                    executor.submit(run_assessment, connection, quantity)
                    for connection, quantity in zip(connections, quantities)
                ]
                results = [future.result(timeout=20) for future in futures]

            self.assertEqual(sorted(result.record.version for result in results), [1, 2])
            version_one = next(result for result in results if result.record.version == 1)
            version_two = next(result for result in results if result.record.version == 2)
            self.assertFalse(version_one.reused)
            self.assertFalse(version_two.reused)
            self.assertEqual(
                version_two.changed_modules,
                (OperationalModule.SHIPPING_FEASIBILITY,),
            )
            self.assertNotEqual(
                next(item.value for item in version_one.record.inputs if item.key == "cargo_quantity"),
                next(item.value for item in version_two.record.inputs if item.key == "cargo_quantity"),
            )

            version_one_results = {item.module: item for item in version_one.record.results}
            version_two_results = {item.module: item for item in version_two.record.results}
            self.assertEqual(
                version_two_results[OperationalModule.LANDED_COST],
                version_one_results[OperationalModule.LANDED_COST],
            )

            history = self.repository.list_for_request(
                "REQ-OPS-001", business_id="BUS-A",
            )
            self.assertEqual(len(history), 2)
            self.assertEqual([item.version for item in history], [2, 1])
            self.assertEqual(history[0], version_two.record)
            self.assertEqual(history[1], version_one.record)
        finally:
            for connection in connections:
                connection.close()

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
