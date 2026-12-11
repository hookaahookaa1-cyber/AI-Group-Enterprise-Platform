"""TIA source evidence and claim assessment public interface."""

from .models import (
    ClaimAssessment, EvidenceClassification, EvidenceItem, EvidencePolarity,
)
from .repository import (
    EvidenceAlreadyExists, EvidenceNotFound, TIAEvidenceRepository,
    TIAEvidenceRepositoryError,
)
from .sqlite_repository import SQLiteTIAEvidenceRepository
from .postgres_repository import (
    TIA_EVIDENCE_POSTGRES_MIGRATIONS, PostgreSQLTIAEvidenceRepository,
)

__all__ = [
    "ClaimAssessment", "EvidenceClassification", "EvidenceItem", "EvidencePolarity",
    "TIAEvidenceRepository", "TIAEvidenceRepositoryError",
    "SQLiteTIAEvidenceRepository", "PostgreSQLTIAEvidenceRepository",
    "TIA_EVIDENCE_POSTGRES_MIGRATIONS",
    "EvidenceAlreadyExists", "EvidenceNotFound",
]
