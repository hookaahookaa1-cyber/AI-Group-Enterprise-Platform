"""HR onboarding, offboarding, training and performance workflow records."""
from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext


class HRLifecycleStatus(StrEnum):
    DRAFT="draft"
    PENDING_APPROVAL="pending_approval"
    APPROVED="approved"
    IN_PROGRESS="in_progress"
    COMPLETED="completed"
    BLOCKED="blocked"
    CANCELLED="cancelled"


class TrainingAssignmentStatus(StrEnum):
    ASSIGNED="assigned"
    IN_PROGRESS="in_progress"
    COMPLETED="completed"
    VERIFIED="verified"
    CANCELLED="cancelled"


class PerformanceReviewStatus(StrEnum):
    DRAFT="draft"
    UNDER_REVIEW="under_review"
    REVIEWED="reviewed"
    ACKNOWLEDGED="acknowledged"
    DISPUTED="disputed"


@dataclass(frozen=True,slots=True)
class OnboardingRecord:
    onboarding_id:str
    employee_id:str
    scope:Scope
    planned_start_at:str
    role_assignment_ref:str
    manager_employee_ref:str
    identity_evidence_ref:str
    required_training_refs:tuple[str,...]
    checklist_evidence_refs:tuple[str,...]
    created_by:str
    created_at:str
    retention_until:str
    status:HRLifecycleStatus=HRLifecycleStatus.DRAFT
    approval_ref:str|None=None
    completion_evidence_refs:tuple[str,...]=()
    completed_at:str|None=None
    version:int=1
    jurisdiction_context: ActivityJurisdictionContext | None = None

    def __post_init__(self):
        context = self.jurisdiction_context or ActivityJurisdictionContext.egypt_default()
        if not isinstance(context, ActivityJurisdictionContext):
            raise ValueError("A valid employment jurisdiction context is required")
        object.__setattr__(self, "jurisdiction_context", context)
        for key in ("onboarding_id","employee_id","planned_start_at","role_assignment_ref",
                    "manager_employee_ref","identity_evidence_ref","created_by","created_at","retention_until"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("HR lifecycle records require Group scope")
        for key in ("required_training_refs","checklist_evidence_refs","completion_evidence_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} must be a tuple of references")
        object.__setattr__(self,"status",HRLifecycleStatus(self.status))
        if self.status in {HRLifecycleStatus.PENDING_APPROVAL,HRLifecycleStatus.APPROVED,HRLifecycleStatus.IN_PROGRESS} and not self.approval_ref:
            raise ValueError("Onboarding approval reference is required")
        if self.status==HRLifecycleStatus.COMPLETED and not all((self.completed_at,self.completion_evidence_refs)):
            raise ValueError("Completed onboarding requires evidence and timestamp")
        if self.retention_until < self.created_at[:10]: raise ValueError("Retention deadline cannot predate record creation")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class OffboardingRecord:
    offboarding_id:str
    employee_id:str
    scope:Scope
    effective_at:str
    reason_code:str
    initiated_by:str
    created_at:str
    retention_until:str
    status:HRLifecycleStatus=HRLifecycleStatus.DRAFT
    approval_ref:str|None=None
    legal_hold_ref:str|None=None
    asset_return_evidence_ref:str|None=None
    access_revocation_ref:str|None=None
    role_revocation_ref:str|None=None
    session_invalidation_ref:str|None=None
    completed_at:str|None=None
    version:int=1
    jurisdiction_context: ActivityJurisdictionContext | None = None

    def __post_init__(self):
        context = self.jurisdiction_context or ActivityJurisdictionContext.egypt_default()
        if not isinstance(context, ActivityJurisdictionContext):
            raise ValueError("A valid employment jurisdiction context is required")
        object.__setattr__(self, "jurisdiction_context", context)
        for key in ("offboarding_id","employee_id","effective_at","reason_code","initiated_by","created_at","retention_until"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("HR lifecycle records require Group scope")
        object.__setattr__(self,"status",HRLifecycleStatus(self.status))
        if self.status in {HRLifecycleStatus.PENDING_APPROVAL,HRLifecycleStatus.APPROVED,HRLifecycleStatus.IN_PROGRESS} and not self.approval_ref:
            raise ValueError("Offboarding approval reference is required")
        if self.status==HRLifecycleStatus.COMPLETED and not all((self.asset_return_evidence_ref,
            self.access_revocation_ref,self.role_revocation_ref,self.session_invalidation_ref,self.completed_at)):
            raise ValueError("Completed offboarding requires all access/asset closure evidence")
        if self.retention_until < self.created_at[:10]: raise ValueError("Retention deadline cannot predate record creation")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class TrainingAssignment:
    assignment_id:str
    employee_id:str
    scope:Scope
    competency_id:str
    course_ref:str
    provider:str
    due_at:str
    assigned_by:str
    created_at:str
    retention_until:str
    status:TrainingAssignmentStatus=TrainingAssignmentStatus.ASSIGNED
    completion_evidence_refs:tuple[str,...]=()
    completed_at:str|None=None
    verified_by:str|None=None
    expires_at:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("assignment_id","employee_id","competency_id","course_ref","provider","due_at","assigned_by","created_at","retention_until"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("HR training records require Group scope")
        if not isinstance(self.completion_evidence_refs,tuple) or any(not isinstance(x,str) or not x.strip() for x in self.completion_evidence_refs):
            raise ValueError("Completion evidence references must be a tuple")
        object.__setattr__(self,"status",TrainingAssignmentStatus(self.status))
        if self.status in {TrainingAssignmentStatus.COMPLETED,TrainingAssignmentStatus.VERIFIED} and not all((self.completion_evidence_refs,self.completed_at)):
            raise ValueError("Completed training requires evidence and completion time")
        if self.status==TrainingAssignmentStatus.VERIFIED and not self.verified_by:
            raise ValueError("Verified training requires independent verifier")
        if self.retention_until < self.created_at[:10]: raise ValueError("Retention deadline cannot predate record creation")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class PerformanceReviewRecord:
    review_id:str
    employee_id:str
    scope:Scope
    period_start:str
    period_end:str
    objective_refs:tuple[str,...]
    metric_evidence_refs:tuple[str,...]
    findings_summary_ref:str
    development_plan_ref:str
    prepared_by:str
    created_at:str
    retention_until:str
    status:PerformanceReviewStatus=PerformanceReviewStatus.DRAFT
    reviewer_ref:str|None=None
    reviewed_at:str|None=None
    employee_response_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("review_id","employee_id","period_start","period_end","findings_summary_ref",
                    "development_plan_ref","prepared_by","created_at","retention_until"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("HR performance reviews require Group scope")
        if self.period_end<=self.period_start: raise ValueError("Performance review period is invalid")
        for key in ("objective_refs","metric_evidence_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} are required")
        object.__setattr__(self,"status",PerformanceReviewStatus(self.status))
        if self.status in {PerformanceReviewStatus.REVIEWED,PerformanceReviewStatus.ACKNOWLEDGED,PerformanceReviewStatus.DISPUTED} and not all((self.reviewer_ref,self.reviewed_at)):
            raise ValueError("Reviewed performance requires an independent reviewer")
        if self.status==PerformanceReviewStatus.DISPUTED and not self.employee_response_ref:
            raise ValueError("Disputed review requires employee response evidence")
        if self.retention_until < self.created_at[:10]: raise ValueError("Retention deadline cannot predate record creation")
        if self.version<1: raise ValueError("Version must be positive")
