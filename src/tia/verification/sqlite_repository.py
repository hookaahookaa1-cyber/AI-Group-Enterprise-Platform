"""Business-scoped SQLite reference repository for verification checks."""

from __future__ import annotations

import sqlite3


from .models import VerificationCheck
from .codec import dump_verification_check, load_verification_check
from .repository import VerificationRepository, VerificationRepositoryError, VerificationAlreadyExists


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

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _dump(item: VerificationCheck) -> str:
        return dump_verification_check(item)

    @staticmethod
    def _load(raw: str) -> VerificationCheck:
        return load_verification_check(raw)

    def add(self, item: VerificationCheck) -> VerificationCheck:
        if not isinstance(item, VerificationCheck):
            raise TypeError("item must be a VerificationCheck")
        try:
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
        except sqlite3.IntegrityError as exc:
            raise VerificationAlreadyExists(item.check_id) from exc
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
