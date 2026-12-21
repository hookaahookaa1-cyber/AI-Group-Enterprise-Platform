"""Shared Trade Request repository conformance tests for SQLite and PostgreSQL."""
from __future__ import annotations

import os
import sqlite3
import unittest
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

from group_foundation.models import Scope
from tia.requests import (
    SQLiteTradeRequestRepository,
    TradeRequestAlreadyExists,
    TradeRequestConcurrencyConflict,
    TradeRequestLifecycle,
    TradeRequestNotFound,
    TradeRequestStatus,
    TradeType,
)
from tests.test_tia_trade_requests import sample_request

try:
    import psycopg
    from tia.requests import PostgreSQLTradeRequestRepository
except ImportError:  # pragma: no cover
    psycopg = None
    PostgreSQLTradeRequestRepository = None

DSN = os.environ.get("TIA_POSTGRES_DSN")


class TradeRequestRepositoryConformance:
    """Backend-neutral behavioral contract; concrete classes provide a repo."""

    def test_round_trip_preserves_all_domain_fields_and_decimal_values(self):
        request = sample_request(
            trade_type=TradeType.CROSS_TRADE,
            supplier_countries=("Peru", "Morocco"),
            origin_countries=("Peru",),
            buyer_country="China",
            destination_country="China",
        )
        self.repository.create(request)
        self.assertEqual(self.repository.get(request.request_id), request)

    def test_duplicate_identifier_uses_domain_exception(self):
        request = sample_request()
        self.repository.create(request)
        with self.assertRaises(TradeRequestAlreadyExists):
            self.repository.create(request)

    def test_exact_business_reads_and_deterministic_limited_listing(self):
        first = sample_request(request_id="REQ-B-002")
        second = sample_request(request_id="REQ-B-001")
        other = sample_request(
            request_id="REQ-C-001",
            scope=Scope("GRP-001", business_id="BUS-OTHER"),
        )
        for request in (first, other, second):
            self.repository.create(request)
        self.assertEqual(
            tuple(x.request_id for x in self.repository.list_for_business("BUS-TIA", limit=1)),
            ("REQ-B-001",),
        )
        with self.assertRaises(TradeRequestNotFound):
            self.repository.get_for_business(first.request_id, business_id="BUS-OTHER")

    def test_new_records_must_start_at_version_one(self):
        with self.assertRaises(ValueError):
            self.repository.create(replace(sample_request(), version=2))

    def test_scope_and_creator_are_immutable(self):
        request = sample_request()
        self.repository.create(request)
        changed_scope = replace(request, scope=Scope("GRP-OTHER", business_id="BUS-TIA"), version=2)
        with self.assertRaises(ValueError):
            self.repository.save(changed_scope, expected_version=1)
        changed_creator = replace(request, created_by="EMP-OTHER", version=2)
        with self.assertRaises(ValueError):
            self.repository.save(changed_creator, expected_version=1)

    def test_stale_version_is_rejected(self):
        request = sample_request()
        self.repository.create(request)
        updated = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-002", occurred_at="2026-12-11T10:10:00Z",
        )
        self.repository.save(updated, expected_version=1)
        with self.assertRaises(TradeRequestConcurrencyConflict):
            self.repository.save(updated, expected_version=1)

    def test_repository_does_not_commit_caller_owned_transaction(self):
        request = sample_request()
        self.repository.create(request)
        self.connection.rollback()
        with self.assertRaises(TradeRequestNotFound):
            self.repository.get(request.request_id)


class SQLiteTradeRequestConformanceTests(TradeRequestRepositoryConformance, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTradeRequestRepository(self.connection)

    def tearDown(self):
        self.connection.close()


@unittest.skipUnless(DSN and psycopg, "requires disposable PostgreSQL and TIA_POSTGRES_DSN")
class PostgreSQLTradeRequestConformanceTests(TradeRequestRepositoryConformance, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_trade_request_conformance_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        migration = Path("db/migrations/tia/0001_create_trade_requests.sql").read_text()
        with self.connection.cursor() as cur:
            cur.execute(migration)
        self.connection.commit()
        self.repository = PostgreSQLTradeRequestRepository(self.connection)

    def tearDown(self):
        self.connection.rollback()
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
