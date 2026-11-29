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
    AgentExecutionService,
    AgentExecutor,
)
from .recovery import (
    AgentEffectClass, AgentFailureClass, AgentWorkerCandidate, RecoveryAction,
    recovery_action_for_failure,
)
from .contracts import AgentTaskEnvelope
from .effect_journal import ToolEffectReconciliationRequired
from .tool_broker import ToolAccessDenied, ToolBrokerError
from .task_store import (
    AgentTaskLease,
    AgentTaskLeaseError,
    SQLiteAgentTaskStore,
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
    failed_over: int = 0
    needs_review: int = 0


class TIAAgentTaskWorker:
    """Run one bounded batch; the caller owns scheduling and process lifecycle."""

    def __init__(
        self, store: SQLiteAgentTaskStore, *, authorizer: AgentCapabilityAuthorizer,
        executor: AgentExecutor, execution_service: AgentExecutionService | None = None,
        clock: Callable[[], datetime] | None = None,
        failure_classifier: Callable[[Exception], AgentFailureClass] | None = None,
        alternate_candidate_resolver: Callable[[AgentTaskEnvelope, str], AgentWorkerCandidate | None] | None = None,
    ) -> None:
        if store is None or authorizer is None or executor is None:
            raise ValueError("task store, Foundation-backed authorizer and executor are required")
        self.store = store
        self.authorizer = authorizer
        self.executor = executor
        self.execution_service = execution_service or AgentExecutionService()
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.failure_classifier = failure_classifier or self._default_failure_classifier
        self.alternate_candidate_resolver = alternate_candidate_resolver

    @staticmethod
    def _default_failure_classifier(exc: Exception) -> AgentFailureClass:
        """Classify known safety failures; unknown exceptions remain transient."""
        if isinstance(exc, ToolEffectReconciliationRequired):
            return AgentFailureClass.EXTERNAL_EFFECT_UNKNOWN
        if isinstance(exc, ToolAccessDenied):
            return AgentFailureClass.POLICY_DENIED
        if isinstance(exc, ToolBrokerError):
            return AgentFailureClass.QUALITY_REJECTED
        if isinstance(exc, TimeoutError):
            return AgentFailureClass.EXECUTION_TIMEOUT
        return AgentFailureClass.TRANSIENT_TRANSPORT

    async def run_once(
        self, *, limit: int = 1, now: datetime | None = None,
        retry_delay_seconds: int = 5, worker_id: str | None = None,
    ) -> AgentTaskWorkerRun:
        if isinstance(retry_delay_seconds, bool) or not isinstance(retry_delay_seconds, int) or retry_delay_seconds < 0:
            raise ValueError("retry_delay_seconds must be a non-negative integer")
        if worker_id is not None and (not isinstance(worker_id, str) or not worker_id.strip()):
            raise ValueError("worker_id must be non-empty text when supplied")
        claim_time = now or self.clock()
        if self.alternate_candidate_resolver is not None:
            for expired in self.store.list_expired_leases(now=claim_time):
                if (
                    expired.task.execution_policy is not None
                    and expired.task.execution_policy.effect_class == AgentEffectClass.EXTERNAL_NON_IDEMPOTENT
                ):
                    self.store.mark_expired_needs_review(expired.task.task_id, now=claim_time)
                    continue
                try:
                    candidate = self.alternate_candidate_resolver(expired.task, expired.worker_id)
                    if candidate is not None:
                        policy = expired.task.execution_policy
                        backoff = policy.retry_backoff_seconds if policy is not None else ()
                        delay = (
                            backoff[min(max(0, expired.attempts - 1), len(backoff) - 1)]
                            if backoff else retry_delay_seconds
                        )
                        self.store.failover_expired_lease(
                            expired.task.task_id, candidate, now=claim_time,
                            delay_seconds=delay,
                        )
                except AgentTaskLeaseError:
                    # Another worker may have recovered it, or no safe alternate was eligible.
                    continue
                except Exception:
                    # Resolver failures never grant a broader candidate set.
                    continue
        leases = self.store.claim(
            limit=limit, now=claim_time, worker_id=worker_id,
        )
        succeeded = completed_other = retried = dead_lettered = lease_lost = failed_over = needs_review = 0
        for lease in leases:
            try:
                result = await self._execute_with_lease(lease)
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
                lease_lost += 1
            except Exception as exc:
                code = "EXECUTION_TIMEOUT" if isinstance(exc, TimeoutError) else "EXECUTION_ERROR"
                backoff = lease.task.execution_policy.retry_backoff_seconds if lease.task.execution_policy else ()
                policy_delay = (
                    backoff[min(max(0, lease.attempts - 1), len(backoff) - 1)]
                    if backoff else retry_delay_seconds
                )
                failure_class = None
                action = None
                candidate = None
                if lease.worker_id is not None and self.failure_classifier is not None:
                    try:
                        failure_class = AgentFailureClass(self.failure_classifier(exc))
                        action = recovery_action_for_failure(failure_class)
                        if action == RecoveryAction.FAILOVER and self.alternate_candidate_resolver is not None:
                            candidate = self.alternate_candidate_resolver(lease.task, lease.worker_id)
                    except Exception:
                        failure_class = None
                        action = None
                        candidate = None
                if (
                    lease.task.execution_policy is not None
                    and lease.task.execution_policy.effect_class == AgentEffectClass.EXTERNAL_NON_IDEMPOTENT
                ):
                    action = RecoveryAction.RECONCILE_EFFECT
                if action in {RecoveryAction.RECONCILE_EFFECT, RecoveryAction.REQUIRE_REVIEW}:
                    try:
                        self.store.mark_needs_review(
                            lease.task.task_id, lease.claim_token,
                            error_code=(
                                "EXTERNAL_EFFECT_RECONCILIATION_REQUIRED"
                                if action == RecoveryAction.RECONCILE_EFFECT
                                else "EXECUTION_REQUIRES_REVIEW"
                            ),
                            now=self.clock(), fencing_generation=lease.fencing_generation,
                        )
                        needs_review += 1
                    except AgentTaskLeaseError:
                        lease_lost += 1
                    continue
                if action == RecoveryAction.TERMINAL_DENIAL:
                    try:
                        self.store.fail_permanently(
                            lease.task.task_id, lease.claim_token,
                            error_code="RECOVERY_POLICY_DENIED", now=self.clock(),
                            fencing_generation=lease.fencing_generation,
                        )
                        dead_lettered += 1
                    except AgentTaskLeaseError:
                        lease_lost += 1
                    continue
                if candidate is not None and failure_class is not None:
                    try:
                        self.store.failover(
                            lease.task.task_id, lease.claim_token, candidate,
                            failure_class=failure_class, now=self.clock(),
                            fencing_generation=lease.fencing_generation,
                            delay_seconds=policy_delay,
                        )
                    except AgentTaskLeaseError:
                        try:
                            self.store.mark_needs_review(
                                lease.task.task_id, lease.claim_token,
                                error_code="FAILOVER_POLICY_DENIED", now=self.clock(),
                                fencing_generation=lease.fencing_generation,
                            )
                            needs_review += 1
                        except AgentTaskLeaseError:
                            lease_lost += 1
                    else:
                        failed_over += 1
                    continue
                try:
                    state = self.store.retry(
                        lease.task.task_id, lease.claim_token,
                        error_code=code, now=self.clock(), delay_seconds=policy_delay,
                        fencing_generation=lease.fencing_generation,
                    )
                except AgentTaskLeaseError:
                    lease_lost += 1
                    continue
                if state == StoredTaskState.DEAD_LETTER:
                    dead_lettered += 1
                else:
                    retried += 1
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
        return AgentTaskWorkerRun(
            claimed=len(leases), succeeded=succeeded,
            completed_other=completed_other, retried=retried,
            dead_lettered=dead_lettered, lease_lost=lease_lost,
            failed_over=failed_over, needs_review=needs_review,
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

        execution = asyncio.create_task(self.execution_service.execute(
            lease.task, authorizer=self.authorizer, executor=self.executor,
            worker_id=lease.worker_id,
            attempt_id=lease.attempt_id,
            fencing_generation=lease.fencing_generation,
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
