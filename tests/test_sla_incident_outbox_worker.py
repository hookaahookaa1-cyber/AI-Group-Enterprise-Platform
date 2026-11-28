import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox, EventStatus
from ai_group_platform.incidents import SQLiteIncidentRegistry
from group_operating_systems.tasks.sla_incident_linkage import (
    SQLiteSLABreachIncidentInbox, SLABreachIncidentEventHandler,
)
from group_operating_systems.tasks.sla_incident_worker import SLAIncidentOutboxWorker


class SLAIncidentOutboxWorkerTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.outbox=SQLiteEventOutbox(self.db,max_attempts=1,base_backoff_seconds=0)
        self.incidents=SQLiteIncidentRegistry(self.db)
        self.inbox=SQLiteSLABreachIncidentInbox(self.db)
        self.handler=SLABreachIncidentEventHandler(
            incidents=self.incidents,inbox=self.inbox,connection=self.db,
            clock=lambda:datetime.now(timezone.utc).isoformat())
        self.now=datetime.now(timezone.utc)
        self.worker=SLAIncidentOutboxWorker(
            outbox=self.outbox,handler=self.handler,clock=lambda:datetime.now(timezone.utc).isoformat())

    def tearDown(self): self.db.close()

    def envelope(self, *, event_id, event_type="operations.sla.breach.confirmed", evidence=True):
        return EventEnvelope(
            event_id=event_id,event_type=event_type,business_id="BUS-001",
            correlation_id="corr-"+event_id,schema_version=1,occurred_at=self.now,
            payload={
                "sla_id":"SLA-"+event_id,"task_id":"TASK-"+event_id,
                "group_id":"GROUP-001","company_id":"COMP-001",
                "business_id":"BUS-001","service_id":"OPS-SVC-001",
                "priority":"high","evidence_refs":["fixture://evidence/001"] if evidence else [],
                "sla_version":2,
            })

    def test_worker_acknowledges_successful_incident_event(self):
        event=self.envelope(event_id="evt-success")
        self.outbox.publish(event,idempotency_key="key-success")
        result=self.worker.process_once(limit=5)
        self.assertEqual((result.claimed,result.acknowledged,result.retried,result.dead_lettered),(1,1,0,0))
        self.assertEqual(self.outbox.get(event.event_id).status,EventStatus.ACKNOWLEDGED)
        self.assertEqual(len(self.incidents.list_active(business_id="BUS-001")),1)

    def test_invalid_event_is_dead_lettered_without_incident_creation(self):
        event=self.envelope(event_id="evt-invalid",evidence=False)
        self.outbox.publish(event,idempotency_key="key-invalid")
        result=self.worker.process_once(limit=5)
        self.assertEqual((result.claimed,result.acknowledged,result.retried,result.dead_lettered),(1,0,0,1))
        self.assertEqual(self.outbox.get(event.event_id).status,EventStatus.DEAD_LETTER)
        self.assertEqual(self.incidents.list_active(business_id="BUS-001"),())
        summaries=self.outbox.list_dead_letters(business_id="BUS-001")
        self.assertEqual(len(summaries),1)
        self.assertIsNotNone(summaries[0].last_error)

    def test_batch_limit_and_clock_validation(self):
        with self.assertRaises(ValueError): self.worker.process_once(limit=0)
        self.worker.clock=lambda:"2026-11-28T10:00:00"
        with self.assertRaises(ValueError): self.worker.process_once(limit=1)


if __name__=="__main__": unittest.main()
