"""Pure, evidence-led buyer/seller fit assessment for TIA trade requests.

The assessment is deliberately non-persistent and non-binding. It performs no
research, source selection, provider calls, scoring, ranking or transaction action.
"""

from __future__ import annotations

from dataclasses import replace

from tia.capabilities.models import (
    CapabilityAssessmentState,
    CapabilityFamily,
    CounterpartyCapabilityAssertion,
)
from tia.companies.models import CounterpartyProfile, CounterpartyRole, CounterpartyStatus
from tia.evidence.models import ClaimAssessment, EvidenceItem
from tia.intake.models import (
    HypothesisKind,
    IntakeSignalKind,
    IntakeSignalStatus,
    TIAIntakeSignal,
)
from tia.intake.review import build_intake_capability_review_packets
from tia.products.models import (
    ProductServiceAlias,
    ProductServiceIdentity,
    ProductServiceKind,
    ProductServiceMatchBasis,
    find_exact_product_service_candidates,
)
from tia.requests.models import BuyerMode, TradeRequest, TradeRequestStatus, TradeType
from tia.verification.models import VerificationCheck

from .models import TradeMatchPacket, TradeMatchSide, TradeMatchState


class TradeMatchError(ValueError):
    """Raised when match inputs do not share the exact request scope or references."""


_COMMON_GAPS = (
    "product_specification_fit_not_assessed",
    "capacity_or_current_availability_not_confirmed",
    "geography_and_route_fit_not_assessed",
    "price_and_commercial_terms_not_compared",
    "legal_customs_and_market_access_not_cleared",
    "authority_to_negotiate_or_transact_not_established",
)
_SUPPLIER_ROLES = {
    CounterpartyRole.SUPPLIER,
    CounterpartyRole.MANUFACTURER,
    CounterpartyRole.EXPORTER,
    CounterpartyRole.DISTRIBUTOR,
}
_BUYER_ROLES = {
    CounterpartyRole.BUYER,
    CounterpartyRole.IMPORTER,
    CounterpartyRole.DISTRIBUTOR,
}
_GOODS_FAMILIES = {
    CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
    CapabilityFamily.EXPORT_IMPORT_DISTRIBUTION,
}
_SERVICE_FAMILIES = {
    CapabilityFamily.TRANSPORT_FREIGHT,
    CapabilityFamily.PORT_TERMINAL_OPERATIONS,
    CapabilityFamily.WAREHOUSING_HANDLING,
    CapabilityFamily.INSPECTION_TESTING,
}


def _common_gaps(request: TradeRequest) -> tuple[str, ...]:
    gaps = list(_COMMON_GAPS)
    if request.trade_type is TradeType.CROSS_TRADE:
        gaps.append("cross_trade_supplier_origin_buyer_destination_and_transit_legs_require_separate_confirmation")
    if request.open_questions or request.completeness.open_questions:
        gaps.append("request_has_open_questions")
    return tuple(sorted(set(gaps)))


def _rejected(signal: TIAIntakeSignal, profile: CounterpartyProfile | None) -> bool:
    if signal.status in {IntakeSignalStatus.REJECTED, IntakeSignalStatus.CLOSED_NO_ACTION}:
        return True
    return profile is not None and profile.status in {
        CounterpartyStatus.REJECTED, CounterpartyStatus.ARCHIVED,
    }


