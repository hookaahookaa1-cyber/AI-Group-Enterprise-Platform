"""Scoped legal entity, contract and compliance evidence records.

These are governance records and workflow controls, not legal advice or a
substitute for qualified counsel, registry verification or authorized signing.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from group_foundation.models import Scope


class LegalEntityStatus(StrEnum):
    DRAFT="draft"
    VERIFIED="verified"
    ACTIVE="active"
    INACTIVE="inactive"


class ContractStatus(StrEnum):
    DRAFT="draft"
    UNDER_REVIEW="under_review"
    REVIEWED="reviewed"
    APPROVED="approved"
    EXECUTED="executed"
    EXPIRED="expired"
    TERMINATED="terminated"


class ObligationStatus(StrEnum):
    DRAFT="draft"
    REVIEWED="reviewed"
    ACTIVE="active"
    COMPLETED="completed"
    SUPERSEDED="superseded"


@dataclass(frozen=True,slots=True)
class LegalEntityRecord:
    entity_ref:str
    scope:Scope
    legal_name:str
    jurisdiction_code:str
    legal_form:str
    registration_number:str
    tax_registration_ref:str
    official_registry_source_ref:str
    created_by:str
    created_at:str
    status:LegalEntityStatus=LegalEntityStatus.DRAFT
    verified_by:str|None=None
    verified_at:str|None=None
    owner_approval_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("entity_ref","legal_name","jurisdiction_code","legal_form","registration_number",
                    "tax_registration_ref","official_registry_source_ref","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope is required")
        object.__setattr__(self,"status",LegalEntityStatus(self.status))
        if self.version<1: raise ValueError("Version must be positive")
        if self.status in {LegalEntityStatus.VERIFIED,LegalEntityStatus.ACTIVE} and not all((self.verified_by,self.verified_at)):
            raise ValueError("Verified entity requires an assessor and verification timestamp")
        if self.status==LegalEntityStatus.ACTIVE and not self.owner_approval_ref:
            raise ValueError("Active legal entity requires Owner approval evidence")


@dataclass(frozen=True,slots=True)
class ContractRecord:
    contract_id:str
    scope:Scope
    legal_entity_ref:str
    counterparty_ref:str
    contract_type:str
    jurisdiction_code:str
    title:str
    source_document_ref:str
    clause_evidence_refs:tuple[str,...]
    prepared_by:str
    created_at:str
    effective_date:str|None=None
    expiry_date:str|None=None
    value_amount:str|None=None
    currency:str|None=None
    status:ContractStatus=ContractStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    approval_ref:str|None=None
    execution_evidence_ref:str|None=None
    signatory_employee_ref:str|None=None
    signed_at:str|None=None
    execution_recorded_at:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext):
            raise ValueError("Contract activity jurisdiction context is required")
        if not self.jurisdiction_context.allows_jurisdiction(self.jurisdiction_code):
            raise JurisdictionContextError("Contract jurisdiction must be included in its explicit activity context")
        for key in ("contract_id","legal_entity_ref","counterparty_ref","contract_type","jurisdiction_code",
                    "title","source_document_ref","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope is required")
        if not isinstance(self.clause_evidence_refs,tuple) or not self.clause_evidence_refs:
            raise ValueError("Contract review requires clause/page evidence references")
        if any(not isinstance(x,str) or not x.strip() for x in self.clause_evidence_refs):
            raise ValueError("Clause evidence references must be non-empty")
        if len(set(self.clause_evidence_refs))!=len(self.clause_evidence_refs):
            raise ValueError("Clause evidence references must be unique")
        if (self.currency is None) != (self.value_amount is None):
            raise ValueError("Contract value and currency must be supplied together")
        if self.currency is not None and (len(self.currency)!=3 or self.currency.upper()!=self.currency or not self.currency.isalpha()):
            raise ValueError("Currency must be a three-letter uppercase code")
        if self.value_amount is not None:
            try:
                amount = Decimal(self.value_amount)
            except (InvalidOperation, TypeError):
                raise ValueError("Contract value must be a decimal string")
            if not amount.is_finite() or amount < 0:
                raise ValueError("Contract value must be finite and non-negative")
        if self.effective_date and self.expiry_date and self.expiry_date<self.effective_date:
            raise ValueError("Contract dates are invalid")
        object.__setattr__(self,"status",ContractStatus(self.status))
        if self.version<1: raise ValueError("Version must be positive")
        if self.status in {ContractStatus.REVIEWED,ContractStatus.APPROVED,ContractStatus.EXECUTED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed contract requires qualified legal assessment evidence")
        if self.status in {ContractStatus.APPROVED,ContractStatus.EXECUTED} and not self.approval_ref:
            raise ValueError("Approved contract requires Owner approval evidence")
        if self.status==ContractStatus.EXECUTED and not all((self.execution_evidence_ref,self.signatory_employee_ref,self.signed_at,self.execution_recorded_at)):
            raise ValueError("Executed status requires human signature evidence and authorized signatory identity")


@dataclass(frozen=True,slots=True)
class ComplianceObligation:
    obligation_id:str
    scope:Scope
    legal_entity_ref:str
    jurisdiction_code:str
    obligation_type:str
    description:str
    competent_authority:str
    official_source_ref:str
    source_published_at:str
    effective_from:str
    due_at:str
    responsible_employee_ref:str
    created_by:str
    created_at:str
    status:ObligationStatus=ObligationStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    owner_approval_ref:str|None=None
    completed_at:str|None=None
    completion_evidence_ref:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext):
            raise ValueError("Compliance obligation activity jurisdiction context is required")
        if not self.jurisdiction_context.allows_jurisdiction(self.jurisdiction_code):
            raise JurisdictionContextError("Obligation jurisdiction must be included in its explicit activity context")
        for key in ("obligation_id","legal_entity_ref","jurisdiction_code","obligation_type","description",
                    "competent_authority","official_source_ref","source_published_at","effective_from",
                    "due_at","responsible_employee_ref","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope is required")
        object.__setattr__(self,"status",ObligationStatus(self.status))
        if self.version<1: raise ValueError("Version must be positive")
        if self.status in {ObligationStatus.REVIEWED,ObligationStatus.ACTIVE} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed obligation requires an assessment actor and timestamp")
        if self.status==ObligationStatus.ACTIVE and not self.owner_approval_ref:
            raise ValueError("Active obligation requires Owner approval evidence")
        if self.status==ObligationStatus.COMPLETED and not all((self.completed_at,self.completion_evidence_ref)):
            raise ValueError("Completed obligation requires dated evidence")
