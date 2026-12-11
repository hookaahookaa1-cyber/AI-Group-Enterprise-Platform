"""Evidence-first research and intelligence records."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext


class ResearchStatus(StrEnum):
    DRAFT="draft"
    ACTIVE="active"
    REVIEWED="reviewed"
    APPROVED="approved"
    COMPLETED="completed"
    REJECTED="rejected"
    ARCHIVED="archived"


class ResearchSourceType(StrEnum):
    OFFICIAL_REGISTRY="official_registry"
    REGULATOR="regulator"
    COMPANY_PRIMARY="company_primary"
    INDUSTRY_ASSOCIATION="industry_association"
    LICENSED_DATABASE="licensed_database"
    NEWS="news"
    TRADE_PUBLICATION="trade_publication"
    MARKETPLACE="marketplace"
    COMMUNITY="community"


class ResearchTrustTier(StrEnum):
    TIER_1="tier_1_primary"
    TIER_2="tier_2_reliable_secondary"
    TIER_3="tier_3_unverified_secondary"
    TIER_4="tier_4_community_or_lead"


class ResearchEvidenceStatus(StrEnum):
    CAPTURED="captured"
    VERIFIED="verified"
    REJECTED="rejected"


class ResearchFindingStatus(StrEnum):
    DRAFT="draft"
    REVIEWED="reviewed"
    REJECTED="rejected"


class ResearchReadOutcome(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    DENIED = "denied"
    NOT_FOUND = "not_found"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ResearchReadPage:
    """D03-owned, auditable read result with explicit completeness proof."""

    outcome: ResearchReadOutcome
    scope: Scope
    query_fingerprint: str
    snapshot_ref: str | None
    ordering: str | None
    terminal_page: bool
    next_cursor: str | None
    items: tuple[Any, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "outcome", ResearchReadOutcome(self.outcome))
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        if not isinstance(self.query_fingerprint, str) or not self.query_fingerprint.strip():
            raise ValueError("Read query fingerprint is required")
        if not isinstance(self.items, tuple):
            raise ValueError("Read page items must be an immutable tuple")
        if self.outcome == ResearchReadOutcome.COMPLETE:
            if not self.snapshot_ref or not self.ordering or not self.terminal_page:
                raise ValueError("COMPLETE requires snapshot, deterministic ordering and terminal-page proof")
            if self.next_cursor is not None:
                raise ValueError("COMPLETE terminal page cannot have a continuation cursor")
        elif self.outcome in {ResearchReadOutcome.DENIED, ResearchReadOutcome.NOT_FOUND,
                              ResearchReadOutcome.UNKNOWN} and self.items:
            raise ValueError("Non-readable outcomes cannot expose records")
        elif self.outcome == ResearchReadOutcome.INCOMPLETE and self.terminal_page:
            raise ValueError("INCOMPLETE cannot claim terminal-page proof")


@dataclass(frozen=True,slots=True)
class ResearchSource:
    source_id:str
    scope:Scope
    name:str
    source_type:ResearchSourceType
    trust_tier:ResearchTrustTier
    source_locator:str
    permitted_use:str
    terms_ref:str
    license_ref:str
    access_policy_ref:str
    robots_policy_ref:str
    retrieval_mode:str
    rate_limit_per_minute:int
    created_by:str
    created_at:str
    status:ResearchStatus=ResearchStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    owner_approval_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("source_id","name","source_locator","permitted_use","terms_ref","license_ref",
                    "access_policy_ref","robots_policy_ref","retrieval_mode","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        object.__setattr__(self,"source_type",ResearchSourceType(self.source_type))
        object.__setattr__(self,"trust_tier",ResearchTrustTier(self.trust_tier))
        object.__setattr__(self,"status",ResearchStatus(self.status))
        if isinstance(self.rate_limit_per_minute,bool) or not isinstance(self.rate_limit_per_minute,int) or self.rate_limit_per_minute<1:
            raise ValueError("Source rate limit must be a positive integer")
        if self.status in {ResearchStatus.REVIEWED,ResearchStatus.APPROVED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed source requires independent review")
        if self.status==ResearchStatus.APPROVED and not self.owner_approval_ref:
            raise ValueError("Approved source requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ResearchProject:
    project_id:str
    scope:Scope
    title:str
    research_question:str
    decision_context:str
    market:str
    geography:str
    period_start:str
    period_end:str
    methodology:str
    source_ids:tuple[str,...]
    created_by:str
    created_at:str
    status:ResearchStatus=ResearchStatus.DRAFT
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("project_id","title","research_question","decision_context","market","geography",
                    "period_start","period_end","methodology","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise ValueError("Research activity jurisdiction context required")
        if not isinstance(self.source_ids,tuple) or not self.source_ids or any(not isinstance(x,str) or not x.strip() for x in self.source_ids):
            raise ValueError("Research project requires approved source IDs")
        if len(set(self.source_ids))!=len(self.source_ids): raise ValueError("Research source IDs must be unique")
        if self.period_end<self.period_start: raise ValueError("Research period is invalid")
        object.__setattr__(self,"status",ResearchStatus(self.status))
        if self.status==ResearchStatus.ACTIVE and not self.approval_ref:
            raise ValueError("Active research project requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ResearchEvidence:
    evidence_id:str
    project_id:str
    source_id:str
    scope:Scope
    source_url:str
    publisher:str
    title:str
    published_at:str
    retrieved_at:str
    document_ref:str
    content_hash:str
    source_version:str
    extraction_method:str
    prepared_by:str
    status:ResearchEvidenceStatus=ResearchEvidenceStatus.CAPTURED
    verified_by:str|None=None
    verified_at:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("evidence_id","project_id","source_id","source_url","publisher","title",
                    "published_at","retrieved_at","document_ref","content_hash","source_version",
                    "extraction_method","prepared_by"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if len(self.content_hash)<32: raise ValueError("Evidence content hash is too short")
        object.__setattr__(self,"status",ResearchEvidenceStatus(self.status))
        if self.status==ResearchEvidenceStatus.VERIFIED and not all((self.verified_by,self.verified_at)):
            raise ValueError("Verified evidence requires independent verifier")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ResearchFinding:
    finding_id:str
    project_id:str
    scope:Scope
    claim:str
    claim_type:str
    evidence_refs:tuple[str,...]
    confidence:Decimal
    confidence_rationale:str
    limitations:str
    prepared_by:str
    created_at:str
    status:ResearchFindingStatus=ResearchFindingStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("finding_id","project_id","claim","claim_type","confidence_rationale",
                    "limitations","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.evidence_refs,tuple) or not self.evidence_refs or any(not isinstance(x,str) or not x.strip() for x in self.evidence_refs):
            raise ValueError("Findings require evidence references")
        if len(set(self.evidence_refs))!=len(self.evidence_refs): raise ValueError("Evidence references must be unique")
        if not isinstance(self.confidence,Decimal) or not self.confidence.is_finite() or not Decimal("0")<=self.confidence<=Decimal("1"):
            raise ValueError("Confidence must be a Decimal between 0 and 1")
        object.__setattr__(self,"status",ResearchFindingStatus(self.status))
        if self.status==ResearchFindingStatus.REVIEWED and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed finding requires independent review")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ResearchReport:
    report_id:str
    project_id:str
    scope:Scope
    executive_summary:str
    finding_refs:tuple[str,...]
    methodology:str
    assumptions:str
    limitations:str
    recommendation:str
    prepared_by:str
    created_at:str
    status:ResearchStatus=ResearchStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    owner_approval_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("report_id","project_id","executive_summary","methodology","assumptions",
                    "limitations","recommendation","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.finding_refs,tuple) or not self.finding_refs or any(not isinstance(x,str) or not x.strip() for x in self.finding_refs):
            raise ValueError("Research report requires reviewed findings")
        object.__setattr__(self,"status",ResearchStatus(self.status))
        if self.status in {ResearchStatus.REVIEWED,ResearchStatus.APPROVED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed report requires independent reviewer")
        if self.status==ResearchStatus.APPROVED and not self.owner_approval_ref:
            raise ValueError("Approved report requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")
