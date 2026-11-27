"""Evidence-linked verification checks; no automatic legal/eligibility conclusions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from group_foundation.models import Scope


class VerificationOutcome(str, Enum):
    CONFIRMED = "confirmed"
    NOT_CONFIRMED = "not_confirmed"
    INCONCLUSIVE = "inconclusive"
    CONFLICTING = "conflicting"
    OUTDATED = "outdated"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class VerificationCheck:
    check_id: str
    scope: Scope
    counterparty_id: str
    criterion_key: str
    outcome: VerificationOutcome
    evidence_ids: tuple[str, ...]
    rationale: str
    reviewed_by: str
    reviewed_at: str

    def __post_init__(self) -> None:
        for name in (
            "check_id", "counterparty_id", "criterion_key",
            "rationale", "reviewed_by", "reviewed_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.outcome, VerificationOutcome):
            raise ValueError("outcome must be a VerificationOutcome")
        if not self.evidence_ids or any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("At least one evidence reference is required")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("Evidence references must be unique")
