"""Foundation-authorized read services for the D01 Operations tool surface.

All reads are exact-scope, permission checked, and audited. This module does
not execute task work or perform any external side effect.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from datetime import datetime
from dataclasses import dataclass
from typing import Callable, Protocol

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
from group_operating_systems.catalog.models import CatalogStatus
from group_operating_systems.tasks.handoffs import (
    HandoffRecord,
    SQLiteHandoffRepository,
)
from group_operating_systems.tasks.models import TaskRecord
from group_operating_systems.tasks.sqlite_execution_contracts import (
    SQLiteTaskExecutionContractRepository,
)
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


class OperationsQueryError(RuntimeError):
    """Raised when an Operations read cannot be safely authorized or completed."""


class OperationsReadAuditSink(Protocol):
    def record_operations_read(
        self,
        *,
        principal_id: str,
        employee_id: str,
        operation: str,
        resource_ref: str,
        scope: Scope,
        correlation_id: str,
        result_count: int,
    ) -> None:
        """Persist a payload-free read audit event in the same unit of work."""
        ...


@dataclass(frozen=True, slots=True)
class OperationsTaskView:
    task: TaskRecord
    execution_contract: object


@dataclass(frozen=True, slots=True)
class OperationsWorkloadReport:
    scope: Scope
    generated_at: str
    total_tasks: int
    tasks_by_status: dict[str, int]
    overdue_tasks: tuple[str, ...]
    open_handoffs: int
    escalated_handoffs: int


class OperationsQueryApplicationService:
    """Authorized read-only query boundary for tasks, handoffs and service metadata."""

    def __init__(
        self,
        *,
        context_verifier,
        authorizer,
        task_repository: SQLiteTaskRepository,
        contract_repository: SQLiteTaskExecutionContractRepository,
        handoff_repository: SQLiteHandoffRepository,
        catalog: DepartmentCapabilityCatalog,
        audit_sink: OperationsReadAuditSink,
        transaction_context: Callable[[], AbstractContextManager],
        permission_refs: dict[str, str],
        clock: Callable[[], str],
    ) -> None:
        if getattr(task_repository, "_connection", None) is not getattr(contract_repository, "_connection", None):
            raise ValueError("Task and contract repositories must share one connection")
        if getattr(task_repository, "_connection", None) is not getattr(handoff_repository, "_connection", None):
            raise ValueError("Task and handoff repositories must share one connection")
        required = {"task.read", "handoff.read", "service.catalog.read", "operations.report.read"}
        if not isinstance(permission_refs, dict) or set(permission_refs) != required:
            raise ValueError("Exact Operations read permission references are required")
        if any(not isinstance(value, str) or not value.strip() for value in permission_refs.values()):
            raise ValueError("Operations read permissions must be non-empty")
        if not callable(transaction_context) or not callable(clock):
            raise TypeError("Transaction context and clock are required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.task_repository = task_repository
        self.contract_repository = contract_repository
        self.handoff_repository = handoff_repository
        self.catalog = catalog
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = dict(permission_refs)
        self.clock = clock

    def _trusted(self, context: TrustedRequestContext) -> TrustedRequestContext:
        if not isinstance(context, TrustedRequestContext):
            raise OperationsQueryError("A trusted request context is required")
        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise OperationsQueryError("Trusted request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise OperationsQueryError("Context verifier returned an invalid trusted context")
        return trusted

    def _authorize(self, trusted: TrustedRequestContext, permission_key: str, scope: Scope) -> None:
        if not isinstance(scope, Scope):
            raise OperationsQueryError("An exact Foundation scope is required")
        try:
            self.authorizer.require_scope(
                trusted.principal.employee_id,
                self.permission_refs[permission_key],
                scope,
            )
        except Exception as exc:
            raise OperationsQueryError("Foundation denied this Operations read or scope") from exc

    def _audit(
        self, trusted: TrustedRequestContext, *, operation: str,
        resource_ref: str, scope: Scope, correlation_id: str, result_count: int,
    ) -> None:
        self.audit_sink.record_operations_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            operation=operation,
            resource_ref=resource_ref,
            scope=scope,
            correlation_id=correlation_id,
            result_count=result_count,
        )

    def read_task(
        self, context: TrustedRequestContext, task_id: str, *, correlation_id: str,
    ) -> OperationsTaskView:
        trusted = self._trusted(context)
        try:
            scope = self.task_repository.get_scope(task_id)
        except Exception as exc:
            raise OperationsQueryError("Task was not found") from exc
        self._authorize(trusted, "task.read", scope)
        with self.transaction_context():
            task = self.task_repository.get(task_id)
            contract = self.contract_repository.get(task_id)
            self._audit(
                trusted, operation="task.read", resource_ref=task_id,
                scope=scope, correlation_id=correlation_id, result_count=1,
            )
        return OperationsTaskView(task=task, execution_contract=contract)

    def list_tasks(
        self, context: TrustedRequestContext, scope: Scope, *,
        correlation_id: str, limit: int = 100,
    ) -> tuple[TaskRecord, ...]:
        trusted = self._trusted(context)
        self._authorize(trusted, "task.read", scope)
        with self.transaction_context():
            records = self.task_repository.list_for_scope(scope, limit=limit)
            self._audit(
                trusted, operation="task.list", resource_ref="scope",
                scope=scope, correlation_id=correlation_id, result_count=len(records),
            )
        return records

    def read_handoff(
        self, context: TrustedRequestContext, handoff_id: str, *, correlation_id: str,
    ) -> HandoffRecord:
        trusted = self._trusted(context)
        try:
            scope = self.handoff_repository.get_scope(handoff_id)
        except Exception as exc:
            raise OperationsQueryError("Handoff was not found") from exc
        self._authorize(trusted, "handoff.read", scope)
        with self.transaction_context():
            record = self.handoff_repository.get(handoff_id)
            self._audit(
                trusted, operation="handoff.read", resource_ref=handoff_id,
                scope=scope, correlation_id=correlation_id, result_count=1,
            )
        return record

    def list_handoffs(
        self, context: TrustedRequestContext, scope: Scope, *,
        correlation_id: str, limit: int = 100,
    ) -> tuple[HandoffRecord, ...]:
        trusted = self._trusted(context)
        self._authorize(trusted, "handoff.read", scope)
        with self.transaction_context():
            records = self.handoff_repository.list_for_scope(scope, limit=limit)
            self._audit(
                trusted, operation="handoff.list", resource_ref="scope",
                scope=scope, correlation_id=correlation_id, result_count=len(records),
            )
        return records

    def read_service_catalog(
        self, context: TrustedRequestContext, scope: Scope, *,
        correlation_id: str, department_id: str | None = None,
    ) -> tuple[tuple[object, ...], tuple[object, ...]]:
        trusted = self._trusted(context)
        self._authorize(trusted, "service.catalog.read", scope)
        services = tuple(
            item for item in self.catalog.services.values()
            if item.status == CatalogStatus.APPROVED
            and (department_id is None or item.department_id == department_id)
        )
        service_ids = {item.service_id for item in services}
        tasks = tuple(
            item for item in self.catalog.tasks.values()
            if item.status == CatalogStatus.APPROVED and item.service_id in service_ids
        )
        with self.transaction_context():
            self._audit(
                trusted, operation="service_catalog.read",
                resource_ref=department_id or "all_approved_departments",
                scope=scope, correlation_id=correlation_id,
                result_count=len(services) + len(tasks),
            )
        return services, tasks

    def workload_report(
        self, context: TrustedRequestContext, scope: Scope, *,
        correlation_id: str,
    ) -> OperationsWorkloadReport:
        trusted = self._trusted(context)
        self._authorize(trusted, "operations.report.read", scope)
        now = self.clock()
        with self.transaction_context():
            tasks = self.task_repository.list_for_scope(scope, limit=500)
            handoffs = self.handoff_repository.list_for_scope(scope, limit=500)
            counts: dict[str, int] = {}
            overdue: list[str] = []
            for task in tasks:
                status = task.status.value
                counts[status] = counts.get(status, 0) + 1
                if task.due_at and status not in {"completed", "cancelled"}:
                    try:
                        due = datetime.fromisoformat(task.due_at.replace("Z", "+00:00"))
                        current = datetime.fromisoformat(now.replace("Z", "+00:00"))
                    except (TypeError, ValueError) as exc:
                        raise OperationsQueryError("Task due date or report clock is invalid") from exc
                    if due.tzinfo is None or current.tzinfo is None:
                        raise OperationsQueryError("Task due dates and report clock must be timezone-aware")
                    if due <= current:
                        overdue.append(task.task_id)
            open_handoffs = sum(item.status.value in {"proposed", "escalated"} for item in handoffs)
            escalated = sum(item.status.value == "escalated" for item in handoffs)
            self._audit(
                trusted, operation="operations.workload_report",
                resource_ref="scope", scope=scope, correlation_id=correlation_id,
                result_count=len(tasks) + len(handoffs),
            )
        return OperationsWorkloadReport(
            scope=scope,
            generated_at=now,
            total_tasks=len(tasks),
            tasks_by_status=counts,
            overdue_tasks=tuple(sorted(overdue)),
            open_handoffs=open_handoffs,
            escalated_handoffs=escalated,
        )
