"""Authorized legal/governance workflows with professional and Owner boundaries."""
from __future__ import annotations
from dataclasses import replace
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.jurisdiction import JurisdictionContextError
from .models import (
    ContractRecord, ContractStatus, LegalEntityRecord, LegalEntityStatus,
    ComplianceObligation, ObligationStatus,
)
from .repository import SQLiteLegalRepository


class LegalServiceError(RuntimeError):
    pass


class LegalGovernanceApplicationService:
    def __init__(self, *, context_verifier, authorizer, entity_verifier,
                 official_source_verifier, counterparty_verifier, qualified_reviewer, approval_verifier,
                 signatory_verifier, evidence_verifier, repository: SQLiteLegalRepository,
                 audit_sink, transaction_context: Callable[[], object],
                 permission_refs: dict[str, str], clock: Callable[[], str]):
        required = {
            "entity.create", "entity.verify", "entity.activate",
            "contract.create", "contract.submit", "contract.review",
            "contract.approve", "contract.record_execution",
            "obligation.create", "obligation.review", "obligation.activate",
            "obligation.complete", "legal.read",
        }
        if not isinstance(permission_refs, dict) or set(permission_refs) != required:
            raise ValueError("Exact Legal & Governance permission references are required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.entity_verifier = entity_verifier
        self.official_source_verifier = official_source_verifier
        self.counterparty_verifier = counterparty_verifier
        self.qualified_reviewer = qualified_reviewer
        self.approval_verifier = approval_verifier
        self.signatory_verifier = signatory_verifier
        self.evidence_verifier = evidence_verifier
        self.repository = repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = dict(permission_refs)
        self.clock = clock

    def _trusted(self, context):
        if not isinstance(context, TrustedRequestContext):
            raise LegalServiceError("Trusted context required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise LegalServiceError("Invalid trusted context")
        return trusted

    def _authorize(self, trusted, key, scope):
        self.authorizer.require_scope(
            trusted.principal.employee_id, self.permission_refs[key], scope
        )

    def _audit(self, trusted, record, record_type, action, correlation_id):
        record_id = (
            getattr(record, "entity_ref", None)
            or getattr(record, "contract_id", None)
            or record.obligation_id
        )
        self.audit_sink.record_legal_event(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=record.scope,
            record_type=record_type,
            record_id=record_id,
            action=action,
            status=record.status.value,
            version=record.version,
            correlation_id=correlation_id,
        )

    def create_entity_draft(self, context, record: LegalEntityRecord, *, correlation_id):
        trusted = self._trusted(context)
        self._authorize(trusted, "entity.create", record.scope)
        if record.created_by != trusted.principal.employee_id or record.status != LegalEntityStatus.DRAFT:
            raise LegalServiceError("Only the authenticated preparer may create a Draft legal entity record")
        if not self.entity_verifier.verify_registry_record(
            record.registration_number,
            jurisdiction_code=record.jurisdiction_code,
            source_ref=record.official_registry_source_ref,
        ):
            raise LegalServiceError("Official registry evidence does not verify the legal entity")
        with self.transaction_context():
            saved = self.repository.create("entity", record)
            self._audit(trusted, saved, "entity", "entity.draft_created", correlation_id)
        return saved

    def verify_entity(self, context, entity_ref, *, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("entity", entity_ref)
        self._authorize(trusted, "entity.verify", record.scope)
        if record.status != LegalEntityStatus.DRAFT or trusted.principal.employee_id == record.created_by:
            raise LegalServiceError("Legal entity verification requires an independent reviewer")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,
            jurisdiction_code=record.jurisdiction_code,
            review_type="entity_registry",
        ):
            raise LegalServiceError("Reviewer qualification is not verified for this jurisdiction")
        verified = replace(
            record, status=LegalEntityStatus.VERIFIED,
            verified_by=trusted.principal.employee_id, verified_at=self.clock(),
            version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("entity", verified, expected_version=record.version)
            self._audit(trusted, saved, "entity", "entity.verified", correlation_id)
        return saved

    def activate_entity(self, context, entity_ref, *, approval_ref, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("entity", entity_ref)
        self._authorize(trusted, "entity.activate", record.scope)
        if record.status != LegalEntityStatus.VERIFIED:
            raise LegalServiceError("Only independently verified entities may be activated")
        if not self.approval_verifier.verify_approved_request(
            approval_ref, task_id=entity_ref, scope=record.scope
        ):
            raise LegalServiceError("Explicit Owner approval is required to activate the legal entity")
        active = replace(
            record, status=LegalEntityStatus.ACTIVE,
            owner_approval_ref=approval_ref, version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("entity", active, expected_version=record.version)
            self._audit(trusted, saved, "entity", "entity.activated", correlation_id)
        return saved

    def create_contract_draft(self, context, record: ContractRecord, *, correlation_id):
        trusted = self._trusted(context)
        self._authorize(trusted, "contract.create", record.scope)
        if record.prepared_by != trusted.principal.employee_id or record.status != ContractStatus.DRAFT:
            raise LegalServiceError("Only the authenticated preparer may create a Draft contract")
        entity = self.repository.get("entity", record.legal_entity_ref)
        if entity.scope != record.scope or entity.status != LegalEntityStatus.ACTIVE or entity.jurisdiction_code != record.jurisdiction_code:
            raise LegalServiceError("Contract requires an active legal entity in the same scope and jurisdiction")
        if not self.counterparty_verifier.is_verified_counterparty(
            record.counterparty_ref, scope=record.scope, jurisdiction_code=record.jurisdiction_code
        ):
            raise LegalServiceError("Contract counterparty verification is required")
        with self.transaction_context():
            saved = self.repository.create("contract", record)
            self._audit(trusted, saved, "contract", "contract.draft_created", correlation_id)
        return saved

    def submit_contract(self, context, contract_id, *, expected_version, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("contract", contract_id)
        self._authorize(trusted, "contract.submit", record.scope)
        if record.prepared_by != trusted.principal.employee_id or record.status != ContractStatus.DRAFT or record.version != expected_version:
            raise LegalServiceError("Only the contract preparer may submit the expected Draft version")
        updated = replace(record, status=ContractStatus.UNDER_REVIEW, version=record.version + 1)
        with self.transaction_context():
            saved = self.repository.save("contract", updated, expected_version=expected_version)
            self._audit(trusted, saved, "contract", "contract.submitted", correlation_id)
        return saved

    def review_contract(self, context, contract_id, *, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("contract", contract_id)
        self._authorize(trusted, "contract.review", record.scope)
        if record.status != ContractStatus.UNDER_REVIEW or trusted.principal.employee_id == record.prepared_by:
            raise LegalServiceError("Contract requires an independent qualified reviewer")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,
            jurisdiction_code=record.jurisdiction_code,
            review_type="contract_review",
        ):
            raise LegalServiceError("Reviewer qualification is not verified for this jurisdiction")
        reviewed = replace(
            record, status=ContractStatus.REVIEWED,
            reviewed_by=trusted.principal.employee_id, reviewed_at=self.clock(),
            version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("contract", reviewed, expected_version=record.version)
            self._audit(trusted, saved, "contract", "contract.reviewed", correlation_id)
        return saved

    def approve_contract(self, context, contract_id, *, approval_ref, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("contract", contract_id)
        self._authorize(trusted, "contract.approve", record.scope)
        if record.status != ContractStatus.REVIEWED:
            raise LegalServiceError("Only independently reviewed contracts may be approved")
        try:
            record.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise LegalServiceError("Cross-border jurisdiction review must be completed before contract approval") from exc
        if not self.approval_verifier.verify_approved_request(
            approval_ref, task_id=contract_id, scope=record.scope
        ):
            raise LegalServiceError("Explicit Owner approval is required for contract approval")
        approved = replace(
            record, status=ContractStatus.APPROVED,
            approval_ref=approval_ref, version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("contract", approved, expected_version=record.version)
            self._audit(trusted, saved, "contract", "contract.approved", correlation_id)
        return saved

    def record_contract_execution(self, context, contract_id, *, execution_evidence_ref, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("contract", contract_id)
        self._authorize(trusted, "contract.record_execution", record.scope)
        if record.status != ContractStatus.APPROVED:
            raise LegalServiceError("Only an Owner-approved contract may be recorded as executed")
        signed = self.evidence_verifier.verify_signed_contract(
            execution_evidence_ref, scope=record.scope, contract_id=contract_id
        )
        if not isinstance(signed, dict) or not all(
            isinstance(signed.get(key), str) and signed.get(key).strip()
            for key in ("signatory_employee_ref", "signed_at")
        ):
            raise LegalServiceError("Verified signed-document metadata is required")
        signatory = signed["signatory_employee_ref"]
        if not self.signatory_verifier.is_human_authorized_signatory(
            signatory, legal_entity_ref=record.legal_entity_ref,
            contract_type=record.contract_type,
        ):
            raise LegalServiceError("Signatory authority is not independently verified")
        executed = replace(
            record, status=ContractStatus.EXECUTED,
            execution_evidence_ref=execution_evidence_ref,
            signatory_employee_ref=signatory, signed_at=signed["signed_at"],
            execution_recorded_at=self.clock(), version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("contract", executed, expected_version=record.version)
            self._audit(trusted, saved, "contract", "contract.execution_recorded", correlation_id)
        return saved

    def create_obligation_draft(self, context, record: ComplianceObligation, *, correlation_id):
        trusted = self._trusted(context)
        self._authorize(trusted, "obligation.create", record.scope)
        if record.created_by != trusted.principal.employee_id or record.status != ObligationStatus.DRAFT:
            raise LegalServiceError("Only the authenticated preparer may create a Draft obligation")
        entity = self.repository.get("entity", record.legal_entity_ref)
        if entity.scope != record.scope or entity.jurisdiction_code != record.jurisdiction_code:
            raise LegalServiceError("Obligation legal entity and jurisdiction must match exact scope")
        if not self.official_source_verifier.verify_official_source(
            record.official_source_ref, jurisdiction_code=record.jurisdiction_code
        ):
            raise LegalServiceError("Compliance source is not verified as official")
        with self.transaction_context():
            saved = self.repository.create("obligation", record)
            self._audit(trusted, saved, "obligation", "obligation.draft_created", correlation_id)
        return saved

    def review_obligation(self, context, obligation_id, *, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("obligation", obligation_id)
        self._authorize(trusted, "obligation.review", record.scope)
        if record.status != ObligationStatus.DRAFT or trusted.principal.employee_id == record.created_by:
            raise LegalServiceError("Compliance obligation requires independent review")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,
            jurisdiction_code=record.jurisdiction_code,
            review_type="compliance_review",
        ):
            raise LegalServiceError("Reviewer qualification is not verified for this jurisdiction")
        reviewed = replace(
            record, status=ObligationStatus.REVIEWED,
            reviewed_by=trusted.principal.employee_id, reviewed_at=self.clock(),
            version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("obligation", reviewed, expected_version=record.version)
            self._audit(trusted, saved, "obligation", "obligation.reviewed", correlation_id)
        return saved

    def activate_obligation(self, context, obligation_id, *, approval_ref, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("obligation", obligation_id)
        self._authorize(trusted, "obligation.activate", record.scope)
        entity = self.repository.get("entity", record.legal_entity_ref)
        if record.status != ObligationStatus.REVIEWED or entity.status != LegalEntityStatus.ACTIVE:
            raise LegalServiceError("Obligation requires review and an active legal entity")
        try:
            record.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise LegalServiceError("Cross-border jurisdiction review must be completed before obligation activation") from exc
        if not self.approval_verifier.verify_approved_request(
            approval_ref, task_id=obligation_id, scope=record.scope
        ):
            raise LegalServiceError("Explicit Owner approval is required to activate an obligation")
        active = replace(
            record, status=ObligationStatus.ACTIVE,
            owner_approval_ref=approval_ref, version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("obligation", active, expected_version=record.version)
            self._audit(trusted, saved, "obligation", "obligation.activated", correlation_id)
        return saved

    def complete_obligation(self, context, obligation_id, *, completion_evidence_ref, correlation_id):
        trusted = self._trusted(context)
        record = self.repository.get("obligation", obligation_id)
        self._authorize(trusted, "obligation.complete", record.scope)
        if record.status != ObligationStatus.ACTIVE:
            raise LegalServiceError("Only active obligations can be completed")
        if not self.evidence_verifier.verify_evidence(
            completion_evidence_ref, scope=record.scope, record_id=obligation_id
        ):
            raise LegalServiceError("Completion evidence is not verified")
        completed = replace(
            record, status=ObligationStatus.COMPLETED,
            completed_at=self.clock(), completion_evidence_ref=completion_evidence_ref,
            version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save("obligation", completed, expected_version=record.version)
            self._audit(trusted, saved, "obligation", "obligation.completed", correlation_id)
        return saved

    def due_obligations(self, context, scope, *, through_date, correlation_id):
        trusted = self._trusted(context)
        self._authorize(trusted, "legal.read", scope)
        overflow = False
        due = ()
        with self.transaction_context():
            # Probe one row beyond the established 500-row service bound. The
            # repository filters by status/date before limiting, so unrelated
            # records cannot hide due obligations later in the ordered set.
            records = self.repository.list_due_obligations_for_scope(
                scope, through_date=through_date[:10], limit=501,
            )
            overflow = len(records) > 500
            due = () if overflow else records
            self.audit_sink.record_legal_read(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=scope, result_count=len(records), correlation_id=correlation_id,
            )
        if overflow:
            raise LegalServiceError(
                "Due-obligation result exceeds the supported 500-record bound; "
                "no partial result was returned"
            )
        return due
