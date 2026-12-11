"""Provider-neutral repository contract for versioned operational assessments."""
from __future__ import annotations
from typing import Protocol, runtime_checkable
from .operational_records import OperationalAssessmentRecord

class OperationalAssessmentRepositoryError(RuntimeError):
    """Base persistence error for operational assessment history."""
class OperationalAssessmentAlreadyExists(OperationalAssessmentRepositoryError):
    pass

@runtime_checkable
class OperationalAssessmentRepository(Protocol):
    def add(self, item: OperationalAssessmentRecord) -> OperationalAssessmentRecord: ...
    def latest_for_request(self, request_id: str, *, business_id: str) -> OperationalAssessmentRecord | None: ...
    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 100) -> tuple[OperationalAssessmentRecord, ...]: ...
