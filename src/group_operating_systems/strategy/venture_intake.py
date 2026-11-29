"""Pre-evidence venture intake records that feed the existing D07 opportunity lifecycle."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, fields, replace
from enum import StrEnum
from typing import Callable, Mapping

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext


class VentureIntakeStatus(StrEnum):
    DRAFT = "draft"
    CLARIFYING = "clarifying"
    READY_FOR_DISCOVERY = "ready_for_discovery"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class VentureIntakeBrief:
    """Versioned founder idea; deliberately distinct from an evidence-backed OpportunityRecord."""

    brief_id: str
    scope: Scope
    title: str
    initial_description: str
    created_by: str
    created_at: str
    updated_by: str
    updated_at: str
    problem_hypothesis: str = ""
    target_customer_hypothesis: str = ""
    proposed_solution_hypothesis: str = ""
    geography_hypothesis: str = ""
    revenue_hypothesis: str = ""
    constraints: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()
    source_refs: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    status: VentureIntakeStatus = VentureIntakeStatus.DRAFT
    closure_reason: str = ""
    version: int = 1

    def __post_init__(self) -> None:
        for name in (
            "brief_id", "title", "initial_description", "created_by",
            "created_at", "updated_by", "updated_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Foundation scope is required")
        for name in ("problem_hypothesis", "target_customer_hypothesis",
                     "proposed_solution_hypothesis", "geography_hypothesis",
                     "revenue_hypothesis", "closure_reason"):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f"{name} must be text")
        for name in ("constraints", "assumptions", "unknowns", "source_refs", "evidence_refs"):
            values = getattr(self, name)
            if not isinstance(values, tuple):
                raise ValueError(f"{name} must be a tuple")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} values must be non-empty text")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} values must be unique")
        object.__setattr__(self, "status", VentureIntakeStatus(self.status))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if self.status == VentureIntakeStatus.READY_FOR_DISCOVERY:
            required = (
                self.problem_hypothesis, self.target_customer_hypothesis,
                self.proposed_solution_hypothesis, self.geography_hypothesis,
                self.revenue_hypothesis,
            )
            if not all(value.strip() for value in required):
                raise ValueError("Ready-for-discovery requires problem, customer, solution, geography and revenue hypotheses")
        if self.status == VentureIntakeStatus.CLOSED and not self.closure_reason.strip():
            raise ValueError("A closed brief requires a reason")
        if self.status != VentureIntakeStatus.CLOSED and self.closure_reason.strip():
            raise ValueError("closure_reason is only valid for a closed brief")


class VentureIntakeError(RuntimeError):
    pass


class VentureIntakeNotFound(VentureIntakeError):
    pass


class VentureIntakeConflict(VentureIntakeError):
    pass


class SQLiteVentureIntakeRepository:
    """SQLite reference persistence with exact-scope listing and optimistic versions."""

    _IMMUTABLE = ("brief_id", "scope", "created_by", "created_at")

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("SQLite connection required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_venture_intake_briefs (
                brief_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: VentureIntakeBrief) -> str:
        data = {}
        for item in fields(record):
            value = getattr(record, item.name)
            if isinstance(value, Scope):
                value = {
                    "group_id": value.group_id,
                    "company_id": value.company_id,
                    "business_id": value.business_id,
                }
            elif isinstance(value, StrEnum):
                value = value.value
            elif isinstance(value, tuple):
                value = list(value)
            data[item.name] = value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> VentureIntakeBrief:
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(
            scope["group_id"],
            company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        )
        for name in ("constraints", "assumptions", "unknowns", "source_refs", "evidence_refs"):
            data[name] = tuple(data.get(name, ()))
        data["status"] = VentureIntakeStatus(data["status"])
        return VentureIntakeBrief(**data)

    def create(self, record: VentureIntakeBrief) -> VentureIntakeBrief:
        if not isinstance(record, VentureIntakeBrief):
            raise TypeError("VentureIntakeBrief required")
        if record.version != 1 or record.status != VentureIntakeStatus.DRAFT:
            raise ValueError("New venture intake briefs must start as Draft version 1")
        try:
            self.connection.execute(
                "INSERT INTO group_venture_intake_briefs VALUES (?,?,?,?,?,?,?)",
                (
                    record.brief_id, record.scope.group_id, record.scope.company_id,
                    record.scope.business_id, record.status.value, record.version,
                    self._serialize(record),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise VentureIntakeConflict(record.brief_id) from exc
        return record

    def get(self, brief_id: str) -> VentureIntakeBrief:
        row = self.connection.execute(
            "SELECT record_json FROM group_venture_intake_briefs WHERE brief_id = ?",
            (brief_id,),
        ).fetchone()
        if row is None:
            raise VentureIntakeNotFound(brief_id)
        return self._deserialize(row[0])

    def save(self, record: VentureIntakeBrief, *, expected_version: int) -> VentureIntakeBrief:
        prior = self.get(record.brief_id)
        if any(getattr(prior, name) != getattr(record, name) for name in self._IMMUTABLE):
            raise VentureIntakeConflict("Venture brief identity, scope and creator are immutable")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if record.version != expected_version + 1:
            raise ValueError("Updated venture brief version must increment exactly once")
        cursor = self.connection.execute(
            """UPDATE group_venture_intake_briefs
               SET status = ?, version = ?, record_json = ?
               WHERE brief_id = ? AND version = ?""",
            (record.status.value, record.version, self._serialize(record),
             record.brief_id, expected_version),
        )
        if cursor.rowcount != 1:
            raise VentureIntakeConflict(record.brief_id)
        return record

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[VentureIntakeBrief, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self.connection.execute(
            """SELECT record_json FROM group_venture_intake_briefs
               WHERE group_id = ? AND company_id IS ? AND business_id IS ?
               ORDER BY brief_id LIMIT ?""",
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)


class VentureIntakeApplicationService:
    """Foundation-authorized, audited intake; it cannot approve or form a company."""

    _EDITABLE = {
        "title", "initial_description", "problem_hypothesis",
        "target_customer_hypothesis", "proposed_solution_hypothesis",
        "geography_hypothesis", "revenue_hypothesis", "constraints",
        "assumptions", "unknowns", "source_refs", "evidence_refs",
        "status", "closure_reason",
    }

    def __init__(
        self, *, context_verifier, authorizer, repository: SQLiteVentureIntakeRepository,
        audit_sink, transaction_context: Callable[[], object],
        permission_refs: Mapping[str, str], clock: Callable[[], str],
    ) -> None:
        required = {"create", "read", "update"}
        if not isinstance(permission_refs, Mapping) or set(permission_refs) != required:
            raise ValueError("Exact venture-intake permission references are required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.repository = repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = dict(permission_refs)
        self.clock = clock

    def _trusted(self, context: TrustedRequestContext) -> TrustedRequestContext:
        if not isinstance(context, TrustedRequestContext):
            raise VentureIntakeError("Trusted context required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise VentureIntakeError("Invalid trusted context")
        return trusted

    def _authorize(self, trusted: TrustedRequestContext, action: str, scope: Scope) -> None:
        self.authorizer.require_scope(
            trusted.principal.employee_id, self.permission_refs[action], scope,
        )

    def _audit(self, trusted, record, action: str, correlation_id: str) -> None:
        self.audit_sink.record_strategy_event(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=record.scope,
            record_type="venture_intake",
            record_id=record.brief_id,
            action=action,
            status=record.status.value,
            version=record.version,
            correlation_id=correlation_id,
        )

    def create(self, context, record: VentureIntakeBrief, *, correlation_id: str) -> VentureIntakeBrief:
        trusted = self._trusted(context)
        self._authorize(trusted, "create", record.scope)
        if record.created_by != trusted.principal.employee_id or record.updated_by != trusted.principal.employee_id:
            raise VentureIntakeError("Creator must match the authenticated employee")
        if record.status != VentureIntakeStatus.DRAFT or record.version != 1:
            raise VentureIntakeError("New venture intake must be Draft version 1")
        with self.transaction_context():
            saved = self.repository.create(record)
            self._audit(trusted, saved, "venture_intake.created", correlation_id)
        return saved

    def get(self, context, brief_id: str, *, correlation_id: str) -> VentureIntakeBrief:
        trusted = self._trusted(context)
        record = self.repository.get(brief_id)
        self._authorize(trusted, "read", record.scope)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=record.scope, record_type="venture_intake",
            record_id=record.brief_id, correlation_id=correlation_id,
        )
        return record

    def list_for_scope(self, context, scope: Scope, *, limit: int = 100, correlation_id: str) -> tuple[VentureIntakeBrief, ...]:
        trusted = self._trusted(context)
        self._authorize(trusted, "read", scope)
        records = self.repository.list_for_scope(scope, limit=limit)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=scope, record_type="venture_intake",
            record_id=None, correlation_id=correlation_id,
        )
        return records

    def update(
        self, context, brief_id: str, *, expected_version: int,
        changes: Mapping[str, object], correlation_id: str,
    ) -> VentureIntakeBrief:
        trusted = self._trusted(context)
        record = self.repository.get(brief_id)
        self._authorize(trusted, "update", record.scope)
        if not isinstance(changes, Mapping) or not changes or set(changes) - self._EDITABLE:
            raise VentureIntakeError("Only declared venture intake fields may be updated")
        if record.status in {VentureIntakeStatus.READY_FOR_DISCOVERY, VentureIntakeStatus.CLOSED}:
            raise VentureIntakeError("Ready-for-discovery or closed briefs are immutable in this intake increment")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version != record.version:
            raise VentureIntakeConflict("Expected version does not match current venture brief")
        normalized = dict(changes)
        for name in ("constraints", "assumptions", "unknowns", "source_refs", "evidence_refs"):
            if name in normalized:
                normalized[name] = tuple(normalized[name])
        status = VentureIntakeStatus(normalized.get("status", record.status))
        if status not in {VentureIntakeStatus.DRAFT, VentureIntakeStatus.CLARIFYING,
                          VentureIntakeStatus.READY_FOR_DISCOVERY, VentureIntakeStatus.CLOSED}:
            raise VentureIntakeError("Unsupported venture intake status")
        if status == VentureIntakeStatus.READY_FOR_DISCOVERY:
            if not all(str(normalized.get(key, getattr(record, key))).strip() for key in (
                "problem_hypothesis", "target_customer_hypothesis",
                "proposed_solution_hypothesis", "geography_hypothesis", "revenue_hypothesis",
            )):
                raise VentureIntakeError("Ready-for-discovery requires all five core hypotheses")
        if status == VentureIntakeStatus.CLOSED and not str(normalized.get("closure_reason", "")).strip():
            raise VentureIntakeError("Closing a venture brief requires a reason")
        if status != VentureIntakeStatus.CLOSED and str(normalized.get("closure_reason", record.closure_reason)).strip():
            raise VentureIntakeError("closure_reason is only valid when closing a brief")
        normalized["status"] = status
        updated = replace(
            record, **normalized,
            updated_by=trusted.principal.employee_id, updated_at=self.clock(),
            version=record.version + 1,
        )
        with self.transaction_context():
            saved = self.repository.save(updated, expected_version=expected_version)
            self._audit(trusted, saved, "venture_intake.updated", correlation_id)
        return saved
