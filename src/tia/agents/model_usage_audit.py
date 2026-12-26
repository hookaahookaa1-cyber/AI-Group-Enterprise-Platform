"""Idempotent relay for the transactional, payload-free TIA model-usage audit outbox.

This is deliberately separate from provider-tool billing/settlement reconciliation.
The SQLite outbox is committed with the model-usage lifecycle event; this relay
only appends an identity-resolved Foundation audit event and acknowledges it.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from typing import Protocol

from group_foundation.models import Scope
from group_foundation.repository import AuditEvent, RegistryRepository


class ModelUsageActorResolver(Protocol):
    def resolve_actor_id(self, *, actor_role_id: str, scope: Scope) -> str:
        """Resolve the authenticated workload actor for this exact role and scope."""

    def resolve_actor_id_for_worker(self, *, worker_id: str, actor_role_id: str, scope: Scope) -> str:
        """Resolve the authenticated employee for this exact claimed worker, role and scope."""


class ModelUsageAuditRelayError(RuntimeError):
    """Base error for model-usage audit delivery."""


class ModelUsageAuditIdentityError(ModelUsageAuditRelayError):
    """No trustworthy actor identity is available for the recorded role/scope."""


@dataclass(frozen=True, slots=True)
class ModelUsageOutboxRecord:
    outbox_id: str
    reservation_id: str
    event_type: str
    event_time: datetime
    group_id: str
    company_id: str
    business_id: str
    provider_id: str
    model_id: str
    task_id: str
    correlation_id: str
    idempotency_key: str
    actor_role_id: str
    target_id: str
    contract_version: str
    lifecycle_status: str
    failure_code: str | None
    foundation_actor_id: str | None
    worker_id: str | None = None
    task_attempt_id: str | None = None


@dataclass(frozen=True, slots=True)
class ModelUsageOutboxSnapshot:
    pending_count: int
    delivered_count: int
    oldest_pending_at: datetime | None
    oldest_pending_age_seconds: float | None
    quarantined_count: int = 0
    witness_required_count: int = 0


@dataclass(frozen=True, slots=True)
class ModelUsageWitnessRequiredItem:
    """Payload-free pointer for an EC-10 witness-required source event."""

    outbox_id: str
    reservation_id: str
    event_type: str
    business_id: str
    event_time: datetime


@dataclass(frozen=True, slots=True)
class ModelUsageRelayBatchResult:
    """Bounded delivery result safe for caller-owned schedulers and monitoring."""

    attempted_count: int
    delivered_count: int
    failed_outbox_ids: tuple[str, ...]
    pending_count: int
    oldest_pending_at: datetime | None
    oldest_pending_age_seconds: float | None


class SQLiteModelUsageAuditOutboxRelay:
    """Deliver only D05 FOUNDATION_ONLY usage events through the SQLite reference adapter."""

    _FOUNDATION_ONLY_EVENT_TYPES = frozenset({"reservation_created", "released_before_invocation"})
    _WITNESS_REQUIRED_EVENT_TYPES = frozenset({"invocation_counted", "invocation_outcome_uncertain"})

    def __init__(
        self,
        connection: sqlite3.Connection,
        repository: RegistryRepository,
        actor_resolver: ModelUsageActorResolver,
    ) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed SQLite connection is required")
        if repository is None or not callable(getattr(repository, "append_audit", None)):
            raise ValueError("a Foundation audit repository is required")
        if not callable(getattr(repository, "list_audit_events", None)):
            raise ValueError("Foundation repository must support audit event lookup for idempotent confirmation")
        if actor_resolver is None or not callable(getattr(actor_resolver, "resolve_actor_id", None)):
            raise ValueError("a trusted workload actor resolver is required")
        self.connection = connection
        self.connection.row_factory = sqlite3.Row
        self.repository = repository
        self.actor_resolver = actor_resolver

    @staticmethod
    def _record(row: sqlite3.Row) -> ModelUsageOutboxRecord:
        return ModelUsageOutboxRecord(
            outbox_id=row["outbox_id"], reservation_id=row["reservation_id"],
            event_type=row["event_type"], event_time=datetime.fromisoformat(row["event_time"]),
            group_id=row["group_id"], company_id=row["company_id"], business_id=row["business_id"],
            provider_id=row["provider_id"], model_id=row["model_id"], task_id=row["task_id"],
            correlation_id=row["correlation_id"], idempotency_key=row["idempotency_key"],
            actor_role_id=row["actor_role_id"], target_id=row["target_id"],
            contract_version=row["contract_version"], lifecycle_status=row["lifecycle_status"],
            failure_code=row["failure_code"], foundation_actor_id=row["foundation_actor_id"],
            worker_id=row["worker_id"], task_attempt_id=row["task_attempt_id"],
        )

    def pending(self, *, limit: int = 100) -> tuple[ModelUsageOutboxRecord, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self.connection.execute(
            """SELECT * FROM tia_model_usage_audit_outbox
            WHERE delivery_state='PENDING'
              AND event_type IN ('reservation_created','released_before_invocation')
            ORDER BY event_time,outbox_id LIMIT ?""", (limit,),
        ).fetchall()
        return tuple(self._record(row) for row in rows)

    def witness_required(self, *, limit: int = 100) -> tuple[ModelUsageWitnessRequiredItem, ...]:
        """Read-only, payload-free inventory of pending EC-10 WITNESS_REQUIRED outcomes."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self.connection.execute(
            """SELECT outbox_id,reservation_id,event_type,business_id,event_time
            FROM tia_model_usage_audit_outbox
            WHERE delivery_state='PENDING'
              AND event_type IN ('invocation_counted','invocation_outcome_uncertain')
            ORDER BY event_time,outbox_id LIMIT ?""",
            (limit,),
        ).fetchall()
        return tuple(
            ModelUsageWitnessRequiredItem(
                outbox_id=row["outbox_id"],
                reservation_id=row["reservation_id"],
                event_type=row["event_type"],
                business_id=row["business_id"],
                event_time=datetime.fromisoformat(row["event_time"]),
            )
            for row in rows
        )

    @staticmethod
    def _scope_key(item: ModelUsageOutboxRecord) -> str:
        return f"business:{item.business_id}"

    @staticmethod
    def _reason(item: ModelUsageOutboxRecord) -> str:
        # Explicit allowlist: never serialize details_json, prompts, tokens, costs or outputs.
        fields = (
            ("provider_id", item.provider_id), ("model_id", item.model_id),
            ("target_id", item.target_id), ("contract_version", item.contract_version),
            ("task_id", item.task_id), ("reservation_id", item.reservation_id),
            ("idempotency_key", item.idempotency_key), ("actor_role_id", item.actor_role_id),
            ("worker_id", item.worker_id or ""), ("task_attempt_id", item.task_attempt_id or ""),
            ("lifecycle_status", item.lifecycle_status),
        )
        if item.failure_code:
            fields += (("failure_code", item.failure_code),)
        return ";".join(f"{key}={value}" for key, value in fields)

    def _same_event(self, existing: AuditEvent, expected: AuditEvent) -> bool:
        return all(getattr(existing, key) == getattr(expected, key) for key in (
            "event_id", "actor_id", "action", "resource_type", "resource_id",
            "scope_key", "outcome", "reason", "occurred_at", "correlation_id",
        ))

    def _confirm_existing(self, expected: AuditEvent) -> bool:
        events = self.repository.list_audit_events(
            resource_type=expected.resource_type, resource_id=expected.resource_id,
        )
        matches = [event for event in events if event.event_id == expected.event_id]
        if not matches:
            return False
        if len(matches) != 1 or not self._same_event(matches[0], expected):
            raise ModelUsageAuditRelayError("Foundation event ID exists with different immutable content")
        return True

    def snapshot(self, *, observed_at: datetime | None = None) -> ModelUsageOutboxSnapshot:
        """Return payload-free delivery counters and oldest-pending age for monitoring.

        observed_at makes age calculations deterministic in tests and consistent
        across a caller-owned scheduler's health checks.
        """
        observed = observed_at or datetime.now(timezone.utc)
        if not isinstance(observed, datetime) or observed.tzinfo is None or observed.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware")
        observed = observed.astimezone(timezone.utc)
        row = self.connection.execute(
            """SELECT
                SUM(CASE WHEN delivery_state='PENDING' THEN 1 ELSE 0 END) AS pending_count,
                SUM(CASE WHEN delivery_state='DELIVERED' THEN 1 ELSE 0 END) AS delivered_count,
                MIN(CASE WHEN delivery_state='PENDING' THEN event_time END) AS oldest_pending_at,
                SUM(CASE WHEN delivery_state='PENDING'
                    AND event_type IN ('invocation_counted','invocation_outcome_uncertain')
                    THEN 1 ELSE 0 END) AS witness_required_count
            FROM tia_model_usage_audit_outbox"""
        ).fetchone()
        oldest = datetime.fromisoformat(row["oldest_pending_at"]) if row["oldest_pending_at"] else None
        age_seconds = max(0.0, (observed - oldest.astimezone(timezone.utc)).total_seconds()) if oldest else None
        return ModelUsageOutboxSnapshot(
            pending_count=int(row["pending_count"] or 0),
            delivered_count=int(row["delivered_count"] or 0),
            oldest_pending_at=oldest,
            oldest_pending_age_seconds=age_seconds,
            witness_required_count=int(row["witness_required_count"] or 0),
        )

    def relay_one(self, outbox_id: str) -> bool:
        row = self.connection.execute(
            "SELECT * FROM tia_model_usage_audit_outbox WHERE outbox_id=?", (outbox_id,),
        ).fetchone()
        if row is None:
            raise ModelUsageAuditRelayError("model-usage outbox record does not exist")
        item = self._record(row)
        if row["delivery_state"] == "DELIVERED":
            return False
        if item.event_type in self._WITNESS_REQUIRED_EVENT_TYPES:
            raise ModelUsageAuditRelayError(
                "model-usage event requires EC-10 witness; SQLite Foundation-only relay cannot append or ACK it"
            )
        if item.event_type not in self._FOUNDATION_ONLY_EVENT_TYPES:
            raise ModelUsageAuditRelayError("unsupported model-usage audit event type")
        scope = Scope(group_id=item.group_id, company_id=item.company_id, business_id=item.business_id)
        actor_id = item.foundation_actor_id
        if actor_id is None:
            if item.worker_id is not None:
                resolve_worker_actor = getattr(self.actor_resolver, "resolve_actor_id_for_worker", None)
                if not callable(resolve_worker_actor) or not item.task_attempt_id:
                    raise ModelUsageAuditIdentityError("worker-bound model usage requires an exact worker actor resolver and task attempt ID")
                candidate_actor_id = resolve_worker_actor(
                    worker_id=item.worker_id, actor_role_id=item.actor_role_id, scope=scope,
                )
            else:
                candidate_actor_id = self.actor_resolver.resolve_actor_id(
                    actor_role_id=item.actor_role_id, scope=scope,
                )
            if not isinstance(candidate_actor_id, str) or not candidate_actor_id.strip():
                raise ModelUsageAuditIdentityError("trusted actor resolver returned no authenticated actor ID")
            # Freeze the resolved principal before the first external append. A
            # restart or credential rotation must not change the immutable actor
            # recorded for this outbox event.
            self.connection.execute("BEGIN IMMEDIATE")
            try:
                self.connection.execute(
                    """UPDATE tia_model_usage_audit_outbox SET foundation_actor_id=?
                    WHERE outbox_id=? AND foundation_actor_id IS NULL""",
                    (candidate_actor_id, item.outbox_id),
                )
                stored_actor = self.connection.execute(
                    "SELECT foundation_actor_id FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
                    (item.outbox_id,),
                ).fetchone()
                if stored_actor is None or not stored_actor["foundation_actor_id"]:
                    raise ModelUsageAuditRelayError("resolved Foundation actor could not be persisted")
                actor_id = stored_actor["foundation_actor_id"]
                self.connection.commit()
            except BaseException:
                if self.connection.in_transaction:
                    self.connection.rollback()
                raise
        expected = AuditEvent(
            event_id=item.outbox_id, actor_id=actor_id,
            action=f"tia.model_usage.{item.event_type}",
            resource_type="tia_model_usage", resource_id=item.reservation_id,
            scope_key=self._scope_key(item), outcome=item.lifecycle_status,
            reason=self._reason(item), occurred_at=item.event_time.isoformat(),
            correlation_id=item.correlation_id,
        )
        if not self._confirm_existing(expected):
            repository_connection = getattr(self.repository, "connection", None)
            try:
                foundation_transaction = getattr(self.repository, "transaction", None)
                if (isinstance(repository_connection, sqlite3.Connection)
                        and callable(foundation_transaction)
                        and not repository_connection.in_transaction):
                    # Let the repository own commit, rollback and read-model refresh
                    # whenever the connection is idle.
                    with foundation_transaction():
                        self.repository.append_audit(expected)
                else:
                    # Preserve the established shared-connection behavior for a
                    # repository that already has its initialization/caller transaction.
                    self.repository.append_audit(expected)
                    if isinstance(repository_connection, sqlite3.Connection) and repository_connection.in_transaction:
                        repository_connection.commit()
            except Exception:
                # If the repository still has an open transaction, the append was
                # not durably confirmed. Roll it back before checking for a prior
                # commit (the commit itself may have succeeded before an error).
                if isinstance(repository_connection, sqlite3.Connection) and repository_connection.in_transaction:
                    repository_connection.rollback()
                    reload_read_model = getattr(self.repository, "_load_records", None)
                    if callable(reload_read_model):
                        reload_read_model()
                if not self._confirm_existing(expected):
                    raise
            except BaseException:
                # Cancellation must never leave a Foundation transaction open or
                # allow the source outbox to be acknowledged on an uncommitted row.
                if isinstance(repository_connection, sqlite3.Connection) and repository_connection.in_transaction:
                    repository_connection.rollback()
                    reload_read_model = getattr(self.repository, "_load_records", None)
                    if callable(reload_read_model):
                        reload_read_model()
                raise
        # Ack is deliberately after Foundation append/confirmation. If this write
        # fails, the next relay re-confirms the deterministic Foundation event.
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            changed = self.connection.execute(
                """UPDATE tia_model_usage_audit_outbox
                SET delivery_state='DELIVERED', delivered_at=?, foundation_event_id=?
                WHERE outbox_id=? AND delivery_state='PENDING'""",
                (datetime.now(timezone.utc).isoformat(), item.outbox_id, item.outbox_id),
            ).rowcount
            if changed != 1:
                current = self.connection.execute(
                    "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
                    (item.outbox_id,),
                ).fetchone()
                if current is None or current["delivery_state"] != "DELIVERED" or current["foundation_event_id"] != item.outbox_id:
                    raise ModelUsageAuditRelayError("outbox acknowledgement compare-and-set failed")
            self.connection.commit()
            return changed == 1
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def relay_batch(self, *, limit: int = 100) -> ModelUsageRelayBatchResult:
        """Attempt one bounded batch, isolating per-event failures for scheduler progress.

        Failure details are intentionally not returned: exception messages may contain
        provider/Foundation internals. Failed event IDs remain pending for a later retry.
        """
        batch = self.pending(limit=limit)
        delivered = 0
        failed: list[str] = []
        for item in batch:
            try:
                if self.relay_one(item.outbox_id):
                    delivered += 1
            except Exception:
                failed.append(item.outbox_id)
        health = self.snapshot()
        return ModelUsageRelayBatchResult(
            attempted_count=len(batch),
            delivered_count=delivered,
            failed_outbox_ids=tuple(failed),
            pending_count=health.pending_count,
            oldest_pending_at=health.oldest_pending_at,
            oldest_pending_age_seconds=health.oldest_pending_age_seconds,
        )

    def relay_pending(self, *, limit: int = 100) -> int:
        delivered = 0
        for item in self.pending(limit=limit):
            if self.relay_one(item.outbox_id):
                delivered += 1
        return delivered
