"""Durable SQLite reference store for queued TIA agent tasks.

The store persists task envelopes and validated results with idempotent creation,
lease-based claims and bounded retries. It does not authorize, execute models,
or connect a production queue.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import hashlib
import json
import sqlite3
from typing import Mapping, Protocol
from uuid import uuid4

from group_foundation.models import Scope
from .contracts import AgentTaskEnvelope, AgentTaskResult, validate_result_for_task
from .recovery import AgentEffectClass, AgentExecutionPolicy
from .model_routing import DataClassification


class AgentTaskStoreError(RuntimeError):
    """Base error for durable task-store operations."""


class AgentTaskConflict(AgentTaskStoreError):
    """An idempotency key was reused for a different task payload."""


class AgentTaskLeaseError(AgentTaskStoreError):
    """A task lease is missing, expired or no longer owned by the caller."""


class StoredTaskState(StrEnum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    BLOCKED = "BLOCKED"
    DEAD_LETTER = "DEAD_LETTER"


@dataclass(frozen=True, slots=True)
class AgentTaskLease:
    task: AgentTaskEnvelope
    claim_token: str
    attempts: int
    lease_expires_at: datetime
    fencing_generation: int = 0
    worker_id: str | None = None
    attempt_id: str | None = None


@dataclass(frozen=True, slots=True)
class AgentTaskAttemptEvent:
    event_id: str
    task_id: str
    attempt_id: str | None
    attempt_number: int
    worker_id: str | None
    fencing_generation: int
    event_type: str
    occurred_at: datetime
    error_code: str | None = None
    lease_expires_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class StoredAgentTask:
    task: AgentTaskEnvelope
    state: StoredTaskState
    attempts: int
    max_attempts: int
    available_at: datetime
    created_at: datetime
    updated_at: datetime
    last_error: str | None
    result: AgentTaskResult | None
    selected_worker_id: str | None = None
    last_attempt_id: str | None = None


class AgentTaskStore(Protocol):
    """Provider-neutral task lease/state contract used by TIA workers and ledgers."""

    @property
    def connection(self): ...

    def enqueue(
        self, task: AgentTaskEnvelope, *, now: datetime | None = None,
        max_attempts: int | None = None,
    ) -> bool: ...

    def configure_workforce_candidate_resolution(
        self, resolver, *, required: bool = True,
        allow_initial_alternate_claims: bool = False,
    ) -> None: ...

    def prepare_claim_intent(
        self, claim_intent_id: str, *, worker_id: str | None = None,
        now: datetime | None = None,
    ) -> str: ...

    def acknowledge_claim_intent(
        self, claim_intent_id: str, *, worker_id: str | None = None,
        now: datetime | None = None,
    ) -> bool: ...

    def claim(
        self, *, limit: int = 1, now: datetime | None = None,
        worker_id: str | None = None, claim_intent_id: str | None = None,
    ) -> tuple[AgentTaskLease, ...]: ...

    def renew(
        self, task_id: str, claim_token: str, *, now: datetime | None = None,
        fencing_generation: int | None = None,
    ) -> datetime: ...

    def complete(
        self, task_id: str, claim_token: str, result: AgentTaskResult, *,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None: ...

    def retry(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, delay_seconds: int = 0,
        fencing_generation: int | None = None,
    ) -> StoredTaskState: ...

    def require_review(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None: ...

    def fail_permanently(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None: ...

    def is_lease_current(
        self, task_id: str, fencing_generation: int, *, now: datetime | None = None,
    ) -> bool: ...

    def is_attempt_current(
        self, task_id: str, worker_id: str, attempt_id: str,
        fencing_generation: int, *, now: datetime | None = None,
    ) -> bool: ...

    def get(self, task_id: str) -> StoredAgentTask | None: ...

    def list_attempt_events(
        self, task_id: str, *, attempt_id: str | None = None, limit: int = 100,
    ) -> tuple[AgentTaskAttemptEvent, ...]: ...


def _timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _fence_predicate(fencing_generation: int | None) -> tuple[str, tuple[int, ...]]:
    if fencing_generation is None:
        return "", ()
    if isinstance(fencing_generation, bool) or not isinstance(fencing_generation, int) or fencing_generation < 1:
        raise ValueError("fencing_generation must be a positive integer")
    return " AND fencing_generation=?", (fencing_generation,)


def _decode_task(raw: str) -> AgentTaskEnvelope:
    data = json.loads(raw)
    scope = data["scope"]
    policy_data = data.get("execution_policy")
    policy = None
    if policy_data is not None:
        policy = AgentExecutionPolicy(
            policy_version=policy_data["policy_version"],
            primary_worker_id=policy_data["primary_worker_id"],
            allowed_alternate_worker_ids=tuple(policy_data["allowed_alternate_worker_ids"]),
            allowed_role_ids=tuple(policy_data["allowed_role_ids"]),
            max_same_worker_retries=policy_data["max_same_worker_retries"],
            max_failovers=policy_data["max_failovers"],
            retry_backoff_seconds=tuple(policy_data["retry_backoff_seconds"]),
            effect_class=AgentEffectClass(policy_data["effect_class"]),
        )
    return AgentTaskEnvelope(
        task_id=data["task_id"], role_id=data["role_id"],
        scope=Scope(scope["group_id"], scope["company_id"], scope["business_id"]),
        correlation_id=data["correlation_id"], request_id=data["request_id"],
        input_contract=data["input_contract"], input_payload=data["input_payload"],
        expected_output_contract=data["expected_output_contract"],
        idempotency_key=data["idempotency_key"],
        created_at=datetime.fromisoformat(data["created_at"]),
        deadline_at=datetime.fromisoformat(data["deadline_at"]),
        attempt_limit=data["attempt_limit"], constraints=tuple(data["constraints"]),
        requested_capabilities=tuple(data["requested_capabilities"]),
        execution_policy=policy,
        data_classification=DataClassification(data.get("data_classification", DataClassification.BUSINESS_CONFIDENTIAL.value)),
    )


def _encode_task(task: AgentTaskEnvelope) -> str:
    data = {
        "task_id": task.task_id, "role_id": task.role_id,
        "scope": {
            "group_id": task.scope.group_id,
            "company_id": task.scope.company_id,
            "business_id": task.scope.business_id,
        },
        "correlation_id": task.correlation_id, "request_id": task.request_id,
        "input_contract": task.input_contract, "input_payload": dict(task.input_payload),
        "expected_output_contract": task.expected_output_contract,
        "idempotency_key": task.idempotency_key,
        "created_at": _timestamp(task.created_at), "deadline_at": _timestamp(task.deadline_at),
        "attempt_limit": task.attempt_limit, "constraints": list(task.constraints),
        "requested_capabilities": list(task.requested_capabilities),
    }
    # Preserve the legacy JSON/digest for the default confidential classification.
    # Non-default classifications must survive persistence; otherwise a reviewed
    # low-sensitivity task silently rehydrates as confidential and cannot route.
    if task.data_classification != DataClassification.BUSINESS_CONFIDENTIAL:
        data["data_classification"] = task.data_classification.value
    if task.execution_policy is not None:
        policy = task.execution_policy
        data["execution_policy"] = {
            "policy_version": policy.policy_version,
            "primary_worker_id": policy.primary_worker_id,
            "allowed_alternate_worker_ids": list(policy.allowed_alternate_worker_ids),
            "allowed_role_ids": list(policy.allowed_role_ids),
            "max_same_worker_retries": policy.max_same_worker_retries,
            "max_failovers": policy.max_failovers,
            "retry_backoff_seconds": list(policy.retry_backoff_seconds),
            "effect_class": policy.effect_class.value,
        }
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _encode_result(result: AgentTaskResult) -> str:
    return json.dumps({
        "task_id": result.task_id, "role_id": result.role_id,
        "scope": {
            "group_id": result.scope.group_id,
            "company_id": result.scope.company_id,
            "business_id": result.scope.business_id,
        },
        "correlation_id": result.correlation_id, "status": result.status.value,
        "output_contract": result.output_contract,
        "output_payload": dict(result.output_payload),
        "evidence_ids": list(result.evidence_ids), "warnings": list(result.warnings),
        "started_at": _timestamp(result.started_at), "finished_at": _timestamp(result.finished_at),
        "usage_metadata": dict(result.usage_metadata or {}),
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _decode_result(raw: str) -> AgentTaskResult:
    data = json.loads(raw)
    scope = data["scope"]
    return AgentTaskResult(
        task_id=data["task_id"], role_id=data["role_id"],
        scope=Scope(scope["group_id"], scope["company_id"], scope["business_id"]),
        correlation_id=data["correlation_id"], status=data["status"],
        output_contract=data["output_contract"], output_payload=data["output_payload"],
        evidence_ids=tuple(data["evidence_ids"]), warnings=tuple(data["warnings"]),
        started_at=datetime.fromisoformat(data["started_at"]),
        finished_at=datetime.fromisoformat(data["finished_at"]),
        usage_metadata=data["usage_metadata"],
    )


class SQLiteAgentTaskStore:
    """Development/reference adapter; caller owns the shared SQLite connection."""

    @property
    def connection(self) -> sqlite3.Connection:
        """Provider-neutral connection identity for exact transaction composition."""
        return self.db

    def __init__(
        self, connection: sqlite3.Connection, *, lease_seconds: int = 60,
        max_attempts: int = 3, workforce_candidate_resolver=None,
        require_governed_candidate_resolution: bool = False,
        allow_initial_alternate_claims: bool = False,
    ) -> None:
        if connection is None:
            raise ValueError("a SQLite connection is required")
        if connection.in_transaction:
            raise RuntimeError("SQLiteAgentTaskStore cannot initialize schema inside an active transaction")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        if not isinstance(require_governed_candidate_resolution, bool):
            raise TypeError("require_governed_candidate_resolution must be boolean")
        if not isinstance(allow_initial_alternate_claims, bool):
            raise TypeError("allow_initial_alternate_claims must be boolean")
        if allow_initial_alternate_claims and (
            workforce_candidate_resolver is None or not require_governed_candidate_resolution
        ):
            raise ValueError("initial alternate claims require mandatory authoritative workforce resolution")
        self.workforce_candidate_resolver = workforce_candidate_resolver
        self.require_governed_candidate_resolution = require_governed_candidate_resolution
        self.allow_initial_alternate_claims = allow_initial_alternate_claims
        if workforce_candidate_resolver is not None:
            profile_repository = getattr(workforce_candidate_resolver, "profile_repository", None)
            if profile_repository is None or getattr(profile_repository, "connection", None) is not connection:
                raise ValueError("workforce candidate resolver must share the task store SQLite connection")
        if require_governed_candidate_resolution and workforce_candidate_resolver is None:
            raise ValueError("governed candidate resolution requires an authoritative workforce resolver")
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tia_agent_tasks (
                task_id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                task_json TEXT NOT NULL,
                task_digest TEXT NOT NULL,
                state TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL,
                available_at TEXT NOT NULL,
                claim_token TEXT,
                lease_expires_at TEXT,
                fencing_generation INTEGER NOT NULL DEFAULT 0,
                selected_worker_id TEXT,
                last_attempt_id TEXT,
                result_json TEXT,
                last_error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(business_id, idempotency_key)
            )
        """)
        columns = {row["name"] for row in self.db.execute("PRAGMA table_info(tia_agent_tasks)").fetchall()}
        if "fencing_generation" not in columns:
            self.db.execute(
                "ALTER TABLE tia_agent_tasks ADD COLUMN fencing_generation INTEGER NOT NULL DEFAULT 0"
            )
        if "selected_worker_id" not in columns:
            self.db.execute("ALTER TABLE tia_agent_tasks ADD COLUMN selected_worker_id TEXT")
        if "last_attempt_id" not in columns:
            self.db.execute("ALTER TABLE tia_agent_tasks ADD COLUMN last_attempt_id TEXT")
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tia_agent_tasks_ready "
            "ON tia_agent_tasks(state, available_at, created_at)"
        )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tia_agent_tasks_lease "
            "ON tia_agent_tasks(state, lease_expires_at)"
        )
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tia_agent_task_attempt_events (
                event_id TEXT PRIMARY KEY, task_id TEXT NOT NULL, attempt_id TEXT,
                attempt_number INTEGER NOT NULL, worker_id TEXT, fencing_generation INTEGER NOT NULL,
                event_type TEXT NOT NULL, occurred_at TEXT NOT NULL, error_code TEXT,
                lease_expires_at TEXT,
                FOREIGN KEY(task_id) REFERENCES tia_agent_tasks(task_id)
            )
        """)
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_tia_agent_attempt_events_task ON tia_agent_task_attempt_events(task_id, occurred_at, event_id)")
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_tia_agent_attempt_events_attempt ON tia_agent_task_attempt_events(attempt_id, occurred_at)")
        self.db.execute("""
            CREATE TRIGGER IF NOT EXISTS tia_agent_attempt_events_no_update
            BEFORE UPDATE ON tia_agent_task_attempt_events
            BEGIN SELECT RAISE(ABORT, 'task attempt history is append-only'); END
        """)
        self.db.execute("""
            CREATE TRIGGER IF NOT EXISTS tia_agent_attempt_events_no_delete
            BEFORE DELETE ON tia_agent_task_attempt_events
            BEGIN SELECT RAISE(ABORT, 'task attempt history is append-only'); END
        """)
        self.db.commit()

    def configure_workforce_candidate_resolution(
        self, resolver, *, required: bool = True,
        allow_initial_alternate_claims: bool = False,
    ) -> None:
        """Install the authoritative resolver before any governed task claims."""
        if not isinstance(required, bool) or not isinstance(allow_initial_alternate_claims, bool):
            raise TypeError("required and allow_initial_alternate_claims must be boolean")
        if allow_initial_alternate_claims and not required:
            raise ValueError("initial alternate claims require mandatory workforce resolution")
        if self.db.in_transaction:
            raise AgentTaskStoreError("workforce resolution cannot be configured during an active transaction")
        if resolver is None or getattr(
            getattr(resolver, "profile_repository", None), "connection", None,
        ) is not self.db:
            raise ValueError("workforce resolver must share the exact task-store SQLite connection")
        self.workforce_candidate_resolver = resolver
        self.require_governed_candidate_resolution = required
        self.allow_initial_alternate_claims = allow_initial_alternate_claims

    def _reconcile_capacity_reservations(self, *, occurred_at: datetime) -> None:
        """Release safe orphans and fail closed on any active governed task without its exact slot."""
        resolver = self.workforce_candidate_resolver
        if resolver is None:
            return
        reservations = self.db.execute(
            """SELECT r.task_id,r.employee_id,r.group_id,t.state,t.selected_worker_id,t.task_json
            FROM group_agent_task_reservations r
            LEFT JOIN tia_agent_tasks t ON t.task_id=r.task_id
            WHERE r.status='reserved'"""
        ).fetchall()
        for row in reservations:
            task_is_active_owner = (
                row["state"] == StoredTaskState.IN_PROGRESS.value
                and row["selected_worker_id"] == row["employee_id"]
                and row["task_json"] is not None
                and _decode_task(row["task_json"]).scope.group_id == row["group_id"]
            )
            if not task_is_active_owner:
                self._release_worker_capacity(row["task_id"], occurred_at=occurred_at)

        active_rows = self.db.execute(
            """SELECT task_id,task_json,selected_worker_id
            FROM tia_agent_tasks WHERE state=?""",
            (StoredTaskState.IN_PROGRESS.value,),
        ).fetchall()
        for row in active_rows:
            task = _decode_task(row["task_json"])
            if task.execution_policy is None:
                continue
            worker_id = row["selected_worker_id"]
            if worker_id not in (
                task.execution_policy.primary_worker_id,
                *task.execution_policy.allowed_alternate_worker_ids,
            ):
                raise AgentTaskStoreError(
                    "active governed task worker is outside its immutable candidate policy; capacity claims are paused"
                )
            reservation = self.db.execute(
                """SELECT employee_id,group_id,status
                FROM group_agent_task_reservations WHERE task_id=?""",
                (row["task_id"],),
            ).fetchone()
            if (
                reservation is None
                or reservation["status"] != "reserved"
                or reservation["employee_id"] != worker_id
                or reservation["group_id"] != task.scope.group_id
            ):
                raise AgentTaskStoreError(
                    "active governed task is missing its exact worker capacity reservation; claims are paused"
                )

    def _release_worker_capacity(self, task_id: str, *, occurred_at: datetime) -> None:
        resolver = self.workforce_candidate_resolver
        if resolver is None:
            return
        resolver.profile_repository.release_task_slot(
            task_id, updated_at=_timestamp(occurred_at),
        )

    def _append_attempt_event(
        self, task_id: str, event_type: str, *, occurred_at: datetime,
        error_code: str | None = None, lease_expires_at: datetime | None = None,
        attempt_id: str | None = None,
    ) -> None:
        row = self.db.execute(
            "SELECT attempts,selected_worker_id,last_attempt_id,fencing_generation FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        if row is None:
            raise AgentTaskStoreError("task attempt event requires an existing task")
        try:
            self.db.execute(
                """INSERT INTO tia_agent_task_attempt_events
                (event_id,task_id,attempt_id,attempt_number,worker_id,fencing_generation,
                 event_type,occurred_at,error_code,lease_expires_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (uuid4().hex, task_id, attempt_id if attempt_id is not None else row["last_attempt_id"],
                 row["attempts"], row["selected_worker_id"], row["fencing_generation"],
                 event_type, _timestamp(occurred_at), error_code,
                 _timestamp(lease_expires_at) if lease_expires_at is not None else None),
            )
        except BaseException:
            if self.db.in_transaction:
                self.db.rollback()
            raise

    def list_attempt_events(
        self, task_id: str, *, attempt_id: str | None = None, limit: int = 100,
    ) -> tuple[AgentTaskAttemptEvent, ...]:
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be non-empty text")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        if attempt_id is None:
            rows = self.db.execute(
                "SELECT * FROM tia_agent_task_attempt_events WHERE task_id=? ORDER BY rowid LIMIT ?",
                (task_id, limit),
            ).fetchall()
        else:
            rows = self.db.execute(
                "SELECT * FROM tia_agent_task_attempt_events WHERE task_id=? AND attempt_id=? ORDER BY rowid LIMIT ?",
                (task_id, attempt_id, limit),
            ).fetchall()
        return tuple(AgentTaskAttemptEvent(
            event_id=row["event_id"], task_id=row["task_id"], attempt_id=row["attempt_id"],
            attempt_number=row["attempt_number"], worker_id=row["worker_id"],
            fencing_generation=row["fencing_generation"], event_type=row["event_type"],
            occurred_at=datetime.fromisoformat(row["occurred_at"]), error_code=row["error_code"],
            lease_expires_at=datetime.fromisoformat(row["lease_expires_at"]) if row["lease_expires_at"] else None,
        ) for row in rows)

    def enqueue(
        self, task: AgentTaskEnvelope, *, now: datetime | None = None,
        max_attempts: int | None = None,
    ) -> bool:
        if not isinstance(task, AgentTaskEnvelope):
            raise TypeError("task must be an AgentTaskEnvelope")
        requested_limit = self.max_attempts if max_attempts is None else max_attempts
        attempts_limit = min(requested_limit, task.attempt_limit)
        if isinstance(attempts_limit, bool) or not isinstance(attempts_limit, int) or not 1 <= attempts_limit <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        instant = now or datetime.now(timezone.utc)
        now_text = _timestamp(instant)
        if task.deadline_at <= instant:
            raise ValueError("cannot enqueue a task whose deadline has passed")
        task_json = _encode_task(task)
        digest = hashlib.sha256(task_json.encode("utf-8")).hexdigest()
        cursor = self.db.execute(
            """INSERT OR IGNORE INTO tia_agent_tasks
            (task_id,business_id,idempotency_key,task_json,task_digest,state,attempts,
             max_attempts,available_at,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (task.task_id, task.scope.business_id, task.idempotency_key, task_json,
             digest, StoredTaskState.PENDING.value, 0, attempts_limit, now_text,
             now_text, now_text),
        )
        self.db.commit()
        if cursor.rowcount == 1:
            return True
        existing = self.db.execute(
            "SELECT task_id,task_digest FROM tia_agent_tasks WHERE business_id=? AND idempotency_key=?",
            (task.scope.business_id, task.idempotency_key),
        ).fetchone()
        if existing is None or existing["task_id"] != task.task_id or existing["task_digest"] != digest:
            raise AgentTaskConflict("idempotency key already belongs to a different task")
        return False

    def claim(
        self, *, limit: int = 1, now: datetime | None = None,
        worker_id: str | None = None,
    ) -> tuple[AgentTaskLease, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("claim limit must be between 1 and 100")
        if worker_id is not None and (not isinstance(worker_id, str) or not worker_id.strip()):
            raise ValueError("worker_id must be non-empty text when supplied")
        instant = now or datetime.now(timezone.utc)
        instant_text = _timestamp(instant)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            expired = self.db.execute(
                """SELECT task_id FROM tia_agent_tasks
                WHERE state=? AND lease_expires_at<=?""",
                (StoredTaskState.IN_PROGRESS.value, instant_text),
            ).fetchall()
            for row in expired:
                # An expired lease may hide an external effect whose outcome is
                # unknown (worker crash, lost response, or cancellation). Never
                # return it to PENDING without an explicit reconciliation decision.
                self.db.execute(
                    """UPDATE tia_agent_tasks SET state=?,claim_token=NULL,
                    lease_expires_at=NULL,last_error=?,updated_at=?
                    WHERE task_id=? AND state=? AND lease_expires_at<=?""",
                    (StoredTaskState.NEEDS_REVIEW.value, "LEASE_EXPIRED_OUTCOME_UNKNOWN",
                     instant_text, row["task_id"], StoredTaskState.IN_PROGRESS.value,
                     instant_text),
                )
                self._release_worker_capacity(row["task_id"], occurred_at=instant)
                self._append_attempt_event(row["task_id"], "lease_expired_outcome_unknown",
                                           occurred_at=instant, error_code="LEASE_EXPIRED_OUTCOME_UNKNOWN")
            self._reconcile_capacity_reservations(occurred_at=instant)
            rows = self.db.execute(
                """SELECT * FROM tia_agent_tasks WHERE state=? AND available_at<=?
                ORDER BY created_at,task_id""",
                (StoredTaskState.PENDING.value, instant_text),
            ).fetchall()
            leases = []
            for row in rows:
                if len(leases) >= limit:
                    break
                task = _decode_task(row["task_json"])
                if task.deadline_at <= instant:
                    self.db.execute(
                        "UPDATE tia_agent_tasks SET state=?,last_error=?,updated_at=? WHERE task_id=?",
                        (StoredTaskState.DEAD_LETTER.value, "TASK_DEADLINE_EXPIRED", instant_text, task.task_id),
                    )
                    self._append_attempt_event(task.task_id, "task_deadline_expired",
                                               occurred_at=instant, error_code="TASK_DEADLINE_EXPIRED")
                    continue
                policy = task.execution_policy
                alternate_selected = False
                if policy is None:
                    if worker_id is not None:
                        continue
                else:
                    if not isinstance(worker_id, str) or not worker_id.strip():
                        continue
                    selected_worker = row["selected_worker_id"]
                    if selected_worker not in (None, worker_id):
                        continue
                    resolver = self.workforce_candidate_resolver
                    if self.require_governed_candidate_resolution and resolver is None:
                        raise AgentTaskStoreError("governed task claim requires authoritative workforce resolution")

                    candidate = None
                    if resolver is not None:
                        resolution = resolver.resolve(task, policy=policy)
                        candidate = next(
                            (item for item in resolution.eligible_candidates
                             if item.worker_id == worker_id),
                            None,
                        )
                        if worker_id == policy.primary_worker_id:
                            if selected_worker not in (None, policy.primary_worker_id) or candidate is None:
                                continue
                        elif worker_id in policy.allowed_alternate_worker_ids:
                            if candidate is None:
                                continue
                            if selected_worker is None:
                                # A first alternate assignment is permitted only
                                # before any attempt has entered execution, and
                                # only when the primary is unavailable or full.
                                if (
                                    not self.allow_initial_alternate_claims
                                    or row["attempts"] != 0
                                    or policy.max_failovers < 1
                                ):
                                    continue
                                primary_candidate = next(
                                    (item for item in resolution.eligible_candidates
                                     if item.worker_id == policy.primary_worker_id),
                                    None,
                                )
                                primary_rejection = next(
                                    (item.reason_code for item in resolution.rejected_candidates
                                     if item.worker_id == policy.primary_worker_id),
                                    None,
                                )
                                if primary_candidate is not None or primary_rejection not in {
                                    "FOUNDATION_EMPLOYEE_NOT_FOUND",
                                    "FOUNDATION_IDENTITY_NOT_ACTIVE",
                                    "WORKER_CAPACITY_UNAVAILABLE",
                                }:
                                    continue
                                alternate_selected = True
                            elif selected_worker != worker_id:
                                continue
                        else:
                            continue

                        reserved = resolver.profile_repository.reserve_task_slot(
                            employee_id=worker_id,
                            task_id=task.task_id,
                            scope=task.scope,
                            updated_at=instant_text,
                        )
                        if not reserved:
                            continue
                    elif worker_id != policy.primary_worker_id:
                        continue

                    prior_worker_attempts = self.db.execute(
                        """SELECT COUNT(DISTINCT attempt_id)
                        FROM tia_agent_task_attempt_events
                        WHERE task_id=? AND worker_id=? AND event_type='claimed'""",
                        (task.task_id, worker_id),
                    ).fetchone()[0]
                    if prior_worker_attempts >= 1 + policy.max_same_worker_retries:
                        error_code = (
                            "PRIMARY_WORKER_RETRY_BUDGET_EXHAUSTED"
                            if worker_id == policy.primary_worker_id
                            else "ALTERNATE_WORKER_RETRY_BUDGET_EXHAUSTED"
                        )
                        self.db.execute(
                            """UPDATE tia_agent_tasks SET state=?,last_error=?,updated_at=?
                            WHERE task_id=? AND state=?""",
                            (StoredTaskState.DEAD_LETTER.value, error_code, instant_text,
                             task.task_id, StoredTaskState.PENDING.value),
                        )
                        self._append_attempt_event(
                            task.task_id, "dead_lettered", occurred_at=instant,
                            error_code=error_code,
                        )
                        self._release_worker_capacity(task.task_id, occurred_at=instant)
                        continue
                token = uuid4().hex
                attempt_id = uuid4().hex
                expiry = instant + timedelta(seconds=self.lease_seconds)
                self.db.execute(
                    """UPDATE tia_agent_tasks SET state=?,attempts=attempts+1,claim_token=?,
                    lease_expires_at=?,fencing_generation=fencing_generation+1,
                    selected_worker_id=COALESCE(selected_worker_id,?),last_attempt_id=?,updated_at=?
                    WHERE task_id=? AND state=?""",
                    (StoredTaskState.IN_PROGRESS.value, token, _timestamp(expiry),
                     worker_id, attempt_id, instant_text, task.task_id, StoredTaskState.PENDING.value),
                )
                if alternate_selected:
                    self._append_attempt_event(
                        task.task_id, "alternate_worker_selected",
                        occurred_at=instant, attempt_id=attempt_id,
                    )
                self._append_attempt_event(task.task_id, "claimed", occurred_at=instant,
                                           lease_expires_at=expiry, attempt_id=attempt_id)
                leases.append(AgentTaskLease(
                    task, token, row["attempts"] + 1, expiry, row["fencing_generation"] + 1,
                    worker_id, attempt_id if worker_id is not None else None,
                ))
            self.db.commit()
            return tuple(leases)
        except Exception:
            self.db.rollback()
            raise


    def renew(
        self, task_id: str, claim_token: str, *, now: datetime | None = None,
        fencing_generation: int | None = None,
    ) -> datetime:
        """Extend a live lease, never beyond the task's own deadline."""
        instant = now or datetime.now(timezone.utc)
        row = self.db.execute(
            "SELECT task_json,state,claim_token,lease_expires_at FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        if row is None or row["state"] != StoredTaskState.IN_PROGRESS.value or row["claim_token"] != claim_token:
            raise AgentTaskLeaseError("task lease is not owned by this worker")
        now_text = _timestamp(instant)
        if row["lease_expires_at"] <= now_text:
            raise AgentTaskLeaseError("task lease has expired")
        task = _decode_task(row["task_json"])
        expiry = min(instant + timedelta(seconds=self.lease_seconds), task.deadline_at)
        if expiry <= instant:
            raise AgentTaskLeaseError("task deadline has expired")
        fence_sql, fence_params = _fence_predicate(fencing_generation)
        cursor = self.db.execute(
            f"""UPDATE tia_agent_tasks SET lease_expires_at=?,updated_at=?
            WHERE task_id=? AND state=? AND claim_token=? AND lease_expires_at>?{fence_sql}""",
            (_timestamp(expiry), now_text, task_id, StoredTaskState.IN_PROGRESS.value,
             claim_token, now_text, *fence_params),
        )
        if cursor.rowcount != 1:
            self.db.rollback()
            raise AgentTaskLeaseError("task lease changed before renewal")
        self._append_attempt_event(task_id, "lease_renewed", occurred_at=instant, lease_expires_at=expiry)
        self.db.commit()
        return expiry

    def complete(
        self, task_id: str, claim_token: str, result: AgentTaskResult, *,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None:
        instant = now or datetime.now(timezone.utc)
        row = self.db.execute(
            "SELECT task_json,state,claim_token,lease_expires_at FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        if row is None or row["state"] != StoredTaskState.IN_PROGRESS.value or row["claim_token"] != claim_token:
            raise AgentTaskLeaseError("task lease is not owned by this worker")
        if row["lease_expires_at"] <= _timestamp(instant):
            raise AgentTaskLeaseError("task lease has expired")
        task = _decode_task(row["task_json"])
        validate_result_for_task(task, result)
        fence_sql, fence_params = _fence_predicate(fencing_generation)
        cursor = self.db.execute(
            f"""UPDATE tia_agent_tasks SET state=?,result_json=?,claim_token=NULL,
            lease_expires_at=NULL,last_error=NULL,updated_at=?
            WHERE task_id=? AND state=? AND claim_token=? AND lease_expires_at>?{fence_sql}""",
            (StoredTaskState(result.status.value.upper()).value, _encode_result(result), _timestamp(instant),
             task_id, StoredTaskState.IN_PROGRESS.value, claim_token, _timestamp(instant), *fence_params),
        )
        if cursor.rowcount != 1:
            self.db.rollback()
            raise AgentTaskLeaseError("task lease changed before completion was committed")
        self._append_attempt_event(task_id, "completed", occurred_at=instant)
        self._release_worker_capacity(task_id, occurred_at=instant)
        self.db.commit()
        saved = self.db.execute("SELECT state FROM tia_agent_tasks WHERE task_id=?", (task_id,)).fetchone()
        if saved is None or saved["state"] != result.status.value.upper():
            raise AgentTaskLeaseError("task lease changed before completion was committed")

    def retry(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, delay_seconds: int = 0,
        fencing_generation: int | None = None,
    ) -> StoredTaskState:
        if not isinstance(error_code, str) or not error_code.strip() or len(error_code) > 128:
            raise ValueError("error_code must be non-empty text <=128 characters")
        if isinstance(delay_seconds, bool) or not isinstance(delay_seconds, int) or delay_seconds < 0:
            raise ValueError("delay_seconds must be a non-negative integer")
        instant = now or datetime.now(timezone.utc)
        row = self.db.execute(
            "SELECT task_json,attempts,max_attempts,state,claim_token,lease_expires_at FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        if row is None or row["state"] != StoredTaskState.IN_PROGRESS.value or row["claim_token"] != claim_token:
            raise AgentTaskLeaseError("task lease is not owned by this worker")
        if row["lease_expires_at"] <= _timestamp(instant):
            raise AgentTaskLeaseError("task lease has expired")
        task = _decode_task(row["task_json"])
        exhausted = row["attempts"] >= row["max_attempts"] or task.deadline_at <= instant
        next_state = StoredTaskState.DEAD_LETTER if exhausted else StoredTaskState.PENDING
        available = instant if exhausted else instant + timedelta(seconds=delay_seconds)
        fence_sql, fence_params = _fence_predicate(fencing_generation)
        cursor = self.db.execute(
            f"""UPDATE tia_agent_tasks SET state=?,available_at=?,claim_token=NULL,
            lease_expires_at=NULL,last_error=?,updated_at=?
            WHERE task_id=? AND state=? AND claim_token=?{fence_sql}""",
            (next_state.value, _timestamp(available), error_code, _timestamp(instant),
             task_id, StoredTaskState.IN_PROGRESS.value, claim_token, *fence_params),
        )
        if cursor.rowcount != 1:
            self.db.rollback()
            raise AgentTaskLeaseError("task lease changed before retry was committed")
        self._append_attempt_event(
            task_id, "retry_scheduled" if next_state == StoredTaskState.PENDING else "dead_lettered",
            occurred_at=instant, error_code=error_code,
        )
        self._release_worker_capacity(task_id, occurred_at=instant)
        self.db.commit()
        return next_state

    def require_review(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None:
        """Stop automatic replay when execution may have produced an external effect."""
        if not isinstance(error_code, str) or not error_code.strip() or len(error_code) > 128:
            raise ValueError("error_code must be non-empty text <=128 characters")
        instant = now or datetime.now(timezone.utc)
        fence_sql, fence_params = _fence_predicate(fencing_generation)
        cursor = self.db.execute(
            f"""UPDATE tia_agent_tasks SET state=?,claim_token=NULL,lease_expires_at=NULL,
            last_error=?,updated_at=? WHERE task_id=? AND state=? AND claim_token=?
            AND lease_expires_at>?{fence_sql}""",
            (StoredTaskState.NEEDS_REVIEW.value, error_code, _timestamp(instant),
             task_id, StoredTaskState.IN_PROGRESS.value, claim_token, _timestamp(instant), *fence_params),
        )
        if cursor.rowcount != 1:
            self.db.rollback()
            raise AgentTaskLeaseError("task lease is not owned by this worker or has expired")
        self._append_attempt_event(task_id, "needs_review", occurred_at=instant, error_code=error_code)
        self._release_worker_capacity(task_id, occurred_at=instant)
        self.db.commit()

    def fail_permanently(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None:
        """Dead-letter a task immediately after a non-retryable policy failure."""
        if not isinstance(error_code, str) or not error_code.strip() or len(error_code) > 128:
            raise ValueError("error_code must be non-empty text <=128 characters")
        instant = now or datetime.now(timezone.utc)
        fence_sql, fence_params = _fence_predicate(fencing_generation)
        cursor = self.db.execute(
            f"""UPDATE tia_agent_tasks SET state=?,claim_token=NULL,lease_expires_at=NULL,
            last_error=?,updated_at=? WHERE task_id=? AND state=? AND claim_token=?
            AND lease_expires_at>?{fence_sql}""",
            (StoredTaskState.DEAD_LETTER.value, error_code, _timestamp(instant),
             task_id, StoredTaskState.IN_PROGRESS.value, claim_token, _timestamp(instant), *fence_params),
        )
        if cursor.rowcount != 1:
            self.db.rollback()
            raise AgentTaskLeaseError("task lease is not owned by this worker or has expired")
        self._append_attempt_event(task_id, "dead_lettered", occurred_at=instant, error_code=error_code)
        self._release_worker_capacity(task_id, occurred_at=instant)
        self.db.commit()

    def is_lease_current(
        self, task_id: str, fencing_generation: int, *, now: datetime | None = None,
    ) -> bool:
        """Check the live generation at the local ToolBroker boundary.

        This is a freshness check, not a downstream atomic fence for an adapter
        that has already entered execution.
        """
        if isinstance(fencing_generation, bool) or not isinstance(fencing_generation, int) or fencing_generation < 1:
            raise ValueError("fencing_generation must be a positive integer")
        instant_text = _timestamp(now or datetime.now(timezone.utc))
        row = self.db.execute(
            "SELECT state,fencing_generation,lease_expires_at FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        return bool(
            row is not None
            and row["state"] == StoredTaskState.IN_PROGRESS.value
            and row["fencing_generation"] == fencing_generation
            and row["lease_expires_at"] is not None
            and row["lease_expires_at"] > instant_text
        )

    def is_attempt_current(
        self, task_id: str, worker_id: str, attempt_id: str,
        fencing_generation: int, *, now: datetime | None = None,
    ) -> bool:
        """Validate the exact active task/worker/attempt/generation tuple.

        This is a local SQLite freshness check. Destination adapters that need
        stronger guarantees must repeat it inside their own atomic transaction.
        """
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be non-empty text")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be non-empty text")
        if not isinstance(attempt_id, str) or not attempt_id.strip():
            raise ValueError("attempt_id must be non-empty text")
        if (
            isinstance(fencing_generation, bool)
            or not isinstance(fencing_generation, int)
            or fencing_generation < 1
        ):
            raise ValueError("fencing_generation must be a positive integer")
        instant_text = _timestamp(now or datetime.now(timezone.utc))
        row = self.db.execute(
            """SELECT state,selected_worker_id,last_attempt_id,
                      fencing_generation,lease_expires_at
               FROM tia_agent_tasks WHERE task_id=?""",
            (task_id,),
        ).fetchone()
        return bool(
            row is not None
            and row["state"] == StoredTaskState.IN_PROGRESS.value
            and row["selected_worker_id"] == worker_id
            and row["last_attempt_id"] == attempt_id
            and row["fencing_generation"] == fencing_generation
            and row["lease_expires_at"] is not None
            and row["lease_expires_at"] > instant_text
        )

    def get(self, task_id: str) -> StoredAgentTask | None:
        row = self.db.execute("SELECT * FROM tia_agent_tasks WHERE task_id=?", (task_id,)).fetchone()
        if row is None:
            return None
        return StoredAgentTask(
            task=_decode_task(row["task_json"]), state=StoredTaskState(row["state"]),
            attempts=row["attempts"], max_attempts=row["max_attempts"],
            available_at=datetime.fromisoformat(row["available_at"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            last_error=row["last_error"],
            result=_decode_result(row["result_json"]) if row["result_json"] else None,
            selected_worker_id=row["selected_worker_id"],
            last_attempt_id=row["last_attempt_id"],
        )
