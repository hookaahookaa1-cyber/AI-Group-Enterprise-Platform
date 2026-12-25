"""Provider-neutral immutable persistence contract for Offer fact/evidence mappings."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import AnalysisInputEvidenceLink, OfferFactEvidenceLink


class OfferFactEvidenceLinkRepositoryError(RuntimeError):
    """Base persistence error for Offer fact/evidence mappings."""


class OfferFactEvidenceLinkAlreadyExists(OfferFactEvidenceLinkRepositoryError):
    """A link identifier already exists."""


class OfferFactEvidenceLinkNotFound(OfferFactEvidenceLinkRepositoryError):
    """No matching link exists in the requested Business/Offer version."""


@runtime_checkable
class OfferFactEvidenceLinkRepository(Protocol):
    """Caller-transaction-owned append-only mapping repository."""

    def add(self, item: OfferFactEvidenceLink) -> OfferFactEvidenceLink: ...

    def list_for_offer(
        self, offer_id: str, *, business_id: str, offer_version: int,
        limit: int = 500,
    ) -> tuple[OfferFactEvidenceLink, ...]: ...


class AnalysisInputEvidenceLinkAlreadyExists(OfferFactEvidenceLinkRepositoryError):
    """An analysis-input evidence link identifier already exists."""


@runtime_checkable
class AnalysisInputEvidenceLinkRepository(Protocol):
    """Caller-transaction-owned append-only calculation-input evidence mappings."""

    def add(self, item: AnalysisInputEvidenceLink) -> AnalysisInputEvidenceLink: ...

    def list_for_offer(
        self, offer_id: str, *, business_id: str, offer_version: int,
        limit: int = 1000,
    ) -> tuple[AnalysisInputEvidenceLink, ...]: ...
