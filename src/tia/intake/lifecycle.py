"""Pure TIA intake lifecycle transitions; no durable audit or persistence."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

from .models import IntakeSignalStatus, TIAIntakeSignal


class IntakeTransitionError(ValueError):
    """Raised when a requested intake transition violates the domain contract."""


_ALLOWED_TRANSITIONS = {
    IntakeSignalStatus.RECEIVED: {IntakeSignalStatus.TRIAGE},
    IntakeSignalStatus.TRIAGE: {
        IntakeSignalStatus.RESEARCH,
        IntakeSignalStatus.PARKED,
        IntakeSignalStatus.REJECTED,
        IntakeSignalStatus.CLOSED_NO_ACTION,
    },
    IntakeSignalStatus.RESEARCH: {
        IntakeSignalStatus.EVIDENCE_REVIEW,
        IntakeSignalStatus.PARKED,
        IntakeSignalStatus.REJECTED,
    },
    IntakeSignalStatus.EVIDENCE_REVIEW: {
        IntakeSignalStatus.RESEARCH,
        IntakeSignalStatus.PARKED,
        IntakeSignalStatus.READY_FOR_D07_REVIEW,
        IntakeSignalStatus.REJECTED,
    },
    IntakeSignalStatus.PARKED: {
        IntakeSignalStatus.TRIAGE,
        IntakeSignalStatus.RESEARCH,
        IntakeSignalStatus.EVIDENCE_REVIEW,
        IntakeSignalStatus.REJECTED,
        IntakeSignalStatus.CLOSED_NO_ACTION,
    },
    IntakeSignalStatus.READY_FOR_D07_REVIEW: {
        IntakeSignalStatus.EVIDENCE_REVIEW,
        IntakeSignalStatus.PARKED,
        IntakeSignalStatus.CLOSED_NO_ACTION,
    },
    IntakeSignalStatus.REJECTED: set(),
    IntakeSignalStatus.CLOSED_NO_ACTION: set(),
}


def _validate_offset_timestamp(value: str) -> None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise IntakeTransitionError("occurred_at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise IntakeTransitionError("occurred_at must include an explicit UTC offset")


@dataclass(frozen=True, slots=True)
class IntakeTransitionIntent:
    """In-memory transition description, not a durable audit event or commit receipt."""

    signal_id: str
    prior_version: int
    next_version: int
    from_status: IntakeSignalStatus
    to_status: IntakeSignalStatus
    changed_by: str
    occurred_at: str
    reason: str
    evidence_ids: tuple[str, ...] = ()
    handoff_reference: str | None = None

    def __post_init__(self) -> None:
        for name in ("signal_id", "changed_by", "occurred_at", "reason"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        _validate_offset_timestamp(self.occurred_at)
        if (
            isinstance(self.prior_version, bool)
            or not isinstance(self.prior_version, int)
            or self.prior_version < 1
            or isinstance(self.next_version, bool)
            or not isinstance(self.next_version, int)
            or self.next_version != self.prior_version + 1
        ):
            raise ValueError("next_version must be prior_version + 1")
        if not isinstance(self.from_status, IntakeSignalStatus) or not isinstance(
            self.to_status, IntakeSignalStatus
        ):
            raise ValueError("transition statuses must be IntakeSignalStatus values")
        if self.to_status not in _ALLOWED_TRANSITIONS[self.from_status]:
            raise ValueError("transition intent must describe an allowed lifecycle transition")
        if not isinstance(self.evidence_ids, tuple):
            raise ValueError("evidence_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("evidence_ids must contain non-empty references")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")
        if self.to_status in {IntakeSignalStatus.EVIDENCE_REVIEW, IntakeSignalStatus.READY_FOR_D07_REVIEW} and not self.evidence_ids:
            raise ValueError("evidence review and D07 hand-off intents require evidence references")
        if self.to_status == IntakeSignalStatus.READY_FOR_D07_REVIEW:
            if not isinstance(self.handoff_reference, str) or not self.handoff_reference.strip():
                raise ValueError("D07 hand-off intent requires a prepared hand-off reference")
        elif self.handoff_reference is not None:
            raise ValueError("handoff_reference is valid only for READY_FOR_D07_REVIEW")


def transition_signal(
    signal: TIAIntakeSignal,
    to_status: IntakeSignalStatus,
    *,
    changed_by: str,
    occurred_at: str,
    reason: str,
    evidence_ids: tuple[str, ...] = (),
    handoff_reference: str | None = None,
) -> tuple[TIAIntakeSignal, IntakeTransitionIntent]:
    """Return a new signal and transition intent without mutating or persisting either."""
    if not isinstance(signal, TIAIntakeSignal):
        raise TypeError("signal must be a TIAIntakeSignal")
    if not isinstance(to_status, IntakeSignalStatus):
        raise IntakeTransitionError("to_status must be an IntakeSignalStatus")
    if to_status not in _ALLOWED_TRANSITIONS[signal.status]:
        raise IntakeTransitionError(
            f"transition from {signal.status.value} to {to_status.value} is not allowed"
        )
    if not isinstance(changed_by, str) or not changed_by.strip():
        raise IntakeTransitionError("changed_by is required")
    if not isinstance(reason, str) or not reason.strip():
        raise IntakeTransitionError("reason is required")
    if not isinstance(evidence_ids, tuple):
        raise IntakeTransitionError("evidence_ids must be a tuple")
    if any(not isinstance(item, str) or not item.strip() for item in evidence_ids):
        raise IntakeTransitionError("evidence_ids must contain non-empty references")
    if len(set(evidence_ids)) != len(evidence_ids):
        raise IntakeTransitionError("evidence_ids must be unique")
    _validate_offset_timestamp(occurred_at)

    if to_status == IntakeSignalStatus.EVIDENCE_REVIEW and not evidence_ids:
        raise IntakeTransitionError("evidence review requires explicit evidence references")
    if to_status == IntakeSignalStatus.READY_FOR_D07_REVIEW:
        if not evidence_ids:
            raise IntakeTransitionError("D07 hand-off requires explicit evidence references")
        if not isinstance(handoff_reference, str) or not handoff_reference.strip():
            raise IntakeTransitionError("D07 hand-off requires a prepared hand-off reference")
    elif handoff_reference is not None:
        raise IntakeTransitionError("handoff_reference is valid only for READY_FOR_D07_REVIEW")

    updated = replace(signal, status=to_status, version=signal.version + 1)
    intent = IntakeTransitionIntent(
        signal_id=signal.signal_id,
        prior_version=signal.version,
        next_version=updated.version,
        from_status=signal.status,
        to_status=to_status,
        changed_by=changed_by,
        occurred_at=occurred_at,
        reason=reason,
        evidence_ids=evidence_ids,
        handoff_reference=handoff_reference,
    )
    return updated, intent
