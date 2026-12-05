"""Local SQLite reference repository for TIA discovery candidates."""

from __future__ import annotations

import json
import sqlite3

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import Scope
from tia.companies.models import CounterpartyRole

from .models import DiscoveryCandidate, DiscoveryCandidateStatus, normalize_country_identity


class DiscoveryRepositoryError(RuntimeError):
    pass


class DiscoveryCandidateDuplicate(DiscoveryRepositoryError):
    pass


class DiscoveryCandidateNotFound(DiscoveryRepositoryError):
    pass


_NORMALIZE_COUNTRY_FUNCTION = "tia_normalize_country_identity_v1"
_MIGRATION_COMPONENT = "tia.discovery_candidates"


def _discovery_migrations() -> tuple[SchemaMigration, ...]:
    """Return the immutable, checksummed Discovery schema history."""
    return (
        SchemaMigration(
            version=1,
            name="create_discovery_candidates",
            statements=(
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
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*) = 7
                  FROM pragma_table_info('tia_discovery_candidates')
                 WHERE name IN (
                    'candidate_id', 'group_id', 'business_id', 'request_id',
                    'normalized_name', 'country', 'record_json'
                 )
                """,
            ),
        ),
        SchemaMigration(
            version=2,
            name="normalize_discovery_country_identity",
            conditional_statements=(
                (
                    """
                    SELECT COUNT(*) = 0
                      FROM pragma_table_info('tia_discovery_candidates')
                     WHERE name = 'normalized_country'
                    """,
                    "ALTER TABLE tia_discovery_candidates ADD COLUMN normalized_country TEXT",
                ),
            ),
            statements=(
                f"""
                UPDATE tia_discovery_candidates
                   SET normalized_country = {_NORMALIZE_COUNTRY_FUNCTION}(country)
                 WHERE normalized_country IS NULL
                """,
                """
                CREATE UNIQUE INDEX IF NOT EXISTS ux_tia_discovery_candidate_identity
                    ON tia_discovery_candidates
                       (business_id, request_id, normalized_name, normalized_country)
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*) = 1
                  FROM pragma_table_info('tia_discovery_candidates')
                 WHERE name = 'normalized_country'
                """,
                """
                SELECT COUNT(*) = 1
                  FROM pragma_index_list('tia_discovery_candidates')
                 WHERE name = 'ux_tia_discovery_candidate_identity'
                   AND "unique" = 1
                """,
                """
                SELECT COUNT(*) = 4
                   AND SUM(CASE WHEN seqno = 0 AND name = 'business_id' THEN 1 ELSE 0 END) = 1
                   AND SUM(CASE WHEN seqno = 1 AND name = 'request_id' THEN 1 ELSE 0 END) = 1
                   AND SUM(CASE WHEN seqno = 2 AND name = 'normalized_name' THEN 1 ELSE 0 END) = 1
                   AND SUM(CASE WHEN seqno = 3 AND name = 'normalized_country' THEN 1 ELSE 0 END) = 1
                  FROM pragma_index_info('ux_tia_discovery_candidate_identity')
                """,
                f"""
                SELECT COUNT(*) = 0
                  FROM tia_discovery_candidates
                 WHERE normalized_country IS NULL
                    OR normalized_country <> {_NORMALIZE_COUNTRY_FUNCTION}(country)
                """,
            ),
            preflight_name="tia_discovery_country_normalization_v1",
        ),
    )


def _discovery_migration_preflight(connection: sqlite3.Connection) -> None:
    """Read-only collision check before any Discovery schema/data mutation."""
    probe = connection.execute(
        f"SELECT {_NORMALIZE_COUNTRY_FUNCTION}(?)",
        ("  ＰＥＲＵ  ",),
    ).fetchone()
    if probe != ("peru",):
        raise DiscoveryRepositoryError("Discovery country normalization function is unavailable or incompatible")

    table = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='tia_discovery_candidates'"
    ).fetchone()
    if table is None:
        return

    try:
        collision = connection.execute(
            f"""
            SELECT 1
              FROM tia_discovery_candidates
             GROUP BY business_id, request_id, normalized_name,
                      {_NORMALIZE_COUNTRY_FUNCTION}(country)
            HAVING COUNT(*) > 1
             LIMIT 1
            """
        ).fetchone()
    except (sqlite3.Error, ValueError) as exc:
        raise DiscoveryRepositoryError(
            "Existing Discovery candidates contain invalid country identity data"
        ) from exc
    if collision is not None:
        raise DiscoveryRepositoryError(
            "Existing Discovery candidates collide after country case/space normalization; "
            "review the records before applying this migration"
        )


class SQLiteDiscoveryRepository:
    """Persists candidates; exact business/request identity prevents retry duplicates."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        # SQLite executes this pure, versioned Python function inside the
        # runner-owned transaction. The UDF receives values, never the
        # connection, so it cannot commit, roll back, or issue SQL.
        self._connection.create_function(
            _NORMALIZE_COUNTRY_FUNCTION,
            1,
            normalize_country_identity,
            deterministic=True,
        )
        runner = SQLiteSchemaMigrationRunner(self._connection)
        runner.apply(
            _MIGRATION_COMPONENT,
            _discovery_migrations(),
            preflight=_discovery_migration_preflight,
        )

    @staticmethod
    def _dump(item: DiscoveryCandidate) -> str:
        return json.dumps({
            "candidate_id": item.candidate_id,
            "request_id": item.request_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "legal_name": item.legal_name,
            "normalized_name": item.normalized_name,
            "country": item.country,
            "roles": [role.value for role in item.roles],
            "source_url": item.source_url,
            "source_name": item.source_name,
            "discovered_at": item.discovered_at,
            "website_url": item.website_url,
            "status": item.status.value,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> DiscoveryCandidate:
        data = json.loads(raw)
        scope = data["scope"]
        return DiscoveryCandidate(
            candidate_id=data["candidate_id"],
            request_id=data["request_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            legal_name=data["legal_name"],
            normalized_name=data["normalized_name"],
            country=data["country"],
            roles=tuple(CounterpartyRole(item) for item in data["roles"]),
            source_url=data["source_url"],
            source_name=data["source_name"],
            discovered_at=data["discovered_at"],
            website_url=data.get("website_url"),
            status=DiscoveryCandidateStatus(data["status"]),
        )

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
