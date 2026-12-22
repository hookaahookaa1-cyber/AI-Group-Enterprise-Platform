"""Build minimized, deterministic typed Foundation intents for TIA ToolBroker."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from uuid import uuid4

from group_foundation.audit_contract import FoundationAuditEnvelopeV1

from .postgres_tool_audit_outbox import (
    TIAAuditIntent,
    TIA_TOOL_AUDIT_SOURCE_SYSTEM,
    source_event_id_for_transition_key,
)


_REFERENCE_VALUE = re.compile(r"^[A-Za-z0-9._~|/-]{1,128}$")
_REFERENCE_LIMIT = 8
_REFERENCE_TOTAL_BYTES = 1024
_D05_FND061_POLICY_PREFIX = "D05-W1-FND061-001"


def _reference(prefix: str, value: str) -> str:
    if not isinstance(value, str) or not _REFERENCE_VALUE.fullmatch(value):
        raise ValueError(f"{prefix} must be a bounded canonical opaque reference")
    return f"{prefix}:{value}"


def validate_tia_provenance_refs(refs: tuple[str, ...]) -> tuple[str, ...]:
    """Enforce the v1 allowlist, order, per-value and aggregate byte bounds."""
    if not isinstance(refs, tuple) or len(refs) > _REFERENCE_LIMIT:
        raise ValueError("TIA provenance v1 allows at most eight references")
    allowed_order = (
        "tool_id", "tool_ref", "idempotency_key", "attempt_id",
        "approval_ref", "principal_ref", "employee_ref", "role_ref",
    )
    seen = []
    total = 0
    for item in refs:
        if not isinstance(item, str) or ":" not in item:
            raise ValueError("TIA provenance references must use the v1 prefix:value grammar")
        prefix, value = item.split(":", 1)
        if prefix not in allowed_order or prefix in seen:
            raise ValueError("TIA provenance reference prefix is unknown or duplicated")
        if not _REFERENCE_VALUE.fullmatch(value):
            raise ValueError("TIA provenance reference value is not canonical or exceeds 128 bytes")
        if seen and allowed_order.index(prefix) <= allowed_order.index(seen[-1]):
            raise ValueError("TIA provenance references must use canonical v1 order")
        seen.append(prefix)
        total += len(item.encode("utf-8"))
    if total > _REFERENCE_TOTAL_BYTES:
        raise ValueError("TIA provenance references exceed the 1024-byte aggregate limit")
    return refs


def _d05_policy_class_ref(context, spec, *, actor_is_exact: bool) -> str:
    """Bind the exact D05 actor/effect disposition from trusted runtime inputs."""
    if not actor_is_exact or context.task.execution_policy is None:
        return f"{_D05_FND061_POLICY_PREFIX}/UNKNOWN_NOT_PROVABLE/ROLE_ONLY"
    effect = getattr(spec, "effect", None)
    effect_value = getattr(effect, "value", effect)
    dispositions = {
        "read_only": "FOUNDATION_ONLY",
        "internal_write": "WITNESS_REQUIRED",
        "external_side_effect": "WITNESS_REQUIRED",
    }
    if effect_value not in dispositions:
        raise ValueError("ToolSpec effect is not one of the finite D05 FND061 classes")
    return (
        f"{_D05_FND061_POLICY_PREFIX}/"
        f"{dispositions[effect_value]}/{effect_value.upper()}"
    )


def build_tia_tool_audit_intent(
    context,
    spec,
    *,
    tool_ref: str,
    idempotency_key: str,
    outcome: str,
    approval_ref: str | None = None,
    replay_observation_id: str | None = None,
    occurred_at: datetime | None = None,
) -> TIAAuditIntent:
    """Create one immutable intent without copying payload or exception content."""
    if outcome not in {
        "not_executed_destination_fence_unavailable",
        "not_executed_fence_unavailable",
        "not_executed_stale_lease",
        "idempotent_replay", "started", "not_executed_before_provider",
        "outcome_unknown", "completed",
    }:
        raise ValueError("outcome is not a selected TIA tool semantic transition")
    if spec.tool_id != tool_ref.split("|", 1)[0]:
        raise ValueError("tool_ref does not identify the exact registered ToolSpec")
    if not isinstance(idempotency_key, str) or not idempotency_key.strip():
        raise ValueError("idempotency_key is required")
    if outcome == "idempotent_replay":
        if not isinstance(replay_observation_id, str) or not replay_observation_id.strip():
            replay_observation_id = str(uuid4())
    elif replay_observation_id is not None:
        raise ValueError("replay_observation_id is only valid for cached replay observations")

    scope = context.task.scope
    if scope.business_id:
        resource_type, scope_resource_id = "business", scope.business_id
    elif scope.company_id:
        resource_type, scope_resource_id = "company", scope.company_id
    else:
        resource_type, scope_resource_id = "group", scope.group_id
    scope_ref = f"{resource_type}:{scope_resource_id}"

    provenance = []
    provenance.append(_reference("tool_id", spec.tool_id))
    provenance.append(_reference("tool_ref", tool_ref))
    provenance.append(_reference("idempotency_key", idempotency_key))
    if context.task.execution_policy is not None:
        if not context.attempt_id:
            raise ValueError("policy-bound provenance requires the exact governed attempt")
        provenance.append(_reference("attempt_id", context.attempt_id))
    if approval_ref is not None:
        provenance.append(_reference("approval_ref", approval_ref))

    actor = context.actor_provenance
    actor_is_exact = (
        actor is not None
        and actor.scope == scope
        and actor.role_id == context.role.role_id
        and actor.worker_id == context.worker_id
        and actor.employee_id == context.worker_id
        and context.worker_identity_verified is True
        and context.task.execution_policy is not None
    )
    if actor_is_exact:
        actor_ref = f"worker:{actor.worker_id}"
        actor_kind = "worker"
        provenance.extend((
            _reference("principal_ref", actor.principal_id),
            _reference("employee_ref", actor.employee_id),
            _reference("role_ref", actor.role_id),
        ))
    else:
        actor_ref = f"role:{context.role.role_id}"
        actor_kind = "role"
        provenance.append(_reference("role_ref", context.role.role_id))

    refs = validate_tia_provenance_refs(tuple(provenance))
    if occurred_at is None:
        occurred_at = datetime.now(timezone.utc)
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("occurred_at must be timezone-aware")
    occurred_text = occurred_at.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")

    transition_parts = (
        "tia.tool.invoke:v1", context.task.task_id, tool_ref,
        idempotency_key, outcome,
    )
    if replay_observation_id is not None:
        transition_parts += (replay_observation_id,)
    transition_key = json.dumps(transition_parts, ensure_ascii=True, separators=(",", ":"))
    envelope = FoundationAuditEnvelopeV1(
        source_system=TIA_TOOL_AUDIT_SOURCE_SYSTEM,
        source_event_id=source_event_id_for_transition_key(transition_key),
        producer_event_name="tia.tool.invoke",
        actor_ref=actor_ref,
        actor_kind=actor_kind,
        scope_ref=scope_ref,
        resource_type="task",
        resource_id=context.task.task_id,
        outcome=outcome,
        occurred_at=occurred_text,
        correlation_id=context.task.correlation_id,
        policy_class_ref=_d05_policy_class_ref(
            context, spec, actor_is_exact=actor_is_exact,
        ),
        provenance_refs=refs,
    )
    return TIAAuditIntent(envelope=envelope, transition_key=transition_key)
