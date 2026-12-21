import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.incidents import IncidentSeverity, SQLiteIncidentRegistry
from ai_group_platform.incident_workflow import IncidentApplicationService, IncidentWorkflowError
from ai_group_platform.internal_notifications import (
    InternalNotificationService,
    NotificationError,
    SQLiteInternalNotificationInbox,
)
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext


class Verifier:
    def verify(self, context):
        return context


class Authorizer:
    def __init__(self):
        self.calls = []
        self.denied = set()

    def require_scope(self, employee_id, permission, scope):
        self.calls.append((employee_id, permission, scope))
        if permission in self.denied:
            raise PermissionError(permission)


class QueueMembership:
    def is_configured_queue(self, role_queue):
        return role_queue == "D01_OPERATIONS_REVIEW"

    def is_member(self, employee_id, role_queue, scope):
        return employee_id == "EMP-OPS" and self.is_configured_queue(role_queue)


class TrustedOperationalCreationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.context = TrustedRequestContext(
            TrustedPrincipal("principal:EMP-OPS", "EMP-OPS", "https://id.example", "subject:EMP-OPS"),
            "2026-12-21T10:00:00+00:00",
            "synthetic_test_fixture",
        )
        self.authorizer = Authorizer()
        self.now = datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc)
        self.registry = SQLiteIncidentRegistry(self.db)
        self.incident_service = IncidentApplicationService(
            registry=self.registry, context_verifier=Verifier(),
            authorizer=self.authorizer, clock=lambda: self.now.isoformat(),
        )
        self.inbox = SQLiteInternalNotificationInbox(self.db)
        self.notification_service = InternalNotificationService(
            inbox=self.inbox, context_verifier=Verifier(),
            authorizer=self.authorizer, role_membership_verifier=QueueMembership(),
            clock=lambda: self.now.isoformat(),
        )

    def tearDown(self):
        self.db.close()

    def test_incident_creation_is_exact_scope_idempotent_and_attributed(self):
        first, created = self.incident_service.open_from_source(
            self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-001", severity=IncidentSeverity.HIGH,
            reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
        )
        second, created_again = self.incident_service.open_from_source(
            self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-001", severity=IncidentSeverity.HIGH,
            reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
        )
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(first.incident_id, second.incident_id)
        self.assertEqual(first.fingerprint, second.fingerprint)
        history = self.registry.history(first.incident_id, business_id=self.scope.business_id)
        self.assertEqual(history[0].actor_id, "EMP-OPS")
        self.assertEqual(self.authorizer.calls[0][1], "operations.incident.create")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 1)

    def test_same_incident_identity_with_changed_immutable_content_is_conflict(self):
        self.incident_service.open_from_source(
            self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-002", severity=IncidentSeverity.HIGH,
            reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
        )
        with self.assertRaisesRegex(IncidentWorkflowError, "conflicts"):
            self.incident_service.open_from_source(
                self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
                source_event_id="event-002", severity=IncidentSeverity.CRITICAL,
                reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
            )

    def test_incident_creation_requires_its_own_permission_and_complete_scope(self):
        self.authorizer.denied.add("operations.incident.create")
        with self.assertRaises(PermissionError):
            self.incident_service.open_from_source(
                self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
                source_event_id="event-003", severity=IncidentSeverity.HIGH,
                reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
            )
        incomplete = Scope("GROUP-001", business_id="BUS-001")
        with self.assertRaises(IncidentWorkflowError):
            self.incident_service.open_from_source(
                self.context, scope=incomplete, source_type="tia.reconciliation.unknown",
                source_event_id="event-003", severity=IncidentSeverity.HIGH,
                reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
            )

    def test_notification_creation_is_exact_scope_idempotent_and_typed(self):
        incident, _ = self.incident_service.open_from_source(
            self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-004", severity=IncidentSeverity.HIGH,
            reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
        )
        kwargs = dict(
            scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-004", incident_id=incident.incident_id,
            recipient_role="D01_OPERATIONS_REVIEW", occurred_at=self.now,
        )
        first = self.notification_service.create_incident_notification(self.context, **kwargs)
        second = self.notification_service.create_incident_notification(self.context, **kwargs)
        self.assertEqual(first.notification_id, second.notification_id)
        self.assertEqual(first.source_event_id, second.source_event_id)
        self.assertEqual(first.notification_type, "TIA_OPERATIONAL_INCIDENT_OPENED")
        self.assertEqual(first.incident_id, incident.incident_id)
        self.assertEqual(self.authorizer.calls[-1][1], "operations.notification.create")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_internal_notifications").fetchone()[0], 1)

    def test_notification_identity_conflict_unknown_queue_and_permission_denial(self):
        incident, _ = self.incident_service.open_from_source(
            self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-005", severity=IncidentSeverity.HIGH,
            reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
        )
        kwargs = dict(
            scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-005", incident_id=incident.incident_id,
            recipient_role="D01_OPERATIONS_REVIEW", occurred_at=self.now,
        )
        self.notification_service.create_incident_notification(self.context, **kwargs)
        with self.assertRaisesRegex(NotificationError, "conflicts"):
            self.notification_service.create_incident_notification(
                self.context, **{**kwargs, "incident_id": "INC-TAMPERED"},
            )
        other_incident, _ = self.incident_service.open_from_source(
            self.context, scope=self.scope, source_type="tia.reconciliation.unknown",
            source_event_id="event-006", severity=IncidentSeverity.HIGH,
            reason_code="OUTCOME_UNKNOWN", occurred_at=self.now,
        )
        with self.assertRaisesRegex(NotificationError, "not explicitly configured"):
            self.notification_service.create_incident_notification(
                self.context, **{**kwargs, "source_event_id": "event-006",
                                  "incident_id": other_incident.incident_id,
                                  "recipient_role": "UNCONFIGURED_QUEUE"},
            )
        self.authorizer.denied.add("operations.notification.create")
        with self.assertRaises(PermissionError):
            self.notification_service.create_incident_notification(
                self.context, **{**kwargs, "source_event_id": "event-007"},
            )


if __name__ == "__main__":
    unittest.main()
