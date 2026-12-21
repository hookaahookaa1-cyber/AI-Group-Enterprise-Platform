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

from ai_group_platform.incidents import IncidentNotFound, IncidentSeverity, IncidentStatus
from ai_group_platform.internal_notifications import NotificationError, NotificationStatus
from ai_group_platform.postgres_incidents import PostgreSQLIncidentRegistry
from ai_group_platform.postgres_internal_notifications import PostgreSQLInternalNotificationInbox

DSN=os.environ.get("TIA_POSTGRES_DSN")
NOW=datetime(2026,12,22,10,0,tzinfo=timezone.utc)
GROUP_ID="GROUP-001"
COMPANY_ID="COMP-001"
BUSINESS_ID="BUS-001"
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

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    def test_incident_registry_active_fingerprint_idempotency_and_history(self):
        first,created=self.incidents.open_or_get(
            business_id=BUSINESS_ID,service_id="TIA-OPERATIONAL",
            fingerprint="tia-source:stable-1",severity=IncidentSeverity.HIGH,
            reason_code="TIA_RECONCILIATION_OPEN",incident_id="INC-ONE",
            occurred_at=NOW,actor_id="EMP-OPS",
        )
        self.assertTrue(created)
        replay,created=self.incidents.open_or_get(
            business_id=BUSINESS_ID,service_id="TIA-OPERATIONAL",
            fingerprint="tia-source:stable-1",severity=IncidentSeverity.HIGH,
            reason_code="TIA_RECONCILIATION_OPEN",incident_id="INC-TWO",
            occurred_at=NOW,actor_id="EMP-OPS",
        )
        self.assertFalse(created)
        self.assertEqual(replay.incident_id,first.incident_id)
        self.assertEqual(len(self.incidents.history(first.incident_id,business_id=BUSINESS_ID)),1)
        acknowledged=self.incidents.transition(
            first.incident_id,business_id=BUSINESS_ID,
            target=IncidentStatus.ACKNOWLEDGED,actor_id="EMP-OPS",
            reason_code="INCIDENT_ACKNOWLEDGED",occurred_at=NOW,
        )
        self.assertEqual(acknowledged.status,IncidentStatus.ACKNOWLEDGED)
        self.assertEqual(len(self.incidents.history(first.incident_id,business_id=BUSINESS_ID)),2)
        with self.assertRaises(IncidentNotFound):
            self.incidents.get(first.incident_id,business_id="BUS-OTHER")
        self.assertEqual(self.connection.info.transaction_status,0)

    def test_notification_store_replay_after_partial_projection_failure_and_idempotent_actions(self):
        incident,created=self.incidents.open_or_get(
            business_id=BUSINESS_ID,service_id="TIA-OPERATIONAL",
            fingerprint="tia-source:case-001",severity=IncidentSeverity.HIGH,
            reason_code="TIA_RECONCILIATION_OPEN",incident_id="INC-CASE-001",
            occurred_at=NOW,actor_id="EMP-OPS",
        )
        self.assertTrue(created)
        source_event_id="TIA-CASE-001"
        kwargs=dict(
            source_event_id=source_event_id,business_id=BUSINESS_ID,
            group_id=GROUP_ID,company_id=COMPANY_ID,incident_id=incident.incident_id,
            created_at=NOW.isoformat(),recipient_role="D01_OPERATIONS_REVIEW",
            notification_type="TIA_OPERATIONAL_INCIDENT_OPENED",
        )
        class FailOnceInbox:
            def __init__(self,delegate): self.delegate=delegate; self.failed=False
            def transaction(self): return self.delegate.transaction()
            def create_incident_notification(self,**values):
                if not self.failed:
                    self.failed=True
                    raise RuntimeError("synthetic destination failure")
                return self.delegate.create_incident_notification(**values)
        failing=FailOnceInbox(self.inbox)
        with self.assertRaisesRegex(RuntimeError,"destination failure"):
            with failing.transaction():
                failing.create_incident_notification(**kwargs)
        self.assertEqual(self.incidents.get(incident.incident_id,business_id=BUSINESS_ID),incident)
        self.assertEqual(self.inbox.list_inbox(
            business_id=BUSINESS_ID,group_id=GROUP_ID,company_id=COMPANY_ID,
            recipient_kind="ROLE_QUEUE",recipient_ref="D01_OPERATIONS_REVIEW"),())
        with self.inbox.transaction():
            notification=self.inbox.create_incident_notification(**kwargs)
        with self.inbox.transaction():
            replay=self.inbox.create_incident_notification(**kwargs)
        self.assertEqual(replay.notification_id,notification.notification_id)
        self.assertEqual(len(self.inbox.list_inbox(
            business_id=BUSINESS_ID,group_id=GROUP_ID,company_id=COMPANY_ID,
            recipient_kind="ROLE_QUEUE",recipient_ref="D01_OPERATIONS_REVIEW")),1)
        digest="a"*64
        acknowledged=self.inbox.transition(
            notification.notification_id,business_id=BUSINESS_ID,group_id=GROUP_ID,
            company_id=COMPANY_ID,target=NotificationStatus.ACKNOWLEDGED,expected_version=1,
            actor_employee_id="EMP-OPS",reason_code="REVIEW_ACCEPTED",
            idempotency_key="ack-001",request_digest=digest,occurred_at=NOW,
        )
        replay_ack=self.inbox.transition(
            notification.notification_id,business_id=BUSINESS_ID,group_id=GROUP_ID,
            company_id=COMPANY_ID,target=NotificationStatus.ACKNOWLEDGED,expected_version=1,
            actor_employee_id="EMP-OPS",reason_code="REVIEW_ACCEPTED",
            idempotency_key="ack-001",request_digest=digest,occurred_at=NOW,
        )
        self.assertEqual(acknowledged.version,2)
        self.assertEqual(replay_ack.version,2)
        with self.assertRaisesRegex(NotificationError,"reused with a different request"):
            self.inbox.transition(
                notification.notification_id,business_id=BUSINESS_ID,group_id=GROUP_ID,
                company_id=COMPANY_ID,target=NotificationStatus.RESOLVED,expected_version=1,
                actor_employee_id="EMP-OPS",reason_code="DIFFERENT_ACTION",
                idempotency_key="ack-001",request_digest="b"*64,occurred_at=NOW,
            )
        self.assertEqual(self.connection.info.transaction_status,0)



if __name__=="__main__":
    unittest.main()
