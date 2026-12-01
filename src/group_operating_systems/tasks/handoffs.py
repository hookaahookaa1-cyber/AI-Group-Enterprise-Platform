"""Evidence-backed cross-department handoff contracts and workflow."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from typing import Callable, Mapping, Protocol

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.trusted_identity import TrustedRequestContext
from group_foundation.models import AssignmentStatus
from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
from .application import ScopedTaskAuthorizer, TrustedRequestContextVerifier
from .sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from .sqlite_repository import SQLiteTaskRepository

from group_foundation.models import Scope


class HandoffStatus(StrEnum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    ESCALATED = "escalated"


@dataclass(frozen=True, slots=True)
class HandoffTransition:
    from_status: HandoffStatus
    to_status: HandoffStatus
    actor_principal_ref: str
    actor_employee_id: str
    occurred_at: str
    reason: str = ""


@dataclass(frozen=True, slots=True)
class HandoffRecord:
    handoff_id: str
    scope: Scope
    source_task_id: str
    target_task_id: str
    source_department_id: str
    target_department_id: str
    target_service_id: str
    sender_principal_ref: str
    sender_employee_id: str
    recipient_owner_ref: str
    evidence_refs: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    sla_due_at: str
    idempotency_key: str
    correlation_id: str
    created_at: str
    updated_at: str
    status: HandoffStatus = HandoffStatus.PROPOSED
    version: int = 1
    responded_by_principal_ref: str | None = None
    responded_by_employee_id: str | None = None
    responded_at: str | None = None
    response_reason: str = ""
    history: tuple[HandoffTransition, ...] = ()

    def __post_init__(self) -> None:
        for name in (
            "handoff_id", "source_task_id", "target_task_id",
            "source_department_id", "target_department_id", "target_service_id",
            "sender_principal_ref", "sender_employee_id", "recipient_owner_ref",
            "sla_due_at", "idempotency_key", "correlation_id", "created_at", "updated_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
            object.__setattr__(self, name, value.strip())
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Foundation scope is required")
        if self.source_task_id == self.target_task_id:
            raise ValueError("Source and target task IDs must differ")
        if self.source_department_id == self.target_department_id:
            raise ValueError("Cross-department handoffs require different departments")
        for name in ("evidence_refs", "acceptance_criteria"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or not values:
                raise ValueError(f"{name} must be a non-empty tuple")
            cleaned = tuple(item.strip() for item in values if isinstance(item, str) and item.strip())
            if len(cleaned) != len(values) or len(set(cleaned)) != len(cleaned):
                raise ValueError(f"{name} must contain unique non-empty text values")
            object.__setattr__(self, name, cleaned)
        try:
            due = datetime.fromisoformat(self.sla_due_at.replace("Z", "+00:00"))
            created = datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
            datetime.fromisoformat(self.updated_at.replace("Z", "+00:00"))
            object.__setattr__(self, "status", HandoffStatus(self.status))
        except (TypeError, ValueError) as exc:
            raise ValueError("Handoff timestamps or status are invalid") from exc
        if due.tzinfo is None or created.tzinfo is None or due <= created:
            raise ValueError("SLA due time must be timezone-aware and later than creation")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Handoff version must be a positive integer")
        if self.status in {HandoffStatus.ACCEPTED, HandoffStatus.REJECTED}:
            if not all((self.responded_by_principal_ref, self.responded_by_employee_id, self.responded_at)):
                raise ValueError("Responded handoffs require responder identity and timestamp")
        if self.status == HandoffStatus.REJECTED and not self.response_reason.strip():
            raise ValueError("Rejected handoffs require a reason")


_TASK_HANDOFF_SCHEMA_COMPONENT = "group_operating_systems.task_handoffs"
_TASK_HANDOFF_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_task_handoffs",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_task_handoffs (
                handoff_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                record_json TEXT NOT NULL
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=8
               AND SUM(name='handoff_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='idempotency_key' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_task_handoffs')
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_list('group_task_handoffs')
            WHERE "unique"=1 AND origin='u'
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_info('sqlite_autoindex_group_task_handoffs_2')
            WHERE seqno=0 AND name='idempotency_key'
            """,
            """
            SELECT COUNT(*)=0
            FROM group_task_handoffs
            WHERE CASE
                WHEN json_valid(record_json)=0 THEN 1
                WHEN json_type(record_json)!='object' THEN 1
                WHEN json_type(record_json, '$.scope')!='object' THEN 1
                WHEN json_type(record_json, '$.evidence_refs')!='array' THEN 1
                WHEN json_type(record_json, '$.acceptance_criteria')!='array' THEN 1
                WHEN json_type(record_json, '$.history')!='array' THEN 1
                WHEN json_extract(record_json, '$.handoff_id') IS NOT handoff_id THEN 1
                WHEN json_extract(record_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(record_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(record_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(record_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(record_json, '$.version') IS NOT version THEN 1
                WHEN json_extract(record_json, '$.idempotency_key') IS NOT idempotency_key THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)


class HandoffTransitionError(ValueError):
    pass


class HandoffLifecyclePolicy:
    _TRANSITIONS = {
        HandoffStatus.PROPOSED: {
            HandoffStatus.ACCEPTED, HandoffStatus.REJECTED,
            HandoffStatus.CANCELLED, HandoffStatus.ESCALATED,
        },
        HandoffStatus.ESCALATED: {
            HandoffStatus.ACCEPTED, HandoffStatus.REJECTED, HandoffStatus.CANCELLED,
        },
        HandoffStatus.ACCEPTED: set(),
        HandoffStatus.REJECTED: set(),
        HandoffStatus.CANCELLED: set(),
    }

    @classmethod
    def transition(
        cls,
        handoff: HandoffRecord,
        *,
        target: HandoffStatus | str,
        actor_principal_ref: str,
        actor_employee_id: str,
        occurred_at: str,
        reason: str = "",
    ) -> HandoffRecord:
        if not isinstance(handoff, HandoffRecord):
            raise TypeError("handoff must be a HandoffRecord")
        try:
            target_status = HandoffStatus(target)
        except (TypeError, ValueError) as exc:
            raise HandoffTransitionError("Unknown handoff status") from exc
        current = HandoffStatus(handoff.status)
        if target_status not in cls._TRANSITIONS[current]:
            raise HandoffTransitionError(
                f"Invalid handoff transition: {current.value} -> {target_status.value}"
            )
        if target_status in {HandoffStatus.ACCEPTED, HandoffStatus.REJECTED}:
            if actor_employee_id != handoff.recipient_owner_ref:
                raise HandoffTransitionError("Only the receiving service owner may respond to this handoff")
        if target_status == HandoffStatus.CANCELLED:
            if actor_employee_id != handoff.sender_employee_id:
                raise HandoffTransitionError("Only the original sender may cancel this handoff")
        if target_status in {HandoffStatus.REJECTED, HandoffStatus.CANCELLED, HandoffStatus.ESCALATED}:
            if not isinstance(reason, str) or not reason.strip():
                raise HandoffTransitionError("This handoff transition requires a reason")
        transition = HandoffTransition(
            from_status=current,
            to_status=target_status,
            actor_principal_ref=actor_principal_ref,
            actor_employee_id=actor_employee_id,
            occurred_at=occurred_at,
            reason=reason,
        )
        changes = {
            "status": target_status,
            "version": handoff.version + 1,
            "updated_at": occurred_at,
            "history": handoff.history + (transition,),
        }
        if target_status in {HandoffStatus.ACCEPTED, HandoffStatus.REJECTED}:
            changes.update(
                responded_by_principal_ref=actor_principal_ref,
                responded_by_employee_id=actor_employee_id,
                responded_at=occurred_at,
                response_reason=reason,
            )
        elif target_status in {HandoffStatus.CANCELLED, HandoffStatus.ESCALATED}:
            changes["response_reason"] = reason
        return replace(handoff, **changes)


class HandoffRepositoryError(RuntimeError):
    pass


class HandoffAlreadyExists(HandoffRepositoryError):
    pass


class HandoffNotFound(HandoffRepositoryError):
    pass


class HandoffConcurrencyConflict(HandoffRepositoryError):
    pass


class HandoffIdempotencyConflict(HandoffRepositoryError):
    pass


class SQLiteHandoffRepository:
    """Local/reference SQLite persistence for handoff records."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Do not alter the caller's Unit of Work; verify an applied schema only.
            migration_runner.verify(_TASK_HANDOFF_SCHEMA_COMPONENT, _TASK_HANDOFF_SCHEMA_MIGRATIONS)
        else:
            migration_runner.apply(_TASK_HANDOFF_SCHEMA_COMPONENT, _TASK_HANDOFF_SCHEMA_MIGRATIONS)

    @staticmethod
    def _serialize(record: HandoffRecord) -> str:
        data = {
            "handoff_id": record.handoff_id,
            "scope": {
                "group_id": record.scope.group_id,
                "company_id": record.scope.company_id,
                "business_id": record.scope.business_id,
            },
            "source_task_id": record.source_task_id,
            "target_task_id": record.target_task_id,
            "source_department_id": record.source_department_id,
            "target_department_id": record.target_department_id,
            "target_service_id": record.target_service_id,
            "sender_principal_ref": record.sender_principal_ref,
            "sender_employee_id": record.sender_employee_id,
            "recipient_owner_ref": record.recipient_owner_ref,
            "evidence_refs": list(record.evidence_refs),
            "acceptance_criteria": list(record.acceptance_criteria),
            "sla_due_at": record.sla_due_at,
            "idempotency_key": record.idempotency_key,
            "correlation_id": record.correlation_id,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "status": record.status.value,
            "version": record.version,
            "responded_by_principal_ref": record.responded_by_principal_ref,
            "responded_by_employee_id": record.responded_by_employee_id,
            "responded_at": record.responded_at,
            "response_reason": record.response_reason,
            "history": [
                {
                    "from_status": item.from_status.value,
                    "to_status": item.to_status.value,
                    "actor_principal_ref": item.actor_principal_ref,
                    "actor_employee_id": item.actor_employee_id,
                    "occurred_at": item.occurred_at,
                    "reason": item.reason,
                }
                for item in record.history
            ],
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _deserialize(raw: str) -> HandoffRecord:
        data = json.loads(raw)
        scope_data = data["scope"]
        history = tuple(
            HandoffTransition(
                from_status=HandoffStatus(item["from_status"]),
                to_status=HandoffStatus(item["to_status"]),
                actor_principal_ref=item["actor_principal_ref"],
                actor_employee_id=item["actor_employee_id"],
                occurred_at=item["occurred_at"],
                reason=item.get("reason", ""),
            )
            for item in data.get("history", [])
        )
        return HandoffRecord(
            handoff_id=data["handoff_id"],
            scope=Scope(
                scope_data["group_id"],
                company_id=scope_data.get("company_id"),
                business_id=scope_data.get("business_id"),
            ),
            source_task_id=data["source_task_id"],
            target_task_id=data["target_task_id"],
            source_department_id=data["source_department_id"],
            target_department_id=data["target_department_id"],
            target_service_id=data["target_service_id"],
            sender_principal_ref=data["sender_principal_ref"],
            sender_employee_id=data["sender_employee_id"],
            recipient_owner_ref=data["recipient_owner_ref"],
            evidence_refs=tuple(data["evidence_refs"]),
            acceptance_criteria=tuple(data["acceptance_criteria"]),
            sla_due_at=data["sla_due_at"],
            idempotency_key=data["idempotency_key"],
            correlation_id=data["correlation_id"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            status=HandoffStatus(data["status"]),
            version=data["version"],
            responded_by_principal_ref=data.get("responded_by_principal_ref"),
            responded_by_employee_id=data.get("responded_by_employee_id"),
            responded_at=data.get("responded_at"),
            response_reason=data.get("response_reason", ""),
            history=history,
        )

    def get_scope(self, handoff_id: str) -> Scope:
        row = self._connection.execute(
            "SELECT group_id, company_id, business_id FROM group_task_handoffs WHERE handoff_id = ?",
            (handoff_id,),
        ).fetchone()
        if row is None:
            raise HandoffNotFound(handoff_id)
        return Scope(row[0], company_id=row[1], business_id=row[2])

    def create(self, record: HandoffRecord) -> HandoffRecord:
        if not isinstance(record, HandoffRecord):
            raise TypeError("record must be a HandoffRecord")
        if record.version != 1 or record.status != HandoffStatus.PROPOSED or record.history:
            raise ValueError("New handoffs must start Proposed at version 1")
        try:
            self._connection.execute(
                """
                INSERT INTO group_task_handoffs
                    (handoff_id, group_id, company_id, business_id, status,
                     version, idempotency_key, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.handoff_id, record.scope.group_id, record.scope.company_id,
                    record.scope.business_id, record.status.value, record.version,
                    record.idempotency_key, self._serialize(record),
                ),
            )
        except sqlite3.IntegrityError as exc:
            duplicate = self._connection.execute(
                "SELECT handoff_id FROM group_task_handoffs WHERE idempotency_key = ?",
                (record.idempotency_key,),
            ).fetchone()
            if duplicate is not None:
                raise HandoffIdempotencyConflict(record.idempotency_key) from exc
            raise HandoffAlreadyExists(record.handoff_id) from exc
        return record

    def get(self, handoff_id: str) -> HandoffRecord:
        row = self._connection.execute(
            "SELECT record_json FROM group_task_handoffs WHERE handoff_id = ?",
            (handoff_id,),
        ).fetchone()
        if row is None:
            raise HandoffNotFound(handoff_id)
        record = self._deserialize(row[0])
        if record.handoff_id != handoff_id:
            raise HandoffRepositoryError("Persisted handoff key does not match record ID")
        return record

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[HandoffRecord, ...]:
        """List handoffs for one exact Group/Company/Business scope."""
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM group_task_handoffs
             WHERE group_id = ? AND company_id IS ? AND business_id IS ?
             ORDER BY handoff_id
             LIMIT ?
            """,
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)

    def save(self, record: HandoffRecord, *, expected_version: int) -> HandoffRecord:
        if not isinstance(record, HandoffRecord):
            raise TypeError("record must be a HandoffRecord")
        if record.version != expected_version + 1:
            raise ValueError("Updated handoff version must be exactly expected_version + 1")
        current = self.get(record.handoff_id)
        immutable_fields = (
            "scope", "source_task_id", "target_task_id", "source_department_id",
            "target_department_id", "target_service_id", "sender_principal_ref",
            "sender_employee_id", "recipient_owner_ref", "evidence_refs",
            "acceptance_criteria", "sla_due_at", "idempotency_key",
            "correlation_id", "created_at",
        )
        if any(getattr(current, field) != getattr(record, field) for field in immutable_fields):
            raise HandoffRepositoryError("Handoff identity, scope, ownership and evidence fields are immutable")
        if (
            len(record.history) != len(current.history) + 1
            or record.history[:-1] != current.history
            or record.history[-1].from_status != current.status
            or record.history[-1].to_status != record.status
        ):
            raise HandoffRepositoryError("Handoff update must append exactly one valid transition")
        cursor = self._connection.execute(
            """
            UPDATE group_task_handoffs
               SET status = ?, version = ?, record_json = ?
             WHERE handoff_id = ? AND version = ?
            """,
            (
                record.status.value, record.version, self._serialize(record),
                record.handoff_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise HandoffConcurrencyConflict(record.handoff_id)
        return record



class HandoffEvidenceVerifier(Protocol):
    def verify_evidence_refs(
        self, evidence_refs: tuple[str, ...], *, source_task_id: str, scope: Scope,
    ) -> bool:
        """Confirm evidence exists, is integrity-verified and is bound to the source task."""
        ...


class HandoffAuditSink(Protocol):
    def record_handoff_event(
        self,
        *,
        principal_id: str,
        employee_id: str,
        handoff_id: str,
        scope: Scope,
        correlation_id: str,
        from_status: HandoffStatus | None,
        to_status: HandoffStatus,
        version: int,
        reason: str,
    ) -> None:
        """Persist a payload-free handoff event in the same unit of work."""
        ...


class TaskHandoffApplicationError(RuntimeError):
    """Raised when a cross-department handoff cannot safely progress."""


class TaskHandoffApplicationService:
    """Create and govern handoffs between approved department task packages."""

    def __init__(
        self,
        *,
        context_verifier: TrustedRequestContextVerifier,
        authorizer: ScopedTaskAuthorizer,
        package_binder: TaskEnvelopeCatalogBinder,
        task_repository: SQLiteTaskRepository,
        contract_repository: SQLiteTaskExecutionContractRepository,
        handoff_repository: SQLiteHandoffRepository,
        evidence_verifier: HandoffEvidenceVerifier,
        audit_sink: HandoffAuditSink,
        transaction_context: Callable,
        permission_refs: Mapping[HandoffStatus | str, str],
        clock: Callable[[], str] | None = None,
    ) -> None:
        if not callable(transaction_context):
            raise TypeError("A shared transaction context factory is required")
        connections = (
            getattr(task_repository, "_connection", None),
            getattr(contract_repository, "_connection", None),
            getattr(handoff_repository, "_connection", None),
        )
        if connections[0] is None or any(connection is not connections[0] for connection in connections[1:]):
            raise ValueError("Task, contract and handoff repositories must share one database connection")
        permissions = {}
        for status, permission in permission_refs.items():
            target = HandoffStatus(status)
            if not isinstance(permission, str) or not permission.strip():
                raise ValueError("Every supported handoff transition requires a permission reference")
            permissions[target] = permission.strip()
        if HandoffStatus.PROPOSED not in permissions or HandoffStatus.ACCEPTED not in permissions or HandoffStatus.REJECTED not in permissions:
            raise ValueError("Create, accept and reject permissions are mandatory")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.package_binder = package_binder
        self.task_repository = task_repository
        self.contract_repository = contract_repository
        self.handoff_repository = handoff_repository
        self.evidence_verifier = evidence_verifier
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = permissions
        self.clock = clock or (lambda: datetime.now().astimezone().isoformat())

    def _trusted(self, context: TrustedRequestContext):
        if not isinstance(context, TrustedRequestContext):
            raise TaskHandoffApplicationError("A verified trusted request context is required")
        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise TaskHandoffApplicationError("Trusted request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise TaskHandoffApplicationError("Context verifier returned an invalid trusted context")
        return trusted

    def create_handoff(
        self,
        context: TrustedRequestContext,
        *,
        handoff_id: str,
        source_task_id: str,
        target_task_id: str,
        evidence_refs: tuple[str, ...],
        acceptance_criteria: tuple[str, ...],
        sla_due_at: str,
        idempotency_key: str,
        correlation_id: str,
    ) -> HandoffRecord:
        trusted = self._trusted(context)
        source_scope = self.task_repository.get_scope(source_task_id)
        target_scope = self.task_repository.get_scope(target_task_id)
        if source_scope != target_scope:
            raise TaskHandoffApplicationError("Cross-department handoffs must remain within the same exact scope")
        permission = self.permission_refs[HandoffStatus.PROPOSED]
        try:
            self.authorizer.require_scope(trusted.principal.employee_id, permission, source_scope)
        except Exception as exc:
            raise TaskHandoffApplicationError("Foundation denied handoff creation for this actor or scope") from exc

        with self.transaction_context():
            source_task = self.task_repository.get(source_task_id)
            target_task = self.task_repository.get(target_task_id)
            if source_task.status != AssignmentStatus.COMPLETED:
                raise TaskHandoffApplicationError("Source task must be completed before handoff")
            if target_task.status != AssignmentStatus.DRAFT or target_task.assignee_id is not None:
                raise TaskHandoffApplicationError("Target task must be an unassigned Draft task")

            source_envelope = self.contract_repository.get(source_task_id)
            target_envelope = self.contract_repository.get(target_task_id)
            if source_envelope.scope != source_scope or target_envelope.scope != target_scope:
                raise TaskHandoffApplicationError("Task execution contract scope mismatch")
            source_package = self.package_binder.bind(source_envelope)
            target_package = self.package_binder.bind(target_envelope)
            if source_package.task.department_id == target_package.task.department_id:
                raise TaskHandoffApplicationError("Handoff must cross department boundaries")
            if not self.evidence_verifier.verify_evidence_refs(
                evidence_refs, source_task_id=source_task_id, scope=source_scope,
            ):
                raise TaskHandoffApplicationError("Handoff evidence is missing, unverified or not bound to the source task")

            now = self.clock()
            created = HandoffRecord(
                handoff_id=handoff_id,
                scope=source_scope,
                source_task_id=source_task_id,
                target_task_id=target_task_id,
                source_department_id=source_package.task.department_id,
                target_department_id=target_package.task.department_id,
                target_service_id=target_package.task.service_id,
                sender_principal_ref=trusted.principal.principal_id,
                sender_employee_id=trusted.principal.employee_id,
                recipient_owner_ref=target_package.task.owner_ref,
                evidence_refs=evidence_refs,
                acceptance_criteria=acceptance_criteria,
                sla_due_at=sla_due_at,
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
                created_at=now,
                updated_at=now,
            )
            self.handoff_repository.create(created)
            self.audit_sink.record_handoff_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                handoff_id=created.handoff_id,
                scope=created.scope,
                correlation_id=created.correlation_id,
                from_status=None,
                to_status=created.status,
                version=created.version,
                reason="handoff proposed",
            )
        return created

    def respond(
        self,
        context: TrustedRequestContext,
        handoff_id: str,
        *,
        decision: HandoffStatus | str,
        expected_version: int,
        reason: str = "",
    ) -> HandoffRecord:
        target = HandoffStatus(decision)
        if target not in {HandoffStatus.ACCEPTED, HandoffStatus.REJECTED}:
            raise ValueError("decision must be accepted or rejected")
        return self._transition(
            context, handoff_id, target=target, expected_version=expected_version, reason=reason,
        )

    def cancel(
        self,
        context: TrustedRequestContext,
        handoff_id: str,
        *,
        expected_version: int,
        reason: str,
    ) -> HandoffRecord:
        return self._transition(
            context, handoff_id, target=HandoffStatus.CANCELLED,
            expected_version=expected_version, reason=reason,
        )

    def escalate(
        self,
        context: TrustedRequestContext,
        handoff_id: str,
        *,
        expected_version: int,
        reason: str,
    ) -> HandoffRecord:
        return self._transition(
            context, handoff_id, target=HandoffStatus.ESCALATED,
            expected_version=expected_version, reason=reason,
        )

    def _transition(
        self,
        context: TrustedRequestContext,
        handoff_id: str,
        *,
        target: HandoffStatus,
        expected_version: int,
        reason: str,
    ) -> HandoffRecord:
        trusted = self._trusted(context)
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        scope = self.handoff_repository.get_scope(handoff_id)
        permission = self.permission_refs.get(target)
        if permission is None:
            raise TaskHandoffApplicationError("This handoff transition is not configured")
        try:
            self.authorizer.require_scope(trusted.principal.employee_id, permission, scope)
        except Exception as exc:
            raise TaskHandoffApplicationError("Foundation denied this handoff transition or scope") from exc

        with self.transaction_context():
            record = self.handoff_repository.get(handoff_id)
            if record.scope != scope:
                raise TaskHandoffApplicationError("Handoff scope changed during authorization")
            if record.version != expected_version:
                raise HandoffConcurrencyConflict(handoff_id)
            if target == HandoffStatus.ACCEPTED:
                target_task = self.task_repository.get(record.target_task_id)
                target_envelope = self.contract_repository.get(record.target_task_id)
                target_package = self.package_binder.bind(target_envelope)
                if target_task.scope != record.scope or target_task.status.value != "draft" or target_task.assignee_id is not None:
                    raise TaskHandoffApplicationError("Receiving task is no longer an unassigned Draft in the handoff scope")
                if (
                    target_package.task.department_id != record.target_department_id
                    or target_package.task.service_id != record.target_service_id
                    or target_package.task.owner_ref != record.recipient_owner_ref
                ):
                    raise TaskHandoffApplicationError("Receiving task no longer matches the accepted service owner")
            if target == HandoffStatus.ESCALATED:
                now = datetime.fromisoformat(self.clock().replace("Z", "+00:00"))
                due = datetime.fromisoformat(record.sla_due_at.replace("Z", "+00:00"))
                if now <= due:
                    raise TaskHandoffApplicationError("Handoff SLA has not expired")
            try:
                updated = HandoffLifecyclePolicy.transition(
                    record,
                    target=target,
                    actor_principal_ref=trusted.principal.principal_id,
                    actor_employee_id=trusted.principal.employee_id,
                    occurred_at=self.clock(),
                    reason=reason,
                )
            except HandoffTransitionError:
                raise
            self.handoff_repository.save(updated, expected_version=record.version)
            self.audit_sink.record_handoff_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                handoff_id=updated.handoff_id,
                scope=updated.scope,
                correlation_id=updated.correlation_id,
                from_status=record.status,
                to_status=updated.status,
                version=updated.version,
                reason=reason,
            )
        return updated
