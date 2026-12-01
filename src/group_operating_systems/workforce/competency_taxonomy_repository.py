"""Append-only SQLite persistence for governed D09 competency taxonomies."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from enum import StrEnum
import json
import sqlite3

from ai_group_platform.schema_migrations import (
    SchemaMigration, SchemaMigrationVerificationError, SQLiteSchemaMigrationRunner,
)
from .competency_taxonomy import (
    CompetencyAlias, CompetencyDefinition, CompetencyTaxonomy, TaxonomyStatus,
)


_TAXONOMY_SCHEMA_COMPONENT = "group_operating_systems.d09_competency_taxonomies"
_TAXONOMY_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_d09_competency_taxonomies",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_d09_competency_taxonomies (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                taxonomy_id TEXT NOT NULL,
                version TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE(taxonomy_id, version)
            )
            """,
            """
            CREATE INDEX IF NOT EXISTS idx_d09_taxonomy_latest
            ON group_d09_competency_taxonomies(taxonomy_id, sequence DESC)
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=6
               AND SUM(name='sequence' AND type='INTEGER' AND pk=1)=1
               AND SUM(name='taxonomy_id' AND type='TEXT' AND "notnull"=1)=1
               AND SUM(name='version' AND type='TEXT' AND "notnull"=1)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1)=1
               AND SUM(name='created_at' AND type='TEXT' AND "notnull"=1)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1)=1
            FROM pragma_table_info('group_d09_competency_taxonomies')
            """,
            """
            SELECT COUNT(*)=1
            FROM sqlite_master
            WHERE type='table' AND name='group_d09_competency_taxonomies'
              AND upper(sql) LIKE '%AUTOINCREMENT%'
            """,
            """
            SELECT COUNT(*)=2
               AND (SELECT COUNT(*) FROM pragma_index_info('sqlite_autoindex_group_d09_competency_taxonomies_1'))=2
            FROM pragma_index_info('sqlite_autoindex_group_d09_competency_taxonomies_1')
            WHERE (seqno=0 AND name='taxonomy_id')
               OR (seqno=1 AND name='version')
            """,
            """
            SELECT COUNT(*)=2
               AND (SELECT COUNT(*) FROM pragma_index_xinfo('idx_d09_taxonomy_latest') WHERE "key"=1)=2
            FROM pragma_index_xinfo('idx_d09_taxonomy_latest')
            WHERE "key"=1
              AND ((seqno=0 AND name='taxonomy_id' AND "desc"=0)
                OR (seqno=1 AND name='sequence' AND "desc"=1))
            """,
        ),
        preflight_name="validate_group_d09_competency_taxonomy_v1",
    ),
)


class CompetencyTaxonomyRepositoryError(RuntimeError):
    pass


class CompetencyTaxonomyNotFound(CompetencyTaxonomyRepositoryError):
    pass


class CompetencyTaxonomyNotApproved(CompetencyTaxonomyRepositoryError):
    pass


class CompetencyTaxonomyConflict(CompetencyTaxonomyRepositoryError):
    pass


