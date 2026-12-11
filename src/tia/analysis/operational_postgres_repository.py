"""Caller-managed PostgreSQL adapter for versioned TIA operational assessments."""
from __future__ import annotations
from typing import Any
from ai_group_platform.schema_migrations import SchemaMigration
from .operational_codec import dump_operational_assessment, load_operational_assessment
from .operational_records import OperationalAssessmentRecord
from .operational_repository_port import OperationalAssessmentAlreadyExists

OPERATIONAL_ASSESSMENT_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_operational_assessments",
        statements=(
            """CREATE TABLE tia_operational_assessments (
                assessment_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                version INTEGER NOT NULL CHECK (version >= 1),
                assessed_at TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, version)
            )""",
            """CREATE INDEX ix_tia_operational_request_version
                ON tia_operational_assessments (business_id, request_id, version DESC)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 7 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='tia_operational_assessments'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='ix_tia_operational_request_version'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='tia_operational_assessments_business_id_request_id_version_key'""",
        ),
    ),
)

class PostgreSQLOperationalAssessmentRepository:
    """Immutable assessment history; the caller owns transaction and retry policy."""
    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: OperationalAssessmentRecord) -> OperationalAssessmentRecord:
        if not isinstance(item, OperationalAssessmentRecord):
            raise TypeError("item must be an OperationalAssessmentRecord")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_operational_assessments
                   (assessment_id, group_id, business_id, request_id, version, assessed_at, record_json)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING RETURNING assessment_id""",
                (item.assessment_id, item.scope.group_id, item.scope.business_id,
                 item.request_id, item.version, item.assessed_at, dump_operational_assessment(item)),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise OperationalAssessmentAlreadyExists(item.assessment_id)
        return item

    def latest_for_request(self, request_id: str, *, business_id: str) -> OperationalAssessmentRecord | None:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        with self._connection.cursor() as cur:
            cur.execute("""SELECT record_json FROM tia_operational_assessments
                WHERE request_id=%s AND business_id=%s
                ORDER BY version DESC LIMIT 1""", (request_id, business_id))
            row = cur.fetchone()
        return load_operational_assessment(row[0]) if row else None

    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 100) -> tuple[OperationalAssessmentRecord, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute("""SELECT record_json FROM tia_operational_assessments
                WHERE request_id=%s AND business_id=%s
                ORDER BY version DESC LIMIT %s""", (request_id, business_id, limit))
            rows = cur.fetchall()
        return tuple(load_operational_assessment(row[0]) for row in rows)
