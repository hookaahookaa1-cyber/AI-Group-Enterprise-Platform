"""Read-only composition from capability-led intake to Product/Service and WP-2 claims.

This module follows only explicit TIAIntakeSignal.product_service_refs and
CounterpartyCapabilityAssertion.product_service_ref values. It does not infer
product identity, capability, qualification, availability or commercial intent.
"""
from __future__ import annotations

from dataclasses import dataclass

from tia.capabilities.models import CounterpartyCapabilityAssertion
from tia.intake.models import TIAIntakeSignal

from .models import (
    ProductServiceIdentity,
    ProductServiceReferenceError,
    find_capabilities_for_product_service,
)


@dataclass(frozen=True, slots=True)
class IntakeProductCapabilityPacket:
    """One explicit signal-to-product reference and its linked WP-2 claims."""

    signal_id: str
    identity: ProductServiceIdentity
    capability_assertions: tuple[CounterpartyCapabilityAssertion, ...]
    gaps: tuple[str, ...]

    @property
    def has_capability_assertions(self) -> bool:
        return bool(self.capability_assertions)


def build_intake_product_capability_packets(
    signal: TIAIntakeSignal,
    *,
    identities: tuple[ProductServiceIdentity, ...],
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
) -> tuple[IntakeProductCapabilityPacket, ...]:
    """Resolve only explicit, exact-scope product and capability references.

    The signal's product_service_refs are authoritative selectors; product text,
    title, statement and hypotheses are never used to guess an identity. Each
    returned capability preserves its original assessment state and evidence.
    All inputs must already be supplied and authorized by the caller.
    """
    if not isinstance(signal, TIAIntakeSignal):
        raise ProductServiceReferenceError("signal must be a TIAIntakeSignal")
    if not isinstance(identities, tuple) or any(
        not isinstance(item, ProductServiceIdentity) for item in identities
    ):
        raise ProductServiceReferenceError(
            "identities must be a tuple of ProductServiceIdentity values"
        )
    if not isinstance(capabilities, tuple) or any(
        not isinstance(item, CounterpartyCapabilityAssertion) for item in capabilities
    ):
        raise ProductServiceReferenceError(
            "capabilities must be a tuple of CounterpartyCapabilityAssertion values"
        )

    identity_by_id: dict[str, ProductServiceIdentity] = {}
    for identity in identities:
        if identity.scope != signal.scope:
            raise ProductServiceReferenceError(
                "product identity is outside the intake signal's exact scope"
            )
        if identity.product_service_id in identity_by_id:
            raise ProductServiceReferenceError("product_service_id values must be unique")
        identity_by_id[identity.product_service_id] = identity

    if len(set(signal.product_service_refs)) != len(signal.product_service_refs):
        raise ProductServiceReferenceError("signal product_service_refs must be unique")

    packets: list[IntakeProductCapabilityPacket] = []
    for product_service_id in signal.product_service_refs:
        identity = identity_by_id.get(product_service_id)
        if identity is None:
            raise ProductServiceReferenceError(
                f"signal product/service reference {product_service_id} was not supplied"
            )
        linked = find_capabilities_for_product_service(
            identity, capabilities=capabilities
        )
        packets.append(IntakeProductCapabilityPacket(
            signal_id=signal.signal_id,
            identity=identity,
            capability_assertions=linked,
            gaps=() if linked else ("product_specific_capability_assertion_missing",),
        ))
    return tuple(sorted(packets, key=lambda item: item.identity.product_service_id))
