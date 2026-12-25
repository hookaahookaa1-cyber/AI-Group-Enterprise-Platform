"""Append-only persistence contract for TIA↔D03 receipt bindings."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .d03_receipt_binding import TIAEvidenceD03ReceiptBinding


class TIAEvidenceD03ReceiptBindingRepositoryError(RuntimeError):
    """Base persistence error for TIA↔D03 receipt bindings."""


class TIAEvidenceD03ReceiptBindingAlreadyExists(TIAEvidenceD03ReceiptBindingRepositoryError):
    """A binding identifier already exists."""


@runtime_checkable
class TIAEvidenceD03ReceiptBindingRepository(Protocol):
    """Caller-transaction-owned, append-only cross-domain binding store."""

    def add(self, item: TIAEvidenceD03ReceiptBinding) -> TIAEvidenceD03ReceiptBinding: ...

    def list_for_tia_evidence(
        self, tia_evidence_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[TIAEvidenceD03ReceiptBinding, ...]: ...

    def list_for_business(
        self, *, business_id: str, limit: int = 500,
    ) -> tuple[TIAEvidenceD03ReceiptBinding, ...]: ...
