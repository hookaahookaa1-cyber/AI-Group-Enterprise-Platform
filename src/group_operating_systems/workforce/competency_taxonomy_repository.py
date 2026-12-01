"""Append-only SQLite persistence for governed D09 competency taxonomies."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from enum import StrEnum
import json
import sqlite3

from .competency_taxonomy import (
    CompetencyAlias, CompetencyDefinition, CompetencyTaxonomy, TaxonomyStatus,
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
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_d09_competency_taxonomies (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                taxonomy_id TEXT NOT NULL,
                version TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE(taxonomy_id, version)
            )"""
        )
        connection.execute(
            """CREATE INDEX IF NOT EXISTS idx_d09_taxonomy_latest
               ON group_d09_competency_taxonomies(taxonomy_id, sequence DESC)"""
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
