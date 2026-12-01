"""Immutable task output records and evidence-gated submission/review services."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Callable, Mapping, Protocol

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.catalog.task_binding import TaskEnvelopeCatalogBinder
from group_operating_systems.tasks.application import ScopedTaskAuthorizer, TrustedRequestContextVerifier
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


class TaskOutputStatus(StrEnum):
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


_TASK_OUTPUT_SCHEMA_COMPONENT = "group_operating_systems.task_outputs"
_TASK_OUTPUT_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_task_outputs",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_task_outputs (
                task_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                version INTEGER NOT NULL,
                status TEXT NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                record_json TEXT NOT NULL
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=8
               AND SUM(name='task_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='idempotency_key' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_task_outputs')
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_list('group_task_outputs')
            WHERE "unique"=1 AND origin='u'
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_info('sqlite_autoindex_group_task_outputs_2')
            WHERE seqno=0 AND name='idempotency_key'
            """,
            """
            SELECT COUNT(*)=0
            FROM group_task_outputs
            WHERE CASE
                WHEN json_valid(record_json)=0 THEN 1
                WHEN json_type(record_json)!='object' THEN 1
                WHEN json_type(record_json, '$.scope')!='object' THEN 1
                WHEN json_extract(record_json, '$.task_id') IS NOT task_id THEN 1
                WHEN json_extract(record_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(record_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(record_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(record_json, '$.version') IS NOT version THEN 1
                WHEN json_extract(record_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(record_json, '$.idempotency_key') IS NOT idempotency_key THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)


class TaskOutputError(RuntimeError):
    """Raised when task output cannot be safely submitted or reviewed."""


class TaskOutputNotFound(TaskOutputError):
    pass


class TaskOutputConflict(TaskOutputError):
    pass


def _canonical_payload(payload: Mapping[str, object]) -> tuple[str, str]:
    if not isinstance(payload, Mapping):
        raise ValueError("Task output must be a JSON object")
    serialized = json.dumps(dict(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    if len(serialized.encode("utf-8")) > 1_000_000:
        raise ValueError("Task output exceeds the 1 MB reference limit")
    return serialized, hashlib.sha256(serialized.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class TaskOutputRecord:
    task_id: str
    scope: Scope
    output_contract_ref: str
    payload: Mapping[str, object]
    content_digest: str
    evidence_refs: tuple[str, ...]
    idempotency_key: str
    submitted_by_principal_ref: str
    submitted_by_employee_id: str
    submitted_at: str
    updated_at: str
    version: int = 1
    status: TaskOutputStatus = TaskOutputStatus.SUBMITTED
    reviewed_by_principal_ref: str | None = None
    reviewed_by_employee_id: str | None = None
    reviewed_at: str | None = None
    review_reason: str = ""

    def __post_init__(self) -> None:
        for name in (
            "task_id", "output_contract_ref", "content_digest", "idempotency_key",
            "submitted_by_principal_ref", "submitted_by_employee_id", "submitted_at", "updated_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
            object.__setattr__(self, name, value.strip())
        if not isinstance(self.scope, Scope):
            raise ValueError("A Foundation scope is required")
        serialized, digest = _canonical_payload(self.payload)
        if digest != self.content_digest:
            raise ValueError("Task output content digest does not match its payload")
        object.__setattr__(self, "payload", MappingProxyType(json.loads(serialized)))
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("At least one evidence reference is required")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_refs):
            raise ValueError("Evidence references must be non-empty strings")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("Evidence references must be unique")
        object.__setattr__(self, "status", TaskOutputStatus(self.status))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Output version must be a positive integer")
        try:
            submitted = datetime.fromisoformat(self.submitted_at.replace("Z", "+00:00"))
            updated = datetime.fromisoformat(self.updated_at.replace("Z", "+00:00"))
            if submitted.tzinfo is None or updated.tzinfo is None:
                raise ValueError("Output timestamps must be timezone-aware")
            if self.reviewed_at:
                reviewed = datetime.fromisoformat(self.reviewed_at.replace("Z", "+00:00"))
                if reviewed.tzinfo is None:
                    raise ValueError("Review timestamp must be timezone-aware")
        except (TypeError, ValueError) as exc:
            raise ValueError("Output timestamps are invalid") from exc
        if self.status == TaskOutputStatus.SUBMITTED and any((
            self.reviewed_by_principal_ref, self.reviewed_by_employee_id, self.reviewed_at,
        )):
            raise ValueError("Submitted output cannot contain review identity")
        if self.status in {TaskOutputStatus.ACCEPTED, TaskOutputStatus.REJECTED}:
            if not all((self.reviewed_by_principal_ref, self.reviewed_by_employee_id, self.reviewed_at)):
                raise ValueError("Reviewed output requires reviewer identity and timestamp")
        if self.status == TaskOutputStatus.REJECTED and not self.review_reason.strip():
            raise ValueError("Rejected output requires a review reason")


class SQLiteTaskOutputRepository:
    """Caller-transaction-bound SQLite reference store for one current output per task."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Never perform schema writes inside a caller-owned unit of work.
            migration_runner.verify(_TASK_OUTPUT_SCHEMA_COMPONENT, _TASK_OUTPUT_SCHEMA_MIGRATIONS)
        else:
            migration_runner.apply(_TASK_OUTPUT_SCHEMA_COMPONENT, _TASK_OUTPUT_SCHEMA_MIGRATIONS)

    @staticmethod
    def _serialize(record: TaskOutputRecord) -> str:
        return json.dumps({
            "task_id": record.task_id,
            "scope": {
                "group_id": record.scope.group_id,
                "company_id": record.scope.company_id,
                "business_id": record.scope.business_id,
            },
            "output_contract_ref": record.output_contract_ref,
            "payload": dict(record.payload),
            "content_digest": record.content_digest,
            "evidence_refs": list(record.evidence_refs),
            "idempotency_key": record.idempotency_key,
            "submitted_by_principal_ref": record.submitted_by_principal_ref,
            "submitted_by_employee_id": record.submitted_by_employee_id,
            "submitted_at": record.submitted_at,
            "updated_at": record.updated_at,
            "version": record.version,
            "status": record.status.value,
            "reviewed_by_principal_ref": record.reviewed_by_principal_ref,
            "reviewed_by_employee_id": record.reviewed_by_employee_id,
            "reviewed_at": record.reviewed_at,
            "review_reason": record.review_reason,
        }, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _deserialize(raw: str) -> TaskOutputRecord:
        item = json.loads(raw)
        scope = item["scope"]
        return TaskOutputRecord(
            task_id=item["task_id"],
            scope=Scope(scope["group_id"], company_id=scope.get("company_id"), business_id=scope.get("business_id")),
            output_contract_ref=item["output_contract_ref"],
            payload=item["payload"],
            content_digest=item["content_digest"],
            evidence_refs=tuple(item["evidence_refs"]),
            idempotency_key=item["idempotency_key"],
            submitted_by_principal_ref=item["submitted_by_principal_ref"],
            submitted_by_employee_id=item["submitted_by_employee_id"],
            submitted_at=item["submitted_at"],
            updated_at=item["updated_at"],
            version=item["version"],
            status=TaskOutputStatus(item["status"]),
            reviewed_by_principal_ref=item.get("reviewed_by_principal_ref"),
            reviewed_by_employee_id=item.get("reviewed_by_employee_id"),
            reviewed_at=item.get("reviewed_at"),
            review_reason=item.get("review_reason", ""),
        )

    def get(self, task_id: str) -> TaskOutputRecord:
        row = self.connection.execute(
            "SELECT record_json FROM group_task_outputs WHERE task_id = ?", (task_id,),
        ).fetchone()
        if row is None:
            raise TaskOutputNotFound(task_id)
        return self._deserialize(row[0])

    def create(self, record: TaskOutputRecord) -> TaskOutputRecord:
        if not isinstance(record, TaskOutputRecord) or record.version != 1:
            raise ValueError("A new task output must start at version 1")
        try:
            self.connection.execute(
                """INSERT INTO group_task_outputs
                   (task_id, group_id, company_id, business_id, version, status, idempotency_key, record_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (record.task_id, record.scope.group_id, record.scope.company_id,
                 record.scope.business_id, record.version, record.status.value,
                 record.idempotency_key, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise TaskOutputConflict("Task output or idempotency key already exists") from exc
        return record

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[TaskOutputRecord, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        rows = self.connection.execute(
            """SELECT record_json FROM group_task_outputs
               WHERE group_id = ? AND company_id IS ? AND business_id = ?
                 AND status = 'submitted'
               ORDER BY task_id LIMIT ?""",
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)

    def save(self, record: TaskOutputRecord, *, expected_version: int) -> TaskOutputRecord:
        if not isinstance(record, TaskOutputRecord) or record.version != expected_version + 1:
            raise ValueError("Updated task output version must be exactly expected_version + 1")
        current = self.get(record.task_id)
        if current.scope != record.scope or current.submitted_by_employee_id != record.submitted_by_employee_id:
            raise TaskOutputConflict("Task output scope and submitter are immutable")
        try:
            cursor = self.connection.execute(
                """UPDATE group_task_outputs SET version = ?, status = ?, idempotency_key = ?, record_json = ?
                   WHERE task_id = ? AND version = ?""",
                (record.version, record.status.value, record.idempotency_key,
                 self._serialize(record), record.task_id, expected_version),
            )
        except sqlite3.IntegrityError as exc:
            raise TaskOutputConflict("Task output idempotency key is already in use") from exc
        if cursor.rowcount != 1:
            raise TaskOutputConflict("Task output version changed concurrently")
        return record


class TaskOutputEvidenceVerifier(Protocol):
    def verify_submitted_output(self, task_id: str, scope: Scope) -> bool:
        """Confirm a submitted, evidence-backed output exists for review."""
        ...

    def verify_accepted_output(self, task_id: str, scope: Scope) -> bool:
        """Confirm the current output was explicitly accepted by an authorized reviewer."""
        ...


class TaskOutputEvidenceRepositoryVerifier:
    def __init__(self, repository: SQLiteTaskOutputRepository) -> None:
        self.repository = repository

    def verify_submitted_output(self, task_id: str, scope: Scope) -> bool:
        try:
            record = self.repository.get(task_id)
        except TaskOutputNotFound:
            return False
        return record.scope == scope and record.status in {TaskOutputStatus.SUBMITTED, TaskOutputStatus.ACCEPTED}

    def verify_accepted_output(self, task_id: str, scope: Scope) -> bool:
        try:
            record = self.repository.get(task_id)
        except TaskOutputNotFound:
            return False
        return record.scope == scope and record.status == TaskOutputStatus.ACCEPTED


class TaskOutputContractValidator(Protocol):
    def validate(self, contract_ref: str, payload: Mapping[str, object]) -> None:
        ...


class TaskOutputEvidenceSource(Protocol):
    def verify_evidence_refs(
        self, evidence_refs: tuple[str, ...], *, task_id: str, scope: Scope,
    ) -> bool:
        """Confirm evidence is integrity-verified and bound to this exact task/scope."""
        ...


class TaskOutputAuditSink(Protocol):
    def record_task_output_event(self, **event) -> None:
        """Persist a payload-free task output/review audit event."""
        ...


class TaskOutputApplicationService:
    """Authorize, validate, persist and review evidence-backed task outputs."""

    def __init__(
        self,
        *,
        context_verifier: TrustedRequestContextVerifier,
        authorizer: ScopedTaskAuthorizer,
        package_binder: TaskEnvelopeCatalogBinder,
        task_repository: SQLiteTaskRepository,
        contract_repository: SQLiteTaskExecutionContractRepository,
        output_repository: SQLiteTaskOutputRepository,
        contract_validator: TaskOutputContractValidator,
        evidence_source: TaskOutputEvidenceSource,
        audit_sink: TaskOutputAuditSink,
        transaction_context: Callable,
        submit_permission_ref: str,
        review_permission_ref: str,
        clock: Callable[[], str],
    ) -> None:
        connections = (
            getattr(task_repository, "_connection", None),
            getattr(contract_repository, "_connection", None),
            getattr(output_repository, "connection", None),
        )
        if connections[0] is None or any(item is not connections[0] for item in connections[1:]):
            raise ValueError("Task, contract and output repositories must share one connection")
        if not callable(transaction_context) or not callable(clock):
            raise TypeError("Transaction context and clock are required")
        if any(item is None for item in (context_verifier, authorizer, package_binder,
                                         contract_validator, evidence_source, audit_sink)):
            raise ValueError("Identity, authorization, package, contract, evidence and audit ports are mandatory")
        if not submit_permission_ref or not review_permission_ref:
            raise ValueError("Output submit and review permission references are required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.package_binder = package_binder
        self.task_repository = task_repository
        self.contract_repository = contract_repository
        self.output_repository = output_repository
        self.contract_validator = contract_validator
        self.evidence_source = evidence_source
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.submit_permission_ref = submit_permission_ref
        self.review_permission_ref = review_permission_ref
        self.clock = clock

    def _trusted(self, context: TrustedRequestContext) -> TrustedRequestContext:
        if not isinstance(context, TrustedRequestContext):
            raise TaskOutputError("A trusted request context is required")
        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise TaskOutputError("Trusted request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise TaskOutputError("Context verifier returned an invalid trusted context")
        return trusted

    def _authorize(self, trusted: TrustedRequestContext, permission: str, scope: Scope) -> None:
        try:
            self.authorizer.require_scope(trusted.principal.employee_id, permission, scope)
        except Exception as exc:
            raise TaskOutputError("Foundation denied task output access or scope") from exc

    def submit_output(
        self,
        context: TrustedRequestContext,
        task_id: str,
        *,
        expected_task_version: int,
        payload: Mapping[str, object],
        evidence_refs: tuple[str, ...],
        idempotency_key: str,
        correlation_id: str,
    ) -> TaskOutputRecord:
        trusted = self._trusted(context)
        scope = self.task_repository.get_scope(task_id)
        self._authorize(trusted, self.submit_permission_ref, scope)
        if not isinstance(expected_task_version, int) or isinstance(expected_task_version, bool) or expected_task_version < 1:
            raise ValueError("expected_task_version must be a positive integer")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        serialized, digest = _canonical_payload(payload)
        if not isinstance(evidence_refs, tuple) or not evidence_refs:
            raise TaskOutputError("Task output requires at least one evidence reference")
        with self.transaction_context():
            task = self.task_repository.get(task_id)
            if task.scope != scope or task.version != expected_task_version:
                raise TaskOutputConflict("Task scope or version changed before output submission")
            if task.status != AssignmentStatus.IN_PROGRESS:
                raise TaskOutputError("Only an in-progress task can submit output")
            if task.assignee_id != trusted.principal.employee_id:
                raise TaskOutputError("Only the assigned workforce member can submit task output")
            envelope = self.contract_repository.get(task_id)
            self.package_binder.bind(envelope)
            self.contract_validator.validate(envelope.output_contract_ref, json.loads(serialized))
            if self.evidence_source.verify_evidence_refs(
                evidence_refs, task_id=task_id, scope=scope,
            ) is not True:
                raise TaskOutputError("Task output evidence is missing, unverified or out of scope")
            try:
                existing = self.output_repository.get(task_id)
            except TaskOutputNotFound:
                existing = None
            now = self.clock()
            if existing is not None:
                if existing.idempotency_key == idempotency_key:
                    if existing.content_digest != digest or existing.evidence_refs != evidence_refs:
                        raise TaskOutputConflict("Output idempotency key was reused with different content")
                    self.audit_sink.record_task_output_event(
                        principal_id=trusted.principal.principal_id,
                        employee_id=trusted.principal.employee_id,
                        task_id=task_id, scope=scope, correlation_id=correlation_id,
                        output_version=existing.version, action="output.submit.replay",
                        content_digest=digest, evidence_count=len(evidence_refs),
                    )
                    return existing
                if existing.status != TaskOutputStatus.REJECTED:
                    raise TaskOutputConflict("A new output version is allowed only after the prior output is rejected")
                record = TaskOutputRecord(
                    task_id=task_id, scope=scope, output_contract_ref=envelope.output_contract_ref,
                    payload=json.loads(serialized), content_digest=digest, evidence_refs=evidence_refs,
                    idempotency_key=idempotency_key,
                    submitted_by_principal_ref=trusted.principal.principal_id,
                    submitted_by_employee_id=trusted.principal.employee_id,
                    submitted_at=now, updated_at=now, version=existing.version + 1,
                )
                self.output_repository.save(record, expected_version=existing.version)
            else:
                record = TaskOutputRecord(
                    task_id=task_id, scope=scope, output_contract_ref=envelope.output_contract_ref,
                    payload=json.loads(serialized), content_digest=digest, evidence_refs=evidence_refs,
                    idempotency_key=idempotency_key,
                    submitted_by_principal_ref=trusted.principal.principal_id,
                    submitted_by_employee_id=trusted.principal.employee_id,
                    submitted_at=now, updated_at=now,
                )
                self.output_repository.create(record)
            self.audit_sink.record_task_output_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                task_id=task_id, scope=scope, correlation_id=correlation_id,
                output_version=record.version, action="output.submit",
                content_digest=digest, evidence_count=len(evidence_refs),
            )
            return record

    def list_pending_reviews(
        self,
        context: TrustedRequestContext,
        scope: Scope,
        *,
        correlation_id: str,
        limit: int = 100,
    ) -> tuple[TaskOutputRecord, ...]:
        """Return only submitted outputs whose tasks are awaiting this reviewer's decision."""
        trusted = self._trusted(context)
        self._authorize(trusted, self.review_permission_ref, scope)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        with self.transaction_context():
            candidates = self.output_repository.list_for_scope(scope, limit=limit)
            pending = []
            for record in candidates:
                task = self.task_repository.get(record.task_id)
                if task.scope != scope or task.status != AssignmentStatus.PENDING_REVIEW:
                    continue
                envelope = self.contract_repository.get(record.task_id)
                if envelope.reviewer_ref and envelope.reviewer_ref not in {
                    trusted.principal.employee_id, trusted.principal.principal_id,
                }:
                    continue
                pending.append(record)
            self.audit_sink.record_task_output_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                task_id="review-queue",
                scope=scope,
                correlation_id=correlation_id,
                output_version=0,
                action="output.review_queue.read",
                content_digest="",
                evidence_count=sum(len(item.evidence_refs) for item in pending),
            )
            return tuple(pending)

    def review_output(
        self,
        context: TrustedRequestContext,
        task_id: str,
        *,
        expected_task_version: int,
        expected_output_version: int,
        decision: TaskOutputStatus | str,
        reason: str,
        correlation_id: str,
    ) -> TaskOutputRecord:
        trusted = self._trusted(context)
        scope = self.task_repository.get_scope(task_id)
        self._authorize(trusted, self.review_permission_ref, scope)
        target = TaskOutputStatus(decision)
        if target not in {TaskOutputStatus.ACCEPTED, TaskOutputStatus.REJECTED}:
            raise ValueError("Output review decision must be accepted or rejected")
        if target == TaskOutputStatus.REJECTED and (
            not isinstance(reason, str) or not reason.strip()
        ):
            raise TaskOutputError("A rejection reason is required")
        with self.transaction_context():
            task = self.task_repository.get(task_id)
            if task.scope != scope or task.version != expected_task_version:
                raise TaskOutputConflict("Task scope or version changed before output review")
            if task.status != AssignmentStatus.PENDING_REVIEW:
                raise TaskOutputError("Task must be pending review before output can be reviewed")
            record = self.output_repository.get(task_id)
            if record.scope != scope:
                raise TaskOutputError("Task output scope does not match the authorized task scope")
            if isinstance(expected_output_version, bool) or not isinstance(expected_output_version, int) or expected_output_version < 1:
                raise ValueError("expected_output_version must be a positive integer")
            if isinstance(expected_task_version, bool) or not isinstance(expected_task_version, int) or expected_task_version < 1:
                raise ValueError("expected_task_version must be a positive integer")
            if record.version != expected_output_version or record.status != TaskOutputStatus.SUBMITTED:
                raise TaskOutputConflict("Submitted output version is stale or already reviewed")
            if record.submitted_by_employee_id == trusted.principal.employee_id:
                raise TaskOutputError("Task output cannot be reviewed by its submitter")
            envelope = self.contract_repository.get(task_id)
            if envelope.reviewer_ref and envelope.reviewer_ref not in {
                trusted.principal.employee_id, trusted.principal.principal_id,
            }:
                raise TaskOutputError("Reviewer does not match the approved task reviewer")
            if target == TaskOutputStatus.ACCEPTED and self.evidence_source.verify_evidence_refs(
                record.evidence_refs, task_id=task_id, scope=scope,
            ) is not True:
                raise TaskOutputError("Task output evidence is no longer verified")
            now = self.clock()
            updated = replace(
                record,
                version=record.version + 1,
                status=target,
                updated_at=now,
                reviewed_by_principal_ref=trusted.principal.principal_id,
                reviewed_by_employee_id=trusted.principal.employee_id,
                reviewed_at=now,
                review_reason=reason.strip() if isinstance(reason, str) else "",
            )
            self.output_repository.save(updated, expected_version=record.version)
            self.audit_sink.record_task_output_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                task_id=task_id, scope=scope, correlation_id=correlation_id,
                output_version=updated.version, action=f"output.review.{target.value}",
                content_digest=record.content_digest, evidence_count=len(record.evidence_refs),
            )
            return updated
