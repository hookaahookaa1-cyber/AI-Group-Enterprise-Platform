"""Provider-neutral repository contract and errors for TIA manual risk reviews."""
from __future__ import annotations
from typing import Protocol, runtime_checkable
from .risk import RiskReview

class RiskReviewRepositoryError(RuntimeError):
    """Base persistence error for manual risk review records."""

class RiskReviewAlreadyExists(RiskReviewRepositoryError):
    pass

@runtime_checkable
class RiskReviewRepository(Protocol):
    def add(self, item: RiskReview) -> RiskReview: ...
    def list_for_offer(self, offer_id: str, *, business_id: str, limit: int = 100) -> tuple[RiskReview, ...]: ...
