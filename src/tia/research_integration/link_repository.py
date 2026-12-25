"""SQLite reference adapter for TIA-owned immutable D03 project-version links."""
from __future__ import annotations
import sqlite3
from group_foundation.models import Scope
from .link_models import ResearchProjectLink
from .link_codec import link_values, link_from_row
from .link_repository_port import (
    ResearchProjectLinkRepository, ResearchProjectLinkRepositoryError,
    ResearchProjectLinkConflict,
)

_SELECT = """SELECT link_id, request_id, request_version, project_id, project_version,
                    group_id, company_id, business_id, created_by, created_at
               FROM tia_d03_research_project_links"""

class SQLiteResearchProjectLinkRepository:
    """Persists TIA link references only; D03 remains the project/evidence system of record.

    The adapter never commits, rolls back or closes the caller-owned connection.
    """
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """CREATE TABLE IF NOT EXISTS tia_d03_research_project_links (
                link_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                request_version INTEGER NOT NULL CHECK (request_version >= 1),
                project_id TEXT NOT NULL,
                project_version INTEGER NOT NULL CHECK (project_version >= 1),
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(group_id, company_id, business_id, request_id, request_version),
                UNIQUE(group_id, company_id, business_id, project_id, project_version)
            )"""
        )

    @property
    def connection(self):
        return self._connection

    def create(self, link: ResearchProjectLink) -> tuple[ResearchProjectLink, bool]:
        if not isinstance(link, ResearchProjectLink):
            raise TypeError("ResearchProjectLink is required")
        cursor = self._connection.execute(
            """INSERT OR IGNORE INTO tia_d03_research_project_links
               (link_id, request_id, request_version, project_id, project_version,
                group_id, company_id, business_id, created_by, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            link_values(link),
        )
        if cursor.rowcount == 1:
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

    def list_for_request(
        self, *, request_id: str, scope: Scope,
    ) -> tuple[ResearchProjectLink, ...]:
        rows = self._connection.execute(
            _SELECT + """ WHERE group_id=? AND company_id=? AND business_id=?
                           AND request_id=? ORDER BY request_version DESC, created_at DESC, link_id""",
            (scope.group_id, scope.company_id, scope.business_id, request_id),
        ).fetchall()
        return tuple(link_from_row(row) for row in rows)

    def get_for_request(
        self, *, request_id: str, request_version: int, scope: Scope,
    ) -> ResearchProjectLink | None:
        row = self._connection.execute(
            _SELECT + """ WHERE group_id=? AND company_id=? AND business_id=?
                           AND request_id=? AND request_version=?""",
            (scope.group_id, scope.company_id, scope.business_id, request_id, request_version),
        ).fetchone()
        return link_from_row(row) if row else None

    def get_for_project(
        self, *, project_id: str, project_version: int, scope: Scope,
    ) -> ResearchProjectLink | None:
        row = self._connection.execute(
            _SELECT + """ WHERE group_id=? AND company_id=? AND business_id=?
                           AND project_id=? AND project_version=?""",
            (scope.group_id, scope.company_id, scope.business_id, project_id, project_version),
        ).fetchone()
        return link_from_row(row) if row else None
