"""Source provenance and manually reviewable claim evidence records."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from group_foundation.models import Scope


class EvidencePolarity(str, Enum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    NEUTRAL = "neutral"


class EvidenceClassification(str, Enum):
    CONFIRMED = "confirmed"
    CORROBORATED = "corroborated"
    UNVERIFIED = "unverified"
    CONFLICTING = "conflicting"
    OUTDATED = "outdated"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class EvidenceItem:
    evidence_id: str
    scope: Scope
    subject_type: str
    subject_id: str
    claim_key: str
    source_url: str
    source_name: str
    collected_at: str
    observation: str
    polarity: EvidencePolarity = EvidencePolarity.NEUTRAL
    source_published_at: str | None = None
    source_context: str = ""

    def __post_init__(self) -> None:
        for name in (
            "evidence_id", "subject_type", "subject_id", "claim_key",
            "source_url", "source_name", "collected_at", "observation",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not self.source_url.startswith(("https://", "http://")):
            raise ValueError("source_url must be an HTTP(S) URL")
        if not isinstance(self.polarity, EvidencePolarity):
            raise ValueError("polarity must be an EvidencePolarity")


@dataclass(frozen=True, slots=True)
class ClaimAssessment:
    assessment_id: str
    scope: Scope
    subject_type: str
    subject_id: str
    claim_key: str
    classification: EvidenceClassification
    evidence_ids: tuple[str, ...]
    rationale: str
    assessed_by: str
    assessed_at: str

    def __post_init__(self) -> None:
        for name in (
            "assessment_id", "subject_type", "subject_id", "claim_key",
            "rationale", "assessed_by", "assessed_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.classification, EvidenceClassification):
            raise ValueError("classification must be an EvidenceClassification")
        if not self.evidence_ids or any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("At least one evidence reference is required")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("Evidence references must be unique")
