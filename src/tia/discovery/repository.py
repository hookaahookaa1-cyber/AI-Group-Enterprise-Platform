"""Driver-independent TIA Discovery repository contract and domain errors."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import DiscoveryCandidate, DiscoveryCandidateStatus


class DiscoveryRepositoryError(RuntimeError):
    """Base persistence error exposed to TIA discovery services."""


class DiscoveryCandidateDuplicate(DiscoveryRepositoryError):
    """A candidate identifier conflicts with an existing candidate."""


class DiscoveryCandidateNotFound(DiscoveryRepositoryError):
    """A candidate is not visible in the requested Business/request scope."""


@runtime_checkable
class DiscoveryRepository(Protocol):
    """Caller-transaction-owned candidate persistence contract."""

    def add(self, item: DiscoveryCandidate) -> bool: ...
    def get_for_request(
        self, candidate_id: str, *, request_id: str, business_id: str,
    ) -> DiscoveryCandidate: ...
    def set_status(
        self, candidate: DiscoveryCandidate, *,
        expected_status: DiscoveryCandidateStatus,
        target_status: DiscoveryCandidateStatus,
    ) -> DiscoveryCandidate: ...
    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 200,
    ) -> tuple[DiscoveryCandidate, ...]: ...
