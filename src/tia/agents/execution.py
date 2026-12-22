"""Model/provider-neutral execution boundary for queued TIA agent tasks.

The executor receives only the exact capabilities authorized for this task.
Concrete model adapters and tool brokers are deliberately separate plugins.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from group_foundation.models import Scope
from .catalog import AgentRoleSpec, RoleCatalog, TIA_ROLE_CATALOG
from .contracts import AgentTaskEnvelope, AgentTaskResult, validate_result_for_task


class AgentExecutionDenied(PermissionError):
    """Raised when Foundation authorization does not match task capability needs."""


class AgentWorkerIdentityDenied(AgentExecutionDenied):
    """Raised when the claimed worker cannot prove the task-bound identity."""


class AgentExecutionDeferred(AgentExecutionDenied):
    """Raised only when a known pre-effect dependency is not ready for safe execution."""


class AgentExecutionTimeout(TimeoutError):
    """Raised when a task deadline expires before a result is returned."""


@dataclass(frozen=True, slots=True)
class AgentActorProvenance:
    """Typed identity and exact-scope facts returned by Foundation authentication."""

    principal_id: str
    principal_type: str
    employee_id: str
    worker_id: str
    role_id: str
    scope: Scope
    authenticated_at: datetime

    def __post_init__(self) -> None:
        for name in ("principal_id", "principal_type", "employee_id", "worker_id", "role_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        if self.principal_type != "virtual_agent":
            raise ValueError("policy-bound actor provenance requires a virtual_agent principal")
        if self.employee_id != self.worker_id:
            raise ValueError("authenticated employee identity must match the claimed worker")
        if not isinstance(self.scope, Scope) or not all((
            self.scope.group_id, self.scope.company_id, self.scope.business_id,
        )):
            raise ValueError("actor provenance requires the exact Group/Company/Business scope")
        if (
            not isinstance(self.authenticated_at, datetime)
            or self.authenticated_at.tzinfo is None
            or self.authenticated_at.utcoffset() is None
        ):
            raise ValueError("authenticated_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class AgentAuthorizationResult:
    capabilities: frozenset[str]
    actor_provenance: AgentActorProvenance | None

    def __post_init__(self) -> None:
        capabilities = frozenset(self.capabilities)
        if any(not isinstance(item, str) or not item.strip() for item in capabilities):
            raise ValueError("authorization capabilities must be non-empty strings")
        if self.actor_provenance is not None and not isinstance(
            self.actor_provenance, AgentActorProvenance,
        ):
            raise TypeError("actor_provenance must be a typed Foundation snapshot or None")
        object.__setattr__(self, "capabilities", capabilities)


class AgentLeaseValidator(Protocol):
    def is_lease_current(
        self, task_id: str, fencing_generation: int, *, now: datetime | None = None,
    ) -> bool:
        """Check whether the exact task lease generation is still current."""

    def is_attempt_current(
        self, task_id: str, worker_id: str, attempt_id: str,
        fencing_generation: int, *, now: datetime | None = None,
    ) -> bool:
        """Check the exact active task, worker, attempt and generation tuple."""


@dataclass(frozen=True, slots=True)
class AgentExecutionContext:
    task: AgentTaskEnvelope
    role: AgentRoleSpec
    authorized_capabilities: frozenset[str]
    fencing_generation: int | None = None
    lease_validator: AgentLeaseValidator | None = None
    worker_id: str | None = None
    attempt_id: str | None = None
    worker_identity_verified: bool = False
    actor_provenance: AgentActorProvenance | None = None


class AgentCapabilityAuthorizer(Protocol):
    async def authorize(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec,
    ) -> frozenset[str]:
        """Return the exact task-scoped capabilities granted by Foundation."""

    async def authorize_for_worker(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec, worker_id: str,
    ) -> frozenset[str]:
        """Authenticate the exact policy-bound worker before task execution."""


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
        fencing_generation: int | None = None,
        lease_validator: AgentLeaseValidator | None = None,
        worker_id: str | None = None,
        attempt_id: str | None = None,
    ) -> AgentTaskResult:
        if (fencing_generation is None) != (lease_validator is None):
            raise AgentExecutionDenied("Task fencing generation and lease validator must be supplied together")
        if task.execution_policy is not None and fencing_generation is None:
            raise AgentExecutionDenied("Policy-bound tasks require a live monotonic lease fence")
        if fencing_generation is not None and (
            isinstance(fencing_generation, bool) or not isinstance(fencing_generation, int)
            or fencing_generation < 1
        ):
            raise AgentExecutionDenied("Task fencing generation must be a positive integer")
        if task.execution_policy is None:
            if fencing_generation is not None and not callable(
                getattr(lease_validator, "is_lease_current", None),
            ):
                raise AgentExecutionDenied("A live task lease validator is required")
            if fencing_generation is not None and not lease_validator.is_lease_current(
                task.task_id, fencing_generation,
            ):
                raise AgentExecutionDenied("Task lease is stale before Foundation authorization")
        else:
            if (
                not isinstance(worker_id, str) or not worker_id.strip()
                or not isinstance(attempt_id, str) or not attempt_id.strip()
            ):
                raise AgentWorkerIdentityDenied("Policy-bound tasks require an assigned worker and attempt identity")
            if worker_id not in (
                task.execution_policy.primary_worker_id,
                *task.execution_policy.allowed_alternate_worker_ids,
            ):
                raise AgentWorkerIdentityDenied("Worker is outside the immutable task candidate policy")
            if not callable(getattr(lease_validator, "is_attempt_current", None)):
                raise AgentExecutionDenied("Policy-bound execution requires exact worker/attempt lease validation")
            if not lease_validator.is_attempt_current(
                task.task_id, worker_id, attempt_id, fencing_generation,
            ):
                raise AgentExecutionDenied("Task worker/attempt lease is stale before Foundation authorization")
        role = self.catalog.get_role(task.role_id)
        actor_provenance = None
        if task.execution_policy is None:
            if worker_id is not None or attempt_id is not None:
                raise AgentExecutionDenied("Worker-bound execution requires an immutable task policy")
            granted = await authorizer.authorize(task, role)
        else:
            authorize_with_provenance = getattr(authorizer, "authorize_for_worker_with_provenance", None)
            if callable(authorize_with_provenance):
                authorization = await authorize_with_provenance(task, role, worker_id)
                if not isinstance(authorization, AgentAuthorizationResult):
                    raise AgentWorkerIdentityDenied("Foundation authorizer returned no typed worker provenance")
                actor_provenance = authorization.actor_provenance
                if actor_provenance is not None and (
                    actor_provenance.worker_id != worker_id
                    or actor_provenance.employee_id != worker_id
                    or actor_provenance.role_id != role.role_id
                    or actor_provenance.scope != task.scope
                ):
                    raise AgentWorkerIdentityDenied("Foundation actor provenance does not match the exact task worker, role and scope")
                granted = authorization.capabilities
            else:
                authorize_for_worker = getattr(authorizer, "authorize_for_worker", None)
                if not callable(authorize_for_worker):
                    raise AgentWorkerIdentityDenied("Worker-specific Foundation authorization is required for policy-bound tasks")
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
            fencing_generation=fencing_generation,
            lease_validator=lease_validator,
            worker_id=worker_id,
            attempt_id=attempt_id,
            worker_identity_verified=task.execution_policy is not None,
            actor_provenance=actor_provenance,
        )
        if task.execution_policy is None:
            if fencing_generation is not None and not lease_validator.is_lease_current(
                task.task_id, fencing_generation,
            ):
                raise AgentExecutionDenied("Task lease is stale before executor entry")
        elif not lease_validator.is_attempt_current(
            task.task_id, worker_id, attempt_id, fencing_generation,
        ):
            raise AgentExecutionDenied("Task worker/attempt lease is stale before executor entry")
        try:
            result = await asyncio.wait_for(executor.run(context), timeout=remaining)
        except asyncio.TimeoutError as exc:
            raise AgentExecutionTimeout("Agent execution exceeded the task deadline") from exc
        validate_result_for_task(task, result)
        return result
