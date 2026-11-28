"""SQLite persistence for source-backed jurisdictional tax-rule evidence."""
from __future__ import annotations
import json,sqlite3
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition
from .tax import TaxRuleEvidence,TaxRuleStatus


class TaxEvidenceConflict(RuntimeError): pass
class TaxEvidenceNotFound(RuntimeError): pass


class SQLiteTaxEvidenceRepository:
    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_tax_rule_evidence (
            rule_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT,
            business_id TEXT, jurisdiction_code TEXT NOT NULL, legal_entity_ref TEXT NOT NULL,
            tax_period TEXT NOT NULL, version INTEGER NOT NULL, record_json TEXT NOT NULL)""")

    @staticmethod
    def _serialize(x):
        return json.dumps({"rule_id":x.rule_id,"scope":{"group_id":x.scope.group_id,"company_id":x.scope.company_id,"business_id":x.scope.business_id},
            "jurisdiction_code":x.jurisdiction_code,"legal_entity_ref":x.legal_entity_ref,
            "tax_registration_ref":x.tax_registration_ref,"activity_code":x.activity_code,"tax_type":x.tax_type,
            "tax_period":x.tax_period,"rule_reference":x.rule_reference,"parameters":[list(p) for p in x.parameters],
            "official_source_ref":x.official_source_ref,"source_publisher":x.source_publisher,
            "source_published_at":x.source_published_at,"source_retrieved_at":x.source_retrieved_at,
            "effective_from":x.effective_from,"effective_to":x.effective_to,"created_by":x.created_by,
            "created_at":x.created_at,"status":x.status.value,"reviewed_by":x.reviewed_by,
            "reviewed_at":x.reviewed_at,"version":x.version,"approval_ref":x.approval_ref,
            "jurisdiction_context":{"cross_border":x.jurisdiction_context.cross_border,
                "country_codes":list(x.jurisdiction_context.country_codes),
                "connection_type":x.jurisdiction_context.connection_type,
                "evidence_refs":list(x.jurisdiction_context.evidence_refs),
                "review_status":x.jurisdiction_context.review_status.value,
                "reviewed_by":x.jurisdiction_context.reviewed_by,
                "determination_ref":x.jurisdiction_context.determination_ref,
                "owner_approval_ref":x.jurisdiction_context.owner_approval_ref}},sort_keys=True,separators=(",",":"))

    @staticmethod
    def _deserialize(raw):
        d=json.loads(raw); s=d["scope"]
        jc=d.get("jurisdiction_context")
        context=ActivityJurisdictionContext() if jc is None else ActivityJurisdictionContext(
            cross_border=jc["cross_border"],country_codes=tuple(jc["country_codes"]),
            connection_type=jc.get("connection_type"),evidence_refs=tuple(jc.get("evidence_refs",())),
            review_status=CrossBorderReviewStatus(jc["review_status"]),reviewed_by=jc.get("reviewed_by"),
            determination_ref=jc.get("determination_ref"),owner_approval_ref=jc.get("owner_approval_ref"))
        return TaxRuleEvidence(d["rule_id"],Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id")),
            d["jurisdiction_code"],d["legal_entity_ref"],d["tax_registration_ref"],d["activity_code"],
            d["tax_type"],d["tax_period"],d["rule_reference"],tuple(tuple(x) for x in d["parameters"]),
            d["official_source_ref"],d["source_publisher"],d.get("source_published_at",""),
            d["source_retrieved_at"],d["effective_from"],d.get("effective_to"),d["created_by"],d["created_at"],
            TaxRuleStatus(d["status"]),d.get("reviewed_by"),d.get("reviewed_at"),d["version"],d.get("approval_ref"),context)

    def create(self,record:TaxRuleEvidence):
        if not isinstance(record,TaxRuleEvidence) or record.version!=1 or record.status!=TaxRuleStatus.DRAFT:
            raise ValueError("New tax evidence must begin as Draft version 1")
        try:
            self.connection.execute("INSERT INTO group_tax_rule_evidence VALUES (?,?,?,?,?,?,?,?,?)",
                (record.rule_id,record.scope.group_id,record.scope.company_id,record.scope.business_id,
                 record.jurisdiction_code,record.legal_entity_ref,record.tax_period,record.version,self._serialize(record)))
        except sqlite3.IntegrityError as exc: raise TaxEvidenceConflict(record.rule_id) from exc
        return record

    def get(self,rule_id):
        row=self.connection.execute("SELECT record_json FROM group_tax_rule_evidence WHERE rule_id=?",(rule_id,)).fetchone()
        if row is None: raise TaxEvidenceNotFound(rule_id)
        return self._deserialize(row[0])

    def save(self,record:TaxRuleEvidence,*,expected_version:int):
        prior=self.get(record.rule_id)
        immutable=("scope","jurisdiction_code","legal_entity_ref","tax_registration_ref","activity_code",
            "tax_type","tax_period","rule_reference","parameters","official_source_ref","source_publisher",
            "source_published_at","source_retrieved_at","effective_from","effective_to","created_by","created_at")
        if any(getattr(prior,k)!=getattr(record,k) for k in immutable):
            raise TaxEvidenceConflict("Tax evidence provenance and applicability scope are immutable")
        try:
            validate_context_transition(prior.jurisdiction_context, record.jurisdiction_context)
        except ValueError as exc:
            raise TaxEvidenceConflict("Tax evidence jurisdiction context transition is invalid") from exc
        if prior.status in {TaxRuleStatus.ACTIVE,TaxRuleStatus.SUPERSEDED}:
            raise TaxEvidenceConflict("Active/superseded tax evidence requires a new versioned record")
        if record.version!=expected_version+1: raise ValueError("Tax evidence version must increment exactly once")
        cur=self.connection.execute("UPDATE group_tax_rule_evidence SET version=?,record_json=? WHERE rule_id=? AND version=?",
            (record.version,self._serialize(record),record.rule_id,expected_version))
        if cur.rowcount!=1: raise TaxEvidenceConflict(record.rule_id)
        return record

    def list_for_scope(self,scope:Scope,*,jurisdiction_code:str,legal_entity_ref:str,tax_period:str):
        rows=self.connection.execute("""SELECT record_json FROM group_tax_rule_evidence
            WHERE group_id=? AND company_id IS ? AND business_id IS ?
              AND jurisdiction_code=? AND legal_entity_ref=? AND tax_period=?
            ORDER BY rule_id""",(scope.group_id,scope.company_id,scope.business_id,
            jurisdiction_code,legal_entity_ref,tax_period)).fetchall()
        return tuple(self._deserialize(x[0]) for x in rows)
