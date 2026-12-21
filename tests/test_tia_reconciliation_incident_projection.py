import sqlite3
import unittest
from datetime import datetime, timezone
from decimal import Decimal

from ai_group_platform.incidents import IncidentSeverity, SQLiteIncidentRegistry
from ai_group_platform.incident_workflow import IncidentApplicationService
from ai_group_platform.internal_notifications import (
    InternalNotificationService, SQLiteInternalNotificationInbox,
)
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.operational_incidents import (
    TIAIncidentProjectionError, TIAReconciliationIncidentProjector,
)
from tia.agents.reconciliation import ReconciliationCase


SCOPE = Scope("GROUP-001", "COMP-001", "BUS-001")


def actor():
    return TrustedRequestContext(
        TrustedPrincipal("principal:ops", "EMP-OPS", "https://id.example", "ops-subject"),
        "2026-12-21T10:00:00+00:00", "test-fixture",
    )


class Verifier:
    def verify(self, context):
        return context


class Authorizer:
    def __init__(self):
        self.calls = []

    def require_scope(self, employee_id, permission, scope):
        self.calls.append((employee_id, permission, scope))
        if employee_id != "EMP-OPS" or scope != SCOPE:
            raise PermissionError("exact scope denied")


class Membership:
    def is_configured_queue(self, role):
        return role == "D01_OPERATIONS_REVIEW"

    def is_member(self, employee_id, role, scope):
        return employee_id == "EMP-OPS" and self.is_configured_queue(role)


class FailOnceInbox:
    def __init__(self, delegate):
        self.delegate = delegate
        self.db = delegate.db
        self.failed = False

    def transaction(self):
        return self.delegate.transaction()

    def create_incident_notification(self, **kwargs):
        if not self.failed:
            self.failed = True
            raise RuntimeError("injected notification write failure")
        return self.delegate.create_incident_notification(**kwargs)


def reconciliation_case():
    return ReconciliationCase(
        case_id="tia-reconciliation:" + "a" * 64,
        scope=SCOPE,
        task_id="TASK-001",
        executor_role_id="tia.agent.discovery",
        provider_id="PROVIDER-001",
        provider_contract_version="1.0",
        service_id="company-search",
        tool_id="tia.provider.discovery:PROVIDER-001@1.0",
        tool_contract_ref="tool-contract:001",
        invocation_idempotency_key="invoke-001",
        usage_reservation_id="reservation-001",
        usage_policy_id="policy-001",
        payload_digest="b" * 64,
        reserved_units=1,
        reserved_cost=Decimal("0.00"),
        currency="USD",
    )


class TIAReconciliationIncidentProjectionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.incidents = SQLiteIncidentRegistry(self.db)
        self.inbox = SQLiteInternalNotificationInbox(self.db)
        self.authorizer = Authorizer()
        self.context = actor()
        self.now = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)
        self.incident_service = IncidentApplicationService(
            registry=self.incidents, context_verifier=Verifier(),
            authorizer=self.authorizer, clock=lambda: self.now.isoformat(),
        )
        self.notification_service = InternalNotificationService(
            inbox=self.inbox, context_verifier=Verifier(),
            authorizer=self.authorizer, role_membership_verifier=Membership(),
            clock=lambda: self.now.isoformat(),
        )
        self.projector = TIAReconciliationIncidentProjector(
            incident_service=self.incident_service,
            notification_service=self.notification_service,
            severity=IncidentSeverity.HIGH,
            recipient_role="D01_OPERATIONS_REVIEW",
            clock=lambda: self.now,
        )

    def tearDown(self):
        self.db.close()

    def test_projects_open_case_idempotently_into_existing_incident_and_inbox(self):
        case = reconciliation_case()
        first = self.projector.project(self.context, case, scope=SCOPE)
        second = self.projector.project(self.context, case, scope=SCOPE)
        self.assertTrue(first.created_incident)
        self.assertFalse(second.created_incident)
        self.assertEqual(first.incident_id, second.incident_id)
        self.assertEqual(first.notification_id, second.notification_id)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 1)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_internal_notifications").fetchone()[0], 1)
        self.assertEqual(
            [call[1] for call in self.authorizer.calls],
            [
                "operations.incident.read", "operations.incident.create",
                "operations.notification.create",
                "operations.incident.read", "operations.incident.create",
                "operations.notification.create",
            ],
        )

    def test_notification_failure_can_be_replayed_without_duplicate_incident(self):
        case = reconciliation_case()
        failing = FailOnceInbox(self.inbox)
        notification_service = InternalNotificationService(
            inbox=failing, context_verifier=Verifier(),
            authorizer=self.authorizer, role_membership_verifier=Membership(),
            clock=lambda: self.now.isoformat(),
        )
        projector = TIAReconciliationIncidentProjector(
            incident_service=self.incident_service,
            notification_service=notification_service,
            severity=IncidentSeverity.HIGH,
            recipient_role="D01_OPERATIONS_REVIEW",
            clock=lambda: self.now,
        )
        with self.assertRaisesRegex(RuntimeError, "injected notification"):
            projector.project(self.context, case, scope=SCOPE)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 1)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_internal_notifications").fetchone()[0], 0)
        result = projector.project(self.context, case, scope=SCOPE)
        self.assertFalse(result.created_incident)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 1)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_internal_notifications").fetchone()[0], 1)

    def test_rejects_scope_mismatch_and_non_open_case(self):
        case = reconciliation_case()
        wrong_scope = Scope("GROUP-OTHER", "COMP-OTHER", "BUS-OTHER")
        with self.assertRaisesRegex(TIAIncidentProjectionError, "Exact Group"):
            self.projector.project(self.context, case, scope=wrong_scope)
        from dataclasses import replace
        from tia.agents.reconciliation import ReconciliationStatus
        closed = replace(case, status=ReconciliationStatus.RESOLVED_SETTLED)
        with self.assertRaisesRegex(TIAIncidentProjectionError, "Only an OPEN"):
            self.projector.project(self.context, closed, scope=SCOPE)


if __name__ == "__main__":
    unittest.main()
