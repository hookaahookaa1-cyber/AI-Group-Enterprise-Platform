"""Caller-managed PostgreSQL adapter for TIA supplier offers (psycopg 3)."""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration

from .codec import dump_offer, load_offer
from .models import Offer
from .repository import (
    OfferAlreadyExists, OfferConcurrencyConflict, OfferNotFound,
)


OFFER_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_supplier_offers",
        statements=(
            """
            CREATE TABLE tia_supplier_offers (
                offer_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                counterparty_id TEXT NOT NULL,
                source_reference TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL CHECK (version >= 1),
                record_json TEXT NOT NULL,
                CONSTRAINT tia_supplier_offer_source_identity_key
                    UNIQUE (business_id, request_id, counterparty_id, source_reference)
            )
            """,
            """
            CREATE INDEX ix_tia_supplier_offers_request_order
                ON tia_supplier_offers (business_id, request_id, offer_id)
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 9
              AND COUNT(*) FILTER (WHERE column_name='offer_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='request_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='counterparty_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='source_reference' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='status' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='version' AND data_type='integer' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
              FROM information_schema.columns
             WHERE table_schema=current_schema() AND table_name='tia_supplier_offers'
            """,
            """
            SELECT COUNT(*) = 1
              FROM pg_constraint c
              JOIN pg_class t ON t.oid=c.conrelid
              JOIN pg_namespace n ON n.oid=t.relnamespace
             WHERE n.nspname=current_schema()
               AND t.relname='tia_supplier_offers'
               AND c.contype='u'
               AND pg_get_constraintdef(c.oid) LIKE 'UNIQUE (business_id, request_id, counterparty_id, source_reference)%'
            """,
            """
            SELECT COUNT(*) = 1 FROM pg_indexes
             WHERE schemaname=current_schema()
               AND indexname='ix_tia_supplier_offers_request_order'
               AND indexdef LIKE '%(business_id, request_id, offer_id)%'
            """,
        ),
    ),
)


class PostgreSQLOfferRepository:
    """PostgreSQL implementation; never opens, commits, or rolls back a transaction."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        """Expose exact connection identity for transaction composition checks."""
        return self._connection

    def create(self, item: Offer) -> Offer:
        if not isinstance(item, Offer):
            raise TypeError("item must be an Offer")
        if item.version != 1:
            raise ValueError("New offers must start at version 1")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                INSERT INTO tia_supplier_offers
                    (offer_id, group_id, business_id, request_id, counterparty_id,
                     source_reference, status, version, record_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                RETURNING offer_id
                """,
                (
                    item.offer_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.counterparty_id, item.source_reference,
                    item.status.value, item.version, dump_offer(item),
                ),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise OfferAlreadyExists(item.offer_id)
        return item

    def get_for_business(self, offer_id: str, *, business_id: str) -> Offer:
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_supplier_offers
                 WHERE offer_id=%s AND business_id=%s
                """,
                (offer_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise OfferNotFound(offer_id)
        return load_offer(row[0])

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 200,
    ) -> tuple[Offer, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_supplier_offers
                 WHERE request_id=%s AND business_id=%s
                 ORDER BY offer_id
                 LIMIT %s
                """,
                (request_id, business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_offer(row[0]) for row in rows)

    def save(self, item: Offer, *, expected_version: int) -> Offer:
        if not isinstance(item, Offer):
            raise TypeError("item must be an Offer")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if item.version != expected_version + 1:
            raise ValueError("Updated offer version must be expected_version + 1")
        current = self.get_for_business(item.offer_id, business_id=item.scope.business_id)
        if (
            current.scope != item.scope
            or current.request_id != item.request_id
            or current.counterparty_id != item.counterparty_id
            or current.source_reference != item.source_reference
            or current.created_by != item.created_by
        ):
            raise ValueError("Offer scope, request, counterparty, source and creator are immutable")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                UPDATE tia_supplier_offers
                   SET status=%s, version=%s, record_json=%s
                 WHERE offer_id=%s AND business_id=%s AND version=%s
                """,
                (
                    item.status.value, item.version, dump_offer(item),
                    item.offer_id, item.scope.business_id, expected_version,
                ),
            )
            changed = cur.rowcount
        if changed == 0:
            raise OfferConcurrencyConflict(item.offer_id)
        return item
