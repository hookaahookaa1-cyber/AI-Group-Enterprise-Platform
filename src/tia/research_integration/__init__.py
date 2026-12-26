"""TIA-side contracts for the governed D03 Research integration.

This package owns only TIA linkage and consumer-side contracts. It does not
implement D03 persistence, authorization, source policy, or evidence capture.
"""
from .contracts import (
    D03EvidenceStatus,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
    ResearchSourceReference,
    ResearchProjectReference,
    ResearchEvidenceReference,
    ResearchFindingReference,
    SourceCoverageQuery,
)
from .coverage_assessment import (
    SourceCoverageEvidence,
    TIAResearchCoverageAssessment,
    TIAResearchCoverageEvidenceReader,
    TIAResearchCoverageReadError,
)
from .planner import (
    ResearchCoverageRequirement,
    ResearchCoverageState,
    ResearchGeographyRole,
    TIAResearchCoveragePlanBuilder,
    TIAResearchPlanDraft,
)
from .layered_plan import (
    ResearchLayer,
    ResearchLayerTask,
    ResearchTaskDisposition,
    TIALayeredResearchPlanBuilder,
    TIALayeredResearchPlanDraft,
)
from .link_models import ResearchProjectLink
from .link_repository_port import ResearchProjectLinkConflict, ResearchProjectLinkRepository, ResearchProjectLinkRepositoryError
from .link_repository import SQLiteResearchProjectLinkRepository
from .postgres_link_repository import TIA_D03_LINK_POSTGRES_MIGRATIONS, PostgreSQLResearchProjectLinkRepository

__all__ = [
    "D03EvidenceStatus",
    "SourceCoverageEvidence",
    "TIAResearchCoverageAssessment",
    "TIAResearchCoverageEvidenceReader",
    "TIAResearchCoverageReadError",
    "ResearchCoverageRequirement", "ResearchCoverageState",
    "ResearchGeographyRole", "TIAResearchCoveragePlanBuilder", "TIAResearchPlanDraft",
    "ResearchLayer", "ResearchLayerTask", "ResearchTaskDisposition",
    "TIALayeredResearchPlanBuilder", "TIALayeredResearchPlanDraft",
    "ResearchReadOutcome",
    "ResearchReadPage",
    "ResearchProjectLink",
    "ResearchSourceMetadata",
    "ResearchSourceReference",
    "ResearchProjectReference",
    "ResearchEvidenceReference",
    "ResearchFindingReference",
    "SourceCoverageQuery",
    "ResearchProjectLinkConflict", "ResearchProjectLinkRepository",
    "ResearchProjectLinkRepositoryError", "SQLiteResearchProjectLinkRepository",
    "PostgreSQLResearchProjectLinkRepository", "TIA_D03_LINK_POSTGRES_MIGRATIONS",
]

from .d03_adapter import D03ResearchAdapterError, D03ResearchApplicationServiceAdapter
__all__ += ["D03ResearchAdapterError", "D03ResearchApplicationServiceAdapter"]

from .discovery_evidence import (
    DiscoveryEvidenceLink,
    DiscoveryEvidenceLinkError,
    link_discovery_candidates_to_d03_evidence,
)
__all__ += [
    "DiscoveryEvidenceLink",
    "DiscoveryEvidenceLinkError",
    "link_discovery_candidates_to_d03_evidence",
]

from .capability_evidence import (
    CapabilityEvidenceLinkError,
    CapabilityEvidenceProvenanceLink,
    CapabilityEvidenceSourceLink,
    link_capability_assertion_to_d03_evidence,
)
__all__ += [
    "CapabilityEvidenceLinkError",
    "CapabilityEvidenceProvenanceLink",
    "CapabilityEvidenceSourceLink",
    "link_capability_assertion_to_d03_evidence",
]

from .intake_evidence import (
    IntakeEvidenceLinkError,
    IntakeSignalProvenancePacket,
    IntakeSourceEvidenceLink,
    link_intake_signal_to_d03_evidence,
)
__all__ += [
    "IntakeEvidenceLinkError",
    "IntakeSignalProvenancePacket",
    "IntakeSourceEvidenceLink",
    "link_intake_signal_to_d03_evidence",
]

from .source_retrieval_contracts import (
    ApprovedSourceRetrievalMetadata,
    AutomatedHTTPRetrievalProfileV1,
    RetrievalModeDisposition,
    classify_retrieval_mode,
    require_automated_fetch_authorization,
)
__all__ += [
    "ApprovedSourceRetrievalMetadata",
    "AutomatedHTTPRetrievalProfileV1",
    "RetrievalModeDisposition",
    "classify_retrieval_mode",
    "require_automated_fetch_authorization",
]
