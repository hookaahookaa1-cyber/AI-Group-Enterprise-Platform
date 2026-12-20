"""Read-only composition of capability-led intake product and claim reviews.

Product-linked capability candidates and signal-attached claim reviews remain
separate: an explicit product reference can surface a candidate, but only an
explicit signal capability_assertion_id places that claim in the signal review.
This module creates no durable association or qualification decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from tia.capabilities.models import CounterpartyCapabilityAssertion
from tia.companies.models import CounterpartyProfile
from tia.evidence.models import ClaimAssessment, EvidenceItem
from tia.intake.models import TIAIntakeSignal
if TYPE_CHECKING:
    from tia.products.intake import IntakeProductCapabilityPacket
    from tia.products.models import ProductServiceIdentity
from tia.verification.models import VerificationCheck

from .review import (
    IntakeCapabilityReviewPacket,
    build_intake_capability_review_packets,
)


@dataclass(frozen=True, slots=True)
class IntakeCommercialReviewPacket:
    """One signal-level view of product-linked candidates and explicit claim reviews."""

    signal_id: str
    product_capability_candidates: tuple[IntakeProductCapabilityPacket, ...]
    capability_reviews: tuple[IntakeCapabilityReviewPacket, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def assembled(self) -> bool:
        """Reference completeness only; never supplier qualification."""
        return not self.gaps

    @property
    def has_product_capability_candidates(self) -> bool:
        return any(packet.has_capability_assertions for packet in self.product_capability_candidates)

    @property
    def has_capability_reviews(self) -> bool:
        return bool(self.capability_reviews)


class IntakeCommercialReviewError(ValueError):
    """Raised when the combined intake review inputs violate the composition contract."""


def build_intake_commercial_review_packet(
    signal: TIAIntakeSignal,
    *,
    identities: tuple[ProductServiceIdentity, ...],
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
    claim_assessments: tuple[ClaimAssessment, ...] = (),
    verification_checks: tuple[VerificationCheck, ...] = (),
) -> IntakeCommercialReviewPacket:
    """Compose explicit product candidates and explicit signal-attached capability reviews.

    The WP-1 product bridge follows only signal.product_service_refs and
    capability.product_service_ref. The WP-3 claim-review bridge follows only
    signal.capability_assertion_ids and signal.counterparty_ids. A capability
    found through a product reference but absent from capability_assertion_ids
    is retained as a discovery candidate and surfaced as a review gap; it is
    never silently promoted into the signal's claim-review scope.
    """
    if not isinstance(signal, TIAIntakeSignal):
        raise IntakeCommercialReviewError("signal must be a TIAIntakeSignal")

    from tia.products.intake import build_intake_product_capability_packets

    try:
        product_packets = build_intake_product_capability_packets(
            signal,
            identities=identities,
            capabilities=capabilities,
        )
        review_packets = build_intake_capability_review_packets(
            signal,
            capabilities=capabilities,
            counterparties=counterparties,
            evidence_items=evidence_items,
            claim_assessments=claim_assessments,
            verification_checks=verification_checks,
        )
    except (TypeError, ValueError) as exc:
        raise IntakeCommercialReviewError(str(exc)) from exc

    explicit_review_ids = set(signal.capability_assertion_ids)
    product_candidate_ids = {
        assertion.assertion_id
        for packet in product_packets
        for assertion in packet.capability_assertions
    }
    reviewed_ids = {packet.capability.assertion_id for packet in review_packets}

    gaps = {
        gap
        for packet in product_packets
        for gap in packet.gaps
    }
    gaps.update(
        gap
        for packet in review_packets
        for gap in packet.gaps
    )
    if not signal.product_service_refs and not signal.capability_assertion_ids:
        gaps.add("intake_signal_has_no_explicit_product_or_capability_review_references")
    for assertion_id in sorted(product_candidate_ids - explicit_review_ids):
        gaps.add(f"product_linked_capability_not_explicitly_attached_for_claim_review:{assertion_id}")
    for assertion_id in sorted(explicit_review_ids - reviewed_ids):
        gaps.add(f"signal_capability_review_packet_missing:{assertion_id}")

    warnings = {
        warning
        for packet in review_packets
        for warning in packet.warnings
    }
    if product_candidate_ids:
        warnings.add("product_linked_capability_candidates_are_not_supplier_qualification")
    if review_packets:
        warnings.add("capability_review_packet_assembly_is_not_supplier_qualification")

    return IntakeCommercialReviewPacket(
        signal_id=signal.signal_id,
        product_capability_candidates=product_packets,
        capability_reviews=review_packets,
        gaps=tuple(sorted(gaps)),
        warnings=tuple(sorted(warnings)),
    )
