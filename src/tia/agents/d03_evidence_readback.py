"""Trusted TIA adapter for D03's authorized evidence object read-back."""
from __future__ import annotations

from datetime import datetime

from group_operating_systems.research.models import ResearchEvidenceObjectReadReceipt

from .task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    TaskPayloadProvenanceError,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
)


class D03ResearchEvidenceReadBackAdapter:
    """Translate D03's typed byte-read receipt without copying evidence records."""

    def __init__(self, research_application_service) -> None:
        if not callable(getattr(
            research_application_service,
            "read_model_processing_evidence_object",
            None,
        )):
            raise TypeError("D03 ResearchIntelligenceApplicationService read-back port is required")
        self._service = research_application_service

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
        """Ask D03 to re-authorize, read and hash one exact evidence object."""
        if destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION:
            raise TaskPayloadProvenanceError("D03 evidence read-back destination is not permitted")
        try:
            receipt = self._service.read_model_processing_evidence_object(
                context,
                evidence_id=evidence_id,
                evidence_version=evidence_version,
                source_id=source_id,
                source_version=source_version,
                project_id=project_id,
                scope=scope,
                destination_class=destination_class,
                correlation_id=correlation_id,
            )
            if not isinstance(receipt, ResearchEvidenceObjectReadReceipt):
                raise TypeError("D03 returned no typed evidence read-back receipt")
            expected = (
                evidence_id, evidence_version, project_id, source_id,
                source_version, document_ref, content_hash, scope,
            )
            actual = (
                receipt.evidence_id, receipt.evidence_version, receipt.project_id,
                receipt.source_id, receipt.source_record_version,
                receipt.document_ref, receipt.content_hash, receipt.scope,
            )
            if actual != expected:
                raise ValueError("D03 read-back receipt does not match the exact requested evidence identity")
            verified_at = datetime.fromisoformat(
                receipt.verified_at.replace("Z", "+00:00")
            )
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
                verified_at=verified_at,
            )
        except TaskPayloadProvenanceError:
            raise
        except Exception as exc:
            raise TaskPayloadProvenanceError(
                "D03 evidence object read-back could not be proven for the exact request"
            ) from exc
