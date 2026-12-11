"""Caller-managed PostgreSQL adapter for TIA RFQ drafts (psycopg 3)."""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration

from .codec import dump_rfq, load_rfq
from .models import RFQDraft
from .repository import RFQAlreadyExists, RFQConcurrencyConflict, RFQNotFound


RFQ_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_rfq_drafts",
        statements=(
            """
            CREATE TABLE tia_rfq_drafts (
                rfq_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                counterparty_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL CHECK (version >= 1),
                record_json TEXT NOT NULL
            )
            """,
            """
            CREATE INDEX ix_tia_rfq_request_order
                ON tia_rfq_drafts (business_id, request_id, rfq_id)
            """,
            """
            CREATE INDEX ix_tia_rfq_business_order
                ON tia_rfq_drafts (business_id, rfq_id)
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 8
              AND COUNT(*) FILTER (WHERE column_name='rfq_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='request_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='counterparty_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='status' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='version' AND data_type='integer' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
              FROM information_schema.columns
             WHERE table_schema=current_schema() AND table_name='tia_rfq_drafts'
            """,
            """
            SELECT COUNT(*) = 1 FROM pg_indexes
             WHERE schemaname=current_schema()
               AND indexname='ix_tia_rfq_request_order'
               AND indexdef LIKE '%(business_id, request_id, rfq_id)%'
            """,
            """
            SELECT COUNT(*) = 1 FROM pg_indexes
             WHERE schemaname=current_schema()
               AND indexname='ix_tia_rfq_business_order'
               AND indexdef LIKE '%(business_id, rfq_id)%'
            """,
        ),
    ),
)


class PostgreSQLRFQRepository:
    """PostgreSQL RFQ draft storage; contains no outbound dispatch behavior."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        """Expose exact connection identity for transaction composition checks."""
        return self._connection

    def create(self, item: RFQDraft) -> RFQDraft:
        if not isinstance(item, RFQDraft):
            raise TypeError("item must be an RFQDraft")
        if item.version != 1:
            raise ValueError("New RFQ drafts must start at version 1")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                INSERT INTO tia_rfq_drafts
                    (rfq_id, group_id, business_id, request_id, counterparty_id,
                     status, version, record_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                RETURNING rfq_id
                """,
                (
                    item.rfq_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.counterparty_id, item.status.value,
                    item.version, dump_rfq(item),
                ),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise RFQAlreadyExists(item.rfq_id)
        return item

    def get_for_business(self, rfq_id: str, *, business_id: str) -> RFQDraft:
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_rfq_drafts
                 WHERE rfq_id=%s AND business_id=%s
                """,
                (rfq_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise RFQNotFound(rfq_id)
        return load_rfq(row[0])

    def save(self, item: RFQDraft, *, expected_version: int) -> RFQDraft:
        if not isinstance(item, RFQDraft):
            raise TypeError("item must be an RFQDraft")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if item.version != expected_version + 1:
            raise ValueError("Updated RFQ version must be expected_version + 1")
        current = self.get_for_business(item.rfq_id, business_id=item.scope.business_id)
        if (
            current.scope != item.scope
            or current.request_id != item.request_id
            or current.counterparty_id != item.counterparty_id
            or current.created_by != item.created_by
        ):
            raise ValueError("RFQ scope, request, counterparty and creator are immutable")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                UPDATE tia_rfq_drafts
                   SET status=%s, version=%s, record_json=%s
                 WHERE rfq_id=%s AND business_id=%s AND version=%s
                """,
                (
                    item.status.value, item.version, dump_rfq(item),
                    item.rfq_id, item.scope.business_id, expected_version,
                ),
            )
            changed = cur.rowcount
        if changed == 0:
            raise RFQConcurrencyConflict(item.rfq_id)
        return item

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[RFQDraft, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_rfq_drafts
                 WHERE request_id=%s AND business_id=%s
                 ORDER BY rfq_id LIMIT %s
                """,
                (request_id, business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_rfq(row[0]) for row in rows)

    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[RFQDraft, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_rfq_drafts
                 WHERE business_id=%s ORDER BY rfq_id LIMIT %s
                """,
                (business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_rfq(row[0]) for row in rows)
