"""TIA discovery ingestion public interface."""

from .ingestion import DiscoveryIngestionError, DiscoveryIngestionService, DiscoveryRunResult
from .models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from .ports import DiscoveryAdapter
from tia.provider_registry import ProviderContract, ProviderKind, ProviderRegistration, ProviderRegistryError, TIAProviderRegistry
from .sqlite_repository import (
    DiscoveryCandidateDuplicate,
    SQLiteDiscoveryRepository,
)

__all__ = [
    "CandidateSeed", "DiscoveryCandidate", "DiscoveryCandidateStatus",
    "DiscoveryAdapter", "DiscoveryIngestionError", "DiscoveryIngestionService", "DiscoveryRunResult",
    "SQLiteDiscoveryRepository", "DiscoveryCandidateDuplicate",
    "ProviderContract", "ProviderKind", "ProviderRegistration",
    "ProviderRegistryError", "TIAProviderRegistry",
]