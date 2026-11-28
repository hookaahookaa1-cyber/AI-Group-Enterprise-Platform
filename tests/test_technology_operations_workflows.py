"""Prepared final-batch acceptance tests for D02 Technology & AI Systems."""
import sqlite3
import unittest
from decimal import Decimal
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.technology.models import (
    TechnologyServiceRecord,TechStatus,ChangeRequestRecord,ChangeStatus,ReleaseRecord,ReleaseStatus,
    IncidentRecord,IncidentSeverity,IncidentStatus,BackupEvidenceRecord,BackupStatus,
    SecurityFindingRecord,SecurityFindingStatus,SLOSnapshotRecord,
)
from group_operating_systems.technology.repository import SQLiteTechnologyRepository
from group_operating_systems.technology.service import TechnologyOperationsApplicationService,TechnologyServiceError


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
    def require_scope(self,employee,permission,scope):
        if not employee or not permission or not isinstance(scope,Scope): raise PermissionError("denied")


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope): return ref=="APR-OWNER-"+task_id


class _Reviewer:
    def is_change_reviewer(self,employee,*,service_id,scope): return employee in {"EMP-REVIEWER","EMP-SECURITY"}
    def is_release_reviewer(self,employee,*,service_id,environment,scope): return employee in {"EMP-REVIEWER","EMP-SECURITY"}


class _Evidence:
    def verify_change_inputs(self,*args,**kwargs): return True
    def verify_change_implementation(self,*args,**kwargs): return True
    def verify_change_result(self,*args,**kwargs): return True
    def verify_incident_mitigation(self,*args,**kwargs): return True
    def verify_incident_recovery(self,*args,**kwargs): return True
    def verify_postmortem(self,*args,**kwargs): return True


class _Release:
    def verify_release_artifact(self,*args,**kwargs): return True
    def verify_deployment_evidence(self,*args,**kwargs): return True
    def verify_post_deployment(self,*args,**kwargs): return True


class _Backup:
    def verify_backup_object(self,*args,**kwargs): return True
    def verify_restore_test(self,*args,**kwargs): return True


class _Security:
    def verify_finding_source(self,*args,**kwargs): return True
    def verify_remediation(self,*args,**kwargs): return True
    def verify_remediation_effectiveness(self,*args,**kwargs): return True


class _SLO:
    def verify_slo_sources(self,*args,**kwargs): return True


class _Audit:
    def __init__(self): self.events=[]
    def record_technology_event(self,**event): self.events.append(event)
    def record_technology_read(self,**event): self.events.append(event)


class TechnologyOperatingAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001")
        self.repo=SQLiteTechnologyRepository(self.db)
        self.audit=_Audit()
        self.service=TechnologyOperationsApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),approval_verifier=_Approval(),
            qualified_reviewer=_Reviewer(),evidence_verifier=_Evidence(),release_verifier=_Release(),
            backup_verifier=_Backup(),security_verifier=_Security(),slo_verifier=_SLO(),
            repository=self.repo,audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in (
                "service.create","service.activate","change.create","change.review","change.approve",
                "change.implement_record","change.verify","release.create","release.review","release.approve",
                "release.deployment_record","release.verify","incident.open","incident.mitigate",
                "incident.recover","incident.close","backup.record","backup.restore_record",
                "security.open","security.remediate","security.verify","security.accept_risk","slo.record",
                "technology.read")},
            clock=lambda:"2026-11-28T15:00:00Z")

    def tearDown(self): self.db.close()

    def prepare_service(self):
        service=TechnologyServiceRecord("TECH-API",self.scope,"Foundation API",
            "Core authenticated application service","EMP-TECH","critical","confidential",
            ("database","secret-gateway"),"runbook://foundation-api",60,15,
            "EMP-TECH","2026-11-28T09:00:00Z")
        self.service.create_service(_actor("EMP-TECH","p-tech"),service,correlation_id="t1")
        active=self.service.activate_service(_actor("EMP-OWNER","p-owner"),"TECH-API",
            approval_ref="APR-OWNER-TECH-API",correlation_id="t2")
        self.assertEqual(active.status,TechStatus.ACTIVE)

    def test_change_and_release_require_review_owner_approval_and_execution_evidence(self):
        self.prepare_service()
        change=ChangeRequestRecord("CHG-001","TECH-API",self.scope,"Rotate internal adapter configuration",
            "medium","fixture://impact/1","fixture://rollback/1",("fixture://tests/1",),
            "fixture://security-review/1","EMP-TECH","2026-11-28T10:00:00Z")
        self.service.create_change(_actor("EMP-TECH","p-tech"),change,correlation_id="t3")
        self.service.review_change(_actor("EMP-REVIEWER","p-review"),"CHG-001",correlation_id="t4")
        self.service.approve_change(_actor("EMP-OWNER","p-owner"),"CHG-001",
            approval_ref="APR-OWNER-CHG-001",correlation_id="t5")
        self.service.record_change_implementation(_actor("EMP-TECH","p-tech"),"CHG-001",
            implementation_evidence_ref="fixture://change/implemented/1",correlation_id="t6")
        verified=self.service.verify_change(_actor("EMP-SECURITY","p-security"),"CHG-001",
            verification_evidence_ref="fixture://change/verified/1",correlation_id="t7")
        self.assertEqual(verified.status,ChangeStatus.VERIFIED)

        release=ReleaseRecord("REL-001","TECH-API",self.scope,"a"*64,"b"*40,"1.2.0",
            "staging",("fixture://ci/test-run/1",),"fixture://security/scan/1",
            "EMP-TECH","2026-11-28T11:00:00Z")
        self.service.create_release(_actor("EMP-TECH","p-tech"),release,correlation_id="t8")
        self.service.review_release(_actor("EMP-REVIEWER","p-review"),"REL-001",correlation_id="t9")
        self.service.approve_release(_actor("EMP-OWNER","p-owner"),"REL-001",
            approval_ref="APR-OWNER-REL-001",correlation_id="t10")
        deployed=self.service.record_deployment(_actor("EMP-DEPLOY","p-deploy"),"REL-001",
            deployment_evidence_ref="fixture://deployment/1",correlation_id="t11")
        self.assertEqual(deployed.status,ReleaseStatus.DEPLOYED)
        verified=self.service.verify_release(_actor("EMP-SECURITY","p-security"),"REL-001",
            verification_evidence_ref="fixture://post-deploy/1",correlation_id="t12")
        self.assertEqual(verified.status,ReleaseStatus.VERIFIED)

    def test_incident_backup_security_and_slo_evidence_lifecycles(self):
        self.prepare_service()
        incident=IncidentRecord("INC-001","TECH-API",self.scope,IncidentSeverity.SEV2,
            "Synthetic API degradation","2026-11-28T12:00:00Z","EMP-TECH","2026-11-28T12:00:00Z")
        self.service.open_incident(_actor("EMP-TECH","p-tech"),incident,correlation_id="t13")
        self.service.record_incident_mitigation(_actor("EMP-OPS","p-ops"),"INC-001",
            evidence_ref="fixture://incident/mitigated/1",correlation_id="t14")
        self.service.record_incident_recovery(_actor("EMP-OPS","p-ops"),"INC-001",
            evidence_ref="fixture://incident/recovered/1",correlation_id="t15")
        closed=self.service.close_incident(_actor("EMP-TECH","p-tech"),"INC-001",
            postmortem_ref="fixture://incident/postmortem/1",correlation_id="t16")
        self.assertEqual(closed.status,IncidentStatus.CLOSED)

        backup=BackupEvidenceRecord("BKP-001","TECH-API",self.scope,"dataset://foundation-db",
            "object://backup/001","c"*64,"fixture://encryption/evidence/1",
            "secret://group/backup-key","2027-11-28","2026-11-28T13:00:00Z")
        self.service.record_backup(_actor("EMP-OPS","p-ops"),backup,correlation_id="t17")
        tested=self.service.record_restore_test(_actor("EMP-SECURITY","p-security"),"BKP-001",
            restore_test_ref="fixture://restore/test/1",correlation_id="t18")
        self.assertEqual(tested.status,BackupStatus.RESTORE_TESTED)

        finding=SecurityFindingRecord("SEC-001","TECH-API","asset://foundation-api",self.scope,
            "high","fixture://scanner/finding/1","Outdated dependency detected",
            "fixture://remediation/plan/1","EMP-SECURITY","2026-11-28T13:00:00Z")
        self.service.open_security_finding(_actor("EMP-SECURITY","p-security"),finding,correlation_id="t19")
        self.service.record_security_remediation(_actor("EMP-TECH","p-tech"),"SEC-001",
            evidence_ref="fixture://remediation/applied/1",correlation_id="t20")
        verified=self.service.verify_security_finding(_actor("EMP-REVIEWER","p-review"),"SEC-001",correlation_id="t21")
        self.assertEqual(verified.status,SecurityFindingStatus.VERIFIED)

        slo=SLOSnapshotRecord("SLO-001","TECH-API",self.scope,"2026-11-01","2026-11-28",
            Decimal("99.95"),Decimal("180"),Decimal("0.05"),
            ("fixture://monitoring/slo/1",),"2026-11-28T14:00:00Z")
        self.service.record_slo(_actor("EMP-OPS","p-ops"),slo,correlation_id="t22")
        records=self.service.list_service_records(_actor("EMP-OWNER","p-owner"),"slo",self.scope,
            purpose="monthly_service_review",correlation_id="t23")
        self.assertEqual(records[0].snapshot_id,"SLO-001")


if __name__=="__main__":
    unittest.main()
