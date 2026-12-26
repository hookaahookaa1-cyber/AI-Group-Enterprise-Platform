"""TIA adapter for evidence-backed trade claims through canonical D03 findings.

This module prepares a D03 draft only. D03 remains authoritative for evidence
verification, claim support, persistence, audit, and independent review.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.research.models import ResearchFinding
from tia.discovery.source_fetch_validation import EvidenceCaptureCandidate


class D03ClaimFindingError(ValueError):
    """A TIA claim cannot be represented as a bounded D03 finding."""


@dataclass(frozen=True, slots=True)
class TradeClaimDraft:
    claim: str
    claim_type: str
    evidence_refs: tuple[str, ...]
    confidence: Decimal
    confidence_rationale: str
    limitations: str
    prepared_by: str
    created_at: str

    def __post_init__(self) -> None:
        for name in ("claim", "claim_type", "confidence_rationale",
                     "limitations", "prepared_by", "created_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or value != value.strip():
                raise D03ClaimFindingError(f"{name} must be non-empty trimmed text")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise D03ClaimFindingError("At least one exact D03 evidence reference is required")
        if any(not isinstance(ref, str) or not ref.strip() or ref != ref.strip()
               for ref in self.evidence_refs):
            raise D03ClaimFindingError("Evidence references must be non-empty exact identifiers")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise D03ClaimFindingError("Evidence references must be unique")
        if not isinstance(self.confidence, Decimal) or not self.confidence.is_finite():
            raise D03ClaimFindingError("Confidence must be a finite Decimal")
        if not Decimal("0") <= self.confidence <= Decimal("1"):
            raise D03ClaimFindingError("Confidence must be between 0 and 1")


def build_d03_trade_claim_finding(
    draft: TradeClaimDraft,
    *,
    finding_id: str,
    project_id: str,
    scope: Scope,
) -> ResearchFinding:
    """Map a trade claim to a D03 Draft finding without asserting its validity."""
    if not isinstance(draft, TradeClaimDraft):
        raise TypeError("typed TradeClaimDraft is required")
    if not isinstance(scope, Scope):
        raise D03ClaimFindingError("Exact Foundation scope is required")
    for name, value in (("finding_id", finding_id), ("project_id", project_id)):
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise D03ClaimFindingError(f"{name} must be non-empty trimmed text")
    return ResearchFinding(
        finding_id=finding_id,
        project_id=project_id,
        scope=scope,
        claim=draft.claim,
        claim_type=draft.claim_type,
        evidence_refs=draft.evidence_refs,
        confidence=draft.confidence,
        confidence_rationale=draft.confidence_rationale,
        limitations=draft.limitations,
        prepared_by=draft.prepared_by,
        created_at=draft.created_at,
    )


def create_d03_trade_claim_finding(
    service,
    context,
    draft: TradeClaimDraft,
    *,
    finding_id: str,
    project_id: str,
    scope: Scope,
    correlation_id: str,
) -> ResearchFinding:
    """Delegate draft creation to D03's permissioned application service."""
    if not callable(getattr(service, "create_finding", None)):
        raise TypeError("canonical D03 create_finding service port is required")
    if not isinstance(correlation_id, str) or not correlation_id.strip():
        raise D03ClaimFindingError("correlation_id is required")
    record = build_d03_trade_claim_finding(
        draft, finding_id=finding_id, project_id=project_id, scope=scope,
    )
    return service.create_finding(context, record, correlation_id=correlation_id)
