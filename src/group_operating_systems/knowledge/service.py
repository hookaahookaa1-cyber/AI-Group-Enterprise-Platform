"""Authorized knowledge lifecycle, document evidence and classification service."""
from __future__ import annotations
from dataclasses import replace
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from .models import KnowledgeRecord,KnowledgeStatus,KnowledgeClassification
from .lifecycle import KnowledgeLifecyclePolicy,KnowledgeTransitionError
from .sqlite_repository import SQLiteKnowledgeRepository


class KnowledgeServiceError(RuntimeError): pass


class KnowledgeApplicationService:
    def __init__(self,*,context_verifier,authorizer,knowledge_owner_verifier,
                 source_evidence_verifier,document_verifier,qualified_reviewer,
                 approval_verifier,classification_access_verifier,
                 repository:SQLiteKnowledgeRepository,audit_sink,
                 transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str]):
        required={"knowledge.create","knowledge.review","knowledge.publish","knowledge.supersede",
            "knowledge.archive","knowledge.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact Knowledge permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.knowledge_owner_verifier=knowledge_owner_verifier
        self.source_evidence_verifier=source_evidence_verifier
        self.document_verifier=document_verifier; self.qualified_reviewer=qualified_reviewer
        self.approval_verifier=approval_verifier
        self.classification_access_verifier=classification_access_verifier
        self.repository=repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise KnowledgeServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise KnowledgeServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,action,correlation_id):
        self.audit_sink.record_knowledge_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,record_id=record.record_id,
            status=record.status.value,classification=record.classification.value,
            version=record.version,action=action,correlation_id=correlation_id)

    def create_draft(self,context,record:KnowledgeRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"knowledge.create",record.scope)
        if record.status!=KnowledgeStatus.DRAFT or record.owner_id!=trusted.principal.employee_id:
            raise KnowledgeServiceError("Knowledge owner must create the Draft record")
        if not self.knowledge_owner_verifier.is_authorized_owner(record.owner_id,
            category=record.category,scope=record.scope):
            raise KnowledgeServiceError("Knowledge category owner assignment is not verified")
        if not self.source_evidence_verifier.verify_sources(record.source_refs,record.evidence_refs,
            scope=record.scope,category=record.category):
            raise KnowledgeServiceError("Knowledge source/evidence references are not verified")
        if record.document_refs and not self.document_verifier.verify_scanned_documents(
            record.document_refs,scope=record.scope,classification=record.classification):
            raise KnowledgeServiceError("Knowledge documents must pass scan and storage verification")
        with self.transaction_context():
            saved=self.repository.create(record)
            self._audit(trusted,saved,"knowledge.draft_created",correlation_id)
        return saved

    def review(self,context,record_id,*,correlation_id):
        trusted=self._trusted(context); record=self.repository.get(record_id)
        self._authorize(trusted,"knowledge.review",record.scope)
        if record.status!=KnowledgeStatus.DRAFT or trusted.principal.employee_id==record.owner_id:
            raise KnowledgeServiceError("Knowledge review requires an independent reviewer")
        if not self.qualified_reviewer.is_qualified_reviewer(trusted.principal.employee_id,
            category=record.category,scope=record.scope):
            raise KnowledgeServiceError("Knowledge reviewer qualification is not verified")
        if not self.source_evidence_verifier.verify_sources(record.source_refs,record.evidence_refs,
            scope=record.scope,category=record.category):
            raise KnowledgeServiceError("Knowledge evidence could not be revalidated")
        try:
            reviewed=KnowledgeLifecyclePolicy.review(record,reviewer_id=trusted.principal.employee_id,
                occurred_at=self.clock())
        except KnowledgeTransitionError as exc: raise KnowledgeServiceError(str(exc)) from exc
        with self.transaction_context():
            saved=self.repository.save(reviewed,expected_version=record.version)
            self._audit(trusted,saved,"knowledge.reviewed",correlation_id)
        return saved

    def publish(self,context,record_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); record=self.repository.get(record_id)
        try:
            record.jurisdiction_context.require_determined()
        except ValueError as exc:
            raise KnowledgeServiceError(str(exc)) from exc
        self._authorize(trusted,"knowledge.publish",record.scope)
        if record.status!=KnowledgeStatus.REVIEWED:
            raise KnowledgeServiceError("Only reviewed knowledge may be published")
        if not self.approval_verifier.verify_approved_request(
            approval_ref,task_id=record_id,scope=record.scope):
            raise KnowledgeServiceError("Owner approval evidence is not verified")
        if not self.classification_access_verifier.verify_audience(
            record.classification,record.audience_refs,scope=record.scope):
            raise KnowledgeServiceError("Knowledge audience does not satisfy classification policy")
        try:
            published=KnowledgeLifecyclePolicy.publish(record,actor_id=trusted.principal.employee_id,
                occurred_at=self.clock(),approval_ref=approval_ref)
        except KnowledgeTransitionError as exc: raise KnowledgeServiceError(str(exc)) from exc
        with self.transaction_context():
            saved=self.repository.save(published,expected_version=record.version)
            self._audit(trusted,saved,"knowledge.published",correlation_id)
        return saved

    def supersede(self,context,record_id,*,replacement_record_id,reason,correlation_id):
        trusted=self._trusted(context); record=self.repository.get(record_id)
        self._authorize(trusted,"knowledge.supersede",record.scope)
        replacement=self.repository.get(replacement_record_id)
        if replacement.scope!=record.scope or replacement.status!=KnowledgeStatus.PUBLISHED:
            raise KnowledgeServiceError("Replacement must be published in the exact same scope")
        try:
            updated=KnowledgeLifecyclePolicy.supersede(record,actor_id=trusted.principal.employee_id,
                occurred_at=self.clock(),replacement_record_id=replacement_record_id,reason=reason)
        except KnowledgeTransitionError as exc: raise KnowledgeServiceError(str(exc)) from exc
        with self.transaction_context():
            saved=self.repository.save(updated,expected_version=record.version)
            self._audit(trusted,saved,"knowledge.superseded",correlation_id)
        return saved

    def archive(self,context,record_id,*,reason,correlation_id):
        trusted=self._trusted(context); record=self.repository.get(record_id)
        self._authorize(trusted,"knowledge.archive",record.scope)
        updated=KnowledgeLifecyclePolicy.archive(record,actor_id=trusted.principal.employee_id,
            occurred_at=self.clock(),reason=reason)
        with self.transaction_context():
            saved=self.repository.save(updated,expected_version=record.version)
            self._audit(trusted,saved,"knowledge.archived",correlation_id)
        return saved

    def read(self,context,record_id,*,purpose,correlation_id):
        trusted=self._trusted(context); record=self.repository.get(record_id)
        self._authorize(trusted,"knowledge.read",record.scope)
        if not isinstance(purpose,str) or not purpose.strip():
            raise ValueError("A documented knowledge access purpose is required")
        if record.status!=KnowledgeStatus.PUBLISHED:
            raise KnowledgeServiceError("Only published knowledge is available through the read service")
        if not self.classification_access_verifier.can_read(
            trusted.principal.employee_id,record.classification,record.audience_refs,scope=record.scope):
            raise KnowledgeServiceError("Knowledge classification denies this reader")
        with self.transaction_context():
            self.audit_sink.record_knowledge_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,record_id=record_id,scope=record.scope,
                classification=record.classification.value,purpose=purpose,correlation_id=correlation_id)
        return record
