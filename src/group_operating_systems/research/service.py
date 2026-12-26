"""Authorized research source governance, evidence capture and report workflows."""
from __future__ import annotations
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import logging
import unicodedata
from decimal import Decimal
from typing import Callable
from urllib.parse import urlsplit
from group_foundation.trusted_identity import TrustedRequestContext
from group_foundation.models import Scope
from .models import (
    ResearchSource,ResearchProject,ResearchEvidence,ResearchFinding,ResearchReport,
    ResearchStatus,ResearchEvidenceStatus,ResearchFindingStatus,ResearchTrustTier,
    ResearchReadOutcome,ResearchReadPage,ResearchEvidenceObjectReadReceipt,
)
from .repository import ResearchRepository,ResearchRecordNotFound,ResearchRecordConflict
from .retrieval_policy import (
    SourceRetrievalAuthorizationGrant,
    SourcePolicyVerificationReceipt,
)
from .model_processing_policy import (
    MODEL_PROCESSING_PURPOSE,
    ModelProcessingSourceAuthorization,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
)
from .transfer_attestation import ModelProcessingTransferAttestation
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError, validate_context_transition


class ResearchServiceError(RuntimeError): pass


_logger = logging.getLogger(__name__)


class ResearchIntelligenceApplicationService:
    def __init__(self,*,context_verifier,authorizer,source_policy_verifier,
                 evidence_capture_verifier,document_storage_verifier,qualified_reviewer,
                 finding_verifier,report_verifier,approval_verifier,
                 repository:ResearchRepository,audit_sink,
                 transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str],read_cursor_signer=None,coverage_audit_sink=None,
                 retrieval_grant_permission_refs:dict[str,str]|None=None,
                 model_processing_transfer_permission_ref:str|None=None,
                 model_processing_source_authorizer=None):
        required={"source.create","source.review","source.approve","project.create","project.activate",
            "evidence.capture","evidence.verify","finding.create","finding.review",
            "report.create","report.review","report.approve","research.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact Research & Intelligence permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.source_policy_verifier=source_policy_verifier
        self.evidence_capture_verifier=evidence_capture_verifier
        self.document_storage_verifier=document_storage_verifier
        self.qualified_reviewer=qualified_reviewer; self.finding_verifier=finding_verifier
        self.report_verifier=report_verifier; self.approval_verifier=approval_verifier
        self.repository=repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock
        self.read_cursor_signer=read_cursor_signer
        self.coverage_audit_sink=coverage_audit_sink
        self.model_processing_transfer_permission_ref = model_processing_transfer_permission_ref
        self.model_processing_source_authorizer = model_processing_source_authorizer
        if model_processing_transfer_permission_ref is not None and (
            not isinstance(model_processing_transfer_permission_ref, str)
            or not model_processing_transfer_permission_ref.strip()
        ):
            raise ValueError("Model-processing transfer permission reference must be non-empty")
        if retrieval_grant_permission_refs is not None:
            if (not isinstance(retrieval_grant_permission_refs, dict)
                or set(retrieval_grant_permission_refs) != {"create", "read", "revoke"}
                or any(not isinstance(value, str) or not value.strip()
                       for value in retrieval_grant_permission_refs.values())):
                raise ValueError("Exact retrieval-grant create/read/revoke permission references are required")
        self.retrieval_grant_permission_refs = (
            dict(retrieval_grant_permission_refs) if retrieval_grant_permission_refs is not None else None
        )

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise ResearchServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise ResearchServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        if key.startswith("retrieval_grant."):
            operation = key.split(".", 1)[1]
            refs = self.retrieval_grant_permission_refs
            if refs is None or operation not in refs:
                raise ResearchServiceError("D03 retrieval-grant lifecycle permissions are not configured")
            permission_ref = refs[operation]
        else:
            permission_ref = self.permission_refs[key]
        self.authorizer.require_scope(trusted.principal.employee_id,permission_ref,scope)

    def _audit(self,trusted,record,record_type,action,correlation_id):
        if record_type=="source": record_id=record.source_id
        elif record_type=="project": record_id=record.project_id
        elif record_type=="evidence": record_id=record.evidence_id
        elif record_type=="finding": record_id=record.finding_id
        elif record_type=="report": record_id=record.report_id
        else: raise ValueError("Unknown research record type")
        status=record.status.value
        self.audit_sink.record_research_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,record_type=record_type,
            record_id=record_id,status=status,version=record.version,action=action,
            correlation_id=correlation_id)

    def _verify_source_policy_receipt(self, source, *, purpose):
        verifier = getattr(self.source_policy_verifier, "verify_source_policy", None)
        if not callable(verifier):
            raise ResearchServiceError("D03 source policy verifier is required")
        try:
            receipt = verifier(
                source.source_locator,
                source_id=source.source_id,
                source_version=source.version,
                scope=source.scope,
                permitted_use=source.permitted_use,
                retrieval_mode=source.retrieval_mode,
                purpose=purpose,
                terms_ref=source.terms_ref,
                license_ref=source.license_ref,
                access_policy_ref=source.access_policy_ref,
                robots_policy_ref=source.robots_policy_ref,
                now=self.clock(),
            )
        except Exception as exc:
            raise ResearchServiceError(
                "D03 source terms, license, access and robots policy verification failed"
            ) from exc
        if not isinstance(receipt, SourcePolicyVerificationReceipt):
            raise ResearchServiceError(
                "D03 source policy verifier must return a typed verification receipt"
            )
        if not receipt.matches(
            source_id=source.source_id,
            source_version=source.version,
            scope=source.scope,
            source_locator=source.source_locator,
            permitted_use=source.permitted_use,
            retrieval_mode=source.retrieval_mode,
            purpose=purpose,
            terms_ref=source.terms_ref,
            license_ref=source.license_ref,
            access_policy_ref=source.access_policy_ref,
            robots_policy_ref=source.robots_policy_ref,
            now=self.clock(),
        ):
            raise ResearchServiceError(
                "D03 source policy receipt is unverified, stale, incomplete or mismatched"
            )
        return receipt


    def authorize_model_processing_transfer(
        self, context, *, source_id, source_version, project_id, scope,
        evidence_ids, evidence_versions, destination_class, correlation_id,
    ):
        """Return the typed decision after validating its exact source-policy receipt."""
        authorization, _ = self._authorize_model_processing_transfer_with_receipt(
            context,
            source_id=source_id,
            source_version=source_version,
            project_id=project_id,
            scope=scope,
            evidence_ids=evidence_ids,
            evidence_versions=evidence_versions,
            destination_class=destination_class,
            correlation_id=correlation_id,
        )
        return authorization

    def _authorize_model_processing_transfer_with_receipt(
        self, context, *, source_id, source_version, project_id, scope,
        evidence_ids, evidence_versions, destination_class, correlation_id,
    ):
        """Issue a D03 transfer decision from exact current source/evidence state.

        This method is intentionally unavailable unless both a dedicated
        permission reference and a trusted transfer authorizer are composed.
        It never treats ordinary source approval as provider-transfer consent.
        """
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        permission_ref = self.model_processing_transfer_permission_ref
        authorizer = self.model_processing_source_authorizer
        if not permission_ref or not callable(
            getattr(authorizer, "authorize_model_processing_source", None)
        ):
            raise ResearchServiceError(
                "D03 model-processing transfer authorization is not configured"
            )
        self.authorizer.require_scope(
            trusted.principal.employee_id, permission_ref, scope,
        )
        if (
            not isinstance(source_id, str) or not source_id.strip()
            or isinstance(source_version, bool) or not isinstance(source_version, int)
            or source_version < 1
            or not isinstance(project_id, str) or not project_id.strip()
            or destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
            or not isinstance(evidence_ids, tuple) or not evidence_ids
            or len(evidence_ids) > 50
            or any(not isinstance(item, str) or not item.strip() for item in evidence_ids)
            or len(set(evidence_ids)) != len(evidence_ids)
            or not isinstance(evidence_versions, tuple)
            or len(evidence_versions) != len(evidence_ids)
            or any(isinstance(item, bool) or not isinstance(item, int) or item < 1
                   for item in evidence_versions)
        ):
            raise ResearchServiceError(
                "Exact source, project, bounded evidence identities and versions are required"
            )
        try:
            source = self.repository.get("source", source_id)
        except ResearchRecordNotFound as exc:
            raise ResearchServiceError("Exact D03 source was not found") from exc
        if (
            source.status is not ResearchStatus.APPROVED
            or source.version != source_version or source.scope != scope
        ):
            raise ResearchServiceError("Model-processing transfer requires the exact current approved source version")
        try:
            project = self.repository.get("project", project_id)
        except ResearchRecordNotFound as exc:
            raise ResearchServiceError("Exact D03 project was not found") from exc
        if (
            project.status is not ResearchStatus.ACTIVE
            or project.scope != scope or source_id not in project.source_ids
        ):
            raise ResearchServiceError(
                "Model-processing transfer requires the exact active project and source"
            )
        evidence_content_hashes = []
        for evidence_id, evidence_version in zip(evidence_ids, evidence_versions):
            try:
                evidence = self.repository.get("evidence", evidence_id)
            except ResearchRecordNotFound as exc:
                raise ResearchServiceError("Exact D03 evidence record was not found") from exc
            if (
                evidence.version != evidence_version
                or evidence.project_id != project_id
                or evidence.status is not ResearchEvidenceStatus.VERIFIED
                or evidence.source_id != source_id or evidence.scope != scope
            ):
                raise ResearchServiceError(
                    "Transfer evidence must match the exact verified evidence ID/version, project and source"
                )
            evidence_content_hashes.append(evidence.content_hash)
        exact_evidence_content_hashes = tuple(evidence_content_hashes)
        policy_receipt = self._verify_source_policy_receipt(
            source, purpose=MODEL_PROCESSING_PURPOSE,
        )
        try:
            authorization = authorizer.authorize_model_processing_source(
                context,
                source_id=source_id,
                source_version=source_version,
                scope=scope,
                project_id=project_id,
                project_version=project.version,
                evidence_ids=evidence_ids,
                evidence_versions=evidence_versions,
                evidence_content_hashes=exact_evidence_content_hashes,
                destination_class=destination_class,
                correlation_id=correlation_id,
            )
        except Exception as exc:
            raise ResearchServiceError(
                "D03 model-processing transfer authorization could not be established"
            ) from exc
        if not isinstance(authorization, ModelProcessingSourceAuthorization):
            raise ResearchServiceError("D03 transfer authorizer must return a typed decision")
        if not authorization.permits(
            source_id=source_id,
            source_version=source_version,
            scope=scope,
            project_id=project_id,
            project_version=project.version,
            evidence_ids=evidence_ids,
            evidence_versions=evidence_versions,
            evidence_content_hashes=exact_evidence_content_hashes,
            purpose=MODEL_PROCESSING_PURPOSE,
            destination_class=destination_class,
            policy_receipt=policy_receipt,
            now=self.clock(),
        ):
            raise ResearchServiceError("D03 model-processing provider transfer is denied or unproven")
        attestation_id = "MPA-" + hashlib.sha256(
            (authorization.authorization_ref + "|" + correlation_id + "|" + scope.group_id + "|"
             + str(scope.company_id) + "|" + str(scope.business_id)).encode("utf-8")
        ).hexdigest()[:32].upper()
        attestation = ModelProcessingTransferAttestation.from_authorization(
            authorization,
            attestation_id=attestation_id,
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            attested_at=self.clock(),
            correlation_id=correlation_id,
        )
        try:
            self.repository.create("model_processing_attestation", attestation)
        except ResearchRecordConflict:
            # A repeated exact read-back may reuse its stable correlation ID.
            # Preserve the first immutable timestamp and accept only an exact
            # decision/actor snapshot; never overwrite or mint a replacement.
            prior = self.repository.get("model_processing_attestation", attestation_id)
            if replace(prior, attested_at=attestation.attested_at) != attestation:
                raise ResearchServiceError(
                    "D03 transfer attestation identity conflicts with its immutable snapshot"
                )
        self.audit_sink.record_research_event(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=scope, record_type="model_processing_transfer_authorization",
            record_id=authorization.authorization_ref, status="allowed",
            version=source_version,
            action="research.source.model_processing_transfer.authorized",
            purpose=MODEL_PROCESSING_PURPOSE,
            correlation_id=correlation_id,
        )
        return authorization, policy_receipt

    def _model_processing_transfer_authorization_is_live(
        self, authorization, policy_receipt, *, source, project, scope,
        destination_class,
    ):
        now = self.clock()
        return (
            authorization.permits(
                source_id=source.source_id,
                source_version=source.version,
                scope=scope,
                project_id=project.project_id,
                project_version=project.version,
                evidence_ids=authorization.evidence_ids,
                evidence_versions=authorization.evidence_versions,
                evidence_content_hashes=authorization.evidence_content_hashes,
                purpose=MODEL_PROCESSING_PURPOSE,
                destination_class=destination_class,
                policy_receipt=policy_receipt,
                now=now,
            )
            and policy_receipt.matches(
                source_id=source.source_id,
                source_version=source.version,
                scope=scope,
                source_locator=source.source_locator,
                permitted_use=source.permitted_use,
                retrieval_mode=source.retrieval_mode,
                purpose=MODEL_PROCESSING_PURPOSE,
                terms_ref=source.terms_ref,
                license_ref=source.license_ref,
                access_policy_ref=source.access_policy_ref,
                robots_policy_ref=source.robots_policy_ref,
                now=now,
            )
        )

    def _read_authorized_model_processing_evidence_object(
        self, context, authorization, policy_receipt, *, evidence_id, evidence_version,
        source_id, source_version, project_id, scope, destination_class,
        correlation_id,
    ):
        """Read one exact evidence object under an already-issued batch decision."""
        try:
            evidence = self.repository.get("evidence", evidence_id)
            project = self.repository.get("project", project_id)
            source = self.repository.get("source", source_id)
        except ResearchRecordNotFound as exc:
            raise ResearchServiceError("Exact D03 evidence, project or source record was not found") from exc
        if (
            not authorization.covers_evidence_object(
                evidence_id=evidence_id,
                evidence_version=evidence_version,
                project_id=project_id,
                project_version=project.version,
                content_hash=evidence.content_hash,
            )
            or authorization.source_id != source_id
            or authorization.source_version != source_version
            or authorization.scope != scope
            or authorization.purpose != MODEL_PROCESSING_PURPOSE
            or authorization.destination_class != destination_class
            or evidence.version != evidence_version
            or evidence.project_id != project_id
            or evidence.source_id != source_id
            or evidence.scope != scope
            or evidence.status is not ResearchEvidenceStatus.VERIFIED
            or project.scope != scope
            or project.status is not ResearchStatus.ACTIVE
            or source.scope != scope
            or source.status is not ResearchStatus.APPROVED
            or source.version != source_version
        ):
            raise ResearchServiceError("Evidence object is not bound to the exact verified D03 source and project")
        if not self._model_processing_transfer_authorization_is_live(
            authorization, policy_receipt, source=source, project=project,
            scope=scope, destination_class=destination_class,
        ):
            raise ResearchServiceError(
                "D03 model-processing transfer authorization or source-policy receipt expired or mismatched before byte read"
            )
        reader = getattr(self.document_storage_verifier, "read_evidence_object", None)
        verifier_id = getattr(self.document_storage_verifier, "verifier_id", None)
        if not callable(reader) or not isinstance(verifier_id, str) or not verifier_id.strip():
            raise ResearchServiceError("D03 byte-level evidence object reader is not configured")
        try:
            content = reader(evidence.document_ref, scope=scope)
        except Exception as exc:
            raise ResearchServiceError("D03 evidence object read-back failed") from exc
        if not isinstance(content, bytes) or not content:
            raise ResearchServiceError("D03 evidence object reader must return non-empty immutable bytes")
        if len(content) > 25 * 1024 * 1024:
            raise ResearchServiceError("D03 evidence object exceeds the bounded read-back size")
        actual_digest = hashlib.sha256(content).hexdigest()
        expected_digest = evidence.content_hash.removeprefix("sha256:")
        if (
            len(expected_digest) != 64
            or any(char not in "0123456789abcdef" for char in expected_digest)
            or actual_digest != expected_digest
        ):
            raise ResearchServiceError("D03 evidence object bytes do not match the registered SHA-256 digest")
        if not self._model_processing_transfer_authorization_is_live(
            authorization, policy_receipt, source=source, project=project,
            scope=scope, destination_class=destination_class,
        ):
            raise ResearchServiceError(
                "D03 model-processing transfer authorization or source-policy receipt expired during evidence read-back"
            )
        verified_at = self.clock()
        try:
            parsed_time = datetime.fromisoformat(verified_at.replace("Z", "+00:00"))
        except (AttributeError, TypeError, ValueError) as exc:
            raise ResearchServiceError("D03 read-back clock must return a valid UTC timestamp") from exc
        if parsed_time.tzinfo is None or parsed_time.utcoffset() != timezone.utc.utcoffset(parsed_time):
            raise ResearchServiceError("D03 read-back clock must return a valid UTC timestamp")
        verification_ref = "d03-evidence-readback:" + evidence.evidence_id + ":" + actual_digest
        receipt = ResearchEvidenceObjectReadReceipt(
            evidence_id=evidence.evidence_id,
            evidence_version=evidence.version,
            project_id=project.project_id,
            source_id=source.source_id,
            source_record_version=source.version,
            document_ref=evidence.document_ref,
            content_hash=evidence.content_hash,
            size_bytes=len(content),
            scope=scope,
            verifier_id=verifier_id,
            verification_ref=verification_ref,
            policy_verification_ref=authorization.policy_verification_ref,
            transfer_authorization_ref=authorization.authorization_ref,
            purpose=MODEL_PROCESSING_PURPOSE,
            destination_class=destination_class,
            verified_at=verified_at,
        )
        trusted = self._trusted(context)
        self.audit_sink.record_research_event(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=scope,
            record_type="evidence_object_read_back",
            record_id=verification_ref,
            status="verified",
            version=evidence.version,
            action="research.evidence.object.read_back_verified",
            purpose=MODEL_PROCESSING_PURPOSE,
            transfer_authorization_ref=authorization.authorization_ref,
            correlation_id=correlation_id,
        )
        return receipt

    def read_model_processing_evidence_objects(
        self, context, *, evidence_ids, evidence_versions, source_id,
        source_version, project_id, scope, destination_class, correlation_id,
    ):
        """Read a bounded exact evidence set under one D03 transfer decision."""
        if (
            not isinstance(evidence_ids, tuple) or not evidence_ids
            or any(not isinstance(item, str) or not item.strip() for item in evidence_ids)
            or len(set(evidence_ids)) != len(evidence_ids)
            or not isinstance(evidence_versions, tuple)
            or len(evidence_versions) != len(evidence_ids)
            or any(isinstance(item, bool) or not isinstance(item, int) or item < 1
                   for item in evidence_versions)
            or len(evidence_ids) > 50
            or not isinstance(project_id, str) or not project_id.strip()
        ):
            raise ResearchServiceError("Exact bounded D03 evidence identities and versions are required")
        authorization, policy_receipt = self._authorize_model_processing_transfer_with_receipt(
            context,
            source_id=source_id,
            source_version=source_version,
            project_id=project_id,
            scope=scope,
            evidence_ids=evidence_ids,
            evidence_versions=evidence_versions,
            destination_class=destination_class,
            correlation_id=correlation_id,
        )
        receipts = tuple(
            self._read_authorized_model_processing_evidence_object(
                context, authorization, policy_receipt,
                evidence_id=evidence_id,
                evidence_version=evidence_version,
                source_id=source_id,
                source_version=source_version,
                project_id=project_id,
                scope=scope,
                destination_class=destination_class,
                correlation_id=correlation_id,
            )
            for evidence_id, evidence_version in zip(evidence_ids, evidence_versions)
        )
        return receipts

    def read_model_processing_evidence_object(
        self, context, *, evidence_id, evidence_version, source_id, source_version,
        project_id, scope, destination_class, correlation_id,
    ):
        """Read one evidence object through the same one-decision batch contract."""
        return self.read_model_processing_evidence_objects(
            context,
            evidence_ids=(evidence_id,),
            evidence_versions=(evidence_version,),
            source_id=source_id,
            source_version=source_version,
            project_id=project_id,
            scope=scope,
            destination_class=destination_class,
            correlation_id=correlation_id,
        )[0]

    def create_source_draft(self,context,source:ResearchSource,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"source.create",source.scope)
        if source.created_by!=trusted.principal.employee_id or source.status!=ResearchStatus.DRAFT:
            raise ResearchServiceError("Only the authenticated source owner may create Draft source")
        self._verify_source_policy_receipt(source, purpose=source.permitted_use)
        with self.transaction_context():
            saved=self.repository.create("source",source)
            self._audit(trusted,saved,"source","source.draft_created",correlation_id)
        return saved

    def review_source(self,context,source_id,*,correlation_id):
        trusted=self._trusted(context); source=self.repository.get("source",source_id)
        self._authorize(trusted,"source.review",source.scope)
        if source.status!=ResearchStatus.DRAFT or trusted.principal.employee_id==source.created_by:
            raise ResearchServiceError("Research source requires independent review")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,review_type="source_policy",scope=source.scope):
            raise ResearchServiceError("Source policy reviewer qualification is not verified")
        reviewed=replace(source,status=ResearchStatus.REVIEWED,
            reviewed_by=trusted.principal.employee_id,reviewed_at=self.clock(),version=source.version+1)
        with self.transaction_context():
            saved=self.repository.save("source",reviewed,expected_version=source.version)
            self._audit(trusted,saved,"source","source.reviewed",correlation_id)
        return saved

    def approve_source(self,context,source_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); source=self.repository.get("source",source_id)
        self._authorize(trusted,"source.approve",source.scope)
        if source.status!=ResearchStatus.REVIEWED:
            raise ResearchServiceError("Only independently reviewed sources may be approved")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=source_id,scope=source.scope):
            raise ResearchServiceError("Owner approval evidence is not verified for source activation")
        approved=replace(source,status=ResearchStatus.APPROVED,owner_approval_ref=approval_ref,
            version=source.version+1)
        with self.transaction_context():
            saved=self.repository.save("source",approved,expected_version=source.version)
            self._audit(trusted,saved,"source","source.approved",correlation_id)
        return saved

    def create_project(self,context,project:ResearchProject,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"project.create",project.scope)
        if project.created_by!=trusted.principal.employee_id or project.status!=ResearchStatus.DRAFT:
            raise ResearchServiceError("Only the authenticated researcher may create Draft project")
        for source_id in project.source_ids:
            source=self.repository.get("source",source_id)
            if source.scope!=project.scope or source.status!=ResearchStatus.APPROVED:
                raise ResearchServiceError("Project sources must be approved and in exact scope")
        with self.transaction_context():
            saved=self.repository.create("project",project)
            self._audit(trusted,saved,"project","project.created",correlation_id)
        return saved

    def activate_project(self,context,project_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); project=self.repository.get("project",project_id)
        self._authorize(trusted,"project.activate",project.scope)
        if project.status!=ResearchStatus.DRAFT:
            raise ResearchServiceError("Only Draft research projects may be activated")
        try:
            project.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise ResearchServiceError("Cross-border research activity must receive an approved jurisdiction determination before activation") from exc
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=project_id,scope=project.scope):
            raise ResearchServiceError("Owner approval evidence is not verified for project activation")
        active=replace(project,status=ResearchStatus.ACTIVE,approval_ref=approval_ref,version=project.version+1)
        with self.transaction_context():
            saved=self.repository.save("project",active,expected_version=project.version)
            self._audit(trusted,saved,"project","project.activated",correlation_id)
        return saved

    def determine_project_jurisdiction(self,context,project_id,*,determined_context,approval_ref,correlation_id):
        trusted=self._trusted(context)
        project=self.repository.get("project",project_id)
        self._authorize(trusted,"project.activate",project.scope)
        if not isinstance(determined_context,ActivityJurisdictionContext):
            raise ResearchServiceError("A complete activity jurisdiction context is required")
        if determined_context.reviewed_by!=trusted.principal.employee_id:
            raise ResearchServiceError("Jurisdiction reviewer must match the authenticated employee")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,review_type="jurisdiction_determination",scope=project.scope):
            raise ResearchServiceError("Qualified jurisdiction reviewer assignment is not verified")
        if not self.approval_verifier.verify_approved_request(
            approval_ref,task_id=project_id,scope=project.scope):
            raise ResearchServiceError("Owner approval evidence for jurisdiction determination is not verified")
        if determined_context.owner_approval_ref!=approval_ref:
            raise ResearchServiceError("Determined context must retain the verified Owner approval reference")
        try:
            validate_context_transition(project.jurisdiction_context,determined_context)
        except JurisdictionContextError as exc:
            raise ResearchServiceError("Research jurisdiction determination transition is invalid") from exc
        updated=replace(project,jurisdiction_context=determined_context,version=project.version+1)
        with self.transaction_context():
            saved=self.repository.save("project",updated,expected_version=project.version)
            self._audit(trusted,saved,"project","research.jurisdiction_determined",correlation_id)
        return saved

    def capture_evidence(self,context,evidence:ResearchEvidence,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"evidence.capture",evidence.scope)
        if evidence.prepared_by!=trusted.principal.employee_id or evidence.status!=ResearchEvidenceStatus.CAPTURED:
            raise ResearchServiceError("Evidence capture actor must match authenticated researcher")
        project=self.repository.get("project",evidence.project_id)
        source=self.repository.get("source",evidence.source_id)
        if project.scope!=evidence.scope or project.status!=ResearchStatus.ACTIVE or evidence.source_id not in project.source_ids:
            raise ResearchServiceError("Evidence must belong to an active exact-scope project and its source allowlist")
        if source.scope!=evidence.scope or source.status!=ResearchStatus.APPROVED:
            raise ResearchServiceError("Evidence source is not approved")
        if not self.evidence_capture_verifier.verify_capture(
            evidence.source_url,source=source,project=project,published_at=evidence.published_at,
            retrieved_at=evidence.retrieved_at,content_hash=evidence.content_hash,
            extraction_method=evidence.extraction_method):
            raise ResearchServiceError("Evidence provenance or permitted retrieval method is not verified")
        if not self.document_storage_verifier.verify_evidence_object(
            evidence.document_ref,content_hash=evidence.content_hash,scope=evidence.scope):
            raise ResearchServiceError("Evidence object storage and integrity verification failed")
        with self.transaction_context():
            saved=self.repository.create("evidence",evidence)
            self._audit(trusted,saved,"evidence","evidence.captured",correlation_id)
        return saved

    def verify_evidence(self,context,evidence_id,*,correlation_id):
        trusted=self._trusted(context); evidence=self.repository.get("evidence",evidence_id)
        self._authorize(trusted,"evidence.verify",evidence.scope)
        if evidence.status!=ResearchEvidenceStatus.CAPTURED or trusted.principal.employee_id==evidence.prepared_by:
            raise ResearchServiceError("Research evidence requires independent verification")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,review_type="evidence_verification",scope=evidence.scope):
            raise ResearchServiceError("Evidence reviewer qualification is not verified")
        verified=replace(evidence,status=ResearchEvidenceStatus.VERIFIED,
            verified_by=trusted.principal.employee_id,verified_at=self.clock(),version=evidence.version+1)
        with self.transaction_context():
            saved=self.repository.save("evidence",verified,expected_version=evidence.version)
            self._audit(trusted,saved,"evidence","evidence.verified",correlation_id)
        return saved

    def create_finding(self,context,finding:ResearchFinding,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"finding.create",finding.scope)
        if finding.prepared_by!=trusted.principal.employee_id or finding.status!=ResearchFindingStatus.DRAFT:
            raise ResearchServiceError("Only the authenticated researcher may create Draft finding")
        project=self.repository.get("project",finding.project_id)
        if project.scope!=finding.scope or project.status!=ResearchStatus.ACTIVE:
            raise ResearchServiceError("Finding must belong to an active exact-scope project")
        evidence=[]
        for ref in finding.evidence_refs:
            item=self.repository.get("evidence",ref)
            if item.scope!=finding.scope or item.project_id!=finding.project_id or item.status!=ResearchEvidenceStatus.VERIFIED:
                raise ResearchServiceError("Findings may cite only verified evidence from the same project")
            evidence.append(item)
        if finding.confidence>=Decimal("0.8") and len({x.source_id for x in evidence})<2 and not any(
            self.repository.get("source",x.source_id).trust_tier==ResearchTrustTier.TIER_1 for x in evidence
        ):
            raise ResearchServiceError("High-confidence findings require two independent sources or one Tier-1 primary source")
        if not self.finding_verifier.validate_claim(finding.claim,evidence=tuple(evidence),
            confidence=finding.confidence,confidence_rationale=finding.confidence_rationale,
            limitations=finding.limitations,scope=finding.scope):
            raise ResearchServiceError("Finding claim is not supported by its evidence and limitations")
        with self.transaction_context():
            saved=self.repository.create("finding",finding)
            self._audit(trusted,saved,"finding","finding.created",correlation_id)
        return saved

    def review_finding(self,context,finding_id,*,correlation_id):
        trusted=self._trusted(context); finding=self.repository.get("finding",finding_id)
        self._authorize(trusted,"finding.review",finding.scope)
        if finding.status!=ResearchFindingStatus.DRAFT or trusted.principal.employee_id==finding.prepared_by:
            raise ResearchServiceError("Research finding requires independent review")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,review_type="finding_review",scope=finding.scope):
            raise ResearchServiceError("Finding reviewer qualification is not verified")
        evidence=tuple(self.repository.get("evidence",ref) for ref in finding.evidence_refs)
        if any(x.status!=ResearchEvidenceStatus.VERIFIED or x.scope!=finding.scope for x in evidence):
            raise ResearchServiceError("Finding evidence is no longer verified")
        if not self.finding_verifier.validate_claim(finding.claim,evidence=evidence,
            confidence=finding.confidence,confidence_rationale=finding.confidence_rationale,
            limitations=finding.limitations,scope=finding.scope):
            raise ResearchServiceError("Finding could not be independently corroborated")
        reviewed=replace(finding,status=ResearchFindingStatus.REVIEWED,
            reviewed_by=trusted.principal.employee_id,reviewed_at=self.clock(),version=finding.version+1)
        with self.transaction_context():
            saved=self.repository.save("finding",reviewed,expected_version=finding.version)
            self._audit(trusted,saved,"finding","finding.reviewed",correlation_id)
        return saved

    def create_report(self,context,report:ResearchReport,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"report.create",report.scope)
        if report.prepared_by!=trusted.principal.employee_id or report.status!=ResearchStatus.DRAFT:
            raise ResearchServiceError("Only the authenticated researcher may create Draft report")
        project=self.repository.get("project",report.project_id)
        if project.scope!=report.scope:
            raise ResearchServiceError("Report project scope mismatch")
        for ref in report.finding_refs:
            finding=self.repository.get("finding",ref)
            if finding.scope!=report.scope or finding.project_id!=report.project_id or finding.status!=ResearchFindingStatus.REVIEWED:
                raise ResearchServiceError("Reports may include only reviewed findings from the same project")
        with self.transaction_context():
            saved=self.repository.create("report",report)
            self._audit(trusted,saved,"report","report.created",correlation_id)
        return saved

    def review_report(self,context,report_id,*,correlation_id):
        trusted=self._trusted(context); report=self.repository.get("report",report_id)
        self._authorize(trusted,"report.review",report.scope)
        if report.status!=ResearchStatus.DRAFT or trusted.principal.employee_id==report.prepared_by:
            raise ResearchServiceError("Research report requires independent review")
        if not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id,review_type="report_review",scope=report.scope):
            raise ResearchServiceError("Research report reviewer qualification is not verified")
        if not self.report_verifier.verify_report_integrity(report,repository=self.repository):
            raise ResearchServiceError("Research report evidence, limitations or recommendation are incomplete")
        reviewed=replace(report,status=ResearchStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=report.version+1)
        with self.transaction_context():
            saved=self.repository.save("report",reviewed,expected_version=report.version)
            self._audit(trusted,saved,"report","report.reviewed",correlation_id)
        return saved

    def approve_report(self,context,report_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); report=self.repository.get("report",report_id)
        self._authorize(trusted,"report.approve",report.scope)
        if report.status!=ResearchStatus.REVIEWED:
            raise ResearchServiceError("Only independently reviewed research reports may be approved")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=report_id,scope=report.scope):
            raise ResearchServiceError("Owner approval evidence is not verified")
        approved=replace(report,status=ResearchStatus.APPROVED,owner_approval_ref=approval_ref,
            version=report.version+1)
        with self.transaction_context():
            saved=self.repository.save("report",approved,expected_version=report.version)
            self._audit(trusted,saved,"report","report.approved",correlation_id)
        return saved


    @staticmethod
    def _read_fingerprint(record_type, scope, *, filters, page_size):
        payload = {
            "record_type": record_type,
            "scope": [scope.group_id, scope.company_id, scope.business_id],
            "filters": filters,
            "page_size": page_size,
            "ordering": "record_id ASC",
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(raw).hexdigest()

    @staticmethod
    def _read_snapshot(records):
        rows = []
        for record in records:
            if hasattr(record, "assertion_id"):
                record_id = record.assertion_id
            elif hasattr(record, "source_id"):
                record_id = record.source_id
            elif hasattr(record, "project_id") and hasattr(record, "evidence_id"):
                record_id = record.evidence_id
            elif hasattr(record, "finding_id"):
                record_id = record.finding_id
            else:
                record_id = getattr(record, "project_id", "")
            rows.append([record_id, record.status.value, record.version])
        raw = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(raw).hexdigest()

    def _encode_read_cursor(self, *, query_fingerprint, snapshot_ref, last_record_id):
        if self.read_cursor_signer is None:
            return None
        payload = {
            "query": query_fingerprint,
            "snapshot": snapshot_ref,
            "last": last_record_id,
        }
        token = self.read_cursor_signer.encode(payload)
        if not isinstance(token, str) or not token:
            raise ResearchServiceError("Research cursor signer returned an invalid token")
        return token

    def _decode_read_cursor(self, cursor):
        if self.read_cursor_signer is None:
            raise ResearchServiceError("Signed research cursor verification is not configured")
        try:
            value = self.read_cursor_signer.decode(cursor)
            if not isinstance(value, dict) or set(value) != {"query", "snapshot", "last"} or not all(
                isinstance(value[key], str) and value[key] for key in value
            ):
                raise ValueError("invalid cursor fields")
            return value
        except Exception as exc:
            raise ResearchServiceError("Research read cursor is invalid or its signature is not verified") from exc


    def _authorize_retrieval_grant(self, trusted, operation, scope):
        self._authorize(trusted, "retrieval_grant." + operation, scope)

    def create_source_retrieval_grant(self, context, grant, *, correlation_id):
        """Persist a source-specific grant only after exact D03 source and approval checks."""
        if not isinstance(grant, SourceRetrievalAuthorizationGrant):
            raise TypeError("D03 source retrieval authorization grant required")
        trusted = self._trusted(context)
        self._validate_read_scope(grant.scope)
        self._authorize_retrieval_grant(trusted, "create", grant.scope)
        if grant.approved_by != trusted.principal.employee_id:
            raise ResearchServiceError("Grant approver must match the authenticated employee")
        if not self.qualified_reviewer or not self.qualified_reviewer.is_qualified_reviewer(
            trusted.principal.employee_id, review_type="source_retrieval_grant", scope=grant.scope,
        ):
            raise ResearchServiceError("Qualified retrieval-grant approver is not verified")
        if not self.approval_verifier or not self.approval_verifier.verify_approved_request(
            grant.approval_ref, task_id=grant.grant_id, scope=grant.scope,
        ):
            raise ResearchServiceError("Owner approval evidence is not verified for this retrieval grant")
        try:
            source = self.repository.get("source", grant.source_id)
        except ResearchRecordNotFound as exc:
            raise ResearchServiceError("Exact approved D03 source does not exist") from exc
        if source.retrieval_mode != "automated_http_v1":
            raise ResearchServiceError("Automated retrieval grant requires the exact D03 automated_http_v1 source mode")
        if (
            source.status is not ResearchStatus.APPROVED
            or source.version != grant.source_version
            or source.scope != grant.scope
            or source.permitted_use != grant.permitted_use
            or source.terms_ref != grant.terms_ref
            or source.license_ref != grant.license_ref
            or source.access_policy_ref != grant.access_policy_ref
            or source.robots_policy_ref != grant.robots_policy_ref
        ):
            raise ResearchServiceError("Grant does not exactly match the approved D03 source version, scope and policy references")
        try:
            source_url = urlsplit(source.source_locator)
            grant_url = urlsplit(grant.origin)
            source_host = source_url.hostname.encode("idna").decode("ascii").lower()
            grant_host = grant_url.hostname.encode("idna").decode("ascii").lower()
        except (AttributeError, UnicodeError, ValueError) as exc:
            raise ResearchServiceError("D03 source locator cannot be bound to the grant origin") from exc
        source_path = source_url.path or "/"
        if (
            source_url.scheme != "https" or source_url.username is not None
            or source_url.password is not None or source_url.query or source_url.fragment
            or (source_url.scheme, source_host, source_url.port or 443)
               != (grant_url.scheme, grant_host, grant_url.port or 443)
            or "%" in source_path or "\\" in source_path
            or any(segment in {".", ".."} for segment in source_path.split("/"))
        ):
            raise ResearchServiceError("Grant origin must exactly match the approved D03 source locator")
        source_prefix = source_path.rstrip("/") or "/"
        grant_prefix = grant.path_prefix.rstrip("/") or "/"
        if source_prefix != "/" and not (
            grant_prefix == source_prefix or grant_prefix.startswith(source_prefix + "/")
        ):
            raise ResearchServiceError("Grant path boundary must remain within the approved D03 source locator path")
        policy_receipt = self._verify_source_policy_receipt(
            source, purpose=grant.purpose,
        )
        grant = replace(
            grant,
            terms_verification=policy_receipt.terms_verification,
            license_verification=policy_receipt.license_verification,
            access_verification=policy_receipt.access_verification,
            robots_verification=policy_receipt.robots_verification,
            policy_verification_ref=policy_receipt.verification_ref,
        )
        with self.transaction_context():
            saved = self.repository.create_retrieval_grant(grant)
            self.audit_sink.record_research_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=grant.scope, record_type="retrieval_grant",
                record_id=grant.grant_id, status="active", version=1,
                action="research.source.retrieval_grant.created",
                correlation_id=correlation_id,
            )
        return saved

    def read_source_retrieval_grant(
        self, context, grant_id, *, source_id, source_version, scope,
        purpose, correlation_id,
    ):
        """Read an exact active-source grant through D03 authorization and audit."""
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Retrieval-grant read purpose is required")
        self._authorize_retrieval_grant(trusted, "read", scope)
        with self.transaction_context():
            grant = self.repository.get_retrieval_grant(grant_id, scope=scope)
            valid = (
                grant is not None and grant.source_id == source_id
                and grant.source_version == source_version
            )
            if valid:
                try:
                    source = self.repository.get("source", source_id)
                except ResearchRecordNotFound:
                    source = None
                valid = (
                    source is not None and source.status is ResearchStatus.APPROVED
                    and source.version == source_version and source.scope == scope
                    and source.retrieval_mode == "automated_http_v1"
                )
            self.audit_sink.record_research_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=scope, record_type="retrieval_grant_read",
                record_id=grant_id, status="complete" if valid else "not_found",
                version=1, action="research.source.retrieval_grant.read",
                purpose=purpose, correlation_id=correlation_id,
            )
            return grant if valid else None

    def revoke_source_retrieval_grant(self, context, grant_id, *, scope, correlation_id):
        """Revoke a grant monotonically; revocation cannot be undone."""
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        self._authorize_retrieval_grant(trusted, "revoke", scope)
        with self.transaction_context():
            grant = self.repository.get_retrieval_grant(grant_id, scope=scope)
            if grant is None:
                raise ResearchServiceError("Retrieval grant was not found in the exact Foundation scope")
            if grant.revoked:
                return grant
            revoked = self.repository.revoke_retrieval_grant(grant_id, scope=scope)
            self.audit_sink.record_research_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=scope, record_type="retrieval_grant",
                record_id=grant_id, status="revoked", version=2,
                action="research.source.retrieval_grant.revoked",
                correlation_id=correlation_id,
            )
        return revoked

    def _audit_read(self, trusted, *, scope, record_type, record_id, status,
                    purpose, correlation_id):
        self.audit_sink.record_research_event(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=scope,
            record_type=record_type,
            record_id=record_id,
            status=status,
            version=1,
            action="research.read",
            purpose=purpose,
            correlation_id=correlation_id,
        )


    @staticmethod
    def _validate_read_scope(scope):
        if not isinstance(scope, Scope):
            raise ResearchServiceError("Exact Foundation scope is required")
        if not scope.group_id or not scope.company_id or not scope.business_id:
            raise ResearchServiceError("Research reads require exact Group, Company and Business scope")

    def _read_single(self, context, *, record_type, record_id, scope, purpose,
                     correlation_id, allowed_statuses):
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Research read purpose is required")
        fingerprint = self._read_fingerprint(
            record_type, scope, filters={"record_id": record_id, "statuses": sorted(allowed_statuses)},
            page_size=1,
        )
        with self.transaction_context():
            try:
                self._authorize(trusted, "research.read", scope)
            except PermissionError:
                self._audit_read(trusted, scope=scope, record_type=record_type+"_read",
                    record_id=fingerprint, status=ResearchReadOutcome.DENIED.value,
                    purpose=purpose, correlation_id=correlation_id)
                return ResearchReadPage(ResearchReadOutcome.DENIED, scope, fingerprint,
                    None, None, False, None, ())
            try:
                record = self.repository.get(record_type, record_id)
            except ResearchRecordNotFound:
                record = None
            if record is None or record.scope != scope or record.status.value not in allowed_statuses:
                self._audit_read(trusted, scope=scope, record_type=record_type+"_read",
                    record_id=record_id, status=ResearchReadOutcome.NOT_FOUND.value,
                    purpose=purpose, correlation_id=correlation_id)
                return ResearchReadPage(ResearchReadOutcome.NOT_FOUND, scope, fingerprint,
                    None, None, False, None, ())
            snapshot = self._read_snapshot((record,))
            self._audit_read(trusted, scope=scope, record_type=record_type+"_read",
                record_id=record_id, status=ResearchReadOutcome.COMPLETE.value,
                purpose=purpose, correlation_id=correlation_id)
            return ResearchReadPage(ResearchReadOutcome.COMPLETE, scope, fingerprint,
                snapshot, "record_id ASC", True, None, (record,))

    def read_approved_source(self, context, source_id, *, scope, purpose, correlation_id):
        return self._read_single(
            context, record_type="source", record_id=source_id, scope=scope,
            purpose=purpose, correlation_id=correlation_id,
            allowed_statuses={ResearchStatus.APPROVED.value},
        )

    def read_active_project(self, context, project_id, *, scope, purpose, correlation_id):
        return self._read_single(
            context, record_type="project", record_id=project_id, scope=scope,
            purpose=purpose, correlation_id=correlation_id,
            allowed_statuses={ResearchStatus.ACTIVE.value},
        )

    def _read_collection(self, context, *, record_type, records, scope, purpose,
                         correlation_id, filters, page_size, cursor):
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Research read purpose is required")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 100:
            raise ValueError("page_size must be an integer between 1 and 100")
        fingerprint = self._read_fingerprint(
            record_type, scope, filters=filters, page_size=page_size,
        )
        with self.transaction_context():
            try:
                self._authorize(trusted, "research.read", scope)
            except PermissionError:
                self._audit_read(trusted, scope=scope, record_type=record_type+"_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.DENIED.value,
                    purpose=purpose, correlation_id=correlation_id)
                return ResearchReadPage(ResearchReadOutcome.DENIED, scope, fingerprint,
                    None, None, False, None, ())
            # The repository caps one deterministic snapshot at 500 rows. Hitting
            # that cap cannot prove terminal completeness, so fail closed.
            if len(records) >= 500:
                self._audit_read(trusted, scope=scope, record_type=record_type+"_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.INCOMPLETE.value,
                    purpose=purpose, correlation_id=correlation_id)
                return ResearchReadPage(ResearchReadOutcome.INCOMPLETE, scope, fingerprint,
                    None, "record_id ASC", False, None, ())
            snapshot = self._read_snapshot(records)
            visible_records = tuple(
                item for item in records
                if (
                    (record_type != "source" or item.status == ResearchStatus.APPROVED)
                    and (
                        record_type != "finding"
                        or item.status == ResearchFindingStatus.REVIEWED
                    )
                )
            )
            start = 0
            if cursor is not None:
                decoded = self._decode_read_cursor(cursor)
                if decoded["query"] != fingerprint:
                    raise ResearchServiceError("Research read cursor does not match scope/query/page size")
                if decoded["snapshot"] != snapshot:
                    self._audit_read(trusted, scope=scope, record_type=record_type+"_collection",
                        record_id=fingerprint, status=ResearchReadOutcome.INCOMPLETE.value,
                        purpose=purpose, correlation_id=correlation_id)
                    return ResearchReadPage(ResearchReadOutcome.INCOMPLETE, scope, fingerprint,
                        snapshot, "record_id ASC", False, None, ())
                ids = [
                    getattr(item, "assertion_id", None) or getattr(item, "source_id", None)
                    or getattr(item, "evidence_id", None) or getattr(item, "finding_id", None)
                    or getattr(item, "project_id", None)
                    for item in visible_records
                ]
                if decoded["last"] not in ids:
                    raise ResearchServiceError("Research read cursor position is not in the pinned snapshot")
                start = ids.index(decoded["last"]) + 1
            page_items = visible_records[start:start + page_size]
            terminal = start + len(page_items) >= len(visible_records)
            next_cursor = None
            outcome = ResearchReadOutcome.COMPLETE if terminal else ResearchReadOutcome.INCOMPLETE
            if not terminal and page_items:
                item = page_items[-1]
                last_id = (getattr(item, "assertion_id", None) or getattr(item, "source_id", None)
                           or getattr(item, "evidence_id", None) or getattr(item, "finding_id", None)
                           or getattr(item, "project_id", None))
                next_cursor = self._encode_read_cursor(
                    query_fingerprint=fingerprint, snapshot_ref=snapshot, last_record_id=last_id,
                )
            self._audit_read(trusted, scope=scope, record_type=record_type+"_collection",
                record_id=fingerprint, status=outcome.value,
                purpose=purpose, correlation_id=correlation_id)
            return ResearchReadPage(outcome, scope, fingerprint, snapshot,
                "record_id ASC", terminal, next_cursor, tuple(page_items))

    def list_approved_sources(self, context, *, scope, purpose, page_size=100,
                              cursor=None, correlation_id):
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Research read purpose is required")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 100:
            raise ValueError("page_size must be an integer between 1 and 100")
        try:
            self._authorize(trusted, "research.read", scope)
        except PermissionError:
            fingerprint = self._read_fingerprint(
                "source", scope, filters={"status": ResearchStatus.APPROVED.value},
                page_size=page_size,
            )
            with self.transaction_context():
                self._audit_read(trusted, scope=scope, record_type="source_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.DENIED.value,
                    purpose=purpose, correlation_id=correlation_id)
            return ResearchReadPage(ResearchReadOutcome.DENIED, scope, fingerprint,
                None, None, False, None, ())
        # ResearchSource currently has no governed country/product coverage fields.
        # Return only approved source records; TIA must treat absent coverage as UNKNOWN.
        records = self.repository.list_for_scope("source", scope, limit=500)
        return self._read_collection(
            context, record_type="source", records=records, scope=scope,
            purpose=purpose, correlation_id=correlation_id,
            filters={"status": ResearchStatus.APPROVED.value},
            page_size=page_size, cursor=cursor,
        )

    def list_approved_source_coverage(
        self, context, *, scope, source_refs, purpose, correlation_id,
        page_size=100, cursor=None,
    ):
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Research read purpose is required")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 100:
            raise ValueError("page_size must be an integer between 1 and 100")
        if not isinstance(source_refs, tuple) or not 1 <= len(source_refs) <= 100:
            raise ValueError("source_refs must be a non-empty tuple of at most 100 source/version pairs")
        normalized_refs = []
        for item in source_refs:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("Each source reference must contain an exact source ID and version")
            try:
                source_id_bytes = item[0].encode("utf-8") if isinstance(item[0], str) else b""
            except UnicodeEncodeError:
                source_id_bytes = b""
            if (
                not isinstance(item[0], str) or not item[0].strip()
                or not 1 <= len(source_id_bytes) <= 128
                or any(unicodedata.category(character) == "Cc" for character in item[0])
                or isinstance(item[1], bool) or not isinstance(item[1], int) or item[1] < 1
            ):
                raise ValueError("Each source reference must contain a bounded source ID and positive version")
            normalized_refs.append((item[0], item[1]))
        if len(set(normalized_refs)) != len(normalized_refs):
            raise ValueError("source_refs must be unique")
        normalized_refs = tuple(sorted(normalized_refs))
        filters = {
            "source_refs": [[source_id, source_version] for source_id, source_version in normalized_refs],
            "status": ResearchStatus.APPROVED.value,
        }
        fingerprint = self._read_fingerprint(
            "coverage_assertion", scope, filters=filters, page_size=page_size,
        )

        with self.transaction_context():
            try:
                self._authorize(trusted, "research.read", scope)
            except PermissionError:
                page = ResearchReadPage(
                    ResearchReadOutcome.DENIED, scope, fingerprint, None, None, False, None, (),
                )
            else:
                for source_id, source_version in normalized_refs:
                    try:
                        source = self.repository.get("source", source_id)
                    except ResearchRecordNotFound:
                        source = None
                    if (
                        source is None or source.scope != scope
                        or source.status != ResearchStatus.APPROVED
                        or source.version != source_version
                    ):
                        page = ResearchReadPage(
                            ResearchReadOutcome.NOT_FOUND, scope, fingerprint, None, None, False, None, (),
                        )
                        break
                else:
                    records = self.repository.list_coverage_for_sources(
                        normalized_refs, scope, limit=500,
                    )
                    if len(records) >= 500:
                        page = ResearchReadPage(
                            ResearchReadOutcome.INCOMPLETE, scope, fingerprint,
                            None, "assertion_id ASC", False, None, (),
                        )
                    else:
                        approved = tuple(
                            record for record in records
                            if record.status == ResearchStatus.APPROVED
                        )
                        evidence_valid = True
                        for assertion in approved:
                            if (
                                assertion.scope != scope
                                or (assertion.source_id, assertion.source_version) not in set(normalized_refs)
                            ):
                                evidence_valid = False
                                break
                            for evidence_id in assertion.evidence_refs:
                                try:
                                    evidence = self.repository.get("evidence", evidence_id)
                                except ResearchRecordNotFound:
                                    evidence = None
                                if (
                                    evidence is None or evidence.scope != scope
                                    or evidence.source_id != assertion.source_id
                                    or evidence.status != ResearchEvidenceStatus.VERIFIED
                                ):
                                    evidence_valid = False
                                    break
                            if not evidence_valid:
                                break
                        if not evidence_valid:
                            page = ResearchReadPage(
                                ResearchReadOutcome.UNKNOWN, scope, fingerprint, None, None, False, None, (),
                            )
                        else:
                            snapshot = self._read_snapshot(approved)
                            start = 0
                            cursor_valid = True
                            if cursor is not None:
                                try:
                                    decoded = self._decode_read_cursor(cursor)
                                    if decoded["query"] != fingerprint or decoded["snapshot"] != snapshot:
                                        cursor_valid = False
                                    else:
                                        ids = [item.assertion_id for item in approved]
                                        if decoded["last"] not in ids:
                                            cursor_valid = False
                                        else:
                                            start = ids.index(decoded["last"]) + 1
                                except ResearchServiceError:
                                    cursor_valid = False
                                if not cursor_valid:
                                    page = ResearchReadPage(
                                        ResearchReadOutcome.INCOMPLETE, scope, fingerprint,
                                        None, "assertion_id ASC", False, None, (),
                                    )
                            if cursor is None or cursor_valid:
                                page_items = approved[start:start + page_size]
                                terminal = start + len(page_items) >= len(approved)
                                next_cursor = None
                                outcome = ResearchReadOutcome.COMPLETE if terminal else ResearchReadOutcome.INCOMPLETE
                                if not terminal and page_items:
                                    if self.read_cursor_signer is None:
                                        page = ResearchReadPage(
                                            ResearchReadOutcome.INCOMPLETE, scope, fingerprint,
                                            None, "assertion_id ASC", False, None, (),
                                        )
                                    else:
                                        try:
                                            next_cursor = self._encode_read_cursor(
                                                query_fingerprint=fingerprint,
                                                snapshot_ref=snapshot,
                                                last_record_id=page_items[-1].assertion_id,
                                            )
                                        except ResearchServiceError:
                                            next_cursor = None
                                        if next_cursor is None:
                                            page = ResearchReadPage(
                                                ResearchReadOutcome.INCOMPLETE, scope, fingerprint,
                                                None, "assertion_id ASC", False, None, (),
                                            )
                                        else:
                                            page = ResearchReadPage(
                                                outcome, scope, fingerprint, snapshot,
                                                "assertion_id ASC", False, next_cursor, tuple(page_items),
                                            )
                                else:
                                    page = ResearchReadPage(
                                        outcome, scope, fingerprint, snapshot,
                                        "assertion_id ASC", terminal, None, tuple(page_items),
                                    )

        audit_confirmed = False
        if self.coverage_audit_sink is not None:
            try:
                audit_confirmed = self.coverage_audit_sink.record_coverage_read(
                    trusted=trusted,
                    scope=scope,
                    query_fingerprint=fingerprint,
                    outcome=page.outcome,
                    correlation_id=correlation_id,
                ) is True
            except Exception:
                audit_confirmed = False
        if not audit_confirmed:
            _logger.error(
                "research_coverage_read_audit_unconfirmed",
                extra={"failure_type": "AuditAppendNotConfirmed", "outcome": page.outcome.value},
            )
            if page.outcome == ResearchReadOutcome.COMPLETE:
                return ResearchReadPage(
                    ResearchReadOutcome.UNKNOWN, scope, fingerprint, None, None, False, None, (),
                )
            if page.outcome == ResearchReadOutcome.INCOMPLETE:
                return ResearchReadPage(
                    ResearchReadOutcome.INCOMPLETE, scope, fingerprint, None,
                    "assertion_id ASC", False, None, (),
                )
        return page

    def list_project_evidence(self, context, *, project_id, scope, purpose,
                              page_size=100, cursor=None, correlation_id):
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Research read purpose is required")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 100:
            raise ValueError("page_size must be an integer between 1 and 100")
        fingerprint = self._read_fingerprint(
            "evidence", scope, filters={"project_id": project_id}, page_size=page_size,
        )
        try:
            self._authorize(trusted, "research.read", scope)
        except PermissionError:
            with self.transaction_context():
                self._audit_read(trusted, scope=scope, record_type="evidence_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.DENIED.value,
                    purpose=purpose, correlation_id=correlation_id)
            return ResearchReadPage(ResearchReadOutcome.DENIED, scope, fingerprint,
                None, None, False, None, ())
        with self.transaction_context():
            try:
                project = self.repository.get("project", project_id)
            except ResearchRecordNotFound:
                project = None
            if project is None or project.scope != scope or project.status != ResearchStatus.ACTIVE:
                self._audit_read(trusted, scope=scope, record_type="evidence_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.NOT_FOUND.value,
                    purpose=purpose, correlation_id=correlation_id)
                return ResearchReadPage(ResearchReadOutcome.NOT_FOUND, scope, fingerprint,
                    None, None, False, None, ())
            records = self.repository.list_for_project("evidence", project_id, scope, limit=500)
        return self._read_collection(
            context, record_type="evidence", records=records, scope=scope,
            purpose=purpose, correlation_id=correlation_id,
            filters={"project_id": project_id}, page_size=page_size, cursor=cursor,
        )

    def list_project_findings(self, context, *, project_id, scope, purpose,
                              page_size=100, cursor=None, correlation_id):
        """Read only independently reviewed findings from one exact active project."""
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValueError("Exact D03 project ID is required")
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Research read purpose is required")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 100:
            raise ValueError("page_size must be an integer between 1 and 100")
        filters = {
            "project_id": project_id,
            "status": ResearchFindingStatus.REVIEWED.value,
        }
        fingerprint = self._read_fingerprint(
            "finding", scope, filters=filters, page_size=page_size,
        )
        try:
            self._authorize(trusted, "research.read", scope)
        except PermissionError:
            with self.transaction_context():
                self._audit_read(
                    trusted, scope=scope, record_type="finding_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.DENIED.value,
                    purpose=purpose, correlation_id=correlation_id,
                )
            return ResearchReadPage(
                ResearchReadOutcome.DENIED, scope, fingerprint,
                None, None, False, None, (),
            )
        with self.transaction_context():
            try:
                project = self.repository.get("project", project_id)
            except ResearchRecordNotFound:
                project = None
            if (
                project is None or project.scope != scope
                or project.status != ResearchStatus.ACTIVE
            ):
                self._audit_read(
                    trusted, scope=scope, record_type="finding_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.NOT_FOUND.value,
                    purpose=purpose, correlation_id=correlation_id,
                )
                return ResearchReadPage(
                    ResearchReadOutcome.NOT_FOUND, scope, fingerprint,
                    None, None, False, None, (),
                )
            records = self.repository.list_for_project(
                "finding", project_id, scope, limit=500,
            )
        return self._read_collection(
            context, record_type="finding", records=records,
            scope=scope, purpose=purpose, correlation_id=correlation_id,
            filters=filters, page_size=page_size, cursor=cursor,
        )

    def list_project_findings(
        self, context, *, project_id, scope, purpose,
        page_size=100, cursor=None, correlation_id,
    ):
        """List only D03-reviewed findings with pinned keyset paging for one active project."""
        trusted = self._trusted(context)
        self._validate_read_scope(scope)
        if not isinstance(project_id, str) or not project_id.strip():
            raise ValueError("project_id is required")
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("Research read purpose is required")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 100:
            raise ValueError("page_size must be an integer between 1 and 100")
        fingerprint = self._read_fingerprint(
            "finding", scope,
            filters={"project_id": project_id, "status": ResearchFindingStatus.REVIEWED.value},
            page_size=page_size,
        )
        try:
            self._authorize(trusted, "research.read", scope)
        except PermissionError:
            with self.transaction_context():
                self._audit_read(
                    trusted, scope=scope, record_type="finding_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.DENIED.value,
                    purpose=purpose, correlation_id=correlation_id,
                )
            return ResearchReadPage(
                ResearchReadOutcome.DENIED, scope, fingerprint,
                None, None, False, None, (),
            )
        with self.transaction_context():
            try:
                project = self.repository.get("project", project_id)
            except ResearchRecordNotFound:
                project = None
            if project is None or project.scope != scope or project.status != ResearchStatus.ACTIVE:
                self._audit_read(
                    trusted, scope=scope, record_type="finding_collection",
                    record_id=fingerprint, status=ResearchReadOutcome.NOT_FOUND.value,
                    purpose=purpose, correlation_id=correlation_id,
                )
                return ResearchReadPage(
                    ResearchReadOutcome.NOT_FOUND, scope, fingerprint,
                    None, None, False, None, (),
                )
            records = self.repository.list_for_project(
                "finding", project_id, scope, limit=500,
            )
        return self._read_collection(
            context, record_type="finding", records=records, scope=scope,
            purpose=purpose, correlation_id=correlation_id,
            filters={"project_id": project_id, "status": ResearchFindingStatus.REVIEWED.value},
            page_size=page_size, cursor=cursor,
        )

    def read_report(self,context,report_id,*,purpose,correlation_id):
        trusted=self._trusted(context); report=self.repository.get("report",report_id)
        self._authorize(trusted,"research.read",report.scope)
        if not isinstance(purpose,str) or not purpose.strip(): raise ValueError("Research read purpose is required")
        if report.status!=ResearchStatus.APPROVED:
            raise ResearchServiceError("Only Owner-approved research reports are available")
        with self.transaction_context():
            self.audit_sink.record_research_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=report.scope,report_id=report_id,
                purpose=purpose,correlation_id=correlation_id)
        return report
