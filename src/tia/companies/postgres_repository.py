"""Caller-managed PostgreSQL adapter for TIA counterparties (psycopg 3)."""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration

from .codec import dump_counterparty, load_counterparty
from .models import CounterpartyProfile
from .repository import CounterpartyAlreadyExists, CounterpartyNotFound


COUNTERPARTY_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_counterparties",
        statements=(
            """
            CREATE TABLE tia_counterparties (
                counterparty_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                CONSTRAINT tia_counterparties_business_name_country_key
                    UNIQUE (business_id, normalized_name, country)
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 7
              AND COUNT(*) FILTER (WHERE column_name='counterparty_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='company_id' AND data_type='text' AND is_nullable='YES') = 1
              AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='normalized_name' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='country' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = 'tia_counterparties'
            """,
            """
            SELECT COUNT(*) = 1
              FROM pg_constraint c
              JOIN pg_class t ON t.oid = c.conrelid
              JOIN pg_namespace n ON n.oid = t.relnamespace
             WHERE n.nspname = current_schema()
               AND t.relname = 'tia_counterparties'
               AND c.contype = 'u'
               AND pg_get_constraintdef(c.oid) LIKE 'UNIQUE (business_id, normalized_name, country)%'
            """,
            """
            SELECT COUNT(*) = 0
              FROM information_schema.referential_constraints rc
              JOIN information_schema.table_constraints tc
                ON tc.constraint_catalog=rc.constraint_catalog
               AND tc.constraint_schema=rc.constraint_schema
               AND tc.constraint_name=rc.constraint_name
             WHERE tc.table_schema=current_schema()
               AND tc.table_name='tia_counterparties'
            """,
        ),
    ),
)


class PostgreSQLCounterpartyRepository:
    """PostgreSQL implementation; never opens, commits, or rolls back a transaction."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        """Expose exact connection identity for transaction composition checks."""
        return self._connection

    def create(self, item: CounterpartyProfile) -> CounterpartyProfile:
        if not isinstance(item, CounterpartyProfile):
            raise TypeError("item must be a CounterpartyProfile")
        try:
            with self._connection.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tia_counterparties
                        (counterparty_id, group_id, company_id, business_id,
                         normalized_name, country, record_json)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        item.counterparty_id, item.scope.group_id, item.scope.company_id,
                        item.scope.business_id, item.normalized_name, item.country,
                        dump_counterparty(item),
                    ),
                )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise CounterpartyAlreadyExists(
                    "Counterparty ID or exact business/name/country identity already exists"
                ) from exc
            raise
        return item

    def get(self, counterparty_id: str, *, business_id: str) -> CounterpartyProfile:
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_counterparties
                 WHERE counterparty_id = %s AND business_id = %s
                """,
                (counterparty_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise CounterpartyNotFound(counterparty_id)
        return load_counterparty(row[0])

    def list_for_business(
        self, business_id: str, *, limit: int = 100,
    ) -> tuple[CounterpartyProfile, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_counterparties
                 WHERE business_id = %s
                 ORDER BY normalized_name, country, counterparty_id
                 LIMIT %s
                """,
                (business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_counterparty(row[0]) for row in rows)
