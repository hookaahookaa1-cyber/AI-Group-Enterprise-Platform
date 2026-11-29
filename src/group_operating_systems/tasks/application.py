"""Governed application service for creating Group execution tasks.

The service composes trusted request context, Foundation scope authorization,
approved department package binding, persistence and audit. It does not execute
the task or assign an agent.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from typing import Callable, Protocol

from group_foundation.models import AssignmentStatus
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder

from .contracts import TaskExecutionEnvelope
from .models import TaskRecord
from .sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from .sqlite_repository import SQLiteTaskRepository


class TaskCreationError(RuntimeError):
    """Raised when a task cannot be created under the declared enterprise policy."""


class TrustedRequestContextVerifier(Protocol):
    def verify(self, context: TrustedRequestContext) -> TrustedRequestContext:
        """Revalidate session, expiry, revocation and principal binding."""
        ...


class ScopedTaskAuthorizer(Protocol):
    def require_scope(self, actor_id: str, permission: str, scope) -> None:
        """Enforce Foundation permission, active assignment and exact scope."""
        ...


class TaskCreationAuditSink(Protocol):
    def record_task_created(
        self,
        *,
        principal_id: str,
        employee_id: str,
        task_id: str,
        scope,
        correlation_id: str,
        task_type: str,
        task_type_version: str,
    ) -> None:
        """Persist a payload-free task creation audit event in the same unit of work."""
        ...


class TaskCreationApplicationService:
    """Create a draft task only after trusted identity and Foundation authorization."""

    def __init__(
        self,
        *,
        context_verifier: TrustedRequestContextVerifier,
        authorizer: ScopedTaskAuthorizer,
        package_binder: TaskEnvelopeCatalogBinder,
        task_repository: SQLiteTaskRepository,
        contract_repository: SQLiteTaskExecutionContractRepository,
        audit_sink: TaskCreationAuditSink,
        transaction_context: Callable[[], AbstractContextManager],
        create_permission_ref: str,
    ) -> None:
        if not isinstance(create_permission_ref, str) or not create_permission_ref.strip():
            raise ValueError("A composition-configured task creation permission is required")
        if not callable(transaction_context):
            raise TypeError("A shared transaction context factory is required")
        if getattr(task_repository, "_connection", None) is not getattr(contract_repository, "_connection", None):
            raise ValueError("Task and execution contract repositories must share one database connection")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.package_binder = package_binder
        self.task_repository = task_repository
        self.contract_repository = contract_repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.create_permission_ref = create_permission_ref.strip()

    def create_task(
        self,
        context: TrustedRequestContext,
        task: TaskRecord,
        envelope: TaskExecutionEnvelope,
        *,
        transactional_action: Callable[[TaskRecord, TaskExecutionEnvelope], None] | None = None,
    ) -> TaskRecord:
        if not isinstance(context, TrustedRequestContext):
            raise TaskCreationError("A verified trusted request context is required")
        if not isinstance(task, TaskRecord) or not isinstance(envelope, TaskExecutionEnvelope):
            raise TypeError("A TaskRecord and TaskExecutionEnvelope are required")
        if transactional_action is not None and not callable(transactional_action):
            raise TypeError("transactional_action must be callable when provided")

        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise TaskCreationError("Trusted request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise TaskCreationError("Context verifier returned an invalid trusted context")

        principal = trusted.principal
        if envelope.requester_ref != principal.principal_id:
            raise TaskCreationError("Task requester does not match the authenticated principal")
        if task.created_by != principal.employee_id:
            raise TaskCreationError("Task creator does not match the authenticated workforce employee")
        if task.task_id != envelope.task_id or task.scope != envelope.scope:
            raise TaskCreationError("Task record and execution envelope identifiers or scope do not match")
        if task.due_at != envelope.due_at:
            raise TaskCreationError("Task record and execution envelope due dates do not match")
        if (
            task.status != AssignmentStatus.DRAFT
            or envelope.status != AssignmentStatus.DRAFT
            or task.version != 1
            or task.history
            or task.assignee_id is not None
            or envelope.assignee_ref is not None
        ):
            raise TaskCreationError("New tasks must be unassigned Draft records at version 1")

        try:
            self.package_binder.bind(envelope)
        except Exception as exc:
            raise TaskCreationError("Task does not match an approved department capability package") from exc

        try:
            self.authorizer.require_scope(
                principal.employee_id,
                self.create_permission_ref,
                envelope.scope,
            )
        except Exception as exc:
            raise TaskCreationError("Foundation denied task creation for this actor or scope") from exc

        # Both repositories must share the same connection and caller-supplied
        # unit of work so audit, task and immutable contract persist atomically.
        with self.transaction_context():
            self.task_repository.create(task)
            self.contract_repository.attach(envelope)
            self.audit_sink.record_task_created(
                principal_id=principal.principal_id,
                employee_id=principal.employee_id,
                task_id=task.task_id,
                scope=task.scope,
                correlation_id=envelope.correlation_id,
                task_type=envelope.task_type,
                task_type_version=envelope.task_type_version,
            )
            if transactional_action is not None:
                # Integration records (e.g. source-binding links) must use this
                # same database unit of work and must not perform external effects.
                transactional_action(task, envelope)
        return task
