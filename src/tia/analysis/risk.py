"""Manual, evidence-backed supplier/offer risk review records.

Risk severity and disposition are reviewer-entered; this module does not
calculate a hidden score or make legal/compliance determinations.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from uuid import uuid4
from typing import TYPE_CHECKING

from group_foundation.models import Scope
from tia.evidence.models import EvidencePolarity
from tia.evidence.sqlite_repository import EvidenceNotFound, SQLiteTIAEvidenceRepository
from tia.offers.sqlite_repository import OfferNotFound, SQLiteOfferRepository

if TYPE_CHECKING:
    from .risk_repository import SQLiteRiskReviewRepository


class RiskSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class RiskDisposition(str, Enum):
    PROCEED_TO_NEXT_REVIEW = "proceed_to_next_review"
    HOLD_FOR_CLARIFICATION = "hold_for_clarification"
    REJECT_OFFER = "reject_offer"


@dataclass(frozen=True, slots=True)
class RiskFlag:
    risk_key: str
    severity: RiskSeverity
    rationale: str
    evidence_ids: tuple[str, ...]
    mitigation: str = ""

    def __post_init__(self) -> None:
        for name in ("risk_key", "rationale"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.severity, RiskSeverity):
            raise ValueError("severity must be a RiskSeverity")
        if not self.evidence_ids or any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("At least one evidence reference is required")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")


@dataclass(frozen=True, slots=True)
class RiskReview:
    review_id: str
    offer_id: str
    scope: Scope
    reviewer_id: str
    reviewed_at: str
    disposition: RiskDisposition
    rationale: str
    flags: tuple[RiskFlag, ...]

    def __post_init__(self) -> None:
        for name in ("review_id", "offer_id", "reviewer_id", "reviewed_at", "rationale"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.disposition, RiskDisposition):
            raise ValueError("disposition must be a RiskDisposition")
        if not self.flags or any(not isinstance(item, RiskFlag) for item in self.flags):
            raise ValueError("At least one explicit risk flag is required")


class RiskReviewService:
    def __init__(
        self,
        *,
        offers: SQLiteOfferRepository,
        evidence: SQLiteTIAEvidenceRepository,
        reviews: SQLiteRiskReviewRepository,
    ) -> None:
        self.offers = offers
        self.evidence = evidence
        self.reviews = reviews

    def record(
        self, *, offer_id: str, business_id: str,
        reviewer_id: str, reviewed_at: str,
        disposition: RiskDisposition, rationale: str,
        flags: tuple[RiskFlag, ...],
    ) -> RiskReview:
        try:
            offer = self.offers.get_for_business(offer_id, business_id=business_id)
        except OfferNotFound as exc:
            raise ValueError("Offer does not exist in the requested Business scope") from exc
        for flag in flags:
            if not flag.evidence_ids:
                raise ValueError("Every risk flag must link to source evidence")
            for evidence_id in flag.evidence_ids:
                try:
                    item = self.evidence.get_evidence(evidence_id, business_id=business_id)
                except EvidenceNotFound as exc:
                    raise ValueError("Risk evidence must exist in the same Business scope") from exc
                if (
                    item.scope != offer.scope
                    or item.subject_type != "counterparty"
                    or item.subject_id != offer.counterparty_id
                    or item.claim_key != flag.risk_key
                ):
                    raise ValueError("Risk evidence must match the offer counterparty, scope and risk criterion")
        review = RiskReview(
            review_id=f"RISK-{uuid4().hex}",
            offer_id=offer_id,
            scope=offer.scope,
            reviewer_id=reviewer_id,
            reviewed_at=reviewed_at,
            disposition=disposition,
            rationale=rationale,
            flags=flags,
        )
        return self.reviews.add(review)
