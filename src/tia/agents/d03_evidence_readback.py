"""Trusted TIA adapter for D03's authorized evidence object read-back."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from group_operating_systems.research.models import ResearchEvidenceObjectReadReceipt

from .task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    TaskPayloadProvenanceError,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
)


@dataclass(frozen=True, slots=True)
class D03EvidenceReadBackRequest:
    """Exact D03-owned evidence identity required for a read-back."""

    evidence_id: str
    evidence_version: int
    project_id: str
    source_id: str
    source_version: int
    document_ref: str
    content_hash: str

    def __post_init__(self) -> None:
        for name in (
            "evidence_id", "project_id", "source_id", "document_ref", "content_hash",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("evidence_version", "source_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive D03 record version")


class D03ResearchEvidenceReadBackAdapter:
    """Translate D03 typed byte-read receipts without copying evidence records."""

    def __init__(self, research_application_service) -> None:
        required = (
            "read_model_processing_evidence_object",
            "read_model_processing_evidence_objects",
        )
        if any(not callable(getattr(research_application_service, name, None)) for name in required):
            raise TypeError("D03 ResearchIntelligenceApplicationService read-back ports are required")
        self._service = research_application_service

    @staticmethod
    def _translate(receipt, request, *, scope, destination_class):
        if not isinstance(receipt, ResearchEvidenceObjectReadReceipt):
            raise TypeError("D03 returned no typed evidence read-back receipt")
        expected = (
            request.evidence_id, request.evidence_version, request.project_id,
            request.source_id, request.source_version, request.document_ref,
            request.content_hash, scope, "model_processing", destination_class,
        )
        actual = (
            receipt.evidence_id, receipt.evidence_version, receipt.project_id,
            receipt.source_id, receipt.source_record_version, receipt.document_ref,
            receipt.content_hash, receipt.scope, receipt.purpose, receipt.destination_class,
        )
        if actual != expected:
            raise ValueError("D03 read-back receipt does not match the exact requested evidence and transfer identity")
        verified_at = datetime.fromisoformat(receipt.verified_at.replace("Z", "+00:00"))
        if verified_at.tzinfo is None or verified_at.utcoffset() is None:
            raise ValueError("D03 read-back timestamp must be timezone-aware")
        return D03EvidenceIntegrityReceipt(
            evidence_id=receipt.evidence_id,
            evidence_version=receipt.evidence_version,
            project_id=receipt.project_id,
            source_id=receipt.source_id,
            source_version=receipt.source_record_version,
            document_ref=receipt.document_ref,
            content_hash=receipt.content_hash,
            size_bytes=receipt.size_bytes,
            scope=receipt.scope,
            storage_verifier_id=receipt.verifier_id,
            verification_ref=receipt.verification_ref,
            policy_verification_ref=receipt.policy_verification_ref,
            transfer_authorization_ref=receipt.transfer_authorization_ref,
            purpose=receipt.purpose,
            destination_class=receipt.destination_class,
            verified_at=verified_at,
        )

    def read_and_verify_evidence_objects(
        self,
        requests: tuple[D03EvidenceReadBackRequest, ...],
        *,
        scope,
        context,
        destination_class: str = UNPAID_EXTERNAL_MODEL_DESTINATION,
        correlation_id: str,
    ) -> tuple[D03EvidenceIntegrityReceipt, ...]:
        """Read a same-source evidence set under one D03 transfer decision."""
        if (
            not isinstance(requests, tuple) or not requests
            or len(requests) > 50
            or any(not isinstance(item, D03EvidenceReadBackRequest) for item in requests)
            or len({item.evidence_id for item in requests}) != len(requests)
            or destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
        ):
            raise TaskPayloadProvenanceError("Exact bounded D03 evidence read-back requests are required")
        first = requests[0]
        if any(
            (item.project_id, item.source_id, item.source_version)
            != (first.project_id, first.source_id, first.source_version)
            for item in requests
        ):
            raise TaskPayloadProvenanceError("One D03 read-back batch must use one exact project and source version")
        try:
            receipts = self._service.read_model_processing_evidence_objects(
                context,
                evidence_ids=tuple(item.evidence_id for item in requests),
                evidence_versions=tuple(item.evidence_version for item in requests),
                source_id=first.source_id,
                source_version=first.source_version,
                project_id=first.project_id,
                scope=scope,
                destination_class=destination_class,
                correlation_id=correlation_id,
            )
            if not isinstance(receipts, tuple) or len(receipts) != len(requests):
                raise ValueError("D03 batch read-back returned an incomplete receipt set")
            translated = tuple(
                self._translate(receipt, request, scope=scope, destination_class=destination_class)
                for receipt, request in zip(receipts, requests)
            )
            policy_refs = {item.policy_verification_ref for item in translated}
            transfer_refs = {item.transfer_authorization_ref for item in translated}
            if len(policy_refs) != 1 or len(transfer_refs) != 1:
                raise ValueError("D03 batch receipts do not share one policy and transfer decision")
            return translated
        except TaskPayloadProvenanceError:
            raise
        except Exception as exc:
            raise TaskPayloadProvenanceError(
                "D03 evidence object batch read-back could not be proven for the exact request"
            ) from exc

    def read_and_verify_evidence_object(
        self,
        evidence_id: str,
        *,
        evidence_version: int,
        project_id: str,
        source_id: str,
        source_version: int,
        document_ref: str,
        content_hash: str,
        scope,
        context,
        destination_class: str = UNPAID_EXTERNAL_MODEL_DESTINATION,
        correlation_id: str,
    ) -> D03EvidenceIntegrityReceipt:
        """Single-object compatibility wrapper over the batch receipt contract."""
        request = D03EvidenceReadBackRequest(
            evidence_id=evidence_id,
            evidence_version=evidence_version,
            project_id=project_id,
            source_id=source_id,
            source_version=source_version,
            document_ref=document_ref,
            content_hash=content_hash,
        )
        return self.read_and_verify_evidence_objects(
            (request,),
            scope=scope,
            context=context,
            destination_class=destination_class,
            correlation_id=correlation_id,
        )[0]
