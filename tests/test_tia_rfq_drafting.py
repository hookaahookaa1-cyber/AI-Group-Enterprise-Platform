"""Tests for TIA RFQ drafting and approval-reference lifecycle."""

import sqlite3
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.outreach import RFQDraft, RFQDraftLifecycle, RFQStatus, RFQValidationError, SQLiteRFQRepository
from tia.outreach.sqlite_repository import RFQConcurrencyConflict


def rfq(**overrides):
    values = dict(
        rfq_id="RFQ-001",
        request_id="REQ-001",
        counterparty_id="CP-001",
        scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
        subject="Request for Quotation — Crude Fish Oil",
        body="Please quote the specified crude fish oil grade and confirm availability, lead time and documents.",
        requested_quantity_tonnes=Decimal("1000"),
        requested_delivery_terms="CIF",
        destination_port="Shanghai",
        requested_documents=("COA", "Certificate of Origin", "Packing List"),
        open_questions=("Confirm TOTOX requirement with buyer before final specification.",),
        created_by="EMP-001",
        created_at="2026-11-27T09:45:00Z",
    )
    values.update(overrides)
    return RFQDraft(**values)


class RFQDraftLifecycleTests(unittest.TestCase):
    def test_draft_requires_foundation_approval_reference_before_submission(self):
        with self.assertRaises(RFQValidationError):
            RFQDraftLifecycle.transition(
                rfq(), target=RFQStatus.READY_FOR_APPROVAL,
                actor_id="EMP-001", occurred_at="2026-11-27T09:50:00Z",
            )

    def test_submission_records_approval_request_reference(self):
        submitted = RFQDraftLifecycle.transition(
            rfq(), target=RFQStatus.READY_FOR_APPROVAL,
            actor_id="EMP-001", occurred_at="2026-11-27T09:50:00Z",
            approval_request_id="APR-001",
        )
        self.assertEqual(submitted.status, RFQStatus.READY_FOR_APPROVAL)
        self.assertEqual(submitted.approval_request_id, "APR-001")
        self.assertEqual(submitted.version, 2)

    def test_cancelled_rfq_is_terminal(self):
        cancelled = RFQDraftLifecycle.transition(
            rfq(), target=RFQStatus.CANCELLED,
            actor_id="EMP-001", occurred_at="2026-11-27T09:50:00Z",
        )
        with self.assertRaises(RFQValidationError):
            RFQDraftLifecycle.transition(
                cancelled, target=RFQStatus.DRAFT,
                actor_id="EMP-001", occurred_at="2026-11-27T09:55:00Z",
            )

    def test_no_dispatch_state_is_defined(self):
        self.assertFalse(hasattr(RFQStatus, "DISPATCHED"))


class RFQRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteRFQRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_round_trip_and_optimistic_lifecycle_update(self):
        item = rfq()
        self.repository.create(item)
        self.assertEqual(self.repository.get_for_business("RFQ-001", business_id="BUS-TIA"), item)
        submitted = RFQDraftLifecycle.transition(
            item, target=RFQStatus.READY_FOR_APPROVAL,
            actor_id="EMP-001", occurred_at="2026-11-27T09:50:00Z",
            approval_request_id="APR-001",
        )
        self.repository.save(submitted, expected_version=1)
        self.assertEqual(
            self.repository.get_for_business("RFQ-001", business_id="BUS-TIA"),
            submitted,
        )

    def test_cross_business_lookup_is_not_found(self):
        self.repository.create(rfq())
        from tia.outreach.sqlite_repository import RFQNotFound
        with self.assertRaises(RFQNotFound):
            self.repository.get_for_business("RFQ-001", business_id="BUS-OTHER")

    def test_stale_write_is_rejected(self):
        item = rfq()
        self.repository.create(item)
        submitted = RFQDraftLifecycle.transition(
            item, target=RFQStatus.READY_FOR_APPROVAL,
            actor_id="EMP-001", occurred_at="2026-11-27T09:50:00Z",
            approval_request_id="APR-001",
        )
        self.repository.save(submitted, expected_version=1)
        with self.assertRaises(RFQConcurrencyConflict):
            self.repository.save(submitted, expected_version=1)

    def test_creator_and_business_scope_are_immutable(self):
        item = rfq()
        self.repository.create(item)
        modified = RFQDraftLifecycle.transition(
            item, target=RFQStatus.CANCELLED,
            actor_id="EMP-001", occurred_at="2026-11-27T09:50:00Z",
        )
        from dataclasses import replace
        forged = replace(modified, created_by="EMP-OTHER")
        with self.assertRaises(ValueError):
            self.repository.save(forged, expected_version=1)


if __name__ == "__main__":
    unittest.main()
