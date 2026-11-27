"""Immutable operational report snapshots with traceable source references."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from group_foundation.models import Scope


class ReportType(StrEnum):
    TASK_STATUS = "task_status"
    MEETING_SUMMARY = "meeting_summary"
    PERFORMANCE = "performance"
    EXECUTIVE = "executive"


class ReportStatus(StrEnum):
    DRAFT = "draft"
    REVIEWED = "reviewed"
    ARCHIVED = "archived"


@dataclass(frozen=True, slots=True)
class ReportTransitionRecord:
    report_id: str
    from_status: ReportStatus
    to_status: ReportStatus
    actor_id: str
    occurred_at: str
    reason: str = ""


@dataclass(frozen=True, slots=True)
class OperationalReport:
    report_id: str
    scope: Scope
    report_type: ReportType
    title: str
    period_start: str
    period_end: str
    prepared_by: str
    generated_at: str
    summary: str
    findings: tuple[str, ...] = field(default_factory=tuple)
    recommendations: tuple[str, ...] = field(default_factory=tuple)
    source_refs: tuple[str, ...] = field(default_factory=tuple)
    quality_notes: tuple[str, ...] = field(default_factory=tuple)
    status: ReportStatus = ReportStatus.DRAFT
    version: int = 1
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    history: tuple[ReportTransitionRecord, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        for name in ("report_id", "title", "period_start", "period_end", "prepared_by", "generated_at", "summary"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Group scope is required")
        for name in ("findings", "recommendations", "source_refs", "quality_notes"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
        if len(set(self.source_refs)) != len(self.source_refs):
            raise ValueError("Report source references must be unique")
        if self.version < 1:
            raise ValueError("Report version must be positive")
