"""Exact-source linkage between request-scoped discovery leads and D03 evidence.

This is a read-only projection. A URL match establishes provenance linkage only;
it does not verify the company, product supply, capability, or any claim.
"""
from __future__ import annotations

from dataclasses import dataclass

from tia.discovery.models import DiscoveryCandidate
from group_foundation.models import Scope

from .contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchReadOutcome,
    ResearchReadPage,
)


class DiscoveryEvidenceLinkError(ValueError):
    """Discovery candidates or D03 evidence do not satisfy the linkage contract."""


@dataclass(frozen=True, slots=True)
class DiscoveryEvidenceLink:
    """One exact URL provenance link; never a verification or qualification result."""

    request_id: str
    candidate_id: str
    project_id: str
    evidence: tuple[ResearchEvidenceReference, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def has_exact_source_evidence(self) -> bool:
        return bool(self.evidence)


def link_discovery_candidates_to_d03_evidence(
    candidates: tuple[DiscoveryCandidate, ...],
    evidence_page: ResearchReadPage,
    *,
    request_id: str,
    project_id: str,
    scope: Scope,
) -> tuple[DiscoveryEvidenceLink, ...]:
    """Link leads only to complete, exact-scope D03 evidence with identical source URLs.

    The caller must obtain `evidence_page` through TIA's authorized D03 project
    evidence read, which enforces the immutable request/project-version link.
    This pure function independently checks request, scope, project, page
    completeness, record types, uniqueness, and exact URL equality.

    No URL canonicalization, hostname matching, fuzzy matching, or company-name
    matching is performed. A linked D03 evidence status is preserved verbatim;
    even VERIFIED means only D03's evidence-record status, not supplier or claim
    verification in TIA.
    """
    if not isinstance(request_id, str) or not request_id.strip():
        raise DiscoveryEvidenceLinkError("request_id is required")
    if not isinstance(project_id, str) or not project_id.strip():
        raise DiscoveryEvidenceLinkError("project_id is required")
    if not isinstance(scope, Scope):
        raise DiscoveryEvidenceLinkError("exact Foundation scope is required")
    if not isinstance(candidates, tuple) or any(
        not isinstance(item, DiscoveryCandidate) for item in candidates
    ):
        raise DiscoveryEvidenceLinkError("candidates must be a tuple of DiscoveryCandidate values")
    if not isinstance(evidence_page, ResearchReadPage):
        raise DiscoveryEvidenceLinkError("evidence_page must be a ResearchReadPage")
    if evidence_page.scope != scope:
        raise DiscoveryEvidenceLinkError("D03 evidence page does not match the exact request scope")
    if evidence_page.outcome is not ResearchReadOutcome.COMPLETE:
        raise DiscoveryEvidenceLinkError("D03 evidence page must be COMPLETE before linkage")
    if any(not isinstance(item, ResearchEvidenceReference) for item in evidence_page.items):
        raise DiscoveryEvidenceLinkError("D03 evidence page contains an unsupported record type")

    candidate_ids: set[str] = set()
    for candidate in candidates:
        if candidate.candidate_id in candidate_ids:
            raise DiscoveryEvidenceLinkError("discovery candidate IDs must be unique")
        candidate_ids.add(candidate.candidate_id)
        if candidate.request_id != request_id or candidate.scope != scope:
            raise DiscoveryEvidenceLinkError(
                "every discovery candidate must match the exact request ID and scope"
            )

    evidence_ids: set[str] = set()
    by_source_url: dict[str, list[ResearchEvidenceReference]] = {}
    for item in evidence_page.items:
        if item.evidence_id in evidence_ids:
            raise DiscoveryEvidenceLinkError("D03 evidence IDs must be unique")
        evidence_ids.add(item.evidence_id)
        if item.scope != scope or item.project_id != project_id:
            raise DiscoveryEvidenceLinkError(
                "D03 evidence must match the exact scope and linked project"
            )
        by_source_url.setdefault(item.source_url, []).append(item)

    result: list[DiscoveryEvidenceLink] = []
    for candidate in candidates:
        linked = tuple(sorted(
            by_source_url.get(candidate.source_url, ()),
            key=lambda item: (item.evidence_id, item.version),
        ))
        warnings = ["exact_source_url_link_is_provenance_only"]
        if linked:
            warnings.append("d03_evidence_status_is_not_tia_claim_or_supplier_verification")
            if any(item.status is D03EvidenceStatus.REJECTED for item in linked):
                warnings.append("linked_d03_evidence_includes_rejected_record")
            if any(item.status is D03EvidenceStatus.CAPTURED for item in linked):
                warnings.append("linked_d03_evidence_includes_captured_unverified_record")
        result.append(DiscoveryEvidenceLink(
            request_id=request_id,
            candidate_id=candidate.candidate_id,
            project_id=project_id,
            evidence=linked,
            gaps=() if linked else ("exact_d03_source_url_evidence_missing",),
            warnings=tuple(sorted(set(warnings))),
        ))
    return tuple(sorted(result, key=lambda item: item.candidate_id))
