"""Caller-managed PostgreSQL adapter for TIA trade requests (psycopg 3)."""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration


from .models import TradeRequest
from .codec import dump_trade_request, load_trade_request

from .repository import (
    TradeRequestAlreadyExists, TradeRequestConcurrencyConflict,
    TradeRequestNotFound,
)


class PostgreSQLTradeRequestRepository:
    """PostgreSQL implementation; never opens, commits, or rolls back a transaction.

    The supplied connection must be a psycopg 3 connection whose transaction
    lifecycle is owned by the caller.
    """

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        """Expose exact connection identity for transaction composition checks."""
        return self._connection

    def create(self, request: TradeRequest) -> TradeRequest:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if request.version != 1:
            raise ValueError("New trade requests must start at version 1")
        try:
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO tia_trade_requests
                    (request_id, group_id, company_id, business_id, status, version, record_json)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (request.request_id, request.scope.group_id, request.scope.company_id,
                     request.scope.business_id, request.status.value, request.version, dump_trade_request(request)),
                )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise TradeRequestAlreadyExists(request.request_id) from exc
            raise
        return request

    def _fetch_one(self, sql: str, params: tuple[Any, ...]) -> TradeRequest:
        with self._connection.cursor() as cur:
            cur.execute(sql, params)
            row = cur.fetchone()
        if row is None:
            raise TradeRequestNotFound(str(params[0]))
        return load_trade_request(row[0])

    def get(self, request_id: str) -> TradeRequest:
        return self._fetch_one(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = %s", (request_id,)
        )

    def get_for_business(self, request_id: str, *, business_id: str) -> TradeRequest:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        return self._fetch_one(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = %s AND business_id = %s",
            (request_id, business_id),
        )

    def get_for_business_for_update(self, request_id: str, *, business_id: str) -> TradeRequest:
        """Read the exact Business request while holding its row lock in the caller transaction."""
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        return self._fetch_one(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = %s AND business_id = %s FOR UPDATE",
            (request_id, business_id),
        )

    def save(self, request: TradeRequest, *, expected_version: int) -> TradeRequest:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if request.version != expected_version + 1:
            raise ValueError("Updated request version must be exactly expected_version + 1")
        current = self.get(request.request_id)
        if current.scope != request.scope or current.created_by != request.created_by:
            raise ValueError("Trade request scope and creator are immutable")
        with self._connection.cursor() as cur:
            cur.execute(
                """UPDATE tia_trade_requests SET status = %s, version = %s, record_json = %s
                   WHERE request_id = %s AND version = %s""",
                (request.status.value, request.version, dump_trade_request(request), request.request_id, expected_version),
            )
            changed = cur.rowcount
        if changed == 0:
            raise TradeRequestConcurrencyConflict(request.request_id)
        return request

    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[TradeRequest, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_trade_requests
                   WHERE business_id = %s ORDER BY request_id LIMIT %s""",
                (business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_trade_request(row[0]) for row in rows)


TRADE_REQUEST_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_trade_requests",
        statements=(
            """
            CREATE TABLE tia_trade_requests (
                request_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL CHECK (version >= 1),
                record_json TEXT NOT NULL
            )
            """,
            """
            CREATE INDEX tia_trade_requests_business_request_idx
                ON tia_trade_requests (business_id, request_id)
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 7
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = 'tia_trade_requests'
            """,
            """
            SELECT COUNT(*) = 1
              FROM pg_indexes
             WHERE schemaname = current_schema()
               AND tablename = 'tia_trade_requests'
               AND indexname = 'tia_trade_requests_business_request_idx'
            """,
        ),
    ),
)
