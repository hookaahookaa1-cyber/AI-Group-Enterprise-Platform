"""Strategy, market-sizing and opportunity portfolio domain records."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError


class ObjectiveStatus(StrEnum):
    DRAFT="draft"
    APPROVED="approved"
    ACTIVE="active"
    ACHIEVED="achieved"
    RETIRED="retired"


class OpportunityStage(StrEnum):
    DISCOVERED="discovered"
    RESEARCH="research"
    QUALIFIED="qualified"
    BUSINESS_CASE="business_case"
    OWNER_REVIEW="owner_review"
    APPROVED="approved"
    ACTIVE="active"
    WON="won"
    LOST="lost"
    REJECTED="rejected"


class AssessmentStatus(StrEnum):
    DRAFT="draft"
    REVIEWED="reviewed"
    APPROVED="approved"
    SUPERSEDED="superseded"


class RevenueStage(StrEnum):
    PIPELINE="pipeline"
    CONTRACTED="contracted"
    INVOICED="invoiced"
    COLLECTED="collected"


@dataclass(frozen=True,slots=True)
class StrategicObjective:
    objective_id:str
    scope:Scope
    title:str
    description:str
    owner_employee_ref:str
    period_start:str
    period_end:str
    metric_name:str
    baseline_value:Decimal
    target_value:Decimal
    unit:str
    created_by:str
    created_at:str
    status:ObjectiveStatus=ObjectiveStatus.DRAFT
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("objective_id","title","description","owner_employee_ref","period_start","period_end",
                    "metric_name","unit","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        for key in ("baseline_value","target_value"):
            value=getattr(self,key)
            if not isinstance(value,Decimal) or not value.is_finite(): raise ValueError(f"{key} must be finite Decimal")
        if self.period_end<self.period_start: raise ValueError("Objective period is invalid")
        object.__setattr__(self,"status",ObjectiveStatus(self.status))
        if self.status in {ObjectiveStatus.APPROVED,ObjectiveStatus.ACTIVE} and not self.approval_ref:
            raise ValueError("Approved/active objective requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class OpportunityRecord:
    opportunity_id:str
    scope:Scope
    title:str
    market:str
    geography:str
    customer_problem:str
    target_buyer_segment:str
    proposed_solution:str
    source_refs:tuple[str,...]
    evidence_refs:tuple[str,...]
    forecast_value:Decimal
    currency:str
    created_by:str
    created_at:str
    stage:OpportunityStage=OpportunityStage.DISCOVERED
    owner_approval_ref:str|None=None
    linked_objective_ref:str|None=None
    market_sizing_ref:str|None=None
    business_case_ref:str|None=None
    stage_evidence_refs:tuple[str,...]=()
    stage_reason:str=""
    stage_updated_by:str|None=None
    stage_updated_at:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("opportunity_id","title","market","geography","customer_problem",
                    "target_buyer_segment","proposed_solution","currency","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        for key in ("source_refs","evidence_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} must be a tuple of non-empty references")
            if len(set(values))!=len(values): raise ValueError(f"{key} must be unique")
        if not isinstance(self.forecast_value,Decimal) or not self.forecast_value.is_finite() or self.forecast_value<0:
            raise ValueError("Forecast value must be a non-negative Decimal")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("Currency must be three-letter uppercase code")
        object.__setattr__(self,"stage",OpportunityStage(self.stage))
        if self.stage in {OpportunityStage.APPROVED,OpportunityStage.ACTIVE,OpportunityStage.WON} and not self.owner_approval_ref:
            raise ValueError("Approved/active/won opportunity requires Owner approval evidence")
        if not isinstance(self.stage_evidence_refs,tuple) or any(not isinstance(x,str) or not x.strip() for x in self.stage_evidence_refs):
            raise ValueError("Stage evidence references must be non-empty text")
        if len(set(self.stage_evidence_refs))!=len(self.stage_evidence_refs):
            raise ValueError("Stage evidence references must be unique")
        if self.stage != OpportunityStage.DISCOVERED and not all((self.stage_updated_by,self.stage_updated_at)):
            raise ValueError("Advanced opportunity stage requires accountable actor and timestamp")
        if self.stage in {OpportunityStage.LOST,OpportunityStage.REJECTED} and not self.stage_reason.strip():
            raise ValueError("Lost/rejected opportunities require a reason")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class MarketSizingAssessment:
    assessment_id:str
    opportunity_id:str
    scope:Scope
    methodology:str
    currency:str
    tam:Decimal
    sam:Decimal
    som:Decimal
    assumptions:tuple[str,...]
    evidence_refs:tuple[str,...]
    prepared_by:str
    created_at:str
    status:AssessmentStatus=AssessmentStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("assessment_id","opportunity_id","methodology","currency","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("Currency must be three-letter uppercase code")
        for key in ("tam","sam","som"):
            value=getattr(self,key)
            if not isinstance(value,Decimal) or not value.is_finite() or value<0:
                raise ValueError(f"{key} must be non-negative Decimal")
        if not self.tam>=self.sam>=self.som: raise ValueError("TAM must be >= SAM >= SOM")
        for key in ("assumptions","evidence_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} are required")
        object.__setattr__(self,"status",AssessmentStatus(self.status))
        if self.status==AssessmentStatus.REVIEWED and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed assessment requires an assessment actor and timestamp")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class BusinessCase:
    case_id:str
    opportunity_id:str
    scope:Scope
    revenue_model:str
    forecast_revenue:Decimal
    startup_cost:Decimal
    operating_cost:Decimal
    currency:str
    assumptions:tuple[str,...]
    evidence_refs:tuple[str,...]
    prepared_by:str
    created_at:str
    finance_review_ref:str|None=None
    legal_review_ref:str|None=None
    operations_review_ref:str|None=None
    finance_reviewed_by:str|None=None
    legal_reviewed_by:str|None=None
    operations_reviewed_by:str|None=None
    status:AssessmentStatus=AssessmentStatus.DRAFT
    owner_approval_ref:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("case_id","opportunity_id","revenue_model","currency","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        for key in ("forecast_revenue","startup_cost","operating_cost"):
            value=getattr(self,key)
            if not isinstance(value,Decimal) or not value.is_finite() or value<0:
                raise ValueError(f"{key} must be non-negative Decimal")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("Currency must be three-letter uppercase code")
        for key in ("assumptions","evidence_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} are required")
        object.__setattr__(self,"status",AssessmentStatus(self.status))
        if self.status==AssessmentStatus.REVIEWED and not all((
            self.finance_review_ref,self.legal_review_ref,self.operations_review_ref,
            self.finance_reviewed_by,self.legal_reviewed_by,self.operations_reviewed_by
        )):
            raise ValueError("Business case review requires Finance, Legal and Operations sign-offs")
        if self.status==AssessmentStatus.REVIEWED and len({
            self.finance_reviewed_by,self.legal_reviewed_by,self.operations_reviewed_by
        })!=3:
            raise ValueError("Finance, Legal and Operations reviews require three distinct reviewers")
        if self.status==AssessmentStatus.APPROVED and not self.owner_approval_ref:
            raise ValueError("Approved business case requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class OpportunityRevenueEvidence:
    revenue_record_id:str
    opportunity_id:str
    scope:Scope
    stage:RevenueStage
    amount:Decimal
    currency:str
    source_record_ref:str
    evidence_ref:str
    recorded_by:str
    recorded_at:str
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("revenue_record_id","opportunity_id","currency","source_record_ref","evidence_ref","recorded_by","recorded_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        object.__setattr__(self,"stage",RevenueStage(self.stage))
        if not isinstance(self.amount,Decimal) or not self.amount.is_finite() or self.amount<0:
            raise ValueError("Revenue amount must be non-negative Decimal")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("Currency must be three-letter uppercase code")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class OpportunityPortfolioSnapshot:
    scope:Scope
    generated_at:str
    open_pipeline_forecast:Decimal
    contracted_value:Decimal
    invoiced_value:Decimal
    collected_value:Decimal
    opportunity_count:int
    source_record_refs:tuple[str,...]

    def __post_init__(self):
        for key in ("open_pipeline_forecast","contracted_value","invoiced_value","collected_value"):
            value=getattr(self,key)
            if not isinstance(value,Decimal) or not value.is_finite() or value<0:
                raise ValueError(f"{key} must be a non-negative Decimal")
        if self.collected_value>self.invoiced_value or self.invoiced_value>self.contracted_value:
            raise ValueError("Collected <= invoiced <= contracted must hold")
