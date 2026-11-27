"""Business-scoped SQLite persistence for manual TIA risk reviews."""

from __future__ import annotations

import json
import sqlite3

from group_foundation.models import Scope

from .risk import RiskDisposition, RiskFlag, RiskReview, RiskSeverity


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

    @staticmethod
    def _dump(item: RiskReview) -> str:
        return json.dumps({
            "review_id": item.review_id,
            "offer_id": item.offer_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "reviewer_id": item.reviewer_id,
            "reviewed_at": item.reviewed_at,
            "disposition": item.disposition.value,
            "rationale": item.rationale,
            "flags": [
                {
                    "risk_key": flag.risk_key,
                    "severity": flag.severity.value,
                    "rationale": flag.rationale,
                    "evidence_ids": list(flag.evidence_ids),
                    "mitigation": flag.mitigation,
                }
                for flag in item.flags
            ],
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> RiskReview:
        data = json.loads(raw)
        scope = data["scope"]
        return RiskReview(
            review_id=data["review_id"],
            offer_id=data["offer_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            reviewer_id=data["reviewer_id"],
            reviewed_at=data["reviewed_at"],
            disposition=RiskDisposition(data["disposition"]),
            rationale=data["rationale"],
            flags=tuple(
                RiskFlag(
                    risk_key=flag["risk_key"],
                    severity=RiskSeverity(flag["severity"]),
                    rationale=flag["rationale"],
                    evidence_ids=tuple(flag["evidence_ids"]),
                    mitigation=flag.get("mitigation", ""),
                )
                for flag in data["flags"]
            ),
        )

    def add(self, item: RiskReview) -> RiskReview:
        if not isinstance(item, RiskReview):
            raise TypeError("item must be a RiskReview")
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
