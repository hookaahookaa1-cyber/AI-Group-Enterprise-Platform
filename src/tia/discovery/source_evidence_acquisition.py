"""D03-authorized source-evidence acquisition planning for TIA.

This module creates a bounded, auditable fetch plan only. It never performs
network I/O, reads source bytes, writes evidence, or authorizes model transfer.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import urlsplit

from group_foundation.models import Scope

from group_operating_systems.research.models import (
    ResearchProject, ResearchSource, ResearchStatus,
)
from group_operating_systems.research.retrieval_policy import (
    RetrievalAuthorizationDisposition, SourceRetrievalAuthorizationGrant,
    evaluate_source_retrieval_authorization,
)
from tia.discovery.search_results import CountryDeskSearchLead


class EvidenceAcquisitionDisposition(StrEnum):
    READY_FOR_SEPARATELY_AUTHORIZED_FETCH = "ready_for_separately_authorized_fetch"
    DENIED = "denied"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class SourceEvidenceAcquisitionPlan:
    plan_id: str
    lead_id: str
    request_id: str
    request_version: int
    plan_digest: str
    project_id: str
    project_version: int
    source_id: str
    source_version: int
    grant_id: str
    policy_verification_ref: str
    scope: Scope
    target_url: str
    purpose: str
    max_response_bytes: int
    disposition: EvidenceAcquisitionDisposition
    reason_code: str
    network_fetch_performed: bool = False
    evidence_persisted: bool = False
    model_transfer_authorized: bool = False
    content_retention_authorized: bool = False


class SourceEvidenceAcquisitionError(ValueError):
    """Malformed input to the pure D03-bound acquisition planner."""


def _valid_https_url(value: str) -> bool:
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > 2048:
        return False
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "https" and bool(parsed.hostname)
            and parsed.username is None and parsed.password is None
            and parsed.port in (None, 443)
            and not parsed.query and not parsed.fragment
            and not any(ord(char) < 32 or ord(char) == 127 for char in value)
        )
    except ValueError:
        return False


def _grant_is_within_source_locator(source: ResearchSource, grant: SourceRetrievalAuthorizationGrant) -> bool:
    """Repeat D03's source-locator containment check at the TIA boundary."""
    try:
        locator = urlsplit(source.source_locator)
        origin = urlsplit(grant.origin)
        locator_host = locator.hostname.encode("idna").decode("ascii").lower()
        grant_host = origin.hostname.encode("idna").decode("ascii").lower()
        locator_origin = (locator.scheme, locator_host, locator.port or 443)
        grant_origin = (origin.scheme, grant_host, origin.port or 443)
    except (AttributeError, UnicodeError, ValueError):
        return False
    if (
        locator.scheme != "https" or locator.username is not None
        or locator.password is not None or locator.query or locator.fragment
        or locator_origin != grant_origin
    ):
        return False
    source_prefix = locator.path.rstrip("/") or "/"
    grant_prefix = grant.path_prefix.rstrip("/") or "/"
    return source_prefix == "/" or (
        grant_prefix == source_prefix or grant_prefix.startswith(source_prefix + "/")
    )

