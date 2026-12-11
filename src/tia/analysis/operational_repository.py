"""Business-scoped persistence for versioned operational assessments."""
from __future__ import annotations

import sqlite3


from .operational_records import OperationalAssessmentRecord
from .operational_codec import dump_operational_assessment, load_operational_assessment
from .operational_repository_port import OperationalAssessmentRepository, OperationalAssessmentRepositoryError, OperationalAssessmentAlreadyExists


class OperationalAssessmentNotFound(OperationalAssessmentRepositoryError):
    pass


class SQLiteOperationalAssessmentRepository:
    """Caller-managed SQLite reference adapter; authorization stays at the app boundary."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_operational_assessments (
                assessment_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                assessed_at TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, version)
            )
            """
        )

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _dump(item: OperationalAssessmentRecord) -> str:
        return dump_operational_assessment(item)

    @staticmethod
    def _load(raw: str) -> OperationalAssessmentRecord:
        return load_operational_assessment(raw)

    def add(self, item: OperationalAssessmentRecord) -> OperationalAssessmentRecord:
        if not isinstance(item, OperationalAssessmentRecord):
            raise TypeError("item must be an OperationalAssessmentRecord")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_operational_assessments
                    (assessment_id, group_id, business_id, request_id, version, assessed_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.assessment_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.version, item.assessed_at, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise OperationalAssessmentAlreadyExists(item.assessment_id) from exc
        return item

    def latest_for_request(
        self, request_id: str, *, business_id: str,
    ) -> OperationalAssessmentRecord | None:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        row = self._connection.execute(
            """
            SELECT record_json FROM tia_operational_assessments
             WHERE request_id = ? AND business_id = ?
             ORDER BY version DESC LIMIT 1
            """,
            (request_id, business_id),
        ).fetchone()
        return self._load(row[0]) if row else None

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[OperationalAssessmentRecord, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_operational_assessments
             WHERE request_id = ? AND business_id = ?
             ORDER BY version DESC LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
