"""Per-call, least-privilege tool broker for TIA agent execution."""
from __future__ import annotations

import json
import hashlib
import logging
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping, Protocol

from group_foundation.models import Scope
from group_foundation.secrets import SecretMaterial

from .invocation_ledger import (
    ToolIdempotencyConflict, ToolInvocationLedger, ToolInvocationLeaseFenceRejected,
    ToolReconciliationRequired, UnknownTransitionResult,
)

from .execution import AgentExecutionContext
from .recovery import AgentEffectClass
from .tool_audit_intents import build_tia_tool_audit_intent


_logger = logging.getLogger(__name__)


class ToolBrokerError(RuntimeError):
    """Base class for denied or invalid tool invocations."""


class ToolAccessDenied(ToolBrokerError, PermissionError):
    """Raised when the current task lacks an authorized capability or approval."""


class ToolLeaseFenceRejected(ToolBrokerError):
    """Raised when a task's lease generation is stale or its validator is missing."""


class ToolAdapterNotStarted(PermissionError):
    """Trusted adapter/gateway signal that no provider operation was entered.

    Raise only from a verified pre-provider boundary. Never use this signal
    after an adapter/provider operation may have started.
    """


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
        actor_id: str,
        task_id: str,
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
        actor_id: str,
        task_id: str,
    ) -> ToolCallResult:
        """Use JIT material inside a trusted adapter; never return or persist it."""
        ...


class DestinationFencedToolAdapter(ToolAdapter, Protocol):
    """Adapter contract for governed effectful destinations.

    The adapter must atomically deduplicate the idempotency key, bind it to
    the canonical payload, and compare the supplied task generation with an
    authoritative current generation at the same destination commit point.
    It may raise ToolLeaseFenceRejected only before committing the effect.
    """

    supports_atomic_idempotency: bool
    supports_monotonic_fencing: bool

    async def invoke_fenced(
        self, payload: Mapping[str, object], *, scope: Scope,
        correlation_id: str, idempotency_key: str, actor_id: str, task_id: str,
        worker_id: str, attempt_id: str, fencing_generation: int,
    ) -> ToolCallResult: ...


