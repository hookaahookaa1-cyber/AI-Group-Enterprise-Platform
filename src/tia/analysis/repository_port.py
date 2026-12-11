"""Provider-neutral repository contract and errors for TIA commercial analyses."""
from __future__ import annotations
from typing import Protocol, runtime_checkable
from .records import CommercialAnalysisRecord

class CommercialAnalysisRepositoryError(RuntimeError):
    """Base persistence error for commercial analysis records."""

class CommercialAnalysisAlreadyExists(CommercialAnalysisRepositoryError):
    pass

class CommercialAnalysisNotFound(CommercialAnalysisRepositoryError):
    pass

@runtime_checkable
class CommercialAnalysisRepository(Protocol):
    def add(self, item: CommercialAnalysisRecord) -> CommercialAnalysisRecord: ...
    def get_for_business(self, analysis_id: str, *, business_id: str) -> CommercialAnalysisRecord: ...
    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 100) -> tuple[CommercialAnalysisRecord, ...]: ...
