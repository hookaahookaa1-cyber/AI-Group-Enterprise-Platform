"""Foundation repository adapter for payload-free TIA tool audit events.

Durability and retention are properties of the injected RegistryRepository
implementation. The included in-memory and SQLite repositories are reference
adapters, not production audit anchors.
"""
from __future__ import annotations

from group_foundation.repository import AuditEvent, RegistryRepository
from group_foundation.models import Scope
from uuid import uuid4


class FoundationRegistryToolAuditSink:
    """Append TIA tool invocation metadata to the Foundation audit repository."""

    def __init__(self, repository: RegistryRepository) -> None:
        if repository is None or not callable(getattr(repository, "append_audit", None)):
            raise ValueError("A Foundation audit repository is required")
        self._repository = repository

    async def record_attempt(
        self,
        *,
        actor_id: str,
        task_id: str,
        correlation_id: str,
        scope: Scope,
        tool_id: str,
        idempotency_key: str,
        approval_ref: str | None,
        payload_digest: str,
        outcome: str,
        attempt_id: str | None = None,
    ) -> None:
        for name, value in (
            ("actor_id", actor_id), ("task_id", task_id),
            ("correlation_id", correlation_id), ("tool_id", tool_id),
            ("idempotency_key", idempotency_key), ("payload_digest", payload_digest),
            ("outcome", outcome),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required for TIA audit")
        if not isinstance(scope, Scope):
            raise TypeError("An exact Foundation Scope is required")
        for name, value in (
            ("scope.group_id", scope.group_id),
            ("scope.company_id", scope.company_id),
            ("scope.business_id", scope.business_id),
        ):
            if value is not None and (
                not isinstance(value, str) or not value.strip()
            ):
                raise ValueError(f"{name} must be non-empty text when supplied")
        if approval_ref is not None and (
            not isinstance(approval_ref, str) or not approval_ref.strip()
        ):
            raise ValueError("approval_ref must be non-empty text when supplied")
        if attempt_id is not None and (
            not isinstance(attempt_id, str) or not attempt_id.strip()
        ):
            raise ValueError("attempt_id must be non-empty text when supplied")

        if scope.business_id:
            scope_key = f"business:{scope.business_id}"
        elif scope.company_id:
            scope_key = f"company:{scope.company_id}"
        else:
            scope_key = f"group:{scope.group_id}"

        # Only metadata and a one-way payload digest are retained; raw payloads
        # and secret material are deliberately excluded from the audit record.
        reason = (
            f"task_id={task_id};tool_id={tool_id};"
            f"idempotency_key={idempotency_key};payload_digest={payload_digest};"
            f"approval_ref={approval_ref or ''}"
        )
        if attempt_id is not None:
            reason += f";attempt_id={attempt_id}"
        self._repository.append_audit(AuditEvent(
            event_id=f"tia-audit:{uuid4()}",
            actor_id=actor_id,
            action="tia.tool.invoke",
            resource_type="tia_tool_invocation",
            resource_id=task_id,
            scope_key=scope_key,
            outcome=outcome,
            reason=reason,
            correlation_id=correlation_id,
        ))
