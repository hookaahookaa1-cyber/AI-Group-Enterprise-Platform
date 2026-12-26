"""Map validated fetch metadata into the canonical D03 evidence record.

The returned ResearchEvidence is CAPTURED only. The caller must submit it
through the authorized D03 ResearchIntelligenceApplicationService.capture_evidence
path, which independently verifies provenance and object-storage integrity.
"""
from __future__ import annotations

from datetime import date, datetime

from group_operating_systems.research.models import (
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
    if not candidate.content_hash or len(candidate.content_hash) != 64:
        raise D03EvidenceCaptureMappingError("candidate must carry a SHA-256 hexadecimal digest")
    try:
        int(candidate.content_hash, 16)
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
        content_hash=candidate.content_hash,
        source_version=str(candidate.source_version),
        extraction_method=candidate.extraction_method,
        prepared_by=prepared_by,
        status=ResearchEvidenceStatus.CAPTURED,
    )
