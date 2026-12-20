"""Exact-source provenance linkage for WP-2 capability assertions and D03 evidence.

A source-URL match links provenance only. It does not establish that the source
supports the capability claim, that the counterparty is verified, or that the
capability is current, available, licensed, or qualified.
"""
from __future__ import annotations

from dataclasses import dataclass

from group_foundation.models import Scope
from tia.capabilities.models import CounterpartyCapabilityAssertion
from tia.evidence.models import EvidenceItem

from .contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchReadOutcome,
    ResearchReadPage,
)


class CapabilityEvidenceLinkError(ValueError):
    """Capability evidence or D03 source records violate the linkage contract."""


@dataclass(frozen=True, slots=True)
class CapabilityEvidenceSourceLink:
    """One TIA EvidenceItem linked to all exact-URL D03 evidence versions."""

    tia_evidence_id: str
    source_url: str
    d03_evidence: tuple[ResearchEvidenceReference, ...]

    @property
    def has_exact_source_evidence(self) -> bool:
        return bool(self.d03_evidence)


@dataclass(frozen=True, slots=True)
class CapabilityEvidenceProvenanceLink:
    """D03 source provenance for one exact WP-2 capability assertion."""

    assertion_id: str
    counterparty_id: str
    claim_key: str
    project_id: str
    source_links: tuple[CapabilityEvidenceSourceLink, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def has_exact_source_evidence(self) -> bool:
        return any(item.has_exact_source_evidence for item in self.source_links)


def link_capability_assertion_to_d03_evidence(
    assertion: CounterpartyCapabilityAssertion,
    evidence_items: tuple[EvidenceItem, ...],
    evidence_page: ResearchReadPage,
    *,
    project_id: str,
    scope: Scope,
) -> CapabilityEvidenceProvenanceLink:
    """Link exact capability EvidenceItems to a complete, exact-scope D03 page.

    The caller must obtain evidence_page through the existing authorized D03
    project evidence read. This function verifies the supplied assertion,
    EvidenceItem subject/claim/scope, page completeness, project/scope, unique
    D03 evidence IDs, and byte-for-byte source URL equality.

    No URL normalization, hostname matching, claim-support judgment, company-name
    matching, or supplier qualification is performed. Multiple D03 versions for
    one exact source URL are preserved; no latest-version inference is made.
    """
    if not isinstance(assertion, CounterpartyCapabilityAssertion):
        raise CapabilityEvidenceLinkError("assertion must be a CounterpartyCapabilityAssertion")
    if not isinstance(project_id, str) or not project_id.strip():
        raise CapabilityEvidenceLinkError("project_id is required")
    if not isinstance(scope, Scope):
        raise CapabilityEvidenceLinkError("exact Foundation scope is required")
    if assertion.scope != scope:
        raise CapabilityEvidenceLinkError("capability assertion does not match the exact scope")
    if not isinstance(evidence_items, tuple) or any(
        not isinstance(item, EvidenceItem) for item in evidence_items
    ):
        raise CapabilityEvidenceLinkError("evidence_items must be a tuple of EvidenceItem values")
    if not isinstance(evidence_page, ResearchReadPage):
        raise CapabilityEvidenceLinkError("evidence_page must be a ResearchReadPage")
    if evidence_page.scope != scope:
        raise CapabilityEvidenceLinkError("D03 evidence page does not match the exact capability scope")
    if evidence_page.outcome is not ResearchReadOutcome.COMPLETE:
        raise CapabilityEvidenceLinkError("D03 evidence page must be COMPLETE before linkage")
    if any(not isinstance(item, ResearchEvidenceReference) for item in evidence_page.items):
        raise CapabilityEvidenceLinkError("D03 evidence page contains an unsupported record type")

    evidence_by_id: dict[str, EvidenceItem] = {}
    for item in evidence_items:
        if item.evidence_id in evidence_by_id:
            raise CapabilityEvidenceLinkError("duplicate TIA EvidenceItem IDs supplied")
        if item.evidence_id not in assertion.evidence_ids:
            raise CapabilityEvidenceLinkError("supplied TIA EvidenceItem is not referenced by the capability assertion")
        if (
            item.scope != scope
            or item.subject_type != "counterparty"
            or item.subject_id != assertion.counterparty_id
            or item.claim_key != assertion.claim_key
        ):
            raise CapabilityEvidenceLinkError(
                f"TIA EvidenceItem {item.evidence_id} does not match the exact capability claim"
            )
        evidence_by_id[item.evidence_id] = item

    d03_ids: set[str] = set()
    by_source_url: dict[str, list[ResearchEvidenceReference]] = {}
    for item in evidence_page.items:
        if item.evidence_id in d03_ids:
            raise CapabilityEvidenceLinkError("D03 evidence IDs must be unique")
        d03_ids.add(item.evidence_id)
        if item.scope != scope or item.project_id != project_id:
            raise CapabilityEvidenceLinkError("D03 evidence must match the exact scope and linked project")
        by_source_url.setdefault(item.source_url, []).append(item)

    links: list[CapabilityEvidenceSourceLink] = []
    gaps: list[str] = []
    for evidence_id in assertion.evidence_ids:
        tia_item = evidence_by_id.get(evidence_id)
        if tia_item is None:
            gaps.append(f"tia_capability_evidence_missing:{evidence_id}")
            continue
        linked = tuple(sorted(
            by_source_url.get(tia_item.source_url, ()),
            key=lambda item: (item.evidence_id, item.version),
        ))
        if not linked:
            gaps.append(f"exact_d03_source_url_evidence_missing:{evidence_id}")
        links.append(CapabilityEvidenceSourceLink(
            tia_evidence_id=evidence_id,
            source_url=tia_item.source_url,
            d03_evidence=linked,
        ))

    warnings = [
        "exact_source_url_link_is_provenance_only",
        "d03_evidence_status_is_not_tia_claim_or_supplier_verification",
        "source_url_match_does_not_establish_claim_support_or_current_capability",
    ]
    all_linked = tuple(item for link in links for item in link.d03_evidence)
    if any(item.status is D03EvidenceStatus.REJECTED for item in all_linked):
        warnings.append("linked_d03_evidence_includes_rejected_record")
    if any(item.status is D03EvidenceStatus.CAPTURED for item in all_linked):
        warnings.append("linked_d03_evidence_includes_captured_unverified_record")

    return CapabilityEvidenceProvenanceLink(
        assertion_id=assertion.assertion_id,
        counterparty_id=assertion.counterparty_id,
        claim_key=assertion.claim_key,
        project_id=project_id,
        source_links=tuple(links),
        gaps=tuple(sorted(gaps)),
        warnings=tuple(sorted(set(warnings))),
    )
