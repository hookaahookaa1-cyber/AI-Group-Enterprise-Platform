"""Business-scoped SQLite storage for generated TIA reports."""

from __future__ import annotations

import sqlite3


from .models import TIAReport
from .codec import dump_tia_report, load_tia_report
from .repository import TIAReportRepository, TIAReportRepositoryError, TIAReportAlreadyExists, TIAReportNotFound


class SQLiteTIAReportRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_reports (
                report_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _dump(item: TIAReport) -> str:
        return dump_tia_report(item)

    @staticmethod
    def _load(raw: str) -> TIAReport:
        return load_tia_report(raw)

    def add(self, item: TIAReport) -> TIAReport:
        if not isinstance(item, TIAReport):
            raise TypeError("item must be a TIAReport")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_reports
                    (report_id, group_id, business_id, request_id, generated_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    item.report_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.generated_at, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise TIAReportAlreadyExists(item.report_id) from exc
        return item

    def get_for_business(self, report_id: str, *, business_id: str) -> TIAReport:
        row = self._connection.execute(
            "SELECT record_json FROM tia_reports WHERE report_id = ? AND business_id = ?",
            (report_id, business_id),
        ).fetchone()
        if row is None:
            raise TIAReportNotFound(report_id)
        return self._load(row[0])

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[TIAReport, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_reports
             WHERE request_id = ? AND business_id = ?
             ORDER BY generated_at DESC, report_id
             LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
