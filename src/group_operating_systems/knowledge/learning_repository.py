"""SQLite persistence for learning paths, assignments and assessment results."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from .learning_models import (
    LearningModule,LearningAssessment,LearningPath,LearningAssignment,LearningResult,
    LearningStatus,LearningAssignmentStatus,LearnerType,
)


class LearningRepositoryError(RuntimeError): pass
class LearningRecordNotFound(LearningRepositoryError): pass
class LearningRecordConflict(LearningRepositoryError): pass


class SQLiteLearningRepository:
    _MODELS={"module":LearningModule,"assessment":LearningAssessment,"path":LearningPath,
        "assignment":LearningAssignment,"result":LearningResult}
    _KEYS={"module":"module_id","assessment":"assessment_id","path":"path_id",
        "assignment":"assignment_id","result":"result_id"}
    _ENUMS={"module":{"status":LearningStatus},"assessment":{"status":LearningStatus},
        "path":{"status":LearningStatus},"assignment":{"status":LearningAssignmentStatus,"learner_type":LearnerType},
        "result":{}}
    _DECIMALS={"module":(),"assessment":("passing_score",),"path":(),"assignment":(),"result":("score",)}
    _TUPLES={"module":("knowledge_record_refs","competency_refs"),
        "assessment":(),"path":("target_role_refs","competency_targets","module_refs"),
        "assignment":("completion_result_refs",),"result":("evidence_refs",)}
    _IMMUTABLE={
        "module":("scope","title","description","knowledge_record_refs","competency_refs","duration_minutes","owner_ref","created_at"),
        "assessment":("scope","module_id","rubric_ref","evaluation_suite_ref","evaluation_suite_version","passing_score","max_attempts","assessor_policy_ref","created_by","created_at"),
        "path":("scope","title","description","target_role_refs","competency_targets","module_refs","owner_ref","created_at"),
        "assignment":("scope","learner_ref","learner_type","path_ref","assigned_by","due_at","created_at"),
        "result":(),
    }

    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_learning_records (
            record_type TEXT NOT NULL, record_id TEXT NOT NULL, group_id TEXT NOT NULL,
            learner_ref TEXT, status TEXT NOT NULL, version INTEGER NOT NULL,
            record_json TEXT NOT NULL, PRIMARY KEY(record_type,record_id))""")

    @classmethod
    def _serialize(cls,record):
        data={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value={"group_id":value.group_id}
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,ActivityJurisdictionContext): value=value.to_dict()
            elif isinstance(value,Decimal): value=str(value)
            elif isinstance(value,tuple): value=[list(x) if isinstance(x,tuple) else x for x in value]
            data[f.name]=value
        return json.dumps(data,sort_keys=True,separators=(",",":"))

    @classmethod
    def _deserialize(cls,record_type,raw):
        d=json.loads(raw); d["scope"]=Scope(d["scope"]["group_id"])
        if record_type in {"module", "assessment", "path"}:
            d["jurisdiction_context"]=ActivityJurisdictionContext.from_dict(d.get("jurisdiction_context"))
        for key,enum_type in cls._ENUMS[record_type].items(): d[key]=enum_type(d[key])
        for key in cls._DECIMALS[record_type]: d[key]=Decimal(d[key])
        for key in cls._TUPLES[record_type]:
            d[key]=tuple(tuple(x) if isinstance(x,list) else x for x in d.get(key,[]))
        return cls._MODELS[record_type](**d)

    def create(self,record_type,record):
        if record_type not in self._MODELS or not isinstance(record,self._MODELS[record_type]):
            raise TypeError("Learning record type/model mismatch")
        if record.version!=1: raise ValueError("New learning records start at version 1")
        expected={"module":"draft","assessment":"draft","path":"draft","assignment":"assigned","result":"immutable"}[record_type]
        status=getattr(record,"status",None)
        if expected!="immutable" and status.value!=expected:
            raise ValueError("Learning record is not in its initial state")
        key=getattr(record,self._KEYS[record_type])
        learner=getattr(record,"learner_ref",None)
        status_value=status.value if status is not None else "recorded"
        try:
            self.connection.execute("INSERT INTO group_learning_records VALUES (?,?,?,?,?,?,?)",
                (record_type,key,record.scope.group_id,learner,status_value,record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise LearningRecordConflict(key) from exc
        return record

    def get(self,record_type,record_id):
        row=self.connection.execute("SELECT record_json FROM group_learning_records WHERE record_type=? AND record_id=?",
            (record_type,record_id)).fetchone()
        if row is None: raise LearningRecordNotFound(record_id)
        return self._deserialize(record_type,row[0])

    def save(self,record_type,record,*,expected_version):
        key=getattr(record,self._KEYS[record_type]); prior=self.get(record_type,key)
        if any(getattr(prior,k)!=getattr(record,k) for k in self._IMMUTABLE[record_type]):
            raise LearningRecordConflict("Learning record source, scope and identity are immutable")
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        status=getattr(record,"status",None)
        cur=self.connection.execute("""UPDATE group_learning_records SET status=?,version=?,record_json=?
            WHERE record_type=? AND record_id=? AND version=?""",
            (status.value if status is not None else "recorded",record.version,self._serialize(record),
             record_type,key,expected_version))
        if cur.rowcount!=1: raise LearningRecordConflict(key)
        return record

    def list_for_scope(self,record_type,scope:Scope,*,limit=250):
        if record_type not in self._MODELS: raise ValueError("Unknown learning record type")
        if not isinstance(scope,Scope) or scope.company_id is not None or scope.business_id is not None:
            raise ValueError("Learning reads require Group scope")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_learning_records
            WHERE record_type=? AND group_id=? ORDER BY record_id LIMIT ?""",
            (record_type,scope.group_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,x[0]) for x in rows)

    def list_for_learner(self,learner_ref,scope:Scope,*,limit=250):
        if not isinstance(scope,Scope) or scope.company_id is not None or scope.business_id is not None:
            raise ValueError("Learning reads require Group scope")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_learning_records
            WHERE record_type='assignment' AND learner_ref=? AND group_id=? ORDER BY record_id LIMIT ?""",
            (learner_ref,scope.group_id,limit)).fetchall()
        return tuple(self._deserialize("assignment",x[0]) for x in rows)
