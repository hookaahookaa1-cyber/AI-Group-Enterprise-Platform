"""Authorized lifecycle for official-source, jurisdiction-specific tax evidence."""
from __future__ import annotations
from dataclasses import replace
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.jurisdiction import JurisdictionContextError
from .tax import TaxRuleEvidence,TaxRuleStatus
from .tax_repository import SQLiteTaxEvidenceRepository


class TaxEvidenceServiceError(RuntimeError): pass


class TaxEvidenceApplicationService:
    def __init__(self,*,context_verifier,authorizer,entity_verifier,source_verifier,
                 qualified_reviewer,approval_verifier,repository:SQLiteTaxEvidenceRepository,
                 audit_sink,transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str]):
        required={"tax.evidence.create","tax.evidence.review","tax.evidence.activate","tax.evidence.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact tax evidence permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.entity_verifier=entity_verifier; self.source_verifier=source_verifier
        self.qualified_reviewer=qualified_reviewer; self.approval_verifier=approval_verifier
        self.repository=repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise TaxEvidenceServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise TaxEvidenceServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,action,correlation_id):
        self.audit_sink.record_tax_evidence_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,rule_id=record.rule_id,
            action=action,status=record.status.value,version=record.version,correlation_id=correlation_id)

    def create_draft(self,context,record:TaxRuleEvidence,*,correlation_id:str):
        trusted=self._trusted(context); self._authorize(trusted,"tax.evidence.create",record.scope)
        if record.status!=TaxRuleStatus.DRAFT or record.created_by!=trusted.principal.employee_id:
            raise TaxEvidenceServiceError("Only the authenticated preparer may create a Draft tax evidence record")
        if not self.entity_verifier.verify_registered_entity(record.legal_entity_ref,
            record.tax_registration_ref,scope=record.scope,jurisdiction_code=record.jurisdiction_code):
            raise TaxEvidenceServiceError("Legal entity/tax registration is not verified for this scope")
        if not self.source_verifier.verify_official_source(record.official_source_ref,
            jurisdiction_code=record.jurisdiction_code):
            raise TaxEvidenceServiceError("Tax source is not verified as official for this jurisdiction")
        with self.transaction_context():
            saved=self.repository.create(record); self._audit(trusted,saved,"tax_evidence.draft_created",correlation_id)
        return saved

    def review(self,context,rule_id:str,*,correlation_id:str):
        trusted=self._trusted(context); record=self.repository.get(rule_id)
        self._authorize(trusted,"tax.evidence.review",record.scope)
        if record.status!=TaxRuleStatus.DRAFT or trusted.principal.employee_id==record.created_by:
            raise TaxEvidenceServiceError("Tax evidence requires an independent reviewer")
        if not self.qualified_reviewer.is_qualified_reviewer(trusted.principal.employee_id,
            jurisdiction_code=record.jurisdiction_code,tax_type=record.tax_type):
            raise TaxEvidenceServiceError("Reviewer qualification is not verified for this jurisdiction/tax type")
        reviewed=replace(record,status=TaxRuleStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=record.version+1)
        with self.transaction_context():
            saved=self.repository.save(reviewed,expected_version=record.version)
            self._audit(trusted,saved,"tax_evidence.reviewed",correlation_id)
        return saved

    def activate(self,context,rule_id:str,*,approval_ref:str,correlation_id:str):
        trusted=self._trusted(context); record=self.repository.get(rule_id)
        self._authorize(trusted,"tax.evidence.activate",record.scope)
        if record.status!=TaxRuleStatus.REVIEWED:
            raise TaxEvidenceServiceError("Only independently reviewed tax evidence can be activated")
        try:
            record.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise TaxEvidenceServiceError("Cross-border jurisdiction review must be completed before tax evidence activation") from exc
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=rule_id,scope=record.scope):
            raise TaxEvidenceServiceError("Explicit Owner approval is required to activate a tax rule")
        active=replace(record,status=TaxRuleStatus.ACTIVE,approval_ref=approval_ref,version=record.version+1)
        with self.transaction_context():
            saved=self.repository.save(active,expected_version=record.version)
            self._audit(trusted,saved,"tax_evidence.activated",correlation_id)
        return saved

    def list_rules(self,context,scope,*,jurisdiction_code,legal_entity_ref,tax_period,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"tax.evidence.read",scope)
        with self.transaction_context():
            records=self.repository.list_for_scope(scope,jurisdiction_code=jurisdiction_code,
                legal_entity_ref=legal_entity_ref,tax_period=tax_period)
            self.audit_sink.record_tax_evidence_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=scope,result_count=len(records),
                correlation_id=correlation_id)
        return records
