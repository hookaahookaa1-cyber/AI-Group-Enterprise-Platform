"""Caller-managed PostgreSQL adapter for TIA criterion-level verification checks."""
from __future__ import annotations
from typing import Any
from ai_group_platform.schema_migrations import SchemaMigration
from .codec import dump_verification_check, load_verification_check
from .models import VerificationCheck
from .repository import VerificationAlreadyExists

VERIFICATION_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_verification_checks",
        statements=(
            """CREATE TABLE tia_verification_checks (
                check_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                counterparty_id TEXT NOT NULL,
                criterion_key TEXT NOT NULL,
                reviewed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_verification_counterparty_order
                ON tia_verification_checks (business_id, counterparty_id, reviewed_at DESC, check_id)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 7 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='tia_verification_checks'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='ix_tia_verification_counterparty_order'""",
        ),
    ),
)

class PostgreSQLVerificationRepository:
    """Immutable verification check storage; no legal certification semantics."""
    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: VerificationCheck) -> VerificationCheck:
        if not isinstance(item, VerificationCheck):
            raise TypeError("item must be a VerificationCheck")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_verification_checks
                   (check_id, group_id, business_id, counterparty_id, criterion_key, reviewed_at, record_json)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING RETURNING check_id""",
                (item.check_id, item.scope.group_id, item.scope.business_id,
                 item.counterparty_id, item.criterion_key, item.reviewed_at,
                 dump_verification_check(item)),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise VerificationAlreadyExists(item.check_id)
        return item

    def list_for_counterparty(self, counterparty_id: str, *, business_id: str, limit: int = 200) -> tuple[VerificationCheck, ...]:
        if not isinstance(counterparty_id, str) or not counterparty_id.strip():
            raise ValueError("counterparty_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute("""SELECT record_json FROM tia_verification_checks
                WHERE counterparty_id=%s AND business_id=%s
                ORDER BY reviewed_at DESC, check_id LIMIT %s""",
                (counterparty_id, business_id, limit))
            rows = cur.fetchall()
        return tuple(load_verification_check(row[0]) for row in rows)
