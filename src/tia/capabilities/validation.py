"""Pure in-memory reference checks for WP-2 capability assertions.

These checks do not authorize reads, query repositories, or prove persistence.
Callers must supply already-authorized records from the same exact scope.
"""

from __future__ import annotations

from tia.companies.models import CounterpartyProfile
from tia.evidence.models import EvidenceItem

from .models import CounterpartyCapabilityAssertion


class CapabilityReferenceError(ValueError):
    """Raised when an assertion's supplied profile/evidence references do not match."""


def validate_capability_assertion_references(
    assertion: CounterpartyCapabilityAssertion,
    profile: CounterpartyProfile,
    evidence_items: tuple[EvidenceItem, ...],
) -> None:
    """Validate exact in-memory identity and evidence references without performing I/O."""
    if not isinstance(assertion, CounterpartyCapabilityAssertion):
        raise TypeError("assertion must be a CounterpartyCapabilityAssertion")
    if not isinstance(profile, CounterpartyProfile):
        raise TypeError("profile must be a CounterpartyProfile")
    if not isinstance(evidence_items, tuple) or any(
        not isinstance(item, EvidenceItem) for item in evidence_items
    ):
        raise TypeError("evidence_items must be a tuple of EvidenceItem values")

    if profile.counterparty_id != assertion.counterparty_id:
        raise CapabilityReferenceError("assertion counterparty_id does not match the supplied profile")
    if profile.scope != assertion.scope:
        raise CapabilityReferenceError("assertion and counterparty profile scopes must match exactly")

    by_id: dict[str, EvidenceItem] = {}
    for item in evidence_items:
        if item.evidence_id in by_id:
            raise CapabilityReferenceError("duplicate evidence_id supplied")
        by_id[item.evidence_id] = item

    for evidence_id in assertion.evidence_ids:
        item = by_id.get(evidence_id)
        if item is None:
            raise CapabilityReferenceError(f"referenced evidence {evidence_id} was not supplied")
        if item.scope != assertion.scope:
            raise CapabilityReferenceError(f"evidence {evidence_id} is outside the assertion scope")
        if item.subject_type != "counterparty" or item.subject_id != assertion.counterparty_id:
            raise CapabilityReferenceError(
                f"evidence {evidence_id} is not attached to the asserted counterparty"
            )
        if item.claim_key != assertion.claim_key:
            raise CapabilityReferenceError(
                f"evidence {evidence_id} does not support the assertion claim key"
            )
