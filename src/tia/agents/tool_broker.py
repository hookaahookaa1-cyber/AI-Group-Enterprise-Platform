"""Per-call, least-privilege tool broker for TIA agent execution."""
from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Callable, Mapping, Protocol

from group_foundation.models import Scope
from group_foundation.secrets import SecretMaterial

from .effect_journal import ToolEffectReconciliationRequired
from .execution import AgentExecutionContext


class ToolBrokerError(RuntimeError):
    """Base class for denied or invalid tool invocations."""


class ToolAccessDenied(ToolBrokerError, PermissionError):
    """Raised when the current task lacks an authorized capability or approval."""


class ToolEffect(StrEnum):
    READ_ONLY = "read_only"
    INTERNAL_WRITE = "internal_write"
    EXTERNAL_SIDE_EFFECT = "external_side_effect"


@dataclass(frozen=True, slots=True)
class ToolSpec:
    tool_id: str
    capability: str
    input_contract: str
    output_contract: str
    effect: ToolEffect = ToolEffect.READ_ONLY
    requires_human_approval: bool = False
    secret_alias: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("tool_id", "capability", "input_contract", "output_contract"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} is required")
        effect = ToolEffect(self.effect)
        if effect == ToolEffect.EXTERNAL_SIDE_EFFECT and not self.requires_human_approval:
            raise ValueError("External side-effect tools must require human approval")
        if not isinstance(self.requires_human_approval, bool):
            raise ValueError("requires_human_approval must be boolean")
        if self.secret_alias is not None:
            if not isinstance(self.secret_alias, str) or not self.secret_alias.strip() or len(self.secret_alias) > 128:
                raise ValueError("secret_alias must be a bounded, non-empty registered alias")
            if self.capability != "secret.read":
                raise ValueError("Secret-aware tools must declare secret.read")
        object.__setattr__(self, "effect", effect)


@dataclass(frozen=True, slots=True)
class ToolCallResult:
    tool_id: str
    output_contract: str
    payload: Mapping[str, object]
    evidence_ids: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.tool_id or not self.output_contract:
            raise ValueError("tool_id and output_contract are required")
        copied = dict(self.payload)
        json.dumps(copied, allow_nan=False)
        if any(not isinstance(item, str) or not item.strip() for item in (*self.evidence_ids, *self.warnings)):
            raise ValueError("evidence_ids and warnings must contain non-empty strings")
        object.__setattr__(self, "payload", MappingProxyType(copied))
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        object.__setattr__(self, "warnings", tuple(self.warnings))


class ToolAdapter(Protocol):
    async def invoke(
        self,
        payload: Mapping[str, object],
        *,
        scope: Scope,
        correlation_id: str,
        idempotency_key: str,
    ) -> ToolCallResult:
        """Invoke one tool operation within the supplied exact Business scope."""
        ...


class SecretAwareToolAdapter(Protocol):
    async def invoke_with_secret(
        self,
        payload: Mapping[str, object],
        *,
        secret: SecretMaterial,
        scope: Scope,
        correlation_id: str,
        idempotency_key: str,
    ) -> ToolCallResult:
        """Use JIT material inside a trusted adapter; never return or persist it."""
        ...


class TIASecretGateway(Protocol):
    async def retrieve_for_adapter(self, context: AgentExecutionContext, alias: str) -> SecretMaterial:
        """Retrieve an allowlisted secret for the exact task Business."""
        ...


class ToolApprovalVerifier(Protocol):
    async def verify(
        self,
        approval_ref: str,
        *,
        task_id: str,
        action: str,
        scope: Scope,
        payload_digest: str,
    ) -> bool:
        """Verify a live, exact-scope Owner approval for this specific action."""
        ...


class ToolCapabilityAuthorizer(Protocol):
    async def authorize_tool(
        self, context: AgentExecutionContext, capability: str,
    ) -> None:
        """Re-authenticate the workload and re-check Foundation authority per call."""
        ...


class ToolAuditSink(Protocol):
    async def record_attempt(
        self,
        *,
        task_id: str,
        correlation_id: str,
        scope: Scope,
        tool_id: str,
        idempotency_key: str,
        approval_ref: str | None,
        payload_digest: str,
        outcome: str,
        attempt_id: str | None = None,
        fencing_generation: int | None = None,
    ) -> None:
        """Persist a payload-free audit event before/after a side effect."""
        ...


