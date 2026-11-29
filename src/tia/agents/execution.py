"""Model/provider-neutral execution boundary for queued TIA agent tasks.

The executor receives only the exact capabilities authorized for this task.
Concrete model adapters and tool brokers are deliberately separate plugins.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from .catalog import AgentRoleSpec, RoleCatalog, TIA_ROLE_CATALOG
from .contracts import AgentTaskEnvelope, AgentTaskResult, validate_result_for_task


class AgentExecutionDenied(PermissionError):
    """Raised when Foundation authorization does not match task capability needs."""


class AgentExecutionTimeout(TimeoutError):
    """Raised when a task deadline expires before a result is returned."""


@dataclass(frozen=True, slots=True)
class AgentExecutionContext:
    task: AgentTaskEnvelope
    role: AgentRoleSpec
    authorized_capabilities: frozenset[str]
    worker_id: str | None = None
    attempt_id: str | None = None
    fencing_generation: int | None = None


class AgentCapabilityAuthorizer(Protocol):
    async def authorize(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec,
    ) -> frozenset[str]:
        """Return the exact task-scoped capabilities granted by Foundation."""


class AgentExecutor(Protocol):
    async def run(self, context: AgentExecutionContext) -> AgentTaskResult:
        """Run one bounded task using only the supplied capability context."""


class AgentExecutionService:
    """Validate authorization and result contracts around an injected executor.

    This service does not create tasks, persist results, choose models, or expose
    tools. It is intended to be called by a queue worker, never directly by an
    HTTP request handler.
    """

    def __init__(self, *, catalog: RoleCatalog = TIA_ROLE_CATALOG) -> None:
        self.catalog = catalog

    async def execute(
        self,
        task: AgentTaskEnvelope,
        *,
        authorizer: AgentCapabilityAuthorizer,
        executor: AgentExecutor,
        worker_id: str | None = None,
        attempt_id: str | None = None,
        fencing_generation: int | None = None,
    ) -> AgentTaskResult:
        role = self.catalog.get_role(task.role_id)
        if worker_id is None:
            if task.execution_policy is not None:
                raise AgentExecutionDenied("Policy-bound tasks require the exact claimed worker identity")
            granted = await authorizer.authorize(task, role)
        else:
            if task.execution_policy is None:
                raise AgentExecutionDenied("Worker-bound execution requires a task-bound execution policy")
            authorize_for_worker = getattr(authorizer, "authorize_for_worker", None)
            if not callable(authorize_for_worker):
                raise AgentExecutionDenied("Worker-bound task requires a worker-specific Foundation authorizer")
            granted = await authorize_for_worker(task, role, worker_id)
        if not isinstance(granted, (set, frozenset)) or any(
            not isinstance(item, str) or not item for item in granted
        ):
            raise AgentExecutionDenied("Authorizer returned an invalid capability set")
        requested = frozenset(task.requested_capabilities)
        role_capabilities = frozenset(role.capabilities)
        if not granted.issubset(role_capabilities):
            raise AgentExecutionDenied("Foundation grant exceeds the role capability profile")
        if granted != requested:
            raise AgentExecutionDenied("Foundation grant must exactly match task-requested capabilities")

        now = datetime.now(timezone.utc)
        remaining = (task.deadline_at - now).total_seconds()
        if remaining <= 0:
            raise AgentExecutionTimeout("Task deadline has already expired")
        context = AgentExecutionContext(
            task=task,
            role=role,
            authorized_capabilities=granted,
            worker_id=worker_id,
            attempt_id=attempt_id,
            fencing_generation=fencing_generation,
        )
        try:
            result = await asyncio.wait_for(executor.run(context), timeout=remaining)
        except asyncio.TimeoutError as exc:
            raise AgentExecutionTimeout("Agent execution exceeded the task deadline") from exc
        validate_result_for_task(task, result)
        return result