def _supplier_packets(
    request: TradeRequest,
    signal: TIAIntakeSignal,
    *,
    product_match: ProductServiceMatchCandidate,
    identity: ProductServiceIdentity,
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
    claim_assessments: tuple[ClaimAssessment, ...],
    verification_checks: tuple[VerificationCheck, ...],
) -> tuple[TradeMatchPacket, ...]:
    capability_by_id = {item.assertion_id: item for item in capabilities}
    matching_ids = tuple(
        assertion_id for assertion_id in signal.capability_assertion_ids
        if assertion_id in capability_by_id
        and capability_by_id[assertion_id].product_service_ref == identity.product_service_id
    )
    if not matching_ids:
        return ()

    scoped_signal = replace(signal, capability_assertion_ids=matching_ids)
    reviews = build_intake_capability_review_packets(
        scoped_signal,
        capabilities=capabilities,
        counterparties=counterparties,
        evidence_items=evidence_items,
        claim_assessments=claim_assessments,
        verification_checks=verification_checks,
    )
    expected_families = _SERVICE_FAMILIES if identity.kind is ProductServiceKind.SERVICE else _GOODS_FAMILIES
    profile_by_id = {item.counterparty_id: item for item in counterparties}
    packets: list[TradeMatchPacket] = []

    for review in reviews:
        capability = review.capability
        profile = review.counterparty or profile_by_id.get(capability.counterparty_id)
        gaps = set(review.gaps) | set(_common_gaps(request))
        warnings = set(review.warnings)
        rationale = [
            "Exact product identity matched using " + product_match.basis.value + ".",
            "A supplier-side capability assertion explicitly references this product identity.",
        ]
        if profile is None:
            gaps.add("counterparty_profile_missing")
            name = capability.counterparty_id
        else:
            name = profile.legal_name
            if not _SUPPLIER_ROLES.intersection(profile.roles):
                gaps.add("supplier_or_producer_role_not_recorded")
            if profile.status is CounterpartyStatus.VERIFIED:
                warnings.add("counterparty_profile_status_does_not_verify_this_capability")
        if capability.family not in expected_families:
            gaps.add("capability_family_not_compatible_with_product_service_kind")
        if not review.evidence:
            gaps.add("supplier_capability_evidence_not_available_for_review")
        if capability.assessment_state is not CapabilityAssessmentState.UNASSESSED:
            warnings.add("capability_assessment_state:" + capability.assessment_state.value)
        if request.trade_type is TradeType.CROSS_TRADE:
            rationale.append("Supplier, goods origin, buyer, destination and transit geography remain separate.")

        if _rejected(signal, profile) or capability.assessment_state is CapabilityAssessmentState.REJECTED:
            state = TradeMatchState.REJECTED
        elif (
            profile is None
            or not _SUPPLIER_ROLES.intersection(profile.roles)
            or capability.family not in expected_families
            or not review.evidence
        ):
            state = TradeMatchState.INSUFFICIENT_EVIDENCE
        else:
            state = TradeMatchState.POTENTIAL_MATCH

        packets.append(TradeMatchPacket(
            request_id=request.request_id,
            signal_id=signal.signal_id,
            scope=request.scope,
            product_service_id=identity.product_service_id,
            side=TradeMatchSide.SUPPLIER,
            counterparty_id=capability.counterparty_id,
            counterparty_name=name,
            state=state,
            product_match_basis=product_match.basis,
            matched_product_text=product_match.matched_text,
            capability_assertion_ids=(capability.assertion_id,),
            evidence_ids=tuple(sorted(set(signal.source_evidence_ids) | set(capability.evidence_ids))),
            rationale=tuple(rationale),
            gaps=tuple(sorted(gaps)),
            warnings=tuple(sorted(warnings)),
        ))
    return tuple(packets)


def _buyer_packets(
    request: TradeRequest,
    signal: TIAIntakeSignal,
    *,
    product_match: ProductServiceMatchCandidate,
    identity: ProductServiceIdentity,
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
) -> tuple[TradeMatchPacket, ...]:
    profiles = {item.counterparty_id: item for item in counterparties}
    evidence = {item.evidence_id: item for item in evidence_items}
    buyer_hypotheses = tuple(
        item for item in signal.hypotheses
        if item.kind in {HypothesisKind.DEMAND, HypothesisKind.BUYER_SEGMENT}
    )
    hypothesis_evidence_ids = tuple(sorted({
        evidence_id for item in buyer_hypotheses for evidence_id in item.evidence_ids
    }))
    packets: list[TradeMatchPacket] = []

    for counterparty_id in signal.counterparty_ids:
        profile = profiles.get(counterparty_id)
        gaps = set(_common_gaps(request))
        warnings = {
            "market_demand_hypothesis_is_not_verified_purchase_intent",
            "buyer_role_does_not_establish_authority_to_buy",
        }
        rationale = [
            "Exact product identity matched using " + product_match.basis.value + ".",
            "A buyer-side market signal explicitly references this product identity.",
        ]
        if profile is None:
            gaps.add("counterparty_profile_missing")
            name = counterparty_id
        else:
            name = profile.legal_name
            if not _BUYER_ROLES.intersection(profile.roles):
                gaps.add("buyer_or_importer_role_not_recorded")
            if profile.status is CounterpartyStatus.VERIFIED:
                warnings.add("counterparty_profile_status_does_not_verify_purchase_intent")

        if not buyer_hypotheses:
            gaps.add("buyer_demand_or_segment_hypothesis_missing")
        if not hypothesis_evidence_ids:
            gaps.add("buyer_demand_hypothesis_evidence_missing")
        linked_evidence = []
        for evidence_id in hypothesis_evidence_ids:
            item = evidence.get(evidence_id)
            if item is None:
                gaps.add("buyer_demand_evidence_unavailable:" + evidence_id)
                continue
            linked_evidence.append(item)
            if item.subject_type == "counterparty" and item.subject_id != counterparty_id:
                raise TradeMatchError("buyer demand evidence is attached to a different counterparty")
        if linked_evidence and not any(
            item.subject_type == "counterparty" and item.subject_id == counterparty_id
            for item in linked_evidence
        ):
            warnings.add("demand_evidence_is_market_level_not_counterparty_purchase_intent")
        if request.trade_type is TradeType.CROSS_TRADE:
            rationale.append("Buyer, supplier, goods origin, destination and transit geography remain separate.")

        if _rejected(signal, profile):
            state = TradeMatchState.REJECTED
        elif (
            profile is None
            or not _BUYER_ROLES.intersection(profile.roles)
            or not buyer_hypotheses
            or not hypothesis_evidence_ids
            or not linked_evidence
        ):
            state = TradeMatchState.INSUFFICIENT_EVIDENCE
        else:
            state = TradeMatchState.POTENTIAL_MATCH

        packets.append(TradeMatchPacket(
            request_id=request.request_id,
            signal_id=signal.signal_id,
            scope=request.scope,
            product_service_id=identity.product_service_id,
            side=TradeMatchSide.BUYER,
            counterparty_id=counterparty_id,
            counterparty_name=name,
            state=state,
            product_match_basis=product_match.basis,
            matched_product_text=product_match.matched_text,
            capability_assertion_ids=(),
            evidence_ids=tuple(sorted(set(signal.source_evidence_ids) | set(hypothesis_evidence_ids))),
            rationale=tuple(rationale),
            gaps=tuple(sorted(gaps)),
            warnings=tuple(sorted(warnings)),
        ))
    return tuple(packets)