class ToolRegistry:
    """Immutable registry of declared tool contracts; adapters are injected."""

    def __init__(self, specs: tuple[ToolSpec, ...]):
        mapping = {spec.tool_id: spec for spec in specs}
        if len(mapping) != len(specs):
            raise ValueError("duplicate tool_id")
        self._specs = MappingProxyType(mapping)

    def get(self, tool_id: str) -> ToolSpec:
        try:
            return self._specs[tool_id]
        except KeyError as exc:
            raise ToolBrokerError("Tool is not registered") from exc


class ToolBroker:
    """Enforce task capability, approval, scope, idempotency and audit per call."""

    def __init__(
        self,
        registry: ToolRegistry,
        adapters: Mapping[str, ToolAdapter],
        *,
        capability_authorizer: ToolCapabilityAuthorizer | None = None,
        approval_verifier: ToolApprovalVerifier | None = None,
        audit_sink: ToolAuditSink | None = None,
        secret_gateway: TIASecretGateway | None = None,
        lease_validator: Callable[[str, str, int], bool] | None = None,
    ) -> None:
        if capability_authorizer is None:
            raise ValueError("A per-call Foundation capability authorizer is required")
        if set(adapters) - set(registry._specs):
            raise ValueError("An adapter cannot be registered without a ToolSpec")
        self.registry = registry
        self.adapters = dict(adapters)
        self.capability_authorizer = capability_authorizer
        self.approval_verifier = approval_verifier
        self.audit_sink = audit_sink
        self.secret_gateway = secret_gateway
        self.lease_validator = lease_validator
        for registered_tool_id, registered_spec in registry._specs.items():
            if registered_spec.secret_alias is not None:
                registered_adapter = self.adapters.get(registered_tool_id)
                if registered_adapter is None or not callable(getattr(registered_adapter, "invoke_with_secret", None)):
                    raise ValueError("Secret-aware tools require a dedicated trusted adapter")
                if secret_gateway is None:
                    raise ValueError("Secret-aware tools require a Foundation-gated secret gateway")

    def _assert_current_lease(self, context: AgentExecutionContext) -> None:
        """Reject stale or untracked worker contexts before any tool access/effect."""
        if context.attempt_id is None and context.fencing_generation is None:
            return
        if (
            not isinstance(context.attempt_id, str) or not context.attempt_id.strip()
            or isinstance(context.fencing_generation, bool)
            or not isinstance(context.fencing_generation, int)
            or self.lease_validator is None
            or not self.lease_validator(
                context.task.task_id, context.attempt_id, context.fencing_generation,
            )
        ):
            raise ToolAccessDenied("Task attempt lease is stale or cannot be verified")

    async def invoke(
        self,
        context: AgentExecutionContext,
        tool_id: str,
        payload: Mapping[str, object],
        *,
        idempotency_key: str,
        approval_ref: str | None = None,
    ) -> ToolCallResult:
        spec = self.registry.get(tool_id)
        self._assert_current_lease(context)
        if spec.capability not in context.authorized_capabilities:
            raise ToolAccessDenied("Task is not authorized for this tool capability")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise ToolBrokerError("A bounded idempotency key is required")
        try:
            safe_payload = dict(payload)
            json.dumps(safe_payload, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ToolBrokerError("Tool payload must be JSON-compatible") from exc

        payload_digest = hashlib.sha256(
            json.dumps(safe_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()

        if spec.effect == ToolEffect.EXTERNAL_SIDE_EFFECT:
            if not spec.requires_human_approval or not approval_ref or self.approval_verifier is None:
                raise ToolAccessDenied("External side effects require a verified human approval")
            approved = await self.approval_verifier.verify(
                approval_ref,
                task_id=context.task.task_id,
                action=spec.tool_id,
                scope=context.task.scope,
                payload_digest=payload_digest,
            )
            if approved is not True:
                raise ToolAccessDenied("Human approval is missing, inactive or mismatched")
        elif approval_ref is not None:
            raise ToolBrokerError("An approval reference is not accepted for this tool effect")

        adapter = self.adapters.get(tool_id)
        if adapter is None:
            raise ToolBrokerError("No adapter is configured for this tool")

        # Re-check Foundation immediately before the adapter can perform an effect.
        try:
            await self.capability_authorizer.authorize_tool(context, spec.capability)
        except Exception as exc:
            raise ToolAccessDenied("Foundation denied this tool capability at call time") from exc

        if spec.effect != ToolEffect.READ_ONLY:
            if self.audit_sink is None:
                raise ToolBrokerError("Write-capable tools require an audit sink")
            await self.audit_sink.record_attempt(
                task_id=context.task.task_id,
                correlation_id=context.task.correlation_id,
                scope=context.task.scope,
                tool_id=tool_id,
                idempotency_key=idempotency_key,
                approval_ref=approval_ref,
                payload_digest=payload_digest,
                outcome="started",
                attempt_id=context.attempt_id,
                fencing_generation=context.fencing_generation,
            )

        try:
            if spec.secret_alias is not None:
                # The alias is fixed in trusted ToolSpec registration, not payload.
                material = await self.secret_gateway.retrieve_for_adapter(context, spec.secret_alias)
                secret_bytes = material.value
                try:
                    self._assert_current_lease(context)
                    await self.capability_authorizer.authorize_tool(context, spec.capability)
                    result = await adapter.invoke_with_secret(
                        safe_payload,
                        secret=material,
                        scope=context.task.scope,
                        correlation_id=context.task.correlation_id,
                        idempotency_key=idempotency_key,
                    )
                finally:
                    # Python bytes cannot be reliably zeroized.
                    material = None
            else:
                secret_bytes = None
                self._assert_current_lease(context)
                await self.capability_authorizer.authorize_tool(context, spec.capability)
                result = await adapter.invoke(
                    safe_payload,
                    scope=context.task.scope,
                    correlation_id=context.task.correlation_id,
                    idempotency_key=idempotency_key,
                )
            if not isinstance(result, ToolCallResult):
                raise ToolBrokerError("Tool adapter returned an invalid result record")
            if secret_bytes:
                serialized = json.dumps(
                    {"payload": dict(result.payload), "evidence_ids": result.evidence_ids,
                     "warnings": result.warnings},
                    ensure_ascii=False, allow_nan=False,
                ).encode("utf-8")
                if secret_bytes in serialized:
                    raise ToolBrokerError("Adapter output contained secret material")
                secret_bytes = None
            if result.tool_id != spec.tool_id or result.output_contract != spec.output_contract:
                raise ToolBrokerError("Tool adapter result does not match the declared output contract")
        except Exception as exc:
            if spec.effect != ToolEffect.READ_ONLY and self.audit_sink is not None:
                try:
                    await self.audit_sink.record_attempt(
                        task_id=context.task.task_id,
                        correlation_id=context.task.correlation_id,
                        scope=context.task.scope,
                        tool_id=tool_id,
                        idempotency_key=idempotency_key,
                        approval_ref=approval_ref,
                        payload_digest=payload_digest,
                        outcome="outcome_unknown",
                        attempt_id=context.attempt_id,
                        fencing_generation=context.fencing_generation,
                    )
                except Exception as journal_error:
                    raise ToolEffectReconciliationRequired(
                        "Tool effect outcome and its final journal event require reconciliation"
                    ) from journal_error
                raise ToolEffectReconciliationRequired(
                    "Tool effect outcome is unknown; automatic replay is blocked"
                ) from exc
            raise

        if spec.effect != ToolEffect.READ_ONLY and self.audit_sink is not None:
            try:
                await self.audit_sink.record_attempt(
                    task_id=context.task.task_id,
                    correlation_id=context.task.correlation_id,
                    scope=context.task.scope,
                    tool_id=tool_id,
                    idempotency_key=idempotency_key,
                    approval_ref=approval_ref,
                    payload_digest=payload_digest,
                    outcome="completed",
                    attempt_id=context.attempt_id,
                    fencing_generation=context.fencing_generation,
                )
            except Exception as exc:
                raise ToolBrokerError(
                    "Tool effect may have completed but its final audit record failed; reconciliation is required"
                ) from exc
        return result
