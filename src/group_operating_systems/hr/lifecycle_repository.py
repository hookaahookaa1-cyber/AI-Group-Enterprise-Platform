"""SQLite repository for HR lifecycle, learning and performance records."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from .lifecycle_models import (
    OnboardingRecord,OffboardingRecord,TrainingAssignment,PerformanceReviewRecord,
    HRLifecycleStatus,TrainingAssignmentStatus,PerformanceReviewStatus,
)


class HRLifecycleRepositoryError(RuntimeError): pass
class HRLifecycleRecordNotFound(HRLifecycleRepositoryError): pass
class HRLifecycleConflict(HRLifecycleRepositoryError): pass


class SQLiteHRLifecycleRepository:
    _MODELS={"onboarding":OnboardingRecord,"offboarding":OffboardingRecord,
        "training":TrainingAssignment,"performance_review":PerformanceReviewRecord}
    _KEYS={"onboarding":"onboarding_id","offboarding":"offboarding_id",
        "training":"assignment_id","performance_review":"review_id"}
    _STATUSES={"onboarding":HRLifecycleStatus,"offboarding":HRLifecycleStatus,
        "training":TrainingAssignmentStatus,"performance_review":PerformanceReviewStatus}
    _IMMUTABLE={
        "onboarding":("employee_id","scope","planned_start_at","role_assignment_ref","manager_employee_ref","identity_evidence_ref","required_training_refs","checklist_evidence_refs","created_by","created_at","retention_until"),
        "offboarding":("employee_id","scope","effective_at","reason_code","initiated_by","created_at","retention_until"),
        "training":("employee_id","scope","competency_id","course_ref","provider","due_at","assigned_by","created_at","retention_until"),
        "performance_review":("employee_id","scope","period_start","period_end","objective_refs","metric_evidence_refs","findings_summary_ref","development_plan_ref","prepared_by","created_at","retention_until"),
    }

    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_hr_lifecycle_records (
            record_type TEXT NOT NULL, record_id TEXT NOT NULL, employee_id TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, status TEXT NOT NULL, version INTEGER NOT NULL, record_json TEXT NOT NULL,
            PRIMARY KEY(record_type,record_id))""")

    @classmethod
    def _serialize(cls,record):
        data={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value={"group_id":value.group_id,"company_id":value.company_id,"business_id":value.business_id}
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,ActivityJurisdictionContext): value=value.to_dict()
            elif isinstance(value,tuple): value=list(value)
            data[f.name]=value
        return json.dumps(data,sort_keys=True,separators=(",",":"))

    @classmethod
    def _deserialize(cls,record_type,raw):
        data=json.loads(raw); data["scope"]=Scope(data["scope"]["group_id"],company_id=data["scope"].get("company_id"),business_id=data["scope"].get("business_id"))
        if record_type in {"onboarding", "offboarding"}:
            data["jurisdiction_context"]=ActivityJurisdictionContext.from_dict(data.get("jurisdiction_context"))
        data["status"]=cls._STATUSES[record_type](data["status"])
        for key,value in tuple(data.items()):
            if isinstance(value,list): data[key]=tuple(value)
        return cls._MODELS[record_type](**data)

    def create(self,record_type,record):
        if record_type not in self._MODELS or not isinstance(record,self._MODELS[record_type]):
            raise TypeError("HR lifecycle record type/model mismatch")
        if record.version!=1: raise ValueError("New HR lifecycle records start at version 1")
        expected={"onboarding":"draft","offboarding":"draft","training":"assigned","performance_review":"draft"}[record_type]
        if record.status.value!=expected: raise ValueError("New HR lifecycle records must start in initial state")
        key=getattr(record,self._KEYS[record_type])
        try:
            self.connection.execute("INSERT INTO group_hr_lifecycle_records VALUES (?,?,?,?,?,?,?,?,?)",
                (record_type,key,record.employee_id,record.scope.group_id,record.scope.company_id,record.scope.business_id,record.status.value,record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise HRLifecycleConflict(key) from exc
        return record

    def get(self,record_type,record_id):
        row=self.connection.execute("SELECT record_json FROM group_hr_lifecycle_records WHERE record_type=? AND record_id=?",
            (record_type,record_id)).fetchone()
        if row is None: raise HRLifecycleRecordNotFound(record_id)
        return self._deserialize(record_type,row[0])

    def save(self,record_type,record,*,expected_version):
        key=getattr(record,self._KEYS[record_type]); prior=self.get(record_type,key)
        if any(getattr(prior,k)!=getattr(record,k) for k in self._IMMUTABLE[record_type]):
            raise HRLifecycleConflict("HR workflow identity, scope and original inputs are immutable")
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        cur=self.connection.execute("""UPDATE group_hr_lifecycle_records SET status=?,version=?,record_json=?
            WHERE record_type=? AND record_id=? AND version=?""",
            (record.status.value,record.version,self._serialize(record),record_type,key,expected_version))
        if cur.rowcount!=1: raise HRLifecycleConflict(key)
        return record

    def list_for_employee(self,record_type,employee_id,*,scope:Scope,limit=250):
        if record_type not in self._MODELS: raise ValueError("Unknown HR workflow record type")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_hr_lifecycle_records
            WHERE record_type=? AND employee_id=? AND group_id=? AND company_id IS ? AND business_id IS ? ORDER BY record_id LIMIT ?""",
            (record_type,employee_id,scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,x[0]) for x in rows)
