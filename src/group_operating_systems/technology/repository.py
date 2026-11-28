"""Scoped SQLite persistence for Technology operating records."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from .models import (
    TechnologyServiceRecord,ChangeRequestRecord,ReleaseRecord,IncidentRecord,
    BackupEvidenceRecord,SecurityFindingRecord,SLOSnapshotRecord,
    TechStatus,ChangeStatus,ReleaseStatus,IncidentStatus,IncidentSeverity,BackupStatus,
    SecurityFindingStatus,
)


class TechnologyRepositoryError(RuntimeError): pass
class TechnologyRecordNotFound(TechnologyRepositoryError): pass
class TechnologyRecordConflict(TechnologyRepositoryError): pass


class SQLiteTechnologyRepository:
    _MODELS={"service":TechnologyServiceRecord,"change":ChangeRequestRecord,"release":ReleaseRecord,
        "incident":IncidentRecord,"backup":BackupEvidenceRecord,"security_finding":SecurityFindingRecord,
        "slo":SLOSnapshotRecord}
    _KEYS={"service":"service_id","change":"change_id","release":"release_id","incident":"incident_id",
        "backup":"backup_id","security_finding":"finding_id","slo":"snapshot_id"}
    _ENUMS={"service":{"status":TechStatus},"change":{"status":ChangeStatus},"release":{"status":ReleaseStatus},
        "incident":{"status":IncidentStatus,"severity":IncidentSeverity},"backup":{"status":BackupStatus},
        "security_finding":{"status":SecurityFindingStatus},"slo":{}}
    _DECIMALS={"service":(),"change":(),"release":(),"incident":(),"backup":(),
        "security_finding":(),"slo":("availability_percent","latency_p95_ms","error_rate_percent")}
    _TUPLES={"service":("dependencies",),"change":("test_evidence_refs",),"release":("test_evidence_refs",),
        "incident":("timeline_evidence_refs",),"backup":(),"security_finding":(),"slo":("source_evidence_refs",)}
    _IMMUTABLE={
        "service":("scope","name","description","owner_ref","criticality","data_classification","dependencies","runbook_ref","rto_minutes","rpo_minutes","created_by","created_at"),
        "change":("service_id","scope","summary","risk_level","impact_assessment_ref","rollback_plan_ref","test_evidence_refs","security_review_ref","requested_by","created_at"),
        "release":("service_id","scope","artifact_digest","source_commit","version_label","environment","test_evidence_refs","security_scan_ref","created_by","created_at"),
        "incident":("service_id","scope","severity","impact_summary","detected_at","opened_by","created_at"),
        "backup":("service_id","scope","dataset_ref","backup_object_ref","content_hash","encryption_evidence_ref","key_secret_alias","retention_until","completed_at"),
        "security_finding":("service_id","asset_ref","scope","severity","finding_source_ref","description","remediation_plan_ref","opened_by","created_at"),
        "slo":(),
    }

    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_technology_records (
            record_type TEXT NOT NULL, record_id TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, service_id TEXT, status TEXT NOT NULL,
            version INTEGER NOT NULL, record_json TEXT NOT NULL,
            PRIMARY KEY(record_type,record_id))""")

    @classmethod
    def _serialize(cls,record):
        data={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value={"group_id":value.group_id,"company_id":value.company_id,"business_id":value.business_id}
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,ActivityJurisdictionContext): value=value.to_dict()
            elif isinstance(value,Decimal): value=str(value)
            elif isinstance(value,tuple): value=list(value)
            data[f.name]=value
        return json.dumps(data,sort_keys=True,separators=(",",":"))

    @classmethod
    def _deserialize(cls,record_type,raw):
        d=json.loads(raw); s=d["scope"]
        d["scope"]=Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id"))
        if record_type == "service":
            d["jurisdiction_context"]=ActivityJurisdictionContext.from_dict(d.get("jurisdiction_context"))
        for key,enum_type in cls._ENUMS[record_type].items(): d[key]=enum_type(d[key])
        for key in cls._DECIMALS[record_type]: d[key]=Decimal(d[key])
        for key in cls._TUPLES[record_type]: d[key]=tuple(d.get(key,[]))
        return cls._MODELS[record_type](**d)

    def create(self,record_type,record):
        if record_type not in self._MODELS or not isinstance(record,self._MODELS[record_type]):
            raise TypeError("Technology record type/model mismatch")
        if record.version!=1: raise ValueError("New technology records start at version 1")
        initial={"service":TechStatus.DRAFT,"change":ChangeStatus.DRAFT,"release":ReleaseStatus.DRAFT,
            "incident":IncidentStatus.OPEN,"backup":BackupStatus.COMPLETED,
            "security_finding":SecurityFindingStatus.OPEN,"slo":None}[record_type]
        if initial is not None and record.status!=initial:
            raise ValueError("Technology record must start in initial state")
        key=getattr(record,self._KEYS[record_type])
        service_id=getattr(record,"service_id",None)
        status=record.status.value if hasattr(record,"status") else "recorded"
        try:
            self.connection.execute("INSERT INTO group_technology_records VALUES (?,?,?,?,?,?,?,?,?)",
                (record_type,key,record.scope.group_id,record.scope.company_id,record.scope.business_id,
                 service_id,status,record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise TechnologyRecordConflict(key) from exc
        return record

    def get(self,record_type,record_id):
        row=self.connection.execute("SELECT record_json FROM group_technology_records WHERE record_type=? AND record_id=?",
            (record_type,record_id)).fetchone()
        if row is None: raise TechnologyRecordNotFound(record_id)
        return self._deserialize(record_type,row[0])

    def save(self,record_type,record,*,expected_version):
        key=getattr(record,self._KEYS[record_type]); prior=self.get(record_type,key)
        if any(getattr(prior,k)!=getattr(record,k) for k in self._IMMUTABLE[record_type]):
            raise TechnologyRecordConflict("Technology record scope, source and original plan are immutable")
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        status=record.status.value if hasattr(record,"status") else "recorded"
        cur=self.connection.execute("""UPDATE group_technology_records SET status=?,version=?,record_json=?
            WHERE record_type=? AND record_id=? AND version=?""",
            (status,record.version,self._serialize(record),record_type,key,expected_version))
        if cur.rowcount!=1: raise TechnologyRecordConflict(key)
        return record

    def list_for_scope(self,record_type,scope:Scope,*,limit=250):
        if record_type not in self._MODELS: raise ValueError("Unknown Technology record type")
        if not isinstance(scope,Scope): raise TypeError("Foundation scope required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_technology_records
            WHERE record_type=? AND group_id=? AND company_id IS ? AND business_id IS ?
            ORDER BY record_id LIMIT ?""",(record_type,scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,x[0]) for x in rows)
