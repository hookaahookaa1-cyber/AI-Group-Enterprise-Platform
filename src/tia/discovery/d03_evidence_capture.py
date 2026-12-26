"""Map validated fetch metadata into the canonical D03 evidence record.

The returned ResearchEvidence is CAPTURED only. The caller must submit it
through the authorized D03 ResearchIntelligenceApplicationService.capture_evidence
path, which independently verifies provenance and object-storage integrity.
"""
from __future__ import annotations

from datetime import date, datetime

from group_operating_systems.research.service import ResearchIntelligenceApplicationService, ResearchServiceError\nfrom group_foundation.trusted_identity import TrustedRequestContext\nfrom group_operating_systems.research.models import (
    ResearchEvidence, ResearchEvidenceStatus,
)
from tia.discovery.source_fetch_validation import EvidenceCaptureCandidate


class D03EvidenceCaptureMappingError(ValueError):
    """The validated fetch candidate cannot form a complete D03 capture record."""


def _valid_published_at(value: str) -> bool:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed.tzinfo is not None and parsed.utcoffset() is not None
        except ValueError:
            return False


def build_d03_research_evidence_capture_record(
    candidate: EvidenceCaptureCandidate,
    *,
    evidence_id: str,
    publisher: str,
    title: str,
    published_at: str,
    document_ref: str,
    prepared_by: str,
) -> ResearchEvidence:
    """Create a D03 CAPTURED record from exact metadata and a stored-object ref.

    This pure mapper does not assert that document_ref exists or is intact.
    D03's document_storage_verifier must prove that independently at capture.
    """
    if not isinstance(candidate, EvidenceCaptureCandidate):
        raise TypeError("validated EvidenceCaptureCandidate is required")
    if not candidate.d03_capture_required or candidate.evidence_verified or candidate.persisted:
        raise D03EvidenceCaptureMappingError("candidate is not an unpersisted D03 capture candidate")
    for field_name, value in (
        ("evidence_id", evidence_id), ("publisher", publisher),
        ("title", title), ("document_ref", document_ref),
        ("prepared_by", prepared_by),
    ):
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise D03EvidenceCaptureMappingError(f"{field_name} must be non-empty trimmed text")
    if not _valid_published_at(published_at):
        raise D03EvidenceCaptureMappingError("published_at must be an ISO date or timezone-aware timestamp")
    digest = candidate.content_hash.removeprefix("sha256:") if isinstance(candidate.content_hash, str) else ""
    if len(digest) != 64:
        raise D03EvidenceCaptureMappingError("candidate must carry a SHA-256 hexadecimal digest")
    try:
        int(digest, 16)
    except ValueError as exc:
        raise D03EvidenceCaptureMappingError("candidate content hash is not hexadecimal SHA-256") from exc
    if not candidate.policy_verification_ref or not candidate.grant_id:
        raise D03EvidenceCaptureMappingError("D03 policy and grant provenance are required")
    return ResearchEvidence(
        evidence_id=evidence_id,
        project_id=candidate.project_id,
        source_id=candidate.source_id,
        scope=candidate.scope,
        source_url=candidate.source_url,
        publisher=publisher,
        title=title,
        published_at=published_at,
        retrieved_at=candidate.retrieved_at,
        document_ref=document_ref,
        content_hash=digest,
        source_version=str(candidate.source_version),
        extraction_method=candidate.extraction_method,
        prepared_by=prepared_by,
        status=ResearchEvidenceStatus.CAPTURED,
    )


def capture_d03_research_evidence_candidate(
    service: ResearchIntelligenceApplicationService,
    context: TrustedRequestContext,
    candidate: EvidenceCaptureCandidate,
    *,
    evidence_id: str,
    publisher: str,
    title: str,
    published_at: str,
    document_ref: str,
    prepared_by: str,
    correlation_id: str,
) -> ResearchEvidence:
    """Submit one mapped CAPTURED record through D03's authorized service.

    The document must already exist in Foundation's approved evidence store.
    This adapter performs no upload or direct repository write. D03 independently
    enforces permissions, project/source lifecycle, capture provenance, storage
    byte integrity, transaction ownership and audit before returning a record.
    """
    if not isinstance(service, ResearchIntelligenceApplicationService):
        raise TypeError("canonical D03 ResearchIntelligenceApplicationService is required")
    if not isinstance(context, TrustedRequestContext):
        raise TypeError("authenticated TrustedRequestContext is required")
    if not isinstance(correlation_id, str) or not correlation_id.strip():
        raise D03EvidenceCaptureMappingError("correlation_id is required")
    record = build_d03_research_evidence_capture_record(
        candidate,
        evidence_id=evidence_id,
        publisher=publisher,
        title=title,
        published_at=published_at,
        document_ref=document_ref,
        prepared_by=prepared_by,
    )
    return service.capture_evidence(context, record, correlation_id=correlation_id)
