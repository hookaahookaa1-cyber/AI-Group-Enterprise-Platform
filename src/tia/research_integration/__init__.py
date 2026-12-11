"""TIA-side contracts for the governed D03 Research integration.

This package owns only TIA linkage and consumer-side contracts. It does not
implement D03 persistence, authorization, source policy, or evidence capture.
"""
from .contracts import (
    D03EvidenceStatus,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
    ResearchProjectReference,
    ResearchEvidenceReference,
    SourceCoverageQuery,
)
from .link_repository import (
    ResearchProjectLink,
    ResearchProjectLinkConflict,
    SQLiteResearchProjectLinkRepository,
)

__all__ = [
    "D03EvidenceStatus",
    "ResearchReadOutcome",
    "ResearchReadPage",
    "ResearchProjectLink",
    "ResearchSourceMetadata",
    "ResearchProjectReference",
    "ResearchEvidenceReference",
    "SourceCoverageQuery",
    "ResearchProjectLinkConflict",
    "SQLiteResearchProjectLinkRepository",
]

from .d03_adapter import D03ResearchAdapterError, D03ResearchApplicationServiceAdapter
__all__ += ["D03ResearchAdapterError", "D03ResearchApplicationServiceAdapter"]
