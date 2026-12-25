"""Caller-managed PostgreSQL adapter for immutable Offer fact/evidence mappings."""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration

from .codec import (
    dump_offer_fact_evidence_link, load_offer_fact_evidence_link,
    dump_analysis_input_evidence_link, load_analysis_input_evidence_link,
)
from .models import AnalysisInputEvidenceLink, OfferFactEvidenceLink
from .repository import (
    OfferFactEvidenceLinkAlreadyExists, AnalysisInputEvidenceLinkAlreadyExists,
)


OFFER_FACT_EVIDENCE_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_offer_fact_evidence_links",
        statements=(
            """CREATE TABLE tia_offer_fact_evidence_links (
                link_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                offer_id TEXT NOT NULL,
                offer_version INTEGER NOT NULL CHECK (offer_version > 0),
                fact_key TEXT NOT NULL,
                fact_subkey TEXT,
                linked_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_offer_fact_evidence_links_offer
               ON tia_offer_fact_evidence_links
                   (business_id, offer_id, offer_version, linked_at, link_id)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 9
                 AND COUNT(*) FILTER (WHERE column_name='link_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='offer_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='offer_version' AND data_type='integer' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='fact_key' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='fact_subkey' AND data_type='text' AND is_nullable='YES') = 1
                 AND COUNT(*) FILTER (WHERE column_name='linked_at' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
               FROM information_schema.columns
               WHERE table_schema=current_schema()
                 AND table_name='tia_offer_fact_evidence_links'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes
               WHERE schemaname=current_schema()
                 AND indexname='ix_tia_offer_fact_evidence_links_offer'
                 AND indexdef LIKE '%(business_id, offer_id, offer_version, linked_at, link_id)%'""",
        ),
    ),
)


class PostgreSQLOfferFactEvidenceLinkRepository:
    """Append-only PostgreSQL adapter; transaction ownership remains with caller."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: OfferFactEvidenceLink) -> OfferFactEvidenceLink:
        if not isinstance(item, OfferFactEvidenceLink):
            raise TypeError("item must be an OfferFactEvidenceLink")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_offer_fact_evidence_links
                   (link_id, group_id, business_id, offer_id, offer_version,
                    fact_key, fact_subkey, linked_at, record_json)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING
                   RETURNING link_id""",
                (
                    item.link_id, item.scope.group_id, item.scope.business_id,
                    item.offer_id, item.offer_version, item.fact_key.value,
                    item.fact_subkey, item.linked_at, dump_offer_fact_evidence_link(item),
                ),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise OfferFactEvidenceLinkAlreadyExists(item.link_id)
        return item

    def list_for_offer(
        self, offer_id: str, *, business_id: str, offer_version: int,
        limit: int = 500,
    ) -> tuple[OfferFactEvidenceLink, ...]:
        if not all(isinstance(value, str) and value.strip() for value in (offer_id, business_id)):
            raise ValueError("offer_id and business_id are required")
        if isinstance(offer_version, bool) or not isinstance(offer_version, int) or offer_version < 1:
            raise ValueError("offer_version must be a positive integer")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_offer_fact_evidence_links
                   WHERE offer_id=%s AND business_id=%s AND offer_version=%s
                   ORDER BY linked_at, link_id LIMIT %s""",
                (offer_id, business_id, offer_version, limit),
            )
            rows = cur.fetchall()
        return tuple(load_offer_fact_evidence_link(row[0]) for row in rows)


ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_analysis_input_evidence_links",
        statements=(
            """CREATE TABLE tia_analysis_input_evidence_links (
                link_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                offer_id TEXT NOT NULL,
                offer_version INTEGER NOT NULL CHECK (offer_version > 0),
                input_key TEXT NOT NULL,
                evidence_id TEXT NOT NULL,
                linked_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_analysis_input_evidence_links_offer
               ON tia_analysis_input_evidence_links
                   (business_id, offer_id, offer_version, input_key, linked_at, link_id)""",
            """CREATE UNIQUE INDEX ux_tia_analysis_input_evidence_links_source
               ON tia_analysis_input_evidence_links
                   (business_id, offer_id, offer_version, input_key, evidence_id)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 9
                 AND COUNT(*) FILTER (WHERE column_name='link_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='offer_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='offer_version' AND data_type='integer' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='input_key' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='evidence_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='linked_at' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
               FROM information_schema.columns
               WHERE table_schema=current_schema()
                 AND table_name='tia_analysis_input_evidence_links'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes
               WHERE schemaname=current_schema()
                 AND indexname='ix_tia_analysis_input_evidence_links_offer'
                 AND indexdef LIKE '%(business_id, offer_id, offer_version, input_key, linked_at, link_id)%'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes
               WHERE schemaname=current_schema()
                 AND indexname='ux_tia_analysis_input_evidence_links_source'
                 AND indexdef LIKE '%(business_id, offer_id, offer_version, input_key, evidence_id)%'""",
        ),
    ),
)


class PostgreSQLAnalysisInputEvidenceLinkRepository:
    """Append-only PostgreSQL adapter; transaction ownership remains with caller."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: AnalysisInputEvidenceLink) -> AnalysisInputEvidenceLink:
        if not isinstance(item, AnalysisInputEvidenceLink):
            raise TypeError("item must be an AnalysisInputEvidenceLink")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_analysis_input_evidence_links
                   (link_id, group_id, business_id, offer_id, offer_version,
                    input_key, evidence_id, linked_at, record_json)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (link_id) DO NOTHING
                   RETURNING link_id""",
                (
                    item.link_id, item.scope.group_id, item.scope.business_id,
                    item.offer_id, item.offer_version, item.input_key,
                    item.evidence_id, item.linked_at,
                    dump_analysis_input_evidence_link(item),
                ),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise AnalysisInputEvidenceLinkAlreadyExists(item.link_id)
        return item

    def list_for_offer(
        self, offer_id: str, *, business_id: str, offer_version: int,
        limit: int = 1000,
    ) -> tuple[AnalysisInputEvidenceLink, ...]:
        if not all(isinstance(value, str) and value.strip() for value in (offer_id, business_id)):
            raise ValueError("offer_id and business_id are required")
        if isinstance(offer_version, bool) or not isinstance(offer_version, int) or offer_version < 1:
            raise ValueError("offer_version must be a positive integer")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 2000:
            raise ValueError("limit must be between 1 and 2000")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_analysis_input_evidence_links
                   WHERE offer_id=%s AND business_id=%s AND offer_version=%s
                   ORDER BY input_key, linked_at, link_id LIMIT %s""",
                (offer_id, business_id, offer_version, limit),
            )
            rows = cur.fetchall()
        return tuple(load_analysis_input_evidence_link(row[0]) for row in rows)
