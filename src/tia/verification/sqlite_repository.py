"""Business-scoped SQLite reference repository for verification checks."""

from __future__ import annotations

import json
import sqlite3

from group_foundation.models import Scope

from .models import VerificationCheck, VerificationOutcome


class SQLiteVerificationRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_verification_checks (
                check_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                counterparty_id TEXT NOT NULL,
                criterion_key TEXT NOT NULL,
                reviewed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _dump(item: VerificationCheck) -> str:
        return json.dumps({
            "check_id": item.check_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "counterparty_id": item.counterparty_id,
            "criterion_key": item.criterion_key,
            "outcome": item.outcome.value,
            "evidence_ids": list(item.evidence_ids),
            "rationale": item.rationale,
            "reviewed_by": item.reviewed_by,
            "reviewed_at": item.reviewed_at,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> VerificationCheck:
        data = json.loads(raw)
        scope = data["scope"]
        return VerificationCheck(
            check_id=data["check_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            counterparty_id=data["counterparty_id"],
            criterion_key=data["criterion_key"],
            outcome=VerificationOutcome(data["outcome"]),
            evidence_ids=tuple(data["evidence_ids"]),
            rationale=data["rationale"],
            reviewed_by=data["reviewed_by"],
            reviewed_at=data["reviewed_at"],
        )

    def add(self, item: VerificationCheck) -> VerificationCheck:
        if not isinstance(item, VerificationCheck):
            raise TypeError("item must be a VerificationCheck")
        self._connection.execute(
            """
            INSERT INTO tia_verification_checks
                (check_id, group_id, business_id, counterparty_id,
                 criterion_key, reviewed_at, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.check_id, item.scope.group_id, item.scope.business_id,
                item.counterparty_id, item.criterion_key, item.reviewed_at,
                self._dump(item),
            ),
        )
        return item

    def list_for_counterparty(
        self, counterparty_id: str, *, business_id: str, limit: int = 200,
    ) -> tuple[VerificationCheck, ...]:
        if not isinstance(counterparty_id, str) or not counterparty_id.strip():
            raise ValueError("counterparty_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_verification_checks
             WHERE counterparty_id = ? AND business_id = ?
             ORDER BY reviewed_at DESC, check_id
             LIMIT ?
            """,
            (counterparty_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
