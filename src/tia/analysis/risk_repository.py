"""Business-scoped SQLite persistence for manual TIA risk reviews."""

from __future__ import annotations

import sqlite3


from .risk import RiskReview
from .risk_codec import dump_risk_review, load_risk_review
from .risk_repository_port import RiskReviewRepository, RiskReviewRepositoryError, RiskReviewAlreadyExists


class SQLiteRiskReviewRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_offer_risk_reviews (
                review_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                offer_id TEXT NOT NULL,
                reviewed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _dump(item: RiskReview) -> str:
        return dump_risk_review(item)

    @staticmethod
    def _load(raw: str) -> RiskReview:
        return load_risk_review(raw)

    def add(self, item: RiskReview) -> RiskReview:
        if not isinstance(item, RiskReview):
            raise TypeError("item must be a RiskReview")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_offer_risk_reviews
                    (review_id, group_id, business_id, offer_id, reviewed_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    item.review_id, item.scope.group_id, item.scope.business_id,
                    item.offer_id, item.reviewed_at, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise RiskReviewAlreadyExists(item.review_id) from exc
        return item

    def list_for_offer(
        self, offer_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[RiskReview, ...]:
        if not isinstance(offer_id, str) or not offer_id.strip():
            raise ValueError("offer_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_offer_risk_reviews
             WHERE offer_id = ? AND business_id = ?
             ORDER BY reviewed_at DESC, review_id
             LIMIT ?
            """,
            (offer_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
