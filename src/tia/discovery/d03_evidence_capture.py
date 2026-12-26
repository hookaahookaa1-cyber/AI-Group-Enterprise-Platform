"""Map validated fetch metadata into the canonical D03 evidence record.

Records remain CAPTURED until D03 independently verifies them. The adapter
never writes repositories or storage directly; it delegates capture to D03.
"""
from __future__ import annotations

from datetime import date, datetime

from group_operating_systems.research.models import (
    ResearchEvidence,
    ResearchEvidenceStatus,
)
from group_operating_systems.research.retrieval_policy import (
    RetrievalAuthorizationDisposition,
    SourceRetrievalAuthorizationGrant,
    evaluate_source_retrieval_authorization,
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
    """Build a D03 CAPTURED record; storage and provenance are rechecked by D03."""
    if not isinstance(candidate, EvidenceCaptureCandidate):
        raise TypeError("validated EvidenceCaptureCandidate is required")
    if not candidate.d03_capture_required or candidate.evidence_verified or candidate.persisted:
        raise D03EvidenceCaptureMappingError("candidate is not an unpersisted D03 capture candidate")
    for field_name, value in (
        ("evidence_id", evidence_id),
        ("publisher", publisher),
        ("title", title),
        ("document_ref", document_ref),
        ("prepared_by", prepared_by),
    ):
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise D03EvidenceCaptureMappingError(f"{field_name} must be non-empty trimmed text")
    if not _valid_published_at(published_at):
        raise D03EvidenceCaptureMappingError(
            "published_at must be an ISO date or timezone-aware timestamp"
        )
    digest = candidate.content_hash.removeprefix("sha256:") if isinstance(candidate.content_hash, str) else ""
    if len(digest) != 64:
        raise D03EvidenceCaptureMappingError("candidate must carry a SHA-256 hexadecimal digest")
    try:
        int(digest, 16)
    except ValueError as exc:
        raise D03EvidenceCaptureMappingError(
            "candidate content hash is not hexadecimal SHA-256"
        ) from exc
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
    service,
    context,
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
    """Read the authoritative grant and delegate the record to D03 capture.

    D03 re-reads the grant under the trusted caller context, then this adapter
    checks its live source/version/scope/purpose/URL/policy/expiry/revocation
    binding before delegating to D03's permissioned capture application service.
    The Foundation evidence object must already exist; no upload or direct write
    is performed here.
    """
    if not callable(getattr(service, "capture_evidence", None)):
        raise TypeError("canonical D03 capture_evidence service port is required")
    if not callable(getattr(service, "read_source_retrieval_grant", None)):
        raise TypeError("canonical D03 read_source_retrieval_grant service port is required")
    if not callable(getattr(service, "clock", None)):
        raise TypeError("canonical D03 service clock is required for point-of-use authorization")
    if not isinstance(correlation_id, str) or not correlation_id.strip():
        raise D03EvidenceCaptureMappingError("correlation_id is required")
    if not isinstance(candidate, EvidenceCaptureCandidate):
        raise TypeError("validated EvidenceCaptureCandidate is required")
    grant = service.read_source_retrieval_grant(
        context,
        candidate.grant_id,
        source_id=candidate.source_id,
        source_version=candidate.source_version,
        scope=candidate.scope,
        purpose=candidate.purpose,
        correlation_id=correlation_id,
    )
    if not isinstance(grant, SourceRetrievalAuthorizationGrant):
        raise D03EvidenceCaptureMappingError("D03 did not return the exact authoritative retrieval grant")
    if grant.policy_verification_ref != candidate.policy_verification_ref:
        raise D03EvidenceCaptureMappingError(
            "current D03 policy receipt differs from the acquisition candidate"
        )
    disposition = evaluate_source_retrieval_authorization(
        grant,
        source_id=candidate.source_id,
        source_version=candidate.source_version,
        scope=candidate.scope,
        purpose=candidate.purpose,
        request_url=candidate.source_url,
        now=service.clock(),
    )
    if disposition is not RetrievalAuthorizationDisposition.AUTHORIZED:
        raise D03EvidenceCaptureMappingError(
            f"D03 retrieval grant is not currently authorized: {disposition.value}"
        )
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
