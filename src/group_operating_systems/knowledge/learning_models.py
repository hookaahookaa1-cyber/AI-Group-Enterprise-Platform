"""Learning path, module, assignment and evaluation-backed result records."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext


class LearningStatus(StrEnum):
    DRAFT="draft"
    REVIEWED="reviewed"
    PUBLISHED="published"
    ARCHIVED="archived"


class LearningAssignmentStatus(StrEnum):
    ASSIGNED="assigned"
    IN_PROGRESS="in_progress"
    COMPLETED="completed"
    VERIFIED="verified"
    FAILED="failed"
    CANCELLED="cancelled"


class LearnerType(StrEnum):
    HUMAN="human"
    AI_AGENT="ai_agent"


@dataclass(frozen=True,slots=True)
class LearningModule:
    module_id:str
    scope:Scope
    title:str
    description:str
    knowledge_record_refs:tuple[str,...]
    competency_refs:tuple[str,...]
    duration_minutes:int
    owner_ref:str
    created_at:str
    status:LearningStatus=LearningStatus.DRAFT
    assessment_ref:str|None=None
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context: ActivityJurisdictionContext | None = None

    def __post_init__(self):
        context = self.jurisdiction_context or ActivityJurisdictionContext.egypt_default()
        if not isinstance(context, ActivityJurisdictionContext):
            raise ValueError("A valid learning jurisdiction context is required")
        object.__setattr__(self, "jurisdiction_context", context)
        for key in ("module_id","title","description","owner_ref","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("Learning records require Group scope")
        for key in ("knowledge_record_refs","competency_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} are required")
        if isinstance(self.duration_minutes,bool) or not isinstance(self.duration_minutes,int) or self.duration_minutes<=0:
            raise ValueError("Module duration must be a positive integer")
        object.__setattr__(self,"status",LearningStatus(self.status))
        if self.status==LearningStatus.REVIEWED and not all((self.reviewed_by,self.reviewed_at,self.assessment_ref)):
            raise ValueError("Reviewed module requires assessment and reviewer")
        if self.status==LearningStatus.PUBLISHED and not all((self.reviewed_by,self.reviewed_at,self.assessment_ref,self.approval_ref)):
            raise ValueError("Published module requires review, assessment and Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class LearningAssessment:
    assessment_id:str
    module_id:str
    scope:Scope
    rubric_ref:str
    evaluation_suite_ref:str
    evaluation_suite_version:str
    passing_score:Decimal
    max_attempts:int
    assessor_policy_ref:str
    created_by:str
    created_at:str
    status:LearningStatus=LearningStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context: ActivityJurisdictionContext | None = None

    def __post_init__(self):
        context = self.jurisdiction_context or ActivityJurisdictionContext.egypt_default()
        if not isinstance(context, ActivityJurisdictionContext):
            raise ValueError("A valid assessment jurisdiction context is required")
        object.__setattr__(self, "jurisdiction_context", context)
        for key in ("assessment_id","module_id","rubric_ref","evaluation_suite_ref","evaluation_suite_version",
                    "assessor_policy_ref","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("Learning records require Group scope")
        if not isinstance(self.passing_score,Decimal) or not self.passing_score.is_finite() or not Decimal("0")<=self.passing_score<=Decimal("100"):
            raise ValueError("Passing score must be a Decimal from 0 to 100")
        if isinstance(self.max_attempts,bool) or not isinstance(self.max_attempts,int) or self.max_attempts<1:
            raise ValueError("max_attempts must be a positive integer")
        object.__setattr__(self,"status",LearningStatus(self.status))
        if self.status in {LearningStatus.REVIEWED,LearningStatus.PUBLISHED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed assessment requires independent reviewer")
        if self.status==LearningStatus.PUBLISHED and not self.approval_ref:
            raise ValueError("Published assessment requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class LearningPath:
    path_id:str
    scope:Scope
    title:str
    description:str
    target_role_refs:tuple[str,...]
    competency_targets:tuple[tuple[str,str],...]
    module_refs:tuple[str,...]
    owner_ref:str
    created_at:str
    status:LearningStatus=LearningStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context: ActivityJurisdictionContext | None = None

    def __post_init__(self):
        context = self.jurisdiction_context or ActivityJurisdictionContext.egypt_default()
        if not isinstance(context, ActivityJurisdictionContext):
            raise ValueError("A valid learning jurisdiction context is required")
        object.__setattr__(self, "jurisdiction_context", context)
        for key in ("path_id","title","description","owner_ref","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("Learning records require Group scope")
        for key in ("target_role_refs","module_refs","competency_targets"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values: raise ValueError(f"{key} are required")
        if any(not isinstance(x,str) or not x.strip() for x in self.target_role_refs+self.module_refs):
            raise ValueError("Role and module references must be non-empty")
        if any(not isinstance(a,str) or not a.strip() or not isinstance(b,str) or not b.strip() for a,b in self.competency_targets):
            raise ValueError("Competency targets must be identifier/proficiency pairs")
        object.__setattr__(self,"status",LearningStatus(self.status))
        if self.status==LearningStatus.REVIEWED and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed learning path requires reviewer")
        if self.status==LearningStatus.PUBLISHED and not all((self.reviewed_by,self.reviewed_at,self.approval_ref)):
            raise ValueError("Published learning path requires review and Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class LearningAssignment:
    assignment_id:str
    learner_ref:str
    learner_type:LearnerType
    scope:Scope
    path_ref:str
    assigned_by:str
    due_at:str
    created_at:str
    status:LearningAssignmentStatus=LearningAssignmentStatus.ASSIGNED
    completed_at:str|None=None
    completion_result_refs:tuple[str,...]=()
    version:int=1

    def __post_init__(self):
        for key in ("assignment_id","learner_ref","path_ref","assigned_by","due_at","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("Learning assignments require Group scope")
        object.__setattr__(self,"learner_type",LearnerType(self.learner_type))
        object.__setattr__(self,"status",LearningAssignmentStatus(self.status))
        if not isinstance(self.completion_result_refs,tuple) or any(not isinstance(x,str) or not x.strip() for x in self.completion_result_refs):
            raise ValueError("Completion result refs must be a tuple")
        if self.status in {LearningAssignmentStatus.COMPLETED,LearningAssignmentStatus.VERIFIED,LearningAssignmentStatus.FAILED} and not all((self.completed_at,self.completion_result_refs)):
            raise ValueError("Completed learning assignment requires result evidence")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class LearningResult:
    result_id:str
    assignment_id:str
    module_id:str
    assessment_id:str
    learner_ref:str
    scope:Scope
    evaluation_run_ref:str
    score:Decimal
    passed:bool
    evidence_refs:tuple[str,...]
    evaluated_by:str
    evaluated_at:str
    version:int=1

    def __post_init__(self):
        for key in ("result_id","assignment_id","module_id","assessment_id","learner_ref",
                    "evaluation_run_ref","evaluated_by","evaluated_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("Learning results require Group scope")
        if not isinstance(self.score,Decimal) or not self.score.is_finite() or not Decimal("0")<=self.score<=Decimal("100"):
            raise ValueError("Learning score must be a Decimal from 0 to 100")
        if not isinstance(self.passed,bool): raise ValueError("passed must be boolean")
        if not isinstance(self.evidence_refs,tuple) or not self.evidence_refs or any(not isinstance(x,str) or not x.strip() for x in self.evidence_refs):
            raise ValueError("Learning results require evidence references")
        if self.version<1: raise ValueError("Version must be positive")
