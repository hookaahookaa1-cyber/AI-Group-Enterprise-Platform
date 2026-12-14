"""Foundation-gated JIT secret resolution for TIA model provider adapters.

Logical secret aliases are resolved only at adapter invocation time. Secret
material is passed to the provider adapter as a separate argument and is never
added to ModelRequest, task state, prompt payloads or model output metadata.
"""
from __future__ import annotations

from typing import Protocol

from group_foundation.secrets import SecretMaterial
from .execution import AgentExecutionContext
from .model_runtime import (
    ModelCancellationAcknowledgement,
    ModelExecutionTargetBinding,
    ModelRequest,
    ModelResponse,
)
from .secret_gateway import TIAFoundationSecretGateway


class ModelSecretResolutionError(RuntimeError):
    """A model attempt cannot obtain its exact, authorized provider secret."""


class SecretAwareProviderAdapter(Protocol):
    async def assert_target(self, binding: ModelExecutionTargetBinding) -> bool: ...

    async def generate_with_secret(
        self, request: ModelRequest, *, secret_material: SecretMaterial,
    ) -> ModelResponse: ...

    async def cancel(self, attempt_id: str) -> ModelCancellationAcknowledgement: ...


class FoundationJITModelAdapter:
    """Adapter decorator that resolves the configured logical secret alias JIT.

    The wrapped provider adapter receives SecretMaterial separately from the
    request. It is responsible for using the bytes only for its provider
    transport and must not retain or log them.
    """

    def __init__(
        self,
        adapter: SecretAwareProviderAdapter,
        secret_gateway: TIAFoundationSecretGateway,
    ) -> None:
        if adapter is None or secret_gateway is None:
            raise ValueError("A provider adapter and Foundation secret gateway are required")
        for name in ("assert_target", "generate_with_secret", "cancel"):
            if not callable(getattr(adapter, name, None)):
                raise TypeError(f"provider adapter must implement {name}")
        if not callable(getattr(secret_gateway, "retrieve_for_adapter", None)):
            raise TypeError("a TIAFoundationSecretGateway is required")
        self._adapter = adapter
        self._secret_gateway = secret_gateway

    async def assert_target(self, binding: ModelExecutionTargetBinding) -> bool:
        if not isinstance(binding, ModelExecutionTargetBinding):
            return False
        if (
            not binding.secret_reference_id or not binding.quota_scope_id
            or not binding.api_surface or not binding.requesting_business_id
        ):
            return False
        return await self._adapter.assert_target(binding)

    async def generate(
        self, request: ModelRequest, *, execution_context: AgentExecutionContext,
    ) -> ModelResponse:
        if not isinstance(request, ModelRequest):
            raise ModelSecretResolutionError("a typed model request is required")
        if not isinstance(execution_context, AgentExecutionContext):
            raise ModelSecretResolutionError("a trusted TIA execution context is required")
        binding = request.target_binding
        if not isinstance(binding, ModelExecutionTargetBinding):
            raise ModelSecretResolutionError("an immutable provider execution binding is required")
        if not request.attempt_id:
            raise ModelSecretResolutionError("a persisted model invocation attempt is required")
        if not binding.secret_reference_id:
            raise ModelSecretResolutionError("a registered logical secret reference is required")
        business_id = execution_context.task.scope.business_id
        if not isinstance(business_id, str) or not business_id.strip():
            raise ModelSecretResolutionError("an exact Business scope is required")
        if binding.requesting_business_id != business_id:
            raise ModelSecretResolutionError("model attempt Business identity does not match trusted execution scope")

        material = await self._secret_gateway.retrieve_for_adapter(
            execution_context, binding.secret_reference_id,
        )
        if not isinstance(material, SecretMaterial):
            raise ModelSecretResolutionError("Foundation secret gateway returned invalid material")
        if material.scope_key != f"business:{business_id}":
            raise ModelSecretResolutionError("Foundation secret gateway returned material for a different scope")
        return await self._adapter.generate_with_secret(
            request, secret_material=material,
        )

    async def cancel(self, attempt_id: str) -> ModelCancellationAcknowledgement:
        return await self._adapter.cancel(attempt_id)
