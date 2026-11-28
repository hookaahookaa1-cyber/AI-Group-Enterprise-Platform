"""Evidence records for jurisdiction-specific tax rules.

No country defaults or rates are seeded. Records are research evidence, not
automated tax determinations or filing instructions.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext


class TaxRuleStatus(StrEnum):
    DRAFT = "draft"
    REVIEWED = "reviewed"
    ACTIVE = "active"
    SUPERSEDED = "superseded"


@dataclass(frozen=True, slots=True)
class TaxRuleEvidence:
    rule_id: str
    scope: Scope
    jurisdiction_code: str
    legal_entity_ref: str
    tax_registration_ref: str
    activity_code: str
    tax_type: str
    tax_period: str
    rule_reference: str
    parameters: tuple[tuple[str,str],...]
    official_source_ref: str
    source_publisher: str
    source_published_at: str
    source_retrieved_at: str
    effective_from: str
    effective_to: str | None
    created_by: str
    created_at: str
    status: TaxRuleStatus = TaxRuleStatus.DRAFT
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    version: int = 1
    approval_ref: str | None = None
    jurisdiction_context: ActivityJurisdictionContext | None = None

    def __post_init__(self):
        required=("rule_id","jurisdiction_code","legal_entity_ref","tax_registration_ref",
            "activity_code","tax_type","tax_period","rule_reference","official_source_ref",
            "source_publisher","source_retrieved_at","effective_from","created_by","created_at")
        for key in required:
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("A Foundation scope is required")
        if not isinstance(self.parameters,tuple) or not self.parameters:
            raise ValueError("Tax rule parameters must be an explicit non-empty tuple")
        if any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in self.parameters):
            raise ValueError("Tax parameters must be non-empty key/value text")
        if len({k for k,_ in self.parameters})!=len(self.parameters):
            raise ValueError("Tax parameter keys must be unique")
        for date_field in ("source_published_at","source_retrieved_at","effective_from","effective_to","created_at","reviewed_at"):
            value=getattr(self,date_field)
            if value is not None and (not isinstance(value,str) or not value.strip()):
                raise ValueError(f"{date_field} must be a non-empty timestamp/date")
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("Tax rule effective period is invalid")
        context = self.jurisdiction_context or ActivityJurisdictionContext.egypt_default()
        if not isinstance(context, ActivityJurisdictionContext):
            raise ValueError("A valid activity jurisdiction context is required")
        if not context.allows_jurisdiction(self.jurisdiction_code):
            raise ValueError("Tax rule jurisdiction is outside the activity jurisdiction context")
        object.__setattr__(self, "jurisdiction_context", context)
        object.__setattr__(self,"status",TaxRuleStatus(self.status))
        if self.version < 1: raise ValueError("Tax rule version must be positive")
        if self.status in {TaxRuleStatus.REVIEWED,TaxRuleStatus.ACTIVE} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed tax rules require a reviewer and timestamp")
        if self.status == TaxRuleStatus.ACTIVE and not self.source_published_at:
            raise ValueError("Active tax rules require a dated official source")
        if self.status == TaxRuleStatus.ACTIVE and not self.approval_ref:
            raise ValueError("Active tax rules require explicit Owner approval evidence")
