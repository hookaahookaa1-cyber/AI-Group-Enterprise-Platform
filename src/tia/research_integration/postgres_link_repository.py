"""Caller-managed PostgreSQL adapter for immutable TIA ↔ D03 project-version links."""
from __future__ import annotations
from typing import Any
from ai_group_platform.schema_migrations import SchemaMigration
from group_foundation.models import Scope
from .link_models import ResearchProjectLink
from .link_codec import link_values, link_from_row
from .link_repository_port import ResearchProjectLinkConflict

TIA_D03_LINK_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_d03_research_project_links",
        statements=(
            """CREATE TABLE tia_d03_research_project_links (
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
                UNIQUE (group_id, company_id, business_id, request_id, request_version),
                UNIQUE (group_id, company_id, business_id, project_id, project_version)
            )""",
            """CREATE INDEX ix_tia_d03_link_request_lookup
                ON tia_d03_research_project_links (group_id, company_id, business_id, request_id, request_version)""",
            """CREATE INDEX ix_tia_d03_link_project_lookup
                ON tia_d03_research_project_links (group_id, company_id, business_id, project_id, project_version)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 10 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='tia_d03_research_project_links'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='ix_tia_d03_link_request_lookup'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='ix_tia_d03_link_project_lookup'""",
        ),
    ),
)

_SELECT = """SELECT link_id, request_id, request_version, project_id, project_version,
                    group_id, company_id, business_id, created_by, created_at
               FROM tia_d03_research_project_links"""

class PostgreSQLResearchProjectLinkRepository:
    """Stores only TIA-owned immutable D03 version references, never D03 masters."""
    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def create(self, link: ResearchProjectLink) -> tuple[ResearchProjectLink, bool]:
        if not isinstance(link, ResearchProjectLink):
            raise TypeError("ResearchProjectLink is required")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_d03_research_project_links
                   (link_id, request_id, request_version, project_id, project_version,
                    group_id, company_id, business_id, created_by, created_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING RETURNING link_id""",
                link_values(link),
            )
            inserted = cur.fetchone()
        if inserted is not None:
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

    def list_for_request(self, *, request_id: str, scope: Scope) -> tuple[ResearchProjectLink, ...]:
        with self._connection.cursor() as cur:
            cur.execute(_SELECT + """ WHERE group_id=%s AND company_id=%s AND business_id=%s
                AND request_id=%s ORDER BY request_version DESC, created_at DESC, link_id""",
                (scope.group_id, scope.company_id, scope.business_id, request_id))
            rows = cur.fetchall()
        return tuple(link_from_row(row) for row in rows)

    def get_for_request(self, *, request_id: str, request_version: int, scope: Scope) -> ResearchProjectLink | None:
        with self._connection.cursor() as cur:
            cur.execute(_SELECT + """ WHERE group_id=%s AND company_id=%s AND business_id=%s
                AND request_id=%s AND request_version=%s""",
                (scope.group_id, scope.company_id, scope.business_id, request_id, request_version))
            row = cur.fetchone()
        return link_from_row(row) if row else None

    def get_for_project(self, *, project_id: str, project_version: int, scope: Scope) -> ResearchProjectLink | None:
        with self._connection.cursor() as cur:
            cur.execute(_SELECT + """ WHERE group_id=%s AND company_id=%s AND business_id=%s
                AND project_id=%s AND project_version=%s""",
                (scope.group_id, scope.company_id, scope.business_id, project_id, project_version))
            row = cur.fetchone()
        return link_from_row(row) if row else None
