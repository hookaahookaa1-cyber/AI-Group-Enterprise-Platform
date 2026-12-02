"""Application workflow and durable reference persistence for catalog approvals.

Foundation remains the authority for trusted sessions and scoped grants. All
role resolution and package resolution are injected; missing dependencies fail
closed. Approval never activates a catalog package or creates work.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict, dataclass, fields, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Callable, Protocol
from uuid import uuid4

from group_foundation.models import AssignmentStatus, IdentityStatus, Scope
from group_foundation.repository import AuditEvent
from group_foundation.trusted_identity import TrustedRequestContext

from .catalog import DepartmentCapabilityCatalog
from .approval_policy import (
    CatalogApprovalCase,
    CatalogApprovalStatus,
    record_ceo_catalog_approval,
    record_department_director_catalog_approval,
    record_independent_catalog_review,
    submit_catalog_approval,
    withdraw_catalog_approval,
)


class CatalogApprovalApplicationError(RuntimeError):
    """Application boundary or dependency failure."""


class CatalogApprovalNotFound(CatalogApprovalApplicationError):
    pass


class CatalogApprovalConcurrencyConflict(CatalogApprovalApplicationError):
    pass


class CatalogApprovalPermissionDenied(CatalogApprovalApplicationError):
    pass


@dataclass(frozen=True, slots=True)
class CatalogPackageSnapshot:
    package_ref: str
    department_id: str
    scope: Scope
    canonical_payload: str
    fingerprint: str

    def __post_init__(self) -> None:
        if not all(isinstance(v, str) and v.strip() for v in (
            self.package_ref, self.department_id, self.canonical_payload,
        )):
            raise ValueError("Package reference, department and canonical payload are required")
        if not isinstance(self.scope, Scope):
            raise ValueError("A Foundation scope is required")
        expected = hashlib.sha256(self.canonical_payload.encode("utf-8")).hexdigest()
        if self.fingerprint != expected:
            raise ValueError("Package fingerprint does not match the server-side snapshot")


class PackageSnapshotResolver(Protocol):
    def resolve(self, package_ref: str, scope: Scope) -> CatalogPackageSnapshot: ...


class CatalogAuthorityResolver(Protocol):
    def resolve_preparer(self, employee_id: str, scope: Scope, department_id: str) -> str: ...
    def resolve_independent_reviewer(
        self, preparer_principal_id: str, scope: Scope, department_id: str,
    ) -> str: ...
    def resolve_ceo(self, scope: Scope) -> str: ...
    def resolve_department_director(self, scope: Scope, department_id: str) -> str: ...


class DepartmentCatalogPackageSnapshotResolver:
    """Recompute a canonical digest from the current server-side catalog graph."""

    def __init__(self, catalog: DepartmentCapabilityCatalog) -> None:
        if not isinstance(catalog, DepartmentCapabilityCatalog):
            raise TypeError("An authoritative DepartmentCapabilityCatalog is required")
        self.catalog = catalog

    @classmethod
    def _normalize(cls, value):
        if isinstance(value, Enum):
            return value.value
        if isinstance(value, Scope):
            return {
                "group_id": value.group_id,
                "company_id": value.company_id,
                "business_id": value.business_id,
            }
        if is_dataclass(value):
            return {item.name: cls._normalize(getattr(value, item.name)) for item in fields(value)}
        if isinstance(value, dict) or hasattr(value, "items"):
            return {str(key): cls._normalize(item) for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))}
        if isinstance(value, (tuple, list)):
            return [cls._normalize(item) for item in value]
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        raise TypeError(f"Unsupported catalog snapshot value: {type(value).__name__}")

    def resolve(self, package_ref: str, scope: Scope) -> CatalogPackageSnapshot:
        if not isinstance(package_ref, str) or package_ref.count("@") != 1:
            raise ValueError("Package reference must be task_definition_id@version")
        task_id, version = package_ref.rsplit("@", 1)
        task = self.catalog.get_task(task_id, version)
        service = self.catalog.get_service(task.service_id)
        prompt = self.catalog.get_prompt(task.prompt_package_id, task.prompt_package_version)
        evaluation = self.catalog.get_evaluation(task.evaluation_suite_id, task.evaluation_suite_version)
        tools = tuple(
            self.catalog.get_tool(*reference.rsplit("@", 1))
            for reference in task.allowed_tool_refs
        )
        payload = {
            "package_ref": package_ref,
            "scope": self._normalize(scope),
            "task": self._normalize(task),
            "service": self._normalize(service),
            "prompt": self._normalize(prompt),
            "evaluation": self._normalize(evaluation),
            "tools": [self._normalize(tool) for tool in tools],
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return CatalogPackageSnapshot(
            package_ref=package_ref, department_id=task.department_id, scope=scope,
            canonical_payload=canonical,
            fingerprint=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        )


class FoundationCatalogAuthorityResolver:
    """Resolve active workforce principals from Foundation's live registry.

    Role IDs are configuration, never inferred from display names. The reviewer
    must be an active department assignee distinct from the preparer; callers
    may supply a deterministic reviewer selector where a department has more
    than one eligible reviewer.
    """

    def __init__(
        self, foundation, *, ceo_role_id: str,
        department_director_role_ids: dict[str, str],
        reviewer_selector: Callable[[tuple[str, ...]], str] | None = None,
    ) -> None:
        if foundation is None or not ceo_role_id or not department_director_role_ids:
            raise ValueError("Foundation and explicit CEO/director role configuration are required")
        self.foundation = foundation
        self.ceo_role_id = ceo_role_id
        self.director_roles = dict(department_director_role_ids)
        self.reviewer_selector = reviewer_selector

    @staticmethod
    def _covers(assignment, scope: Scope) -> bool:
        active = {
            AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED,
            AssignmentStatus.IN_PROGRESS, AssignmentStatus.PENDING_REVIEW,
            AssignmentStatus.PENDING_APPROVAL,
        }
        assigned = assignment.scope
        return (
            AssignmentStatus(assignment.status) in active
            and assigned.group_id == scope.group_id
            and (assigned.company_id is None or assigned.company_id == scope.company_id)
            and (assigned.business_id is None or assigned.business_id == scope.business_id)
        )

    def _principals(self, role_id: str, scope: Scope, department_id: str | None = None) -> tuple[str, ...]:
        repo = self.foundation.repository
        employee_ids = {
            assignment.employee_id for assignment in repo.assignments.values()
            if assignment.role_id == role_id and self._covers(assignment, scope)
        }
        principals = []
        for identity in repo.identities.values():
            if identity.employee_id not in employee_ids or IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
                continue
            employee = repo.employees.get(identity.employee_id)
            role = repo.roles.get(role_id)
            if employee is None or role is None:
                continue
            if department_id is not None and role.department_id != department_id:
                continue
            principals.append(identity.identity_id)
        return tuple(sorted(set(principals)))

    @staticmethod
    def _one(candidates: tuple[str, ...], label: str) -> str:
        if len(candidates) != 1:
            raise CatalogApprovalPermissionDenied(
                f"Expected exactly one active {label}; found {len(candidates)}"
            )
        return candidates[0]

    def resolve_preparer(self, employee_id: str, scope: Scope, department_id: str) -> str:
        repo = self.foundation.repository
        department_roles = {
            role.role_id for role in repo.roles.values()
            if role.department_id == department_id
        }
        assigned = {
            assignment.employee_id for assignment in repo.assignments.values()
            if assignment.employee_id == employee_id
            and assignment.role_id in department_roles
            and self._covers(assignment, scope)
        }
        matches = tuple(
            identity.identity_id for identity in repo.identities.values()
            if identity.employee_id in assigned
            and IdentityStatus(identity.status) == IdentityStatus.ACTIVE
        )
        return self._one(matches, "active department preparer principal")

    def resolve_independent_reviewer(self, preparer_principal_id: str, scope: Scope, department_id: str) -> str:
        role_ids = {
            role.role_id for role in self.foundation.repository.roles.values()
            if role.department_id == department_id
            and role.role_id not in {self.ceo_role_id, self.director_roles.get(department_id)}
        }
        candidates = tuple(sorted({
            principal for role_id in role_ids
            for principal in self._principals(role_id, scope, department_id)
            if principal != preparer_principal_id
        }))
        if self.reviewer_selector is not None:
            selected = self.reviewer_selector(candidates)
            if selected not in candidates:
                raise CatalogApprovalPermissionDenied("Reviewer selector returned an ineligible principal")
            return selected
        return self._one(candidates, "independent reviewer")

    def resolve_ceo(self, scope: Scope) -> str:
        return self._one(self._principals(self.ceo_role_id, scope), "CEO")

    def resolve_department_director(self, scope: Scope, department_id: str) -> str:
        role_id = self.director_roles.get(department_id)
        if not role_id:
            raise CatalogApprovalPermissionDenied("No Department Director role is configured for this department")
        return self._one(self._principals(role_id, scope, department_id), "Department Director")


class SQLiteCatalogApprovalRepository:
    """Immutable case versions with optimistic concurrency and transactional events."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A shared Foundation SQLite connection is required")
        if connection.in_transaction:
            raise RuntimeError("SQLite repository initialization requires an idle connection")
        self.connection = connection
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS catalog_approval_cases (
            case_id TEXT PRIMARY KEY,
            package_ref TEXT NOT NULL,
            package_fingerprint TEXT NOT NULL,
            group_id TEXT NOT NULL,
            company_id TEXT,
            business_id TEXT,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL,
            UNIQUE(case_id, version)
        );
        CREATE TABLE IF NOT EXISTS catalog_approval_case_events (
            event_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            actor_principal_id TEXT NOT NULL,
            occurred_at TEXT NOT NULL,
            record_json TEXT NOT NULL,
            UNIQUE(case_id, version, event_type),
            FOREIGN KEY(case_id) REFERENCES catalog_approval_cases(case_id)
        );
        """)

    @staticmethod
    def _serialize(case: CatalogApprovalCase) -> str:
        data = asdict(case)
        data["scope"] = {
            "group_id": case.scope.group_id,
            "company_id": case.scope.company_id,
            "business_id": case.scope.business_id,
        }
        data["status"] = case.status.value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> CatalogApprovalCase:
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        )
        data["status"] = CatalogApprovalStatus(data["status"])
        return CatalogApprovalCase(**data)

    def create(self, case: CatalogApprovalCase, actor: str, occurred_at: str) -> CatalogApprovalCase:
        self.connection.execute(
                """INSERT INTO catalog_approval_cases
                (case_id, package_ref, package_fingerprint, group_id, company_id,
                 business_id, version, record_json) VALUES (?, ?, ?, ?, ?, ?, 1, ?)""",
                (case.case_id, case.package_ref, case.package_fingerprint,
                 case.scope.group_id, case.scope.company_id, case.scope.business_id,
                 self._serialize(case)),
            )
        self._append_event(case, 1, "created", actor, occurred_at)
        return case

    def get(self, case_id: str) -> tuple[CatalogApprovalCase, int]:
        row = self.connection.execute(
            "SELECT record_json, version FROM catalog_approval_cases WHERE case_id = ?",
            (case_id,),
        ).fetchone()
        if row is None:
            raise CatalogApprovalNotFound(case_id)
        return self._deserialize(row[0]), int(row[1])

    def transition(
        self, case: CatalogApprovalCase, *, expected_version: int,
        event_type: str, actor: str, occurred_at: str,
    ) -> tuple[CatalogApprovalCase, int]:
        next_version = expected_version + 1
        cursor = self.connection.execute(
                """UPDATE catalog_approval_cases SET version = ?, record_json = ?
                   WHERE case_id = ? AND version = ? AND package_fingerprint = ?""",
                (next_version, self._serialize(case), case.case_id,
                 expected_version, case.package_fingerprint),
            )
        if cursor.rowcount != 1:
            raise CatalogApprovalConcurrencyConflict(
                "Case version changed or package snapshot no longer matches"
            )
        self._append_event(case, next_version, event_type, actor, occurred_at)
        return case, next_version

    def _append_event(self, case, version, event_type, actor, occurred_at) -> None:
        self.connection.execute(
            """INSERT INTO catalog_approval_case_events
               (event_id, case_id, version, event_type, actor_principal_id,
                occurred_at, record_json) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (f"CAE-{uuid4().hex}", case.case_id, version, event_type,
             actor, occurred_at, self._serialize(case)),
        )

    def list_events(self, case_id: str) -> tuple[dict, ...]:
        rows = self.connection.execute(
            """SELECT version, event_type, actor_principal_id, occurred_at, record_json
               FROM catalog_approval_case_events WHERE case_id = ? ORDER BY version""",
            (case_id,),
        ).fetchall()
        return tuple({
            "version": int(row[0]), "event_type": row[1], "actor_principal_id": row[2],
            "occurred_at": row[3], "record": self._deserialize(row[4]),
        } for row in rows)


