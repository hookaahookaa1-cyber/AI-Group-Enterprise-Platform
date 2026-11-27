"""TIA discovery ingestion public interface."""

from .ingestion import DiscoveryIngestionService, DiscoveryRunResult
from .models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from .ports import DiscoveryAdapter
from .sqlite_repository import (
    DiscoveryCandidateDuplicate,
    SQLiteDiscoveryRepository,
)

__all__ = [
    "CandidateSeed", "DiscoveryCandidate", "DiscoveryCandidateStatus",
    "DiscoveryAdapter", "DiscoveryIngestionService", "DiscoveryRunResult",
    "SQLiteDiscoveryRepository", "DiscoveryCandidateDuplicate",
]