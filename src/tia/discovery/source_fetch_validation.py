"""Validate bounded fetch observations before D03 evidence capture.

This module consumes a fetch result but does not fetch, persist, extract, or
transfer content. It returns metadata only; D03 remains the evidence writer.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import re
from urllib.parse import urlsplit

from group_foundation.models import Scope

from tia.discovery.source_evidence_acquisition import (
    EvidenceAcquisitionDisposition, SourceEvidenceAcquisitionPlan,
)


class SourceFetchValidationError(ValueError):
    """A fetch observation cannot be accepted as an evidence-capture candidate."""


@dataclass(frozen=True, slots=True)
class SourceFetchObservation:
    requested_url: str
    final_url: str
    redirect_urls: tuple[str, ...]
    http_status: int
    content_type: str
    declared_content_length: int | None
    body: bytes
    retrieved_at: str
    extraction_method: str


@dataclass(frozen=True, slots=True)
class EvidenceCaptureCandidate:
    plan_id: str
    lead_id: str
    request_id: str
    project_id: str
    project_version: int
    source_id: str
    source_version: int
    scope: Scope
    grant_id: str
    policy_verification_ref: str
    purpose: str
    source_url: str
    retrieved_at: str
    content_type: str
    content_length: int
    content_hash: str
    extraction_method: str
    redirect_count: int
    d03_capture_required: bool = True
    evidence_verified: bool = False
    raw_content_returned: bool = False
    persisted: bool = False
    model_transfer_authorized: bool = False


def _parse_time(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise SourceFetchValidationError("retrieved_at must be an offset-aware timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SourceFetchValidationError("retrieved_at must be an offset-aware timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise SourceFetchValidationError("retrieved_at must include a timezone")
    return parsed


def _canonical_host(parsed) -> str:
    if not parsed.hostname:
        raise ValueError("hostname missing")
    return parsed.hostname.encode("idna").decode("ascii").lower()


def _same_allowed_path(url: str, requested_url: str) -> bool:
    try:
        candidate = urlsplit(url)
        requested = urlsplit(requested_url)
        if (
            candidate.scheme != "https" or candidate.username is not None
            or candidate.password is not None or candidate.port not in (None, 443)
            or candidate.query or candidate.fragment
            or _canonical_host(candidate) != _canonical_host(requested)
            or requested.scheme != "https"
        ):
            return False
        # Keep redirects on or below the exact requested resource path.
        # This is intentionally stricter than the broader D03 grant path.
        prefix = requested.path.rstrip("/") or "/"
        path = candidate.path
        if "%" in path or "\\" in path or any(part in {".", ".."} for part in path.split("/")):
            return False
        return path == prefix or path.startswith(prefix + "/")
    except (AttributeError, UnicodeError, ValueError):
        return False


def validate_source_fetch_observation(
    plan: SourceEvidenceAcquisitionPlan,
    observation: SourceFetchObservation,
) -> EvidenceCaptureCandidate:
    """Turn one bounded HTTP observation into metadata for D03 capture.

    No bytes are returned, stored or marked verified. D03 must independently
    authorize/capture the object and its storage integrity before evidence exists.
    """
    if not isinstance(plan, SourceEvidenceAcquisitionPlan):
        raise TypeError("exact source acquisition plan is required")
    if not isinstance(observation, SourceFetchObservation):
        raise TypeError("typed source fetch observation is required")
    if plan.disposition is not EvidenceAcquisitionDisposition.READY_FOR_SEPARATELY_AUTHORIZED_FETCH:
        raise SourceFetchValidationError("acquisition plan is not ready")
    if plan.network_fetch_performed or plan.evidence_persisted:
        raise SourceFetchValidationError("plan must remain an unexecuted acquisition plan")
    if observation.requested_url != plan.target_url:
        raise SourceFetchValidationError("fetch requested URL does not match the exact plan target")
    if not isinstance(observation.redirect_urls, tuple) or any(
        not isinstance(url, str) for url in observation.redirect_urls
    ):
        raise SourceFetchValidationError("redirect_urls must be an immutable tuple of URLs")
    chain = (observation.requested_url, *observation.redirect_urls, observation.final_url)
    if len(observation.redirect_urls) > 3:
        raise SourceFetchValidationError("redirect chain exceeds the maximum of 3 redirects")
    if any(not _same_allowed_path(url, plan.target_url) for url in chain):
        raise SourceFetchValidationError("redirect chain escaped the requested HTTPS origin or path")
    if isinstance(observation.http_status, bool) or observation.http_status != 200:
        raise SourceFetchValidationError("only a complete HTTP 200 response can become a capture candidate")
    if not isinstance(observation.body, bytes) or not observation.body:
        raise SourceFetchValidationError("response body must be non-empty bytes")
    if len(observation.body) > plan.max_response_bytes:
        raise SourceFetchValidationError("response body exceeds the acquisition plan byte limit")
    if observation.declared_content_length is not None:
        if (
            isinstance(observation.declared_content_length, bool)
            or not isinstance(observation.declared_content_length, int)
            or observation.declared_content_length != len(observation.body)
        ):
            raise SourceFetchValidationError("declared content length does not match received bytes")
    if not isinstance(observation.content_type, str) or not re.fullmatch(
        r"(?:text/html|application/xhtml\+xml)(?:\s*;\s*charset=[A-Za-z0-9._-]+)?",
        observation.content_type.strip().lower(),
    ):
        raise SourceFetchValidationError("content type is not in the bounded evidence capture allowlist")
    if not isinstance(observation.extraction_method, str) or not observation.extraction_method.strip():
        raise SourceFetchValidationError("extraction_method is required")
    retrieved = _parse_time(observation.retrieved_at)
    return EvidenceCaptureCandidate(
        plan_id=plan.plan_id,
        lead_id=plan.lead_id,
        request_id=plan.request_id,
        project_id=plan.project_id,
        project_version=plan.project_version,
        source_id=plan.source_id,
        source_version=plan.source_version,
        scope=plan.scope,
        grant_id=plan.grant_id,
        policy_verification_ref=plan.policy_verification_ref,
        purpose=plan.purpose,
        source_url=observation.final_url,
        retrieved_at=retrieved.isoformat(),
        content_type=observation.content_type.split(";", 1)[0].strip().lower(),
        content_length=len(observation.body),
        content_hash="sha256:" + hashlib.sha256(observation.body).hexdigest(),
        extraction_method=observation.extraction_method,
        redirect_count=len(observation.redirect_urls),
    )
