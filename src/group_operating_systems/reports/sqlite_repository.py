"""Local/reference SQLite adapter for operational report metadata."""

from __future__ import annotations

import json
import sqlite3

from group_foundation.models import Scope

from .models import (
    OperationalReport, ReportStatus, ReportTransitionRecord, ReportType,
)


class ReportRepositoryError(RuntimeError):
    pass


class ReportAlreadyExists(ReportRepositoryError):
    pass


class ReportNotFound(ReportRepositoryError):
    pass


class ReportConcurrencyConflict(ReportRepositoryError):
    pass


class ReportOwnershipChangeRejected(ReportRepositoryError):
    pass


class SQLiteOperationalReportRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_operational_reports (
                report_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                report_type TEXT NOT NULL,
                period_end TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _serialize(report: OperationalReport) -> str:
        data = {
            "report_id": report.report_id,
            "scope": {
                "group_id": report.scope.group_id,
                "company_id": report.scope.company_id,
                "business_id": report.scope.business_id,
            },
            "report_type": ReportType(report.report_type).value,
            "title": report.title,
            "period_start": report.period_start,
            "period_end": report.period_end,
            "prepared_by": report.prepared_by,
            "generated_at": report.generated_at,
            "summary": report.summary,
            "findings": list(report.findings),
            "recommendations": list(report.recommendations),
            "source_refs": list(report.source_refs),
            "quality_notes": list(report.quality_notes),
            "status": ReportStatus(report.status).value,
            "version": report.version,
            "reviewed_by": report.reviewed_by,
            "reviewed_at": report.reviewed_at,
            "history": [
                {
                    "report_id": item.report_id,
                    "from_status": ReportStatus(item.from_status).value,
                    "to_status": ReportStatus(item.to_status).value,
                    "actor_id": item.actor_id,
                    "occurred_at": item.occurred_at,
                    "reason": item.reason,
                }
                for item in report.history
            ],
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _deserialize(raw: str) -> OperationalReport:
        data = json.loads(raw)
        scope = data["scope"]
        history = tuple(
            ReportTransitionRecord(
                report_id=item["report_id"],
                from_status=ReportStatus(item["from_status"]),
                to_status=ReportStatus(item["to_status"]),
                actor_id=item["actor_id"],
                occurred_at=item["occurred_at"],
                reason=item.get("reason", ""),
            )
            for item in data.get("history", [])
        )
        return OperationalReport(
            report_id=data["report_id"],
            scope=Scope(
                scope["group_id"],
                company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            report_type=ReportType(data["report_type"]),
            title=data["title"],
            period_start=data["period_start"],
            period_end=data["period_end"],
            prepared_by=data["prepared_by"],
            generated_at=data["generated_at"],
            summary=data["summary"],
            findings=tuple(data.get("findings", [])),
            recommendations=tuple(data.get("recommendations", [])),
            source_refs=tuple(data.get("source_refs", [])),
            quality_notes=tuple(data.get("quality_notes", [])),
            status=ReportStatus(data["status"]),
            version=data["version"],
            reviewed_by=data.get("reviewed_by"),
            reviewed_at=data.get("reviewed_at"),
            history=history,
        )

    def create(self, report: OperationalReport) -> OperationalReport:
        if not isinstance(report, OperationalReport):
            raise TypeError("report must be an OperationalReport")
        if report.version != 1 or report.history:
            raise ValueError("New reports must start at version 1 with empty history")
        try:
            self._connection.execute(
                """
                INSERT INTO group_operational_reports
                    (report_id, group_id, company_id, business_id, report_type, period_end, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.report_id, report.scope.group_id, report.scope.company_id,
                    report.scope.business_id, ReportType(report.report_type).value,
                    report.period_end, ReportStatus(report.status).value, report.version,
                    self._serialize(report),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ReportAlreadyExists(report.report_id) from exc
        return report

    def get(self, report_id: str) -> OperationalReport:
        row = self._connection.execute(
            "SELECT record_json FROM group_operational_reports WHERE report_id = ?",
            (report_id,),
        ).fetchone()
        if row is None:
            raise ReportNotFound(report_id)
        return self._deserialize(row[0])

    def save(self, report: OperationalReport, *, expected_version: int) -> OperationalReport:
        existing = self.get(report.report_id)
        if existing.scope != report.scope or existing.prepared_by != report.prepared_by:
            raise ReportOwnershipChangeRejected("Report scope and preparer are immutable")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if report.version != expected_version + 1:
            raise ValueError("Updated report version must be exactly expected_version + 1")
        cursor = self._connection.execute(
            """
            UPDATE group_operational_reports
               SET status = ?, version = ?, record_json = ?
             WHERE report_id = ? AND version = ?
            """,
            (
                ReportStatus(report.status).value, report.version,
                self._serialize(report), report.report_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise ReportConcurrencyConflict(report.report_id)
        return report

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[OperationalReport, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM group_operational_reports
             WHERE group_id = ? AND company_id IS ? AND business_id IS ?
             ORDER BY period_end DESC, report_id LIMIT ?
            """,
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)
