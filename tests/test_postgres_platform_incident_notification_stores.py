"""PostgreSQL conformance for Platform incidents and internal notification inbox."""
import os
import unittest
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.incidents import (
    IncidentNotFound, IncidentSeverity, IncidentStatus,
)
from ai_group_platform.incident_workflow import IncidentApplicationService
from ai_group_platform.internal_notifications import (
    FoundationRoleQueueMembershipAdapter, InternalNotificationService,
    NotificationError, NotificationStatus,
)
from ai_group_platform.postgres_incidents import PostgreSQLIncidentRegistry
from ai_group_platform.postgres_internal_notifications import PostgreSQLInternalNotificationInbox
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext

DSN=os.environ.get("TIA_POSTGRES_DSN")
NOW=datetime(2026,12,22,10,0,tzinfo=timezone.utc)
SCOPE=Scope("GROUP-001",company_id="COMP-001",business_id="BUS-001")


def actor():
    return TrustedRequestContext(
        TrustedPrincipal("principal:EMP-OPS","EMP-OPS","https://id.example","subject:EMP-OPS"),
        "2026-12-22T10:00:00+00:00","synthetic_test_fixture",
    )


class Verifier:
    def verify(self, context): return context


class Authorizer:
    def __init__(self): self.calls=[]
    def require_scope(self, employee_id, permission, scope):
        self.calls.append((employee_id,permission,scope))


class AssignmentVerifier:
    def has_active_assignment(self, employee_id, *, scope, allowed_role_ids):
        return employee_id=="EMP-OPS" and scope==SCOPE and allowed_role_ids==("ROLE-OPS",)


