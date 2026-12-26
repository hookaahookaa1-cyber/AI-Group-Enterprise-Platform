"""TIA discovery ingestion public interface."""

from .ingestion import DiscoveryIngestionError, DiscoveryIngestionService, DiscoveryRunResult
from .models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from .ports import DiscoveryAdapter
from .country_intelligence import (
    CountryIntelligenceDiscoveryIntent, CountryIntelligenceDiscoveryPlan,
    CountrySourceCoverageCell, CountrySourceDiscoveryTarget, UnmappedCountrySourceLead,
    CountryIntelligenceQueryHandoff, build_country_intelligence_discovery_plan,
    build_country_intelligence_query_handoff,
)
from .country_evidence import (
    COUNTRY_MARKET_ROLE_CLAIM_TYPE, CountryMarketEvidenceClaim,
    project_country_market_claim,
)
from .country_map import (
    AdaptiveCountryMapIntent, AdaptiveCountryResearchMap, CountryLocalizedName, CountryMarketSignal,
    CountryResearchCandidate, ExplicitCountryConstraint, build_adaptive_country_research_map,
    build_country_desk_roles,
)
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
    "CandidateSeed", "DiscoveryCandidate", "DiscoveryCandidateStatus",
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
    "COUNTRY_MARKET_ROLE_CLAIM_TYPE", "CountryMarketEvidenceClaim", "project_country_market_claim",
    "CountryIntelligenceDiscoveryIntent", "CountryIntelligenceDiscoveryPlan",
    "CountrySourceCoverageCell", "CountrySourceDiscoveryTarget", "UnmappedCountrySourceLead",
    "CountryIntelligenceQueryHandoff", "build_country_intelligence_discovery_plan",
    "build_country_intelligence_query_handoff",
    "AdaptiveCountryMapIntent", "AdaptiveCountryResearchMap", "CountryLocalizedName", "CountryMarketSignal",
    "build_country_desk_roles",
    "CountryResearchCandidate", "ExplicitCountryConstraint", "build_adaptive_country_research_map",
    "ProviderContract", "ProviderKind", "ProviderRegistration",
    "ProviderRegistryError", "TIAProviderRegistry",
]