class CatalogApprovalApplicationService:
    """Foundation-authorized orchestration over the pure catalog approval policy."""

    def __init__(
        self, *, foundation, repository: SQLiteCatalogApprovalRepository,
        package_resolver: PackageSnapshotResolver,
        authority_resolver: CatalogAuthorityResolver,
        clock: Callable[[], str] | None = None,
    ) -> None:
        if foundation is None or repository is None or package_resolver is None or authority_resolver is None:
            raise ValueError("Foundation, durable repository, package resolver and authority resolver are mandatory")
        foundation_connection = getattr(foundation.repository, "connection", None)
        if foundation_connection is None or foundation_connection is not repository.connection:
            raise ValueError(
                "Catalog approval persistence must share the Foundation SQLite connection "
                "so state transitions and audit events commit atomically"
            )
        self.foundation = foundation
        self.repository = repository
        self.package_resolver = package_resolver
        self.authority = authority_resolver
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())

    def _authorize(self, context: TrustedRequestContext, permission: str, scope: Scope) -> str:
        if not isinstance(context, TrustedRequestContext):
            raise CatalogApprovalPermissionDenied("Trusted request context is required")
        self.foundation.check_scope_access_as(context, permission=permission, scope=scope)
        return context.principal.principal_id

    def create(
        self, context: TrustedRequestContext, *, package_ref: str, scope: Scope,
    ) -> tuple[CatalogApprovalCase, int]:
        actor = self._authorize(context, "catalog.approval.create", scope)
        snapshot = self.package_resolver.resolve(package_ref, scope)
        if not isinstance(snapshot, CatalogPackageSnapshot):
            raise CatalogApprovalApplicationError("Package resolver returned an invalid snapshot")
        if snapshot.package_ref != package_ref or snapshot.scope != scope:
            raise CatalogApprovalApplicationError("Resolved package reference or scope mismatch")
        preparer = self.authority.resolve_preparer(
            context.principal.employee_id, scope, snapshot.department_id,
        )
        now = self.clock()
        case = CatalogApprovalCase(
            case_id=f"CAP-{uuid4().hex.upper()}",
            package_ref=snapshot.package_ref,
            package_fingerprint=snapshot.fingerprint,
            department_id=snapshot.department_id,
            scope=scope,
            preparer_principal_id=preparer,
            status=CatalogApprovalStatus.DRAFT,
            created_at=now,
            updated_at=now,
        )
        with self.foundation.repository.transaction():
            saved = self.repository.create(case, actor, now)
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:catalog-approval:create:{uuid4().hex}",
                actor_id=context.principal.employee_id, action="catalog.approval.case.created",
                resource_type="catalog_approval_case", resource_id=case.case_id,
                scope_key=self._scope_key(scope), outcome="created",
            ))
        return saved, 1

    def submit(self, context: TrustedRequestContext, case_id: str, *, expected_version: int):
        return self._transition(
            context, case_id, expected_version, "catalog.approval.submit",
            "submitted", lambda case, actor, now: submit_catalog_approval(
                case, actor_principal_id=actor, occurred_at=now,
            ),
        )

    def review(self, context: TrustedRequestContext, case_id: str, *, expected_version: int,
               approved: bool, reason: str = ""):
        case, version = self.repository.get(case_id)
        actor = self._authorize(context, "catalog.approval.review", case.scope)
        self._assert_current_snapshot(case)
        reviewer = self.authority.resolve_independent_reviewer(
            case.preparer_principal_id, case.scope, case.department_id,
        )
        if actor != reviewer:
            raise CatalogApprovalPermissionDenied("Actor is not the resolved independent reviewer")
        return self._save_transition(
            context, case, version, expected_version, "reviewed",
            lambda current: record_independent_catalog_review(
                current, reviewer_principal_id=actor, approved=approved,
                reason=reason, occurred_at=self.clock(),
            ),
        )

    def approve_as_ceo(self, context: TrustedRequestContext, case_id: str, *, expected_version: int,
                       approved: bool, reason: str = ""):
        return self._approve(context, case_id, expected_version, "ceo", approved, reason)

    def approve_as_department_director(self, context: TrustedRequestContext, case_id: str, *,
                                       expected_version: int, approved: bool, reason: str = ""):
        return self._approve(context, case_id, expected_version, "director", approved, reason)

    def withdraw(self, context: TrustedRequestContext, case_id: str, *, expected_version: int, reason: str):
        return self._transition(
            context, case_id, expected_version, "catalog.approval.withdraw",
            "withdrawn", lambda case, actor, now: withdraw_catalog_approval(
                case, actor_principal_id=actor, reason=reason, occurred_at=now,
            ),
        )

    def get(self, context: TrustedRequestContext, case_id: str):
        case, version = self.repository.get(case_id)
        actor = self._authorize(context, "catalog.approval.read", case.scope)
        with self.foundation.repository.transaction():
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:catalog-approval:read:{uuid4().hex}",
                actor_id=context.principal.employee_id, action="catalog.approval.case.read",
                resource_type="catalog_approval_case", resource_id=case_id,
                scope_key=self._scope_key(case.scope), outcome="read",
            ))
        return case, version

    def events(self, context: TrustedRequestContext, case_id: str):
        case, _ = self.repository.get(case_id)
        self._authorize(context, "catalog.approval.read", case.scope)
        with self.foundation.repository.transaction():
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:catalog-approval:events:{uuid4().hex}",
                actor_id=context.principal.employee_id,
                action="catalog.approval.events.read",
                resource_type="catalog_approval_case", resource_id=case_id,
                scope_key=self._scope_key(case.scope), outcome="read",
            ))
        return self.repository.list_events(case_id)

    def _approve(self, context, case_id, expected_version, role, approved, reason):
        case, version = self.repository.get(case_id)
        permission = "catalog.approval.ceo" if role == "ceo" else "catalog.approval.department"
        actor = self._authorize(context, permission, case.scope)
        self._assert_current_snapshot(case)
        expected_actor = (
            self.authority.resolve_ceo(case.scope) if role == "ceo"
            else self.authority.resolve_department_director(case.scope, case.department_id)
        )
        if actor != expected_actor:
            raise CatalogApprovalPermissionDenied(f"Actor is not the active {role} for this scope")
        transition = (
            (lambda current: record_ceo_catalog_approval(
                current, ceo_principal_id=actor, approved=approved,
                reason=reason, occurred_at=self.clock(),
            )) if role == "ceo" else
            (lambda current: record_department_director_catalog_approval(
                current, department_director_principal_id=actor, approved=approved,
                reason=reason, occurred_at=self.clock(),
            ))
        )
        return self._save_transition(context, case, version, expected_version, f"{role}_decision", transition)

    def _transition(self, context, case_id, expected_version, permission, event, transition):
        case, version = self.repository.get(case_id)
        actor = self._authorize(context, permission, case.scope)
        self._assert_current_snapshot(case)
        return self._save_transition(
            context, case, version, expected_version, event,
            lambda current: transition(current, actor, self.clock()),
        )

    def _save_transition(self, context, case, version, expected_version, event, transition):
        if version != expected_version:
            raise CatalogApprovalConcurrencyConflict("Caller supplied a stale case version")
        actor = context.principal.principal_id
        now = self.clock()
        updated = transition(case)
        with self.foundation.repository.transaction():
            updated, new_version = self.repository.transition(
                updated, expected_version=version, event_type=event,
                actor=actor, occurred_at=now,
            )
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:catalog-approval:{uuid4().hex}",
                actor_id=context.principal.employee_id,
                action=f"catalog.approval.{event}",
                resource_type="catalog_approval_case", resource_id=case.case_id,
                scope_key=self._scope_key(case.scope), outcome=updated.status.value,
            ))
        return updated, new_version

    def _assert_current_snapshot(self, case: CatalogApprovalCase) -> None:
        current = self.package_resolver.resolve(case.package_ref, case.scope)
        if (not isinstance(current, CatalogPackageSnapshot)
                or current.package_ref != case.package_ref
                or current.scope != case.scope
                or current.fingerprint != case.package_fingerprint):
            raise CatalogApprovalConcurrencyConflict(
                "The registered package changed; create a new approval case for its new version"
            )

    def _employee_for_principal(self, principal_id: str) -> str:
        identity = self.foundation.repository.identities.get(principal_id)
        if identity is None or IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
            raise CatalogApprovalPermissionDenied("Active principal identity is required")
        return identity.employee_id

    @staticmethod
    def _scope_key(scope: Scope) -> str:
        return f"group:{scope.group_id}|company:{scope.company_id or '-'}|business:{scope.business_id or '-'}"
