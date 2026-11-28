"""Governed HR onboarding, offboarding, learning and performance workflows."""
from __future__ import annotations
from dataclasses import replace
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from .models import (
    HumanTalentProfile,EmploymentStatus,TrainingEvidence,EvidenceStatus,
)
from .repository import SQLiteHumanTalentProfileRepository
from .lifecycle_models import (
    OnboardingRecord,OffboardingRecord,TrainingAssignment,PerformanceReviewRecord,
    HRLifecycleStatus,TrainingAssignmentStatus,PerformanceReviewStatus,
)
from .lifecycle_repository import SQLiteHRLifecycleRepository


class HRLifecycleServiceError(RuntimeError): pass


class HRLifecycleApplicationService:
    def __init__(self,*,context_verifier,authorizer,employee_directory,approval_verifier,
                 role_assignment_verifier,access_lifecycle_verifier,legal_hold_verifier,
                 evidence_verifier,training_assessor,performance_reviewer,
                 profile_repository:SQLiteHumanTalentProfileRepository,
                 lifecycle_repository:SQLiteHRLifecycleRepository,audit_sink,
                 transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str]):
        required={"onboarding.create","onboarding.submit","onboarding.approve","onboarding.complete",
            "offboarding.create","offboarding.submit","offboarding.approve","offboarding.complete",
            "training.assign","training.complete","training.verify",
            "performance.create","performance.submit","performance.review","performance.respond",
            "hr.lifecycle.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact HR lifecycle permission references are required")
        if profile_repository.connection is not lifecycle_repository.connection:
            raise ValueError("HR profile and lifecycle repositories must share one transaction connection")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.employee_directory=employee_directory; self.approval_verifier=approval_verifier
        self.role_assignment_verifier=role_assignment_verifier
        self.access_lifecycle_verifier=access_lifecycle_verifier
        self.legal_hold_verifier=legal_hold_verifier; self.evidence_verifier=evidence_verifier
        self.training_assessor=training_assessor; self.performance_reviewer=performance_reviewer
        self.profiles=profile_repository; self.records=lifecycle_repository
        self.audit_sink=audit_sink; self.transaction_context=transaction_context
        self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise HRLifecycleServiceError("Trusted HR context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise HRLifecycleServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,record_type,action,correlation_id):
        record_id=(getattr(record,"onboarding_id",None) or getattr(record,"offboarding_id",None)
            or getattr(record,"assignment_id",None) or record.review_id)
        self.audit_sink.record_hr_lifecycle_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,subject_employee_id=record.employee_id,
            scope=record.scope,record_type=record_type,record_id=record_id,
            status=record.status.value,version=record.version,action=action,
            correlation_id=correlation_id)

    def _employee_profile(self,employee_id,scope):
        if not self.employee_directory.employee_exists(employee_id,group_id=scope.group_id):
            raise HRLifecycleServiceError("Employee is not registered in Foundation")
        profile=self.profiles.get(employee_id)
        if profile.scope!=scope: raise HRLifecycleServiceError("Employee profile Group scope mismatch")
        return profile

    def create_onboarding(self,context,record:OnboardingRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"onboarding.create",record.scope)
        if record.created_by!=trusted.principal.employee_id or record.status!=HRLifecycleStatus.DRAFT:
            raise HRLifecycleServiceError("Only the authenticated HR preparer may create Draft onboarding")
        profile=self._employee_profile(record.employee_id,record.scope)
        if profile.employment_status!=EmploymentStatus.INACTIVE:
            raise HRLifecycleServiceError("Onboarding requires an inactive/unprovisioned employee profile")
        if not self.role_assignment_verifier.verify_proposed_assignment(
            record.employee_id,record.role_assignment_ref,scope=record.scope):
            raise HRLifecycleServiceError("Proposed role assignment is not verified")
        if not self.evidence_verifier.verify_identity_evidence(
            record.identity_evidence_ref,employee_id=record.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Employee identity evidence is not verified")
        if not self.evidence_verifier.verify_onboarding_checklist(
            record.checklist_evidence_refs,employee_id=record.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Onboarding checklist evidence is not verified")
        for training_ref in record.required_training_refs:
            assignment=self.records.get("training",training_ref)
            if assignment.employee_id!=record.employee_id or assignment.scope!=record.scope:
                raise HRLifecycleServiceError("Required training assignment does not belong to this employee and Group")
        with self.transaction_context():
            saved=self.records.create("onboarding",record)
            self._audit(trusted,saved,"onboarding","onboarding.created",correlation_id)
        return saved

    def submit_onboarding(self,context,onboarding_id,*,approval_request_id,expected_version,correlation_id):
        trusted=self._trusted(context); record=self.records.get("onboarding",onboarding_id)
        self._authorize(trusted,"onboarding.submit",record.scope)
        if trusted.principal.employee_id!=record.created_by or record.status!=HRLifecycleStatus.DRAFT or record.version!=expected_version:
            raise HRLifecycleServiceError("Only the onboarding preparer may submit the expected Draft")
        pending=replace(record,status=HRLifecycleStatus.PENDING_APPROVAL,approval_ref=approval_request_id,
            version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("onboarding",pending,expected_version=expected_version)
            self._audit(trusted,saved,"onboarding","onboarding.submitted",correlation_id)
        return saved

    def approve_onboarding(self,context,onboarding_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); record=self.records.get("onboarding",onboarding_id)
        try:
            record.jurisdiction_context.require_determined()
        except ValueError as exc:
            raise HRLifecycleServiceError(str(exc)) from exc
        self._authorize(trusted,"onboarding.approve",record.scope)
        if record.status!=HRLifecycleStatus.PENDING_APPROVAL or trusted.principal.employee_id==record.created_by:
            raise HRLifecycleServiceError("Onboarding requires independent Owner approval")
        if record.approval_ref!=approval_ref or not self.approval_verifier.verify_approved_request(
            approval_ref,task_id=onboarding_id,scope=record.scope):
            raise HRLifecycleServiceError("Foundation Owner approval evidence is not verified")
        approved=replace(record,status=HRLifecycleStatus.APPROVED,version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("onboarding",approved,expected_version=record.version)
            self._audit(trusted,saved,"onboarding","onboarding.approved",correlation_id)
        return saved

    def complete_onboarding(self,context,onboarding_id,*,completion_evidence_refs,correlation_id):
        trusted=self._trusted(context); record=self.records.get("onboarding",onboarding_id)
        self._authorize(trusted,"onboarding.complete",record.scope)
        if record.status!=HRLifecycleStatus.APPROVED:
            raise HRLifecycleServiceError("Only approved onboarding can be completed")
        if not self.role_assignment_verifier.has_active_assignment(
            record.employee_id,record.role_assignment_ref,scope=record.scope):
            raise HRLifecycleServiceError("Foundation role assignment is not active")
        if not self.access_lifecycle_verifier.verify_onboarding_access_active(
            record.employee_id,record.role_assignment_ref,scope=record.scope):
            raise HRLifecycleServiceError("Foundation access activation is not verified")
        profile=self._employee_profile(record.employee_id,record.scope)
        current_training={x.training_ref for x in profile.training if x.status==EvidenceStatus.VERIFIED}
        if not set(record.required_training_refs).issubset(current_training):
            raise HRLifecycleServiceError("Required training evidence is incomplete")
        if not self.evidence_verifier.verify_onboarding_completion(
            completion_evidence_refs,employee_id=record.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Onboarding completion evidence is not verified")
        completed=replace(record,status=HRLifecycleStatus.COMPLETED,
            completion_evidence_refs=tuple(completion_evidence_refs),completed_at=self.clock(),
            version=record.version+1)
        updated_profile=replace(profile,employment_status=EmploymentStatus.ACTIVE,
            version=profile.version+1,updated_at=self.clock())
        with self.transaction_context():
            saved=self.records.save("onboarding",completed,expected_version=record.version)
            self.profiles.save(updated_profile,expected_version=profile.version)
            self._audit(trusted,saved,"onboarding","onboarding.completed",correlation_id)
        return saved

    def create_offboarding(self,context,record:OffboardingRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"offboarding.create",record.scope)
        if record.initiated_by!=trusted.principal.employee_id or record.status!=HRLifecycleStatus.DRAFT:
            raise HRLifecycleServiceError("Only authenticated HR may create Draft offboarding")
        profile=self._employee_profile(record.employee_id,record.scope)
        if profile.employment_status not in {EmploymentStatus.ACTIVE,EmploymentStatus.LEAVE,EmploymentStatus.SUSPENDED}:
            raise HRLifecycleServiceError("Employee is not in an offboardable employment state")
        if not self.legal_hold_verifier.is_legal_hold_clear(record.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Legal hold must be resolved before offboarding proceeds")
        with self.transaction_context():
            saved=self.records.create("offboarding",record)
            self._audit(trusted,saved,"offboarding","offboarding.created",correlation_id)
        return saved

    def submit_offboarding(self,context,offboarding_id,*,approval_request_id,expected_version,correlation_id):
        trusted=self._trusted(context); record=self.records.get("offboarding",offboarding_id)
        self._authorize(trusted,"offboarding.submit",record.scope)
        if trusted.principal.employee_id!=record.initiated_by or record.status!=HRLifecycleStatus.DRAFT or record.version!=expected_version:
            raise HRLifecycleServiceError("Only the HR initiator may submit the expected Draft offboarding")
        pending=replace(record,status=HRLifecycleStatus.PENDING_APPROVAL,approval_ref=approval_request_id,
            version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("offboarding",pending,expected_version=expected_version)
            self._audit(trusted,saved,"offboarding","offboarding.submitted",correlation_id)
        return saved

    def approve_offboarding(self,context,offboarding_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); record=self.records.get("offboarding",offboarding_id)
        try:
            record.jurisdiction_context.require_determined()
        except ValueError as exc:
            raise HRLifecycleServiceError(str(exc)) from exc
        self._authorize(trusted,"offboarding.approve",record.scope)
        if record.status!=HRLifecycleStatus.PENDING_APPROVAL or trusted.principal.employee_id==record.initiated_by:
            raise HRLifecycleServiceError("Offboarding requires independent Owner approval")
        if record.approval_ref!=approval_ref or not self.approval_verifier.verify_approved_request(
            approval_ref,task_id=offboarding_id,scope=record.scope):
            raise HRLifecycleServiceError("Foundation Owner approval evidence is not verified")
        approved=replace(record,status=HRLifecycleStatus.APPROVED,version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("offboarding",approved,expected_version=record.version)
            self._audit(trusted,saved,"offboarding","offboarding.approved",correlation_id)
        return saved

    def complete_offboarding(self,context,offboarding_id,*,asset_return_evidence_ref,
                             access_revocation_ref,role_revocation_ref,session_invalidation_ref,
                             correlation_id):
        trusted=self._trusted(context); record=self.records.get("offboarding",offboarding_id)
        self._authorize(trusted,"offboarding.complete",record.scope)
        if record.status!=HRLifecycleStatus.APPROVED:
            raise HRLifecycleServiceError("Only approved offboarding can be completed")
        if not self.legal_hold_verifier.is_legal_hold_clear(record.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Legal hold blocks offboarding completion")
        checks=(
            self.access_lifecycle_verifier.verify_assets_returned(asset_return_evidence_ref,employee_id=record.employee_id,scope=record.scope),
            self.access_lifecycle_verifier.verify_access_revoked(access_revocation_ref,employee_id=record.employee_id,scope=record.scope),
            self.access_lifecycle_verifier.verify_role_revoked(role_revocation_ref,employee_id=record.employee_id,scope=record.scope),
            self.access_lifecycle_verifier.verify_sessions_invalidated(session_invalidation_ref,employee_id=record.employee_id,scope=record.scope),
        )
        if not all(checks):
            raise HRLifecycleServiceError("Asset/access/role/session closure evidence is incomplete")
        profile=self._employee_profile(record.employee_id,record.scope)
        if self.profiles.active_reserved_hours(record.employee_id,profile)>0:
            raise HRLifecycleServiceError("Active task capacity reservations must be handed off before offboarding")
        if profile.capacity.allocated_hours>0 or profile.capacity.reserved_hours>0:
            raise HRLifecycleServiceError("Allocated/reserved workload must be cleared before offboarding")
        completed=replace(record,status=HRLifecycleStatus.COMPLETED,
            asset_return_evidence_ref=asset_return_evidence_ref,
            access_revocation_ref=access_revocation_ref,role_revocation_ref=role_revocation_ref,
            session_invalidation_ref=session_invalidation_ref,completed_at=self.clock(),
            version=record.version+1)
        zero_capacity=replace(profile.capacity,available_hours=0,allocated_hours=0,reserved_hours=0,updated_at=self.clock())
        updated_profile=replace(profile,employment_status=EmploymentStatus.TERMINATED,
            capacity=zero_capacity,version=profile.version+1,updated_at=self.clock())
        with self.transaction_context():
            saved=self.records.save("offboarding",completed,expected_version=record.version)
            self.profiles.save(updated_profile,expected_version=profile.version)
            self._audit(trusted,saved,"offboarding","offboarding.completed",correlation_id)
        return saved

    def assign_training(self,context,assignment:TrainingAssignment,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"training.assign",assignment.scope)
        if assignment.assigned_by!=trusted.principal.employee_id or assignment.status!=TrainingAssignmentStatus.ASSIGNED:
            raise HRLifecycleServiceError("Training assignment actor must match authenticated HR")
        self._employee_profile(assignment.employee_id,assignment.scope)
        with self.transaction_context():
            saved=self.records.create("training",assignment)
            self._audit(trusted,saved,"training","training.assigned",correlation_id)
        return saved

    def record_training_completion(self,context,assignment_id,*,completion_evidence_refs,correlation_id):
        trusted=self._trusted(context); record=self.records.get("training",assignment_id)
        self._authorize(trusted,"training.complete",record.scope)
        if record.status not in {TrainingAssignmentStatus.ASSIGNED,TrainingAssignmentStatus.IN_PROGRESS}:
            raise HRLifecycleServiceError("Training assignment is not open")
        if not self.evidence_verifier.verify_training_completion(completion_evidence_refs,
            employee_id=record.employee_id,course_ref=record.course_ref,scope=record.scope):
            raise HRLifecycleServiceError("Training completion evidence is not verified")
        completed=replace(record,status=TrainingAssignmentStatus.COMPLETED,
            completion_evidence_refs=tuple(completion_evidence_refs),completed_at=self.clock(),
            version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("training",completed,expected_version=record.version)
            self._audit(trusted,saved,"training","training.completed_pending_verification",correlation_id)
        return saved

    def verify_training(self,context,assignment_id,*,expires_at=None,correlation_id):
        trusted=self._trusted(context); record=self.records.get("training",assignment_id)
        self._authorize(trusted,"training.verify",record.scope)
        if record.status!=TrainingAssignmentStatus.COMPLETED or trusted.principal.employee_id in {record.employee_id,record.assigned_by}:
            raise HRLifecycleServiceError("Training verification requires an independent assessor")
        if not self.training_assessor.is_qualified_assessor(trusted.principal.employee_id,
            competency_id=record.competency_id,scope=record.scope):
            raise HRLifecycleServiceError("Training assessor qualification is not verified")
        if expires_at is not None and not self.evidence_verifier.verify_training_expiry(
            expires_at,completion_evidence_refs=record.completion_evidence_refs,scope=record.scope
        ):
            raise HRLifecycleServiceError("Training expiry date is not supported by the verified credential")
        if not self.evidence_verifier.verify_training_assessment(record.completion_evidence_refs,
            employee_id=record.employee_id,competency_id=record.competency_id,scope=record.scope):
            raise HRLifecycleServiceError("Training assessment evidence is not verified")
        profile=self._employee_profile(record.employee_id,record.scope)
        training=tuple(x for x in profile.training if x.training_ref!=record.assignment_id)+(TrainingEvidence(
            training_ref=record.assignment_id,title=record.course_ref,provider=record.provider,
            status=EvidenceStatus.VERIFIED,evidence_refs=record.completion_evidence_refs,
            verified_by=trusted.principal.employee_id,completed_at=record.completed_at,expires_at=expires_at),)
        updated_profile=replace(profile,training=training,version=profile.version+1,updated_at=self.clock())
        verified=replace(record,status=TrainingAssignmentStatus.VERIFIED,
            verified_by=trusted.principal.employee_id,expires_at=expires_at,version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("training",verified,expected_version=record.version)
            self.profiles.save(updated_profile,expected_version=profile.version)
            self._audit(trusted,saved,"training","training.verified",correlation_id)
        return saved

    def create_performance_review(self,context,record:PerformanceReviewRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"performance.create",record.scope)
        if record.prepared_by!=trusted.principal.employee_id or record.status!=PerformanceReviewStatus.DRAFT:
            raise HRLifecycleServiceError("Only the authenticated manager/HR preparer may create Draft review")
        self._employee_profile(record.employee_id,record.scope)
        if not self.evidence_verifier.verify_performance_evidence(record.metric_evidence_refs,
            employee_id=record.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Performance metrics require verified evidence")
        if not self.evidence_verifier.verify_performance_review_artifacts(
            record.findings_summary_ref,record.development_plan_ref,scope=record.scope,employee_id=record.employee_id
        ):
            raise HRLifecycleServiceError("Performance findings and development plan references are not verified")
        with self.transaction_context():
            saved=self.records.create("performance_review",record)
            self._audit(trusted,saved,"performance_review","performance_review.created",correlation_id)
        return saved

    def submit_performance_review(self,context,review_id,*,expected_version,correlation_id):
        trusted=self._trusted(context); record=self.records.get("performance_review",review_id)
        self._authorize(trusted,"performance.submit",record.scope)
        if trusted.principal.employee_id!=record.prepared_by or record.status!=PerformanceReviewStatus.DRAFT or record.version!=expected_version:
            raise HRLifecycleServiceError("Only the review preparer may submit the expected Draft")
        submitted=replace(record,status=PerformanceReviewStatus.UNDER_REVIEW,version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("performance_review",submitted,expected_version=expected_version)
            self._audit(trusted,saved,"performance_review","performance_review.submitted",correlation_id)
        return saved

    def review_performance(self,context,review_id,*,correlation_id):
        trusted=self._trusted(context); record=self.records.get("performance_review",review_id)
        self._authorize(trusted,"performance.review",record.scope)
        if record.status!=PerformanceReviewStatus.UNDER_REVIEW or trusted.principal.employee_id in {record.prepared_by,record.employee_id}:
            raise HRLifecycleServiceError("Performance review requires independent reviewer and employee separation")
        if not self.performance_reviewer.is_qualified_reviewer(trusted.principal.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Performance reviewer assignment is not verified")
        if not self.evidence_verifier.verify_performance_evidence(record.metric_evidence_refs,
            employee_id=record.employee_id,scope=record.scope):
            raise HRLifecycleServiceError("Performance evidence could not be revalidated")
        if not self.evidence_verifier.verify_performance_review_artifacts(
            record.findings_summary_ref,record.development_plan_ref,scope=record.scope,employee_id=record.employee_id
        ):
            raise HRLifecycleServiceError("Performance review artifacts could not be revalidated")
        reviewed=replace(record,status=PerformanceReviewStatus.REVIEWED,
            reviewer_ref=trusted.principal.employee_id,reviewed_at=self.clock(),version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("performance_review",reviewed,expected_version=record.version)
            self._audit(trusted,saved,"performance_review","performance_review.reviewed",correlation_id)
        return saved

    def respond_to_performance_review(self,context,review_id,*,dispute,response_evidence_ref=None,correlation_id):
        trusted=self._trusted(context); record=self.records.get("performance_review",review_id)
        self._authorize(trusted,"performance.respond",record.scope)
        if trusted.principal.employee_id!=record.employee_id or record.status!=PerformanceReviewStatus.REVIEWED:
            raise HRLifecycleServiceError("Only the reviewed employee may acknowledge or dispute the review")
        if dispute and (not response_evidence_ref or not self.evidence_verifier.verify_employee_response(
            response_evidence_ref,employee_id=record.employee_id,review_id=review_id,scope=record.scope)):
            raise HRLifecycleServiceError("A disputed review requires employee response evidence")
        updated=replace(record,status=PerformanceReviewStatus.DISPUTED if dispute else PerformanceReviewStatus.ACKNOWLEDGED,
            employee_response_ref=response_evidence_ref,version=record.version+1)
        with self.transaction_context():
            saved=self.records.save("performance_review",updated,expected_version=record.version)
            self._audit(trusted,saved,"performance_review","performance_review.disputed" if dispute else "performance_review.acknowledged",correlation_id)
        return saved

    def list_employee_workflows(self,context,employee_id,scope,*,record_type,purpose,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"hr.lifecycle.read",scope)
        if not isinstance(purpose,str) or not purpose.strip():
            raise ValueError("A documented HR purpose is required")
        if not self.employee_directory.employee_exists(employee_id,group_id=scope.group_id):
            raise HRLifecycleServiceError("Employee is not registered in Foundation")
        with self.transaction_context():
            records=self.records.list_for_employee(record_type,employee_id,scope=scope,limit=500)
            if len(records)>=500:
                raise HRLifecycleServiceError("HR workflow result limit reached; pagination is required")
            self.audit_sink.record_hr_lifecycle_read(principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,subject_employee_id=employee_id,
                scope=scope,record_type=record_type,result_count=len(records),purpose=purpose,
                correlation_id=correlation_id)
        return records
