"""Tests for TIA-side D03 research integration contracts and immutable links."""
import sqlite3
import unittest

from group_foundation.models import Scope
from tia.research_integration.contracts import (
    ResearchReadOutcome, ResearchReadPage, ResearchSourceMetadata, SourceCoverageQuery,
)
from tia.research_integration.link_repository import (
    ResearchProjectLink, ResearchProjectLinkConflict, SQLiteResearchProjectLinkRepository,
)


class D03ReadContractTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")

    def test_complete_page_requires_snapshot_ordering_and_terminal_proof(self):
        with self.assertRaisesRegex(ValueError, "snapshot"):
            ResearchReadPage(
                ResearchReadOutcome.COMPLETE, self.scope, "query-v1", None,
                "source_id ASC", True, None, (),
            )

    def test_empty_page_is_not_implicitly_complete(self):
        page = ResearchReadPage(
            ResearchReadOutcome.INCOMPLETE, self.scope, "query-v1", None,
            None, False, "cursor-2", (),
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.INCOMPLETE)
        self.assertEqual(page.items, ())

    def test_denied_result_cannot_leak_items(self):
        with self.assertRaisesRegex(ValueError, "cannot expose"):
            ResearchReadPage(
                ResearchReadOutcome.DENIED, self.scope, "query-v1", None,
                None, False, None, ("leaked-source",),
            )

    def test_approved_source_metadata_rejects_non_approved_status(self):
        with self.assertRaisesRegex(ValueError, "APPROVED"):
            ResearchSourceMetadata(
                "SRC-1", 1, "draft", self.scope, "tier_1", "research",
                {}, "coverage-v1",
            )

    def test_coverage_query_rejects_empty_or_duplicate_values(self):
        with self.assertRaises(ValueError):
            SourceCoverageQuery(countries=("Peru", " "))
        with self.assertRaises(ValueError):
            SourceCoverageQuery(products=("Crude Fish Oil", "Crude Fish Oil"))


class ResearchProjectLinkRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repo = SQLiteResearchProjectLinkRepository(self.connection)
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")

    def tearDown(self):
        self.connection.close()

    def link(self, **overrides):
        values = dict(
            link_id="LINK-1", request_id="REQ-1", request_version=1,
            project_id="RSH-1", project_version=1, scope=self.scope,
            created_by="EMP-1", created_at="2026-12-11T10:00:00Z",
        )
        values.update(overrides)
        return ResearchProjectLink(**values)

    def test_create_and_exact_retry_are_idempotent(self):
        first, created = self.repo.create(self.link())
        second, created_again = self.repo.create(self.link())
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(first, second)

    def test_request_version_cannot_be_silently_rebound(self):
        self.repo.create(self.link())
        with self.assertRaises(ResearchProjectLinkConflict):
            self.repo.create(self.link(
                link_id="LINK-2", project_id="RSH-2", project_version=1,
            ))

    def test_project_version_cannot_be_reused_for_another_request(self):
        self.repo.create(self.link())
        with self.assertRaises(ResearchProjectLinkConflict):
            self.repo.create(self.link(
                link_id="LINK-2", request_id="REQ-2", project_id="RSH-1",
            ))

    def test_new_request_version_requires_new_explicit_link(self):
        original, created = self.repo.create(self.link())
        next_version, next_created = self.repo.create(self.link(
            link_id="LINK-2", request_version=2, project_version=2,
        ))
        self.assertTrue(created)
        self.assertTrue(next_created)
        self.assertEqual(original.request_version, 1)
        self.assertEqual(next_version.request_version, 2)

    def test_scope_isolation(self):
        other_scope = Scope("GRP-1", company_id="COMP-2", business_id="BUS-2")
        self.repo.create(self.link())
        self.assertIsNone(self.repo.get_for_request(
            request_id="REQ-1", request_version=1, scope=other_scope,
        ))

    def test_exact_group_company_business_scope_is_mandatory(self):
        with self.assertRaisesRegex(ValueError, "all required"):
            self.link(scope=Scope("GRP-1", company_id=None, business_id="BUS-1"))


if __name__ == "__main__":
    unittest.main()
