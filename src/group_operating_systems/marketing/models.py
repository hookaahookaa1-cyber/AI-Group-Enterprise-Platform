"""Marketing, creative, campaign and marketplace listing domain records."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError


class MarketingStatus(StrEnum):
    DRAFT="draft"
    UNDER_REVIEW="under_review"
    REVIEWED="reviewed"
    APPROVED="approved"
    READY="ready"
    ACTIVE="active"
    PAUSED="paused"
    COMPLETED="completed"
    PUBLISHED="published"
    ARCHIVED="archived"


class AssetRightsStatus(StrEnum):
    UNKNOWN="unknown"
    PENDING_REVIEW="pending_review"
    VERIFIED="verified"
    REJECTED="rejected"


class CampaignChannel(StrEnum):
    ORGANIC_SOCIAL="organic_social"
    PAID_SOCIAL="paid_social"
    SEARCH_ADS="search_ads"
    EMAIL="email"
    MARKETPLACE="marketplace"
    DIRECT_OUTREACH="direct_outreach"


class ListingStatus(StrEnum):
    DRAFT="draft"
    UNDER_REVIEW="under_review"
    REVIEWED="reviewed"
    READY_FOR_OWNER="ready_for_owner"
    PUBLISHED="published"
    REJECTED="rejected"
    ARCHIVED="archived"


@dataclass(frozen=True,slots=True)
class BrandProfile:
    brand_id:str
    scope:Scope
    name:str
    positioning:str
    target_audience:str
    tone_of_voice:str
    approved_claims:tuple[str,...]
    brand_guideline_ref:str
    created_by:str
    created_at:str
    status:MarketingStatus=MarketingStatus.DRAFT
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("brand_id","name","positioning","target_audience","tone_of_voice","brand_guideline_ref","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        if not isinstance(self.approved_claims,tuple) or any(not isinstance(x,str) or not x.strip() for x in self.approved_claims):
            raise ValueError("Approved claims must be a tuple of non-empty text")
        object.__setattr__(self,"status",MarketingStatus(self.status))
        if self.status==MarketingStatus.APPROVED and not self.approval_ref:
            raise ValueError("Approved brand profile requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ProductMarketingBrief:
    product_brief_id:str
    scope:Scope
    brand_id:str
    product_ref:str
    product_name:str
    category:str
    description:str
    attributes:tuple[tuple[str,str],...]
    claim_evidence_refs:tuple[str,...]
    source_refs:tuple[str,...]
    prepared_by:str
    created_at:str
    status:MarketingStatus=MarketingStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("product_brief_id","brand_id","product_ref","product_name","category","description","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        if not isinstance(self.attributes,tuple) or not self.attributes:
            raise ValueError("Product attributes are required")
        if any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in self.attributes):
            raise ValueError("Product attributes must be key/value text")
        if len({k for k,_ in self.attributes})!=len(self.attributes): raise ValueError("Product attribute keys must be unique")
        for key in ("claim_evidence_refs","source_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} are required")
        object.__setattr__(self,"status",MarketingStatus(self.status))
        if self.status==MarketingStatus.REVIEWED and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed product brief requires an assessment actor and timestamp")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class CreativeAssetRecord:
    asset_id:str
    scope:Scope
    brand_id:str
    product_brief_id:str
    asset_type:str
    creative_prompt:str
    source_refs:tuple[str,...]
    rights_evidence_refs:tuple[str,...]
    created_by:str
    created_at:str
    rights_status:AssetRightsStatus=AssetRightsStatus.UNKNOWN
    rendered_asset_ref:str|None=None
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    status:MarketingStatus=MarketingStatus.DRAFT
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("asset_id","brand_id","product_brief_id","asset_type","creative_prompt","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        for key in ("source_refs","rights_evidence_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} are required")
        object.__setattr__(self,"rights_status",AssetRightsStatus(self.rights_status))
        object.__setattr__(self,"status",MarketingStatus(self.status))
        if self.status==MarketingStatus.REVIEWED and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed asset requires an assessment actor and timestamp")
        if self.status in {MarketingStatus.APPROVED,MarketingStatus.READY} and (
            self.rights_status!=AssetRightsStatus.VERIFIED or not self.rendered_asset_ref
        ):
            raise ValueError("Approved creative asset requires rendered output and verified usage rights")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class CampaignPlan:
    campaign_id:str
    scope:Scope
    brand_id:str
    objective:str
    audience:str
    channel:CampaignChannel
    planned_start:str
    planned_end:str
    budget_amount:Decimal
    currency:str
    approved_budget_ref:str
    content_asset_refs:tuple[str,...]
    created_by:str
    created_at:str
    status:MarketingStatus=MarketingStatus.DRAFT
    finance_review_ref:str|None=None
    owner_approval_ref:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("campaign_id","brand_id","objective","audience","planned_start","planned_end","currency","approved_budget_ref","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        object.__setattr__(self,"channel",CampaignChannel(self.channel))
        object.__setattr__(self,"status",MarketingStatus(self.status))
        if not isinstance(self.budget_amount,Decimal) or not self.budget_amount.is_finite() or self.budget_amount<0:
            raise ValueError("Campaign budget must be a non-negative Decimal")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("Currency must be three-letter uppercase code")
        if self.planned_end<self.planned_start: raise ValueError("Campaign dates are invalid")
        if not isinstance(self.content_asset_refs,tuple) or not self.content_asset_refs:
            raise ValueError("Campaign requires reviewed content assets")
        if self.status==MarketingStatus.APPROVED and not all((self.finance_review_ref,self.owner_approval_ref)):
            raise ValueError("Approved campaign requires Finance review and Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class MarketplaceListing:
    listing_id:str
    scope:Scope
    platform:str
    brand_id:str
    product_brief_id:str
    title:str
    description:str
    category:str
    price:Decimal
    currency:str
    asset_refs:tuple[str,...]
    claim_evidence_refs:tuple[str,...]
    prepared_by:str
    created_at:str
    status:ListingStatus=ListingStatus.DRAFT
    review_ref:str|None=None
    owner_approval_ref:str|None=None
    publication_evidence_ref:str|None=None
    external_listing_ref:str|None=None
    published_at:str|None=None
    publication_mode:str="manual"
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("listing_id","platform","brand_id","product_brief_id","title","description","category","currency","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        if not isinstance(self.price,Decimal) or not self.price.is_finite() or self.price<0:
            raise ValueError("Listing price must be a non-negative Decimal")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("Currency must be three-letter uppercase code")
        for key in ("asset_refs","claim_evidence_refs"):
            values=getattr(self,key)
            if not isinstance(values,tuple) or not values or any(not isinstance(x,str) or not x.strip() for x in values):
                raise ValueError(f"{key} are required")
        object.__setattr__(self,"status",ListingStatus(self.status))
        if self.status in {ListingStatus.REVIEWED,ListingStatus.READY_FOR_OWNER,ListingStatus.PUBLISHED} and not self.review_ref:
            raise ValueError("Reviewed listing requires an assessment reference")
        if self.status in {ListingStatus.READY_FOR_OWNER,ListingStatus.PUBLISHED} and not self.owner_approval_ref:
            raise ValueError("Ready/published listing requires Owner approval")
        if self.status==ListingStatus.PUBLISHED and not all((self.publication_evidence_ref,self.published_at,self.external_listing_ref)):
            raise ValueError("Published listing requires external publication evidence and listing reference")
        if self.publication_mode!="manual": raise ValueError("Marketplace publication remains manual in this release")


@dataclass(frozen=True,slots=True)
class CampaignPerformanceSnapshot:
    campaign_id:str
    scope:Scope
    period_start:str
    period_end:str
    impressions:int
    clicks:int
    leads:int
    conversions:int
    spend:Decimal
    currency:str
    source_evidence_refs:tuple[str,...]
    recorded_at:str
    snapshot_id:str=""
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("campaign_id","period_start","period_end","currency","recorded_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        for key in ("impressions","clicks","leads","conversions"):
            value=getattr(self,key)
            if isinstance(value,bool) or not isinstance(value,int) or value<0:
                raise ValueError(f"{key} must be a non-negative integer")
        if not isinstance(self.spend,Decimal) or not self.spend.is_finite() or self.spend<0:
            raise ValueError("Spend must be a non-negative Decimal")
        if self.period_end<self.period_start:
            raise ValueError("Performance reporting period is invalid")
        if self.clicks>self.impressions or self.leads>self.clicks or self.conversions>self.leads:
            raise ValueError("Campaign funnel metrics cannot exceed the preceding stage")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("Currency must be three-letter uppercase code")
        if not isinstance(self.source_evidence_refs,tuple) or not self.source_evidence_refs or any(not isinstance(x,str) or not x.strip() for x in self.source_evidence_refs):
            raise ValueError("Performance metrics require source evidence")
        if not isinstance(self.snapshot_id,str) or not self.snapshot_id.strip() or self.version<1:
            raise ValueError("Performance snapshot identity and version are required")


class LeadStatus(StrEnum):
    NEW="new"
    QUALIFIED="qualified"
    CONTACTED="contacted"
    DISQUALIFIED="disqualified"


@dataclass(frozen=True,slots=True)
class MarketingLeadRecord:
    lead_id:str
    scope:Scope
    source_channel:str
    source_ref:str
    contact_ref:str
    consent_basis:str
    consent_evidence_ref:str
    product_interest_ref:str
    assigned_owner_ref:str
    captured_by:str
    captured_at:str
    retention_until:str
    status:LeadStatus=LeadStatus.NEW
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("lead_id","source_channel","source_ref","contact_ref","consent_basis",
                    "consent_evidence_ref","product_interest_ref","assigned_owner_ref","captured_by","captured_at","retention_until"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise JurisdictionContextError("Activity jurisdiction context is required")
        object.__setattr__(self,"status",LeadStatus(self.status))
        if self.version<1: raise ValueError("Version must be positive")
        if self.retention_until < self.captured_at[:10]:
            raise ValueError("Lead retention deadline cannot predate capture")
