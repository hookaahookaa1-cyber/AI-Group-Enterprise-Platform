"""Read-only, exact-scope operational reporting for D01 SLA review cases.

Aging is calculated only from recorded first_seen_at timestamps. Overdue status
is reported only when a matching SLA record and its exact-scope SLAProfile exist.
No deadlines or thresholds are inferred by this report.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from .sla_escalation import SQLiteSLAReviewCaseRepository
from .sla_review_workflow import SQLiteSLAReviewWorkflowRepository
from .sla_repository import SQLiteSLARepository, SLARecordNotFound


class SLAReviewReportError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class SLAReviewCaseSnapshot:
    case_id: str
    task_id: str
    service_id: str
    sla_id: str
    review_type: str
    review_status: str
    reviewer_employee_id: str | None
    first_seen_at: str
    age_seconds: int
    overdue: bool
    overdue_basis: str | None


@dataclass(frozen=True, slots=True)
class SLAReviewOperationalReport:
    scope: Scope
    as_of: str
    total_cases: int
    status_counts: tuple[tuple[str, int], ...]
    open_cases: int
    overdue_cases: int
    cases: tuple[SLAReviewCaseSnapshot, ...]


class SLAReviewOperationalReportService:
    """Permission-gated read-only report; all data access is exact-scope and bounded."""

    def __init__(self, *, context_verifier, authorizer, case_repository,
                 workflow_repository, sla_repository, audit_sink,
                 clock, permission_ref: str = "operations.sla.review.report"):
        if any(x is None for x in (context_verifier, authorizer, case_repository,
                                   workflow_repository, sla_repository, audit_sink)):
            raise ValueError("Identity, authorization, repositories and audit are mandatory")
        if not isinstance(case_repository, SQLiteSLAReviewCaseRepository):
            raise TypeError("SLA review case repository is required")
        if not isinstance(workflow_repository, SQLiteSLAReviewWorkflowRepository):
            raise TypeError("SLA review workflow repository is required")
        if not isinstance(sla_repository, SQLiteSLARepository):
            raise TypeError("SLA repository is required")
        db = case_repository.db
        if workflow_repository.db is not db or sla_repository.connection is not db:
            raise ValueError("All report repositories must share one database connection")
        if permission_ref != "operations.sla.review.report":
            raise ValueError("Exact SLA review report permission is required")
        if not callable(clock):
            raise TypeError("A clock is required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.cases = case_repository
        self.workflows = workflow_repository
        self.slas = sla_repository
        self.audit = audit_sink
        self.clock = clock
        self.permission_ref = permission_ref

    @staticmethod
    def _instant(value: str) -> datetime:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Timestamp is required")
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("Timezone-aware timestamps are required")
        return parsed.astimezone(timezone.utc)

    def build(self, context: TrustedRequestContext, *, scope: Scope,
              correlation_id: str, limit: int = 500) -> SLAReviewOperationalReport:
        if not isinstance(context, TrustedRequestContext):
            raise SLAReviewReportError("Trusted request context is required")
        if not isinstance(scope, Scope) or not scope.group_id or not scope.business_id:
            raise ValueError("Exact Business scope is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("Report limit must be between 1 and 500")
        if not isinstance(correlation_id, str) or not correlation_id.strip():
            raise ValueError("Correlation ID is required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise SLAReviewReportError("Invalid trusted request context")
        self.authorizer.require_scope(trusted.principal.employee_id,
                                      self.permission_ref, scope)

        as_of = self._instant(self.clock())
        db = self.cases.db
        rows = db.execute(
            """SELECT * FROM operations_sla_review_cases
               WHERE group_id=? AND company_id IS ? AND business_id=?
               ORDER BY first_seen_at,case_id LIMIT ?""",
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        snapshots = []
        for row in rows:
            case = self.cases.get(row["case_id"])
            if case is None:
                continue
            workflow_row = db.execute(
                "SELECT record_json FROM operations_sla_review_workflows WHERE case_id=? AND business_id=?",
                (case.case_id, scope.business_id),
            ).fetchone()
            workflow = (self.workflows._decode(workflow_row[0])
                        if workflow_row is not None else None)
            status = workflow.status if workflow is not None else "REVIEW_REQUIRED"
            reviewer = workflow.reviewer_employee_id if workflow is not None else None
            first_seen = self._instant(case.first_seen_at)
            age = max(0, int((as_of - first_seen).total_seconds()))
            overdue = False
            basis = None
            try:
                sla_record = self.slas.get_record(case.sla_id)
                if sla_record.scope != scope or sla_record.service_id != case.service_id:
                    raise SLAReviewReportError("SLA record scope/service mismatch")
                profile = self.slas.get_profile(scope, case.service_id, sla_record.priority)
                if profile.scope != scope:
                    raise SLAReviewReportError("SLA profile scope mismatch")
                if status not in {"BREACH_CONFIRMED", "NO_BREACH_CONFIRMED"}:
                    paused = timedelta(minutes=sla_record.paused_minutes)
                    target = self._instant(sla_record.due_at) + paused
                    escalation = self._instant(sla_record.escalation_at) + paused
                    if as_of >= escalation:
                        overdue, basis = True, "profile_escalation_target"
                    elif as_of >= target:
                        overdue, basis = True, "profile_target"
            except SLARecordNotFound:
                pass
            snapshots.append(SLAReviewCaseSnapshot(
                case.case_id, case.task_id, case.service_id, case.sla_id,
                case.review_type, status, reviewer, case.first_seen_at,
                age, overdue, basis,
            ))

        counts = {}
        for item in snapshots:
            counts[item.review_status] = counts.get(item.review_status, 0) + 1
        ordered_counts = tuple(sorted(counts.items()))
        report = SLAReviewOperationalReport(
            scope, as_of.isoformat(), len(snapshots), ordered_counts,
            sum(1 for x in snapshots if x.review_status not in
                {"BREACH_CONFIRMED", "NO_BREACH_CONFIRMED"}),
            sum(1 for x in snapshots if x.overdue), tuple(snapshots),
        )
        self.audit.record_sla_review_report_event(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id, scope=scope,
            action="sla.review_report.read", correlation_id=correlation_id,
            as_of=report.as_of, case_count=report.total_cases,
        )
        return report
