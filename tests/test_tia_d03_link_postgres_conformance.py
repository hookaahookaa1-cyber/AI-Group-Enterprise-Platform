"""Shared SQLite/PostgreSQL conformance for immutable TIA ↔ D03 version links."""
import os
import sqlite3
import unittest
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.research_integration import (
    ResearchProjectLink, ResearchProjectLinkConflict, ResearchProjectLinkRepository,
    SQLiteResearchProjectLinkRepository, PostgreSQLResearchProjectLinkRepository,
    TIA_D03_LINK_POSTGRES_MIGRATIONS,
)


def link(link_id="LINK-001", *, request_id="REQ-001", request_version=1,
         project_id="D03-PROJ-001", project_version=1, business_id="BUS-A"):
    return ResearchProjectLink(
        link_id=link_id, request_id=request_id, request_version=request_version,
        project_id=project_id, project_version=project_version,
        scope=Scope("GRP-001", "COMP-001", business_id),
        created_by="EMP-001", created_at="2026-12-11T10:00:00Z",
    )


class D03LinkConformanceMixin:
    def test_port_round_trip_and_exact_retry_are_idempotent(self):
        item = link()
        created, was_created = self.repository.create(item)
        repeated, was_created_again = self.repository.create(item)
        self.assertIsInstance(self.repository, ResearchProjectLinkRepository)
        self.assertTrue(was_created)
        self.assertFalse(was_created_again)
        self.assertEqual(created, item)
        self.assertEqual(repeated, item)
        self.assertEqual(
            self.repository.get_for_request(request_id="REQ-001", request_version=1, scope=item.scope),
            item,
        )
        self.assertEqual(
            self.repository.get_for_project(project_id="D03-PROJ-001", project_version=1, scope=item.scope),
            item,
        )

    def test_request_version_cannot_be_rebound_to_another_project_version(self):
        self.repository.create(link())
        with self.assertRaises(ResearchProjectLinkConflict):
            self.repository.create(link("LINK-002", project_id="D03-PROJ-002"))

    def test_project_version_cannot_be_reused_for_another_request_version(self):
        self.repository.create(link())
        with self.assertRaises(ResearchProjectLinkConflict):
            self.repository.create(link("LINK-002", request_id="REQ-002"))

    def test_new_request_version_requires_a_new_explicit_project_version_link(self):
        first = link()
        second = link("LINK-002", request_version=2, project_version=2)
        self.repository.create(first)
        self.repository.create(second)
        self.assertEqual(
            self.repository.get_for_request(request_id="REQ-001", request_version=1, scope=first.scope),
            first,
        )
        self.assertEqual(
            self.repository.get_for_request(request_id="REQ-001", request_version=2, scope=first.scope),
            second,
        )

    def test_request_history_is_ordered_newest_version_first(self):
        first = link("LINK-V1", request_version=1, project_version=1)
        second = link("LINK-V2", request_version=2, project_version=2)
        self.repository.create(first)
        self.repository.create(second)
        self.assertEqual(
            self.repository.list_for_request(request_id="REQ-001", scope=first.scope),
            (second, first),
        )
        self.assertEqual(
            self.repository.list_for_request(
                request_id="REQ-001",
                scope=Scope("GRP-001", "COMP-001", "BUS-OTHER"),
            ),
            (),
        )

    def test_exact_group_company_business_scope_isolation(self):
        item = link()
        self.repository.create(item)
        other_scope = Scope("GRP-001", "COMP-OTHER", "BUS-OTHER")
        self.assertIsNone(self.repository.get_for_request(
            request_id="REQ-001", request_version=1, scope=other_scope,
        ))
        self.assertIsNone(self.repository.get_for_project(
            project_id="D03-PROJ-001", project_version=1, scope=other_scope,
        ))

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = link("LINK-ROLLBACK", request_id="REQ-ROLLBACK")
        self.repository.create(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        self.assertIsNone(self.repository.get_for_request(
            request_id=item.request_id, request_version=item.request_version, scope=item.scope,
        ))

    def test_repository_has_no_rebind_or_update_operation(self):
        self.assertFalse(hasattr(self.repository, "update"))
        self.assertFalse(hasattr(self.repository, "rebind"))


class SQLiteD03LinkConformanceTests(D03LinkConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteResearchProjectLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLD03LinkConformanceTests(D03LinkConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_d03_links_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.d03-project-links", TIA_D03_LINK_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLResearchProjectLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
