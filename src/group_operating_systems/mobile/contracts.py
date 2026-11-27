"""Transport-neutral contracts for mobile-first executive operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class CommandSource(StrEnum):
    TELEGRAM = "telegram"
    MOBILE_WEB = "mobile_web"
    INTERNAL = "internal"


class CommandStatus(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"
    DUPLICATE = "duplicate"


@dataclass(frozen=True, slots=True)
class MobileCommand:
    command_id: str
    source: CommandSource
    paired_actor_ref: str
    command_name: str
    idempotency_key: str
    correlation_id: str
    received_at: str
    business_id: str | None = None
    arguments: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        for name in ("command_id", "paired_actor_ref", "command_name", "idempotency_key", "correlation_id", "received_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.arguments, tuple) or any(not isinstance(value, str) for value in self.arguments):
            raise ValueError("arguments must be a tuple of strings")


@dataclass(frozen=True, slots=True)
class CommandResult:
    command_id: str
    status: CommandStatus
    response_summary: str
    completed_at: str
    task_ref: str | None = None
    approval_ref: str | None = None
    audit_ref: str | None = None


@dataclass(frozen=True, slots=True)
class MobileDashboardSnapshot:
    group_id: str
    generated_at: str
    open_tasks: int
    overdue_tasks: int
    pending_approvals: int
    active_incidents: int
    recent_report_refs: tuple[str, ...] = field(default_factory=tuple)
    business_id: str | None = None
    data_quality_notes: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.group_id, str) or not self.group_id.strip() or not isinstance(self.generated_at, str) or not self.generated_at.strip():
            raise ValueError("group_id and generated_at are required")
        for name in ("open_tasks", "overdue_tasks", "pending_approvals", "active_incidents"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
