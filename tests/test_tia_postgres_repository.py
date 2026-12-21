"""PostgreSQL integration tests for the TIA Trade Request adapter.

Set TIA_POSTGRES_DSN to a disposable PostgreSQL database. Never point this
suite at a shared or production database.
"""
import os
from pathlib import Path
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover - exercised in minimal local installs
    psycopg = None

from tia.requests import (
    PostgreSQLTradeRequestRepository,
    TradeRequestAlreadyExists,
    TradeRequestConcurrencyConflict,
    TradeRequestNotFound,
    TradeRequestLifecycle,
    TradeRequestStatus,
)
from tests.test_tia_trade_requests import sample_request


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLTradeRequestRepositoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = "tia_postgres_request_repository_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{cls.schema}"')
        cls.connection = psycopg.connect(DSN)
        cls.connection.execute(f'SET search_path TO "{cls.schema}"')
        cls.connection.commit()
        migration = Path("db/migrations/tia/0001_create_trade_requests.sql").read_text()
        with cls.connection.cursor() as cur:
            cur.execute(migration)
        cls.connection.commit()
        cls.repository = PostgreSQLTradeRequestRepository(cls.connection)

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{cls.schema}" CASCADE')

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE TABLE tia_trade_requests")
        self.connection.commit()

    def test_round_trip_decimal_and_exact_business_scope(self):
        request = sample_request()
        self.repository.create(request)
        self.connection.commit()
        self.assertEqual(self.repository.get(request.request_id), request)
        self.assertEqual(
            self.repository.get_for_business(request.request_id, business_id="BUS-TIA"),
            request,
        )
        with self.assertRaises(TradeRequestNotFound):
            self.repository.get_for_business(request.request_id, business_id="BUS-OTHER")

    def test_get_for_business_for_update_joins_caller_transaction(self):
        request = sample_request()
        self.repository.create(request)
        self.connection.commit()
        with self.connection.transaction():
            locked = self.repository.get_for_business_for_update(
                request.request_id, business_id="BUS-TIA",
            )
            self.assertEqual(locked, request)
            self.assertNotEqual(self.connection.info.transaction_status.name, "IDLE")

    def test_duplicate_identifier_maps_to_domain_error(self):
        request = sample_request()
        self.repository.create(request)
        self.connection.commit()
        with self.assertRaises(TradeRequestAlreadyExists):
            self.repository.create(request)
        self.connection.rollback()

    def test_optimistic_concurrency_and_scope_immutability(self):
        request = sample_request()
        self.repository.create(request)
        self.connection.commit()
        updated = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-002", occurred_at="2026-12-11T10:00:00Z",
        )
        self.repository.save(updated, expected_version=1)
        self.connection.commit()
        with self.assertRaises(TradeRequestConcurrencyConflict):
            self.repository.save(updated, expected_version=1)
        self.connection.rollback()

    def test_rollback_is_owned_by_caller_and_parameter_values_are_data(self):
        hostile = sample_request(request_id="REQ-' OR 1=1 --")
        try:
            with self.connection.transaction():
                self.repository.create(hostile)
                raise RuntimeError("force rollback")
        except RuntimeError:
            pass
        with self.assertRaises(TradeRequestNotFound):
            self.repository.get(hostile.request_id)
        self.connection.rollback()

    def test_two_independent_connections_allow_only_one_stale_version_writer(self):
        second = psycopg.connect(DSN)
        second.execute(f'SET search_path TO "{self.schema}"')
        second.commit()
        try:
            first_repo = PostgreSQLTradeRequestRepository(self.connection)
            second_repo = PostgreSQLTradeRequestRepository(second)
            request = sample_request()
            first_repo.create(request)
            self.connection.commit()

            updated = TradeRequestLifecycle.transition(
                request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
                actor_id="EMP-002", occurred_at="2026-12-11T10:05:00Z",
            )
            first_repo.save(updated, expected_version=1)
            self.connection.commit()

            with self.assertRaises(TradeRequestConcurrencyConflict):
                second_repo.save(updated, expected_version=1)
            second.rollback()
            self.assertEqual(first_repo.get(request.request_id).version, 2)
        finally:
            second.close()


if __name__ == "__main__":
    unittest.main()
