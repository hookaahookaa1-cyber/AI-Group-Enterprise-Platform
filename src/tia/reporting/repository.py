"""Provider-neutral TIA report repository contract and errors."""
from __future__ import annotations
from typing import Protocol, runtime_checkable
from .models import TIAReport

class TIAReportRepositoryError(RuntimeError):
    """Base persistence error for generated TIA reports."""
class TIAReportAlreadyExists(TIAReportRepositoryError):
    pass
class TIAReportNotFound(TIAReportRepositoryError):
    pass

@runtime_checkable
class TIAReportRepository(Protocol):
    def add(self, item: TIAReport) -> TIAReport: ...
    def get_for_business(self, report_id: str, *, business_id: str) -> TIAReport: ...
    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 100) -> tuple[TIAReport, ...]: ...
