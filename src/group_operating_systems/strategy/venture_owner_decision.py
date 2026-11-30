"""Owner-only final venture decision record; never an execution authorization."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Callable

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.strategy.venture_evaluation_report import (
    VentureEvaluationReport,
    VentureRecommendation,
)


class OwnerVentureDecision(StrEnum):
    APPROVE_PROCEED = "approve_proceed"
    APPROVE_LIMITED_PILOT = "approve_limited_pilot"
    REQUEST_MORE_INFORMATION = "request_more_information"
    DEFER = "defer"
    REJECT = "reject"


class VentureOwnerDecisionError(ValueError):
    """Owner decision violates the final decision gate."""


class VentureOwnerDecisionNotFound(VentureOwnerDecisionError):
    """No Owner decision exists for the requested report."""


class VentureOwnerDecisionConflict(VentureOwnerDecisionError):
    """A final Owner decision already exists for this report."""


@dataclass(frozen=True, slots=True)
class VentureOwnerDecisionRecord:
    decision_id: str
    report_id: str
    plan_id: str
    venture_brief_id: str
    scope: Scope
    decision: OwnerVentureDecision
    rationale: str
    decided_by_principal_id: str
    decided_by_employee_id: str
    decided_at: str
    risk_acceptance: bool = False
    risk_acceptance_rationale: str = ""
    override_reason: str = ""
    task_dispatch_authorized: bool = False
    spend_authorized: bool = False
    company_formation_authorized: bool = False
    external_commitments_authorized: bool = False
    classification_id: str = ""

    def __post_init__(self) -> None:
        for name in (
            "decision_id", "report_id", "plan_id", "venture_brief_id",
            "rationale", "decided_by_principal_id", "decided_by_employee_id",
            "decided_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureOwnerDecisionError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise VentureOwnerDecisionError("Foundation scope is required")
        if not isinstance(self.classification_id, str):
            raise VentureOwnerDecisionError("classification_id must be text")
        object.__setattr__(self, "decision", OwnerVentureDecision(self.decision))
        if not isinstance(self.risk_acceptance, bool):
            raise VentureOwnerDecisionError("risk_acceptance must be boolean")
        if self.risk_acceptance and not self.risk_acceptance_rationale.strip():
            raise VentureOwnerDecisionError("Risk acceptance requires an explicit rationale")
        if not self.risk_acceptance and self.risk_acceptance_rationale.strip():
            raise VentureOwnerDecisionError("Risk rationale is only valid when risk is accepted")
        if not all(isinstance(value, bool) and value is False for value in (
            self.task_dispatch_authorized, self.spend_authorized,
            self.company_formation_authorized, self.external_commitments_authorized,
        )):
            raise VentureOwnerDecisionError("An Owner venture decision cannot authorize execution or commitments")


def _expected_decision(recommendation: VentureRecommendation) -> OwnerVentureDecision:
    return {
        VentureRecommendation.PROCEED: OwnerVentureDecision.APPROVE_PROCEED,
        VentureRecommendation.LIMITED_PILOT: OwnerVentureDecision.APPROVE_LIMITED_PILOT,
        VentureRecommendation.MORE_INFORMATION: OwnerVentureDecision.REQUEST_MORE_INFORMATION,
        VentureRecommendation.DEFER: OwnerVentureDecision.DEFER,
        VentureRecommendation.REJECT: OwnerVentureDecision.REJECT,
    }[recommendation]


class SQLiteVentureOwnerDecisionRepository:
    """Immutable one-final-decision-per-report SQLite reference adapter."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("SQLite connection required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_venture_owner_decisions (
                decision_id TEXT PRIMARY KEY,
                report_id TEXT NOT NULL UNIQUE,
                plan_id TEXT NOT NULL,
                venture_brief_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: VentureOwnerDecisionRecord) -> str:
        from dataclasses import asdict
        data = asdict(record)
        data["scope"] = {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        }
        data["decision"] = record.decision.value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> VentureOwnerDecisionRecord:
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        )
        data["decision"] = OwnerVentureDecision(data["decision"])
        return VentureOwnerDecisionRecord(**data)

    def create(self, record: VentureOwnerDecisionRecord) -> VentureOwnerDecisionRecord:
        if not isinstance(record, VentureOwnerDecisionRecord):
            raise TypeError("VentureOwnerDecisionRecord required")
        try:
            self.connection.execute(
                "INSERT INTO group_venture_owner_decisions VALUES (?,?,?,?,?,?,?,?)",
                (
                    record.decision_id, record.report_id, record.plan_id,
                    record.venture_brief_id, record.scope.group_id,
                    record.scope.company_id, record.scope.business_id,
                    self._serialize(record),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise VentureOwnerDecisionConflict(record.report_id) from exc
        return record

    def get_for_report(self, report_id: str) -> VentureOwnerDecisionRecord:
        row = self.connection.execute(
            "SELECT record_json FROM group_venture_owner_decisions WHERE report_id = ?",
            (report_id,),
        ).fetchone()
        if row is None:
            raise VentureOwnerDecisionNotFound(report_id)
        return self._deserialize(row[0])

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[VentureOwnerDecisionRecord, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self.connection.execute(
            """SELECT record_json FROM group_venture_owner_decisions
               WHERE group_id = ? AND company_id IS ? AND business_id IS ?
               ORDER BY decision_id LIMIT ?""",
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)


class VentureOwnerDecisionApplicationService:
    """Only the enrolled Owner may record one immutable decision per recommendation."""

    def __init__(
        self, *, context_verifier, report_repository,
        repository: SQLiteVentureOwnerDecisionRepository,
        audit_sink, transaction_context: Callable[[], object],
        owner_principal_id: str, clock: Callable[[], str] | None = None,
    ) -> None:
        if not isinstance(owner_principal_id, str) or not owner_principal_id.strip():
            raise ValueError("Authoritative Owner principal ID is required")
        if not callable(transaction_context):
            raise TypeError("Transaction context is required")
        self.context_verifier = context_verifier
        self.report_repository = report_repository
        self.repository = repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.owner_principal_id = owner_principal_id
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())

    def _trusted_owner(self, context: TrustedRequestContext) -> TrustedRequestContext:
        if not isinstance(context, TrustedRequestContext):
            raise VentureOwnerDecisionError("Trusted context required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise VentureOwnerDecisionError("Invalid trusted context")
        if trusted.principal.principal_id != self.owner_principal_id:
            raise PermissionError("Only the enrolled Owner may record the final venture decision")
        return trusted

    def record(
        self, context: TrustedRequestContext, report_id: str, *,
        decision: OwnerVentureDecision | str, rationale: str,
        risk_acceptance: bool = False, risk_acceptance_rationale: str = "",
        override_reason: str = "", correlation_id: str,
    ) -> VentureOwnerDecisionRecord:
        trusted = self._trusted_owner(context)
        report = self.report_repository.get(report_id)
        if not isinstance(report, VentureEvaluationReport):
            raise VentureOwnerDecisionError("Verified venture evaluation report is required")
        decision = OwnerVentureDecision(decision)
        expected = _expected_decision(report.recommendation)
        if decision != expected and not override_reason.strip():
            raise VentureOwnerDecisionError(
                "A reason is required when the Owner decision differs from the recommendation"
            )
        if report.critical_vetoes and decision in {
            OwnerVentureDecision.APPROVE_PROCEED,
            OwnerVentureDecision.APPROVE_LIMITED_PILOT,
        }:
            if not risk_acceptance or not risk_acceptance_rationale.strip():
                raise VentureOwnerDecisionError(
                    "Approval with critical vetoes requires explicit Owner risk acceptance"
                )
        if not report.critical_vetoes and risk_acceptance:
            raise VentureOwnerDecisionError("There are no critical vetoes to accept")
        if decision == OwnerVentureDecision.APPROVE_LIMITED_PILOT and not report.pilot_success_criteria:
            raise VentureOwnerDecisionError("A limited pilot requires measurable success/stop criteria")
        record = VentureOwnerDecisionRecord(
            decision_id="VOD-" + __import__("uuid").uuid4().hex.upper(),
            report_id=report.report_id,
            plan_id=report.plan_id,
            venture_brief_id=report.venture_brief_id,
            scope=report.scope,
            decision=decision,
            rationale=rationale,
            decided_by_principal_id=trusted.principal.principal_id,
            decided_by_employee_id=trusted.principal.employee_id,
            decided_at=self.clock(),
            classification_id=report.classification_id,
            risk_acceptance=risk_acceptance,
            risk_acceptance_rationale=risk_acceptance_rationale,
            override_reason=override_reason,
        )
        with self.transaction_context():
            saved = self.repository.create(record)
            self.audit_sink.record_strategy_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=report.scope, record_type="venture_owner_decision",
                record_id=record.decision_id, action="venture_owner_decision.recorded",
                status=decision.value, version=1, correlation_id=correlation_id,
            )
        return saved

    def get(self, context: TrustedRequestContext, report_id: str, *, correlation_id: str):
        trusted = self._trusted_owner(context)
        record = self.repository.get_for_report(report_id)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=record.scope, record_type="venture_owner_decision",
            record_id=record.decision_id, correlation_id=correlation_id,
        )
        return record

    def list_for_scope(self, context: TrustedRequestContext, scope: Scope, *, correlation_id: str, limit: int = 100):
        trusted = self._trusted_owner(context)
        records = self.repository.list_for_scope(scope, limit=limit)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=scope, record_type="venture_owner_decision",
            record_id=None, correlation_id=correlation_id,
        )
        return records
