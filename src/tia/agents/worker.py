"""Queue-worker composition for durable TIA agent tasks.

The worker delegates authorization and execution to existing boundaries. It
never creates permissions, chooses a model, or invokes tools directly.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

from .execution import (
    AgentCapabilityAuthorizer,
    AgentExecutionDenied,
    AgentExecutionDeferred,
    AgentWorkerIdentityDenied,
    AgentExecutionService,
    AgentExecutor,
)
from .task_store import (
    AgentTaskLease,
    AgentTaskLeaseError,
    AgentTaskStore,
    StoredTaskState,
)


@dataclass(frozen=True, slots=True)
class AgentTaskWorkerRun:
    claimed: int
    succeeded: int
    completed_other: int
    retried: int
    dead_lettered: int
    lease_lost: int = 0
    needs_review: int = 0
    failed_over: int = 0
    incident_projection_scopes: int = 0
    incident_projection_examined: int = 0
    incident_projection_projected: int = 0
    incident_projection_failed: int = 0
    incident_projection_skipped: int = 0


class TIAAgentTaskWorker:
    """Run one bounded batch; the caller owns scheduling and process lifecycle."""

    def __init__(
        self, store: AgentTaskStore, *, authorizer: AgentCapabilityAuthorizer,
        executor: AgentExecutor, execution_service: AgentExecutionService | None = None,
        clock: Callable[[], datetime] | None = None,
        incident_projection_recovery_runner=None,
    ) -> None:
        if store is None or authorizer is None or executor is None:
            raise ValueError("task store, Foundation-backed authorizer and executor are required")
        if incident_projection_recovery_runner is not None and not callable(
            getattr(incident_projection_recovery_runner, "run_once", None)
        ):
            raise TypeError("incident projection recovery runner must expose async run_once(worker_id=...)")
        self.store = store
        self.authorizer = authorizer
        self.executor = executor
        self.execution_service = execution_service or AgentExecutionService()
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.incident_projection_recovery_runner = incident_projection_recovery_runner

    async def run_once(
        self, *, limit: int = 1, now: datetime | None = None,
        retry_delay_seconds: int = 5, worker_id: str | None = None,
        claim_intent_id: str | None = None, supervisor_id: str | None = None,
    ) -> AgentTaskWorkerRun:
        if isinstance(retry_delay_seconds, bool) or not isinstance(retry_delay_seconds, int) or retry_delay_seconds < 0:
            raise ValueError("retry_delay_seconds must be a non-negative integer")
        if worker_id is not None and (not isinstance(worker_id, str) or not worker_id.strip()):
            raise ValueError("worker_id must be non-empty text when supplied")
        if self.incident_projection_recovery_runner is not None and worker_id is None:
            raise RuntimeError("incident recovery requires the exact worker_id supplied by the managed worker loop")
        claim_time = now or self.clock()
        if supervisor_id is not None and limit != 1:
            raise ValueError("durable supervisor claim intents currently support exactly one lease per run")
        if supervisor_id is not None:
            if claim_intent_id is not None:
                raise ValueError("supply either claim_intent_id or supervisor_id, not both")
            if not isinstance(supervisor_id, str) or not supervisor_id.strip() or len(supervisor_id) > 128:
                raise ValueError("supervisor_id must be non-empty text <=128 characters")
            resolve_intent = getattr(self.store, "get_or_create_supervisor_claim_intent", None)
            if not callable(resolve_intent):
                raise RuntimeError("task store does not support durable supervisor claim intents")
            claim_intent_id = resolve_intent(supervisor_id, worker_id=worker_id, now=claim_time)
        if claim_intent_id is not None:
            prepare = getattr(self.store, "prepare_claim_intent", None)
            if not callable(prepare):
                raise RuntimeError("task store does not support durable caller-correlated claim intents")
            prepare(claim_intent_id, worker_id=worker_id, now=claim_time)
        if claim_intent_id is None:
            leases = self.store.claim(limit=limit, now=claim_time, worker_id=worker_id)
        else:
            claim_with_intent = getattr(self.store, "claim")
            leases = claim_with_intent(
                limit=limit, now=claim_time, worker_id=worker_id,
                claim_intent_id=claim_intent_id,
            )
            if leases:
                acknowledge = getattr(self.store, "acknowledge_claim_intent", None)
                if not callable(acknowledge):
                    raise RuntimeError("task store cannot acknowledge durable claim receipts")
                acknowledgement_time = now if now is not None else self.clock()
                acknowledge(claim_intent_id, worker_id=worker_id, now=acknowledgement_time)
        failed_over = sum(
            1 for lease in leases
            if lease.task.execution_policy is not None
            and lease.worker_id != lease.task.execution_policy.primary_worker_id
        )
        succeeded = completed_other = retried = dead_lettered = lease_lost = needs_review = 0
        for lease in leases:
            try:
                result = await self._execute_with_lease(lease)
            except AgentExecutionDeferred:
                try:
                    state = self.store.retry(
                        lease.task.task_id, lease.claim_token,
                        error_code="EXECUTION_DEPENDENCY_NOT_READY", now=self.clock(),
                        delay_seconds=retry_delay_seconds,
                        fencing_generation=lease.fencing_generation,
                    )
                    if state == StoredTaskState.PENDING:
                        retried += 1
                    else:
                        dead_lettered += 1
                except AgentTaskLeaseError:
                    lease_lost += 1
            except AgentWorkerIdentityDenied:
                try:
                    state = self.store.retry(
                        lease.task.task_id, lease.claim_token,
                        error_code="WORKER_IDENTITY_DENIED", now=self.clock(),
                        delay_seconds=retry_delay_seconds,
                        fencing_generation=lease.fencing_generation,
                    )
                    if state == StoredTaskState.PENDING:
                        retried += 1
                    else:
                        dead_lettered += 1
                except AgentTaskLeaseError:
                    lease_lost += 1
            except AgentExecutionDenied:
                try:
                    self.store.fail_permanently(
                        lease.task.task_id, lease.claim_token,
                        error_code="AUTHORIZATION_DENIED", now=self.clock(),
                        fencing_generation=lease.fencing_generation,
                    )
                    dead_lettered += 1
                except AgentTaskLeaseError:
                    lease_lost += 1
            except AgentTaskLeaseError:
                # The lease may have been lost while execution was in flight.
                # Attempt a fenced review transition; if ownership is already
                # gone, the expiry path will quarantine the task.
                try:
                    self.store.require_review(
                        lease.task.task_id, lease.claim_token,
                        error_code="LEASE_OR_EXECUTION_OUTCOME_UNKNOWN",
                        now=self.clock(), fencing_generation=lease.fencing_generation,
                    )
                    needs_review += 1
                except AgentTaskLeaseError:
                    lease_lost += 1
            except Exception as exc:
                # Once execution has been entered, an exception does not prove
                # that no external effect occurred. Preserve the task for review;
                # do not automatically replay on timeout or transport failure.
                code = "EXECUTION_TIMEOUT_OUTCOME_UNKNOWN" if isinstance(exc, TimeoutError) else "EXECUTION_ERROR_OUTCOME_UNKNOWN"
                try:
                    self.store.require_review(
                        lease.task.task_id, lease.claim_token,
                        error_code=code, now=self.clock(),
                        fencing_generation=lease.fencing_generation,
                    )
                    needs_review += 1
                except AgentTaskLeaseError:
                    lease_lost += 1
                    continue
            else:
                try:
                    self.store.complete(
                        lease.task.task_id, lease.claim_token, result, now=self.clock(),
                        fencing_generation=lease.fencing_generation,
                    )
                except AgentTaskLeaseError:
                    lease_lost += 1
                    continue
                if result.status.value == "succeeded":
                    succeeded += 1
                else:
                    completed_other += 1
        recovery = None
        if self.incident_projection_recovery_runner is not None:
            recovery = await self.incident_projection_recovery_runner.run_once(worker_id=worker_id)
        return AgentTaskWorkerRun(
            claimed=len(leases), succeeded=succeeded,
            completed_other=completed_other, retried=retried,
            dead_lettered=dead_lettered, lease_lost=lease_lost,
            needs_review=needs_review, failed_over=failed_over,
            incident_projection_scopes=getattr(recovery, "scope_count", 0),
            incident_projection_examined=getattr(recovery, "examined", 0),
            incident_projection_projected=getattr(recovery, "projected", 0),
            incident_projection_failed=getattr(recovery, "failed", 0),
            incident_projection_skipped=getattr(recovery, "skipped", 0),
        )

    async def _execute_with_lease(self, lease: AgentTaskLease):
        """Renew long-running task leases while the bounded executor is active."""
        stop = asyncio.Event()
        lease_lost = False
        interval = max(0.01, min(self.store.lease_seconds / 3, 30.0))

        async def heartbeat() -> None:
            nonlocal lease_lost
            while not stop.is_set():
                try:
                    await asyncio.wait_for(stop.wait(), timeout=interval)
                    return
                except asyncio.TimeoutError:
                    pass
                try:
                    self.store.renew(
                        lease.task.task_id, lease.claim_token, now=self.clock(),
                        fencing_generation=lease.fencing_generation,
                    )
                except Exception:
                    lease_lost = True
                    return

        # A queue supervisor/claim owner is not automatically the employee
        # identity assigned by an immutable task execution policy. Only
        # policy-bound tasks may pass worker/attempt identity into Foundation
        # authorization and the execution context.
        execution_worker_id = (
            lease.worker_id if lease.task.execution_policy is not None else None
        )
        execution_attempt_id = (
            lease.attempt_id if lease.task.execution_policy is not None else None
        )
        execution = asyncio.create_task(self.execution_service.execute(
            lease.task, authorizer=self.authorizer, executor=self.executor,
            fencing_generation=lease.fencing_generation, lease_validator=self.store,
            worker_id=execution_worker_id, attempt_id=execution_attempt_id,
        ))
        pulse = asyncio.create_task(heartbeat())
        try:
            done, _ = await asyncio.wait(
                (execution, pulse), return_when=asyncio.FIRST_COMPLETED,
            )
            if pulse in done and lease_lost:
                execution.cancel()
                await asyncio.gather(execution, return_exceptions=True)
                raise AgentTaskLeaseError("task lease could not be renewed")
            return await execution
        finally:
            stop.set()
            pulse.cancel()
            await asyncio.gather(pulse, return_exceptions=True)
