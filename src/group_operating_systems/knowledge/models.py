"""Knowledge metadata records; document bytes remain in a separate storage adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from group_foundation.models import Scope


class KnowledgeStatus(StrEnum):
    DRAFT = "draft"
    REVIEWED = "reviewed"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"


@dataclass(frozen=True, slots=True)
class KnowledgeTransitionRecord:
    record_id: str
    from_status: KnowledgeStatus
    to_status: KnowledgeStatus
    actor_id: str
    occurred_at: str
    reason: str = ""
    evidence_refs: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class KnowledgeRecord:
    record_id: str
    scope: Scope
    title: str
    category: str
    owner_id: str
    summary: str = ""
    source_refs: tuple[str, ...] = field(default_factory=tuple)
    evidence_refs: tuple[str, ...] = field(default_factory=tuple)
    tags: tuple[str, ...] = field(default_factory=tuple)
    status: KnowledgeStatus = KnowledgeStatus.DRAFT
    version: int = 1
    created_at: str = ""
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    replacement_record_id: str | None = None
    history: tuple[KnowledgeTransitionRecord, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        for name in ("record_id", "title", "category", "owner_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Group scope is required")
        if self.version < 1:
            raise ValueError("Knowledge record version must be positive")
        for name in ("source_refs", "evidence_refs", "tags"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("Evidence references must be unique")
        if len(set(self.source_refs)) != len(self.source_refs):
            raise ValueError("Source references must be unique")
