"""Provider-neutral discovery adapter contract."""

from __future__ import annotations

from typing import Iterable, Protocol

from tia.requests.models import TradeRequest

from .models import CandidateSeed


class DiscoveryAdapter(Protocol):
    """A future approved search/data adapter; implementations must respect source terms."""

    def discover(self, request: TradeRequest) -> Iterable[CandidateSeed]:
        """Return sourced candidate seeds for one exact Business-scoped request."""
        ...
