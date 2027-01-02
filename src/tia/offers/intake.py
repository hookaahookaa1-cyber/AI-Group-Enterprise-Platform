"""Offer intake validates links to existing requests, counterparties and sources."""

from __future__ import annotations

from tia.companies.repository import CounterpartyRepository
from tia.evidence.repository import EvidenceNotFound, TIAEvidenceRepository
from tia.requests.repository import TradeRequestNotFound, TradeRequestRepository

from .models import Offer
from .repository import OfferRepository


class OfferValidationError(ValueError):
    pass


class OfferIntakeService:
    def __init__(
        self,
        *,
        requests: TradeRequestRepository,
        counterparties: CounterpartyRepository,
        evidence: TIAEvidenceRepository,
        offers: OfferRepository,
    ) -> None:
        self.requests = requests
        self.counterparties = counterparties
        self.evidence = evidence
        self.offers = offers

    def receive(self, offer: Offer) -> Offer:
        try:
            request = self.requests.get_for_business(
                offer.request_id, business_id=offer.scope.business_id,
            )
        except TradeRequestNotFound as exc:
            raise OfferValidationError("Offer request does not exist in the exact Business scope") from exc
        if request.scope != offer.scope:
            raise OfferValidationError("Offer and trade request must have identical Group/Company/Business scope")
        counterparty = self.counterparties.get(
            offer.counterparty_id, business_id=offer.scope.business_id,
        )
        if counterparty.scope != offer.scope:
            raise OfferValidationError(
                "Offer counterparty must match the exact Group/Company/Business scope"
            )
        for evidence_id in offer.source_evidence_ids:
            try:
                source = self.evidence.get_evidence(
                    evidence_id, business_id=offer.scope.business_id,
                )
            except EvidenceNotFound as exc:
                raise OfferValidationError("Offer source evidence must exist in the same Business") from exc
            if (
                source.scope != offer.scope
                or source.subject_type != "counterparty"
                or source.subject_id != offer.counterparty_id
            ):
                raise OfferValidationError("Offer source evidence must belong to this counterparty and exact scope")
        return self.offers.create(offer)
