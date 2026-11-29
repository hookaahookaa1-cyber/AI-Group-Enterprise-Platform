"""Versioned provider-adapter registry and route-bound TIA model execution.

The registry is a replaceable composition boundary. It contains no vendor SDKs
or credentials. Governed execution requires a Foundation-backed usage guard and
per-target reservation bindings; paid targets remain unavailable without a live approval.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable, Mapping, Sequence

from ai_group_platform.provider_execution import GovernedProviderExecutor
from ai_group_platform.usage import ProviderUsagePolicy

from .execution import AgentExecutionContext, AgentExecutor
from .model_routing import (
    ConfiguredModelRouter,
    DataClassification,
    ModelSelection,
    ModelTarget,
    ModelTier,
)
from .model_runtime import (
    LLMRoleExecutor,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
    ModelUsageReceipt,
    PromptRegistry,
    StructuredOutputValidator,
)


class ModelAdapterRegistryError(RuntimeError):
    """Raised when a selected route has no compatible registered adapter."""


@dataclass(frozen=True, slots=True)
class ModelAdapterRegistration:
    provider_id: str
    contract_version: str
    adapter: ModelAdapter
    supported_model_ids: tuple[str, ...]
    capabilities: tuple[str, ...] = ("structured_output",)
    readiness_check: Callable[[], bool] | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("provider_id", self.provider_id),
            ("contract_version", self.contract_version),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        models = tuple(self.supported_model_ids)
        capabilities = tuple(self.capabilities)
        if not models or any(not isinstance(item, str) or not item.strip() for item in models):
            raise ValueError("adapter registration must declare supported model IDs")
        if len(set(models)) != len(models):
            raise ValueError("supported model IDs must be unique")
        if not capabilities or any(not isinstance(item, str) or not item.strip() for item in capabilities):
            raise ValueError("adapter capabilities must be explicit")
        if len(set(capabilities)) != len(capabilities):
            raise ValueError("adapter capabilities must be unique")
        if not callable(getattr(self.adapter, "generate", None)):
            raise TypeError("adapter must implement async generate(request)")
        if self.readiness_check is not None and not callable(self.readiness_check):
            raise TypeError("readiness_check must be callable when provided")
        object.__setattr__(self, "supported_model_ids", models)
        object.__setattr__(self, "capabilities", capabilities)


class ModelProviderAdapterRegistry:
    """Immutable registry snapshot; replace the snapshot to change adapters."""

    def __init__(self, registrations: Sequence[ModelAdapterRegistration] = ()):
        items = tuple(registrations)
        keys = [(item.provider_id, item.contract_version) for item in items]
        if len(set(keys)) != len(keys):
            raise ValueError("provider and contract-version registrations must be unique")
        self._registrations = {
            (item.provider_id, item.contract_version): item for item in items
        }

    def resolve(self, target: ModelTarget) -> ModelAdapterRegistration:
        registration = self._registrations.get(
            (target.provider_id, target.adapter_contract_version)
        )
        if registration is None:
            raise ModelAdapterRegistryError(
                "selected provider has no adapter registered for the required contract version"
            )
        if target.model_id not in registration.supported_model_ids:
            raise ModelAdapterRegistryError(
                "selected model is not declared by the registered provider adapter"
            )
        if "structured_output" not in registration.capabilities:
            raise ModelAdapterRegistryError(
                "registered provider adapter lacks required structured_output capability"
            )
        return registration

    def available_target_ids(self, targets: Sequence[ModelTarget], *, approved_paid_target_ids: Sequence[str] = ()) -> tuple[str, ...]:
        available: list[str] = []
        approved_paid = frozenset(approved_paid_target_ids)
        for target in targets:
            if not target.enabled or (target.tier == ModelTier.PAID and target.target_id not in approved_paid):
                continue
            try:
                registration = self.resolve(target)
                # Registration alone is not proof of readiness. Require an
                # injected health/readiness signal and fail closed otherwise.
                if registration.readiness_check is None:
                    continue
                if registration.readiness_check() is not True:
                    continue
            except Exception:
                continue
            available.append(target.target_id)
        return tuple(sorted(available))

    def with_registration(
        self, registration: ModelAdapterRegistration,
    ) -> "ModelProviderAdapterRegistry":
        """Return a new validated registry snapshot; the current snapshot is unchanged."""
        items = [
            item for key, item in self._registrations.items()
            if key != (registration.provider_id, registration.contract_version)
        ]
        items.append(registration)
        return ModelProviderAdapterRegistry(items)


class _TargetBoundAdapter:
    def __init__(self, registration: ModelAdapterRegistration, target: ModelTarget):
        self._registration = registration
        self._target = target

    async def generate(self, request: ModelRequest) -> ModelResponse:
        response = await self._registration.adapter.generate(request)
        if not isinstance(response, ModelResponse):
            raise ModelAdapterRegistryError("provider adapter returned an invalid response")
        if response.provider_id != self._target.provider_id:
            raise ModelAdapterRegistryError("provider response identity does not match selected target")
        if response.model_id != self._target.model_id:
            raise ModelAdapterRegistryError("model response identity does not match selected target")
        return response


@dataclass(frozen=True, slots=True)
class ModelUsageReservationBinding:
    """Business-scoped pre-call usage reservation limits for one model target."""
    policy_id: str
    service_id: str
    reserved_units: int
    reserved_cost: Decimal
    currency: str = "USD"

    def __post_init__(self) -> None:
        if not isinstance(self.policy_id, str) or not self.policy_id.strip():
            raise ValueError("policy_id is required")
        if not isinstance(self.service_id, str) or not self.service_id.strip():
            raise ValueError("service_id is required")
        if isinstance(self.reserved_units, bool) or not isinstance(self.reserved_units, int) or self.reserved_units < 1:
            raise ValueError("reserved_units must be a positive integer")
        cost = self.reserved_cost if isinstance(self.reserved_cost, Decimal) else Decimal(str(self.reserved_cost))
        if not cost.is_finite() or cost < 0:
            raise ValueError("reserved_cost must be finite and non-negative")
        if not isinstance(self.currency, str) or len(self.currency) != 3 or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        object.__setattr__(self, "reserved_cost", cost)


class _GovernedTargetBoundAdapter:
    def __init__(self, *, registration, target, provider_executor, binding, business_id, idempotency_key):
        self.registration = registration
        self.target = target
        self.provider_executor = provider_executor
        self.binding = binding
        self.business_id = business_id
        self.idempotency_key = idempotency_key

    async def generate(self, request: ModelRequest) -> ModelResponse:
        async def invoke():
            response = await self.registration.adapter.generate(request)
            if not isinstance(response, ModelResponse):
                raise ModelAdapterRegistryError("provider adapter returned an invalid response")
            if response.provider_id != self.target.provider_id:
                raise ModelAdapterRegistryError("provider response identity does not match selected target")
            if response.model_id != self.target.model_id:
                raise ModelAdapterRegistryError("model response identity does not match selected target")
            return response

        def meter(response: ModelResponse):
            receipt = response.usage_receipt
            if not isinstance(receipt, ModelUsageReceipt):
                raise ValueError("provider did not return a typed ModelUsageReceipt")
            if receipt.provider_id != self.target.provider_id or receipt.model_id != self.target.model_id:
                raise ValueError("usage receipt identity does not match selected target")
            if receipt.currency != self.binding.currency:
                raise ValueError("usage receipt currency does not match reserved policy")
            return receipt.input_tokens + receipt.output_tokens, receipt.actual_cost

        reservation_id = "model-" + hashlib.sha256(self.idempotency_key.encode("utf-8")).hexdigest()[:40]
        execution = await self.provider_executor.execute_async(
            policy_id=self.binding.policy_id, business_id=self.business_id,
            provider_id=self.target.provider_id, service_id=self.binding.service_id,
            idempotency_key=self.idempotency_key, units=self.binding.reserved_units,
            reserved_cost=self.binding.reserved_cost, currency=self.binding.currency,
            occurred_at=datetime.now(timezone.utc), reservation_id=reservation_id,
            operation=invoke, usage_meter=meter,
        )
        receipt = execution.result.usage_receipt
        metadata = dict(execution.result.usage_metadata)
        metadata.update({
            "usage_reservation_id": execution.reservation.reservation_id,
            "usage_status": execution.settlement.status.value,
            "provider_request_id": receipt.provider_request_id,
            "provider_receipt_reference": receipt.receipt_reference,
            "actual_usage_units": execution.settlement.actual_units,
            "actual_cost": str(execution.settlement.actual_cost),
            "usage_currency": receipt.currency,
        })
        return replace(execution.result, usage_metadata=metadata)

class RoutedLLMRoleExecutor(AgentExecutor):
    """Resolve a route on every task and bind its selected target to one adapter."""

    def __init__(
        self, *, router: ConfiguredModelRouter,
        registry: ModelProviderAdapterRegistry,
        validator: StructuredOutputValidator,
        prompts: PromptRegistry,
        usage_guard=None,
        usage_bindings: Mapping[str, ModelUsageReservationBinding] | None = None,
    ) -> None:
        if (usage_guard is None) != (usage_bindings is None):
            raise ValueError("usage_guard and usage_bindings must be configured together")
        if usage_guard is not None and not callable(getattr(usage_guard, "is_policy_approved", None)):
            raise TypeError("usage_guard must expose Foundation-backed is_policy_approved")
        self.router = router
        self.registry = registry
        self.validator = validator
        self.prompts = prompts
        self.usage_guard = usage_guard
        self.usage_bindings = dict(usage_bindings or {})
        self.provider_executor = GovernedProviderExecutor(usage_guard) if usage_guard is not None else None

    async def run(self, context: AgentExecutionContext):
        prompt = self.prompts.get(context.role.role_id)
        try:
            classification = DataClassification(prompt.data_classification)
        except ValueError as exc:
            raise ModelAdapterRegistryError(
                "prompt data classification is not recognized by model routing"
            ) from exc

        targets = self.router.list_targets()
        approved_paid_ids: tuple[str, ...] = ()
        if self.usage_guard is None:
            available = self.registry.available_target_ids(targets)
        else:
            eligible_ids = []
            approved_paid = []
            for target in targets:
                binding = self.usage_bindings.get(target.target_id)
                if not target.enabled or binding is None:
                    continue
                try:
                    policy: ProviderUsagePolicy = self.usage_guard.get_policy(
                        binding.policy_id, business_id=context.task.scope.business_id,
                    )
                except Exception:
                    continue
                if policy.provider_id != target.provider_id or policy.service_id != binding.service_id or policy.currency != binding.currency:
                    continue
                if target.tier == ModelTier.PAID:
                    configured_route = self.router.get_route(context.role.role_id)
                    if target.target_id != configured_route.primary_target_id:
                        continue
                    if not policy.paid_usage_approved or binding.reserved_cost <= 0:
                        continue
                    if self.usage_guard.is_policy_approved(binding.policy_id, business_id=context.task.scope.business_id) is not True:
                        continue
                    approved_paid.append(target.target_id)
                elif policy.paid_usage_approved or binding.reserved_cost > 0:
                    continue
                eligible_ids.append(target.target_id)
            ready = set(self.registry.available_target_ids(targets, approved_paid_target_ids=approved_paid))
            available = tuple(sorted(set(eligible_ids) & ready))
            approved_paid_ids = tuple(approved_paid)
        selection: ModelSelection = self.router.select(
            context.role.role_id, data_classification=classification,
            available_target_ids=available,
            # Derived from a live Foundation verifier; never supplied by caller.
            paid_usage_approved=bool(approved_paid_ids),
        )
        registration = self.registry.resolve(selection.target)
        if self.provider_executor is None:
            bound_adapter = _TargetBoundAdapter(registration, selection.target)
        else:
            binding = self.usage_bindings[selection.target.target_id]
            key = context.task.idempotency_key + ":model"
            bound_adapter = _GovernedTargetBoundAdapter(
                registration=registration, target=selection.target,
                provider_executor=self.provider_executor, binding=binding,
                business_id=context.task.scope.business_id, idempotency_key=key,
            )
        executor = LLMRoleExecutor(bound_adapter, self.validator, self.prompts)
        result = await executor.run(context)
        metadata = dict(result.usage_metadata or {})
        metadata.update({
            "model_target_id": selection.target.target_id,
            "model_route_position": selection.route_position,
            "adapter_contract_version": registration.contract_version,
            "adapter_provider_id": registration.provider_id,
        })
        return replace(result, usage_metadata=metadata)


def build_governed_routed_model_executor(
    *, router: ConfiguredModelRouter, registry: ModelProviderAdapterRegistry,
    validator: StructuredOutputValidator, prompts: PromptRegistry,
    platform_runtime, usage_bindings: Mapping[str, ModelUsageReservationBinding],
) -> RoutedLLMRoleExecutor:
    """Compose TIA with PlatformRuntime.with_foundation's usage guard."""
    usage_guard = getattr(platform_runtime, "usage_guard", None)
    if getattr(platform_runtime, "foundation_usage_approval_bound", False) is not True:
        raise ValueError("PlatformRuntime must be composed through PlatformRuntime.with_foundation")
    if usage_guard is None or not callable(getattr(usage_guard, "is_policy_approved", None)):
        raise ValueError("a Foundation-backed PlatformRuntime usage guard is required")
    return RoutedLLMRoleExecutor(
        router=router, registry=registry, validator=validator, prompts=prompts,
        usage_guard=usage_guard, usage_bindings=usage_bindings,
    )
