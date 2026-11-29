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
from typing import Mapping
from uuid import uuid4

from group_foundation.models import Scope
from .contracts import AgentTaskEnvelope, AgentTaskResult, validate_result_for_task
from .recovery import (
    AgentEffectClass, AgentExecutionPolicy, AgentFailureClass, AgentWorkerCandidate,
    RecoveryAction, evaluate_worker_candidate, recovery_action_for_failure,
)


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
    RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"
    BLOCKED = "BLOCKED"
    DEAD_LETTER = "DEAD_LETTER"


@dataclass(frozen=True, slots=True)
class AgentTaskLease:
    task: AgentTaskEnvelope
    claim_token: str
    attempts: int
    lease_expires_at: datetime
    fencing_generation: int
    attempt_id: str
    worker_id: str | None = None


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
    fencing_generation: int = 0
    failover_count: int = 0


@dataclass(frozen=True, slots=True)
class ExpiredAgentTaskLease:
    task: AgentTaskEnvelope
    worker_id: str
    fencing_generation: int
    attempts: int
    failover_count: int


@dataclass(frozen=True, slots=True)
class StoredAgentTaskAttempt:
    attempt_id: str
    task_id: str
    attempt_number: int
    fencing_generation: int
    state: str
    started_at: datetime
    finished_at: datetime | None
    failure_code: str | None
    worker_id: str | None = None


def _timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _decode_task(raw: str) -> AgentTaskEnvelope:
    data = json.loads(raw)
    scope = data["scope"]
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
        execution_policy=(AgentExecutionPolicy(
            policy_version=data["execution_policy"]["policy_version"],
            primary_worker_id=data["execution_policy"]["primary_worker_id"],
            allowed_alternate_worker_ids=tuple(data["execution_policy"]["allowed_alternate_worker_ids"]),
            allowed_role_ids=tuple(data["execution_policy"]["allowed_role_ids"]),
            max_same_worker_retries=data["execution_policy"]["max_same_worker_retries"],
            max_failovers=data["execution_policy"]["max_failovers"],
            retry_backoff_seconds=tuple(data["execution_policy"]["retry_backoff_seconds"]),
            effect_class=AgentEffectClass(data["execution_policy"]["effect_class"]),
        ) if data.get("execution_policy") is not None else None),
    )


