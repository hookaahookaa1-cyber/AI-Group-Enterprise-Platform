"""Resolve immutable reconciliation execution provenance into a projection context."""
from __future__ import annotations

from typing import Any

from .catalog import RoleCatalog, TIA_ROLE_CATALOG
from .execution import AgentExecutionContext, AgentExecutionDenied, AgentWorkerIdentityDenied
from .reconciliation import ReconciliationCase, ReconciliationStatus


class TIAReconciliationCaseExecutionContextResolver:
    """Rebuild only the identity context frozen into the durable reconciliation case.

    This resolver does not authorize the projection. The invoker reauthenticates
    the exact role/worker through Foundation and checks its fixed permissions.
    """

    def __init__(self, task_store: Any, *, catalog: RoleCatalog = TIA_ROLE_CATALOG) -> None:
        if task_store is None or not callable(getattr(task_store, "get", None)):
            raise TypeError("a durable TIA task store with get(task_id) is required")
        if catalog is None or not callable(getattr(catalog, "get_role", None)):
            raise TypeError("a TIA role catalog is required")
        self.task_store = task_store
        self.catalog = catalog

    async def resolve(self, case: ReconciliationCase) -> AgentExecutionContext:
        if not isinstance(case, ReconciliationCase) or case.status != ReconciliationStatus.OPEN:
            raise AgentExecutionDenied("Only an OPEN standard reconciliation case can be resolved")
        stored = self.task_store.get(case.task_id)
        if stored is None:
            raise AgentExecutionDenied("Reconciliation task no longer exists")
        task = getattr(stored, "task", None)
        if (
            task is None or task.task_id != case.task_id or task.scope != case.scope
            or task.role_id != case.executor_role_id
        ):
            raise AgentExecutionDenied("Reconciliation case does not match the exact stored task, role and scope")
        policy = task.execution_policy
        if policy is None:
            if case.executor_worker_id is not None or case.executor_attempt_id is not None:
                raise AgentWorkerIdentityDenied("Ungoverned task cannot use worker-bound reconciliation identity")
            worker_id = attempt_id = None
            verified = False
        else:
            worker_id = case.executor_worker_id
            attempt_id = case.executor_attempt_id
            if (
                not isinstance(worker_id, str) or not worker_id.strip()
                or not isinstance(attempt_id, str) or not attempt_id.strip()
                or worker_id not in (policy.primary_worker_id, *policy.allowed_alternate_worker_ids)
                or task.role_id not in policy.allowed_role_ids
            ):
                raise AgentWorkerIdentityDenied(
                    "Policy-bound reconciliation case lacks its exact immutable worker/attempt provenance"
                )
            verified = True
        role = self.catalog.get_role(task.role_id)
        return AgentExecutionContext(
            task=task,
            role=role,
            authorized_capabilities=frozenset(task.requested_capabilities),
            worker_id=worker_id,
            attempt_id=attempt_id,
            worker_identity_verified=verified,
        )
