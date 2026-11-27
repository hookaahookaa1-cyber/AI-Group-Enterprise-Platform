"""Immutable meeting, attendance and outcome reference records."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from group_foundation.models import Scope


class MeetingStatus(StrEnum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class MeetingTransitionRecord:
    meeting_id: str
    from_status: MeetingStatus
    to_status: MeetingStatus
    actor_id: str
    occurred_at: str
    reason: str = ""


@dataclass(frozen=True, slots=True)
class MeetingRecord:
    meeting_id: str
    scope: Scope
    title: str
    organizer_id: str
    scheduled_at: str
    participants: tuple[str, ...] = field(default_factory=tuple)
    agenda: tuple[str, ...] = field(default_factory=tuple)
    status: MeetingStatus = MeetingStatus.SCHEDULED
    started_at: str | None = None
    completed_at: str | None = None
    minutes: str = ""
    task_refs: tuple[str, ...] = field(default_factory=tuple)
    decision_refs: tuple[str, ...] = field(default_factory=tuple)
    version: int = 1
    history: tuple[MeetingTransitionRecord, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        for name in ("meeting_id", "title", "organizer_id", "scheduled_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Group scope is required")
        if self.version < 1:
            raise ValueError("Meeting version must be positive")
        for name in ("participants", "agenda", "task_refs", "decision_refs"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
        if len(set(self.participants)) != len(self.participants):
            raise ValueError("Meeting participants must be unique")
