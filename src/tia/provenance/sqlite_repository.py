"""SQLite reference adapter for immutable Offer fact/evidence mappings."""
from __future__ import annotations

import sqlite3

from .codec import (
    dump_offer_fact_evidence_link, load_offer_fact_evidence_link,
    dump_analysis_input_evidence_link, load_analysis_input_evidence_link,
)
from .models import AnalysisInputEvidenceLink, OfferFactEvidenceLink
from .repository import (
    OfferFactEvidenceLinkAlreadyExists, OfferFactEvidenceLinkNotFound,
    AnalysisInputEvidenceLinkAlreadyExists,
)


class SQLiteOfferFactEvidenceLinkRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS tia_offer_fact_evidence_links (
                link_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                offer_id TEXT NOT NULL,
                offer_version INTEGER NOT NULL,
                fact_key TEXT NOT NULL,
                fact_subkey TEXT,
                linked_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS ix_tia_offer_fact_evidence_links_offer
            ON tia_offer_fact_evidence_links
                (business_id, offer_id, offer_version, linked_at, link_id)
        """)

    @property
    def connection(self):
        return self._connection

    def add(self, item: OfferFactEvidenceLink) -> OfferFactEvidenceLink:
        if not isinstance(item, OfferFactEvidenceLink):
            raise TypeError("item must be an OfferFactEvidenceLink")
        try:
            self._connection.execute(
                """INSERT INTO tia_offer_fact_evidence_links
                   (link_id, group_id, business_id, offer_id, offer_version,
                    fact_key, fact_subkey, linked_at, record_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    item.link_id, item.scope.group_id, item.scope.business_id,
                    item.offer_id, item.offer_version, item.fact_key.value,
                    item.fact_subkey, item.linked_at, dump_offer_fact_evidence_link(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise OfferFactEvidenceLinkAlreadyExists(item.link_id) from exc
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
        rows = self._connection.execute(
            """SELECT record_json FROM tia_offer_fact_evidence_links
               WHERE offer_id=? AND business_id=? AND offer_version=?
               ORDER BY linked_at, link_id LIMIT ?""",
            (offer_id, business_id, offer_version, limit),
        ).fetchall()
        return tuple(load_offer_fact_evidence_link(row[0]) for row in rows)


class SQLiteAnalysisInputEvidenceLinkRepository:
    """SQLite reference adapter for immutable calculation-input evidence mappings."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS tia_analysis_input_evidence_links (
                link_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                offer_id TEXT NOT NULL,
                offer_version INTEGER NOT NULL,
                input_key TEXT NOT NULL,
                evidence_id TEXT NOT NULL,
                linked_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS ix_tia_analysis_input_evidence_links_offer
            ON tia_analysis_input_evidence_links
                (business_id, offer_id, offer_version, input_key, linked_at, link_id)
        """)
        self._connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS ux_tia_analysis_input_evidence_links_source
            ON tia_analysis_input_evidence_links
                (business_id, offer_id, offer_version, input_key, evidence_id)
        """)

    @property
    def connection(self):
        return self._connection

    def add(self, item: AnalysisInputEvidenceLink) -> AnalysisInputEvidenceLink:
        if not isinstance(item, AnalysisInputEvidenceLink):
            raise TypeError("item must be an AnalysisInputEvidenceLink")
        try:
            self._connection.execute(
                """INSERT INTO tia_analysis_input_evidence_links
                   (link_id, group_id, business_id, offer_id, offer_version,
                    input_key, evidence_id, linked_at, record_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    item.link_id, item.scope.group_id, item.scope.business_id,
                    item.offer_id, item.offer_version, item.input_key,
                    item.evidence_id, item.linked_at,
                    dump_analysis_input_evidence_link(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise AnalysisInputEvidenceLinkAlreadyExists(item.link_id) from exc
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
        rows = self._connection.execute(
            """SELECT record_json FROM tia_analysis_input_evidence_links
               WHERE offer_id=? AND business_id=? AND offer_version=?
               ORDER BY input_key, linked_at, link_id LIMIT ?""",
            (offer_id, business_id, offer_version, limit),
        ).fetchall()
        return tuple(load_analysis_input_evidence_link(row[0]) for row in rows)
