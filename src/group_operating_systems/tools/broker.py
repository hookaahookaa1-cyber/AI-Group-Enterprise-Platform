"""Provider-neutral, per-call governed tool broker for Group departments."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Protocol

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.catalog.task_binding import (
    BoundDepartmentTaskPackage,
    TaskEnvelopeCatalogBinder,
)
from group_operating_systems.catalog.models import ToolEffect, ToolManifestDefinition
from group_operating_systems.tasks.contracts import TaskExecutionEnvelope
from group_operating_systems.tasks.models import TaskRecord


class GroupToolBrokerError(RuntimeError):
    """Base class for invalid or failed governed tool calls."""


class GroupToolAccessDenied(GroupToolBrokerError, PermissionError):
    """Raised when task, scope, identity, permission or approval is insufficient."""


class GroupToolIdempotencyConflict(GroupToolBrokerError):
    """Raised when an idempotency key is reused with a different request."""


class GroupToolReconciliationRequired(GroupToolBrokerError):
    """Raised when a prior write may have completed and must not be replayed."""


@dataclass(frozen=True, slots=True)
class GroupToolCallResult:
    tool_id: str
    tool_version: str
    output_contract_ref: str
    payload: Mapping[str, object]
    evidence_refs: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("tool_id", "tool_version", "output_contract_ref"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        copied = dict(self.payload)
        json.dumps(copied, allow_nan=False)
        for name in ("evidence_refs", "warnings"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} must contain non-empty strings")
        object.__setattr__(self, "payload", MappingProxyType(copied))


@dataclass(frozen=True, slots=True)
class GroupToolExecutionContext:
    trusted_context: TrustedRequestContext
    task: TaskRecord
    envelope: TaskExecutionEnvelope

    def __post_init__(self) -> None:
        if not isinstance(self.trusted_context, TrustedRequestContext):
            raise TypeError("A trusted request context is required")
        if not isinstance(self.task, TaskRecord) or not isinstance(self.envelope, TaskExecutionEnvelope):
            raise TypeError("A task record and execution envelope are required")
        if self.task.task_id != self.envelope.task_id or self.task.scope != self.envelope.scope:
            raise ValueError("Task record and execution envelope identity/scope must match")


class GroupToolContextVerifier(Protocol):
    def verify(self, context: TrustedRequestContext) -> TrustedRequestContext:
        """Revalidate session, expiry, revocation and principal binding."""
        ...


class GroupToolAuthorizer(Protocol):
    def require_scope(self, actor_id: str, permission: str, scope: Scope) -> None:
        """Enforce current Foundation authority and exact scope."""
        ...


class GroupToolAdapter(Protocol):
    async def invoke(
        self,
        payload: Mapping[str, object],
        *,
        scope: Scope,
        correlation_id: str,
        idempotency_key: str,
        execution_context: GroupToolExecutionContext,
    ) -> GroupToolCallResult:
        """Execute one exact-version internal tool adapter with verified task context."""
        ...


class GroupToolContractValidator(Protocol):
    def validate(self, contract_ref: str, payload: Mapping[str, object]) -> None:
        """Validate payload against the registered contract; raise on mismatch."""
        ...


class GroupToolApprovalVerifier(Protocol):
    async def verify(
        self,
        approval_ref: str,
        *,
        task_id: str,
        action: str,
        scope: Scope,
        payload_digest: str,
    ) -> bool:
        """Verify a live approval bound to this exact task, action, scope and payload."""
        ...


class GroupToolAuditSink(Protocol):
    async def record_witnessed_attempt(
        self,
        *,
        trusted_context: TrustedRequestContext,
        principal_id: str,
        employee_id: str,
        task_id: str,
        correlation_id: str,
        scope: Scope,
        tool_ref: str,
        idempotency_key: str,
        payload_digest: str,
        outcome: str,
        approval_ref: str | None,
    ) -> None:
        """Append through the mandatory Foundation-authorized append-witness lifecycle."""
        ...


class GroupToolInvocationLedger(Protocol):
    def claim(
        self, *, task_id: str, scope: Scope, tool_ref: str,
        idempotency_key: str, payload_digest: str,
    ) -> GroupToolCallResult | None:
        """Claim a call; return cached result or fail closed for an existing attempt."""
        ...

    def complete(
        self, *, task_id: str, tool_ref: str, idempotency_key: str,
        result: GroupToolCallResult,
    ) -> None:
        """Persist the completed result for idempotent replay."""
        ...

    def mark_unknown(self, *, task_id: str, tool_ref: str, idempotency_key: str) -> None:
        """Mark a write attempt outcome unknown; do not permit blind replay."""
        ...

    def release_unstarted(self, *, task_id: str, tool_ref: str, idempotency_key: str) -> None:
        """Release a claim when the adapter has not yet been invoked."""
        ...


class SQLiteGroupToolInvocationLedger:
    """Local/reference idempotency ledger. The caller owns its connection lifecycle."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_tool_invocations (
                task_id TEXT NOT NULL,
                tool_ref TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                payload_digest TEXT NOT NULL,
                status TEXT NOT NULL,
                result_json TEXT NULL,
                PRIMARY KEY (task_id, tool_ref, idempotency_key)
            )
            """
        )

    @staticmethod
    def _serialize(result: GroupToolCallResult) -> str:
        return json.dumps({
            "tool_id": result.tool_id,
            "tool_version": result.tool_version,
            "output_contract_ref": result.output_contract_ref,
            "payload": dict(result.payload),
            "evidence_refs": list(result.evidence_refs),
            "warnings": list(result.warnings),
        }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> GroupToolCallResult:
        item = json.loads(raw)
        return GroupToolCallResult(
            tool_id=item["tool_id"],
            tool_version=item["tool_version"],
            output_contract_ref=item["output_contract_ref"],
            payload=item["payload"],
            evidence_refs=tuple(item["evidence_refs"]),
            warnings=tuple(item["warnings"]),
        )

    def claim(self, *, task_id, scope, tool_ref, idempotency_key, payload_digest):
        with self.connection:
            row = self.connection.execute(
                """SELECT group_id, company_id, business_id, payload_digest, status, result_json
                   FROM group_tool_invocations
                   WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ?""",
                (task_id, tool_ref, idempotency_key),
            ).fetchone()
            if row is None:
                self.connection.execute(
                    """INSERT INTO group_tool_invocations
                       (task_id, tool_ref, idempotency_key, group_id, company_id, business_id,
                        payload_digest, status)
                       VALUES (?, ?, ?, ?, ?, ?, ?, 'started')""",
                    (task_id, tool_ref, idempotency_key, scope.group_id, scope.company_id,
                     scope.business_id, payload_digest),
                )
                return None
            stored_scope = Scope(row[0], company_id=row[1], business_id=row[2])
            if stored_scope != scope or row[3] != payload_digest:
                raise GroupToolIdempotencyConflict("Idempotency key is already bound to another scope or payload")
            if row[4] == "completed" and row[5]:
                return self._deserialize(row[5])
            raise GroupToolReconciliationRequired("A prior tool attempt is in progress or has an unknown outcome")

    def complete(self, *, task_id, tool_ref, idempotency_key, result):
        with self.connection:
            cursor = self.connection.execute(
                """UPDATE group_tool_invocations SET status = 'completed', result_json = ?
                   WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ? AND status = 'started'""",
                (self._serialize(result), task_id, tool_ref, idempotency_key),
            )
            if cursor.rowcount != 1:
                raise GroupToolReconciliationRequired("Tool invocation ledger could not commit the result")

    def mark_unknown(self, *, task_id, tool_ref, idempotency_key):
        with self.connection:
            self.connection.execute(
                """UPDATE group_tool_invocations SET status = 'outcome_unknown'
                   WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ? AND status = 'started'""",
                (task_id, tool_ref, idempotency_key),
            )

    def release_unstarted(self, *, task_id, tool_ref, idempotency_key):
        with self.connection:
            self.connection.execute(
                """DELETE FROM group_tool_invocations
                   WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ? AND status = 'started'""",
                (task_id, tool_ref, idempotency_key),
            )


class GroupToolBroker:
    """Revalidate identity, approved package, exact tool and Foundation permission per call."""

    def __init__(
        self,
        *,
        package_binder: TaskEnvelopeCatalogBinder,
        context_verifier: GroupToolContextVerifier,
        authorizer: GroupToolAuthorizer,
        contract_validator: GroupToolContractValidator,
        adapters: Mapping[str, GroupToolAdapter],
        invocation_ledger: GroupToolInvocationLedger,
        audit_sink: GroupToolAuditSink,
        approval_verifier: GroupToolApprovalVerifier | None = None,
    ) -> None:
        if not isinstance(adapters, Mapping) or not adapters:
            raise ValueError("At least one exact-version tool adapter must be injected")
        if any(item is None for item in (package_binder, context_verifier, authorizer,
                                         contract_validator, invocation_ledger, audit_sink)):
            raise ValueError("Package, identity, authorization, validation, ledger and audit ports are mandatory")
        if not callable(getattr(audit_sink, "record_witnessed_attempt", None)):
            raise TypeError(
                "GroupToolBroker requires a witnessed audit sink; legacy record_attempt sinks are not accepted"
            )
        if any(not isinstance(key, str) or "@" not in key for key in adapters):
            raise ValueError("Adapters must be keyed by exact tool_id@version references")
        if any(not callable(getattr(adapter, "invoke", None)) for adapter in adapters.values()):
            raise TypeError("Every registered adapter must expose invoke")
        self.package_binder = package_binder
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.contract_validator = contract_validator
        self.adapters = MappingProxyType(dict(adapters))
        self.invocation_ledger = invocation_ledger
        self.audit_sink = audit_sink
        self.approval_verifier = approval_verifier

    async def invoke(
        self,
        context: GroupToolExecutionContext,
        tool_ref: str,
        payload: Mapping[str, object],
        *,
        idempotency_key: str,
        approval_ref: str | None = None,
    ) -> GroupToolCallResult:
        if not isinstance(context, GroupToolExecutionContext):
            raise GroupToolBrokerError("A Group tool execution context is required")
        if not isinstance(tool_ref, str) or tool_ref.count("@") != 1:
            raise GroupToolBrokerError("An exact tool_id@version reference is required")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise GroupToolBrokerError("A bounded idempotency key is required")
        try:
            safe_payload = dict(payload)
            json.dumps(safe_payload, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise GroupToolBrokerError("Tool input must be JSON-compatible") from exc

        task = context.task
        envelope = context.envelope
        if task.status != AssignmentStatus.IN_PROGRESS:
            raise GroupToolAccessDenied("Only an in-progress task may invoke tools")
        try:
            trusted = self.context_verifier.verify(context.trusted_context)
        except Exception as exc:
            raise GroupToolAccessDenied("Trusted identity is invalid, expired or revoked") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise GroupToolAccessDenied("Context verifier returned an invalid identity")
        if trusted.principal.employee_id != task.assignee_id:
            raise GroupToolAccessDenied("Tool caller must be the currently assigned workforce principal")
        try:
            package: BoundDepartmentTaskPackage = self.package_binder.bind(envelope)
        except Exception as exc:
            raise GroupToolAccessDenied("Task package is not approved or does not match the execution envelope") from exc

        manifest = next((item for item in package.tools if f"{item.tool_id}@{item.version}" == tool_ref), None)
        if manifest is None or tool_ref not in envelope.allowed_tool_refs:
            raise GroupToolAccessDenied("Tool is not in the exact approved task and prompt allowlists")
        if manifest.capability not in envelope.required_capabilities:
            raise GroupToolAccessDenied("Tool capability exceeds the task capability ceiling")
        if manifest.required_permission_ref not in envelope.required_permission_refs:
            raise GroupToolAccessDenied("Tool permission exceeds the task permission ceiling")
        if manifest.scope_policy.value != "task_specific" and manifest.scope_policy.value != "business":
            raise GroupToolAccessDenied("Operations tool scope policy is not supported by this execution context")
        if manifest.scope_policy.value == "business" and (
            task.scope.company_id is None or task.scope.business_id is None
        ):
            raise GroupToolAccessDenied("Business-scoped tool requires an exact Company and Business scope")
        if tool_ref not in self.adapters:
            raise GroupToolBrokerError("No adapter is configured for this exact tool version")

        try:
            self.authorizer.require_scope(
                trusted.principal.employee_id,
                manifest.required_permission_ref,
                task.scope,
            )
        except Exception as exc:
            raise GroupToolAccessDenied("Foundation denied this tool permission or scope at call time") from exc

        payload_digest = hashlib.sha256(
            json.dumps(safe_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
        ).hexdigest()
        if manifest.requires_human_approval:
            if not approval_ref or self.approval_verifier is None:
                raise GroupToolAccessDenied("This tool requires a verified human approval")
            approved = await self.approval_verifier.verify(
                approval_ref, task_id=task.task_id, action=tool_ref,
                scope=task.scope, payload_digest=payload_digest,
            )
            if approved is not True:
                raise GroupToolAccessDenied("Human approval is missing, inactive or mismatched")
        elif approval_ref is not None:
            raise GroupToolBrokerError("Approval reference is not accepted for this tool")

        self.contract_validator.validate(manifest.input_contract_ref, safe_payload)
        cached = self.invocation_ledger.claim(
            task_id=task.task_id, scope=task.scope, tool_ref=tool_ref,
            idempotency_key=idempotency_key, payload_digest=payload_digest,
        )
        if cached is not None:
            await self.audit_sink.record_witnessed_attempt(
                trusted_context=trusted,
                trusted_context=trusted,
            principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                task_id=task.task_id,
                correlation_id=envelope.correlation_id,
                scope=task.scope,
                tool_ref=tool_ref,
                idempotency_key=idempotency_key,
                payload_digest=payload_digest,
                outcome="idempotent_replay",
                approval_ref=approval_ref,
            )
            return cached

        try:
            await self.audit_sink.record_witnessed_attempt(
            trusted_context=trusted,
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            task_id=task.task_id,
            correlation_id=envelope.correlation_id,
            scope=task.scope,
            tool_ref=tool_ref,
            idempotency_key=idempotency_key,
            payload_digest=payload_digest,
            outcome="started",
                approval_ref=approval_ref,
            )
        except Exception:
            self.invocation_ledger.release_unstarted(
                task_id=task.task_id, tool_ref=tool_ref, idempotency_key=idempotency_key,
            )
            raise
        adapter = self.adapters[tool_ref]
        try:
            result = await adapter.invoke(
                safe_payload,
                scope=task.scope,
                correlation_id=envelope.correlation_id,
                idempotency_key=idempotency_key,
                execution_context=context,
            )
            if not isinstance(result, GroupToolCallResult):
                raise GroupToolBrokerError("Adapter returned an invalid result record")
            if result.tool_id != manifest.tool_id or result.tool_version != manifest.version:
                raise GroupToolBrokerError("Adapter result does not match the exact registered tool version")
            if result.output_contract_ref != manifest.output_contract_ref:
                raise GroupToolBrokerError("Adapter output contract does not match its manifest")
            self.contract_validator.validate(manifest.output_contract_ref, result.payload)
            self.invocation_ledger.complete(
                task_id=task.task_id, tool_ref=tool_ref,
                idempotency_key=idempotency_key, result=result,
            )
        except Exception:
            if manifest.effect == ToolEffect.READ_ONLY:
                self.invocation_ledger.release_unstarted(
                    task_id=task.task_id, tool_ref=tool_ref, idempotency_key=idempotency_key,
                )
            else:
                self.invocation_ledger.mark_unknown(
                    task_id=task.task_id, tool_ref=tool_ref, idempotency_key=idempotency_key,
                )
            await self.audit_sink.record_witnessed_attempt(
                trusted_context=trusted,
                trusted_context=trusted,
            principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                task_id=task.task_id,
                correlation_id=envelope.correlation_id,
                scope=task.scope,
                tool_ref=tool_ref,
                idempotency_key=idempotency_key,
                payload_digest=payload_digest,
                outcome="failed" if manifest.effect == ToolEffect.READ_ONLY else "outcome_unknown",
                approval_ref=approval_ref,
            )
            raise

        await self.audit_sink.record_witnessed_attempt(
            trusted_context=trusted,
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            task_id=task.task_id,
            correlation_id=envelope.correlation_id,
            scope=task.scope,
            tool_ref=tool_ref,
            idempotency_key=idempotency_key,
            payload_digest=payload_digest,
            outcome="completed",
            approval_ref=approval_ref,
        )
        return result
