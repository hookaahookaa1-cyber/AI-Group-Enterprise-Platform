"""Caller-managed PostgreSQL adapter for immutable TIA reports."""
from __future__ import annotations
from typing import Any
from ai_group_platform.schema_migrations import SchemaMigration
from .codec import dump_tia_report, load_tia_report
from .models import TIAReport
from .repository import TIAReportAlreadyExists, TIAReportNotFound

TIA_REPORT_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_reports",
        statements=(
            """CREATE TABLE tia_reports (
                report_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_reports_request_order
                ON tia_reports (business_id, request_id, generated_at DESC, report_id)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 6 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='tia_reports'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='ix_tia_reports_request_order'""",
        ),
    ),
)

class PostgreSQLTIAReportRepository:
    """Immutable rendered report persistence; transaction control stays with caller."""
    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: TIAReport) -> TIAReport:
        if not isinstance(item, TIAReport):
            raise TypeError("item must be a TIAReport")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_reports
                   (report_id, group_id, business_id, request_id, generated_at, record_json)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING RETURNING report_id""",
                (item.report_id, item.scope.group_id, item.scope.business_id,
                 item.request_id, item.generated_at, dump_tia_report(item)),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise TIAReportAlreadyExists(item.report_id)
        return item

    def get_for_business(self, report_id: str, *, business_id: str) -> TIAReport:
        with self._connection.cursor() as cur:
            cur.execute("SELECT record_json FROM tia_reports WHERE report_id=%s AND business_id=%s",
                        (report_id, business_id))
            row = cur.fetchone()
        if row is None:
            raise TIAReportNotFound(report_id)
        return load_tia_report(row[0])

    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 100) -> tuple[TIAReport, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute("""SELECT record_json FROM tia_reports
                WHERE request_id=%s AND business_id=%s
                ORDER BY generated_at DESC, report_id LIMIT %s""",
                (request_id, business_id, limit))
            rows = cur.fetchall()
        return tuple(load_tia_report(row[0]) for row in rows)
