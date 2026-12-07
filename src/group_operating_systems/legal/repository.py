"""SQLite repository for scoped legal entity, contract and obligation records."""
from __future__ import annotations
import json,sqlite3
from enum import StrEnum
from dataclasses import fields
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition
from .models import (
    ContractRecord,ContractStatus,LegalEntityRecord,LegalEntityStatus,
    ComplianceObligation,ObligationStatus,
)


class LegalRepositoryError(RuntimeError): pass
class LegalRecordNotFound(LegalRepositoryError): pass
class LegalRecordConflict(LegalRepositoryError): pass


class SQLiteLegalRepository:
    _TYPES={"entity":LegalEntityRecord,"contract":ContractRecord,"obligation":ComplianceObligation}
    _IMMUTABLE={
        "entity":("scope","legal_name","jurisdiction_code","legal_form","registration_number","tax_registration_ref","official_registry_source_ref","created_by","created_at"),
        "contract":("scope","legal_entity_ref","counterparty_ref","contract_type","jurisdiction_code","title","source_document_ref","clause_evidence_refs","prepared_by","created_at","effective_date","expiry_date","value_amount","currency"),
        "obligation":("scope","legal_entity_ref","jurisdiction_code","obligation_type","description","competent_authority","official_source_ref","source_published_at","effective_from","due_at","responsible_employee_ref","created_by","created_at"),
    }

    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_legal_records (
            record_type TEXT NOT NULL, record_id TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, status TEXT NOT NULL, version INTEGER NOT NULL,
            record_json TEXT NOT NULL, PRIMARY KEY(record_type,record_id))""")

    @staticmethod
    def _scope_json(scope):
        return {"group_id":scope.group_id,"company_id":scope.company_id,"business_id":scope.business_id}

    @classmethod
    def _serialize(cls,record):
        data={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value=cls._scope_json(value)
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,ActivityJurisdictionContext):
                value={"cross_border":value.cross_border,"country_codes":list(value.country_codes),
                    "connection_type":value.connection_type,"evidence_refs":list(value.evidence_refs),
                    "review_status":value.review_status.value,"reviewed_by":value.reviewed_by,
                    "determination_ref":value.determination_ref,"owner_approval_ref":value.owner_approval_ref}
            elif isinstance(value,tuple): value=list(value)
            data[f.name]=value
        return json.dumps(data,sort_keys=True,separators=(",",":"))

    @classmethod
    def _deserialize(cls,record_type,raw):
        data=json.loads(raw); s=data["scope"]
        data["scope"]=Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id"))
        model=cls._TYPES[record_type]
        if record_type=="entity": data["status"]=LegalEntityStatus(data["status"])
        elif record_type=="contract":
            if "jurisdiction_context" in data:
                jc=data["jurisdiction_context"]
                data["jurisdiction_context"]=ActivityJurisdictionContext(
                    cross_border=jc["cross_border"],country_codes=tuple(jc["country_codes"]),
                    connection_type=jc.get("connection_type"),evidence_refs=tuple(jc.get("evidence_refs",())),
                    review_status=CrossBorderReviewStatus(jc["review_status"]),reviewed_by=jc.get("reviewed_by"),
                    determination_ref=jc.get("determination_ref"),owner_approval_ref=jc.get("owner_approval_ref"))
            data["status"]=ContractStatus(data["status"])
            data["clause_evidence_refs"]=tuple(data["clause_evidence_refs"])
        else:
            data["status"]=ObligationStatus(data["status"])
            if "jurisdiction_context" in data:
                jc=data["jurisdiction_context"]
                data["jurisdiction_context"]=ActivityJurisdictionContext(
                    cross_border=jc["cross_border"],country_codes=tuple(jc["country_codes"]),
                    connection_type=jc.get("connection_type"),evidence_refs=tuple(jc.get("evidence_refs",())),
                    review_status=CrossBorderReviewStatus(jc["review_status"]),reviewed_by=jc.get("reviewed_by"),
                    determination_ref=jc.get("determination_ref"),owner_approval_ref=jc.get("owner_approval_ref"))
        return model(**data)

    @staticmethod
    def _record_key(record_type,record):
        if record_type=="entity": return record.entity_ref
        if record_type=="contract": return record.contract_id
        if record_type=="obligation": return record.obligation_id
        raise ValueError("Unknown legal record type")

    def create(self,record_type:str,record):
        if record_type not in self._TYPES or not isinstance(record,self._TYPES[record_type]):
            raise TypeError("Record type and model do not match")
        if record.version!=1 or record.status.value!="draft":
            raise ValueError("New legal records must start as Draft version 1")
        key=self._record_key(record_type,record)
        try:
            self.connection.execute("INSERT INTO group_legal_records VALUES (?,?,?,?,?,?,?,?)",
                (record_type,key,record.scope.group_id,record.scope.company_id,record.scope.business_id,
                 record.status.value,record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise LegalRecordConflict(key) from exc
        return record

    def get(self,record_type,record_id):
        row=self.connection.execute("SELECT record_json FROM group_legal_records WHERE record_type=? AND record_id=?",
            (record_type,record_id)).fetchone()
        if row is None: raise LegalRecordNotFound(record_id)
        return self._deserialize(record_type,row[0])

    def save(self,record_type,record,*,expected_version:int):
        key=self._record_key(record_type,record)
        prior=self.get(record_type,key)
        if any(getattr(prior,k)!=getattr(record,k) for k in self._IMMUTABLE[record_type]):
            raise LegalRecordConflict("Legal record identity, scope, source and original terms are immutable")
        if record_type in {"contract", "obligation"}:
            try:
                validate_context_transition(prior.jurisdiction_context, record.jurisdiction_context)
            except ValueError as exc:
                raise LegalRecordConflict("Legal activity jurisdiction context transition is invalid") from exc
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        key=self._record_key(record_type,record)
        cur=self.connection.execute("""UPDATE group_legal_records SET status=?,version=?,record_json=?
            WHERE record_type=? AND record_id=? AND version=?""",
            (record.status.value,record.version,self._serialize(record),record_type,key,expected_version))
        if cur.rowcount!=1: raise LegalRecordConflict(key)
        return record

    def list_for_scope(self,record_type,scope:Scope,*,limit=250):
        if record_type not in self._TYPES: raise ValueError("Unknown legal record type")
        if not isinstance(scope,Scope): raise TypeError("Foundation scope required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_legal_records
            WHERE record_type=? AND group_id=? AND company_id IS ? AND business_id IS ?
            ORDER BY record_id LIMIT ?""",(record_type,scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,row[0]) for row in rows)

    def list_due_obligations_for_scope(self, scope: Scope, *, through_date: str, limit: int = 501):
        """Return a bounded, date-filtered due-obligation probe for fail-closed reads."""
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        if not isinstance(through_date, str) or len(through_date) != 10:
            raise ValueError("through_date must be an ISO date (YYYY-MM-DD)")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 501:
            raise ValueError("limit must be an integer between 1 and 501")
        rows = self.connection.execute(
            """SELECT record_json FROM group_legal_records
               WHERE record_type='obligation'
                 AND group_id=? AND company_id IS ? AND business_id IS ?
                 AND status='active'
                 AND substr(json_extract(record_json, '$.due_at'), 1, 10) <= ?
               ORDER BY json_extract(record_json, '$.due_at'), record_id
               LIMIT ?""",
            (scope.group_id, scope.company_id, scope.business_id, through_date, limit),
        ).fetchall()
        return tuple(self._deserialize("obligation", row[0]) for row in rows)
