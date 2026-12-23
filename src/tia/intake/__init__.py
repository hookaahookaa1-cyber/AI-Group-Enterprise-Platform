"""Public WP-3 capability-led intake domain types and pure reference validation."""

from .buyer_research import (
    BuyerResearchLayer,
    BuyerResearchTaskDraft,
    IntakeBuyerResearchPlanBuilder,
    IntakeBuyerResearchPlanDraft,
)
from .lifecycle import IntakeTransitionError, IntakeTransitionIntent, transition_signal
from .review import IntakeCapabilityReviewPacket, IntakeReviewError, build_intake_capability_review_packets
from .commercial_review import (
    IntakeCommercialReviewError,
    IntakeCommercialReviewPacket,
    build_intake_commercial_review_packet,
)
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
from .postgres_repository import (
    IntakeSignalAlreadyExists,
    IntakeSignalConcurrencyConflict,
    IntakeSignalNotFound,
    PostgreSQLIntakeSignalRepository,
    POSTGRES_INTAKE_SIGNAL_MIGRATIONS,
)

__all__ = [
    "BuyerResearchLayer",
    "BuyerResearchTaskDraft",
    "HypothesisKind",
    "IntakeBuyerResearchPlanBuilder",
    "IntakeBuyerResearchPlanDraft",
    "IntakeCapabilityReviewPacket",
    "IntakeCommercialReviewError",
    "IntakeCommercialReviewPacket",
    "IntakeGeography",
    "IntakeOriginKind",
    "IntakeReferenceError",
    "IntakeReviewError",
    "IntakeSignalKind",
    "IntakeSignalStatus",
    "IntakeSignalAlreadyExists",
    "IntakeSignalConcurrencyConflict",
    "IntakeSignalNotFound",
    "PostgreSQLIntakeSignalRepository",
    "POSTGRES_INTAKE_SIGNAL_MIGRATIONS",
    "IntakeTransitionError",
    "IntakeTransitionIntent",
    "SignalHypothesis",
    "TIAIntakeSignal",
    "build_intake_capability_review_packets",
    "build_intake_commercial_review_packet",
    "transition_signal",
    "validate_intake_signal_references",
]