def build_trade_match_packets(
    request: TradeRequest,
    *,
    product_identities: tuple[ProductServiceIdentity, ...],
    signals: tuple[TIAIntakeSignal, ...],
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
    aliases: tuple[ProductServiceAlias, ...] = (),
    claim_assessments: tuple[ClaimAssessment, ...] = (),
    verification_checks: tuple[VerificationCheck, ...] = (),
) -> tuple[TradeMatchPacket, ...]:
    """Assess exact product-linked supplier/buyer leads for one trade request.

    BUYER_FIRST consumes CAPABILITY signals; SELLER_FIRST consumes MARKET_GAP
    signals; BALANCED evaluates both independently. No score, ranking, source
    retrieval, persistence, qualification or transaction action is performed.
    """
    if not isinstance(request, TradeRequest):
        raise TypeError("request must be a TradeRequest")
    if request.status in {TradeRequestStatus.CLOSED, TradeRequestStatus.ON_HOLD}:
        return ()
    collections = (
        (product_identities, ProductServiceIdentity, "product_identities"),
        (signals, TIAIntakeSignal, "signals"),
        (capabilities, CounterpartyCapabilityAssertion, "capabilities"),
        (counterparties, CounterpartyProfile, "counterparties"),
        (evidence_items, EvidenceItem, "evidence_items"),
        (aliases, ProductServiceAlias, "aliases"),
        (claim_assessments, ClaimAssessment, "claim_assessments"),
        (verification_checks, VerificationCheck, "verification_checks"),
    )
    for values, expected_type, label in collections:
        if not isinstance(values, tuple) or any(not isinstance(item, expected_type) for item in values):
            raise TradeMatchError(f"{label} must be a tuple of {expected_type.__name__} values")
        id_field = {
            "product_identities": "product_service_id",
            "signals": "signal_id",
            "capabilities": "assertion_id",
            "counterparties": "counterparty_id",
            "evidence_items": "evidence_id",
            "aliases": "alias_id",
            "claim_assessments": "assessment_id",
            "verification_checks": "check_id",
        }[label]
        if len({getattr(item, id_field) for item in values}) != len(values):
            raise TradeMatchError(f"{label} identifiers must be unique")
        if any(item.scope != request.scope for item in values):
            raise TradeMatchError(f"every {label} record must match the exact request scope")

    product_matches = find_exact_product_service_candidates(
        request.product.product_name,
        scope=request.scope,
        identities=product_identities,
        aliases=aliases,
    )
    if not product_matches:
        return ()
    identities_by_id = {item.product_service_id: item for item in product_identities}
    match_by_id = {item.product_service_id: item for item in product_matches}
    results: list[TradeMatchPacket] = []

    for signal in signals:
        if signal.scope != request.scope:
            raise TradeMatchError("signal is outside the exact request scope")
        for product_service_id in signal.product_service_refs:
            product_match = match_by_id.get(product_service_id)
            if product_match is None:
                continue
            identity = identities_by_id[product_service_id]
            if (
                request.buyer_mode in {BuyerMode.BUYER_FIRST, BuyerMode.BALANCED}
                and signal.kind is IntakeSignalKind.CAPABILITY
            ):
                results.extend(_supplier_packets(
                    request, signal, product_match=product_match, identity=identity,
                    capabilities=capabilities, counterparties=counterparties,
                    evidence_items=evidence_items, claim_assessments=claim_assessments,
                    verification_checks=verification_checks,
                ))
            if (
                request.buyer_mode in {BuyerMode.SELLER_FIRST, BuyerMode.BALANCED}
                and signal.kind is IntakeSignalKind.MARKET_GAP
            ):
                results.extend(_buyer_packets(
                    request, signal, product_match=product_match, identity=identity,
                    counterparties=counterparties, evidence_items=evidence_items,
                ))

    return tuple(sorted(
        results,
        key=lambda item: (
            item.side.value, item.counterparty_id, item.product_service_id, item.signal_id,
        ),
    ))
