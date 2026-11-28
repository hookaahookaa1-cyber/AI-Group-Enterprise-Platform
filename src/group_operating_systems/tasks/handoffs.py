"""Evidence-backed cross-department handoff contracts and workflow."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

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
            datetime.fromisoformat(self.sla_due_at.replace("Z", "+00:00"))
            datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
            object.__setattr__(self, "status", HandoffStatus(self.status))
        except (TypeError, ValueError) as exc:
            raise ValueError("Handoff timestamps or status are invalid") from exc
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Handoff version must be a positive integer")
        if self.status in {HandoffStatus.ACCEPTED, HandoffStatus.REJECTED}:
            if not all((self.responded_by_principal_ref, self.responded_by_employee_id, self.responded_at)):
                raise ValueError("Responded handoffs require responder identity and timestamp")
        if self.status == HandoffStatus.REJECTED and not self.response_reason.strip():
            raise ValueError("Rejected handoffs require a reason")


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
        self._connection.execute(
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
            """
        )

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

    def save(self, record: HandoffRecord, *, expected_version: int) -> HandoffRecord:
        if not isinstance(record, HandoffRecord):
            raise TypeError("record must be a HandoffRecord")
        if record.version != expected_version + 1:
            raise ValueError("Updated handoff version must be exactly expected_version + 1")
        current = self.get(record.handoff_id)
        if current.scope != record.scope or current.idempotency_key != record.idempotency_key:
            raise HandoffRepositoryError("Handoff scope and idempotency key are immutable")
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