def build_source_evidence_acquisition_plan(
    *,
    lead: CountryDeskSearchLead,
    project: ResearchProject,
    source: ResearchSource,
    grant: SourceRetrievalAuthorizationGrant,
    purpose: str,
    now: str,
    max_response_bytes: int = 2_000_000,
) -> SourceEvidenceAcquisitionPlan:
    """Bind one lead URL to an exact approved D03 source, project and live grant.

    A READY result means only that the supplied D03 records pass this pure
    point-of-use contract. It is not a fetch instruction or byte-read receipt.
    """
    if not isinstance(lead, CountryDeskSearchLead):
        raise TypeError("exact TIA CountryDeskSearchLead is required")
    if not isinstance(project, ResearchProject):
        raise TypeError("exact D03 ResearchProject is required")
    if not isinstance(source, ResearchSource):
        raise TypeError("exact D03 ResearchSource is required")
    if not isinstance(grant, SourceRetrievalAuthorizationGrant):
        raise TypeError("exact D03 SourceRetrievalAuthorizationGrant is required")
    if not isinstance(purpose, str) or not purpose.strip() or purpose != purpose.strip():
        raise SourceEvidenceAcquisitionError("A non-empty exact retrieval purpose is required")
    if isinstance(max_response_bytes, bool) or not isinstance(max_response_bytes, int) or not 1024 <= max_response_bytes <= 2_000_000:
        raise SourceEvidenceAcquisitionError("max_response_bytes must be between 1 KiB and 2,000,000 bytes")
    if lead.evidence_status != "LEAD_ONLY":
        raise SourceEvidenceAcquisitionError("Only an explicitly LEAD_ONLY search result can enter acquisition planning")
    if not _valid_https_url(lead.url):
        raise SourceEvidenceAcquisitionError("Lead URL must be an absolute HTTPS URL without query or fragment")
    if not all((lead.lead_id, lead.request_id, lead.plan_digest, lead.provider_id, lead.provider_version)):
        raise SourceEvidenceAcquisitionError("Lead provenance is incomplete")
    if project.status is not ResearchStatus.ACTIVE:
        raise SourceEvidenceAcquisitionError("D03 research project must be ACTIVE")
    if source.status is not ResearchStatus.APPROVED:
        raise SourceEvidenceAcquisitionError("D03 source must be APPROVED")
    if source.retrieval_mode != "automated_http_v1":
        raise SourceEvidenceAcquisitionError("D03 source is not approved for automated_http_v1 retrieval")
    if source.source_id not in project.source_ids:
        raise SourceEvidenceAcquisitionError("Exact source is not in the active D03 project allowlist")
    if source.scope != project.scope or grant.scope != project.scope:
        raise SourceEvidenceAcquisitionError("Source, project and grant must share the exact Foundation scope")
    if grant.source_id != source.source_id or grant.source_version != source.version:
        raise SourceEvidenceAcquisitionError("Grant must bind the exact approved source ID and version")
    if not _grant_is_within_source_locator(source, grant):
        raise SourceEvidenceAcquisitionError("Grant origin and path must remain within the approved D03 source locator")
    if (
        grant.permitted_use != source.permitted_use
        or grant.terms_ref != source.terms_ref
        or grant.license_ref != source.license_ref
        or grant.access_policy_ref != source.access_policy_ref
        or grant.robots_policy_ref != source.robots_policy_ref
    ):
        raise SourceEvidenceAcquisitionError("Grant policy references must exactly match the approved source version")

    disposition = evaluate_source_retrieval_authorization(
        grant,
        source_id=source.source_id,
        source_version=source.version,
        scope=project.scope,
        purpose=purpose,
        request_url=lead.url,
        now=now,
    )
    if disposition is not RetrievalAuthorizationDisposition.AUTHORIZED:
        raise SourceEvidenceAcquisitionError(
            f"D03 point-of-use retrieval authorization is not affirmative: {disposition.value}"
        )
    # Stable plan identity is derived from immutable upstream IDs and exact target.
    import hashlib
    import json
    identity = {
        "lead_id": lead.lead_id,
        "request_id": lead.request_id,
        "request_version": lead.request_version,
        "plan_digest": lead.plan_digest,
        "project_id": project.project_id,
        "project_version": project.version,
        "source_id": source.source_id,
        "source_version": source.version,
        "grant_id": grant.grant_id,
        "policy_verification_ref": grant.policy_verification_ref,
        "target_url": lead.url,
        "purpose": purpose,
        "max_response_bytes": max_response_bytes,
    }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return SourceEvidenceAcquisitionPlan(
        plan_id=f"tia-source-acquisition-v1:sha256:{digest}",
        lead_id=lead.lead_id,
        request_id=lead.request_id,
        request_version=lead.request_version,
        plan_digest=lead.plan_digest,
        project_id=project.project_id,
        project_version=project.version,
        source_id=source.source_id,
        source_version=source.version,
        grant_id=grant.grant_id,
        policy_verification_ref=grant.policy_verification_ref or "",
        scope=project.scope,
        target_url=lead.url,
        purpose=purpose,
        max_response_bytes=max_response_bytes,
        disposition=EvidenceAcquisitionDisposition.READY_FOR_SEPARATELY_AUTHORIZED_FETCH,
        reason_code="EXACT_SOURCE_PROJECT_GRANT_AND_TARGET_BOUND",
    )
