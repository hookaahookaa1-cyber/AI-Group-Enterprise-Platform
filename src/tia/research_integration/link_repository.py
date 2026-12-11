"""TIA-owned exact-scope, immutable request-version ↔ D03 project-version links."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from group_foundation.models import Scope


class ResearchProjectLinkConflict(RuntimeError):
    """An immutable request/project version is already bound differently."""


@dataclass(frozen=True, slots=True)
class ResearchProjectLink:
    link_id: str
    request_id: str
    request_version: int
    project_id: str
    project_version: int
    scope: Scope
    created_by: str
    created_at: str

    def __post_init__(self) -> None:
        for name in ("link_id", "request_id", "project_id", "created_by", "created_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not self.scope.group_id or not self.scope.company_id or not self.scope.business_id:
            raise ValueError("Group, Company and Business scope are all required")
        for name in ("request_version", "project_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")


class SQLiteResearchProjectLinkRepository:
    """Persists references only; D03 remains the project/evidence system of record."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_d03_research_project_links (
                link_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                request_version INTEGER NOT NULL,
                project_id TEXT NOT NULL,
                project_version INTEGER NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(group_id, company_id, business_id, request_id, request_version),
                UNIQUE(group_id, company_id, business_id, project_id, project_version)
            )
            """
        )
        self._connection.commit()

    @staticmethod
    def _from_row(row) -> ResearchProjectLink:
        return ResearchProjectLink(
            link_id=row[0], request_id=row[1], request_version=row[2],
            project_id=row[3], project_version=row[4],
            scope=Scope(row[5], company_id=row[6], business_id=row[7]),
            created_by=row[8], created_at=row[9],
        )

    def create(self, link: ResearchProjectLink) -> tuple[ResearchProjectLink, bool]:
        if not isinstance(link, ResearchProjectLink):
            raise TypeError("ResearchProjectLink is required")
        values = (
            link.link_id, link.request_id, link.request_version, link.project_id,
            link.project_version, link.scope.group_id, link.scope.company_id,
            link.scope.business_id, link.created_by, link.created_at,
        )
        cursor = self._connection.execute(
            """
            INSERT OR IGNORE INTO tia_d03_research_project_links
            (link_id, request_id, request_version, project_id, project_version,
             group_id, company_id, business_id, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            values,
        )
        if cursor.rowcount == 1:
            self._connection.commit()
            return link, True

        existing = self.get_for_request(
            request_id=link.request_id, request_version=link.request_version,
            scope=link.scope,
        )
        if existing == link:
            return existing, False

        project_binding = self.get_for_project(
            project_id=link.project_id, project_version=link.project_version,
            scope=link.scope,
        )
        if project_binding is not None:
            raise ResearchProjectLinkConflict(
                "D03 project version is already bound to another TIA request version"
            )
        raise ResearchProjectLinkConflict(
            "TIA request version is already bound to a different D03 project version"
        )

    def get_for_request(
        self, *, request_id: str, request_version: int, scope: Scope,
    ) -> ResearchProjectLink | None:
        row = self._connection.execute(
            """
            SELECT link_id, request_id, request_version, project_id, project_version,
                   group_id, company_id, business_id, created_by, created_at
              FROM tia_d03_research_project_links
             WHERE group_id=? AND company_id=? AND business_id=?
               AND request_id=? AND request_version=?
            """,
            (scope.group_id, scope.company_id, scope.business_id, request_id, request_version),
        ).fetchone()
        return self._from_row(row) if row else None

    def get_for_project(
        self, *, project_id: str, project_version: int, scope: Scope,
    ) -> ResearchProjectLink | None:
        row = self._connection.execute(
            """
            SELECT link_id, request_id, request_version, project_id, project_version,
                   group_id, company_id, business_id, created_by, created_at
              FROM tia_d03_research_project_links
             WHERE group_id=? AND company_id=? AND business_id=?
               AND project_id=? AND project_version=?
            """,
            (scope.group_id, scope.company_id, scope.business_id, project_id, project_version),
        ).fetchone()
        return self._from_row(row) if row else None
