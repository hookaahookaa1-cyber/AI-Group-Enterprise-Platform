"""Caller-managed PostgreSQL implementation of the TIA AgentTaskStore contract.

This first provider slice supports ungoverned task envelopes only. Governed
workforce/capacity claims are rejected until a PostgreSQL Foundation workforce
and capability-profile participant can join the same Unit of Work.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from typing import Any
from uuid import uuid4

from group_foundation.models import Scope
from .contracts import AgentTaskEnvelope, AgentTaskResult, validate_result_for_task
from .recovery import AgentEffectClass, AgentExecutionPolicy
from .task_store import (
    AgentTaskAttemptEvent, AgentTaskConflict, AgentTaskLease, AgentTaskLeaseError,
    AgentTaskStoreError, StoredAgentTask, StoredTaskState, _decode_result,
    _decode_task, _encode_result, _encode_task, _timestamp,
)


class PostgreSQLAgentTaskStore:
    """PostgreSQL task store; caller owns the connection and transaction boundary."""

    def __init__(self, connection: Any, *, lease_seconds: int = 60, max_attempts: int = 3):
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("a caller-managed psycopg connection is required")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        self._connection = connection
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _json(value):
        return value if isinstance(value, dict) else json.loads(value)

    def _event(self, cur, task_id, event_type, *, occurred_at, error_code=None, lease_expires_at=None):
        cur.execute(
            """SELECT attempts,selected_worker_id,last_attempt_id,fencing_generation
               FROM tia_agent_tasks WHERE task_id=%s""", (task_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise AgentTaskStoreError("task attempt event requires an existing task")
        cur.execute(
            """INSERT INTO tia_agent_task_attempt_events
               (event_id,task_id,attempt_id,attempt_number,worker_id,fencing_generation,
                event_type,occurred_at,error_code,lease_expires_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (uuid4().hex, task_id, row[2], row[0], row[1], row[3], event_type,
             occurred_at, error_code, lease_expires_at),
        )

    def enqueue(self, task: AgentTaskEnvelope, *, now: datetime | None = None, max_attempts: int | None = None) -> bool:
        if not isinstance(task, AgentTaskEnvelope):
            raise TypeError("task must be an AgentTaskEnvelope")
        if task.execution_policy is not None:
            raise AgentTaskStoreError("governed tasks require the PostgreSQL Foundation workforce/capability transaction participant")
        limit = min(self.max_attempts if max_attempts is None else max_attempts, task.attempt_limit)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        instant = now or datetime.now(timezone.utc)
        if task.deadline_at <= instant:
            raise ValueError("cannot enqueue a task whose deadline has passed")
        raw = _encode_task(task)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO tia_agent_tasks
                       (task_id,business_id,idempotency_key,task_json,task_digest,state,attempts,
                        max_attempts,available_at,created_at,updated_at)
                       VALUES (%s,%s,%s,%s::jsonb,%s,'PENDING',0,%s,%s,%s,%s)
                       ON CONFLICT DO NOTHING RETURNING task_id""",
                    (task.task_id, task.scope.business_id, task.idempotency_key, raw, digest,
                     limit, instant, instant, instant),
                )
                if cur.fetchone() is not None:
                    return True
                cur.execute(
                    """SELECT task_id,task_digest FROM tia_agent_tasks
                       WHERE business_id=%s AND idempotency_key=%s""",
                    (task.scope.business_id, task.idempotency_key),
                )
                existing = cur.fetchone()
                if existing is None or existing[0] != task.task_id or existing[1] != digest:
                    raise AgentTaskConflict("idempotency key already belongs to a different task")
                return False

    def configure_workforce_candidate_resolution(self, resolver, *, required=True, allow_initial_alternate_claims=False):
        raise AgentTaskStoreError("PostgreSQL workforce/capability transaction participant is not implemented")

    def claim(self, *, limit=1, now=None, worker_id=None):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("claim limit must be between 1 and 100")
        if worker_id is not None:
            raise AgentTaskStoreError("worker-directed claims require governed PostgreSQL workforce resolution")
        instant = now or datetime.now(timezone.utc)
        leases = []
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT task_id FROM tia_agent_tasks
                       WHERE state='IN_PROGRESS' AND lease_expires_at<=%s
                       FOR UPDATE SKIP LOCKED""", (instant,),
                )
                for (expired_id,) in cur.fetchall():
                    cur.execute(
                        """UPDATE tia_agent_tasks SET state='NEEDS_REVIEW',claim_token=NULL,
                           lease_expires_at=NULL,last_error='LEASE_EXPIRED_OUTCOME_UNKNOWN',updated_at=%s
                           WHERE task_id=%s""", (instant, expired_id),
                    )
                    self._event(cur, expired_id, "lease_expired_outcome_unknown",
                                occurred_at=instant, error_code="LEASE_EXPIRED_OUTCOME_UNKNOWN")
                cur.execute(
                    """SELECT task_id,task_json,attempts,max_attempts,fencing_generation
                       FROM tia_agent_tasks WHERE state='PENDING' AND available_at<=%s
                       ORDER BY created_at,task_id FOR UPDATE SKIP LOCKED LIMIT %s""",
                    (instant, limit),
                )
                rows = cur.fetchall()
                for task_id, task_raw, attempts, max_tries, generation in rows:
                    task_data = self._json(task_raw)
                    task = _decode_task(json.dumps(task_data, ensure_ascii=False))
                    if task.execution_policy is not None:
                        raise AgentTaskStoreError("governed task encountered without workforce transaction participant")
                    if task.deadline_at <= instant:
                        cur.execute(
                            """UPDATE tia_agent_tasks SET state='DEAD_LETTER',
                               last_error='TASK_DEADLINE_EXPIRED',updated_at=%s WHERE task_id=%s""",
                            (instant, task_id),
                        )
                        self._event(cur, task_id, "task_deadline_expired",
                                    occurred_at=instant, error_code="TASK_DEADLINE_EXPIRED")
                        continue
                    token, attempt_id = uuid4().hex, uuid4().hex
                    expiry = min(instant + timedelta(seconds=self.lease_seconds), task.deadline_at)
                    new_generation = generation + 1
                    cur.execute(
                        """UPDATE tia_agent_tasks SET state='IN_PROGRESS',attempts=attempts+1,
                           claim_token=%s,lease_expires_at=%s,fencing_generation=%s,
                           last_attempt_id=%s,updated_at=%s
                           WHERE task_id=%s AND state='PENDING'""",
                        (token, expiry, new_generation, attempt_id, instant, task_id),
                    )
                    self._event(cur, task_id, "claimed", occurred_at=instant, lease_expires_at=expiry)
                    leases.append(AgentTaskLease(task, token, attempts + 1, expiry, new_generation, None, None))
        return tuple(leases)

    def _owned(self, cur, task_id, token, instant, fencing_generation=None):
        cur.execute(
            """SELECT task_json,state,claim_token,lease_expires_at,fencing_generation
               FROM tia_agent_tasks WHERE task_id=%s FOR UPDATE""", (task_id,),
        )
        row = cur.fetchone()
        if row is None or row[1] != StoredTaskState.IN_PROGRESS.value or row[2] != token:
            raise AgentTaskLeaseError("task lease is not owned by this worker")
        if row[3] is None or row[3] <= instant:
            raise AgentTaskLeaseError("task lease has expired")
        if fencing_generation is not None and row[4] != fencing_generation:
            raise AgentTaskLeaseError("task fencing generation is stale")
        task_raw = row[0] if isinstance(row[0], dict) else json.loads(row[0])
        return _decode_task(json.dumps(task_raw, ensure_ascii=False))

    def renew(self, task_id, claim_token, *, now=None, fencing_generation=None):
        instant = now or datetime.now(timezone.utc)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                task = self._owned(cur, task_id, claim_token, instant, fencing_generation)
                expiry = min(instant + timedelta(seconds=self.lease_seconds), task.deadline_at)
                if expiry <= instant:
                    raise AgentTaskLeaseError("task deadline has expired")
                cur.execute(
                    """UPDATE tia_agent_tasks SET lease_expires_at=%s,updated_at=%s
                       WHERE task_id=%s AND claim_token=%s""", (expiry, instant, task_id, claim_token),
                )
                self._event(cur, task_id, "lease_renewed", occurred_at=instant, lease_expires_at=expiry)
        return expiry

    def complete(self, task_id, claim_token, result, *, now=None, fencing_generation=None):
        instant = now or datetime.now(timezone.utc)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                task = self._owned(cur, task_id, claim_token, instant, fencing_generation)
                validate_result_for_task(task, result)
                cur.execute(
                    """UPDATE tia_agent_tasks SET state=%s,result_json=%s::jsonb,
                       claim_token=NULL,lease_expires_at=NULL,last_error=NULL,updated_at=%s
                       WHERE task_id=%s AND claim_token=%s""",
                    (result.status.value.upper(), _encode_result(result), instant, task_id, claim_token),
                )
                self._event(cur, task_id, "completed", occurred_at=instant)

    def _terminal(self, task_id, claim_token, *, state, event_type, error_code, now=None, fencing_generation=None):
        if not isinstance(error_code, str) or not error_code.strip() or len(error_code) > 128:
            raise ValueError("error_code must be non-empty text <=128 characters")
        instant = now or datetime.now(timezone.utc)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                self._owned(cur, task_id, claim_token, instant, fencing_generation)
                cur.execute(
                    """UPDATE tia_agent_tasks SET state=%s,claim_token=NULL,lease_expires_at=NULL,
                       last_error=%s,updated_at=%s WHERE task_id=%s AND claim_token=%s""",
                    (state.value, error_code, instant, task_id, claim_token),
                )
                self._event(cur, task_id, event_type, occurred_at=instant, error_code=error_code)

    def retry(self, task_id, claim_token, *, error_code, now=None, delay_seconds=0, fencing_generation=None):
        if isinstance(delay_seconds, bool) or not isinstance(delay_seconds, int) or delay_seconds < 0:
            raise ValueError("delay_seconds must be a non-negative integer")
        instant = now or datetime.now(timezone.utc)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                task = self._owned(cur, task_id, claim_token, instant, fencing_generation)
                cur.execute("SELECT attempts,max_attempts FROM tia_agent_tasks WHERE task_id=%s", (task_id,))
                attempts, max_tries = cur.fetchone()
                exhausted = attempts >= max_tries or task.deadline_at <= instant
                state = StoredTaskState.DEAD_LETTER if exhausted else StoredTaskState.PENDING
                available = instant if exhausted else instant + timedelta(seconds=delay_seconds)
                cur.execute(
                    """UPDATE tia_agent_tasks SET state=%s,available_at=%s,claim_token=NULL,
                       lease_expires_at=NULL,last_error=%s,updated_at=%s WHERE task_id=%s""",
                    (state.value, available, error_code, instant, task_id),
                )
                self._event(cur, task_id, "dead_lettered" if exhausted else "retry_scheduled",
                            occurred_at=instant, error_code=error_code)
        return state

    def require_review(self, task_id, claim_token, *, error_code, now=None, fencing_generation=None):
        self._terminal(task_id, claim_token, state=StoredTaskState.NEEDS_REVIEW,
                       event_type="needs_review", error_code=error_code, now=now,
                       fencing_generation=fencing_generation)

    def fail_permanently(self, task_id, claim_token, *, error_code, now=None, fencing_generation=None):
        self._terminal(task_id, claim_token, state=StoredTaskState.DEAD_LETTER,
                       event_type="dead_lettered", error_code=error_code, now=now,
                       fencing_generation=fencing_generation)

    def is_lease_current(self, task_id, fencing_generation, *, now=None):
        instant = now or datetime.now(timezone.utc)
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT 1 FROM tia_agent_tasks WHERE task_id=%s AND state='IN_PROGRESS'
                   AND fencing_generation=%s AND lease_expires_at>%s""",
                (task_id, fencing_generation, instant),
            )
            return cur.fetchone() is not None

    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation, *, now=None):
        # PostgreSQL workforce task claims are deliberately unavailable in this slice.
        return False

    def get(self, task_id):
        with self._connection.cursor() as cur:
            cur.execute("SELECT * FROM tia_agent_tasks WHERE task_id=%s", (task_id,))
            row = cur.fetchone()
            if row is None:
                return None
            names = [d.name for d in cur.description]
        data = dict(zip(names, row))
        task_raw = data["task_json"] if isinstance(data["task_json"], dict) else json.loads(data["task_json"])
        result_raw = data["result_json"]
        return StoredAgentTask(
            task=_decode_task(json.dumps(task_raw, ensure_ascii=False)),
            state=StoredTaskState(data["state"]), attempts=data["attempts"],
            max_attempts=data["max_attempts"], available_at=data["available_at"],
            created_at=data["created_at"], updated_at=data["updated_at"],
            last_error=data["last_error"],
            result=_decode_result(json.dumps(result_raw, ensure_ascii=False)) if result_raw else None,
            selected_worker_id=data["selected_worker_id"], last_attempt_id=data["last_attempt_id"],
        )

    def list_attempt_events(self, task_id, *, attempt_id=None, limit=100):
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be non-empty text")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connection.cursor() as cur:
            if attempt_id is None:
                cur.execute(
                    """SELECT event_id,task_id,attempt_id,attempt_number,worker_id,
                       fencing_generation,event_type,occurred_at,error_code,lease_expires_at
                       FROM tia_agent_task_attempt_events WHERE task_id=%s
                       ORDER BY occurred_at,event_id LIMIT %s""", (task_id, limit),
                )
            else:
                cur.execute(
                    """SELECT event_id,task_id,attempt_id,attempt_number,worker_id,
                       fencing_generation,event_type,occurred_at,error_code,lease_expires_at
                       FROM tia_agent_task_attempt_events WHERE task_id=%s AND attempt_id=%s
                       ORDER BY occurred_at,event_id LIMIT %s""", (task_id, attempt_id, limit),
                )
            return tuple(AgentTaskAttemptEvent(*row) for row in cur.fetchall())
