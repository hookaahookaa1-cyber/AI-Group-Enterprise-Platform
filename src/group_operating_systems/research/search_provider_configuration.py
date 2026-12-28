"""Explicit deployment factory for the approved Group Search providers.

This module wires provider-neutral registry entries to the You.com and Exa Lite
adapters. It never provisions accounts, reads environment variables, stores
credentials, performs network calls, or activates a provider by default.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .exa_search_provider import (
    EXA_PROVIDER_ID,
    EXA_PROVIDER_VERSION,
    ExaSearchProviderAdapter,
)
from .search_provider_registry import (
    ResearchSearchProviderRegistry,
    SearchProviderRegistration,
)
from .you_search_provider import (
    YOU_PROVIDER_ID,
    YOU_PROVIDER_VERSION,
    YouSearchProviderAdapter,
)


def _unconfigured_secret() -> str:
    """Fail at invocation time when a disabled provider has no injected secret."""
    return ""


@dataclass(frozen=True, slots=True)
class SearchProviderDeploymentState:
    """Deployment-supplied readiness state; defaults are deliberately disabled."""

    enabled: bool = False
    ready: bool = False
    health: str = "unknown"
    conformance_passed: bool = False

    def __post_init__(self) -> None:
        if not all(isinstance(value, bool) for value in (
            self.enabled, self.ready, self.conformance_passed,
        )):
            raise ValueError("provider deployment flags must be boolean")
        if self.health not in {"unknown", "healthy", "degraded", "unhealthy"}:
            raise ValueError("unsupported provider health state")
        if self.enabled and not (self.ready and self.health == "healthy" and self.conformance_passed):
            raise ValueError(
                "an enabled provider must be positively ready, healthy and contract-conformant"
            )


@dataclass(frozen=True, slots=True)
class SearchProviderRegistryBundle:
    """Exact registry and immutable adapter identities for dual-provider composition."""

    registry: ResearchSearchProviderRegistry
    primary_provider_id: str = YOU_PROVIDER_ID
    primary_provider_version: str = YOU_PROVIDER_VERSION
    fallback_provider_id: str = EXA_PROVIDER_ID
    fallback_provider_version: str = EXA_PROVIDER_VERSION


def build_default_search_provider_registry(
    *,
    you_api_key_provider: Callable[[], str] | None = None,
    exa_api_key_provider: Callable[[], str] | None = None,
    you_state: SearchProviderDeploymentState = SearchProviderDeploymentState(),
    exa_state: SearchProviderDeploymentState = SearchProviderDeploymentState(),
) -> SearchProviderRegistryBundle:
    """Compose You.com Primary and Exa Lite fallback without activating either.

    Secret providers are lazy callables supplied by the deployment secret
    manager. This factory never invokes them. A live-enabled registration
    requires a callable for its exact provider; the adapter validates the
    returned secret at invocation. Each runtime must still be composed with
    its own usage profile, disclosure/classification resolver and receipt
    verifier through GovernedResearchSearchRuntime.
    """
    if not isinstance(you_state, SearchProviderDeploymentState):
        raise TypeError("you_state must be SearchProviderDeploymentState")
    if not isinstance(exa_state, SearchProviderDeploymentState):
        raise TypeError("exa_state must be SearchProviderDeploymentState")
    for provider_id, state, secret_provider in (
        (YOU_PROVIDER_ID, you_state, you_api_key_provider),
        (EXA_PROVIDER_ID, exa_state, exa_api_key_provider),
    ):
        if state.enabled and not callable(secret_provider):
            raise ValueError(f"enabled {provider_id} requires a deployment-injected secret provider")
        if secret_provider is not None and not callable(secret_provider):
            raise TypeError(f"{provider_id} secret provider must be callable")

    you_adapter = YouSearchProviderAdapter(
        api_key_provider=you_api_key_provider or _unconfigured_secret,
        enabled=you_state.enabled,
    )
    exa_adapter = ExaSearchProviderAdapter(
        api_key_provider=exa_api_key_provider or _unconfigured_secret,
        enabled=exa_state.enabled,
    )
    registry = ResearchSearchProviderRegistry((
        SearchProviderRegistration(
            provider_id=YOU_PROVIDER_ID,
            provider_version=YOU_PROVIDER_VERSION,
            adapter=you_adapter,
            capabilities=frozenset({"web_search"}),
            accepted_data_classifications=frozenset({"public"}),
            enabled=you_state.enabled,
            ready=you_state.ready,
            health=you_state.health,
            conformance_passed=you_state.conformance_passed,
        ),
        SearchProviderRegistration(
            provider_id=EXA_PROVIDER_ID,
            provider_version=EXA_PROVIDER_VERSION,
            adapter=exa_adapter,
            capabilities=frozenset({"web_search"}),
            accepted_data_classifications=frozenset({"public"}),
            enabled=exa_state.enabled,
            ready=exa_state.ready,
            health=exa_state.health,
            conformance_passed=exa_state.conformance_passed,
        ),
    ))
    return SearchProviderRegistryBundle(registry=registry)
