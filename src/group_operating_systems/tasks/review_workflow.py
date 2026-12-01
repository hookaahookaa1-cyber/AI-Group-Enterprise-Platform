"""Idempotent reviewer decision orchestration across output review and task lifecycle."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Callable

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import AssignmentStatus
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.tasks.outputs import (
    TaskOutputApplicationService,
    TaskOutputConflict,
    TaskOutputRecord,
    TaskOutputStatus,
)
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


_TASK_REVIEW_WORKFLOW_SCHEMA_COMPONENT = "group_operating_systems.task_review_workflows"
_TASK_REVIEW_WORKFLOW_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_task_review_workflows",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_task_review_workflows (
                workflow_id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                task_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=6
               AND SUM(name='workflow_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='idempotency_key' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='task_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_task_review_workflows')
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_list('group_task_review_workflows')
            WHERE "unique"=1 AND origin='u'
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_info('sqlite_autoindex_group_task_review_workflows_2')
            WHERE seqno=0 AND name='idempotency_key'
            """,
            """
            SELECT COUNT(*)=0
            FROM group_task_review_workflows
            WHERE CASE
                WHEN json_valid(record_json)=0 THEN 1
                WHEN json_type(record_json)!='object' THEN 1
                WHEN json_extract(record_json, '$.workflow_id') IS NOT workflow_id THEN 1
                WHEN json_extract(record_json, '$.idempotency_key') IS NOT idempotency_key THEN 1
                WHEN json_extract(record_json, '$.task_id') IS NOT task_id THEN 1
                WHEN json_extract(record_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(record_json, '$.version') IS NOT version THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)


class TaskReviewWorkflowError(RuntimeError):
    pass


class TaskReviewWorkflowConflict(TaskReviewWorkflowError):
    pass


class TaskReviewWorkflowStatus(StrEnum):
    STARTED = "started"
    OUTPUT_REVIEWED = "output_reviewed"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class TaskReviewWorkflowRecord:
    workflow_id: str
    idempotency_key: str
    request_digest: str
    task_id: str
    decision: TaskOutputStatus
    reason: str
    approval_request_id: str | None
    reviewer_employee_id: str
    reviewer_principal_ref: str
    expected_task_version: int
    expected_output_version: int
    status: TaskReviewWorkflowStatus
    version: int = 1
    resulting_output_version: int | None = None
    resulting_task_version: int | None = None
    resulting_task_status: AssignmentStatus | None = None

    def __post_init__(self) -> None:
        for name in (
            "workflow_id", "idempotency_key", "request_digest", "task_id",
            "reviewer_employee_id", "reviewer_principal_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        object.__setattr__(self, "decision", TaskOutputStatus(self.decision))
        if self.decision not in {TaskOutputStatus.ACCEPTED, TaskOutputStatus.REJECTED}:
            raise ValueError("Review workflow decision must be accepted or rejected")
        object.__setattr__(self, "status", TaskReviewWorkflowStatus(self.status))
        if self.resulting_task_status is not None:
            object.__setattr__(self, "resulting_task_status", AssignmentStatus(self.resulting_task_status))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Workflow version must be a positive integer")
        for name in ("expected_task_version", "expected_output_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")


class SQLiteTaskReviewWorkflowRepository:
    """Reference idempotency/recovery ledger for multi-step reviewer decisions."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Preserve caller-owned workflow/UoW transactions; verify only.
            migration_runner.verify(
                _TASK_REVIEW_WORKFLOW_SCHEMA_COMPONENT,
                _TASK_REVIEW_WORKFLOW_SCHEMA_MIGRATIONS,
            )
        else:
            migration_runner.apply(
                _TASK_REVIEW_WORKFLOW_SCHEMA_COMPONENT,
                _TASK_REVIEW_WORKFLOW_SCHEMA_MIGRATIONS,
            )

    @staticmethod
    def _serialize(record: TaskReviewWorkflowRecord) -> str:
        return json.dumps({
            "workflow_id": record.workflow_id,
            "idempotency_key": record.idempotency_key,
            "request_digest": record.request_digest,
            "task_id": record.task_id,
            "decision": record.decision.value,
            "reason": record.reason,
            "approval_request_id": record.approval_request_id,
            "reviewer_employee_id": record.reviewer_employee_id,
            "reviewer_principal_ref": record.reviewer_principal_ref,
            "expected_task_version": record.expected_task_version,
            "expected_output_version": record.expected_output_version,
            "status": record.status.value,
            "version": record.version,
            "resulting_output_version": record.resulting_output_version,
            "resulting_task_version": record.resulting_task_version,
            "resulting_task_status": record.resulting_task_status.value if record.resulting_task_status else None,
        }, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> TaskReviewWorkflowRecord:
        item = json.loads(raw)
        return TaskReviewWorkflowRecord(
            workflow_id=item["workflow_id"],
            idempotency_key=item["idempotency_key"],
            request_digest=item["request_digest"],
            task_id=item["task_id"],
            decision=TaskOutputStatus(item["decision"]),
            reason=item["reason"],
            approval_request_id=item.get("approval_request_id"),
            reviewer_employee_id=item["reviewer_employee_id"],
            reviewer_principal_ref=item["reviewer_principal_ref"],
            expected_task_version=item["expected_task_version"],
            expected_output_version=item["expected_output_version"],
            status=TaskReviewWorkflowStatus(item["status"]),
            version=item["version"],
            resulting_output_version=item.get("resulting_output_version"),
            resulting_task_version=item.get("resulting_task_version"),
            resulting_task_status=AssignmentStatus(item["resulting_task_status"]) if item.get("resulting_task_status") else None,
        )

    def get_by_idempotency_key(self, key: str) -> TaskReviewWorkflowRecord | None:
        row = self.connection.execute(
            "SELECT record_json FROM group_task_review_workflows WHERE idempotency_key = ?",
            (key,),
        ).fetchone()
        return None if row is None else self._deserialize(row[0])

    def create(self, record: TaskReviewWorkflowRecord) -> TaskReviewWorkflowRecord:
        try:
            self.connection.execute(
                """INSERT INTO group_task_review_workflows
                   (workflow_id, idempotency_key, task_id, status, version, record_json)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (record.workflow_id, record.idempotency_key, record.task_id,
                 record.status.value, record.version, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise TaskReviewWorkflowConflict("Review workflow ID or idempotency key already exists") from exc
        return record

    def save(self, record: TaskReviewWorkflowRecord, *, expected_version: int) -> TaskReviewWorkflowRecord:
        if record.version != expected_version + 1:
            raise ValueError("Review workflow version must advance exactly once")
        cursor = self.connection.execute(
            """UPDATE group_task_review_workflows SET status = ?, version = ?, record_json = ?
               WHERE workflow_id = ? AND version = ?""",
            (record.status.value, record.version, self._serialize(record),
             record.workflow_id, expected_version),
        )
        if cursor.rowcount != 1:
            raise TaskReviewWorkflowConflict("Review workflow changed concurrently")
        return record


@dataclass(frozen=True, slots=True)
class TaskReviewWorkflowResult:
    workflow: TaskReviewWorkflowRecord
    output: TaskOutputRecord
    task: object


class TaskOutputReviewWorkflowService:
    """Apply reviewer decision and advance the task, with retry/reconciliation support."""

    def __init__(
        self,
        *,
        output_service: TaskOutputApplicationService,
        lifecycle_service,
        task_repository: SQLiteTaskRepository,
        contract_repository: SQLiteTaskExecutionContractRepository,
        workflow_repository: SQLiteTaskReviewWorkflowRepository,
        transaction_context: Callable,
        workflow_id_factory: Callable[[], str],
        audit_sink,
    ) -> None:
        if any(item is None for item in (
            output_service, lifecycle_service, task_repository, contract_repository,
            workflow_repository, audit_sink,
        )):
            raise ValueError("Output, lifecycle, task, contract, workflow and audit services are mandatory")
        if getattr(task_repository, "_connection", None) is not getattr(contract_repository, "_connection", None):
            raise ValueError("Task and contract repositories must share one connection")
        if not callable(transaction_context) or not callable(workflow_id_factory):
            raise TypeError("Transaction context and workflow ID factory are required")
        self.output_service = output_service
        self.lifecycle_service = lifecycle_service
        self.task_repository = task_repository
        self.contract_repository = contract_repository
        self.workflow_repository = workflow_repository
        self.transaction_context = transaction_context
        self.workflow_id_factory = workflow_id_factory
        self.audit_sink = audit_sink

    @staticmethod
    def _request_digest(
        *, task_id: str, expected_task_version: int, expected_output_version: int,
        decision: TaskOutputStatus, reason: str, approval_request_id: str | None,
        reviewer: TrustedRequestContext,
    ) -> str:
        request = {
            "task_id": task_id,
            "expected_task_version": expected_task_version,
            "expected_output_version": expected_output_version,
            "decision": decision.value,
            "reason": reason,
            "approval_request_id": approval_request_id,
            "reviewer_principal_ref": reviewer.principal.principal_id,
            "reviewer_employee_id": reviewer.principal.employee_id,
        }
        return hashlib.sha256(
            json.dumps(request, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

    def review_and_advance(
        self,
        context: TrustedRequestContext,
        task_id: str,
        *,
        expected_task_version: int,
        expected_output_version: int,
        decision: TaskOutputStatus | str,
        reason: str,
        idempotency_key: str,
        correlation_id: str,
        approval_request_id: str | None = None,
    ) -> TaskReviewWorkflowResult:
        target_decision = TaskOutputStatus(decision)
        if target_decision not in {TaskOutputStatus.ACCEPTED, TaskOutputStatus.REJECTED}:
            raise ValueError("Decision must be accepted or rejected")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise ValueError("A bounded review workflow idempotency key is required")
        if target_decision == TaskOutputStatus.REJECTED and (not isinstance(reason, str) or not reason.strip()):
            raise ValueError("A rejection reason is required")
        trusted = self.output_service._trusted(context)
        if isinstance(expected_task_version, bool) or not isinstance(expected_task_version, int) or expected_task_version < 1:
            raise ValueError("expected_task_version must be a positive integer")
        if isinstance(expected_output_version, bool) or not isinstance(expected_output_version, int) or expected_output_version < 1:
            raise ValueError("expected_output_version must be a positive integer")
        envelope = self.contract_repository.get(task_id)
        if target_decision == TaskOutputStatus.ACCEPTED and envelope.approval_policy_ref and not approval_request_id:
            raise TaskReviewWorkflowError("Owner approval request is required by this task package")
        if (not envelope.approval_policy_ref or target_decision == TaskOutputStatus.REJECTED) and approval_request_id is not None:
            raise TaskReviewWorkflowError("Approval request is not applicable to this review decision")
        request_digest = self._request_digest(
            task_id=task_id,
            expected_task_version=expected_task_version,
            expected_output_version=expected_output_version,
            decision=target_decision,
            reason=reason,
            approval_request_id=approval_request_id,
            reviewer=trusted,
        )

        with self.transaction_context():
            workflow = self.workflow_repository.get_by_idempotency_key(idempotency_key)
            if workflow is None:
                workflow_id = self.workflow_id_factory()
                if not isinstance(workflow_id, str) or not workflow_id.strip():
                    raise TaskReviewWorkflowError("Review workflow ID factory returned an invalid ID")
                workflow = TaskReviewWorkflowRecord(
                    workflow_id=workflow_id,
                    idempotency_key=idempotency_key,
                    request_digest=request_digest,
                    task_id=task_id,
                    decision=target_decision,
                    reason=reason,
                    approval_request_id=approval_request_id,
                    reviewer_employee_id=trusted.principal.employee_id,
                    reviewer_principal_ref=trusted.principal.principal_id,
                    expected_task_version=expected_task_version,
                    expected_output_version=expected_output_version,
                    status=TaskReviewWorkflowStatus.STARTED,
                )
                self.workflow_repository.create(workflow)
            elif workflow.request_digest != request_digest:
                raise TaskReviewWorkflowConflict("Review workflow idempotency key is bound to another decision")

        output = self.output_service.output_repository.get(task_id)
        if workflow.status == TaskReviewWorkflowStatus.STARTED:
            if output.status == TaskOutputStatus.SUBMITTED:
                output = self.output_service.review_output(
                    context,
                    task_id,
                    expected_task_version=expected_task_version,
                    expected_output_version=expected_output_version,
                    decision=target_decision,
                    reason=reason,
                    correlation_id=correlation_id,
                )
            elif (
                output.status == target_decision
                and output.reviewed_by_employee_id == trusted.principal.employee_id
                and output.reviewed_by_principal_ref == trusted.principal.principal_id
                and output.version == expected_output_version + 1
            ):
                # Recovery after the output decision committed but workflow checkpoint did not.
                pass
            else:
                raise TaskReviewWorkflowConflict("Current output state does not match this review decision")
            with self.transaction_context():
                updated_workflow = replace(
                    workflow,
                    status=TaskReviewWorkflowStatus.OUTPUT_REVIEWED,
                    version=workflow.version + 1,
                    resulting_output_version=output.version,
                )
                self.workflow_repository.save(updated_workflow, expected_version=workflow.version)
                workflow = updated_workflow

        task = self.task_repository.get(task_id)
        if target_decision == TaskOutputStatus.REJECTED:
            target_status = AssignmentStatus.IN_PROGRESS
        elif envelope.approval_policy_ref:
            target_status = AssignmentStatus.PENDING_APPROVAL
            if not approval_request_id:
                raise TaskReviewWorkflowError("Owner approval request is required by this task package")
        else:
            target_status = AssignmentStatus.COMPLETED

        if workflow.status == TaskReviewWorkflowStatus.OUTPUT_REVIEWED:
            if task.status == AssignmentStatus.PENDING_REVIEW:
                if task.version != expected_task_version:
                    raise TaskReviewWorkflowConflict("Task version changed before review decision could advance it")
                task = self.lifecycle_service.transition(
                    context,
                    task_id,
                    target=target_status,
                    expected_version=task.version,
                    reason=reason,
                    approval_request_id=approval_request_id,
                )
            elif task.status == target_status:
                # Recovery after lifecycle transition committed but workflow checkpoint did not.
                if task.version != expected_task_version + 1:
                    raise TaskReviewWorkflowConflict("Task advanced beyond the expected review transition")
                if target_status == AssignmentStatus.PENDING_APPROVAL and task.approval_request_id != approval_request_id:
                    raise TaskReviewWorkflowConflict("Existing approval request does not match this review workflow")
            else:
                raise TaskReviewWorkflowConflict("Task is not pending review or already at the expected next state")
            with self.transaction_context():
                completed = replace(
                    workflow,
                    status=TaskReviewWorkflowStatus.COMPLETED,
                    version=workflow.version + 1,
                    resulting_task_version=task.version,
                    resulting_task_status=task.status,
                )
                self.workflow_repository.save(completed, expected_version=workflow.version)
                workflow = completed

        self.audit_sink.record_task_review_workflow(
            workflow_id=workflow.workflow_id,
            idempotency_key=workflow.idempotency_key,
            task_id=task_id,
            reviewer_employee_id=trusted.principal.employee_id,
            correlation_id=correlation_id,
            action="task.review_workflow.completed",
            decision=target_decision.value,
            resulting_task_status=task.status.value,
        )
        return TaskReviewWorkflowResult(workflow=workflow, output=output, task=task)
