"""Public WP-3 capability-led intake domain types and pure reference validation."""

from .lifecycle import IntakeTransitionError, IntakeTransitionIntent, transition_signal
from .models import (
    HypothesisKind,
    IntakeGeography,
    IntakeOriginKind,
    IntakeSignalKind,
    IntakeSignalStatus,
    SignalHypothesis,
    TIAIntakeSignal,
)
from .validation import IntakeReferenceError, validate_intake_signal_references

__all__ = [
    "HypothesisKind",
    "IntakeGeography",
    "IntakeOriginKind",
    "IntakeReferenceError",
    "IntakeSignalKind",
    "IntakeSignalStatus",
    "IntakeTransitionError",
    "IntakeTransitionIntent",
    "SignalHypothesis",
    "TIAIntakeSignal",
    "transition_signal",
    "validate_intake_signal_references",
]
