"""Knowledge lifecycle and metadata repository tests."""

import sqlite3
import unittest

from group_foundation.models import Scope
from group_operating_systems.knowledge import (
    KnowledgeLifecyclePolicy,
    KnowledgeRecord,
    KnowledgeStatus,
    KnowledgeTransitionError,
    SQLiteKnowledgeRepository,
    KnowledgeConcurrencyConflict,
    KnowledgeOwnershipChangeRejected,
)


class KnowledgeManagementTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteKnowledgeRepository(self.connection)
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.record = KnowledgeRecord(
            record_id="KNW-001",
            scope=self.scope,
            title="Supplier verification procedure",
            category="operating_procedure",
            owner_id="EMP-006",
            summary="Procedure metadata and source references.",
            source_refs=("SRC-001",),
            evidence_refs=("EVD-001",),
            tags=("supplier", "verification"),
            created_at="2026-11-27T08:00:00Z",
        )

    def tearDown(self):
        self.connection.close()

    def test_review_requires_evidence_and_preserves_review_history(self):
        empty = KnowledgeRecord(
            record_id="KNW-EMPTY",
            scope=self.scope,
            title="No evidence",
            category="reference",
            owner_id="EMP-006",
        )
        with self.assertRaises(KnowledgeTransitionError):
            KnowledgeLifecyclePolicy.review(
                empty, reviewer_id="EMP-007", occurred_at="2026-11-27T09:00:00Z"
            )
        reviewed = KnowledgeLifecyclePolicy.review(
            self.record, reviewer_id="EMP-007",
            occurred_at="2026-11-27T09:00:00Z",
        )
        self.assertEqual(reviewed.status, KnowledgeStatus.REVIEWED)
        self.assertEqual(reviewed.reviewed_by, "EMP-007")
        self.assertEqual(reviewed.evidence_refs, ("EVD-001",))
        self.assertEqual(reviewed.version, 2)

    def test_supersede_and_archive_are_explicit_transitions(self):
        reviewed = KnowledgeLifecyclePolicy.review(
            self.record, reviewer_id="EMP-007",
            occurred_at="2026-11-27T09:00:00Z",
        )
        superseded = KnowledgeLifecyclePolicy.supersede(
            reviewed, actor_id="EMP-006",
            occurred_at="2026-11-28T09:00:00Z",
            replacement_record_id="KNW-002",
            reason="Procedure revised",
        )
        self.assertEqual(superseded.status, KnowledgeStatus.SUPERSEDED)
        archived = KnowledgeLifecyclePolicy.archive(
            superseded, actor_id="EMP-006",
            occurred_at="2026-11-29T09:00:00Z",
            reason="Retention period completed",
        )
        self.assertEqual(archived.status, KnowledgeStatus.ARCHIVED)
        self.assertEqual(len(archived.history), 3)

    def test_scoped_metadata_persistence_and_optimistic_version(self):
        self.repository.create(self.record)
        reviewed = KnowledgeLifecyclePolicy.review(
            self.record, reviewer_id="EMP-007",
            occurred_at="2026-11-27T09:00:00Z",
        )
        self.repository.save(reviewed, expected_version=1)
        self.assertEqual(self.repository.get("KNW-001"), reviewed)
        self.assertEqual(self.repository.list_for_scope(self.scope), (reviewed,))
        with self.assertRaises(KnowledgeConcurrencyConflict):
            self.repository.save(reviewed, expected_version=1)

    def test_knowledge_scope_and_owner_cannot_be_changed(self):
        self.repository.create(self.record)
        moved = KnowledgeRecord(
            record_id=self.record.record_id,
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-002"),
            title=self.record.title,
            category=self.record.category,
            owner_id=self.record.owner_id,
            version=2,
        )
        with self.assertRaises(KnowledgeOwnershipChangeRejected):
            self.repository.save(moved, expected_version=1)


if __name__ == "__main__":
    unittest.main()
