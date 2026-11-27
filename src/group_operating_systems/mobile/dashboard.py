"""Mobile dashboard read-model builder from authorized source snapshots."""

from __future__ import annotations

from datetime import datetime

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.tasks.models import TaskRecord

from .contracts import MobileDashboardSnapshot


def _instant(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Timestamp must include timezone")
    return parsed


class MobileDashboardBuilder:
    """Builds a compact dashboard projection; callers must authorize source reads."""

    @staticmethod
    def build(
        tasks: tuple[TaskRecord, ...] | list[TaskRecord],
        *,
        scope: Scope,
        generated_at: str,
        as_of: str,
        pending_approvals: int,
        active_incidents: int,
        recent_report_refs: tuple[str, ...] = (),
    ) -> MobileDashboardSnapshot:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        now = _instant(as_of)
        _instant(generated_at)
        if not isinstance(tasks, (tuple, list)) or any(not isinstance(task, TaskRecord) for task in tasks):
            raise TypeError("tasks must be a tuple or list of TaskRecord")
        if any(task.scope != scope for task in tasks):
            raise ValueError("Dashboard task inputs must match the exact requested scope")
        for name, value in (("pending_approvals", pending_approvals), ("active_incidents", active_incidents)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if not isinstance(recent_report_refs, tuple) or any(
            not isinstance(ref, str) or not ref.strip() for ref in recent_report_refs
        ):
            raise ValueError("recent_report_refs must be a tuple of non-empty references")

        open_tasks = 0
        overdue_tasks = 0
        quality_notes: list[str] = []
        for task in tasks:
            status = AssignmentStatus(task.status)
            if status in {AssignmentStatus.COMPLETED, AssignmentStatus.CANCELLED}:
                continue
            open_tasks += 1
            if task.due_at is None:
                continue
            try:
                if _instant(task.due_at) < now:
                    overdue_tasks += 1
            except (TypeError, ValueError):
                quality_notes.append(f"invalid_due_at:{task.task_id}")

        return MobileDashboardSnapshot(
            group_id=scope.group_id,
            business_id=scope.business_id,
            generated_at=generated_at,
            open_tasks=open_tasks,
            overdue_tasks=overdue_tasks,
            pending_approvals=pending_approvals,
            active_incidents=active_incidents,
            recent_report_refs=recent_report_refs,
            data_quality_notes=tuple(sorted(quality_notes)),
        )
