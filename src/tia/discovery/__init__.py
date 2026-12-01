"""TIA discovery ingestion public interface."""

from .ingestion import DiscoveryIngestionError, DiscoveryIngestionService, DiscoveryRunResult
from .models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from .ports import DiscoveryAdapter
from tia.provider_registry import ProviderContract, ProviderKind, ProviderRegistration, ProviderRegistryError, TIAProviderRegistry
from .tool_adapter import (\n    DISCOVERY_CANDIDATE_TOOL_ID,\n    DISCOVERY_CANDIDATE_INPUT_CONTRACT,\n    DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,\n    SQLiteDiscoveryCandidateToolAdapter,\n    discovery_candidate_tool_spec,\n)\nfrom .sqlite_repository import (
    DiscoveryCandidateDuplicate,
    SQLiteDiscoveryRepository,
)

__all__ = [
    "CandidateSeed", "DiscoveryCandidate", "DiscoveryCandidateStatus",
    "DiscoveryAdapter", "DiscoveryIngestionError", "DiscoveryIngestionService", "DiscoveryRunResult",
    "SQLiteDiscoveryRepository", "DiscoveryCandidateDuplicate",\n    "DISCOVERY_CANDIDATE_TOOL_ID", "DISCOVERY_CANDIDATE_INPUT_CONTRACT",\n    "DISCOVERY_CANDIDATE_OUTPUT_CONTRACT", "SQLiteDiscoveryCandidateToolAdapter",\n    "discovery_candidate_tool_spec",
    "ProviderContract", "ProviderKind", "ProviderRegistration",
    "ProviderRegistryError", "TIAProviderRegistry",
]