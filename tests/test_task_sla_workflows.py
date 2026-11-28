"""Prepared final-batch acceptance tests for D01 task SLA controls."""
import sqlite3
import unittest
from decimal import Decimal
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.tasks.sla_models import SLAProfile,SLAStatus
from group_operating_systems.tasks.sla_repository import SQLiteSLARepository
from group_operating_systems.tasks.sla_service import TaskSLAApplicationService,SLAServiceError


def _actor(employee,principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal,employee_id=employee,
            issuer="https://synthetic.invalid",subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",expires_at=1795860000,
        session_id="session:"+employee)


class _Context:
    def verify(self,context): return context


class _Authorizer:
    def require_scope(self,employee,permission,scope): return None


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope): return ref=="APR-OWNER-"+task_id


class _TaskVerifier:
    def verify_active_task(self,task_id,*,service_id,scope):
        return task_id.startswith("TASK-") and service_id=="OPS-SVC-001" and scope.business_id=="BUS-001"


class _Evidence:
    def verify_sla_breach(self,ref,*,task_id,scope): return ref.startswith("fixture://sla-breach/")
    def verify_task_completion(self,ref,*,task_id,scope): return ref.startswith("fixture://task-completed/")


class _Audit:
    def __init__(self): self.events=[]
    def record_sla_event(self,**event): self.events.append(event)
    def record_sla_profile_event(self,**event): self.events.append(event)
    def record_sla_report_read(self,**event): self.events.append(event)


class SLAOperatingAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001",company_id="COMP-001",business_id="BUS-001")
        self.repo=SQLiteSLARepository(self.db)
        self.audit=_Audit()
        self.now="2026-11-28T10:00:00+00:00"
        self.service=TaskSLAApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),approval_verifier=_Approval(),
            task_verifier=_TaskVerifier(),evidence_verifier=_Evidence(),repository=self.repo,
            audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in (
                "sla.profile.create","sla.task.start","sla.task.breach","sla.task.complete","sla.report.read")},
            clock=lambda:self.now)

    def tearDown(self): self.db.close()

    def prepare_profile(self):
        profile=SLAProfile("SLA-PROFILE-001",self.scope,"OPS-SVC-001","normal",60,120,
            "EMP-OWNER","2026-11-28T09:00:00Z","APR-OWNER-SLA-PROFILE-001")
        self.service.create_profile(_actor("EMP-OWNER","p-owner"),profile,correlation_id="s1")

    def test_sla_breach_completion_and_service_report_are_evidence_backed(self):
        self.prepare_profile()
        record=self.service.start_task(_actor("EMP-OPS","p-ops"),sla_id="SLA-001",
            task_id="TASK-001",service_id="OPS-SVC-001",priority="normal",
            scope=self.scope,correlation_id="s2")
        self.assertEqual(record.status,SLAStatus.ON_TRACK)
        self.now="2026-11-28T11:05:00+00:00"
        breached=self.service.mark_breached(_actor("EMP-OPS","p-ops"),"SLA-001",
            evidence_ref="fixture://sla-breach/001",correlation_id="s3")
        self.assertEqual(breached.status,SLAStatus.BREACHED)
        self.now="2026-11-28T11:10:00+00:00"
        completed=self.service.complete_task(_actor("EMP-OPS","p-ops"),"SLA-001",
            completion_evidence_ref="fixture://task-completed/001",correlation_id="s4")
        self.assertEqual(completed.status,SLAStatus.COMPLETED_LATE)
        report=self.service.report(_actor("EMP-OWNER","p-owner"),self.scope,"OPS-SVC-001",
            period_start="2026-11-28",period_end="2026-11-28",correlation_id="s5")
        self.assertEqual(report.total_tasks,1)
        self.assertEqual(report.completed_late,1)
        self.assertEqual(report.open_breaches,0)
        self.assertEqual(report.average_resolution_minutes,Decimal("70.0"))

    def test_sla_cannot_start_for_unknown_service_or_scope(self):
        self.prepare_profile()
        with self.assertRaises(SLAServiceError):
            self.service.start_task(_actor("EMP-OPS","p-ops"),sla_id="SLA-002",
                task_id="TASK-002",service_id="UNKNOWN",priority="normal",
                scope=self.scope,correlation_id="s6")

    def test_due_queue_is_exact_scope_read_only_and_does_not_auto_breach(self):
        self.prepare_profile()
        record=self.service.start_task(_actor("EMP-OPS","p-ops"),sla_id="SLA-DUE",
            task_id="TASK-DUE",service_id="OPS-SVC-001",priority="normal",
            scope=self.scope,correlation_id="due-start")
        self.now="2026-11-28T11:05:00+00:00"
        queue=self.service.due_queue(_actor("EMP-OWNER","p-owner"),self.scope,
            "OPS-SVC-001",correlation_id="due-read")
        self.assertEqual(tuple(x.sla_id for x in queue),("SLA-DUE",))
        self.assertEqual(self.repo.get_record("SLA-DUE").status,SLAStatus.ON_TRACK)
        report=self.service.report(_actor("EMP-OWNER","p-owner"),self.scope,"OPS-SVC-001",
            period_start="2026-11-28",period_end="2026-11-28",correlation_id="due-report")
        self.assertEqual(report.overdue_unconfirmed,1)
        self.assertEqual(report.open_breaches,0)

    def test_due_queue_does_not_return_another_business_scope(self):
        self.prepare_profile()
        self.service.start_task(_actor("EMP-OPS","p-ops"),sla_id="SLA-OWN",
            task_id="TASK-OWN",service_id="OPS-SVC-001",priority="normal",
            scope=self.scope,correlation_id="scope-start")
        other=Scope("GROUP-001",company_id="COMP-001",business_id="BUS-002")
        self.now="2026-11-28T12:05:00+00:00"
        self.assertEqual(self.service.due_queue(_actor("EMP-OWNER","p-owner"),other,
            "OPS-SVC-001",correlation_id="scope-read"),())


if __name__=="__main__":
    unittest.main()
