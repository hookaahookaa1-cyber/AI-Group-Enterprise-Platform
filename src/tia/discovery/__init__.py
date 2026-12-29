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
from .d03_trade_claim_finding import (
    D03ClaimFindingError, TradeClaimDraft, build_d03_trade_claim_finding,
    create_d03_trade_claim_finding,
)
from .models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from .ports import DiscoveryAdapter
from .country_desk_execution import (
    CountryDeskSearchCoverage, CountryDeskSearchExecution, execute_country_desk_search,
    execute_country_desk_search_governed,
)
from .search_results import (
    CountryDeskSearchFailure, CountryDeskSearchLead, CountryDeskSearchResult,
    project_country_desk_search_response,
)
from .search_request import (
    build_group_search_request, build_group_exploratory_search_request,
)
from .query_planner import (
    CountryDeskQuery, CountryDeskQueryPlan, CountryDeskResearchIntent,
    CountryRole, LocalizedQueryTerms, build_country_desk_query_plan,
)

from .country_map import (
    AdaptiveCountryMapIntent, AdaptiveCountryResearchMap, CountryLocalizedName,
    CountryMarketSignal, CountryResearchCandidate, ExplicitCountryConstraint,
    build_adaptive_country_research_map, build_country_desk_roles,
)
from .country_evidence import (
    COUNTRY_MARKET_ROLE_CLAIM_TYPE, CountryMarketEvidenceClaim,
    country_market_claim_evidence_id, parse_country_market_claim_payload,
    project_country_market_claim,
)
from .research_desk import (
    CountryMarketEvidenceBundle, TIAResearchDeskInputIssue, TIAResearchDeskPlan,
    build_tia_research_desk_plan, TIAResearchDeskInputs,
    TIAResearchDeskInputsProvider, TIAResearchDeskService,
)
from .country_intelligence import (
    CountryIntelligenceDiscoveryIntent, CountryIntelligenceDiscoveryPlan,
    CountrySourceCoverageCell, CountrySourceDiscoveryTarget, UnmappedCountrySourceLead,
    CountryIntelligenceQueryHandoff, build_country_intelligence_discovery_plan,
    build_country_intelligence_query_handoff,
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
    "D03ClaimFindingError", "TradeClaimDraft", "build_d03_trade_claim_finding",
    "create_d03_trade_claim_finding",
    "CandidateSeed", "DiscoveryCandidate", "DiscoveryCandidateStatus",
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
    "build_group_search_request", "build_group_exploratory_search_request",
    "CountryDeskSearchFailure", "CountryDeskSearchLead", "CountryDeskSearchResult",
    "CountryDeskSearchCoverage", "CountryDeskSearchExecution", "execute_country_desk_search",
    "execute_country_desk_search_governed", "execute_group_search_request_governed",
    "project_country_desk_search_response",
    "ProviderContract", "ProviderKind", "ProviderRegistration",
    "ProviderRegistryError", "TIAProviderRegistry",

    "AdaptiveCountryMapIntent", "AdaptiveCountryResearchMap", "CountryLocalizedName",
    "CountryMarketSignal", "CountryResearchCandidate", "ExplicitCountryConstraint",
    "build_adaptive_country_research_map", "build_country_desk_roles",
    "COUNTRY_MARKET_ROLE_CLAIM_TYPE", "CountryMarketEvidenceClaim",
    "country_market_claim_evidence_id", "parse_country_market_claim_payload",
    "project_country_market_claim",
    "CountryMarketEvidenceBundle", "TIAResearchDeskInputIssue", "TIAResearchDeskPlan",
    "build_tia_research_desk_plan",
    "TIAResearchDeskInputs", "TIAResearchDeskInputsProvider", "TIAResearchDeskService",
    "CountryIntelligenceDiscoveryIntent", "CountryIntelligenceDiscoveryPlan",
    "CountrySourceCoverageCell", "CountrySourceDiscoveryTarget", "UnmappedCountrySourceLead",
    "CountryIntelligenceQueryHandoff", "build_country_intelligence_discovery_plan",
    "build_country_intelligence_query_handoff",
]
from .research_desk_inputs import (
    TIAResearchDeskReferenceData,
    TIAResearchDeskReferenceDataProvider,
    D03BackedTIAResearchDeskInputsProvider,
)
__all__ += [
    "TIAResearchDeskReferenceData",
    "TIAResearchDeskReferenceDataProvider",
    "D03BackedTIAResearchDeskInputsProvider",
]

from .reference_data import (
    SnapshotTIAResearchDeskReferenceDataProvider,
    TIAProductResearchReference, TIAReferenceCountry,
    TIAResearchReferenceResolutionError, TIAResearchReferenceSnapshot,
)
__all__ += [
    "SnapshotTIAResearchDeskReferenceDataProvider",
    "TIAProductResearchReference", "TIAReferenceCountry",
    "TIAResearchReferenceResolutionError", "TIAResearchReferenceSnapshot",
]

from .research_run_coverage import (
    TIAResearchProviderAttempt, TIAResearchRunCoverage,
    TIAResearchRunCoverageConflict, TIAResearchRunCoverageError,
    TIAResearchRunCoverageNotFound, TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS,
    SQLiteTIAResearchRunCoverageRepository, PostgreSQLTIAResearchRunCoverageRepository,
    idempotency_digest,
)
__all__ += [
    "TIAResearchProviderAttempt", "TIAResearchRunCoverage",
    "TIAResearchRunCoverageConflict", "TIAResearchRunCoverageError",
    "TIAResearchRunCoverageNotFound", "TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS",
    "SQLiteTIAResearchRunCoverageRepository", "PostgreSQLTIAResearchRunCoverageRepository",
    "idempotency_digest",
]
