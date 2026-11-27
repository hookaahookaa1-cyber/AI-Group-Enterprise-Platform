"""Business-scoped SQLite storage for generated TIA reports."""

from __future__ import annotations

import json
import sqlite3

from group_foundation.models import Scope

from .models import ReportSection, TIAReport


class TIAReportAlreadyExists(RuntimeError):
    pass


class TIAReportNotFound(RuntimeError):
    pass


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

    @staticmethod
    def _dump(item: TIAReport) -> str:
        return json.dumps({
            "report_id": item.report_id,
            "request_id": item.request_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "generated_by": item.generated_by,
            "generated_at": item.generated_at,
            "title": item.title,
            "sections": [
                {
                    "heading": section.heading,
                    "body": section.body,
                    "evidence_ids": list(section.evidence_ids),
                }
                for section in item.sections
            ],
            "counterparty_ids": list(item.counterparty_ids),
            "discovery_candidate_ids": list(item.discovery_candidate_ids),
            "rfq_ids": list(item.rfq_ids),
            "offer_ids": list(item.offer_ids),
            "verification_check_ids": list(item.verification_check_ids),
            "analysis_ids": list(item.analysis_ids),
            "risk_review_ids": list(item.risk_review_ids),
            "evidence_ids": list(item.evidence_ids),
            "open_items": list(item.open_items),
            "limitations": list(item.limitations),
            "markdown": item.markdown,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> TIAReport:
        data = json.loads(raw)
        scope = data["scope"]
        return TIAReport(
            report_id=data["report_id"],
            request_id=data["request_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            generated_by=data["generated_by"],
            generated_at=data["generated_at"],
            title=data["title"],
            sections=tuple(
                ReportSection(
                    heading=item["heading"],
                    body=item["body"],
                    evidence_ids=tuple(item["evidence_ids"]),
                )
                for item in data["sections"]
            ),
            counterparty_ids=tuple(data["counterparty_ids"]),
            discovery_candidate_ids=tuple(data["discovery_candidate_ids"]),
            rfq_ids=tuple(data["rfq_ids"]),
            offer_ids=tuple(data["offer_ids"]),
            verification_check_ids=tuple(data["verification_check_ids"]),
            analysis_ids=tuple(data["analysis_ids"]),
            risk_review_ids=tuple(data["risk_review_ids"]),
            evidence_ids=tuple(data["evidence_ids"]),
            open_items=tuple(data["open_items"]),
            limitations=tuple(data["limitations"]),
            markdown=data["markdown"],
        )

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
