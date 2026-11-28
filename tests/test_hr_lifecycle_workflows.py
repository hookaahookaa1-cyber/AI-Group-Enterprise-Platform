"""Prepared final-batch acceptance tests for D09 HR lifecycle and learning."""
import sqlite3
import unittest
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.hr.models import (
    CapacitySnapshot,EmploymentStatus,HumanTalentProfile,
)
from group_operating_systems.hr.repository import SQLiteHumanTalentProfileRepository
from group_operating_systems.hr.lifecycle_models import (
    OnboardingRecord,OffboardingRecord,TrainingAssignment,TrainingAssignmentStatus,
    PerformanceReviewRecord,PerformanceReviewStatus,HRLifecycleStatus,
)
from group_operating_systems.hr.lifecycle_repository import SQLiteHRLifecycleRepository
from group_operating_systems.hr.lifecycle_service import HRLifecycleApplicationService,HRLifecycleServiceError


def _actor(employee,principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal,employee_id=employee,
            issuer="https://synthetic.invalid",subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",expires_at=1795860000,
        session_id="session:"+employee)


def _profile(employee,status):
    return HumanTalentProfile(employee,Scope("GROUP-001"),status,(),(),(),
        CapacitySnapshot("2026-11-28T00:00:00+00:00","2026-12-05T00:00:00+00:00",
            40,0,0,"2026-11-28T10:00:00+00:00"),
        version=1,updated_at="2026-11-28T10:00:00+00:00")


class _Context:
    def verify(self,context): return context


class _Authorizer:
    def require_scope(self,employee,permission,scope):
        if not employee or not permission or not isinstance(scope,Scope): raise PermissionError("denied")


class _Directory:
    def employee_exists(self,employee_id,*,group_id):
        return employee_id in {"EMP-101","EMP-102"} and group_id=="GROUP-001"


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope): return ref=="APR-OWNER-"+task_id


class _RoleAssignments:
    def verify_proposed_assignment(self,employee,role_ref,*,scope): return role_ref=="ROLE-001"
    def has_active_assignment(self,employee,role_ref,*,scope): return role_ref=="ROLE-001"


class _AccessLifecycle:
    def verify_onboarding_access_active(self,employee,role_ref,*,scope): return True
    def verify_assets_returned(self,ref,*,employee_id,scope): return ref.startswith("fixture://assets/")
    def verify_access_revoked(self,ref,*,employee_id,scope): return ref.startswith("fixture://access-revoked/")
    def verify_role_revoked(self,ref,*,employee_id,scope): return ref.startswith("fixture://role-revoked/")
    def verify_sessions_invalidated(self,ref,*,employee_id,scope): return ref.startswith("fixture://sessions-invalidated/")


class _LegalHold:
    def is_legal_hold_clear(self,employee,*,scope): return True


class _Evidence:
    def verify_identity_evidence(self,ref,*,employee_id,scope): return ref.startswith("fixture://identity/")
    def verify_onboarding_checklist(self,refs,*,employee_id,scope): return bool(refs)
    def verify_onboarding_completion(self,refs,*,employee_id,scope): return bool(refs)
    def verify_training_completion(self,refs,*,employee_id,course_ref,scope): return bool(refs)
    def verify_training_assessment(self,refs,*,employee_id,competency_id,scope): return bool(refs)
    def verify_training_expiry(self,expires_at,*,completion_evidence_refs,scope): return expires_at.startswith("2027-")
    def verify_performance_evidence(self,refs,*,employee_id,scope): return bool(refs)
    def verify_performance_review_artifacts(self,summary,development,*,scope,employee_id): return summary.startswith("fixture://") and development.startswith("fixture://")
    def verify_employee_response(self,ref,*,employee_id,review_id,scope): return ref.startswith("fixture://employee-response/")


class _TrainingAssessor:
    def is_qualified_assessor(self,employee,*,competency_id,scope): return employee=="EMP-ASSESSOR"


class _PerformanceReviewer:
    def is_qualified_reviewer(self,employee,*,scope): return employee=="EMP-MANAGER"


class _Audit:
    def __init__(self): self.events=[]
    def record_hr_lifecycle_event(self,**event): self.events.append(event)
    def record_hr_lifecycle_read(self,**event): self.events.append(event)


class HRLifecycleAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001")
        self.profiles=SQLiteHumanTalentProfileRepository(self.db)
        self.records=SQLiteHRLifecycleRepository(self.db)
        self.profiles.create(_profile("EMP-101",EmploymentStatus.INACTIVE))
        self.profiles.create(_profile("EMP-102",EmploymentStatus.ACTIVE))
        self.audit=_Audit()
        self.service=HRLifecycleApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),employee_directory=_Directory(),
            approval_verifier=_Approval(),role_assignment_verifier=_RoleAssignments(),
            access_lifecycle_verifier=_AccessLifecycle(),legal_hold_verifier=_LegalHold(),
            evidence_verifier=_Evidence(),training_assessor=_TrainingAssessor(),
            performance_reviewer=_PerformanceReviewer(),profile_repository=self.profiles,
            lifecycle_repository=self.records,audit_sink=self.audit,
            transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in (
                "onboarding.create","onboarding.submit","onboarding.approve","onboarding.complete",
                "offboarding.create","offboarding.submit","offboarding.approve","offboarding.complete",
                "training.assign","training.complete","training.verify",
                "performance.create","performance.submit","performance.review","performance.respond",
                "hr.lifecycle.read")},
            clock=lambda:"2026-11-28T15:00:00+00:00")

    def tearDown(self): self.db.close()

    def test_training_verification_is_independent_and_updates_talent_profile(self):
        assignment=TrainingAssignment("TRAIN-001","EMP-101",self.scope,"workplace_safety",
            "COURSE-001","Approved provider","2026-12-10T00:00:00Z","EMP-HR",
            "2026-11-28T10:00:00Z","2027-11-28")
        self.service.assign_training(_actor("EMP-HR","p-hr"),assignment,correlation_id="c1")
        completed=self.service.record_training_completion(_actor("EMP-101","p-101"),"TRAIN-001",
            completion_evidence_refs=("fixture://training/certificate/1",),correlation_id="c2")
        self.assertEqual(completed.status,TrainingAssignmentStatus.COMPLETED)
        with self.assertRaises(HRLifecycleServiceError):
            self.service.verify_training(_actor("EMP-101","p-101"),"TRAIN-001",correlation_id="c3")
        verified=self.service.verify_training(_actor("EMP-ASSESSOR","p-assessor"),"TRAIN-001",
            expires_at="2027-12-31T00:00:00Z",correlation_id="c4")
        self.assertEqual(verified.status,TrainingAssignmentStatus.VERIFIED)
        profile=self.profiles.get("EMP-101")
        self.assertEqual(profile.training[0].training_ref,"TRAIN-001")
        self.assertEqual(profile.training[0].status.value,"verified")

    def test_onboarding_requires_training_role_access_and_owner_approval(self):
        assignment=TrainingAssignment("TRAIN-001","EMP-101",self.scope,"workplace_safety",
            "COURSE-001","Approved provider","2026-12-10T00:00:00Z","EMP-HR",
            "2026-11-28T10:00:00Z","2027-11-28")
        self.service.assign_training(_actor("EMP-HR","p-hr"),assignment,correlation_id="c1")
        self.service.record_training_completion(_actor("EMP-101","p-101"),"TRAIN-001",
            completion_evidence_refs=("fixture://training/certificate/1",),correlation_id="c2")
        self.service.verify_training(_actor("EMP-ASSESSOR","p-assessor"),"TRAIN-001",correlation_id="c3")
        onboarding=OnboardingRecord("ONB-001","EMP-101",self.scope,"2026-12-01T09:00:00Z",
            "ROLE-001","EMP-MANAGER","fixture://identity/EMP-101",
            ("TRAIN-001",),("fixture://onboarding/checklist/1",),"EMP-HR",
            "2026-11-28T10:00:00Z","2027-11-28")
        self.service.create_onboarding(_actor("EMP-HR","p-hr"),onboarding,correlation_id="c4")
        pending=self.service.submit_onboarding(_actor("EMP-HR","p-hr"),"ONB-001",
            approval_request_id="APR-OWNER-ONB-001",expected_version=1,correlation_id="c5")
        approved=self.service.approve_onboarding(_actor("EMP-OWNER","p-owner"),"ONB-001",
            approval_ref="APR-OWNER-ONB-001",correlation_id="c6")
        self.assertEqual(approved.status,HRLifecycleStatus.APPROVED)
        completed=self.service.complete_onboarding(_actor("EMP-HR","p-hr"),"ONB-001",
            completion_evidence_refs=("fixture://onboarding/completed/1",),correlation_id="c7")
        self.assertEqual(completed.status,HRLifecycleStatus.COMPLETED)
        self.assertEqual(self.profiles.get("EMP-101").employment_status,EmploymentStatus.ACTIVE)

    def test_offboarding_requires_owner_approval_and_all_access_closure_evidence(self):
        record=OffboardingRecord("OFF-001","EMP-102",self.scope,"2026-12-01T00:00:00Z",
            "employment_end","EMP-HR","2026-11-28T10:00:00Z","2027-11-28")
        self.service.create_offboarding(_actor("EMP-HR","p-hr"),record,correlation_id="c8")
        self.service.submit_offboarding(_actor("EMP-HR","p-hr"),"OFF-001",
            approval_request_id="APR-OWNER-OFF-001",expected_version=1,correlation_id="c9")
        self.service.approve_offboarding(_actor("EMP-OWNER","p-owner"),"OFF-001",
            approval_ref="APR-OWNER-OFF-001",correlation_id="c10")
        with self.assertRaises(HRLifecycleServiceError):
            self.service.complete_offboarding(_actor("EMP-HR","p-hr"),"OFF-001",
                asset_return_evidence_ref="bad",access_revocation_ref="bad",role_revocation_ref="bad",
                session_invalidation_ref="bad",correlation_id="c11")
        completed=self.service.complete_offboarding(_actor("EMP-HR","p-hr"),"OFF-001",
            asset_return_evidence_ref="fixture://assets/returned/1",
            access_revocation_ref="fixture://access-revoked/1",
            role_revocation_ref="fixture://role-revoked/1",
            session_invalidation_ref="fixture://sessions-invalidated/1",correlation_id="c12")
        self.assertEqual(completed.status,HRLifecycleStatus.COMPLETED)
        self.assertEqual(self.profiles.get("EMP-102").employment_status,EmploymentStatus.TERMINATED)

    def test_performance_review_requires_independent_review_and_employee_response(self):
        review=PerformanceReviewRecord("PR-001","EMP-102",self.scope,
            "2026-10-01T00:00:00Z","2026-10-31T23:59:00Z",
            ("objective://quality/1",),("fixture://performance/metric/1",),
            "fixture://performance/findings/1","fixture://development/plan/1",
            "EMP-HR","2026-11-28T10:00:00Z","2027-11-28")
        self.service.create_performance_review(_actor("EMP-HR","p-hr"),review,correlation_id="c13")
        self.service.submit_performance_review(_actor("EMP-HR","p-hr"),"PR-001",
            expected_version=1,correlation_id="c14")
        with self.assertRaises(HRLifecycleServiceError):
            self.service.review_performance(_actor("EMP-102","p-102"),"PR-001",correlation_id="c15")
        reviewed=self.service.review_performance(_actor("EMP-MANAGER","p-manager"),"PR-001",correlation_id="c16")
        self.assertEqual(reviewed.status,PerformanceReviewStatus.REVIEWED)
        disputed=self.service.respond_to_performance_review(_actor("EMP-102","p-102"),"PR-001",
            dispute=True,response_evidence_ref="fixture://employee-response/PR-001",correlation_id="c17")
        self.assertEqual(disputed.status,PerformanceReviewStatus.DISPUTED)

    def test_hr_workflow_repository_does_not_leak_between_business_scopes(self):
        other_scope=Scope("GROUP-002")
        assignment=TrainingAssignment("TRAIN-OTHER","EMP-101",other_scope,"safety",
            "COURSE-OTHER","Provider","2026-12-10T00:00:00Z","EMP-HR",
            "2026-11-28T10:00:00Z","2027-11-28")
        self.records.create("training",assignment)
        self.assertEqual(self.records.list_for_employee("training","EMP-101",scope=self.scope),())
        self.assertEqual(self.records.list_for_employee("training","EMP-101",scope=other_scope),(assignment,))

    def test_hr_workflow_reads_are_group_scoped_and_purpose_audited(self):
        records=self.service.list_employee_workflows(_actor("EMP-HR","p-hr"),"EMP-102",self.scope,
            record_type="performance_review",purpose="annual_review",correlation_id="c18")
        self.assertEqual(records,())
        self.assertEqual(self.audit.events[-1]["purpose"],"annual_review")


    def test_onboarding_and_offboarding_default_to_egypt_jurisdiction(self):
        from group_operating_systems.hr.lifecycle_models import OnboardingRecord, OffboardingRecord
        onboarding=OnboardingRecord("ONB-EG","EMP-101",self.scope,"2026-12-01",
            "ROLE-001","EMP-MANAGER","fixture://identity",(),(),"EMP-HR",
            "2026-11-28T10:00:00Z","2027-11-28")
        offboarding=OffboardingRecord("OFF-EG","EMP-101",self.scope,"2026-12-01",
            "resignation","EMP-HR","2026-11-28T10:00:00Z","2027-11-28")
        self.assertEqual(onboarding.jurisdiction_context.country_codes,("EG",))
        self.assertEqual(offboarding.jurisdiction_context.country_codes,("EG",))


if __name__=="__main__":
    unittest.main()
