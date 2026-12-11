"""Caller-managed SQLite reference adapter for TIA trade requests."""

from __future__ import annotations

import sqlite3


from .models import TradeRequest


from .codec import dump_trade_request, load_trade_request

from .repository import (
    TradeRequestAlreadyExists, TradeRequestConcurrencyConflict,
    TradeRequestNotFound,
)

class SQLiteTradeRequestRepository:
    """Local/reference persistence only; authorization belongs in the app boundary."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_trade_requests (
                request_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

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
            self._connection.execute(
                """
                INSERT INTO tia_trade_requests
                    (request_id, group_id, company_id, business_id, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request.request_id, request.scope.group_id, request.scope.company_id,
                    request.scope.business_id, request.status.value, request.version,
                    dump_trade_request(request),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise TradeRequestAlreadyExists(request.request_id) from exc
        return request

    def get_for_business(self, request_id: str, *, business_id: str) -> TradeRequest:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        row = self._connection.execute(
            """
            SELECT record_json FROM tia_trade_requests
             WHERE request_id = ? AND business_id = ?
            """,
            (request_id, business_id),
        ).fetchone()
        if row is None:
            raise TradeRequestNotFound(request_id)
        return load_trade_request(row[0])

    def get(self, request_id: str) -> TradeRequest:
        row = self._connection.execute(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if row is None:
            raise TradeRequestNotFound(request_id)
        return load_trade_request(row[0])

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
        cursor = self._connection.execute(
            """
            UPDATE tia_trade_requests
               SET status = ?, version = ?, record_json = ?
             WHERE request_id = ? AND version = ?
            """,
            (
                request.status.value, request.version, dump_trade_request(request),
                request.request_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise TradeRequestConcurrencyConflict(request.request_id)
        return request

    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[TradeRequest, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_trade_requests
             WHERE business_id = ?
             ORDER BY request_id
             LIMIT ?
            """,
            (business_id, limit),
        ).fetchall()
        return tuple(load_trade_request(row[0]) for row in rows)
