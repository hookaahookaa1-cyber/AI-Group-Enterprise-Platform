"""Public WP-5 pure provenance value objects."""

from .models import (
    AnalysisInputEvidenceLink,
    AnalysisInputKind,
    AnalysisInputProvenance,
    AnalysisInputValueState,
    DiscoveryIdentityLink,
    DiscoveryIdentityLinkState,
    DiscoveryMatchMethod,
    FieldMappingState,
    OfferFactEvidenceLink,
    OfferFactKey,
    ReportLineageLink,
    ReportSourceRecordKind,
)

__all__ = [
    "AnalysisInputEvidenceLink",
    "AnalysisInputKind",
    "AnalysisInputProvenance",
    "AnalysisInputValueState",
    "DiscoveryIdentityLink",
    "DiscoveryIdentityLinkState",
    "DiscoveryMatchMethod",
    "FieldMappingState",
    "OfferFactEvidenceLink",
    "OfferFactKey",
    "ReportLineageLink",
    "ReportSourceRecordKind",
]


from .validation import (
    ProvenanceReferenceError,
    validate_analysis_input_provenance,
    validate_analysis_input_evidence_link,
    validate_analysis_input_evidence_bindings,
    validate_analysis_provenance_coverage,
    validate_offer_evidence_coverage,
    validate_report_lineage_coverage,
    validate_discovery_identity_link,
    validate_offer_fact_evidence_link,
    validate_report_lineage_link,
)

__all__ += [
    "ProvenanceReferenceError",
    "validate_analysis_input_provenance",
    "validate_analysis_input_evidence_link",
    "validate_analysis_input_evidence_bindings",
    "validate_analysis_provenance_coverage",
    "validate_offer_evidence_coverage",
    "validate_report_lineage_coverage",
    "validate_discovery_identity_link",
    "validate_offer_fact_evidence_link",
    "validate_report_lineage_link",
]

from .repository import (
    OfferFactEvidenceLinkAlreadyExists,
    OfferFactEvidenceLinkNotFound,
    OfferFactEvidenceLinkRepository,
    OfferFactEvidenceLinkRepositoryError,
)
from .postgres_repository import (
    OFFER_FACT_EVIDENCE_POSTGRES_MIGRATIONS,
    PostgreSQLOfferFactEvidenceLinkRepository,
)
from .sqlite_repository import SQLiteOfferFactEvidenceLinkRepository

__all__ += [
    "OfferFactEvidenceLinkAlreadyExists",
    "OfferFactEvidenceLinkNotFound",
    "OfferFactEvidenceLinkRepository",
    "OfferFactEvidenceLinkRepositoryError",
    "OFFER_FACT_EVIDENCE_POSTGRES_MIGRATIONS",
    "PostgreSQLOfferFactEvidenceLinkRepository",
    "SQLiteOfferFactEvidenceLinkRepository",
]

from .repository import (
    AnalysisInputEvidenceLinkAlreadyExists,
    AnalysisInputEvidenceLinkRepository,
)
from .postgres_repository import (
    ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS,
    PostgreSQLAnalysisInputEvidenceLinkRepository,
)
from .sqlite_repository import SQLiteAnalysisInputEvidenceLinkRepository

__all__ += [
    "AnalysisInputEvidenceLinkAlreadyExists",
    "AnalysisInputEvidenceLinkRepository",
    "ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS",
    "PostgreSQLAnalysisInputEvidenceLinkRepository",
    "SQLiteAnalysisInputEvidenceLinkRepository",
]

from .d03_receipt_binding import (
    TIAEvidenceD03ReceiptBinding,
    TIAEvidenceD03ReceiptBindingError,
    build_tia_evidence_d03_receipt_binding,
)

__all__ += [
    "TIAEvidenceD03ReceiptBinding",
    "TIAEvidenceD03ReceiptBindingError",
    "build_tia_evidence_d03_receipt_binding",
]

from .d03_receipt_binding_codec import (
    dump_tia_evidence_d03_receipt_binding,
    load_tia_evidence_d03_receipt_binding,
)
from .d03_receipt_binding_repository import (
    TIAEvidenceD03ReceiptBindingAlreadyExists,
    TIAEvidenceD03ReceiptBindingRepository,
    TIAEvidenceD03ReceiptBindingRepositoryError,
)
from .postgres_d03_receipt_binding_repository import (
    TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS,
    PostgreSQLTIAEvidenceD03ReceiptBindingRepository,
)
from .sqlite_d03_receipt_binding_repository import (
    SQLiteTIAEvidenceD03ReceiptBindingRepository,
)

__all__ += [
    "dump_tia_evidence_d03_receipt_binding",
    "load_tia_evidence_d03_receipt_binding",
    "TIAEvidenceD03ReceiptBindingAlreadyExists",
    "TIAEvidenceD03ReceiptBindingRepository",
    "TIAEvidenceD03ReceiptBindingRepositoryError",
    "TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS",
    "PostgreSQLTIAEvidenceD03ReceiptBindingRepository",
    "SQLiteTIAEvidenceD03ReceiptBindingRepository",
]

from .d03_receipt_binding_service import (
    TIAEvidenceD03ReceiptBindingReadError,
    TIAEvidenceD03ReceiptBindingReadService,
)

__all__ += [
    "TIAEvidenceD03ReceiptBindingReadError",
    "TIAEvidenceD03ReceiptBindingReadService",
]
