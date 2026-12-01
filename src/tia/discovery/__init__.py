"""TIA discovery ingestion public interface."""

from .ingestion import DiscoveryIngestionError, DiscoveryIngestionService, DiscoveryRunResult
from .models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from .ports import DiscoveryAdapter
from tia.provider_registry import ProviderContract, ProviderKind, ProviderRegistration, ProviderRegistryError, TIAProviderRegistry
from .tool_adapter import (
    DISCOVERY_CANDIDATE_TOOL_ID,
    DISCOVERY_CANDIDATE_INPUT_CONTRACT,
    DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
    SQLiteDiscoveryCandidateToolAdapter,
    discovery_candidate_tool_spec,
)
from .sqlite_repository import (
    DiscoveryCandidateDuplicate,
    SQLiteDiscoveryRepository,
)

__all__ = [
    "CandidateSeed", "DiscoveryCandidate", "DiscoveryCandidateStatus",
    "DiscoveryAdapter", "DiscoveryIngestionError", "DiscoveryIngestionService", "DiscoveryRunResult",
    "SQLiteDiscoveryRepository", "DiscoveryCandidateDuplicate",
    "DISCOVERY_CANDIDATE_TOOL_ID", "DISCOVERY_CANDIDATE_INPUT_CONTRACT",
    "DISCOVERY_CANDIDATE_OUTPUT_CONTRACT", "SQLiteDiscoveryCandidateToolAdapter",
    "discovery_candidate_tool_spec",
    "ProviderContract", "ProviderKind", "ProviderRegistration",
    "ProviderRegistryError", "TIAProviderRegistry",
]