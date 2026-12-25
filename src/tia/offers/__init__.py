"""TIA supplier offer and negotiation domain public interface."""

from .models import Offer, OfferQualitySpec, OfferStatus
from .revisions import OfferRevision, OfferRevisionChain, OfferRevisionKind
from .negotiation import (
    NegotiationEvent,
    NegotiationEventType,
    NegotiationPartyRole,
    NegotiationProposal,
    NegotiationProposalState,
    NegotiationTerm,
    NegotiationTimeline,
)
from .intake import OfferIntakeService, OfferValidationError
from .repository import (
    OfferRepository, OfferRepositoryError, OfferAlreadyExists,
    OfferConcurrencyConflict, OfferNotFound,
)
from .sqlite_repository import SQLiteOfferRepository
from .postgres_repository import OFFER_POSTGRES_MIGRATIONS, PostgreSQLOfferRepository

__all__ = [
    "Offer", "OfferQualitySpec", "OfferStatus",
    "OfferRevision", "OfferRevisionChain", "OfferRevisionKind",
    "NegotiationEvent", "NegotiationEventType", "NegotiationPartyRole",
    "NegotiationProposal", "NegotiationProposalState", "NegotiationTerm",
    "NegotiationTimeline",
    "OfferIntakeService", "OfferValidationError", "OfferRepository",
    "OfferRepositoryError", "SQLiteOfferRepository", "PostgreSQLOfferRepository",
    "OFFER_POSTGRES_MIGRATIONS", "OfferAlreadyExists",
    "OfferConcurrencyConflict", "OfferNotFound",
]
