import unittest

from group_foundation.audit_reconciliation import (
    COMPLETE, CONFLICT, DUPLICATE, MATCHED, MISSING, UNKNOWN, UNWITNESSED,
    AuditWitnessObservation, audit_event_payload_digest, reconcile_audit_witness,
)
from group_foundation.repository import AuditEvent


class AuditReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.event = AuditEvent(
            event_id="EVT-001", actor_id="ACTOR-1", action="tia.request.create",
            resource_type="trade_request", resource_id="REQ-001",
            scope_key="business:BUS-TIA", outcome="success",
            occurred_at="2026-12-04T12:00:00+00:00", correlation_id="CORR-1",
        )
        self.observation = AuditWitnessObservation(
            "EVT-001", "WIT-001", audit_event_payload_digest(self.event),
        )

    def reconcile(self, source, witness, source_status=COMPLETE, witness_status=COMPLETE):
        return reconcile_audit_witness(
            source, witness, source_enumeration_status=source_status,
            witness_enumeration_status=witness_status,
        )

    def test_matching_digest_is_matched(self):
        report = self.reconcile([self.event], [self.observation])
        self.assertEqual(MATCHED, report.findings[0].status)
        self.assertEqual(1, report.counts[MATCHED])

    def test_orphan_witness_is_missing_only_with_complete_source_view(self):
        orphan = AuditWitnessObservation("EVT-ORPHAN", "WIT-ORPHAN", "a" * 64)
        report = self.reconcile([], [orphan])
        self.assertEqual(MISSING, report.findings[0].status)
        uncertain = self.reconcile([], [orphan], source_status="INCOMPLETE")
        self.assertEqual(UNKNOWN, uncertain.findings[0].status)

    def test_unwitnessed_source_requires_complete_witness_view(self):
        report = self.reconcile([self.event], [])
        self.assertEqual(UNWITNESSED, report.findings[0].status)
        uncertain = self.reconcile(
            [self.event], [], witness_status="INCOMPLETE",
        )
        self.assertEqual(UNKNOWN, uncertain.findings[0].status)

    def test_digest_mismatch_is_conflict(self):
        altered = AuditWitnessObservation("EVT-001", "WIT-001", "0" * 64)
        report = self.reconcile([self.event], [altered])
        self.assertEqual(CONFLICT, report.findings[0].status)

    def test_multiple_witnesses_are_duplicate_or_conflict(self):
        duplicate = AuditWitnessObservation("EVT-001", "WIT-002", self.observation.payload_digest)
        report = self.reconcile([self.event], [self.observation, duplicate])
        self.assertEqual(DUPLICATE, report.findings[0].status)
        conflict = AuditWitnessObservation("EVT-001", "WIT-003", "f" * 64)
        report = self.reconcile([self.event], [self.observation, conflict])
        self.assertEqual(CONFLICT, report.findings[0].status)

    def test_duplicate_source_identity_is_reported(self):
        report = self.reconcile([self.event, self.event], [self.observation])
        self.assertEqual(DUPLICATE, report.findings[0].status)

    def test_partial_views_do_not_turn_absence_into_missing_or_unwitnessed(self):
        orphan = AuditWitnessObservation("EVT-ORPHAN", "WIT-ORPHAN", "b" * 64)
        report = self.reconcile(
            [self.event], [orphan], source_status="INCOMPLETE",
            witness_status="INCOMPLETE",
        )
        self.assertEqual({UNKNOWN}, {finding.status for finding in report.findings})

    def test_unknown_enumeration_status_fails_closed(self):
        orphan = AuditWitnessObservation("EVT-ORPHAN", "WIT-ORPHAN", "c" * 64)
        report = self.reconcile([], [orphan], source_status="NOT_PROVABLE")
        self.assertEqual(UNKNOWN, report.findings[0].status)


if __name__ == "__main__":
    unittest.main()
