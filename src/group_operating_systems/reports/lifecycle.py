"""Report review records are distinct from formal decision/approval records."""

from __future__ import annotations

from dataclasses import replace

from .models import OperationalReport, ReportStatus, ReportTransitionRecord


class ReportTransitionError(ValueError):
    pass


class ReportLifecyclePolicy:
    @staticmethod
    def review(
        report: OperationalReport, *, reviewer_id: str, occurred_at: str,
    ) -> OperationalReport:
        if report.status != ReportStatus.DRAFT:
            raise ReportTransitionError("Only draft reports can be reviewed")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip():
            raise ReportTransitionError("A reviewer identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise ReportTransitionError("A review timestamp is required")
        entry = ReportTransitionRecord(
            report_id=report.report_id, from_status=report.status,
            to_status=ReportStatus.REVIEWED, actor_id=reviewer_id,
            occurred_at=occurred_at,
        )
        return replace(
            report, status=ReportStatus.REVIEWED, reviewed_by=reviewer_id,
            reviewed_at=occurred_at, version=report.version + 1,
            history=report.history + (entry,),
        )

    @staticmethod
    def archive(
        report: OperationalReport, *, actor_id: str, occurred_at: str, reason: str,
    ) -> OperationalReport:
        if report.status == ReportStatus.ARCHIVED:
            raise ReportTransitionError("Report is already archived")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ReportTransitionError("An actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise ReportTransitionError("An archive timestamp is required")
        if not isinstance(reason, str) or not reason.strip():
            raise ReportTransitionError("An archive reason is required")
        entry = ReportTransitionRecord(
            report_id=report.report_id, from_status=report.status,
            to_status=ReportStatus.ARCHIVED, actor_id=actor_id,
            occurred_at=occurred_at, reason=reason.strip(),
        )
        return replace(
            report, status=ReportStatus.ARCHIVED, version=report.version + 1,
            history=report.history + (entry,),
        )
