import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox, EventStatus
from ai_group_platform.incidents import SQLiteIncidentRegistry
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks.sla_dead_letter_governance import (
    DeadLetterGovernanceError, SLAIncidentDeadLetterGovernanceService,
    SQLiteDeadLetterGovernanceRepository,
)
from group_operating_systems.tasks.sla_incident_linkage import (
    SQLiteSLABreachIncidentInbox, SLABreachIncidentEventHandler,
)
from group_operating_systems.tasks.sla_incident_worker import SLAIncidentOutboxWorker


def actor(employee="EMP-OPS"):
    return TrustedRequestContext(
        TrustedPrincipal("principal:ops", employee, "https://identity.example", "subject:ops"),
        "2026-11-28T10:00:00+00:00", "verified_external_credential",
    )


class ContextVerifier:
    def verify(self, context): return context


class Authorizer:
    def __init__(self, denied=False): self.denied=denied; self.calls=[]
    def require_scope(self, employee, permission, scope):
        self.calls.append((employee,permission,scope))
        if self.denied: raise PermissionError("denied")


class SLADeadLetterGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.outbox=SQLiteEventOutbox(self.db,max_attempts=1,base_backoff_seconds=0)
        self.incidents=SQLiteIncidentRegistry(self.db)
        self.inbox=SQLiteSLABreachIncidentInbox(self.db)
        self.now=datetime(2026,11,28,10,0,tzinfo=timezone.utc)
        self.scope=Scope("GROUP-001",company_id="COMP-001",business_id="BUS-001")
        self.authorizer=Authorizer()
        self.repository=SQLiteDeadLetterGovernanceRepository(self.db)
        self.service=SLAIncidentDeadLetterGovernanceService(
            connection=self.db,context_verifier=ContextVerifier(),
            authorizer=self.authorizer,repository=self.repository,
            clock=lambda:self.now.isoformat())
        self.handler=SLABreachIncidentEventHandler(
            incidents=self.incidents,inbox=self.inbox,connection=self.db,
            clock=lambda:self.now.isoformat())
        self.worker=SLAIncidentOutboxWorker(
            outbox=self.outbox,handler=self.handler,clock=lambda:self.now.isoformat())

    def tearDown(self): self.db.close()

    def envelope(self,event_id="evt-001",event_type="operations.sla.breach.confirmed"):
        return EventEnvelope(
            event_id=event_id,event_type=event_type,business_id="BUS-001",
            correlation_id="corr-001",schema_version=1,occurred_at=self.now,
            payload={"sla_id":"SLA-001","task_id":"TASK-001","group_id":"GROUP-001",
                "company_id":"COMP-001","business_id":"BUS-001","service_id":"OPS-SVC-001",
                "priority":"high","evidence_refs":["evidence://verified/001"],"sla_version":2})

    def make_dead_letter(self,event=None):
        event=event or self.envelope()
        self.outbox.publish(event,idempotency_key="key-"+event.event_id)
        self.db.execute("UPDATE platform_event_outbox SET status='DEAD_LETTER',attempts=5,last_error='FIXTURE_FAILURE' WHERE event_id=?",(event.event_id,))
        self.db.commit()
        return event

    def test_scoped_metadata_listing_never_returns_payload(self):
        event=self.make_dead_letter()
        items=self.service.list_dead_letters(actor(),scope=self.scope)
        self.assertEqual(len(items),1)
        self.assertEqual(items[0].event_id,event.event_id)
        self.assertEqual(self.authorizer.calls[-1][1],"operations.outbox.dead_letter.read")
        self.assertFalse(hasattr(items[0],"payload"))

    def test_operator_replay_preserves_event_id_and_worker_creates_one_incident(self):
        event=self.make_dead_letter()
        replayed=self.service.replay(actor(),event.event_id,scope=self.scope,
            reason="Root cause fixed and reviewed",correlation_id="operator-corr-1")
        self.assertEqual(replayed.replay_count,1)
        delivery=self.outbox.get(event.event_id)
        self.assertEqual(delivery.status,EventStatus.PENDING)
        self.assertEqual(delivery.attempts,0)
        self.assertEqual(self.repository.replay_count(event.event_id),1)
        result=self.worker.process_once(limit=5)
        self.assertEqual((result.acknowledged,result.dead_lettered),(1,0))
        self.assertEqual(len(self.incidents.list_active(business_id="BUS-001")),1)
        with self.assertRaises(DeadLetterGovernanceError):
            self.service.replay(actor(),event.event_id,scope=self.scope,
                reason="Replay acknowledged event",correlation_id="operator-corr-2")

    def test_denial_wrong_scope_and_unsupported_event_fail_closed(self):
        event=self.make_dead_letter()
        self.authorizer.denied=True
        with self.assertRaises(PermissionError):
            self.service.list_dead_letters(actor(),scope=self.scope)
        self.authorizer.denied=False
        wrong=Scope("GROUP-OTHER",company_id="COMP-OTHER",business_id="BUS-001")
        with self.assertRaises(DeadLetterGovernanceError):
            self.service.replay(actor(),event.event_id,scope=wrong,
                reason="Wrong scope",correlation_id="corr")
        bad=self.make_dead_letter(self.envelope("evt-unsupported","other.event"))
        with self.assertRaises(DeadLetterGovernanceError):
            self.service.replay(actor(),bad.event_id,scope=self.scope,
                reason="Unsupported event",correlation_id="corr")

    def test_replay_requires_reason_and_is_bounded(self):
        event=self.make_dead_letter()
        with self.assertRaises(ValueError):
            self.service.replay(actor(),event.event_id,scope=self.scope,
                reason=" ",correlation_id="corr")
        for count in range(1,MAX_REPLAYS+1):
            self.db.execute("UPDATE platform_event_outbox SET status='DEAD_LETTER' WHERE event_id=?",(event.event_id,))
            self.db.commit()
            self.service.replay(actor(),event.event_id,scope=self.scope,
                reason="Reviewed retry",correlation_id=f"corr-{count}")
        self.db.execute("UPDATE platform_event_outbox SET status='DEAD_LETTER' WHERE event_id=?",(event.event_id,))
        self.db.commit()
        with self.assertRaises(DeadLetterGovernanceError):
            self.service.replay(actor(),event.event_id,scope=self.scope,
                reason="Exceeded retries",correlation_id="corr-final")


    def test_handler_rolls_back_incident_inbox_and_notification_on_base_exception(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleNotifications:
            def __init__(self, connection):
                self.db = connection
                self.fail_after_write = True

            def create_incident_notification(self, *, source_event_id, business_id,
                                             group_id, company_id, incident_id, created_at):
                self.db.execute(
                    "INSERT INTO test_incident_notifications VALUES (?,?,?)",
                    (source_event_id, business_id, incident_id),
                )
                if self.fail_after_write:
                    self.fail_after_write = False
                    raise SimulatedCancellation("cancel notification append")

        db = sqlite3.connect(":memory:")
        try:
            incidents = SQLiteIncidentRegistry(db)
            inbox = SQLiteSLABreachIncidentInbox(db)
            db.execute(
                """CREATE TABLE test_incident_notifications (
                    event_id TEXT PRIMARY KEY, business_id TEXT NOT NULL,
                    incident_id TEXT NOT NULL)"""
            )
            db.commit()
            notifications = InterruptibleNotifications(db)
            handler = SLABreachIncidentEventHandler(
                incidents=incidents, inbox=inbox, connection=db,
                clock=lambda: self.now.isoformat(), notifications=notifications,
            )
            event = self.envelope("evt-cancel-handler")

            with self.assertRaisesRegex(SimulatedCancellation, "notification append"):
                handler.handle(event)

            self.assertFalse(db.in_transaction)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM platform_incident_events").fetchone()[0], 0)
            self.assertFalse(inbox.has(event.event_id))
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM test_incident_notifications").fetchone()[0],
                0,
            )

            incident_id = handler.handle(event)
            self.assertEqual(incident_id, "INC-SLA-SLA-001")
            self.assertFalse(db.in_transaction)
            self.assertTrue(inbox.has(event.event_id))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 1)
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM test_incident_notifications").fetchone()[0],
                1,
            )
        finally:
            db.close()

    def test_dead_letter_replay_rolls_back_outbox_and_action_on_base_exception(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            cancel_action_insert = False

            def execute(self, sql, parameters=()):
                if self.cancel_action_insert and "INSERT INTO platform_dead_letter_operator_actions" in sql:
                    self.cancel_action_insert = False
                    raise SimulatedCancellation("cancel replay action append")
                return super().execute(sql, parameters)

        db = sqlite3.connect(":memory:", factory=InterruptibleConnection)
        try:
            outbox = SQLiteEventOutbox(db, max_attempts=1, base_backoff_seconds=0)
            SQLiteIncidentRegistry(db)
            SQLiteSLABreachIncidentInbox(db)
            repository = SQLiteDeadLetterGovernanceRepository(db)
            service = SLAIncidentDeadLetterGovernanceService(
                connection=db, context_verifier=ContextVerifier(),
                authorizer=Authorizer(), repository=repository,
                clock=lambda: self.now.isoformat(),
            )
            event = self.envelope("evt-cancel-replay")
            outbox.publish(event, idempotency_key="key-"+event.event_id)
            db.execute(
                """UPDATE platform_event_outbox SET status='DEAD_LETTER',
                attempts=5,last_error='FIXTURE_FAILURE' WHERE event_id=?""",
                (event.event_id,),
            )
            db.commit()
            db.cancel_action_insert = True

            with self.assertRaisesRegex(SimulatedCancellation, "replay action append"):
                service.replay(
                    actor(), event.event_id, scope=self.scope,
                    reason="Reviewed replay", correlation_id="operator-cancel-1",
                )

            self.assertFalse(db.in_transaction)
            delivery = outbox.get(event.event_id)
            self.assertEqual(delivery.status, EventStatus.DEAD_LETTER)
            self.assertEqual(delivery.attempts, 5)
            self.assertEqual(delivery.last_error, "FIXTURE_FAILURE")
            self.assertEqual(repository.replay_count(event.event_id), 0)

            replayed = service.replay(
                actor(), event.event_id, scope=self.scope,
                reason="Reviewed replay after cancellation", correlation_id="operator-retry-1",
            )
            self.assertEqual(replayed.replay_count, 1)
            self.assertEqual(outbox.get(event.event_id).status, EventStatus.PENDING)
            self.assertEqual(repository.replay_count(event.event_id), 1)
            self.assertFalse(db.in_transaction)
        finally:
            db.close()


MAX_REPLAYS=2


if __name__=="__main__": unittest.main()
