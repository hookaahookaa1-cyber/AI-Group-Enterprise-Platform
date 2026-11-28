"""Scoped SQLite persistence for Marketing & Communications records."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition
from .models import (
    BrandProfile,MarketingStatus,ProductMarketingBrief,CreativeAssetRecord,AssetRightsStatus,
    CampaignPlan,CampaignChannel,MarketplaceListing,ListingStatus,
    CampaignPerformanceSnapshot,MarketingLeadRecord,LeadStatus,
)


class MarketingRepositoryError(RuntimeError): pass
class MarketingRecordNotFound(MarketingRepositoryError): pass
class MarketingRecordConflict(MarketingRepositoryError): pass


class SQLiteMarketingRepository:
    _MODELS={"brand":BrandProfile,"product_brief":ProductMarketingBrief,"asset":CreativeAssetRecord,
        "campaign":CampaignPlan,"listing":MarketplaceListing,"performance":CampaignPerformanceSnapshot,"lead":MarketingLeadRecord}
    _KEYS={"brand":"brand_id","product_brief":"product_brief_id","asset":"asset_id",
        "campaign":"campaign_id","listing":"listing_id","performance":"snapshot_id","lead":"lead_id"}
    _IMMUTABLE={
        "brand":("scope","name","positioning","target_audience","tone_of_voice","approved_claims","brand_guideline_ref","created_by","created_at"),
        "product_brief":("scope","brand_id","product_ref","product_name","category","description","attributes","claim_evidence_refs","source_refs","prepared_by","created_at"),
        "asset":("scope","brand_id","product_brief_id","asset_type","creative_prompt","source_refs","rights_evidence_refs","created_by","created_at"),
        "campaign":("scope","brand_id","objective","audience","channel","planned_start","planned_end","budget_amount","currency","approved_budget_ref","content_asset_refs","created_by","created_at"),
        "listing":("scope","platform","brand_id","product_brief_id","title","description","category","price","currency","asset_refs","claim_evidence_refs","prepared_by","created_at","publication_mode"),
        "performance":("scope","campaign_id","period_start","period_end","impressions","clicks","leads","conversions","spend","currency","source_evidence_refs","recorded_at","snapshot_id"),
        "lead":("scope","source_channel","source_ref","contact_ref","consent_basis","consent_evidence_ref","product_interest_ref","assigned_owner_ref","captured_by","captured_at","retention_until"),
    }

    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_marketing_records (
            record_type TEXT NOT NULL, record_id TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, status TEXT NOT NULL, version INTEGER NOT NULL,
            record_json TEXT NOT NULL, PRIMARY KEY(record_type,record_id))""")

    @classmethod
    def _serialize(cls,record):
        data={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value={"group_id":value.group_id,"company_id":value.company_id,"business_id":value.business_id}
            elif isinstance(value,ActivityJurisdictionContext):
                value={"cross_border":value.cross_border,"country_codes":list(value.country_codes),
                    "connection_type":value.connection_type,"evidence_refs":list(value.evidence_refs),
                    "review_status":value.review_status.value,"reviewed_by":value.reviewed_by,
                    "determination_ref":value.determination_ref,"owner_approval_ref":value.owner_approval_ref}
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,Decimal): value=str(value)
            elif isinstance(value,tuple): value=[list(x) if isinstance(x,tuple) else x for x in value]
            data[f.name]=value
        return json.dumps(data,sort_keys=True,separators=(",",":"))

    @classmethod
    def _deserialize(cls,record_type,raw):
        d=json.loads(raw); s=d["scope"]
        d["scope"]=Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id"))
        jc=d.get("jurisdiction_context")
        if jc is None:
            d["jurisdiction_context"]=ActivityJurisdictionContext.egypt_default()
        else:
            d["jurisdiction_context"]=ActivityJurisdictionContext(
                cross_border=jc["cross_border"],country_codes=tuple(jc["country_codes"]),
                connection_type=jc.get("connection_type"),evidence_refs=tuple(jc.get("evidence_refs",())),
                review_status=CrossBorderReviewStatus(jc["review_status"]),reviewed_by=jc.get("reviewed_by"),
                determination_ref=jc.get("determination_ref"),owner_approval_ref=jc.get("owner_approval_ref"))
        enum_fields={
            "brand":{"status":MarketingStatus},
            "product_brief":{"status":MarketingStatus},
            "asset":{"status":MarketingStatus,"rights_status":AssetRightsStatus},
            "campaign":{"status":MarketingStatus,"channel":CampaignChannel},
            "listing":{"status":ListingStatus},
            "performance":{}, "lead":{"status":LeadStatus},
        }[record_type]
        for key,enum_type in enum_fields.items(): d[key]=enum_type(d[key])
        decimal_fields={"brand":(),"product_brief":(),"asset":(),"campaign":("budget_amount",),
            "listing":("price",),"performance":("spend",),"lead":()}[record_type]
        for key in decimal_fields: d[key]=Decimal(d[key])
        tuple_fields={"brand":("approved_claims",),"product_brief":("attributes","claim_evidence_refs","source_refs"),
            "asset":("source_refs","rights_evidence_refs"),"campaign":("content_asset_refs",),
            "listing":("asset_refs","claim_evidence_refs"),"performance":("source_evidence_refs",),"lead":()}[record_type]
        for key in tuple_fields:
            d[key]=tuple(tuple(x) if isinstance(x,list) else x for x in d.get(key,[]))
        return cls._MODELS[record_type](**d)

    def create(self,record_type,record):
        if record_type not in self._MODELS or not isinstance(record,self._MODELS[record_type]):
            raise TypeError("Marketing record type/model mismatch")
        if record.version!=1: raise ValueError("New Marketing records start at version 1")
        if record_type=="listing":
            if record.status!=ListingStatus.DRAFT: raise ValueError("New listings must start as Draft")
        elif record_type=="performance":
            if record.version!=1: raise ValueError("New performance snapshots start at version 1")
        elif record_type=="lead":
            if record.status!=LeadStatus.NEW: raise ValueError("New leads must start as New")
        elif record.status!=MarketingStatus.DRAFT:
            raise ValueError("New Marketing records must start as Draft")
        key=getattr(record,self._KEYS[record_type])
        try:
            self.connection.execute("INSERT INTO group_marketing_records VALUES (?,?,?,?,?,?,?,?)",
                (record_type,key,record.scope.group_id,record.scope.company_id,record.scope.business_id,
                 (record.status.value if record_type!="performance" else "recorded"),record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise MarketingRecordConflict(key) from exc
        return record

    def get(self,record_type,record_id):
        row=self.connection.execute("SELECT record_json FROM group_marketing_records WHERE record_type=? AND record_id=?",
            (record_type,record_id)).fetchone()
        if row is None: raise MarketingRecordNotFound(record_id)
        return self._deserialize(record_type,row[0])

    def save(self,record_type,record,*,expected_version):
        key=getattr(record,self._KEYS[record_type]); prior=self.get(record_type,key)
        immutable_fields=tuple(k for k in self._IMMUTABLE[record_type] if k!="jurisdiction_context")
        if any(getattr(prior,k)!=getattr(record,k) for k in immutable_fields):
            raise MarketingRecordConflict("Marketing record scope, source facts and original plan are immutable")
        try:
            validate_context_transition(prior.jurisdiction_context,record.jurisdiction_context)
        except ValueError as exc:
            raise MarketingRecordConflict("Marketing activity jurisdiction context transition is invalid") from exc
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        cur=self.connection.execute("""UPDATE group_marketing_records SET status=?,version=?,record_json=?
            WHERE record_type=? AND record_id=? AND version=?""",
            (record.status.value,record.version,self._serialize(record),record_type,key,expected_version))
        if cur.rowcount!=1: raise MarketingRecordConflict(key)
        return record

    def list_for_scope(self,record_type,scope:Scope,*,limit=250):
        if record_type not in self._MODELS: raise ValueError("Unknown Marketing record type")
        if not isinstance(scope,Scope): raise TypeError("Foundation scope required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_marketing_records
            WHERE record_type=? AND group_id=? AND company_id IS ? AND business_id IS ?
            ORDER BY record_id LIMIT ?""",(record_type,scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,x[0]) for x in rows)
