import sqlite3
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks.sla_models import TaskSLARecord, SLAStatus
from group_operating_systems.tasks.sla_repository import SQLiteSLARepository
from group_operating_systems.tasks.sla_clock import (
    SQLiteSLAPauseIntervalRepository, SLATaskClockControlService,
    SLAClockControlError, SLAClockControlConflict,
)


def actor(employee="EMP-OPS", principal="principal:ops"):
    return TrustedRequestContext(
        TrustedPrincipal(principal, employee, "https://identity.example", principal),
        "2026-11-28T10:00:00+00:00", "verified_external_credential",
    )


class ContextVerifier:
    def verify(self, context): return context


class Authorizer:
    def __init__(self, denied=False): self.denied=denied; self.calls=[]
    def require_scope(self, employee, permission, scope):
        self.calls.append((employee,permission,scope))
        if self.denied: raise PermissionError("denied")


class Audit:
    def __init__(self): self.events=[]
    def record_sla_clock_event(self, **event): self.events.append(event)


class SLATaskClockControlTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001",company_id="COMP-001",business_id="BUS-001")
        self.repository=SQLiteSLARepository(self.db)
        self.intervals=SQLiteSLAPauseIntervalRepository(self.db)
        self.repository.create_record(TaskSLARecord(
            "SLA-PAUSE-001","TASK-PAUSE-001",self.scope,"OPS-SVC-001","HIGH",
            "2026-11-28T10:00:00+00:00","2026-11-28T10:30:00+00:00",
            "2026-11-28T11:00:00+00:00"))
        self.db.commit()
        self.authorizer=Authorizer()
        self.audit=Audit()
        self.now="2026-11-28T10:10:00+00:00"
        self.service=SLATaskClockControlService(
            context_verifier=ContextVerifier(),authorizer=self.authorizer,
            repository=self.repository,interval_repository=self.intervals,
            audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={"pause":"sla.task.pause","resume":"sla.task.resume"},
            clock=lambda:self.now)

    def tearDown(self): self.db.close()

    def test_pause_resume_preserves_history_and_shifts_effective_due_times(self):
        paused=self.service.pause(actor(),"SLA-PAUSE-001",reason="Approved maintenance",
            idempotency_key="pause-key-1",correlation_id="corr-pause")
        self.assertEqual(paused.status,SLAStatus.PAUSED)
        self.assertEqual(self.repository.list_due_for_service(
            self.scope,"OPS-SVC-001",as_of="2026-11-28T12:00:00+00:00"),())
        self.assertEqual(self.service.pause(actor(),"SLA-PAUSE-001",reason="Approved maintenance",
            idempotency_key="pause-key-1",correlation_id="corr-pause"),paused)
        self.now="2026-11-28T10:30:00+00:00"
        resumed=self.service.resume(actor(),"SLA-PAUSE-001",reason="Maintenance completed",
            idempotency_key="resume-key-1",correlation_id="corr-resume")
        self.assertEqual(resumed.status,SLAStatus.ON_TRACK)
        self.assertEqual(resumed.paused_minutes,20)
        interval=self.intervals.get_by_pause_key("pause-key-1")
        self.assertEqual(interval.resumed_at,self.now)
        self.assertEqual(interval.resume_reason,"Maintenance completed")
        self.assertEqual(self.service.resume(actor(),"SLA-PAUSE-001",reason="Maintenance completed",
            idempotency_key="resume-key-1",correlation_id="corr-resume"),resumed)
        self.assertEqual(self.repository.list_due_for_service(
            self.scope,"OPS-SVC-001",as_of="2026-11-28T10:49:00+00:00"),())
        self.assertEqual(len(self.repository.list_due_for_service(
            self.scope,"OPS-SVC-001",as_of="2026-11-28T10:51:00+00:00")),1)
        self.assertEqual([x["action"] for x in self.audit.events],
                         ["sla.clock.paused","sla.clock.resumed"])

    def test_exact_scope_permission_and_transition_rules_fail_closed(self):
        self.authorizer.denied=True
        with self.assertRaises(PermissionError):
            self.service.pause(actor(),"SLA-PAUSE-001",reason="Maintenance",
                idempotency_key="pause-denied",correlation_id="corr")
        self.authorizer.denied=False
        with self.assertRaises(SLAClockControlError):
            self.service.resume(actor(),"SLA-PAUSE-001",reason="Not paused",
                idempotency_key="resume-early",correlation_id="corr")
        self.service.pause(actor(),"SLA-PAUSE-001",reason="Maintenance",
            idempotency_key="pause-ok",correlation_id="corr")
        with self.assertRaises(SLAClockControlError):
            self.service.pause(actor(),"SLA-PAUSE-001",reason="Duplicate different key",
                idempotency_key="pause-second",correlation_id="corr")

    def test_naive_clock_and_resume_before_pause_are_rejected(self):
        self.service.clock=lambda:"2026-11-28T10:11:00"
        with self.assertRaises(SLAClockControlError):
            self.service.pause(actor(),"SLA-PAUSE-001",reason="Maintenance",
                idempotency_key="pause-naive",correlation_id="corr")
        self.service.clock=lambda:"2026-11-28T10:10:00+00:00"
        self.service.pause(actor(),"SLA-PAUSE-001",reason="Maintenance",
            idempotency_key="pause-time",correlation_id="corr")
        self.service.clock=lambda:"2026-11-28T10:09:00+00:00"
        with self.assertRaises(SLAClockControlError):
            self.service.resume(actor(),"SLA-PAUSE-001",reason="Bad clock",
                idempotency_key="resume-backwards",correlation_id="corr")


if __name__=="__main__":
    unittest.main()
