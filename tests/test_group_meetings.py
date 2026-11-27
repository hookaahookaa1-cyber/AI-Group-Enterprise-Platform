"""Meeting lifecycle and persistence tests."""

import sqlite3
import unittest

from group_foundation.models import Scope
from group_operating_systems.meetings import (
    MeetingLifecyclePolicy,
    MeetingRecord,
    MeetingStatus,
    MeetingTransitionError,
    SQLiteMeetingRepository,
    MeetingConcurrencyConflict,
    MeetingScopeChangeRejected,
)


class MeetingManagementTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteMeetingRepository(self.connection)
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.meeting = MeetingRecord(
            meeting_id="MTG-001",
            scope=self.scope,
            title="Weekly Operations Review",
            organizer_id="EMP-005",
            scheduled_at="2026-11-28T09:00:00Z",
            participants=("EMP-001", "EMP-005", "EMP-006"),
            agenda=("Review overdue tasks", "Confirm next actions"),
        )

    def tearDown(self):
        self.connection.close()

    def test_complete_requires_minutes_and_records_task_decision_refs(self):
        started = MeetingLifecyclePolicy.start(
            self.meeting, actor_id="EMP-005", occurred_at="2026-11-28T09:00:00Z"
        )
        with self.assertRaises(MeetingTransitionError):
            MeetingLifecyclePolicy.complete(
                started, actor_id="EMP-005", occurred_at="2026-11-28T10:00:00Z",
                minutes="",
            )
        completed = MeetingLifecyclePolicy.complete(
            started,
            actor_id="EMP-005",
            occurred_at="2026-11-28T10:00:00Z",
            minutes="Two delayed tasks were reviewed.",
            task_refs=("TSK-001", "TSK-002"),
            decision_refs=("DEC-OPS-001",),
        )
        self.assertEqual(completed.status, MeetingStatus.COMPLETED)
        self.assertEqual(completed.version, 3)
        self.assertEqual(completed.task_refs, ("TSK-001", "TSK-002"))
        self.assertEqual(len(completed.history), 2)
        with self.assertRaises(MeetingTransitionError):
            MeetingLifecyclePolicy.start(
                completed, actor_id="EMP-005", occurred_at="2026-11-28T10:05:00Z"
            )

    def test_cancel_requires_reason(self):
        with self.assertRaises(MeetingTransitionError):
            MeetingLifecyclePolicy.cancel(
                self.meeting, actor_id="EMP-005",
                occurred_at="2026-11-28T08:00:00Z", reason="",
            )
        cancelled = MeetingLifecyclePolicy.cancel(
            self.meeting, actor_id="EMP-005",
            occurred_at="2026-11-28T08:00:00Z", reason="Organizer unavailable",
        )
        self.assertEqual(cancelled.status, MeetingStatus.CANCELLED)

    def test_scoped_persistence_and_optimistic_version(self):
        self.repository.create(self.meeting)
        started = MeetingLifecyclePolicy.start(
            self.meeting, actor_id="EMP-005", occurred_at="2026-11-28T09:00:00Z"
        )
        self.repository.save(started, expected_version=1)
        self.assertEqual(self.repository.get("MTG-001"), started)
        self.assertEqual(self.repository.list_for_scope(self.scope), (started,))
        with self.assertRaises(MeetingConcurrencyConflict):
            self.repository.save(started, expected_version=1)

    def test_scope_and_organizer_are_immutable(self):
        self.repository.create(self.meeting)
        moved = MeetingRecord(
            meeting_id=self.meeting.meeting_id,
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-002"),
            title=self.meeting.title,
            organizer_id=self.meeting.organizer_id,
            scheduled_at=self.meeting.scheduled_at,
            version=2,
        )
        with self.assertRaises(MeetingScopeChangeRejected):
            self.repository.save(moved, expected_version=1)


if __name__ == "__main__":
    unittest.main()
