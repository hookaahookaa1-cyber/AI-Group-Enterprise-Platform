"""Driver-independent TIA evidence-association repository contract and errors."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import ClaimAssessment, EvidenceItem


class TIAEvidenceRepositoryError(RuntimeError):
    """Base persistence error for TIA-owned evidence associations."""


class EvidenceAlreadyExists(TIAEvidenceRepositoryError):
    """An evidence or claim-assessment identifier already exists."""


class EvidenceNotFound(TIAEvidenceRepositoryError):
    """Evidence is not available in the requested Business/claim scope."""


@runtime_checkable
class TIAEvidenceRepository(Protocol):
    """Caller-transaction-owned TIA evidence association contract."""

    def add_evidence(self, item: EvidenceItem) -> EvidenceItem: ...
    def add_assessment(self, item: ClaimAssessment) -> ClaimAssessment: ...
    def get_evidence(self, evidence_id: str, *, business_id: str) -> EvidenceItem: ...
    def get_assessment(self, assessment_id: str, *, business_id: str) -> ClaimAssessment: ...
    def list_for_subject(
        self, subject_id: str, *, business_id: str,
        subject_type: str = "counterparty", limit: int = 200,
    ) -> tuple[EvidenceItem, ...]: ...
    def list_assessments_for_subject(
        self, *, business_id: str, subject_type: str, subject_id: str,
        limit: int = 100,
    ) -> tuple[ClaimAssessment, ...]: ...
    def list_assessments(
        self, *, business_id: str, subject_type: str, subject_id: str,
        claim_key: str, limit: int = 100,
    ) -> tuple[ClaimAssessment, ...]: ...
