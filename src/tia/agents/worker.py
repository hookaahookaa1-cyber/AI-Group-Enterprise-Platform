"""Queue-worker composition for durable TIA agent tasks.

The worker delegates authorization and execution to existing boundaries. It
never creates permissions, chooses a model, or invokes tools directly.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .execution import (
    AgentCapabilityAuthorizer,
    AgentExecutionDenied,
    AgentExecutionService,
    AgentExecutor,
)
from .task_store import SQLiteAgentTaskStore, StoredTaskState


@dataclass(frozen=True, slots=True)
class AgentTaskWorkerRun:
    claimed: int
    succeeded: int
    completed_other: int
    retried: int
    dead_lettered: int


class TIAAgentTaskWorker:
    """Run one bounded batch; the caller owns scheduling and process lifecycle."""

    def __init__(
        self, store: SQLiteAgentTaskStore, *, authorizer: AgentCapabilityAuthorizer,
        executor: AgentExecutor, execution_service: AgentExecutionService | None = None,
    ) -> None:
        if store is None or authorizer is None or executor is None:
            raise ValueError("task store, Foundation-backed authorizer and executor are required")
        self.store = store
        self.authorizer = authorizer
        self.executor = executor
        self.execution_service = execution_service or AgentExecutionService()

    async def run_once(
        self, *, limit: int = 1, now: datetime | None = None,
        retry_delay_seconds: int = 5,
    ) -> AgentTaskWorkerRun:
        if isinstance(retry_delay_seconds, bool) or not isinstance(retry_delay_seconds, int) or retry_delay_seconds < 0:
            raise ValueError("retry_delay_seconds must be a non-negative integer")
        leases = self.store.claim(limit=limit, now=now)
        succeeded = completed_other = retried = dead_lettered = 0
        instant = now or datetime.now(timezone.utc)
        for lease in leases:
            try:
                result = await self.execution_service.execute(
                    lease.task, authorizer=self.authorizer, executor=self.executor,
                )
            except AgentExecutionDenied:
                self.store.fail_permanently(
                    lease.task.task_id, lease.claim_token,
                    error_code="AUTHORIZATION_DENIED", now=instant,
                )
                dead_lettered += 1
            except Exception as exc:
                # Persist only a stable category, never exception text or payload.
                code = "EXECUTION_TIMEOUT" if isinstance(exc, TimeoutError) else "EXECUTION_ERROR"
                state = self.store.retry(
                    lease.task.task_id, lease.claim_token,
                    error_code=code, now=instant, delay_seconds=retry_delay_seconds,
                )
                if state == StoredTaskState.DEAD_LETTER:
                    dead_lettered += 1
                else:
                    retried += 1
            else:
                self.store.complete(
                    lease.task.task_id, lease.claim_token, result, now=instant,
                )
                if result.status.value == "succeeded":
                    succeeded += 1
                else:
                    completed_other += 1
        return AgentTaskWorkerRun(
            claimed=len(leases), succeeded=succeeded,
            completed_other=completed_other, retried=retried,
            dead_lettered=dead_lettered,
        )