class SQLiteCompetencyTaxonomyRepository:
    """Immutable taxonomy versions; newest persisted version governs resolution.

    A newer DRAFT/IN_REVIEW/RETIRED version intentionally blocks fallback to an
    older APPROVED version. This prevents silent use of superseded taxonomy.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            runner.verify(
                _TAXONOMY_SCHEMA_COMPONENT,
                _TAXONOMY_SCHEMA_MIGRATIONS,
                preflight=self._preflight_existing_taxonomies,
            )
        else:
            runner.apply(
                _TAXONOMY_SCHEMA_COMPONENT,
                _TAXONOMY_SCHEMA_MIGRATIONS,
                preflight=self._preflight_existing_taxonomies,
            )

    @classmethod
    def _preflight_existing_taxonomies(cls, connection: sqlite3.Connection) -> None:
        """Validate append-only taxonomy snapshots before schema adoption."""
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' "
            "AND name='group_d09_competency_taxonomies'"
        ).fetchone()
        if exists is None:
            return

        rows = connection.execute(
            "SELECT sequence, taxonomy_id, version, status, created_at, record_json "
            "FROM group_d09_competency_taxonomies ORDER BY sequence"
        ).fetchall()
        for row in rows:
            sequence, taxonomy_id, version, status, created_at, raw = row
            if type(sequence) is not int or sequence < 1:
                raise SchemaMigrationVerificationError(
                    "taxonomy sequence must be a positive integer"
                )
            if not isinstance(created_at, str) or not created_at.strip():
                raise SchemaMigrationVerificationError(
                    "taxonomy created_at must be non-empty text"
                )
            try:
                taxonomy = cls._deserialize(raw)
            except Exception as exc:
                raise SchemaMigrationVerificationError(
                    "taxonomy JSON failed nested domain validation"
                ) from exc
            if (
                taxonomy.taxonomy_id != taxonomy_id
                or taxonomy.version != version
                or taxonomy.status.value != status
            ):
                raise SchemaMigrationVerificationError(
                    "taxonomy relational identity differs from its JSON record"
                )

    @staticmethod
    def _serialize(taxonomy: CompetencyTaxonomy) -> str:
        data = asdict(taxonomy)
        data["status"] = taxonomy.status.value
        for definition in data["definitions"]:
            definition["status"] = TaxonomyStatus(definition["status"]).value
            definition["evidence_criteria"] = list(definition["evidence_criteria"])
        for alias in data["aliases"]:
            alias["status"] = TaxonomyStatus(alias["status"]).value
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompetencyTaxonomy:
        data = json.loads(raw)
        definitions = tuple(
            CompetencyDefinition(
                **{
                    **item,
                    "evidence_criteria": tuple(item["evidence_criteria"]),
                    "status": TaxonomyStatus(item["status"]),
                }
            )
            for item in data["definitions"]
        )
        aliases = tuple(
            CompetencyAlias(
                **{**item, "status": TaxonomyStatus(item["status"])}
            )
            for item in data["aliases"]
        )
        return CompetencyTaxonomy(
            taxonomy_id=data["taxonomy_id"],
            version=data["version"],
            owner_department_id=data["owner_department_id"],
            definitions=definitions,
            aliases=aliases,
            status=TaxonomyStatus(data["status"]),
            approved_by=data.get("approved_by"),
            approved_at=data.get("approved_at"),
            approval_evidence_ref=data.get("approval_evidence_ref"),
        )

    def create(self, taxonomy: CompetencyTaxonomy) -> CompetencyTaxonomy:
        if not isinstance(taxonomy, CompetencyTaxonomy):
            raise TypeError("taxonomy must be a CompetencyTaxonomy")
        created_at = datetime.now(timezone.utc).isoformat()
        try:
            self.connection.execute(
                """INSERT INTO group_d09_competency_taxonomies
                   (taxonomy_id, version, status, created_at, record_json)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    taxonomy.taxonomy_id, taxonomy.version, taxonomy.status.value,
                    created_at, self._serialize(taxonomy),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise CompetencyTaxonomyConflict(
                f"Taxonomy version already exists: {taxonomy.taxonomy_id}@{taxonomy.version}"
            ) from exc
        return taxonomy

    def get(self, taxonomy_id: str, version: str) -> CompetencyTaxonomy:
        row = self.connection.execute(
            """SELECT record_json FROM group_d09_competency_taxonomies
               WHERE taxonomy_id = ? AND version = ?""",
            (taxonomy_id, version),
        ).fetchone()
        if row is None:
            raise CompetencyTaxonomyNotFound(f"{taxonomy_id}@{version}")
        return self._deserialize(row[0])

    def get_latest(self, taxonomy_id: str) -> CompetencyTaxonomy:
        row = self.connection.execute(
            """SELECT record_json FROM group_d09_competency_taxonomies
               WHERE taxonomy_id = ? ORDER BY sequence DESC LIMIT 1""",
            (taxonomy_id,),
        ).fetchone()
        if row is None:
            raise CompetencyTaxonomyNotFound(taxonomy_id)
        return self._deserialize(row[0])

    def get_latest_approved(self, taxonomy_id: str) -> CompetencyTaxonomy:
        latest = self.get_latest(taxonomy_id)
        if latest.status != TaxonomyStatus.APPROVED:
            raise CompetencyTaxonomyNotApproved(
                f"Latest taxonomy version {taxonomy_id}@{latest.version} is {latest.status.value}"
            )
        return latest
