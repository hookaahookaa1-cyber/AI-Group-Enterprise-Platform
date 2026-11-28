"""Governed application service for task lifecycle transitions."""
from __future__ import annotations

from contextlib import AbstractContextManager
from datetime import datetime, timezone
from typing import Callable, Mapping, Protocol

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.catalog.task_binding import (
    BoundDepartmentTaskPackage,
    TaskEnvelopeCatalogBinder,
)

from .application import (
    ScopedTaskAuthorizer,
    TrustedRequestContextVerifier,
)
from .lifecycle import TaskLifecyclePolicy, TaskTransitionError
from .models import TaskRecord
from .sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from .sqlite_repository import (
    SQLiteTaskRepository,
    TaskConcurrencyConflict,
)


class TaskTransitionApplicationError(RuntimeError):
    """Raised when a governed task transition cannot be completed."""


class TaskOutputEvidenceVerifier(Protocol):
    def verify_submitted_output(self, task_id: str, scope: Scope) -> bool:
        """Confirm evidence-backed output exists before task enters review."""
        ...

    def verify_accepted_output(self, task_id: str, scope: Scope) -> bool:
        """Confirm an authorized reviewer accepted the current output before completion."""
        ...


class TaskApprovalVerifier(Protocol):
    def verify_pending_request(
        self, approval_request_id: str, *, task_id: str, scope: Scope,
    ) -> bool:
        """Confirm an existing submitted approval request is bound to this task/scope."""
        ...

    def verify_approved_request(
        self, approval_request_id: str, *, task_id: str, scope: Scope,
    ) -> bool:
        """Revalidate the final approval decision for this exact task/scope."""
        ...


class AssigneeEligibilityVerifier(Protocol):
    def resolve_eligible_assignee(
        self,
        assignee_ref: str,
        *,
        package: BoundDepartmentTaskPackage,
        scope: Scope,
        task_id: str,
    ) -> str:
        """Resolve an active principal and reserve eligible skills/capacity for this task."""
        ...

    def release_capacity(self, task_id: str) -> None:
        """Release an existing reservation when the task is completed or cancelled."""
        ...


class TaskTransitionAuditSink(Protocol):
    def record_task_transition(
        self,
        *,
        principal_id: str,
        employee_id: str,
        task_id: str,
        scope: Scope,
        correlation_id: str,
        from_status: AssignmentStatus,
        to_status: AssignmentStatus,
        task_version: int,
        reason: str,
        approval_request_id: str | None,
    ) -> None:
        """Persist a payload-free lifecycle audit event in the same unit of work."""
        ...


