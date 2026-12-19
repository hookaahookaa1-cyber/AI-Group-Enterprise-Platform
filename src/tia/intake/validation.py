"""Pure in-memory reference checks for TIAIntakeSignal."""

from __future__ import annotations

from tia.companies.models import CounterpartyProfile
from tia.evidence.models import EvidenceItem
from tia.capabilities.models import CounterpartyCapabilityAssertion

from .models import IntakeOriginKind, TIAIntakeSignal


class IntakeReferenceError(ValueError):
    """Raised when supplied signal references are missing or out of exact scope."""


def validate_intake_signal_references(
    signal: TIAIntakeSignal,
    *,
    counterparties: tuple[CounterpartyProfile, ...],
    capability_assertions: tuple[CounterpartyCapabilityAssertion, ...],
    evidence_items: tuple[EvidenceItem, ...],
) -> None:
    """Check referenced records already supplied in memory; performs no reads or writes."""
    if not isinstance(signal, TIAIntakeSignal):
        raise TypeError("signal must be a TIAIntakeSignal")
    if not isinstance(counterparties, tuple) or any(
        not isinstance(item, CounterpartyProfile) for item in counterparties
    ):
        raise TypeError("counterparties must be a tuple of CounterpartyProfile values")
    if not isinstance(capability_assertions, tuple) or any(
        not isinstance(item, CounterpartyCapabilityAssertion) for item in capability_assertions
    ):
        raise TypeError("capability_assertions must be a tuple of CounterpartyCapabilityAssertion values")
    if not isinstance(evidence_items, tuple) or any(
        not isinstance(item, EvidenceItem) for item in evidence_items
    ):
        raise TypeError("evidence_items must be a tuple of EvidenceItem values")

    def unique_index(items, id_field: str, label: str):
        result = {}
        for item in items:
            key = getattr(item, id_field)
            if key in result:
                raise IntakeReferenceError(f"duplicate {label} reference supplied")
            result[key] = item
        return result

    parties = unique_index(counterparties, "counterparty_id", "counterparty")
    assertions = unique_index(capability_assertions, "assertion_id", "capability assertion")
    evidence = unique_index(evidence_items, "evidence_id", "evidence")

    for counterparty_id in signal.counterparty_ids:
        profile = parties.get(counterparty_id)
        if profile is None:
            raise IntakeReferenceError(f"counterparty {counterparty_id} was not supplied")
        if profile.scope != signal.scope:
            raise IntakeReferenceError(f"counterparty {counterparty_id} is outside the signal scope")

    for assertion_id in signal.capability_assertion_ids:
        assertion = assertions.get(assertion_id)
        if assertion is None:
            raise IntakeReferenceError(f"capability assertion {assertion_id} was not supplied")
        if assertion.scope != signal.scope:
            raise IntakeReferenceError(f"capability assertion {assertion_id} is outside the signal scope")
        if assertion.counterparty_id not in signal.counterparty_ids:
            raise IntakeReferenceError(
                f"capability assertion {assertion_id} must reference a counterparty on the signal"
            )
        if not set(assertion.evidence_ids).issubset(set(signal.source_evidence_ids)):
            raise IntakeReferenceError(
                f"capability assertion {assertion_id} evidence must be included in the signal source evidence"
            )
        for evidence_id in assertion.evidence_ids:
            item = evidence.get(evidence_id)
            if item is None:
                raise IntakeReferenceError(
                    f"capability assertion evidence {evidence_id} was not supplied"
                )
            if (
                item.scope != signal.scope
                or item.subject_type != "counterparty"
                or item.subject_id != assertion.counterparty_id
                or item.claim_key != assertion.claim_key
            ):
                raise IntakeReferenceError(
                    f"capability assertion evidence {evidence_id} does not match its exact counterparty claim"
                )

    for evidence_id in signal.source_evidence_ids:
        item = evidence.get(evidence_id)
        if item is None:
            raise IntakeReferenceError(f"source evidence {evidence_id} was not supplied")
        if item.scope != signal.scope:
            raise IntakeReferenceError(f"source evidence {evidence_id} is outside the signal scope")
        if signal.origin_kind == IntakeOriginKind.DIRECT_COUNTERPARTY:
            if item.subject_type != "counterparty" or item.subject_id not in signal.counterparty_ids:
                raise IntakeReferenceError(
                    f"direct-counterparty evidence {evidence_id} must be attached to a counterparty on the signal"
                )
