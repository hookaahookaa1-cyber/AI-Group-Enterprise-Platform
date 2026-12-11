"""Local SQLite reference repository for TIA discovery candidates."""

from __future__ import annotations

import sqlite3
from dataclasses import replace


from .models import DiscoveryCandidate, DiscoveryCandidateStatus, normalize_country_identity
from .codec import dump_discovery_candidate, load_discovery_candidate
from .repository import (
    DiscoveryCandidateDuplicate, DiscoveryCandidateNotFound, DiscoveryRepositoryError,
)


class SQLiteDiscoveryRepository:
    """Persists candidates; exact business/request identity prevents retry duplicates."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_discovery_candidates (
                candidate_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, normalized_name, country)
            )
            """
        )

        # Additive migration for databases created before conservative country
        # normalization. Preserve the original country text in record_json/country.
        columns = {
            row[1] for row in self._connection.execute(
                "PRAGMA table_info(tia_discovery_candidates)"
            ).fetchall()
        }
        if "normalized_country" not in columns:
            self._connection.execute(
                "ALTER TABLE tia_discovery_candidates ADD COLUMN normalized_country TEXT"
            )
        legacy_rows = self._connection.execute(
            "SELECT candidate_id, country FROM tia_discovery_candidates "
            "WHERE normalized_country IS NULL"
        ).fetchall()
        for candidate_id, country in legacy_rows:
            self._connection.execute(
                "UPDATE tia_discovery_candidates SET normalized_country=? WHERE candidate_id=?",
                (normalize_country_identity(country), candidate_id),
            )
        try:
            self._connection.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS ux_tia_discovery_candidate_identity
                ON tia_discovery_candidates
                    (business_id, request_id, normalized_name, normalized_country)
                """
            )
        except sqlite3.IntegrityError as exc:
            raise DiscoveryRepositoryError(
                "Existing Discovery candidates collide after country case/space normalization; "
                "review the records before applying this migration"
            ) from exc

    @property
    def connection(self):
        """Expose exact connection identity for transaction composition checks."""
        return self._connection

    @staticmethod
    def _dump(item: DiscoveryCandidate) -> str:
        return dump_discovery_candidate(item)

    @staticmethod
    def _load(raw: str) -> DiscoveryCandidate:
        return load_discovery_candidate(raw)

    def add(self, item: DiscoveryCandidate) -> bool:
        if not isinstance(item, DiscoveryCandidate):
            raise TypeError("item must be a DiscoveryCandidate")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_discovery_candidates
                    (candidate_id, group_id, business_id, request_id,
                     normalized_name, country, normalized_country, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.candidate_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.normalized_name, item.country,
                    normalize_country_identity(item.country), self._dump(item),
                ),
            )
            return True
        except sqlite3.IntegrityError as exc:
            existing = self._connection.execute(
                """
                SELECT 1 FROM tia_discovery_candidates
                 WHERE business_id = ? AND request_id = ?
                   AND normalized_name = ? AND normalized_country = ?
                """,
                (
                    item.scope.business_id, item.request_id, item.normalized_name,
                    normalize_country_identity(item.country),
                ),
            ).fetchone()
            if existing is not None:
                return False
            raise DiscoveryRepositoryError("Candidate identifier already exists") from exc

    def get_for_request(
        self, candidate_id: str, *, request_id: str, business_id: str,
    ) -> DiscoveryCandidate:
        row = self._connection.execute(
            """
            SELECT record_json FROM tia_discovery_candidates
             WHERE candidate_id = ? AND request_id = ? AND business_id = ?
            """,
            (candidate_id, request_id, business_id),
        ).fetchone()
        if row is None:
            raise DiscoveryCandidateNotFound(candidate_id)
        return self._load(row[0])

    def set_status(
        self, candidate: DiscoveryCandidate, *,
        expected_status: DiscoveryCandidateStatus,
        target_status: DiscoveryCandidateStatus,
    ) -> DiscoveryCandidate:
        if not isinstance(candidate, DiscoveryCandidate):
            raise TypeError("candidate must be a DiscoveryCandidate")
        if not isinstance(expected_status, DiscoveryCandidateStatus) or not isinstance(target_status, DiscoveryCandidateStatus):
            raise TypeError("candidate statuses must be DiscoveryCandidateStatus values")
        if candidate.status != expected_status:
            raise DiscoveryRepositoryError("Candidate status does not match the expected status")
        updated = replace(candidate, status=target_status)
        cursor = self._connection.execute(
            """
            UPDATE tia_discovery_candidates SET record_json = ?
             WHERE candidate_id = ? AND request_id = ? AND business_id = ?
               AND json_extract(record_json, '$.status') = ?
            """,
            (
                self._dump(updated), candidate.candidate_id,
                candidate.request_id, candidate.scope.business_id,
                expected_status.value,
            ),
        )
        if cursor.rowcount != 1:
            raise DiscoveryRepositoryError("Candidate status changed concurrently")
        return updated

    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 200) -> tuple[DiscoveryCandidate, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_discovery_candidates
             WHERE request_id = ? AND business_id = ?
             ORDER BY normalized_name, normalized_country, candidate_id
             LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
