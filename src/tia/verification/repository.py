"""Provider-neutral repository contract for TIA criterion-level verification checks."""
from __future__ import annotations
from typing import Protocol, runtime_checkable
from .models import VerificationCheck

class VerificationRepositoryError(RuntimeError):
    """Base persistence error for criterion-level verification checks."""
class VerificationAlreadyExists(VerificationRepositoryError):
    pass

@runtime_checkable
class VerificationRepository(Protocol):
    def add(self, item: VerificationCheck) -> VerificationCheck: ...
    def list_for_counterparty(self, counterparty_id: str, *, business_id: str, limit: int = 200) -> tuple[VerificationCheck, ...]: ...
