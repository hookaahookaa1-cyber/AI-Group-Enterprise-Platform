"""Immutable task records for Group-wide task/assignment management."""

from __future__ import annotations

from dataclasses import dataclass, field

from group_foundation.models import AssignmentStatus, Scope


@dataclass(frozen=True, slots=True)
class TaskTransitionRecord:
    task_id: str
    from_status: AssignmentStatus
    to_status: AssignmentStatus
    actor_id: str
    occurred_at: str
    reason: str = ""
    approval_request_id: str | None = None


@dataclass(frozen=True, slots=True)
class TaskRecord:
    """A Group task distinct from an employee's Job/Role Assignment."""

    task_id: str
    scope: Scope
    title: str
    created_by: str
    description: str = ""
    assignee_id: str | None = None
    status: AssignmentStatus = AssignmentStatus.DRAFT
    due_at: str | None = None
    approval_request_id: str | None = None
    version: int = 1
    created_at: str = ""
    updated_at: str = ""
    history: tuple[TaskTransitionRecord, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        for field_name in ("task_id", "title", "created_by"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Group scope is required")
        if self.assignee_id is not None and not self.assignee_id.strip():
            raise ValueError("assignee_id must be non-empty when provided")
        if self.version < 1:
            raise ValueError("Task version must be positive")
        if self.status == AssignmentStatus.PENDING_APPROVAL and not self.approval_request_id:
            raise ValueError("Pending approval tasks require an approval request reference")
