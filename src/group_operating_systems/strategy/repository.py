"""SQLite repository for scoped strategy and opportunity records."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition
from .models import (
    StrategicObjective,ObjectiveStatus,OpportunityRecord,OpportunityStage,
    MarketSizingAssessment,AssessmentStatus,BusinessCase,OpportunityRevenueEvidence,RevenueStage,
)


class StrategyRepositoryError(RuntimeError): pass
class StrategyRecordNotFound(StrategyRepositoryError): pass
class StrategyRecordConflict(StrategyRepositoryError): pass


class SQLiteStrategyRepository:
    _MODELS={"objective":StrategicObjective,"opportunity":OpportunityRecord,
        "market_sizing":MarketSizingAssessment,"business_case":BusinessCase,
        "revenue":OpportunityRevenueEvidence}
    _KEYS={"objective":"objective_id","opportunity":"opportunity_id",
        "market_sizing":"assessment_id","business_case":"case_id","revenue":"revenue_record_id"}
    _ENUMS={"objective":("status",ObjectiveStatus),"opportunity":("stage",OpportunityStage,"jurisdiction_context","jurisdiction_context"),
        "market_sizing":("status",AssessmentStatus),"business_case":("status",AssessmentStatus,"jurisdiction_context","jurisdiction_context"),
        "revenue":("stage",RevenueStage)}
    _DECIMALS={"objective":("baseline_value","target_value"),"opportunity":("forecast_value",),
        "market_sizing":("tam","sam","som"),"business_case":("forecast_revenue","startup_cost","operating_cost"),
        "revenue":("amount",)}
    _TUPLES={"objective":(),"opportunity":("source_refs","evidence_refs","stage_evidence_refs"),
        "market_sizing":("assumptions","evidence_refs"),"business_case":("assumptions","evidence_refs"),"revenue":()}
    _IMMUTABLE={
        "objective":("scope","title","description","owner_employee_ref","period_start","period_end","metric_name","baseline_value","target_value","unit","created_by","created_at"),
        "opportunity":("scope","title","market","geography","customer_problem","target_buyer_segment","proposed_solution","source_refs","evidence_refs","forecast_value","currency","created_by","created_at","linked_objective_ref"),
        "market_sizing":("scope","opportunity_id","methodology","currency","tam","sam","som","assumptions","evidence_refs","prepared_by","created_at"),
        "business_case":("scope","opportunity_id","revenue_model","forecast_revenue","startup_cost","operating_cost","currency","assumptions","evidence_refs","prepared_by","created_at"),
        "revenue":("jurisdiction_context",),
    }

    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_strategy_records (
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
            elif isinstance(value,tuple): value=list(value)
            data[f.name]=value
        return json.dumps(data,sort_keys=True,separators=(",",":"))

    @classmethod
    def _deserialize(cls,record_type,raw):
        data=json.loads(raw); scope=data["scope"]
        data["scope"]=Scope(scope["group_id"],company_id=scope.get("company_id"),business_id=scope.get("business_id"))
        jc=data.get("jurisdiction_context")
        if jc is None:
            data["jurisdiction_context"]=ActivityJurisdictionContext.egypt_default()
        else:
            data["jurisdiction_context"]=ActivityJurisdictionContext(
                cross_border=jc["cross_border"],country_codes=tuple(jc["country_codes"]),
                connection_type=jc.get("connection_type"),evidence_refs=tuple(jc.get("evidence_refs",())),
                review_status=CrossBorderReviewStatus(jc["review_status"]),reviewed_by=jc.get("reviewed_by"),
                determination_ref=jc.get("determination_ref"),owner_approval_ref=jc.get("owner_approval_ref"))
        enum_field,enum_type=cls._ENUMS[record_type]; data[enum_field]=enum_type(data[enum_field])
        for key in cls._DECIMALS[record_type]: data[key]=Decimal(data[key])
        for key in cls._TUPLES[record_type]: data[key]=tuple(data.get(key,[]))
        return cls._MODELS[record_type](**data)

    def create(self,record_type,record):
        if record_type not in self._MODELS or not isinstance(record,self._MODELS[record_type]):
            raise TypeError("Strategy record type/model mismatch")
        if record.version!=1: raise ValueError("New strategy records start at version 1")
        if record_type=="opportunity" and record.stage != OpportunityStage.DISCOVERED:
            raise ValueError("New opportunities must start as Discovered")
        if record_type not in {"revenue","opportunity"} and record.status != AssessmentStatus.DRAFT and record_type in {"market_sizing","business_case"}:
            raise ValueError("New assessments/business cases must start as Draft")
        if record_type=="objective" and record.status != ObjectiveStatus.DRAFT:
            raise ValueError("New strategic objectives must start as Draft")
        key=getattr(record,self._KEYS[record_type])
        try:
            self.connection.execute("INSERT INTO group_strategy_records VALUES (?,?,?,?,?,?,?,?)",
                (record_type,key,record.scope.group_id,record.scope.company_id,record.scope.business_id,
                 getattr(record,"status",getattr(record,"stage",None)).value if record_type!="revenue" else record.stage.value,
                 record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise StrategyRecordConflict(key) from exc
        return record

    def get(self,record_type,record_id):
        row=self.connection.execute("SELECT record_json FROM group_strategy_records WHERE record_type=? AND record_id=?",
            (record_type,record_id)).fetchone()
        if row is None: raise StrategyRecordNotFound(record_id)
        return self._deserialize(record_type,row[0])

    def save(self,record_type,record,*,expected_version):
        key=getattr(record,self._KEYS[record_type]); prior=self.get(record_type,key)
        immutable_fields=tuple(k for k in self._IMMUTABLE[record_type] if k!="jurisdiction_context")
        if any(getattr(prior,k)!=getattr(record,k) for k in immutable_fields):
            raise StrategyRecordConflict("Strategy record scope and source assumptions are immutable")
        try:
            validate_context_transition(prior.jurisdiction_context,record.jurisdiction_context)
        except ValueError as exc:
            raise StrategyRecordConflict("Strategy activity jurisdiction context transition is invalid") from exc
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        status=getattr(record,"status",getattr(record,"stage",None)).value
        cur=self.connection.execute("""UPDATE group_strategy_records SET status=?,version=?,record_json=?
            WHERE record_type=? AND record_id=? AND version=?""",
            (status,record.version,self._serialize(record),record_type,key,expected_version))
        if cur.rowcount!=1: raise StrategyRecordConflict(key)
        return record

    def list_for_scope(self,record_type,scope:Scope,*,limit=250):
        if record_type not in self._MODELS: raise ValueError("Unknown strategy record type")
        if not isinstance(scope,Scope): raise TypeError("Foundation scope required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_strategy_records
            WHERE record_type=? AND group_id=? AND company_id IS ? AND business_id IS ?
            ORDER BY record_id LIMIT ?""",(record_type,scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,row[0]) for row in rows)