def _encode_task(task: AgentTaskEnvelope) -> str:
    return json.dumps({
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
        "execution_policy": ({
            "policy_version": task.execution_policy.policy_version,
            "primary_worker_id": task.execution_policy.primary_worker_id,
            "allowed_alternate_worker_ids": list(task.execution_policy.allowed_alternate_worker_ids),
            "allowed_role_ids": list(task.execution_policy.allowed_role_ids),
            "max_same_worker_retries": task.execution_policy.max_same_worker_retries,
            "max_failovers": task.execution_policy.max_failovers,
            "retry_backoff_seconds": list(task.execution_policy.retry_backoff_seconds),
            "effect_class": task.execution_policy.effect_class.value,
        } if task.execution_policy is not None else None),
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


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

    def __init__(
        self, connection: sqlite3.Connection, *, lease_seconds: int = 60,
        max_attempts: int = 3,
    ) -> None:
        if connection is None:
            raise ValueError("a SQLite connection is required")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        self.db = connection
        self.db.row_factory = sqlite3.Row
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
                failover_count INTEGER NOT NULL DEFAULT 0,
                same_worker_retry_count INTEGER NOT NULL DEFAULT 0,
                result_json TEXT,
                last_error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(business_id, idempotency_key)
            )
        """)
        columns = {
            row["name"] for row in self.db.execute("PRAGMA table_info(tia_agent_tasks)").fetchall()
        }
        if "fencing_generation" not in columns:
            self.db.execute(
                "ALTER TABLE tia_agent_tasks ADD COLUMN fencing_generation INTEGER NOT NULL DEFAULT 0"
            )
        if "selected_worker_id" not in columns:
            self.db.execute("ALTER TABLE tia_agent_tasks ADD COLUMN selected_worker_id TEXT")
        if "failover_count" not in columns:
            self.db.execute("ALTER TABLE tia_agent_tasks ADD COLUMN failover_count INTEGER NOT NULL DEFAULT 0")
        if "same_worker_retry_count" not in columns:
            self.db.execute("ALTER TABLE tia_agent_tasks ADD COLUMN same_worker_retry_count INTEGER NOT NULL DEFAULT 0")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tia_agent_task_attempts (
                attempt_id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL REFERENCES tia_agent_tasks(task_id),
                attempt_number INTEGER NOT NULL,
                fencing_generation INTEGER NOT NULL,
                state TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                failure_code TEXT,
                worker_id TEXT,
                UNIQUE(task_id, attempt_number),
                UNIQUE(task_id, fencing_generation)
            )
        """)
        attempt_columns = {
            row["name"] for row in self.db.execute("PRAGMA table_info(tia_agent_task_attempts)").fetchall()
        }
        if "worker_id" not in attempt_columns:
            self.db.execute("ALTER TABLE tia_agent_task_attempts ADD COLUMN worker_id TEXT")
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tia_agent_attempts_task "
            "ON tia_agent_task_attempts(task_id, attempt_number)"
        )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tia_agent_tasks_ready "
            "ON tia_agent_tasks(state, available_at, created_at)"
        )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tia_agent_tasks_lease "
            "ON tia_agent_tasks(state, lease_expires_at)"
        )
        self.db.commit()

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
                """SELECT task_id,attempts,max_attempts,task_json,fencing_generation,
                selected_worker_id,same_worker_retry_count FROM tia_agent_tasks
                WHERE state=? AND lease_expires_at<=?""",
                (StoredTaskState.IN_PROGRESS.value, instant_text),
            ).fetchall()
            for row in expired:
                task = _decode_task(row["task_json"])
                if task.execution_policy is not None:
                    if task.execution_policy.effect_class == AgentEffectClass.EXTERNAL_NON_IDEMPOTENT:
                        self.db.execute(
                            """UPDATE tia_agent_tasks SET state=?,claim_token=NULL,lease_expires_at=NULL,
                            last_error='EXTERNAL_EFFECT_RECONCILIATION_REQUIRED',updated_at=?
                            WHERE task_id=? AND state=? AND fencing_generation=?""",
                            (StoredTaskState.RECONCILIATION_REQUIRED.value, instant_text,
                             row["task_id"], StoredTaskState.IN_PROGRESS.value, row["fencing_generation"]),
                        )
                        self.db.execute(
                            """UPDATE tia_agent_task_attempts SET state=?,finished_at=?,
                            failure_code='EXTERNAL_EFFECT_RECONCILIATION_REQUIRED'
                            WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'""",
                            (StoredTaskState.RECONCILIATION_REQUIRED.value, instant_text,
                             row["task_id"], row["fencing_generation"]),
                        )
                        continue
                    current_worker = row["selected_worker_id"] or task.execution_policy.primary_worker_id
                    if worker_id is None or worker_id != current_worker:
                        continue
                    retry_exhausted = (
                        row["same_worker_retry_count"] >= task.execution_policy.max_same_worker_retries
                    )
                    exhausted = (
                        row["attempts"] >= row["max_attempts"]
                        or task.deadline_at <= instant or retry_exhausted
                    )
                else:
                    if worker_id is not None:
                        continue
                    exhausted = row["attempts"] >= row["max_attempts"] or task.deadline_at <= instant
                self.db.execute(
                    """UPDATE tia_agent_tasks SET state=?,available_at=?,claim_token=NULL,
                    lease_expires_at=NULL,last_error=?,updated_at=?,
                    same_worker_retry_count=same_worker_retry_count+?
                    WHERE task_id=?""",
                    (StoredTaskState.DEAD_LETTER.value if exhausted else StoredTaskState.PENDING.value,
                     instant_text, "LEASE_EXPIRED", instant_text,
                     0 if exhausted else 1, row["task_id"]),
                )
                self.db.execute(
                    "UPDATE tia_agent_task_attempts SET state='LEASE_EXPIRED',finished_at=?,failure_code='LEASE_EXPIRED' "
                    "WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'",
                    (instant_text, row["task_id"], row["fencing_generation"]),
                )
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
                if task.execution_policy is None:
                    if worker_id is not None:
                        continue
                else:
                    if worker_id is None:
                        continue
                    expected_worker = row["selected_worker_id"] or task.execution_policy.primary_worker_id
                    if expected_worker is None or worker_id != expected_worker:
                        continue
                if task.deadline_at <= instant:
                    self.db.execute(
                        "UPDATE tia_agent_tasks SET state=?,last_error=?,updated_at=? WHERE task_id=?",
                        (StoredTaskState.DEAD_LETTER.value, "TASK_DEADLINE_EXPIRED", instant_text, task.task_id),
                    )
                    continue
                token = uuid4().hex
                expiry = instant + timedelta(seconds=self.lease_seconds)
                cursor = self.db.execute(
                    """UPDATE tia_agent_tasks SET state=?,attempts=attempts+1,claim_token=?,
                    lease_expires_at=?,fencing_generation=fencing_generation+1,updated_at=?
                    WHERE task_id=? AND state=?""",
                    (StoredTaskState.IN_PROGRESS.value, token, _timestamp(expiry),
                     instant_text, task.task_id, StoredTaskState.PENDING.value),
                )
                if cursor.rowcount != 1:
                    continue
                generation_row = self.db.execute(
                    "SELECT fencing_generation FROM tia_agent_tasks WHERE task_id=?",
                    (task.task_id,),
                ).fetchone()
                generation = generation_row["fencing_generation"]
                attempt_id = uuid4().hex
                self.db.execute(
                    """INSERT INTO tia_agent_task_attempts
                    (attempt_id,task_id,attempt_number,fencing_generation,state,started_at,worker_id)
                    VALUES(?,?,?,?,?,?,?)""",
                    (attempt_id, task.task_id, row["attempts"] + 1, generation,
                     "IN_PROGRESS", instant_text, worker_id),
                )
                leases.append(AgentTaskLease(
                    task, token, row["attempts"] + 1, expiry, generation, attempt_id, worker_id,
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
            "SELECT task_json,state,claim_token,lease_expires_at,fencing_generation FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        if (
            row is None or row["state"] != StoredTaskState.IN_PROGRESS.value
            or row["claim_token"] != claim_token
            or (fencing_generation is not None and row["fencing_generation"] != fencing_generation)
        ):
            raise AgentTaskLeaseError("task lease is not owned by this worker")
        now_text = _timestamp(instant)
        if row["lease_expires_at"] <= now_text:
            raise AgentTaskLeaseError("task lease has expired")
        task = _decode_task(row["task_json"])
        expiry = min(instant + timedelta(seconds=self.lease_seconds), task.deadline_at)
        if expiry <= instant:
            raise AgentTaskLeaseError("task deadline has expired")
        cursor = self.db.execute(
            """UPDATE tia_agent_tasks SET lease_expires_at=?,updated_at=?
            WHERE task_id=? AND state=? AND claim_token=? AND lease_expires_at>?
            AND (? IS NULL OR fencing_generation=?)""",
            (_timestamp(expiry), now_text, task_id, StoredTaskState.IN_PROGRESS.value,
             claim_token, now_text, fencing_generation, fencing_generation),
        )
        self.db.commit()
        if cursor.rowcount != 1:
            raise AgentTaskLeaseError("task lease changed before renewal")
        return expiry

    def complete(
        self, task_id: str, claim_token: str, result: AgentTaskResult, *,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None:
        instant = now or datetime.now(timezone.utc)
        row = self.db.execute(
            "SELECT task_json,state,claim_token,lease_expires_at,fencing_generation FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        if (
            row is None or row["state"] != StoredTaskState.IN_PROGRESS.value
            or row["claim_token"] != claim_token
            or (fencing_generation is not None and row["fencing_generation"] != fencing_generation)
        ):
            raise AgentTaskLeaseError("task lease is not owned by this worker")
        if row["lease_expires_at"] <= _timestamp(instant):
            raise AgentTaskLeaseError("task lease has expired")
        task = _decode_task(row["task_json"])
        validate_result_for_task(task, result)
        self.db.execute(
            """UPDATE tia_agent_tasks SET state=?,result_json=?,claim_token=NULL,
            lease_expires_at=NULL,last_error=NULL,updated_at=?
            WHERE task_id=? AND state=? AND claim_token=? AND lease_expires_at>?
            AND (? IS NULL OR fencing_generation=?)""",
            (StoredTaskState(result.status.value.upper()).value, _encode_result(result), _timestamp(instant),
             task_id, StoredTaskState.IN_PROGRESS.value, claim_token, _timestamp(instant),
             fencing_generation, fencing_generation),
        )
        if self.db.execute("SELECT changes()").fetchone()[0] != 1:
            self.db.rollback()
            raise AgentTaskLeaseError("task fencing generation changed before completion")
        self.db.execute(
            "UPDATE tia_agent_task_attempts SET state=?,finished_at=? "
            "WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'",
            (StoredTaskState(result.status.value.upper()).value, _timestamp(instant),
             task_id, row["fencing_generation"]),
        )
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
            "SELECT task_json,attempts,max_attempts,state,claim_token,lease_expires_at,fencing_generation,same_worker_retry_count FROM tia_agent_tasks WHERE task_id=?",
            (task_id,),
        ).fetchone()
        if (
            row is None or row["state"] != StoredTaskState.IN_PROGRESS.value
            or row["claim_token"] != claim_token
            or (fencing_generation is not None and row["fencing_generation"] != fencing_generation)
        ):
            raise AgentTaskLeaseError("task lease is not owned by this worker")
        if row["lease_expires_at"] <= _timestamp(instant):
            raise AgentTaskLeaseError("task lease has expired")
        task = _decode_task(row["task_json"])
        retry_budget_exhausted = (
            task.execution_policy is not None
            and row["same_worker_retry_count"] >= task.execution_policy.max_same_worker_retries
        )
        exhausted = (
            row["attempts"] >= row["max_attempts"]
            or task.deadline_at <= instant
            or retry_budget_exhausted
        )
        next_state = StoredTaskState.DEAD_LETTER if exhausted else StoredTaskState.PENDING
        available = instant if exhausted else instant + timedelta(seconds=delay_seconds)
        cursor = self.db.execute(
            """UPDATE tia_agent_tasks SET state=?,available_at=?,claim_token=NULL,
            lease_expires_at=NULL,last_error=?,updated_at=?,
            same_worker_retry_count=same_worker_retry_count+?
            WHERE task_id=? AND state=? AND claim_token=? AND lease_expires_at>?
            AND (? IS NULL OR fencing_generation=?)""",
            (next_state.value, _timestamp(available), error_code, _timestamp(instant),
             0 if exhausted else 1, task_id, StoredTaskState.IN_PROGRESS.value, claim_token,
             _timestamp(instant), fencing_generation, fencing_generation),
        )
        if cursor.rowcount != 1:
            self.db.rollback()
            raise AgentTaskLeaseError("task fencing generation changed before retry")
        self.db.execute(
            "UPDATE tia_agent_task_attempts SET state=?,finished_at=?,failure_code=? "
            "WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'",
            (next_state.value, _timestamp(instant), error_code, task_id, row["fencing_generation"]),
        )
        self.db.commit()
        return next_state

    def mark_needs_review(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None:
        """Stop automatic execution when quality or side-effect reconciliation is required."""
        if not isinstance(error_code, str) or not error_code.strip() or len(error_code) > 128:
            raise ValueError("error_code must be non-empty text <=128 characters")
        instant = now or datetime.now(timezone.utc)
        target_state = (
            StoredTaskState.RECONCILIATION_REQUIRED
            if error_code == "EXTERNAL_EFFECT_RECONCILIATION_REQUIRED"
            else StoredTaskState.NEEDS_REVIEW
        )
        self.db.execute("BEGIN IMMEDIATE")
        try:
            cursor = self.db.execute(
                """UPDATE tia_agent_tasks SET state=?,claim_token=NULL,lease_expires_at=NULL,
                last_error=?,updated_at=? WHERE task_id=? AND state=? AND claim_token=?
                AND lease_expires_at>? AND (? IS NULL OR fencing_generation=?)""",
                (target_state.value, error_code, _timestamp(instant),
                 task_id, StoredTaskState.IN_PROGRESS.value, claim_token, _timestamp(instant),
                 fencing_generation, fencing_generation),
            )
            if cursor.rowcount != 1:
                raise AgentTaskLeaseError("task lease is not owned or has expired")
            self.db.execute(
                """UPDATE tia_agent_task_attempts SET state=?,finished_at=?,failure_code=?
                WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'""",
                (target_state.value, _timestamp(instant), error_code, task_id, fencing_generation if fencing_generation is not None else
                 self.db.execute("SELECT fencing_generation FROM tia_agent_tasks WHERE task_id=?", (task_id,)).fetchone()["fencing_generation"]),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def fail_permanently(
        self, task_id: str, claim_token: str, *, error_code: str,
        now: datetime | None = None, fencing_generation: int | None = None,
    ) -> None:
        """Dead-letter a task immediately after a non-retryable policy failure."""
        if not isinstance(error_code, str) or not error_code.strip() or len(error_code) > 128:
            raise ValueError("error_code must be non-empty text <=128 characters")
        instant = now or datetime.now(timezone.utc)
        cursor = self.db.execute(
            """UPDATE tia_agent_tasks SET state=?,claim_token=NULL,lease_expires_at=NULL,
            last_error=?,updated_at=? WHERE task_id=? AND state=? AND claim_token=?
            AND lease_expires_at>? AND (? IS NULL OR fencing_generation=?)""",
            (StoredTaskState.DEAD_LETTER.value, error_code, _timestamp(instant),
             task_id, StoredTaskState.IN_PROGRESS.value, claim_token, _timestamp(instant),
             fencing_generation, fencing_generation),
        )
        if cursor.rowcount == 1:
            current = self.db.execute(
                "SELECT fencing_generation FROM tia_agent_tasks WHERE task_id=?", (task_id,),
            ).fetchone()
            self.db.execute(
                "UPDATE tia_agent_task_attempts SET state='DEAD_LETTER',finished_at=?,failure_code=? "
                "WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'",
                (_timestamp(instant), error_code, task_id, current["fencing_generation"]),
            )
        self.db.commit()
        if cursor.rowcount != 1:
            raise AgentTaskLeaseError("task lease is not owned by this worker or has expired")

    def list_expired_leases(self, *, now: datetime | None = None) -> tuple[ExpiredAgentTaskLease, ...]:
        """Read expired current leases before a worker performs identity-aware recovery."""
        instant_text = _timestamp(now or datetime.now(timezone.utc))
        rows = self.db.execute(
            """SELECT task_json,selected_worker_id,fencing_generation,attempts,failover_count
            FROM tia_agent_tasks WHERE state=? AND lease_expires_at<=?
            ORDER BY lease_expires_at,task_id""",
            (StoredTaskState.IN_PROGRESS.value, instant_text),
        ).fetchall()
        expired = []
        for row in rows:
            task = _decode_task(row["task_json"])
            if task.execution_policy is None:
                continue
            expired.append(ExpiredAgentTaskLease(
                task=task,
                worker_id=row["selected_worker_id"] or task.execution_policy.primary_worker_id,
                fencing_generation=row["fencing_generation"],
                attempts=row["attempts"],
                failover_count=row["failover_count"],
            ))
        return tuple(expired)

    def mark_expired_needs_review(self, task_id: str, *, now: datetime | None = None) -> bool:
        """Move an expired non-idempotent task to reconciliation without replay."""
        instant = now or datetime.now(timezone.utc)
        now_text = _timestamp(instant)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                """SELECT task_json,fencing_generation,state,lease_expires_at
                FROM tia_agent_tasks WHERE task_id=?""", (task_id,),
            ).fetchone()
            if row is None or row["state"] != StoredTaskState.IN_PROGRESS.value:
                self.db.commit()
                return False
            task = _decode_task(row["task_json"])
            if (
                task.execution_policy is None
                or task.execution_policy.effect_class != AgentEffectClass.EXTERNAL_NON_IDEMPOTENT
                or row["lease_expires_at"] is None or row["lease_expires_at"] > now_text
            ):
                self.db.commit()
                return False
            cursor = self.db.execute(
                """UPDATE tia_agent_tasks SET state=?,claim_token=NULL,lease_expires_at=NULL,
                last_error='EXTERNAL_EFFECT_RECONCILIATION_REQUIRED',updated_at=?
                WHERE task_id=? AND state=? AND fencing_generation=? AND lease_expires_at<=?""",
                (StoredTaskState.RECONCILIATION_REQUIRED.value, now_text, task_id,
                 StoredTaskState.IN_PROGRESS.value, row["fencing_generation"], now_text),
            )
            if cursor.rowcount != 1:
                self.db.rollback()
                return False
            self.db.execute(
                """UPDATE tia_agent_task_attempts SET state=?,finished_at=?,
                failure_code='EXTERNAL_EFFECT_RECONCILIATION_REQUIRED'
                WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'""",
                (StoredTaskState.RECONCILIATION_REQUIRED.value, now_text,
                 task_id, row["fencing_generation"]),
            )
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            raise

    def failover_expired_lease(
        self, task_id: str, candidate: AgentWorkerCandidate, *,
        now: datetime | None = None, delay_seconds: int = 0,
    ) -> StoredTaskState:
        """Recover an expired owner directly to an eligible alternate without reviving its lease."""
        if isinstance(delay_seconds, bool) or not isinstance(delay_seconds, int) or delay_seconds < 0:
            raise ValueError("delay_seconds must be a non-negative integer")
        if not isinstance(candidate, AgentWorkerCandidate):
            raise AgentTaskLeaseError("a trusted worker candidate record is required")
        instant = now or datetime.now(timezone.utc)
        now_text = _timestamp(instant)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                """SELECT task_json,attempts,max_attempts,state,lease_expires_at,
                fencing_generation,selected_worker_id,failover_count
                FROM tia_agent_tasks WHERE task_id=?""", (task_id,),
            ).fetchone()
            if (
                row is None or row["state"] != StoredTaskState.IN_PROGRESS.value
                or row["lease_expires_at"] is None or row["lease_expires_at"] > now_text
            ):
                raise AgentTaskLeaseError("task does not have an expired active lease")
            task = _decode_task(row["task_json"])
            policy = task.execution_policy
            if policy is None:
                raise AgentTaskLeaseError("task has no immutable failover policy")
            current_worker = row["selected_worker_id"] or policy.primary_worker_id
            if candidate.worker_id == current_worker or candidate.worker_id not in policy.allowed_alternate_worker_ids:
                raise AgentTaskLeaseError("candidate is not a different approved alternate worker")
            if candidate.role_id != task.role_id:
                raise AgentTaskLeaseError("alternate worker must execute the task's immutable role")
            prior_attempt = self.db.execute(
                "SELECT 1 FROM tia_agent_task_attempts WHERE task_id=? AND worker_id=? LIMIT 1",
                (task_id, candidate.worker_id),
            ).fetchone()
            if prior_attempt is not None:
                raise AgentTaskLeaseError("an alternate worker that already attempted this task cannot be selected again")
            if policy.effect_class == AgentEffectClass.EXTERNAL_NON_IDEMPOTENT:
                raise AgentTaskLeaseError("non-idempotent external-effect tasks require reconciliation, not automatic failover")
            decision = evaluate_worker_candidate(
                policy, candidate, required_scope=task.scope,
                required_capabilities=frozenset(task.requested_capabilities),
            )
            if not decision.eligible:
                raise AgentTaskLeaseError(f"alternate worker is ineligible: {decision.reason_code}")
            if row["failover_count"] >= policy.max_failovers:
                raise AgentTaskLeaseError("task failover budget is exhausted")
            if row["attempts"] >= row["max_attempts"] or task.deadline_at <= instant:
                raise AgentTaskLeaseError("task retry or deadline budget is exhausted")
            cursor = self.db.execute(
                """UPDATE tia_agent_tasks SET state=?,available_at=?,claim_token=NULL,
                lease_expires_at=NULL,last_error='LEASE_EXPIRED',updated_at=?,
                selected_worker_id=?,failover_count=failover_count+1,
                same_worker_retry_count=0
                WHERE task_id=? AND state=? AND lease_expires_at<=? AND fencing_generation=?""",
                (StoredTaskState.PENDING.value,
                 _timestamp(instant + timedelta(seconds=delay_seconds)), now_text,
                 candidate.worker_id, task_id, StoredTaskState.IN_PROGRESS.value,
                 now_text, row["fencing_generation"]),
            )
            if cursor.rowcount != 1:
                raise AgentTaskLeaseError("expired task lease changed before failover")
            self.db.execute(
                """UPDATE tia_agent_task_attempts SET state='LEASE_EXPIRED',finished_at=?,
                failure_code='LEASE_EXPIRED' WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'""",
                (now_text, task_id, row["fencing_generation"]),
            )
            self.db.commit()
            return StoredTaskState.PENDING
        except Exception:
            self.db.rollback()
            raise

    def failover(
        self, task_id: str, claim_token: str, candidate: AgentWorkerCandidate, *,
        failure_class: AgentFailureClass, now: datetime | None = None,
        fencing_generation: int, delay_seconds: int = 0,
    ) -> StoredTaskState:
        """Transfer a live task lease to one independently eligible approved alternate."""
        if not isinstance(candidate, AgentWorkerCandidate):
            raise AgentTaskLeaseError("a trusted worker candidate record is required")
        failure = AgentFailureClass(failure_class)
        if recovery_action_for_failure(failure) != RecoveryAction.FAILOVER:
            raise AgentTaskLeaseError("failure class does not permit worker failover")
        if isinstance(delay_seconds, bool) or not isinstance(delay_seconds, int) or delay_seconds < 0:
            raise ValueError("delay_seconds must be a non-negative integer")
        instant = now or datetime.now(timezone.utc)
        now_text = _timestamp(instant)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                """SELECT task_json,attempts,max_attempts,state,claim_token,lease_expires_at,
                fencing_generation,selected_worker_id,failover_count,same_worker_retry_count
                FROM tia_agent_tasks WHERE task_id=?""", (task_id,),
            ).fetchone()
            if (
                row is None or row["state"] != StoredTaskState.IN_PROGRESS.value
                or row["claim_token"] != claim_token
                or row["fencing_generation"] != fencing_generation
                or row["lease_expires_at"] is None or row["lease_expires_at"] <= now_text
            ):
                raise AgentTaskLeaseError("current task lease is not owned or has expired")
            task = _decode_task(row["task_json"])
            policy = task.execution_policy
            if policy is None:
                raise AgentTaskLeaseError("task has no immutable failover policy")
            current_worker = row["selected_worker_id"] or policy.primary_worker_id
            if candidate.worker_id == current_worker or candidate.worker_id not in policy.allowed_alternate_worker_ids:
                raise AgentTaskLeaseError("candidate is not a different approved alternate worker")
            if candidate.role_id != task.role_id:
                raise AgentTaskLeaseError("alternate worker must execute the task's immutable role")
            prior_attempt = self.db.execute(
                "SELECT 1 FROM tia_agent_task_attempts WHERE task_id=? AND worker_id=? LIMIT 1",
                (task_id, candidate.worker_id),
            ).fetchone()
            if prior_attempt is not None:
                raise AgentTaskLeaseError("an alternate worker that already attempted this task cannot be selected again")
            if policy.effect_class == AgentEffectClass.EXTERNAL_NON_IDEMPOTENT:
                raise AgentTaskLeaseError("non-idempotent external-effect tasks require reconciliation, not automatic failover")
            decision = evaluate_worker_candidate(
                policy, candidate, required_scope=task.scope,
                required_capabilities=frozenset(task.requested_capabilities),
            )
            if not decision.eligible:
                raise AgentTaskLeaseError(f"alternate worker is ineligible: {decision.reason_code}")
            if row["failover_count"] >= policy.max_failovers:
                raise AgentTaskLeaseError("task failover budget is exhausted")
            if row["attempts"] >= row["max_attempts"] or task.deadline_at <= instant:
                raise AgentTaskLeaseError("task retry or deadline budget is exhausted")
            cursor = self.db.execute(
                """UPDATE tia_agent_tasks SET state=?,available_at=?,claim_token=NULL,
                lease_expires_at=NULL,last_error=?,updated_at=?,selected_worker_id=?,
                failover_count=failover_count+1,same_worker_retry_count=0
                WHERE task_id=? AND state=? AND claim_token=? AND fencing_generation=?
                AND lease_expires_at>?""",
                (StoredTaskState.PENDING.value,
                 _timestamp(instant + timedelta(seconds=delay_seconds)), failure.value,
                 now_text, candidate.worker_id, task_id, StoredTaskState.IN_PROGRESS.value,
                 claim_token, fencing_generation, now_text),
            )
            if cursor.rowcount != 1:
                raise AgentTaskLeaseError("task lease changed before failover could be committed")
            self.db.execute(
                """UPDATE tia_agent_task_attempts SET state='FAILED_OVER',finished_at=?,failure_code=?
                WHERE task_id=? AND fencing_generation=? AND state='IN_PROGRESS'""",
                (now_text, failure.value, task_id, fencing_generation),
            )
            self.db.commit()
            return StoredTaskState.PENDING
        except Exception:
            self.db.rollback()
            raise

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
            fencing_generation=row["fencing_generation"],
            failover_count=row["failover_count"],
        )

    def is_current_attempt(
        self, task_id: str, attempt_id: str, fencing_generation: int, *,
        now: datetime | None = None,
    ) -> bool:
        """Validate that an effect write belongs to the current unexpired fenced attempt."""
        if (
            not isinstance(task_id, str) or not task_id.strip()
            or not isinstance(attempt_id, str) or not attempt_id.strip()
            or isinstance(fencing_generation, bool) or not isinstance(fencing_generation, int)
        ):
            return False
        instant_text = _timestamp(now or datetime.now(timezone.utc))
        task_row = self.db.execute(
            """SELECT state,fencing_generation,lease_expires_at
            FROM tia_agent_tasks WHERE task_id=?""", (task_id,),
        ).fetchone()
        if (
            task_row is None or task_row["state"] != StoredTaskState.IN_PROGRESS.value
            or task_row["fencing_generation"] != fencing_generation
            or task_row["lease_expires_at"] is None
            or task_row["lease_expires_at"] <= instant_text
        ):
            return False
        attempt = self.db.execute(
            """SELECT state,fencing_generation FROM tia_agent_task_attempts
            WHERE task_id=? AND attempt_id=?""", (task_id, attempt_id),
        ).fetchone()
        return bool(
            attempt is not None and attempt["state"] == "IN_PROGRESS"
            and attempt["fencing_generation"] == fencing_generation
        )

    def get_attempts(self, task_id: str) -> tuple[StoredAgentTaskAttempt, ...]:
        """Return append-only attempt history in attempt-number order."""
        rows = self.db.execute(
            "SELECT * FROM tia_agent_task_attempts WHERE task_id=? ORDER BY attempt_number",
            (task_id,),
        ).fetchall()
        return tuple(
            StoredAgentTaskAttempt(
                attempt_id=row["attempt_id"], task_id=row["task_id"],
                attempt_number=row["attempt_number"],
                fencing_generation=row["fencing_generation"], state=row["state"],
                started_at=datetime.fromisoformat(row["started_at"]),
                finished_at=datetime.fromisoformat(row["finished_at"]) if row["finished_at"] else None,
                failure_code=row["failure_code"], worker_id=row["worker_id"],
            )
            for row in rows
        )
