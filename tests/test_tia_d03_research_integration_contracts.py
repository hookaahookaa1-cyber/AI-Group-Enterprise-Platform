"""Tests for TIA-side D03 research integration contracts and immutable links."""
import sqlite3
import unittest

from group_foundation.models import Scope
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    ResearchCoverageAssertionReference,
    ResearchEvidenceReference,
    ResearchProjectReference,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
    SourceCoverageQuery,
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

    def test_source_coverage_metadata_is_deeply_immutable_and_detached(self):
        original = {
            "countries": ["Peru", "Morocco"],
            "details": {"products": ["crude fish oil"]},
        }
        source = ResearchSourceMetadata(
            "SRC-1", 1, "approved", self.scope, "tier_1", "research",
            original, "source-v1",
        )

        original["countries"].append("China")
        original["details"]["products"].append("coal")
        self.assertEqual(source.coverage["countries"], ("Peru", "Morocco"))
        self.assertEqual(source.coverage["details"]["products"], ("crude fish oil",))
        with self.assertRaises(TypeError):
            source.coverage["new"] = "value"
        with self.assertRaises(TypeError):
            source.coverage["details"]["new"] = "value"

    def test_source_coverage_metadata_rejects_opaque_mutable_values(self):
        class MutableValue:
            pass

        with self.assertRaisesRegex(ValueError, "unsupported mutable or opaque value"):
            ResearchSourceMetadata(
                "SRC-1", 1, "approved", self.scope, "tier_1", "research",
                {"opaque": MutableValue()}, "source-v1",
            )
        with self.assertRaisesRegex(ValueError, "mapping keys must be strings"):
            ResearchSourceMetadata(
                "SRC-1", 1, "approved", self.scope, "tier_1", "research",
                {1: "not-json-like"}, "source-v1",
            )

    def test_version_fields_require_positive_integers_not_booleans_or_floats(self):
        with self.assertRaisesRegex(ValueError, "source_version must be a positive integer"):
            ResearchSourceMetadata(
                "SRC-1", True, "approved", self.scope, "tier_1", "research",
                {}, "source-v1",
            )
        with self.assertRaisesRegex(ValueError, "project_version must be a positive integer"):
            ResearchProjectReference("PROJ-1", 1.5, "active", self.scope)
        with self.assertRaisesRegex(ValueError, "version must be a positive integer"):
            ResearchEvidenceReference(
                "EVD-1", "PROJ-1", "SRC-1", False, D03EvidenceStatus.CAPTURED,
                self.scope, "https://example.test", "object://evidence/1",
                "a" * 64, "source-v1", "Publisher", "Title",
                "2026-12-01", "2026-12-02T00:00:00Z",
            )

    def test_coverage_assertion_evidence_refs_require_non_empty_unique_string_ids(self):
        values = dict(
            assertion_id="COV-1", source_id="SRC-1", source_version=1,
            assertion_version=1, scope=self.scope, dimension="geography",
            coverage_disposition="supported", claim_label="Country coverage",
            freshness_state="unknown", status="approved", version=1,
        )
        with self.assertRaisesRegex(ValueError, "non-empty string IDs"):
            ResearchCoverageAssertionReference(**values, evidence_refs=("EVD-1", " "))
        with self.assertRaisesRegex(ValueError, "non-empty string IDs"):
            ResearchCoverageAssertionReference(**values, evidence_refs=("EVD-1", 7))
        with self.assertRaisesRegex(ValueError, "must be unique"):
            ResearchCoverageAssertionReference(**values, evidence_refs=("EVD-1", "EVD-1"))

    def test_read_page_requires_boolean_terminal_proof_and_valid_optional_tokens(self):
        with self.assertRaisesRegex(ValueError, "terminal_page must be boolean"):
            ResearchReadPage(
                ResearchReadOutcome.INCOMPLETE, self.scope, "query-v1", None,
                None, "false", "cursor-2", (),
            )
        with self.assertRaisesRegex(ValueError, "next_cursor must be non-empty text"):
            ResearchReadPage(
                ResearchReadOutcome.INCOMPLETE, self.scope, "query-v1", None,
                None, False, " ", (),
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
