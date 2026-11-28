import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.events import SQLiteEventOutbox
from ai_group_platform.incidents import SQLiteIncidentRegistry, IncidentStatus, IncidentSeverity
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks.sla_models import SLAProfile
from group_operating_systems.tasks.sla_repository import SQLiteSLARepository
from group_operating_systems.tasks.sla_service import TaskSLAApplicationService
from group_operating_systems.tasks.sla_incident_linkage import (
    SQLiteSLABreachIncidentInbox, SLABreachIncidentEventHandler,
    SLABreachIncidentLinkError,
)


def actor(employee, principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal, employee_id=employee,
            issuer="https://synthetic.invalid", subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture", expires_at=1795860000,
        session_id="session:"+employee)


class Context:
    def verify(self, context): return context


class Authorizer:
    def require_scope(self, employee, permission, scope): return None


class Approval:
    def verify_approved_request(self, ref, *, task_id, scope): return True


class TaskVerifier:
    def verify_active_task(self, task_id, *, service_id, scope): return True


class Evidence:
    def verify_sla_breach(self, ref, *, task_id, scope): return ref.startswith("fixture://breach/")
    def verify_task_completion(self, ref, *, task_id, scope): return True


class Audit:
    def __init__(self): self.events=[]
    def record_sla_event(self, **event): self.events.append(event)
    def record_sla_profile_event(self, **event): self.events.append(event)
    def record_sla_report_read(self, **event): self.events.append(event)


class SLABreachIncidentLinkageTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001",company_id="COMP-001",business_id="BUS-001")
        self.repo=SQLiteSLARepository(self.db)
        self.outbox=SQLiteEventOutbox(self.db)
        self.audit=Audit()
        self.now="2026-11-28T10:00:00+00:00"
        self.service=TaskSLAApplicationService(
            context_verifier=Context(),authorizer=Authorizer(),approval_verifier=Approval(),
            task_verifier=TaskVerifier(),evidence_verifier=Evidence(),repository=self.repo,
            audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in (
                "sla.profile.create","sla.task.start","sla.task.breach","sla.task.complete","sla.report.read")},
            clock=lambda:self.now,event_outbox=self.outbox)
        profile=SLAProfile("PROFILE-001",self.scope,"OPS-SVC-001","high",30,60,
            "EMP-OWNER","2026-11-28T09:00:00+00:00","APPROVAL-001")
        self.service.create_profile(actor("EMP-OWNER","owner"),profile,correlation_id="c1")
        self.service.start_task(actor("EMP-OPS","ops"),sla_id="SLA-INC-001",
            task_id="TASK-INC-001",service_id="OPS-SVC-001",priority="high",
            scope=self.scope,correlation_id="c2")
        self.now="2026-11-28T10:31:00+00:00"

    def tearDown(self): self.db.close()

    def handler(self):
        incidents=SQLiteIncidentRegistry(self.db)
        inbox=SQLiteSLABreachIncidentInbox(self.db)
        return SLABreachIncidentEventHandler(incidents=incidents,inbox=inbox,
            connection=self.db,clock=lambda:"2026-11-28T10:32:00+00:00"),incidents

    def test_confirmed_breach_and_outbox_are_atomic_then_incident_link_is_idempotent(self):
        breached=self.service.mark_breached(actor("EMP-OPS","ops"),"SLA-INC-001",
            evidence_ref="fixture://breach/001",correlation_id="breach-correlation")
        self.assertEqual(breached.status.value,"breached")
        rows=self.db.execute("SELECT event_id FROM platform_event_outbox").fetchall()
        self.assertEqual(len(rows),1)
        delivery=self.outbox.get(rows[0][0])
        handler,incidents=self.handler()
        incident_id=handler.handle(delivery.envelope)
        self.assertEqual(incident_id,"INC-SLA-SLA-INC-001")
        incident=incidents.get(incident_id,business_id="BUS-001")
        self.assertEqual(incident.severity,IncidentSeverity.HIGH)
        self.assertEqual(incident.status,IncidentStatus.OPEN)
        self.assertEqual(handler.handle(delivery.envelope),incident_id)
        self.assertEqual(len(incidents.list_active(business_id="BUS-001")),1)
        self.assertEqual(len(incidents.history(incident_id,business_id="BUS-001")),1)

    def test_wrong_business_or_missing_evidence_is_rejected(self):
        self.service.mark_breached(actor("EMP-OPS","ops"),"SLA-INC-001",
            evidence_ref="fixture://breach/002",correlation_id="breach-correlation")
        delivery=self.outbox.claim(now=datetime(2026,11,28,10,32,tzinfo=timezone.utc))[0]
        handler,_=self.handler()
        from dataclasses import replace
        wrong=replace(delivery.envelope,business_id="BUS-OTHER")
        with self.assertRaises(SLABreachIncidentLinkError):
            handler.handle(wrong)
        payload=dict(delivery.envelope.payload); payload["evidence_refs"]=[]
        bad=replace(delivery.envelope,payload=payload)
        with self.assertRaises(SLABreachIncidentLinkError):
            handler.handle(bad)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM operations_sla_incident_inbox").fetchone()[0],0)

    def test_outbox_failure_rolls_back_sla_breach_and_audit(self):
        class BrokenOutbox:
            db=None
            def publish(self,*args,**kwargs): raise RuntimeError("synthetic publish failure")
        broken=BrokenOutbox(); broken.db=self.db
        self.service.event_outbox=broken
        with self.assertRaisesRegex(RuntimeError,"synthetic publish failure"):
            self.service.mark_breached(actor("EMP-OPS","ops"),"SLA-INC-001",
                evidence_ref="fixture://breach/003",correlation_id="breach-failure")
        self.assertEqual(self.repo.get_record("SLA-INC-001").status.value,"on_track")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0],0)


if __name__=="__main__": unittest.main()
