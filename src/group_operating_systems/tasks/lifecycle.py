"""Pure task lifecycle policy; persistence and authorization stay at the edges."""

from __future__ import annotations

from dataclasses import replace

from group_foundation.models import AssignmentStatus

from .models import TaskRecord, TaskTransitionRecord


class TaskTransitionError(ValueError):
    """Raised when a task state transition violates the lifecycle policy."""


class TaskLifecyclePolicy:
    """Deterministic transition rules using the Foundation AssignmentStatus enum.

    Callers must authenticate the actor and authorize the requested operation
    against the task's exact Group/Company/Business scope before invoking this
    policy. Approval confirmation must come from a separately verified
    Foundation approval record; this pure policy does not authenticate callers.
    """

    _TRANSITIONS = {
        AssignmentStatus.DRAFT: {
            AssignmentStatus.ASSIGNED,
            AssignmentStatus.CANCELLED,
        },
        AssignmentStatus.ASSIGNED: {
            AssignmentStatus.ACCEPTED,
            AssignmentStatus.BLOCKED,
            AssignmentStatus.CANCELLED,
        },
        AssignmentStatus.ACCEPTED: {
            AssignmentStatus.IN_PROGRESS,
            AssignmentStatus.BLOCKED,
            AssignmentStatus.CANCELLED,
        },
        AssignmentStatus.IN_PROGRESS: {
            AssignmentStatus.PENDING_REVIEW,
            AssignmentStatus.BLOCKED,
            AssignmentStatus.CANCELLED,
        },
        AssignmentStatus.PENDING_REVIEW: {
            AssignmentStatus.IN_PROGRESS,
            AssignmentStatus.PENDING_APPROVAL,
            AssignmentStatus.COMPLETED,
            AssignmentStatus.BLOCKED,
        },
        AssignmentStatus.PENDING_APPROVAL: {
            AssignmentStatus.IN_PROGRESS,
            AssignmentStatus.COMPLETED,
            AssignmentStatus.BLOCKED,
        },
        AssignmentStatus.BLOCKED: {
            AssignmentStatus.ASSIGNED,
            AssignmentStatus.IN_PROGRESS,
            AssignmentStatus.CANCELLED,
        },
        AssignmentStatus.COMPLETED: set(),
        AssignmentStatus.CANCELLED: set(),
    }

    @classmethod
    def transition(
        cls,
        task: TaskRecord,
        *,
        target: AssignmentStatus | str,
        actor_id: str,
        occurred_at: str,
        reason: str = "",
        assignee_id: str | None = None,
        approval_request_id: str | None = None,
        approval_confirmed: bool = False,
    ) -> TaskRecord:
        if not isinstance(task, TaskRecord):
            raise TypeError("task must be a TaskRecord")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise TaskTransitionError("A trusted actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise TaskTransitionError("A transition timestamp is required")
        if not isinstance(approval_confirmed, bool):
            raise TaskTransitionError("approval_confirmed must be a verified boolean outcome")
        try:
            target_status = AssignmentStatus(target)
        except (TypeError, ValueError) as exc:
            raise TaskTransitionError("Unknown task status") from exc

        current = AssignmentStatus(task.status)
        if target_status not in cls._TRANSITIONS[current]:
            raise TaskTransitionError(
                f"Invalid task transition: {current.value} -> {target_status.value}"
            )

        if target_status in {AssignmentStatus.BLOCKED, AssignmentStatus.CANCELLED}:
            if not isinstance(reason, str) or not reason.strip():
                raise TaskTransitionError("A reason is required to block or cancel a task")

        next_assignee = task.assignee_id
        if assignee_id is not None:
            if not isinstance(assignee_id, str) or not assignee_id.strip():
                raise TaskTransitionError("assignee_id must be non-empty")
            next_assignee = assignee_id
        if target_status == AssignmentStatus.ASSIGNED and not next_assignee:
            raise TaskTransitionError("An assignee is required before a task can be assigned")

        next_approval_ref = task.approval_request_id
        if target_status == AssignmentStatus.PENDING_APPROVAL:
            if not isinstance(approval_request_id, str) or not approval_request_id.strip():
                raise TaskTransitionError("A governed approval request reference is required")
            next_approval_ref = approval_request_id

        if current == AssignmentStatus.PENDING_APPROVAL and target_status == AssignmentStatus.COMPLETED:
            if not approval_confirmed:
                raise TaskTransitionError(
                    "Completion from Pending Approval requires a separately verified approval"
                )
            if approval_request_id != task.approval_request_id:
                raise TaskTransitionError("Approval reference does not match the pending request")

        transition_record = TaskTransitionRecord(
            task_id=task.task_id,
            from_status=current,
            to_status=target_status,
            actor_id=actor_id,
            occurred_at=occurred_at,
            reason=reason,
            approval_request_id=next_approval_ref,
        )
        return replace(
            task,
            assignee_id=next_assignee,
            status=target_status,
            approval_request_id=next_approval_ref,
            version=task.version + 1,
            updated_at=occurred_at,
            history=task.history + (transition_record,),
        )
