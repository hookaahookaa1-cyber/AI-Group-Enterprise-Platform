"""Scoped SQLite persistence for research intelligence evidence and reports."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields,replace
from decimal import Decimal
from enum import StrEnum
from typing import Protocol
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError, validate_context_transition
from .retrieval_policy import PolicyVerification,SourceRetrievalAuthorizationGrant
from .models import (
    ResearchSource,ResearchProject,ResearchEvidence,ResearchFinding,ResearchReport,
    ResearchStatus,ResearchSourceType,ResearchTrustTier,ResearchEvidenceStatus,ResearchFindingStatus,
    ResearchCoverageAssertion,ResearchCoverageDimension,ResearchCoverageDisposition,
    ResearchCoverageFreshness,
    ModelProcessingTransferApproval,
    ModelProcessingTransferApprovalRevocation,
)


class ResearchRepositoryError(RuntimeError): pass
class ResearchRecordNotFound(ResearchRepositoryError): pass
class ResearchRecordConflict(ResearchRepositoryError): pass


class SQLiteResearchRepository:
    _MODELS={"source":ResearchSource,"project":ResearchProject,"evidence":ResearchEvidence,
        "finding":ResearchFinding,"report":ResearchReport,"coverage_assertion":ResearchCoverageAssertion,
        "model_processing_transfer_approval":ModelProcessingTransferApproval,
        "model_processing_transfer_revocation":ModelProcessingTransferApprovalRevocation}
    _KEYS={"source":"source_id","project":"project_id","evidence":"evidence_id",
        "finding":"finding_id","report":"report_id","coverage_assertion":"assertion_id",
        "model_processing_transfer_approval":"approval_id",
        "model_processing_transfer_revocation":"revocation_id"}
    _ENUMS={"source":{"status":ResearchStatus,"source_type":ResearchSourceType,"trust_tier":ResearchTrustTier},
        "project":{"status":ResearchStatus},"evidence":{"status":ResearchEvidenceStatus},
        "finding":{"status":ResearchFindingStatus},"report":{"status":ResearchStatus},
        "coverage_assertion":{"status":ResearchStatus,"dimension":ResearchCoverageDimension,
            "coverage_disposition":ResearchCoverageDisposition,"freshness_state":ResearchCoverageFreshness},
        "model_processing_transfer_approval":{"status":ResearchStatus},
        "model_processing_transfer_revocation":{"status":ResearchStatus}}
    _DECIMALS={"source":(),"project":(),"evidence":(),"finding":("confidence",),"report":(),
        "coverage_assertion":(),"model_processing_transfer_approval":(),"model_processing_transfer_revocation":()}
    _TUPLES={"source":(),"project":("source_ids",),"evidence":(),"finding":("evidence_refs",),"report":("finding_refs",),
        "coverage_assertion":("evidence_refs",),
        "model_processing_transfer_approval":("evidence_ids","evidence_versions","evidence_content_hashes","policy_evidence_refs"),
        "model_processing_transfer_revocation":()}
    _IMMUTABLE={
        "source":("scope","name","source_type","trust_tier","source_locator","permitted_use","terms_ref","license_ref","access_policy_ref","robots_policy_ref","retrieval_mode","rate_limit_per_minute","created_by","created_at"),
        "project":("scope","title","research_question","decision_context","market","geography","period_start","period_end","methodology","source_ids","created_by","created_at","jurisdiction_context"),
        "evidence":("project_id","source_id","scope","source_url","publisher","title","published_at","retrieved_at","document_ref","content_hash","source_version","extraction_method","prepared_by"),
        "finding":("project_id","scope","claim","claim_type","evidence_refs","confidence","confidence_rationale","limitations","prepared_by","created_at"),
        "report":("project_id","scope","executive_summary","finding_refs","methodology","assumptions","limitations","recommendation","prepared_by","created_at"),
        "coverage_assertion":("source_id","source_version","assertion_version","scope","dimension","coverage_disposition",
            "claim_label","evidence_refs","freshness_state","created_by","created_at","canonical_ref",
            "taxonomy_id","taxonomy_version","coverage_period_start","coverage_period_end","limitations"),
        "model_processing_transfer_approval":(),
        "model_processing_transfer_revocation":(),
    }
    _APPEND_ONLY = {"model_processing_transfer_approval", "model_processing_transfer_revocation"}

    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_research_records (
            record_type TEXT NOT NULL, record_id TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, project_id TEXT, status TEXT NOT NULL,
            version INTEGER NOT NULL, record_json TEXT NOT NULL,
            PRIMARY KEY(record_type,record_id))""")
        connection.execute("""CREATE TABLE IF NOT EXISTS group_research_retrieval_grants (
            grant_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, source_version INTEGER NOT NULL,
            group_id TEXT NOT NULL, company_id TEXT, business_id TEXT, revoked INTEGER NOT NULL,
            record_json TEXT NOT NULL)""")
        connection.execute("""CREATE INDEX IF NOT EXISTS idx_research_retrieval_grants_source_scope
            ON group_research_retrieval_grants(source_id,source_version,group_id,company_id,business_id)""")

    @classmethod
    def _serialize(cls,record):
        data={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value={"group_id":value.group_id,"company_id":value.company_id,"business_id":value.business_id}
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,Decimal): value=str(value)
            elif isinstance(value,tuple): value=list(value)
            elif isinstance(value,ActivityJurisdictionContext):
                value={"cross_border":value.cross_border,"country_codes":list(value.country_codes),
                    "connection_type":value.connection_type,"evidence_refs":list(value.evidence_refs),
                    "review_status":value.review_status.value,"reviewed_by":value.reviewed_by,
                    "determination_ref":value.determination_ref,"owner_approval_ref":value.owner_approval_ref}
            data[f.name]=value
        return json.dumps(data,sort_keys=True,separators=(",",":"))

    @classmethod
    def _deserialize(cls,record_type,raw):
        d=json.loads(raw); s=d["scope"]
        d["scope"]=Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id"))
        if record_type=="project" and "jurisdiction_context" in d:
            context=d["jurisdiction_context"]
            context["country_codes"]=tuple(context["country_codes"])
            context["evidence_refs"]=tuple(context["evidence_refs"])
            from group_operating_systems.jurisdiction import CrossBorderReviewStatus
            context["review_status"]=CrossBorderReviewStatus(context["review_status"])
            d["jurisdiction_context"]=ActivityJurisdictionContext(**context)
        for key,enum_type in cls._ENUMS[record_type].items(): d[key]=enum_type(d[key])
        for key in cls._DECIMALS[record_type]: d[key]=Decimal(d[key])
        for key in cls._TUPLES[record_type]: d[key]=tuple(d.get(key,[]))
        return cls._MODELS[record_type](**d)

    def _validate_coverage_assertion_links(self, record):
        source = self.get("source", record.source_id)
        if (
            source.status != ResearchStatus.APPROVED
            or source.version != record.source_version
            or source.scope != record.scope
        ):
            raise ResearchRecordConflict("Coverage assertion source/version/Scope is not an exact approved match")
        for evidence_id in record.evidence_refs:
            evidence = self.get("evidence", evidence_id)
            if (
                evidence.source_id != record.source_id
                or evidence.scope != record.scope
                or evidence.status != ResearchEvidenceStatus.VERIFIED
            ):
                raise ResearchRecordConflict("Coverage assertion evidence must be VERIFIED for the same source and Scope")

    def create(self,record_type,record):
        if record_type not in self._MODELS or not isinstance(record,self._MODELS[record_type]):
            raise TypeError("Research record type/model mismatch")
        if record.version!=1: raise ValueError("New research records start at version 1")
        initial={"source":ResearchStatus.DRAFT,"project":ResearchStatus.DRAFT,
            "evidence":ResearchEvidenceStatus.CAPTURED,"finding":ResearchFindingStatus.DRAFT,
            "report":ResearchStatus.DRAFT,"coverage_assertion":ResearchStatus.DRAFT,
            "model_processing_transfer_approval":ResearchStatus.APPROVED,
            "model_processing_transfer_revocation":ResearchStatus.COMPLETED}[record_type]
        if record.status!=initial: raise ValueError("Research record must start in its initial state")
        if record_type == "coverage_assertion":
            self._validate_coverage_assertion_links(record)
        key=getattr(record,self._KEYS[record_type])
        project_id=getattr(record,"project_id",None)
        try:
            self.connection.execute("INSERT INTO group_research_records VALUES (?,?,?,?,?,?,?,?,?)",
                (record_type,key,record.scope.group_id,record.scope.company_id,record.scope.business_id,
                 project_id,record.status.value,record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise ResearchRecordConflict(key) from exc
        return record

    def get(self,record_type,record_id):
        row=self.connection.execute("SELECT record_json FROM group_research_records WHERE record_type=? AND record_id=?",
            (record_type,record_id)).fetchone()
        if row is None: raise ResearchRecordNotFound(record_id)
        return self._deserialize(record_type,row[0])

    def save(self,record_type,record,*,expected_version):
        if record_type in self._APPEND_ONLY:
            raise ResearchRecordConflict("Model-processing transfer approvals and revocations are append-only")
        key=getattr(record,self._KEYS[record_type]); prior=self.get(record_type,key)
        immutable=self._IMMUTABLE[record_type]
        if record_type=="project":
            immutable=tuple(key for key in immutable if key!="jurisdiction_context")
            try:
                validate_context_transition(prior.jurisdiction_context,record.jurisdiction_context)
            except JurisdictionContextError as exc:
                raise ResearchRecordConflict("Research activity jurisdiction transition is invalid") from exc
        if any(getattr(prior,k)!=getattr(record,k) for k in immutable):
            raise ResearchRecordConflict("Research source, scope, claim and original content are immutable")
        if record_type == "coverage_assertion":
            self._validate_coverage_assertion_links(record)
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        cur=self.connection.execute("""UPDATE group_research_records SET status=?,version=?,record_json=?
            WHERE record_type=? AND record_id=? AND version=?""",
            (record.status.value,record.version,self._serialize(record),record_type,key,expected_version))
        if cur.rowcount!=1: raise ResearchRecordConflict(key)
        return record


    @staticmethod
    def _serialize_retrieval_grant(grant):
        data = {}
        for field in fields(grant):
            value = getattr(grant, field.name)
            if isinstance(value, Scope):
                value = {"group_id": value.group_id, "company_id": value.company_id,
                         "business_id": value.business_id}
            elif isinstance(value, StrEnum):
                value = value.value
            data[field.name] = value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize_retrieval_grant(raw):
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(scope["group_id"], company_id=scope.get("company_id"),
                              business_id=scope.get("business_id"))
        for key in ("terms_verification", "license_verification",
                    "access_verification", "robots_verification"):
            data[key] = PolicyVerification(data[key])
        return SourceRetrievalAuthorizationGrant(**data)

    def create_retrieval_grant(self, grant):
        if not isinstance(grant, SourceRetrievalAuthorizationGrant):
            raise TypeError("D03 source retrieval authorization grant required")
        try:
            self.connection.execute(
                """INSERT INTO group_research_retrieval_grants
                VALUES (?,?,?,?,?,?,?,?)""",
                (grant.grant_id, grant.source_id, grant.source_version,
                 grant.scope.group_id, grant.scope.company_id, grant.scope.business_id,
                 int(grant.revoked), self._serialize_retrieval_grant(grant)),
            )
        except sqlite3.IntegrityError as exc:
            raise ResearchRecordConflict(grant.grant_id) from exc
        return grant

    def get_retrieval_grant(self, grant_id, *, scope):
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        row = self.connection.execute(
            """SELECT record_json FROM group_research_retrieval_grants
            WHERE grant_id=? AND group_id=? AND company_id IS ? AND business_id IS ?""",
            (grant_id, scope.group_id, scope.company_id, scope.business_id),
        ).fetchone()
        if row is None:
            return None
        return self._deserialize_retrieval_grant(row[0])

    def revoke_retrieval_grant(self, grant_id, *, scope):
        grant = self.get_retrieval_grant(grant_id, scope=scope)
        if grant is None:
            raise ResearchRecordNotFound(grant_id)
        if grant.revoked:
            return grant
        revoked = replace(grant, revoked=True)
        cursor = self.connection.execute(
            """UPDATE group_research_retrieval_grants
            SET revoked=1, record_json=?
            WHERE grant_id=? AND group_id=? AND company_id IS ? AND business_id IS ? AND revoked=0""",
            (self._serialize_retrieval_grant(revoked), grant_id, scope.group_id,
             scope.company_id, scope.business_id),
        )
        if cursor.rowcount != 1:
            raise ResearchRecordConflict(grant_id)
        return revoked

    def list_for_scope(self,record_type,scope:Scope,*,limit=250):
        if record_type not in self._MODELS: raise ValueError("Unknown research record type")
        if not isinstance(scope,Scope): raise TypeError("Foundation scope required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_research_records
            WHERE record_type=? AND group_id=? AND company_id IS ? AND business_id IS ?
            ORDER BY record_id LIMIT ?""",(record_type,scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,x[0]) for x in rows)

    def list_coverage_for_sources(self, source_refs, scope: Scope, *, limit=500):
        if not isinstance(source_refs, tuple) or not 1 <= len(source_refs) <= 100:
            raise ValueError("source_refs must be a non-empty tuple of at most 100 source/version pairs")
        normalized = []
        for item in source_refs:
            if (
                not isinstance(item, tuple) or len(item) != 2
                or not isinstance(item[0], str) or not item[0].strip()
                or isinstance(item[1], bool) or not isinstance(item[1], int) or item[1] < 1
            ):
                raise ValueError("Each source reference must contain an exact source ID and positive version")
            normalized.append((item[0], item[1]))
        if len(set(normalized)) != len(normalized):
            raise ValueError("source_refs must be unique")
        records = self.list_for_scope("coverage_assertion", scope, limit=limit)
        allowed = set(normalized)
        return tuple(
            record for record in records
            if (record.source_id, record.source_version) in allowed
        )

    def list_for_project(self,record_type,project_id,scope:Scope,*,limit=250):
        if record_type not in {"evidence","finding","report"}: raise ValueError("Record type is not project-linked")
        if not isinstance(scope,Scope): raise TypeError("Foundation scope required")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows=self.connection.execute("""SELECT record_json FROM group_research_records
            WHERE record_type=? AND project_id=? AND group_id=? AND company_id IS ? AND business_id IS ?
            ORDER BY record_id LIMIT ?""",(record_type,project_id,scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._deserialize(record_type,x[0]) for x in rows)


class ResearchRepository(Protocol):
    """Structural repository contract shared by SQLite and PostgreSQL adapters.

    Implementations must use the caller's transaction and preserve exact-scope
    reads, immutable source/evidence identity and optimistic version checks.
    """
    def create(self, record_type, record): ...
    def get(self, record_type, record_id): ...
    def save(self, record_type, record, *, expected_version): ...
    def create_retrieval_grant(self, grant): ...
    def get_retrieval_grant(self, grant_id, *, scope): ...
    def revoke_retrieval_grant(self, grant_id, *, scope): ...
    def list_for_scope(self, record_type, scope, *, limit=250): ...
    def list_for_project(self, record_type, project_id, scope, *, limit=250): ...
    def list_coverage_for_sources(self, source_refs, scope, *, limit=500): ...
