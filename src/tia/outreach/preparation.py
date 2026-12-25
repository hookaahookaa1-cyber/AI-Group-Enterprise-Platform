"""Non-persistent composition of a trade match into an internal RFQ review packet.

This packet preserves the exact match and evidence references beside a human-
authored RFQ draft. It is intentionally not a repository record and cannot be
submitted or dispatched. Durable lineage requires a separately approved
RFQ persistence/API contract.
"""
from __future__ import annotations

from dataclasses import dataclass

from tia.companies.models import CounterpartyProfile, CounterpartyStatus
from tia.evidence.models import EvidenceItem
from group_foundation.models import Scope
from tia.matching.models import TradeMatchPacket, TradeMatchSide, TradeMatchState
from tia.outreach.models import RFQDraft, RFQStatus
from tia.requests.models import BuyerMode, TradeRequest, TradeRequestStatus


class RFQPreparationError(ValueError):
    """Raised when the match, RFQ draft and exact trade records do not align."""


@dataclass(frozen=True, slots=True)
class RFQDraftPreparationPacket:
    """Internal review bundle; not a persisted or dispatchable RFQ artifact."""

    request_id: str
    scope: Scope
    counterparty_id: str
    product_service_id: str
    match_packet: TradeMatchPacket
    draft: RFQDraft
    evidence: tuple[EvidenceItem, ...]

    @property
    def evidence_ids(self) -> tuple[str, ...]:
        return self.match_packet.evidence_ids

    @property
    def gaps(self) -> tuple[str, ...]:
        return self.match_packet.gaps

    @property
    def warnings(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.match_packet.warnings) | {
            "rfq_draft_is_human_authored_and_requires_review",
            "match_assessment_is_potential_fit_not_counterparty_qualification",
            "match_provenance_is_not_yet_persisted_with_rfqdraft",
        }))

    @property
    def requires_human_review(self) -> bool:
        return True

    @property
    def persistable(self) -> bool:
        """False until RFQ storage can retain exact match/evidence lineage."""
        return False


def build_rfq_draft_preparation_packet(
    request: TradeRequest,
    *,
    match_packet: TradeMatchPacket,
    counterparty: CounterpartyProfile,
    draft: RFQDraft,
    evidence_items: tuple[EvidenceItem, ...],
) -> RFQDraftPreparationPacket:
    """Validate and preserve one exact potential-fit match beside its RFQ draft.

    This function performs no source retrieval, scoring, qualification, storage,
    authorization, approval submission, or external communication. The draft
    content and commercial terms remain human-authored.
    """
    if not isinstance(request, TradeRequest):
        raise RFQPreparationError("request must be a TradeRequest")
    if request.status in {TradeRequestStatus.CLOSED, TradeRequestStatus.ON_HOLD}:
        raise RFQPreparationError("closed or on-hold requests cannot prepare an RFQ")
    if not isinstance(match_packet, TradeMatchPacket):
        raise RFQPreparationError("match_packet must be a TradeMatchPacket")
    if match_packet.state is not TradeMatchState.POTENTIAL_MATCH:
        raise RFQPreparationError("only a potential-fit match can enter RFQ preparation")
    if match_packet.request_id != request.request_id or match_packet.scope != request.scope:
        raise RFQPreparationError("match packet must reference the exact request and scope")
    if not isinstance(counterparty, CounterpartyProfile):
        raise RFQPreparationError("counterparty must be a CounterpartyProfile")
    if (
        counterparty.counterparty_id != match_packet.counterparty_id
        or counterparty.legal_name != match_packet.counterparty_name
        or counterparty.scope != request.scope
    ):
        raise RFQPreparationError("counterparty must match the exact match packet identity and scope")
    if counterparty.status in {CounterpartyStatus.REJECTED, CounterpartyStatus.ARCHIVED}:
        raise RFQPreparationError("rejected or archived counterparties cannot enter RFQ preparation")

    expected_side = {
        BuyerMode.BUYER_FIRST: TradeMatchSide.SUPPLIER,
        BuyerMode.SELLER_FIRST: TradeMatchSide.BUYER,
    }.get(request.buyer_mode)
    if expected_side is not None and match_packet.side is not expected_side:
        raise RFQPreparationError("match side does not align with the request's buyer/seller direction")

    if not isinstance(draft, RFQDraft):
        raise RFQPreparationError("draft must be an RFQDraft")
    if (
        draft.request_id != request.request_id
        or draft.counterparty_id != counterparty.counterparty_id
        or draft.scope != request.scope
    ):
        raise RFQPreparationError("RFQ draft must match the exact request, counterparty and scope")
    if draft.status is not RFQStatus.DRAFT or draft.approval_request_id is not None:
        raise RFQPreparationError("RFQ preparation requires a new, unsubmitted DRAFT")
    if not isinstance(evidence_items, tuple) or any(
        not isinstance(item, EvidenceItem) for item in evidence_items
    ):
        raise RFQPreparationError("evidence_items must be a tuple of EvidenceItem values")
    evidence_by_id = {}
    for item in evidence_items:
        if item.evidence_id in evidence_by_id:
            raise RFQPreparationError("evidence IDs must be unique")
        if item.scope != request.scope:
            raise RFQPreparationError("all supplied evidence must match the exact request scope")
        evidence_by_id[item.evidence_id] = item
    missing = set(match_packet.evidence_ids) - set(evidence_by_id)
    if missing:
        raise RFQPreparationError(
            "match evidence references are incomplete: " + ", ".join(sorted(missing))
        )
    linked_evidence = tuple(evidence_by_id[item] for item in match_packet.evidence_ids)

    return RFQDraftPreparationPacket(
        request_id=request.request_id,
        scope=request.scope,
        counterparty_id=counterparty.counterparty_id,
        product_service_id=match_packet.product_service_id,
        match_packet=match_packet,
        draft=draft,
        evidence=linked_evidence,
    )
