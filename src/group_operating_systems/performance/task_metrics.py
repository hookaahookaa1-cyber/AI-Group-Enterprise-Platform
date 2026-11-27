"""Evidence-based task performance calculations without invented targets."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.tasks.models import TaskRecord


def _parse_instant(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("timestamp is required")
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


@dataclass(frozen=True, slots=True)
class TaskPerformanceSnapshot:
    scope: Scope
    period_start: str
    period_end: str
    as_of: str
    total_tasks: int
    completed_tasks: int
    cancelled_tasks: int
    open_tasks: int
    blocked_tasks: int
    overdue_open_tasks: int
    completed_with_due_date: int
    on_time_completed_tasks: int
    completion_rate: float | None
    on_time_rate: float | None
    source_task_ids: tuple[str, ...]
    quality_notes: tuple[str, ...]


class TaskPerformanceCalculator:
    """Calculate observed metrics; this component does not rate people or set targets.

    The denominator for completion rate is tasks created in the reporting period
    excluding cancelled tasks. The denominator for on-time rate is completed
    tasks in that period with a valid due date and recorded completion transition.
    """

    @classmethod
    def calculate(
        cls,
        tasks: tuple[TaskRecord, ...] | list[TaskRecord],
        *,
        scope: Scope,
        period_start: str,
        period_end: str,
        as_of: str,
    ) -> TaskPerformanceSnapshot:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        start = _parse_instant(period_start)
        end = _parse_instant(period_end)
        now = _parse_instant(as_of)
        if end <= start:
            raise ValueError("period_end must be later than period_start")
        if not isinstance(tasks, (tuple, list)):
            raise TypeError("tasks must be a tuple or list of TaskRecord")
        if any(not isinstance(task, TaskRecord) for task in tasks):
            raise TypeError("all task values must be TaskRecord instances")
        if any(task.scope != scope for task in tasks):
            raise ValueError("Input tasks must all belong to the exact requested scope")

        selected: list[TaskRecord] = []
        notes: dict[str, int] = {}
        for task in tasks:
            try:
                created = _parse_instant(task.created_at)
            except (TypeError, ValueError):
                notes["missing_or_invalid_created_at"] = notes.get("missing_or_invalid_created_at", 0) + 1
                continue
            if start <= created < end:
                selected.append(task)

        total = len(selected)
        completed = sum(AssignmentStatus(t.status) == AssignmentStatus.COMPLETED for t in selected)
        cancelled = sum(AssignmentStatus(t.status) == AssignmentStatus.CANCELLED for t in selected)
        blocked = sum(AssignmentStatus(t.status) == AssignmentStatus.BLOCKED for t in selected)
        open_count = total - completed - cancelled
        overdue_open = 0
        completed_with_due = 0
        on_time = 0

        for task in selected:
            status = AssignmentStatus(task.status)
            due = None
            if task.due_at:
                try:
                    due = _parse_instant(task.due_at)
                except (TypeError, ValueError):
                    notes["invalid_due_at"] = notes.get("invalid_due_at", 0) + 1
            if status not in {AssignmentStatus.COMPLETED, AssignmentStatus.CANCELLED} and due and due < now:
                overdue_open += 1
            if status == AssignmentStatus.COMPLETED:
                if due is None:
                    notes["completed_without_valid_due_date"] = notes.get("completed_without_valid_due_date", 0) + 1
                    continue
                completion = None
                for entry in reversed(task.history):
                    if AssignmentStatus(entry.to_status) == AssignmentStatus.COMPLETED:
                        try:
                            completion = _parse_instant(entry.occurred_at)
                        except (TypeError, ValueError):
                            notes["invalid_completion_timestamp"] = notes.get("invalid_completion_timestamp", 0) + 1
                        break
                if completion is None:
                    notes["completed_without_recorded_transition"] = notes.get("completed_without_recorded_transition", 0) + 1
                    continue
                completed_with_due += 1
                if completion <= due:
                    on_time += 1

        completion_denominator = total - cancelled
        completion_rate = (
            completed / completion_denominator if completion_denominator else None
        )
        on_time_rate = on_time / completed_with_due if completed_with_due else None
        return TaskPerformanceSnapshot(
            scope=scope,
            period_start=period_start,
            period_end=period_end,
            as_of=as_of,
            total_tasks=total,
            completed_tasks=completed,
            cancelled_tasks=cancelled,
            open_tasks=open_count,
            blocked_tasks=blocked,
            overdue_open_tasks=overdue_open,
            completed_with_due_date=completed_with_due,
            on_time_completed_tasks=on_time,
            completion_rate=completion_rate,
            on_time_rate=on_time_rate,
            source_task_ids=tuple(sorted(task.task_id for task in selected)),
            quality_notes=tuple(f"{key}:{value}" for key, value in sorted(notes.items())),
        )
