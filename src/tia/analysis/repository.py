"""Business-scoped SQLite repository for auditable commercial analyses."""

from __future__ import annotations

import sqlite3


from .records import CommercialAnalysisRecord
from .commercial_codec import dump_commercial_analysis, load_commercial_analysis
from .repository_port import CommercialAnalysisRepository, CommercialAnalysisRepositoryError, CommercialAnalysisAlreadyExists, CommercialAnalysisNotFound


class SQLiteCommercialAnalysisRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_commercial_analyses (
                analysis_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                analyzed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _dump(item: CommercialAnalysisRecord) -> str:
        return dump_commercial_analysis(item)

    @staticmethod
    def _load(raw: str) -> CommercialAnalysisRecord:
        return load_commercial_analysis(raw)

    def add(self, item: CommercialAnalysisRecord) -> CommercialAnalysisRecord:
        if not isinstance(item, CommercialAnalysisRecord):
            raise TypeError("item must be a CommercialAnalysisRecord")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_commercial_analyses
                    (analysis_id, group_id, business_id, request_id, analyzed_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    item.analysis_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.analyzed_at, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise CommercialAnalysisAlreadyExists(item.analysis_id) from exc
        return item

    def get_for_business(self, analysis_id: str, *, business_id: str) -> CommercialAnalysisRecord:
        row = self._connection.execute(
            "SELECT record_json FROM tia_commercial_analyses WHERE analysis_id = ? AND business_id = ?",
            (analysis_id, business_id),
        ).fetchone()
        if row is None:
            raise CommercialAnalysisNotFound(analysis_id)
        return self._load(row[0])

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[CommercialAnalysisRecord, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_commercial_analyses
             WHERE request_id = ? AND business_id = ?
             ORDER BY analyzed_at DESC, analysis_id
             LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