class DestinationFencedSecretAwareToolAdapter(SecretAwareToolAdapter, Protocol):
    """Secret-aware form of the destination-fenced adapter contract."""

    supports_atomic_idempotency: bool
    supports_monotonic_fencing: bool

    async def invoke_with_secret_fenced(
        self, payload: Mapping[str, object], *, secret: SecretMaterial,
        scope: Scope, correlation_id: str, idempotency_key: str,
        actor_id: str, task_id: str, worker_id: str,
        attempt_id: str, fencing_generation: int,
    ) -> ToolCallResult: ...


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
        invocation_ledger: ToolInvocationLedger | None = None,
        typed_audit_relay=None,
    ) -> None:
        if capability_authorizer is None:
            raise ValueError("A per-call Foundation capability authorizer is required")
        if invocation_ledger is None:
            raise ValueError("A durable TIA tool invocation ledger is required")
        if audit_sink is None:
            raise ValueError("A payload-free audit sink is required for every tool invocation")
        if set(adapters) - set(registry._specs):
            raise ValueError("An adapter cannot be registered without a ToolSpec")
        self.registry = registry
        self.adapters = dict(adapters)
        self.capability_authorizer = capability_authorizer
        self.approval_verifier = approval_verifier
        self.audit_sink = audit_sink
        self.secret_gateway = secret_gateway
        self.invocation_ledger = invocation_ledger
        if typed_audit_relay is not None:
            ledger_outbox = getattr(invocation_ledger, "audit_outbox", None)
            if ledger_outbox is None or getattr(typed_audit_relay, "outbox", None) is not ledger_outbox:
                raise ValueError("Typed ToolBroker relay and invocation ledger must share the exact audit outbox")
            if not callable(getattr(typed_audit_relay, "deliver_one", None)):
                raise TypeError("typed_audit_relay must implement deliver_one")
        self.typed_audit_relay = typed_audit_relay
        for registered_tool_id, registered_spec in registry._specs.items():
            if registered_spec.secret_alias is not None:
                registered_adapter = self.adapters.get(registered_tool_id)
                if registered_adapter is None or not callable(getattr(registered_adapter, "invoke_with_secret", None)):
                    raise ValueError("Secret-aware tools require a dedicated trusted adapter")
                if secret_gateway is None:
                    raise ValueError("Secret-aware tools require a Foundation-gated secret gateway")

    def _assert_current_lease(self, context: AgentExecutionContext) -> None:
        policy = context.task.execution_policy
        if policy is None:
            if context.worker_id is not None or context.attempt_id is not None:
                raise ToolLeaseFenceRejected("Worker identity is not accepted for an ungoverned task")
        else:
            if (
                context.worker_id not in (
                    policy.primary_worker_id, *policy.allowed_alternate_worker_ids,
                )
                or not isinstance(context.attempt_id, str) or not context.attempt_id.strip()
            ):
                raise ToolLeaseFenceRejected("Policy-bound tool calls require an approved worker and exact attempt")
            if context.fencing_generation is None:
                raise ToolLeaseFenceRejected("Policy-bound tool calls require a monotonic lease fence")
        if context.fencing_generation is None:
            if context.lease_validator is not None:
                raise ToolLeaseFenceRejected("Task lease validator was supplied without a fencing generation")
            return
        validator = context.lease_validator
        if policy is not None:
            if (
                validator is None
                or not callable(getattr(validator, "is_attempt_current", None))
                or not validator.is_attempt_current(
                    context.task.task_id, context.worker_id, context.attempt_id,
                    context.fencing_generation,
                )
            ):
                raise ToolLeaseFenceRejected("Task worker/attempt lease is stale or expired")
        elif validator is None or not validator.is_lease_current(
            context.task.task_id, context.fencing_generation,
        ):
            raise ToolLeaseFenceRejected("Task lease fencing generation is stale or expired")

    def _deliver_typed_audit_intent(self, intent) -> None:
        if self.typed_audit_relay is None:
            return
        result = self.typed_audit_relay.deliver_one(intent.envelope.source_event_id)
        if getattr(getattr(result, "delivery_state", None), "value", None) != "DELIVERED":
            raise ToolBrokerError(
                "Typed Foundation audit append was not durably COMMITTED; tool effect is blocked or remains non-replayable"
            )

    async def invoke(
        self,
        context: AgentExecutionContext,
        tool_id: str,
        payload: Mapping[str, object],
        *,
        idempotency_key: str,
        approval_ref: str | None = None,
    ) -> ToolCallResult:
        self._assert_current_lease(context)
        spec = self.registry.get(tool_id)
        if spec.capability not in context.authorized_capabilities:
            raise ToolAccessDenied("Task is not authorized for this tool capability")
        policy = context.task.execution_policy
        if policy is not None:
            allowed_effects = {
                AgentEffectClass.READ_ONLY: frozenset({ToolEffect.READ_ONLY}),
                AgentEffectClass.IDEMPOTENT_WRITE: frozenset({
                    ToolEffect.READ_ONLY, ToolEffect.INTERNAL_WRITE,
                }),
                AgentEffectClass.EXTERNAL_NON_IDEMPOTENT: frozenset(ToolEffect),
            }
            if spec.effect not in allowed_effects[AgentEffectClass(policy.effect_class)]:
                raise ToolAccessDenied(
                    "Tool effect exceeds the immutable task execution-policy effect class"
                )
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
        # Bind replay identity to the complete registered tool contract, not just its display ID.
        tool_ref = f"{spec.tool_id}|{spec.input_contract}|{spec.output_contract}"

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

        # Re-check Foundation before both cached replay and any adapter invocation.
        try:
            await self.capability_authorizer.authorize_tool(context, spec.capability)
        except Exception as exc:
            raise ToolAccessDenied("Foundation denied this tool capability at call time") from exc

        audit_event = dict(
            actor_id=context.worker_id or context.role.role_id,
            attempt_id=context.attempt_id,
            task_id=context.task.task_id,
            correlation_id=context.task.correlation_id,
            scope=context.task.scope,
            tool_id=tool_id,
            idempotency_key=idempotency_key,
            approval_ref=approval_ref,
            payload_digest=payload_digest,
        )
        policy_bound = context.task.execution_policy is not None
        destination_effect = spec.effect in {
            ToolEffect.INTERNAL_WRITE, ToolEffect.EXTERNAL_SIDE_EFFECT,
        }
        if policy_bound and destination_effect:
            fenced_method = (
                "invoke_with_secret_fenced" if spec.secret_alias is not None
                else "invoke_fenced"
            )
            if (
                getattr(adapter, "supports_atomic_idempotency", False) is not True
                or getattr(adapter, "supports_monotonic_fencing", False) is not True
                or not callable(getattr(adapter, fenced_method, None))
            ):
                try:
                    await self.audit_sink.record_attempt(
                        **audit_event, outcome="not_executed_destination_fence_unavailable",
                    )
                except Exception as audit_exc:
                    raise ToolBrokerError(
                        "Destination fence is unavailable and its denial audit failed"
                    ) from audit_exc
                raise ToolLeaseFenceRejected(
                    "Policy-bound effectful tools require destination-side atomic idempotency and monotonic fencing"
                )
        if policy_bound and not callable(getattr(self.invocation_ledger, "claim_fenced", None)):
            try:
                await self.audit_sink.record_attempt(
                    **audit_event, outcome="not_executed_fence_unavailable",
                )
            except Exception as audit_exc:
                raise ToolBrokerError(
                    "Policy-bound tool entry lacks an atomic lease-claim ledger and its denial audit failed"
                ) from audit_exc
            raise ToolLeaseFenceRejected(
                "Policy-bound tool calls require an invocation ledger that atomically checks the lease on the task-store connection"
            )

        started_intent = replay_intent = None
        if self.typed_audit_relay is not None:
            started_intent = build_tia_tool_audit_intent(
                context, spec, tool_ref=tool_ref, idempotency_key=idempotency_key,
                outcome="started", approval_ref=approval_ref,
            )
            replay_intent = build_tia_tool_audit_intent(
                context, spec, tool_ref=tool_ref, idempotency_key=idempotency_key,
                outcome="idempotent_replay", approval_ref=approval_ref,
            )
        try:
            audit_claim_args = (
                {"audit_intent": started_intent, "replay_audit_intent": replay_intent}
                if self.typed_audit_relay is not None else {}
            )
            if policy_bound:
                cached = self.invocation_ledger.claim_fenced(
                    task_id=context.task.task_id,
                    scope=context.task.scope,
                    tool_ref=tool_ref,
                    idempotency_key=idempotency_key,
                    payload_digest=payload_digest,
                    allow_completed_replay=(spec.effect == ToolEffect.READ_ONLY),
                    lease_validator=context.lease_validator,
                    fencing_generation=context.fencing_generation,
                    worker_id=context.worker_id,
                    attempt_id=context.attempt_id,
                    **audit_claim_args,
                )
            else:
                cached = self.invocation_ledger.claim(
                    task_id=context.task.task_id,
                    scope=context.task.scope,
                    tool_ref=tool_ref,
                    idempotency_key=idempotency_key,
                    payload_digest=payload_digest,
                    allow_completed_replay=(spec.effect == ToolEffect.READ_ONLY),
                    **audit_claim_args,
                )
        except ToolInvocationLeaseFenceRejected as exc:
            try:
                await self.audit_sink.record_attempt(
                    **audit_event, outcome="not_executed_stale_lease",
                )
            except Exception as audit_exc:
                raise ToolBrokerError(
                    "Task lease fence rejected invocation entry but its denial audit failed"
                ) from audit_exc
            raise ToolLeaseFenceRejected(
                "Task lease was stale or could not be verified atomically before tool entry"
            ) from exc
        except (ToolIdempotencyConflict, ToolReconciliationRequired):
            raise
        except Exception as exc:
            raise ToolBrokerError("Tool invocation ledger is unavailable; adapter was not called") from exc

        if cached is not None:
            if self.typed_audit_relay is not None:
                self._deliver_typed_audit_intent(replay_intent)
            else:
                try:
                    await self.audit_sink.record_attempt(**audit_event, outcome="idempotent_replay")
                except Exception as exc:
                    raise ToolBrokerError("Cached read result exists but replay audit failed") from exc
            return cached

        if self.typed_audit_relay is not None:
            self._deliver_typed_audit_intent(started_intent)
        else:
            try:
                await self.audit_sink.record_attempt(**audit_event, outcome="started")
            except Exception:
                # Legacy sink has no typed COMMITTED receipt or exact read-back.
                raise ToolBrokerError(
                    "Tool start audit acknowledgement is unresolved; invocation claim is retained and requires reconciliation"
                ) from None

        # Typed path requires a durable Foundation COMMITTED receipt above before adapter entry.
        if False:
            await self.audit_sink.record_attempt(**audit_event, outcome="started")
        except Exception:
            # The sink contract has no typed REJECTED vs UNKNOWN acknowledgement.
            # Keep the same invocation claim: the append may have committed even
            # though its acknowledgement was lost, so releasing it could replay
            # the effect under the same logical identity.
            raise ToolBrokerError(
                "Tool start audit acknowledgement is unresolved; invocation claim is retained and requires reconciliation"
            ) from None

        secret_bytes = None
        try:
            if spec.secret_alias is not None:
                # The alias is fixed in trusted ToolSpec registration, not payload.
                material = await self.secret_gateway.retrieve_for_adapter(context, spec.secret_alias)
                secret_bytes = material.value
                try:
                    self._assert_current_lease(context)
                    if policy_bound and destination_effect:
                        result = await adapter.invoke_with_secret_fenced(
                            safe_payload,
                            secret=material,
                            scope=context.task.scope,
                            correlation_id=context.task.correlation_id,
                            idempotency_key=idempotency_key,
                            actor_id=context.role.role_id,
                            task_id=context.task.task_id,
                            worker_id=context.worker_id,
                            attempt_id=context.attempt_id,
                            fencing_generation=context.fencing_generation,
                        )
                    else:
                        result = await adapter.invoke_with_secret(
                            safe_payload,
                            secret=material,
                            scope=context.task.scope,
                            correlation_id=context.task.correlation_id,
                            idempotency_key=idempotency_key,
                            actor_id=context.role.role_id,
                            task_id=context.task.task_id,
                        )
                finally:
                    # Python bytes cannot be reliably zeroized.
                    material = None
            else:
                self._assert_current_lease(context)
                if policy_bound and destination_effect:
                    result = await adapter.invoke_fenced(
                        safe_payload,
                        scope=context.task.scope,
                        correlation_id=context.task.correlation_id,
                        idempotency_key=idempotency_key,
                        actor_id=context.role.role_id,
                        task_id=context.task.task_id,
                        worker_id=context.worker_id,
                        attempt_id=context.attempt_id,
                        fencing_generation=context.fencing_generation,
                    )
                else:
                    result = await adapter.invoke(
                        safe_payload,
                        scope=context.task.scope,
                        correlation_id=context.task.correlation_id,
                        idempotency_key=idempotency_key,
                        actor_id=context.role.role_id,
                        task_id=context.task.task_id,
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
            completed_intent = (
                build_tia_tool_audit_intent(
                    context, spec, tool_ref=tool_ref, idempotency_key=idempotency_key,
                    outcome="completed", approval_ref=approval_ref,
                ) if self.typed_audit_relay is not None else None
            )
            complete_args = {"audit_intent": completed_intent} if completed_intent is not None else {}
            self.invocation_ledger.complete(
                task_id=context.task.task_id, tool_ref=tool_ref,
                idempotency_key=idempotency_key, result=result, **complete_args,
            )
            if completed_intent is not None:
                self._deliver_typed_audit_intent(completed_intent)
        except Exception as invocation_error:
            from ai_group_platform.provider_execution import ProviderInvocationNotStarted
            if isinstance(invocation_error, ToolLeaseFenceRejected):
                not_executed_intent = (
                    build_tia_tool_audit_intent(
                        context, spec, tool_ref=tool_ref, idempotency_key=idempotency_key,
                        outcome="not_executed_stale_lease", approval_ref=approval_ref,
                    ) if self.typed_audit_relay is not None else None
                )
                transition_args = {"audit_intent": not_executed_intent} if not_executed_intent is not None else {}
                self.invocation_ledger.mark_not_executed(
                    task_id=context.task.task_id, tool_ref=tool_ref,
                    idempotency_key=idempotency_key, **transition_args,
                )
                if not_executed_intent is not None:
                    self._deliver_typed_audit_intent(not_executed_intent)
                else:
                    try:
                        await self.audit_sink.record_attempt(**audit_event, outcome="not_executed_stale_lease")
                    except Exception as audit_exc:
                        raise ToolBrokerError(
                            "Stale task lease prevented adapter entry, but terminal audit delivery is pending"
                        ) from audit_exc
                raise
            if isinstance(invocation_error, ToolAdapterNotStarted):
                # The trusted gateway proves it rejected the operation before
                # the provider adapter was entered. Keep the caller's denial
                # even if ledger/audit bookkeeping also fails.
                try:
                    not_executed_intent = (
                        build_tia_tool_audit_intent(
                            context, spec, tool_ref=tool_ref, idempotency_key=idempotency_key,
                            outcome="not_executed_before_provider", approval_ref=approval_ref,
                        ) if self.typed_audit_relay is not None else None
                    )
                    transition_args = {"audit_intent": not_executed_intent} if not_executed_intent is not None else {}
                    self.invocation_ledger.mark_not_executed(
                        task_id=context.task.task_id, tool_ref=tool_ref,
                        idempotency_key=idempotency_key, **transition_args,
                    )
                except Exception as state_error:
                    try:
                        _logger.error(
                            "TIA pre-provider denial could not finalize its invocation claim",
                            extra={
                                "failure_code": "tia_pre_provider_denial_ledger_transition_failed",
                                "failure_type": type(state_error).__name__,
                            },
                        )
                    except Exception:
                        pass
                    # The existing started claim is still non-replayable.
                    raise invocation_error from None
                if self.typed_audit_relay is not None:
                    self._deliver_typed_audit_intent(not_executed_intent)
                else:
                    try:
                        await self.audit_sink.record_attempt(
                            **audit_event, outcome="not_executed_before_provider",
                        )
                    except Exception as audit_error:
                        try:
                            _logger.error(
                            "TIA pre-provider denial terminal audit append was not acknowledged",
                            extra={
                                "failure_code": "tia_pre_provider_denial_audit_append_failed",
                                "failure_type": type(audit_error).__name__,
                                },
                            )
                        except Exception:
                            pass
                        # Keep the caller-visible denial; the ledger remains
                    # non-replayable and the audit delivery gap stays explicit.
                    raise invocation_error from None
                raise
            if isinstance(invocation_error, ProviderInvocationNotStarted):
                not_executed_intent = (
                    build_tia_tool_audit_intent(
                        context, spec, tool_ref=tool_ref, idempotency_key=idempotency_key,
                        outcome="not_executed_before_provider", approval_ref=approval_ref,
                    ) if self.typed_audit_relay is not None else None
                )
                transition_args = {"audit_intent": not_executed_intent} if not_executed_intent is not None else {}
                self.invocation_ledger.mark_not_executed(
                    task_id=context.task.task_id, tool_ref=tool_ref,
                    idempotency_key=idempotency_key, **transition_args,
                )
                if not_executed_intent is not None:
                    self._deliver_typed_audit_intent(not_executed_intent)
                else:
                    try:
                        await self.audit_sink.record_attempt(**audit_event,outcome="not_executed_before_provider")
                    except Exception as audit_exc:
                        raise ToolBrokerError("Provider was not invoked and usage was released, but terminal audit delivery is pending") from audit_exc
                raise
            # Once an adapter was entered, even a read-only request may have
            # incurred provider usage or an ambiguous remote outcome. Never
            # release its claim for automatic replay.
            unknown_intent = (
                build_tia_tool_audit_intent(
                    context, spec, tool_ref=tool_ref, idempotency_key=idempotency_key,
                    outcome="outcome_unknown", approval_ref=approval_ref,
                ) if self.typed_audit_relay is not None else None
            )
            unknown_args = {"audit_intent": unknown_intent} if unknown_intent is not None else {}
            unknown_transition = self.invocation_ledger.mark_unknown(
                task_id=context.task.task_id, tool_ref=tool_ref,
                idempotency_key=idempotency_key, **unknown_args,
            )
            if unknown_transition is not UnknownTransitionResult.TRANSITIONED:
                # An already-UNKNOWN row proves state, not whether a prior
                # reconciliation hook or terminal audit completed. Do not repeat
                # either potentially effectful operation automatically.
                raise ToolBrokerError(
                    "Invocation is already outcome_unknown; duplicate reconciliation and audit "
                    "effects were not repeated; operator review is required"
                ) from invocation_error
            # D01: once this exact invocation has freshly transitioned to UNKNOWN,
            # reconciliation registration and terminal audit are independent attempts.
            # Neither bookkeeping failure may suppress the other attempt. Exceptions
            # are deliberately reduced to bounded status codes; their text/context can
            # contain provider data and is not copied into general diagnostics.
            register_unknown = getattr(adapter, "record_reconciliation_case", None)
            if callable(register_unknown):
                try:
                    await register_unknown(
                        context=context, tool_ref=tool_ref,
                        idempotency_key=idempotency_key,
                        payload_digest=payload_digest, error=invocation_error,
                    )
                    hook_status = "ACKNOWLEDGED"
                except Exception:
                    # A generic exception does not prove that case creation did not commit.
                    hook_status = "UNRESOLVED"
            else:
                hook_status = "NOT_CONFIGURED"

            if unknown_intent is not None:
                try:
                    self._deliver_typed_audit_intent(unknown_intent)
                    audit_status = "ACKNOWLEDGED"
                except Exception:
                    audit_status = "UNRESOLVED"
            else:
                try:
                    await self.audit_sink.record_attempt(
                        **audit_event, outcome="outcome_unknown",
                    )
                    audit_status = "ACKNOWLEDGED"
                except Exception:
                    # The legacy sink has no typed commit receipt or exact read-back.
                    audit_status = "UNRESOLVED"

            if hook_status == "UNRESOLVED" or audit_status == "UNRESOLVED":
                raise ToolBrokerError(
                    "Invocation remains outcome_unknown and non-replayable; "
                    f"reconciliation_hook={hook_status}; terminal_audit={audit_status}; "
                    "operator review is required"
                ) from None
            raise

        if completed_intent is not None:
            self._deliver_typed_audit_intent(completed_intent)
        if self.typed_audit_relay is None:
            try:
                await self.audit_sink.record_attempt(**audit_event, outcome="completed")
            except Exception as exc:
                raise ToolBrokerError(
                    "Tool result was committed but its final audit record failed; reconciliation is required"
                ) from exc
        return result
