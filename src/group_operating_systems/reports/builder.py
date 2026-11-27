"""Builders for traceable operational report snapshots."""

from __future__ import annotations

from group_operating_systems.performance import TaskPerformanceSnapshot

from .models import OperationalReport, ReportType


class OperationalReportBuilder:
    @staticmethod
    def from_task_performance(
        snapshot: TaskPerformanceSnapshot,
        *,
        report_id: str,
        prepared_by: str,
        generated_at: str,
    ) -> OperationalReport:
        if not isinstance(snapshot, TaskPerformanceSnapshot):
            raise TypeError("snapshot must be a TaskPerformanceSnapshot")
        completion = (
            "not available"
            if snapshot.completion_rate is None
            else f"{snapshot.completion_rate:.1%}"
        )
        on_time = (
            "not available"
            if snapshot.on_time_rate is None
            else f"{snapshot.on_time_rate:.1%}"
        )
        summary = (
            f"Observed {snapshot.total_tasks} tasks: {snapshot.completed_tasks} completed, "
            f"{snapshot.open_tasks} open, {snapshot.cancelled_tasks} cancelled; "
            f"completion rate {completion}, on-time rate {on_time}."
        )
        findings = (
            f"Blocked tasks: {snapshot.blocked_tasks}",
            f"Overdue open tasks: {snapshot.overdue_open_tasks}",
            f"Completed tasks with valid due-date evidence: {snapshot.completed_with_due_date}",
            f"On-time completed tasks: {snapshot.on_time_completed_tasks}",
        )
        source_refs = tuple(f"task:{task_id}" for task_id in snapshot.source_task_ids)
        return OperationalReport(
            report_id=report_id,
            scope=snapshot.scope,
            report_type=ReportType.PERFORMANCE,
            title="Task Performance Snapshot",
            period_start=snapshot.period_start,
            period_end=snapshot.period_end,
            prepared_by=prepared_by,
            generated_at=generated_at,
            summary=summary,
            findings=findings,
            recommendations=(),
            source_refs=source_refs,
            quality_notes=snapshot.quality_notes,
        )
