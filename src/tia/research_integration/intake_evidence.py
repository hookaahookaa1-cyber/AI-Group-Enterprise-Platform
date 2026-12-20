"""Exact-source D03 provenance for capability-led TIA intake signals.

This adapter links already-supplied TIA EvidenceItems to an already-authorized,
complete D03 project evidence page. It does not create or persist a signal,
judge a market hypothesis, verify demand, or promote a signal to D07.
"""
from __future__ import annotations

from dataclasses import dataclass

from group_foundation.models import Scope
from tia.evidence.models import EvidenceItem
from tia.intake.models import TIAIntakeSignal

from .contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchReadOutcome,
    ResearchReadPage,
)


class IntakeEvidenceLinkError(ValueError):
    """Intake source evidence or D03 records violate the provenance contract."""


@dataclass(frozen=True, slots=True)
class IntakeSourceEvidenceLink:
    """One explicitly referenced TIA source EvidenceItem and exact D03 matches."""

    tia_evidence_id: str
    source_url: str
    d03_evidence: tuple[ResearchEvidenceReference, ...]

    @property
    def has_exact_source_evidence(self) -> bool:
        return bool(self.d03_evidence)


@dataclass(frozen=True, slots=True)
class IntakeSignalProvenancePacket:
    """D03 source provenance for one capability-led TIA intake signal."""

    signal_id: str
    project_id: str
    source_links: tuple[IntakeSourceEvidenceLink, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def has_exact_source_evidence(self) -> bool:
        return any(item.has_exact_source_evidence for item in self.source_links)

    @property
    def assembled(self) -> bool:
        """Reference completeness only; not source approval or signal qualification."""
        return not self.gaps


def link_intake_signal_to_d03_evidence(
    signal: TIAIntakeSignal,
    evidence_items: tuple[EvidenceItem, ...],
    evidence_page: ResearchReadPage,
    *,
    project_id: str,
    scope: Scope,
) -> IntakeSignalProvenancePacket:
    """Link signal.source_evidence_ids to D03 by byte-for-byte source URL.

    The caller must obtain evidence_page through the existing authorized D03
    project-evidence read. This function requires a COMPLETE page pinned to an
    exact scope/project, unique D03 IDs, and only TIA EvidenceItems explicitly
    referenced by the signal. Every D03 version sharing an exact URL is kept.

    No URL normalization, hostname/company matching, source-quality judgment,
    demand inference, buyer qualification, or D07 association is performed.
    """
    if not isinstance(signal, TIAIntakeSignal):
        raise IntakeEvidenceLinkError("signal must be a TIAIntakeSignal")
    if not isinstance(project_id, str) or not project_id.strip():
        raise IntakeEvidenceLinkError("project_id is required")
    if not isinstance(scope, Scope):
        raise IntakeEvidenceLinkError("exact Foundation scope is required")
    if signal.scope != scope:
        raise IntakeEvidenceLinkError("intake signal does not match the exact scope")
    if not isinstance(evidence_items, tuple) or any(
        not isinstance(item, EvidenceItem) for item in evidence_items
    ):
        raise IntakeEvidenceLinkError("evidence_items must be a tuple of EvidenceItem values")
    if not isinstance(evidence_page, ResearchReadPage):
        raise IntakeEvidenceLinkError("evidence_page must be a ResearchReadPage")
    if evidence_page.scope != scope:
        raise IntakeEvidenceLinkError("D03 evidence page does not match the exact intake scope")
    if evidence_page.outcome is not ResearchReadOutcome.COMPLETE:
        raise IntakeEvidenceLinkError("D03 evidence page must be COMPLETE before linkage")
    if any(not isinstance(item, ResearchEvidenceReference) for item in evidence_page.items):
        raise IntakeEvidenceLinkError("D03 evidence page contains an unsupported record type")

    signal_evidence_ids = set(signal.source_evidence_ids)
    evidence_by_id: dict[str, EvidenceItem] = {}
    for item in evidence_items:
        if item.evidence_id in evidence_by_id:
            raise IntakeEvidenceLinkError("duplicate TIA EvidenceItem IDs supplied")
        if item.evidence_id not in signal_evidence_ids:
            raise IntakeEvidenceLinkError("TIA EvidenceItem is not explicitly referenced by the signal")
        if item.scope != scope:
            raise IntakeEvidenceLinkError(
                f"TIA EvidenceItem {item.evidence_id} is outside the exact intake scope"
            )
        evidence_by_id[item.evidence_id] = item

    d03_ids: set[str] = set()
    by_source_url: dict[str, list[ResearchEvidenceReference]] = {}
    for item in evidence_page.items:
        if item.evidence_id in d03_ids:
            raise IntakeEvidenceLinkError("D03 evidence IDs must be unique")
        d03_ids.add(item.evidence_id)
        if item.scope != scope or item.project_id != project_id:
            raise IntakeEvidenceLinkError("D03 evidence must match the exact scope and linked project")
        by_source_url.setdefault(item.source_url, []).append(item)

    links: list[IntakeSourceEvidenceLink] = []
    gaps: list[str] = []
    if not signal.source_evidence_ids:
        gaps.append("intake_signal_has_no_source_evidence_references")
    for evidence_id in signal.source_evidence_ids:
        tia_item = evidence_by_id.get(evidence_id)
        if tia_item is None:
            gaps.append(f"tia_intake_source_evidence_missing:{evidence_id}")
            continue
        linked = tuple(sorted(
            by_source_url.get(tia_item.source_url, ()),
            key=lambda item: (item.evidence_id, item.version),
        ))
        if not linked:
            gaps.append(f"exact_d03_source_url_evidence_missing:{evidence_id}")
        links.append(IntakeSourceEvidenceLink(
            tia_evidence_id=evidence_id,
            source_url=tia_item.source_url,
            d03_evidence=linked,
        ))

    warnings = {
        "exact_source_url_link_is_provenance_only",
        "d03_evidence_status_does_not_verify_intake_signal_or_market_hypothesis",
        "source_url_match_does_not_establish_demand_buyer_interest_or_commercial_feasibility",
    }
    all_linked = tuple(item for link in links for item in link.d03_evidence)
    if any(item.status is D03EvidenceStatus.CAPTURED for item in all_linked):
        warnings.add("linked_d03_evidence_includes_captured_unverified_record")
    if any(item.status is D03EvidenceStatus.REJECTED for item in all_linked):
        warnings.add("linked_d03_evidence_includes_rejected_record")

    return IntakeSignalProvenancePacket(
        signal_id=signal.signal_id,
        project_id=project_id,
        source_links=tuple(links),
        gaps=tuple(sorted(gaps)),
        warnings=tuple(sorted(warnings)),
    )
