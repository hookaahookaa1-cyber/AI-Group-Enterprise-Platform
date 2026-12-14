"""Composition helper for registering the Gemini adapter in the existing TIA registry.

This module creates no registry, secret store, router, quota ledger or runtime.
The caller supplies the already-governed Foundation secret gateway, transport,
and an explicit provider-readiness decision.
"""
from __future__ import annotations

from typing import Callable

from .gemini_model_adapter import (
    GEMINI_FREE_MODEL_IDS,
    GEMINI_PROVIDER_ID,
    GeminiHttpTransport,
    GeminiInteractionsAdapter,
)
from .model_provider_registry import ModelAdapterRegistration
from .model_secret_adapter import FoundationJITModelAdapter


def build_gemini_interactions_registration(
    *,
    transport: GeminiHttpTransport,
    secret_gateway,
    readiness_check: Callable[[], bool],
    contract_version: str = "1.0.0",
) -> ModelAdapterRegistration:
    """Build one registration for the existing ModelProviderAdapterRegistry.

    Readiness is deliberately supplied by the deployment composition. This
    helper does not probe Google, retrieve secrets, infer quota availability,
    or enable a ModelTarget. The readiness callback must remain false until the
    exact project/model/quota and Business-scoped logical secret grant are
    approved and configured.
    """
    if not callable(readiness_check):
        raise TypeError("an explicit provider readiness check is required")
    if not isinstance(contract_version, str) or not contract_version.strip():
        raise ValueError("a provider adapter contract version is required")
    provider_adapter = GeminiInteractionsAdapter(transport)
    foundation_jit_adapter = FoundationJITModelAdapter(provider_adapter, secret_gateway)
    return ModelAdapterRegistration(
        provider_id=GEMINI_PROVIDER_ID,
        contract_version=contract_version,
        adapter=foundation_jit_adapter,
        supported_model_ids=GEMINI_FREE_MODEL_IDS,
        capabilities=("structured_output",),
        readiness_check=readiness_check,
    )
