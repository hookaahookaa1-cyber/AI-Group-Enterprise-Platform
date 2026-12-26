"""TIA discovery ingestion public interface."""

from .ingestion import DiscoveryIngestionError, DiscoveryIngestionService, DiscoveryRunResult
from .source_evidence_acquisition import (
    EvidenceAcquisitionDisposition, SourceEvidenceAcquisitionError,
    SourceEvidenceAcquisitionPlan, build_source_evidence_acquisition_plan,
)
from .source_fetch_validation import (
    EvidenceCaptureCandidate, SourceFetchObservation, SourceFetchValidationError,
    validate_source_fetch_observation,
)
from .d03_evidence_capture import (
    D03EvidenceCaptureMappingError, build_d03_research_evidence_capture_record,
    capture_d03_research_evidence_candidate,
)
from .entity_resolution import (
    EntityIdentityAssertion, EntityLinkProposal, EntityMatchBasis,
    EntityResolutionPlan, IdentityEvidenceStatus, build_entity_resolution_plan,
    normalize_entity_name,
)
from .d03_trade_claim_finding import (\n    D03ClaimFindingError, TradeClaimDraft, build_d03_trade_claim_finding,\n    create_d03_trade_claim_finding,\n)\nfrom .models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from .ports import DiscoveryAdapter
from .search_results import (
    CountryDeskSearchFailure, CountryDeskSearchLead, CountryDeskSearchResult,
    project_country_desk_search_response,
)
from .search_request import build_group_search_request
from .query_planner import (
    CountryDeskQuery, CountryDeskQueryPlan, CountryDeskResearchIntent,
    CountryRole, LocalizedQueryTerms, build_country_desk_query_plan,
)
from .repository import (
    DiscoveryCandidateDuplicate, DiscoveryCandidateNotFound,
    DiscoveryRepository, DiscoveryRepositoryError,
)
from .sqlite_repository import SQLiteDiscoveryRepository
from .postgres_repository import (
    DISCOVERY_POSTGRES_MIGRATIONS, PostgreSQLDiscoveryRepository,
)
from tia.provider_registry import (
    ProviderContract, ProviderKind, ProviderRegistration, ProviderRegistryError,
    TIAProviderRegistry,
)
from .postgres_tool_adapter import PostgreSQLDiscoveryCandidateToolAdapter
from .tool_adapter import (
    DISCOVERY_CANDIDATE_TOOL_ID,
    DISCOVERY_CANDIDATE_INPUT_CONTRACT,
    DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
    SQLiteDiscoveryCandidateToolAdapter,
    discovery_candidate_tool_spec,
)

__all__ = [
    "D03ClaimFindingError", "TradeClaimDraft", "build_d03_trade_claim_finding",\n    "create_d03_trade_claim_finding",\n    "CandidateSeed", "DiscoveryCandidate", "DiscoveryCandidateStatus",
    "EvidenceAcquisitionDisposition", "SourceEvidenceAcquisitionError",
    "SourceEvidenceAcquisitionPlan", "build_source_evidence_acquisition_plan",
    "EvidenceCaptureCandidate", "SourceFetchObservation", "SourceFetchValidationError",
    "validate_source_fetch_observation",
    "D03EvidenceCaptureMappingError", "build_d03_research_evidence_capture_record",
    "capture_d03_research_evidence_candidate",
    "EntityIdentityAssertion", "EntityLinkProposal", "EntityMatchBasis",
    "EntityResolutionPlan", "IdentityEvidenceStatus", "build_entity_resolution_plan",
    "normalize_entity_name",
    "DiscoveryAdapter", "DiscoveryIngestionError", "DiscoveryIngestionService", "DiscoveryRunResult",
    "DiscoveryRepository", "DiscoveryRepositoryError",
    "SQLiteDiscoveryRepository", "PostgreSQLDiscoveryRepository",
    "DISCOVERY_POSTGRES_MIGRATIONS",
    "DiscoveryCandidateDuplicate", "DiscoveryCandidateNotFound",
    "DISCOVERY_CANDIDATE_TOOL_ID", "DISCOVERY_CANDIDATE_INPUT_CONTRACT",
    "DISCOVERY_CANDIDATE_OUTPUT_CONTRACT", "SQLiteDiscoveryCandidateToolAdapter", "PostgreSQLDiscoveryCandidateToolAdapter",
    "discovery_candidate_tool_spec",
    "CountryDeskQuery", "CountryDeskQueryPlan", "CountryDeskResearchIntent",
    "CountryRole", "LocalizedQueryTerms", "build_country_desk_query_plan",
    "build_group_search_request",
    "CountryDeskSearchFailure", "CountryDeskSearchLead", "CountryDeskSearchResult",
    "project_country_desk_search_response",
    "ProviderContract", "ProviderKind", "ProviderRegistration",
    "ProviderRegistryError", "TIAProviderRegistry",
]
