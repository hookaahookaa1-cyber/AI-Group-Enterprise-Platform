"""Caller-managed PostgreSQL implementation of the TIA AgentTaskStore contract.

Governed claims use the provider-neutral workforce resolver, PostgreSQL
Foundation workforce read port and Group capability reservation repository.
All eligibility revalidation, capacity reservation, task lease/fencing and
attempt-history writes join the same caller-owned PostgreSQL transaction.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from typing import Any, Callable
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

    def __init__(
        self, connection: Any, *, lease_seconds: int = 60, max_attempts: int = 3,
        clock: Callable[[], datetime] | None = None,
    ):
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("a caller-managed psycopg connection is required")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        self._connection = connection
        self.workforce_candidate_resolver = None
        self.require_governed_candidate_resolution = False
        self.allow_initial_alternate_claims = False
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts
        if clock is not None and not callable(clock):
            raise TypeError("clock must be callable when supplied")
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @property
    def connection(self):
        return self._connection

    def _instant(self, now: datetime | None = None) -> datetime:
        instant = now if now is not None else self._clock()
        if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("task-store clock must return a timezone-aware datetime")
        return instant

    @staticmethod
    def _json(value):
        return value if isinstance(value, dict) else json.loads(value)

    def _event(self, cur, task_id, event_type, *, occurred_at, error_code=None, lease_expires_at=None, attempt_id=None):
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
            (uuid4().hex, task_id, attempt_id if attempt_id is not None else row[2], row[0], row[1], row[3], event_type,
             occurred_at, error_code, lease_expires_at),
        )

    def enqueue(self, task: AgentTaskEnvelope, *, now: datetime | None = None, max_attempts: int | None = None) -> bool:
        if not isinstance(task, AgentTaskEnvelope):
            raise TypeError("task must be an AgentTaskEnvelope")
        limit = min(self.max_attempts if max_attempts is None else max_attempts, task.attempt_limit)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
            raise ValueError("max_attempts must be between 1 and 10")
        instant = self._instant(now)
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

    def enqueue_with_provenance(
        self, task: AgentTaskEnvelope, plan, *, provenance_store,
        now: datetime | None = None, max_attempts: int | None = None,
    ) -> bool:
        """Atomically enqueue one task and its immutable D03 provenance plan.

        The plan store must use this exact caller-owned PostgreSQL connection.
        Nested component transactions are savepoints under this outer boundary;
        if either task enqueue or provenance persistence fails, both roll back.
        """
        if getattr(provenance_store, "connection", None) is not self._connection:
            raise ValueError("task and provenance plan stores must share the exact PostgreSQL connection")
        if not callable(getattr(provenance_store, "save_for_task", None)):
            raise TypeError("a PostgreSQL task provenance plan store is required")
        with self._connection.transaction():
            inserted = self.enqueue(task, now=now, max_attempts=max_attempts)
            provenance_store.save_for_task(task, plan)
            return inserted

    def configure_workforce_candidate_resolution(
        self, resolver, *, required=True, allow_initial_alternate_claims=False,
    ):
        if not isinstance(required, bool) or not isinstance(allow_initial_alternate_claims, bool):
            raise TypeError("required and allow_initial_alternate_claims must be boolean")
        if allow_initial_alternate_claims and not required:
            raise ValueError("initial alternate claims require mandatory workforce resolution")
        if self._connection.info.transaction_status != 0:
            raise AgentTaskStoreError("workforce resolution cannot be configured during an active transaction")
        if resolver is not None:
            profile_repository = getattr(resolver, "profile_repository", None)
            workforce_port = getattr(resolver, "foundation_workforce_port", None)
            if getattr(profile_repository, "connection", None) is not self._connection:
                raise ValueError("workforce capability repository must share the exact PostgreSQL task-store connection")
            if getattr(workforce_port, "connection", None) is not self._connection:
                raise ValueError("Foundation workforce port must share the exact PostgreSQL task-store connection")
            if not callable(getattr(resolver, "resolve", None)):
                raise TypeError("workforce resolver must expose resolve(task, policy=...)")
        if required and resolver is None:
            raise ValueError("governed candidate resolution requires an authoritative workforce resolver")
        self.workforce_candidate_resolver = resolver
        self.require_governed_candidate_resolution = required
        self.allow_initial_alternate_claims = allow_initial_alternate_claims

    def _release_worker_capacity(self, task_id, *, occurred_at):
        resolver = self.workforce_candidate_resolver
        if resolver is not None:
            resolver.profile_repository.release_task_slot(
                task_id, updated_at=_timestamp(occurred_at),
            )

    def _reconcile_capacity_reservations(self, *, cur, occurred_at):
        resolver = self.workforce_candidate_resolver
        if resolver is None:
            return
        cur.execute(
            """SELECT r.task_id,r.employee_id,r.group_id,t.state,t.selected_worker_id,t.task_json
               FROM group_agent_task_reservations r
               LEFT JOIN tia_agent_tasks t ON t.task_id=r.task_id
               WHERE r.status='reserved'"""
        )
        for task_id, employee_id, group_id, state, selected_worker_id, task_raw in cur.fetchall():
            task_is_active_owner = False
            if state == StoredTaskState.IN_PROGRESS.value and selected_worker_id == employee_id and task_raw is not None:
                task = _decode_task(json.dumps(self._json(task_raw), ensure_ascii=False))
                task_is_active_owner = task.scope.group_id == group_id
            if not task_is_active_owner:
                self._release_worker_capacity(task_id, occurred_at=occurred_at)

        cur.execute(
            "SELECT task_id,task_json,selected_worker_id FROM tia_agent_tasks WHERE state=%s",
            (StoredTaskState.IN_PROGRESS.value,),
        )
        for task_id, task_raw, selected_worker_id in cur.fetchall():
            task = _decode_task(json.dumps(self._json(task_raw), ensure_ascii=False))
            if task.execution_policy is None:
                continue
            if selected_worker_id not in (
                task.execution_policy.primary_worker_id,
                *task.execution_policy.allowed_alternate_worker_ids,
            ):
                raise AgentTaskStoreError(
                    "active governed task worker is outside its immutable candidate policy; capacity claims are paused"
                )
            cur.execute(
                """SELECT employee_id,group_id,status FROM group_agent_task_reservations
                   WHERE task_id=%s""", (task_id,),
            )
            reservation = cur.fetchone()
            if (
                reservation is None or reservation[2] != "reserved"
                or reservation[0] != selected_worker_id or reservation[1] != task.scope.group_id
            ):
                raise AgentTaskStoreError(
                    "active governed task is missing its exact worker capacity reservation; claims are paused"
                )

    def get_or_create_supervisor_claim_intent(self, supervisor_id, *, worker_id=None, now=None):
        """Return the stable active claim-intent ID for a restart-stable supervisor.

        The supervisor ID is a caller identity, distinct from worker_id and task_id.
        It must be stable across restarts and unique per logical worker supervisor.
        """
        if not isinstance(supervisor_id, str) or not supervisor_id.strip() or len(supervisor_id) > 128:
            raise ValueError("supervisor_id must be non-empty text <=128 characters")
        if worker_id is not None and (not isinstance(worker_id, str) or not worker_id.strip()):
            raise ValueError("worker_id must be non-empty text when supplied")
        instant = self._instant(now)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                # Serialize first-time creation as well as cursor rotation for this
                # logical supervisor. Hash collisions only cause harmless extra serialization.
                cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (supervisor_id,))
                cur.execute(
                    """SELECT s.worker_id,s.current_claim_intent_id,i.state,
                              i.lease_expires_at,i.task_id,t.state,t.lease_expires_at
                       FROM tia_agent_claim_supervisors s
                       JOIN tia_agent_claim_intents i
                         ON i.claim_intent_id=s.current_claim_intent_id
                       LEFT JOIN tia_agent_tasks t ON t.task_id=i.task_id
                       WHERE s.supervisor_id=%s
                       FOR UPDATE OF s,i""",
                    (supervisor_id,),
                )
                row = cur.fetchone()
                if row is not None and row[0] != worker_id:
                    raise AgentTaskConflict("supervisor ID is already bound to a different worker")
                if row is not None:
                    intent_id = row[1]
                    state = row[2]
                    if state == "PENDING":
                        return intent_id
                    if (
                        state == "CLAIMED"
                        and row[5] == StoredTaskState.IN_PROGRESS.value
                        and row[3] is not None and row[3] > instant
                        and row[6] is not None and row[6] > instant
                        and row[3] == row[6]
                    ):
                        return intent_id
                    # ACKNOWLEDGED, expired, completed or otherwise stale intents
                    # are never replayed. The next claim will run the normal expiry
                    # sweep and may claim a different pending task.
                intent_id = uuid4().hex
                cur.execute(
                    """INSERT INTO tia_agent_claim_intents
                       (claim_intent_id,worker_id,state,created_at,updated_at)
                       VALUES (%s,%s,'PENDING',%s,%s)""",
                    (intent_id, worker_id, instant, instant),
                )
                if row is None:
                    cur.execute(
                        """INSERT INTO tia_agent_claim_supervisors
                           (supervisor_id,worker_id,current_claim_intent_id,created_at,updated_at)
                           VALUES (%s,%s,%s,%s,%s)""",
                        (supervisor_id, worker_id, intent_id, instant, instant),
                    )
                else:
                    cur.execute(
                        """UPDATE tia_agent_claim_supervisors
                           SET current_claim_intent_id=%s,updated_at=%s
                           WHERE supervisor_id=%s AND current_claim_intent_id=%s""",
                        (intent_id, instant, supervisor_id, row[1]),
                    )
                    if cur.rowcount != 1:
                        raise AgentTaskConflict("supervisor claim-intent cursor changed concurrently")
                return intent_id

    def prepare_claim_intent(self, claim_intent_id, *, worker_id=None, now=None):
        """Durably register a caller-held claim ID before attempting a lease claim.

        Repeating the same ID is idempotent only for the same worker binding.
        The caller must persist and reuse this ID after any ambiguous response.
        """
        if not isinstance(claim_intent_id, str) or not claim_intent_id.strip() or len(claim_intent_id) > 128:
            raise ValueError("claim_intent_id must be non-empty text <=128 characters")
        if worker_id is not None and (not isinstance(worker_id, str) or not worker_id.strip()):
            raise ValueError("worker_id must be non-empty text when supplied")
        instant = self._instant(now)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO tia_agent_claim_intents
                       (claim_intent_id,worker_id,state,created_at,updated_at)
                       VALUES (%s,%s,'PENDING',%s,%s)
                       ON CONFLICT (claim_intent_id) DO NOTHING""",
                    (claim_intent_id, worker_id, instant, instant),
                )
                cur.execute(
                    """SELECT worker_id,state FROM tia_agent_claim_intents
                       WHERE claim_intent_id=%s FOR UPDATE""",
                    (claim_intent_id,),
                )
                row = cur.fetchone()
                if row is None or row[0] != worker_id:
                    raise AgentTaskConflict("claim intent ID is already bound to a different worker")
                return row[1]

    def acknowledge_claim_intent(self, claim_intent_id, *, worker_id=None, now=None):
        """Fence delivery: a caller must durably acknowledge a recovered lease before execution."""
        if not isinstance(claim_intent_id, str) or not claim_intent_id.strip() or len(claim_intent_id) > 128:
            raise ValueError("claim_intent_id must be non-empty text <=128 characters")
        instant = self._instant(now)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT worker_id,state,task_id,claim_token,attempt_id,
                              fencing_generation,lease_expires_at
                       FROM tia_agent_claim_intents
                       WHERE claim_intent_id=%s FOR UPDATE""",
                    (claim_intent_id,),
                )
                intent = cur.fetchone()
                if intent is None or intent[0] != worker_id:
                    raise AgentTaskLeaseError("claim intent is missing or bound to another worker")
                if intent[1] != "CLAIMED":
                    raise AgentTaskLeaseError("claim intent has no unacknowledged lease receipt")
                cur.execute(
                    """SELECT state,claim_token,lease_expires_at,last_attempt_id,fencing_generation
                       FROM tia_agent_tasks WHERE task_id=%s FOR UPDATE""",
                    (intent[2],),
                )
                task = cur.fetchone()
                if (
                    task is None or task[0] != StoredTaskState.IN_PROGRESS.value
                    or task[1] != intent[3] or task[2] is None or task[2] <= instant
                    or task[3] != intent[4] or task[4] != intent[5] or task[2] != intent[6]
                ):
                    raise AgentTaskLeaseError("claim intent lease is no longer current; outcome is UNKNOWN")
                cur.execute(
                    """UPDATE tia_agent_claim_intents SET state='ACKNOWLEDGED',claim_token=NULL,updated_at=%s
                       WHERE claim_intent_id=%s AND state='CLAIMED'""",
                    (instant, claim_intent_id),
                )
                if cur.rowcount != 1:
                    raise AgentTaskLeaseError("claim intent acknowledgement raced with another consumer")
        return True

    def claim(self, *, limit=1, now=None, worker_id=None, claim_intent_id=None):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("claim limit must be between 1 and 100")
        if worker_id is not None and (not isinstance(worker_id, str) or not worker_id.strip()):
            raise ValueError("worker_id must be non-empty text when supplied")
        if claim_intent_id is not None:
            if not isinstance(claim_intent_id, str) or not claim_intent_id.strip() or len(claim_intent_id) > 128:
                raise ValueError("claim_intent_id must be non-empty text <=128 characters")
            if limit != 1:
                raise ValueError("durable claim intents currently support exactly one lease per intent")
        instant = self._instant(now)
        leases = []
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                intent = None
                if claim_intent_id is not None:
                    cur.execute(
                        """SELECT worker_id,state,task_id,claim_token,attempt_id,
                                  fencing_generation,lease_expires_at
                           FROM tia_agent_claim_intents
                           WHERE claim_intent_id=%s FOR UPDATE""",
                        (claim_intent_id,),
                    )
                    intent = cur.fetchone()
                    if intent is None or intent[0] != worker_id:
                        raise AgentTaskLeaseError("claim intent is missing or bound to another worker")
                    if intent[1] == "ACKNOWLEDGED":
                        raise AgentTaskLeaseError("claim intent was already acknowledged; execution outcome is UNKNOWN")
                    if intent[1] == "CLAIMED":
                        cur.execute(
                            """SELECT task_json,state,attempts,lease_expires_at,
                                      fencing_generation,selected_worker_id,last_attempt_id,claim_token
                               FROM tia_agent_tasks WHERE task_id=%s FOR UPDATE""",
                            (intent[2],),
                        )
                        claimed = cur.fetchone()
                        if (
                            claimed is None or claimed[1] != StoredTaskState.IN_PROGRESS.value
                            or claimed[3] is None or claimed[3] <= instant
                            or claimed[4] != intent[5] or claimed[6] != intent[4]
                            or claimed[7] != intent[3] or claimed[3] != intent[6]
                        ):
                            raise AgentTaskLeaseError("claim intent outcome is UNKNOWN; lease is no longer recoverable")
                        task_raw = claimed[0] if isinstance(claimed[0], dict) else json.loads(claimed[0])
                        return (AgentTaskLease(
                            _decode_task(json.dumps(task_raw, ensure_ascii=False)),
                            intent[3], claimed[2], claimed[3], claimed[4],
                            claimed[5], intent[4],
                        ),)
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
                    self._release_worker_capacity(expired_id, occurred_at=instant)
                    self._event(cur, expired_id, "lease_expired_outcome_unknown",
                                occurred_at=instant, error_code="LEASE_EXPIRED_OUTCOME_UNKNOWN")
                self._reconcile_capacity_reservations(cur=cur, occurred_at=instant)
                cur.execute(
                    """SELECT task_id,task_json,attempts,max_attempts,fencing_generation,selected_worker_id
                       FROM tia_agent_tasks WHERE state='PENDING' AND available_at<=%s
                       ORDER BY created_at,task_id LIMIT %s FOR UPDATE SKIP LOCKED""",
                    (instant, limit),
                )
                rows = cur.fetchall()
                for task_id, task_raw, attempts, max_tries, generation, selected_worker in rows:
                    task = _decode_task(json.dumps(self._json(task_raw), ensure_ascii=False))
                    if task.deadline_at <= instant:
                        cur.execute(
                            """UPDATE tia_agent_tasks SET state='DEAD_LETTER',
                               last_error='TASK_DEADLINE_EXPIRED',updated_at=%s WHERE task_id=%s""",
                            (instant, task_id),
                        )
                        self._event(cur, task_id, "task_deadline_expired",
                                    occurred_at=instant, error_code="TASK_DEADLINE_EXPIRED")
                        continue

                    policy = task.execution_policy
                    alternate_selected = False
                    selected_worker_id = worker_id
                    if policy is None:
                        if worker_id is not None:
                            continue
                        selected_worker_id = None
                    else:
                        if not isinstance(worker_id, str) or not worker_id.strip():
                            continue
                        if selected_worker not in (None, worker_id):
                            continue
                        resolver = self.workforce_candidate_resolver
                        if self.require_governed_candidate_resolution and resolver is None:
                            raise AgentTaskStoreError(
                                "governed task claim requires authoritative workforce resolution"
                            )
                        if resolver is None:
                            raise AgentTaskStoreError(
                                "PostgreSQL governed task claims require the exact-connection workforce resolver"
                            )
                        resolution = resolver.resolve(task, policy=policy)
                        candidate = next(
                            (item for item in resolution.eligible_candidates if item.worker_id == worker_id),
                            None,
                        )
                        if worker_id == policy.primary_worker_id:
                            if selected_worker not in (None, policy.primary_worker_id) or candidate is None:
                                continue
                        elif worker_id in policy.allowed_alternate_worker_ids:
                            if candidate is None:
                                continue
                            if selected_worker is None:
                                if (
                                    not self.allow_initial_alternate_claims
                                    or attempts != 0
                                    or policy.max_failovers < 1
                                ):
                                    continue
                                primary_candidate = next(
                                    (item for item in resolution.eligible_candidates
                                     if item.worker_id == policy.primary_worker_id), None,
                                )
                                primary_rejection = next(
                                    (item.reason_code for item in resolution.rejected_candidates
                                     if item.worker_id == policy.primary_worker_id), None,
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
                            employee_id=worker_id, task_id=task_id, scope=task.scope,
                            updated_at=_timestamp(instant),
                        )
                        if not reserved:
                            continue

                        cur.execute(
                            """SELECT COUNT(DISTINCT attempt_id)
                               FROM tia_agent_task_attempt_events
                               WHERE task_id=%s AND worker_id=%s AND event_type='claimed'""",
                            (task_id, worker_id),
                        )
                        prior_worker_attempts = cur.fetchone()[0]
                        if prior_worker_attempts >= 1 + policy.max_same_worker_retries:
                            error_code = (
                                "PRIMARY_WORKER_RETRY_BUDGET_EXHAUSTED"
                                if worker_id == policy.primary_worker_id
                                else "ALTERNATE_WORKER_RETRY_BUDGET_EXHAUSTED"
                            )
                            cur.execute(
                                """UPDATE tia_agent_tasks SET state='DEAD_LETTER',last_error=%s,updated_at=%s
                                   WHERE task_id=%s AND state='PENDING'""",
                                (error_code, instant, task_id),
                            )
                            self._event(cur, task_id, "dead_lettered",
                                        occurred_at=instant, error_code=error_code)
                            self._release_worker_capacity(task_id, occurred_at=instant)
                            continue

                    token, attempt_id = uuid4().hex, uuid4().hex
                    expiry = min(instant + timedelta(seconds=self.lease_seconds), task.deadline_at)
                    new_generation = generation + 1
                    cur.execute(
                        """UPDATE tia_agent_tasks SET state='IN_PROGRESS',attempts=attempts+1,
                           claim_token=%s,lease_expires_at=%s,fencing_generation=%s,
                           selected_worker_id=COALESCE(selected_worker_id,%s),last_attempt_id=%s,updated_at=%s
                           WHERE task_id=%s AND state='PENDING'""",
                        (token, expiry, new_generation, selected_worker_id, attempt_id, instant, task_id),
                    )
                    if cur.rowcount != 1:
                        raise AgentTaskLeaseError("task changed before claim could be committed")
                    if alternate_selected:
                        self._event(cur, task_id, "alternate_worker_selected",
                                    occurred_at=instant, attempt_id=attempt_id)
                    self._event(cur, task_id, "claimed", occurred_at=instant,
                                lease_expires_at=expiry, attempt_id=attempt_id)
                    leases.append(AgentTaskLease(
                        task, token, attempts + 1, expiry, new_generation,
                        selected_worker_id, attempt_id if selected_worker_id is not None or claim_intent_id is not None else None,
                    ))
                    if claim_intent_id is not None:
                        cur.execute(
                            """UPDATE tia_agent_claim_intents
                               SET state='CLAIMED',task_id=%s,claim_token=%s,attempt_id=%s,
                                   fencing_generation=%s,lease_expires_at=%s,updated_at=%s
                               WHERE claim_intent_id=%s AND state='PENDING'""",
                            (task_id, token, attempt_id, new_generation, expiry, instant, claim_intent_id),
                        )
                        if cur.rowcount != 1:
                            raise AgentTaskLeaseError("claim intent changed before receipt could be committed")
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
        instant = self._instant(now)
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
        instant = self._instant(now)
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
                self._release_worker_capacity(task_id, occurred_at=instant)

    def _terminal(self, task_id, claim_token, *, state, event_type, error_code, now=None, fencing_generation=None):
        if not isinstance(error_code, str) or not error_code.strip() or len(error_code) > 128:
            raise ValueError("error_code must be non-empty text <=128 characters")
        instant = self._instant(now)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                self._owned(cur, task_id, claim_token, instant, fencing_generation)
                cur.execute(
                    """UPDATE tia_agent_tasks SET state=%s,claim_token=NULL,lease_expires_at=NULL,
                       last_error=%s,updated_at=%s WHERE task_id=%s AND claim_token=%s""",
                    (state.value, error_code, instant, task_id, claim_token),
                )
                self._event(cur, task_id, event_type, occurred_at=instant, error_code=error_code)
                self._release_worker_capacity(task_id, occurred_at=instant)

    def retry(self, task_id, claim_token, *, error_code, now=None, delay_seconds=0, fencing_generation=None):
        if isinstance(delay_seconds, bool) or not isinstance(delay_seconds, int) or delay_seconds < 0:
            raise ValueError("delay_seconds must be a non-negative integer")
        instant = self._instant(now)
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
                self._release_worker_capacity(task_id, occurred_at=instant)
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
        instant = self._instant(now)

        def read_current():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT 1 FROM tia_agent_tasks WHERE task_id=%s AND state='IN_PROGRESS'
                       AND fencing_generation=%s AND lease_expires_at>%s""",
                    (task_id, fencing_generation, instant),
                )
                return cur.fetchone() is not None

        # A standalone lease check must not leave an implicit psycopg
        # transaction open: the invocation ledger requires an idle connection
        # before its atomic fenced claim. Inside a caller UoW, join it.
        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                return read_current()
        return read_current()

    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation, *, now=None):
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be non-empty text")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be non-empty text")
        if not isinstance(attempt_id, str) or not attempt_id.strip():
            raise ValueError("attempt_id must be non-empty text")
        if isinstance(fencing_generation, bool) or not isinstance(fencing_generation, int) or fencing_generation < 1:
            raise ValueError("fencing_generation must be a positive integer")
        instant = self._instant(now)

        def read_current():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT 1 FROM tia_agent_tasks
                       WHERE task_id=%s AND state='IN_PROGRESS' AND selected_worker_id=%s
                         AND last_attempt_id=%s AND fencing_generation=%s AND lease_expires_at>%s""",
                    (task_id, worker_id, attempt_id, fencing_generation, instant),
                )
                return cur.fetchone() is not None

        # Standalone checks own a short read transaction only when idle.
        # Checks made by claim_fenced or a destination adapter join the
        # existing caller transaction without committing it.
        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                return read_current()
        return read_current()

    def get(self, task_id):
        def read_current():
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

        # A standalone read owns a short transaction; a read inside a caller
        # unit-of-work joins it without committing or releasing the outer scope.
        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                return read_current()
        return read_current()

    def list_attempt_events(self, task_id, *, attempt_id=None, limit=100):
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be non-empty text")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")

        def read_current():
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

        # Match get(): standalone reads close their implicit transaction while
        # reads inside a caller-owned transaction leave that transaction intact.
        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                return read_current()
        return read_current()