class TaskLifecycleApplicationService:
    """Authorize, verify and persist one lifecycle transition."""

    def __init__(
        self,
        *,
        context_verifier: TrustedRequestContextVerifier,
        authorizer: ScopedTaskAuthorizer,
        package_binder: TaskEnvelopeCatalogBinder,
        task_repository: SQLiteTaskRepository,
        contract_repository: SQLiteTaskExecutionContractRepository,
        approval_verifier: TaskApprovalVerifier,
        assignee_verifier: AssigneeEligibilityVerifier,
        output_evidence_verifier: TaskOutputEvidenceVerifier | None = None,
        audit_sink: TaskTransitionAuditSink,
        transaction_context: Callable[[], AbstractContextManager],
        transition_permission_refs: Mapping[AssignmentStatus | str, str],
        clock: Callable[[], str] | None = None,
    ) -> None:
        if not callable(transaction_context):
            raise TypeError("A shared transaction context factory is required")
        if getattr(task_repository, "_connection", None) is not getattr(contract_repository, "_connection", None):
            raise ValueError("Task and execution contract repositories must share one database connection")
        assignee_connection = getattr(assignee_verifier, "connection", None)
        if assignee_connection is not None and assignee_connection is not getattr(task_repository, "_connection", None):
            raise ValueError("Capacity reservations must share the task transaction connection")
        permissions = {}
        for status, permission in transition_permission_refs.items():
            target = AssignmentStatus(status)
            if not isinstance(permission, str) or not permission.strip():
                raise ValueError("Every supported transition requires a configured permission reference")
            permissions[target] = permission.strip()
        if not permissions:
            raise ValueError("At least one transition permission must be configured")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.package_binder = package_binder
        self.task_repository = task_repository
        self.contract_repository = contract_repository
        self.approval_verifier = approval_verifier
        self.assignee_verifier = assignee_verifier
        self.output_evidence_verifier = output_evidence_verifier
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.transition_permission_refs = permissions
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())

    def transition(
        self,
        context: TrustedRequestContext,
        task_id: str,
        *,
        target: AssignmentStatus | str,
        expected_version: int,
        reason: str = "",
        assignee_ref: str | None = None,
        approval_request_id: str | None = None,
    ) -> TaskRecord:
        if not isinstance(context, TrustedRequestContext):
            raise TaskTransitionApplicationError("A verified trusted request context is required")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id is required")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        try:
            target_status = AssignmentStatus(target)
        except (TypeError, ValueError) as exc:
            raise TaskTransitionError("Unknown task status") from exc

        permission = self.transition_permission_refs.get(target_status)
        if permission is None:
            raise TaskTransitionApplicationError("This lifecycle transition is not configured")

        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise TaskTransitionApplicationError("Trusted request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise TaskTransitionApplicationError("Context verifier returned an invalid trusted context")
        principal = trusted.principal

        # Only the minimum scope metadata is read before authorization.
        scope = self.task_repository.get_scope(task_id)
        try:
            self.authorizer.require_scope(principal.employee_id, permission, scope)
        except Exception as exc:
            raise TaskTransitionApplicationError("Foundation denied this task transition or scope") from exc

        if target_status == AssignmentStatus.ASSIGNED:
            if not isinstance(assignee_ref, str) or not assignee_ref.strip():
                raise TaskTransitionApplicationError("Assignment requires an explicit eligible assignee")
        elif assignee_ref is not None:
            raise TaskTransitionApplicationError("assignee_ref is accepted only for assignment transitions")

        if target_status == AssignmentStatus.PENDING_APPROVAL:
            if not isinstance(approval_request_id, str) or not approval_request_id.strip():
                raise TaskTransitionApplicationError("A governed approval request reference is required")
        elif approval_request_id is not None:
            raise TaskTransitionApplicationError("approval_request_id is accepted only when requesting approval")

        with self.transaction_context():
            task = self.task_repository.get(task_id)
            if task.scope != scope:
                raise TaskTransitionApplicationError("Task scope changed during authorization")
            if task.version != expected_version:
                raise TaskConcurrencyConflict(task_id)
            envelope = self.contract_repository.get(task_id)
            if envelope.scope != task.scope:
                raise TaskTransitionApplicationError("Task execution contract scope mismatch")
            package = self.package_binder.bind(envelope)

            if target_status == AssignmentStatus.PENDING_REVIEW:
                if (
                    self.output_evidence_verifier is None
                    or self.output_evidence_verifier.verify_submitted_output(task.task_id, task.scope) is not True
                ):
                    raise TaskTransitionApplicationError(
                        "Evidence-backed task output must be submitted before review"
                    )
            if target_status == AssignmentStatus.COMPLETED:
                if (
                    self.output_evidence_verifier is None
                    or self.output_evidence_verifier.verify_accepted_output(task.task_id, task.scope) is not True
                ):
                    raise TaskTransitionApplicationError(
                        "Task output must be explicitly accepted with verified evidence before completion"
                    )

            resolved_assignee_id = None
            if target_status == AssignmentStatus.ASSIGNED:
                if task.assignee_id is not None:
                    self.assignee_verifier.release_capacity(task.task_id)
                resolved_assignee_id = self.assignee_verifier.resolve_eligible_assignee(
                    assignee_ref.strip(),
                    package=package,
                    scope=task.scope,
                    task_id=task.task_id,
                )
                if not isinstance(resolved_assignee_id, str) or not resolved_assignee_id.strip():
                    raise TaskTransitionApplicationError("Assignee eligibility resolver returned no employee")

            approval_confirmed = False
            effective_approval_ref = approval_request_id
            if target_status == AssignmentStatus.PENDING_APPROVAL:
                valid_request = self.approval_verifier.verify_pending_request(
                    approval_request_id.strip(),
                    task_id=task.task_id,
                    scope=task.scope,
                )
                if valid_request is not True:
                    raise TaskTransitionApplicationError("Approval request is missing, inactive or mismatched")
            elif (
                task.status == AssignmentStatus.PENDING_APPROVAL
                and target_status == AssignmentStatus.COMPLETED
            ):
                effective_approval_ref = task.approval_request_id
                if not effective_approval_ref:
                    raise TaskTransitionApplicationError("Pending task has no approval request reference")
                approval_confirmed = self.approval_verifier.verify_approved_request(
                    effective_approval_ref,
                    task_id=task.task_id,
                    scope=task.scope,
                ) is True
                if not approval_confirmed:
                    raise TaskTransitionApplicationError("Final Owner approval is missing or mismatched")

            try:
                updated = TaskLifecyclePolicy.transition(
                    task,
                    target=target_status,
                    actor_id=principal.employee_id,
                    occurred_at=self.clock(),
                    reason=reason,
                    assignee_id=resolved_assignee_id,
                    approval_request_id=effective_approval_ref,
                    approval_confirmed=approval_confirmed,
                )
            except TaskTransitionError:
                raise

            if target_status in {AssignmentStatus.COMPLETED, AssignmentStatus.CANCELLED}:
                self.assignee_verifier.release_capacity(task.task_id)
            self.task_repository.save(updated, expected_version=task.version)
            self.audit_sink.record_task_transition(
                principal_id=principal.principal_id,
                employee_id=principal.employee_id,
                task_id=task.task_id,
                scope=task.scope,
                correlation_id=envelope.correlation_id,
                from_status=task.status,
                to_status=updated.status,
                task_version=updated.version,
                reason=reason,
                approval_request_id=updated.approval_request_id,
            )
        return updated
