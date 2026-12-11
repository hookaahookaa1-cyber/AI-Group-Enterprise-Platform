"""Driver-independent TIA Offer repository contract and domain errors."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import Offer


class OfferRepositoryError(RuntimeError):
    """Base persistence error for supplier offers."""


class OfferAlreadyExists(OfferRepositoryError):
    """Offer identifier or natural source identity already exists."""


class OfferNotFound(OfferRepositoryError):
    """Offer is not visible in the requested Business scope."""


class OfferConcurrencyConflict(OfferRepositoryError):
    """Optimistic offer version update lost a race."""


@runtime_checkable
class OfferRepository(Protocol):
    """Caller-transaction-owned Offer persistence contract."""

    def create(self, item: Offer) -> Offer: ...
    def get_for_business(self, offer_id: str, *, business_id: str) -> Offer: ...
    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 200,
    ) -> tuple[Offer, ...]: ...
    def save(self, item: Offer, *, expected_version: int) -> Offer: ...