@unittest.skipUnless(DSN and psycopg,"requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLPlatformIncidentNotificationTests(unittest.TestCase):
    def setUp(self):
        self.connection=psycopg.connect(DSN)
        self.schema="platform_incidents_"+uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        migration=Path("db/migrations/platform/0002_create_incident_notification_stores.sql").read_text()
        self.connection.execute(migration)
        self.connection.commit()
        self.incidents=PostgreSQLIncidentRegistry(self.connection)
        self.inbox=PostgreSQLInternalNotificationInbox(self.connection)
        self.authorizer=Authorizer()
        self.membership=FoundationRoleQueueMembershipAdapter(
            assignment_verifier=AssignmentVerifier(),
            queue_role_ids={"D01_OPERATIONS_REVIEW":"ROLE-OPS"},
        )
        self.incident_service=IncidentApplicationService(
            registry=self.incidents,context_verifier=Verifier(),
            authorizer=self.authorizer,clock=lambda:NOW.isoformat(),
        )
        self.notification_service=InternalNotificationService(
            inbox=self.inbox,context_verifier=Verifier(),authorizer=self.authorizer,
            role_membership_verifier=self.membership,clock=lambda:NOW.isoformat(),
        )

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    def test_incident_registry_active_fingerprint_idempotency_and_history(self):
        first,created=self.incidents.open_or_get(
            business_id=SCOPE.business_id,service_id="TIA-OPERATIONAL",
            fingerprint="tia-source:stable-1",severity=IncidentSeverity.HIGH,
            reason_code="TIA_RECONCILIATION_OPEN",incident_id="INC-ONE",
            occurred_at=NOW,actor_id="EMP-OPS",
        )
        self.assertTrue(created)
        replay,created=self.incidents.open_or_get(
            business_id=SCOPE.business_id,service_id="TIA-OPERATIONAL",
            fingerprint="tia-source:stable-1",severity=IncidentSeverity.HIGH,
            reason_code="TIA_RECONCILIATION_OPEN",incident_id="INC-TWO",
            occurred_at=NOW,actor_id="EMP-OPS",
        )
        self.assertFalse(created)
        self.assertEqual(replay.incident_id,first.incident_id)
        self.assertEqual(len(self.incidents.history(first.incident_id,business_id=SCOPE.business_id)),1)
        acknowledged=self.incidents.transition(
            first.incident_id,business_id=SCOPE.business_id,
            target=IncidentStatus.ACKNOWLEDGED,actor_id="EMP-OPS",
            reason_code="INCIDENT_ACKNOWLEDGED",occurred_at=NOW,
        )
        self.assertEqual(acknowledged.status,IncidentStatus.ACKNOWLEDGED)
        self.assertEqual(len(self.incidents.history(first.incident_id,business_id=SCOPE.business_id)),2)
        with self.assertRaises(IncidentNotFound):
            self.incidents.get(first.incident_id,business_id="BUS-OTHER")
        self.assertEqual(self.connection.info.transaction_status,0)

    def test_incident_and_notification_services_replay_after_partial_projection_failure(self):
        context=actor()
        incident,created=self.incident_service.open_from_source(
            context,scope=SCOPE,source_type="TIA_RECONCILIATION",
            source_event_id="CASE-001",severity=IncidentSeverity.HIGH,
            reason_code="TIA_RECONCILIATION_OPEN",occurred_at=NOW,
        )
        self.assertTrue(created)

        class FailOnceInbox:
            def __init__(self, inbox): self.inbox=inbox; self.db=inbox.db; self.failed=False
            def __getattr__(self,name): return getattr(self.inbox,name)
            def transaction(self): return self.inbox.transaction()
            def create_incident_notification(self, **kwargs):
                if not self.failed:
                    self.failed=True
                    raise RuntimeError("synthetic notification destination failure")
                return self.inbox.create_incident_notification(**kwargs)

        failing_service=InternalNotificationService(
            inbox=FailOnceInbox(self.inbox),context_verifier=Verifier(),
            authorizer=self.authorizer,role_membership_verifier=self.membership,
            clock=lambda:NOW.isoformat(),
        )
        with self.assertRaisesRegex(RuntimeError,"destination failure"):
            failing_service.create_incident_notification(
                context,scope=SCOPE,source_type="TIA_RECONCILIATION",
                source_event_id="CASE-001",incident_id=incident.incident_id,
                recipient_role="D01_OPERATIONS_REVIEW",occurred_at=NOW,
            )
        # The incident transaction remains committed; the failed inbox transaction rolled back.
        self.assertEqual(self.incidents.get(incident.incident_id,business_id=SCOPE.business_id),incident)
        self.assertEqual(self.notification_service.list_inbox(
            context,scope=SCOPE,recipient_kind="ROLE_QUEUE",
            recipient_ref="D01_OPERATIONS_REVIEW"),())

        notification=self.notification_service.create_incident_notification(
            context,scope=SCOPE,source_type="TIA_RECONCILIATION",
            source_event_id="CASE-001",incident_id=incident.incident_id,
            recipient_role="D01_OPERATIONS_REVIEW",occurred_at=NOW,
        )
        replay=self.notification_service.create_incident_notification(
            context,scope=SCOPE,source_type="TIA_RECONCILIATION",
            source_event_id="CASE-001",incident_id=incident.incident_id,
            recipient_role="D01_OPERATIONS_REVIEW",occurred_at=NOW,
        )
        self.assertEqual(replay.notification_id,notification.notification_id)
        rows=self.notification_service.list_inbox(
            context,scope=SCOPE,recipient_kind="ROLE_QUEUE",
            recipient_ref="D01_OPERATIONS_REVIEW",
        )
        self.assertEqual(len(rows),1)
        acknowledged=self.notification_service.transition(
            context,notification.notification_id,scope=SCOPE,
            target=NotificationStatus.ACKNOWLEDGED,expected_version=1,
            reason_code="REVIEW_ACCEPTED",idempotency_key="ack-001",
        )
        replay_ack=self.notification_service.transition(
            context,notification.notification_id,scope=SCOPE,
            target=NotificationStatus.ACKNOWLEDGED,expected_version=1,
            reason_code="REVIEW_ACCEPTED",idempotency_key="ack-001",
        )
        self.assertEqual(acknowledged.version,2)
        self.assertEqual(replay_ack.version,2)
        with self.assertRaisesRegex(NotificationError,"reused with a different request"):
            self.notification_service.transition(
                context,notification.notification_id,scope=SCOPE,
                target=NotificationStatus.RESOLVED,expected_version=1,
                reason_code="DIFFERENT_ACTION",idempotency_key="ack-001",
            )
        self.assertEqual(self.connection.info.transaction_status,0)


if __name__=="__main__":
    unittest.main()
