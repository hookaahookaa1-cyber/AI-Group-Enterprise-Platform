"""Versioned, provider-neutral adapter registry for TIA model routing.

This increment supports deterministic local/free adapters only. Paid targets are
intentionally excluded until Issue #455 defines and implements verifiable
provider-receipt authenticity and production-grade approval/persistence controls.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Callable, Mapping, Sequence

from .execution import AgentExecutionContext, AgentExecutor
from .model_routing import ConfiguredModelRouter, DataClassification, ModelSelection, ModelTarget, ModelTier
from .model_runtime import LLMRoleExecutor, ModelAdapter, ModelRequest, ModelResponse, PromptRegistry, StructuredOutputValidator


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
        for name, value in (("provider_id", self.provider_id), ("contract_version", self.contract_version)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        models, capabilities = tuple(self.supported_model_ids), tuple(self.capabilities)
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
        self._registrations: Mapping[tuple[str, str], ModelAdapterRegistration] = MappingProxyType({
            (item.provider_id, item.contract_version): item for item in items
        })

    def resolve(self, target: ModelTarget) -> ModelAdapterRegistration:
        registration = self._registrations.get((target.provider_id, target.adapter_contract_version))
        if registration is None:
            raise ModelAdapterRegistryError("selected provider has no adapter registered for the required contract version")
        if target.model_id not in registration.supported_model_ids:
            raise ModelAdapterRegistryError("selected model is not declared by the registered provider adapter")
        if "structured_output" not in registration.capabilities:
            raise ModelAdapterRegistryError("registered provider adapter lacks required structured_output capability")
        return registration

    def available_target_ids(self, targets: Sequence[ModelTarget]) -> tuple[str, ...]:
        available = []
        for target in targets:
            # Paid execution is blocked until provider receipts can be authenticated.
            if not target.enabled or target.tier == ModelTier.PAID:
                continue
            try:
                registration = self.resolve(target)
                if registration.readiness_check is None or registration.readiness_check() is not True:
                    continue
            except Exception:
                continue
            available.append(target.target_id)
        return tuple(sorted(available))

    def with_registration(self, registration: ModelAdapterRegistration) -> "ModelProviderAdapterRegistry":
        items = [item for key, item in self._registrations.items()
                 if key != (registration.provider_id, registration.contract_version)]
        items.append(registration)
        return ModelProviderAdapterRegistry(items)


class _TargetBoundAdapter:
    def __init__(self, registration: ModelAdapterRegistration, target: ModelTarget):
        self._registration, self._target = registration, target

    async def generate(self, request: ModelRequest) -> ModelResponse:
        response = await self._registration.adapter.generate(request)
        if not isinstance(response, ModelResponse):
            raise ModelAdapterRegistryError("provider adapter returned an invalid response")
        if response.provider_id != self._target.provider_id:
            raise ModelAdapterRegistryError("provider response identity does not match selected target")
        if response.model_id != self._target.model_id:
            raise ModelAdapterRegistryError("model response identity does not match selected target")
        return response


class RoutedLLMRoleExecutor(AgentExecutor):
    """Resolve the configured route per task and bind it to one registered adapter."""

    def __init__(self, *, router: ConfiguredModelRouter, registry: ModelProviderAdapterRegistry,
                 validator: StructuredOutputValidator, prompts: PromptRegistry):
        self.router, self.registry = router, registry
        self.validator, self.prompts = validator, prompts

    async def run(self, context: AgentExecutionContext):
        prompt = self.prompts.get(context.role.role_id)
        try:
            classification = DataClassification(prompt.data_classification)
        except ValueError as exc:
            raise ModelAdapterRegistryError("prompt data classification is not recognized by model routing") from exc
        targets = self.router.list_targets()
        available = self.registry.available_target_ids(targets)
        selection: ModelSelection = self.router.select(
            context.role.role_id, data_classification=classification,
            available_target_ids=available, paid_usage_approved=False,
        )
        registration = self.registry.resolve(selection.target)
        adapter = _TargetBoundAdapter(registration, selection.target)
        result = await LLMRoleExecutor(adapter, self.validator, self.prompts).run(context)
        metadata = dict(result.usage_metadata or {})
        metadata.update({
            "model_target_id": selection.target.target_id,
            "model_route_position": selection.route_position,
            "adapter_contract_version": registration.contract_version,
            "adapter_provider_id": registration.provider_id,
        })
        return replace(result, usage_metadata=metadata)
