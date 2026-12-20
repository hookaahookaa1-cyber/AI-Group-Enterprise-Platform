"""Read-only discovery bridge from progressive trade requests to sourced capabilities."""

from __future__ import annotations

from tia.capabilities.models import CounterpartyCapabilityAssertion
from tia.requests.models import TradeRequest

from .models import (
    ProductServiceAlias,
    ProductServiceCapabilityCandidate,
    ProductServiceIdentity,
    ProductServiceReferenceError,
    discover_product_capability_candidates,
)


def discover_trade_request_capabilities(
    request: TradeRequest,
    *,
    identities: tuple[ProductServiceIdentity, ...],
    aliases: tuple[ProductServiceAlias, ...] = (),
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
) -> tuple[ProductServiceCapabilityCandidate, ...]:
    """Discover explicitly linked capability candidates from request product text.

    The request remains unchanged. Missing quantity, grade, destination or other
    commercial inputs do not block this read-only product/capability discovery.
    Results remain sourced candidates, not verified or qualified suppliers.
    """
    if not isinstance(request, TradeRequest):
        raise ProductServiceReferenceError("request must be a TradeRequest")
    return discover_product_capability_candidates(
        request.product.product_name,
        scope=request.scope,
        identities=identities,
        aliases=aliases,
        capabilities=capabilities,
    )
