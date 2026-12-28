import pytest

from group_operating_systems.research.exa_search_provider import ExaSearchProviderAdapter
from group_operating_systems.research.search_provider_registry import SearchProviderRegistryError
from group_operating_systems.research.search_provider_configuration import (
    SearchProviderDeploymentState,
    build_default_search_provider_registry,
)
from group_operating_systems.research.you_search_provider import YouSearchProviderAdapter


def test_default_dual_provider_bundle_registers_both_disabled_without_secret_access():
    calls = []

    bundle = build_default_search_provider_registry(
        you_api_key_provider=lambda: calls.append("you") or "unused",
        exa_api_key_provider=lambda: calls.append("exa") or "unused",
    )

    registrations = bundle.registry.list_registrations()
    assert [(item.provider_id, item.provider_version) for item in registrations] == [
        ("exa", "exa-search-lite-v1"),
        ("you.com", "you-web-search-v1"),
    ]
    assert all(item.enabled is False for item in registrations)
    assert all(item.ready is False for item in registrations)
    assert all(item.health == "unknown" for item in registrations)
    assert all(item.conformance_passed is False for item in registrations)
    assert calls == []
    with pytest.raises(SearchProviderRegistryError, match="disabled"):
        bundle.registry.resolve(provider_id="you.com", provider_version="you-web-search-v1")
    with pytest.raises(SearchProviderRegistryError, match="disabled"):
        bundle.registry.resolve(provider_id="exa", provider_version="exa-search-lite-v1")


def test_explicit_ready_conformant_states_resolve_exact_adapters_without_calling_secrets():
    calls = []

    bundle = build_default_search_provider_registry(
        you_api_key_provider=lambda: calls.append("you") or "secret",
        exa_api_key_provider=lambda: calls.append("exa") or "secret",
        you_state=SearchProviderDeploymentState(
            enabled=True, ready=True, health="healthy", conformance_passed=True,
        ),
        exa_state=SearchProviderDeploymentState(
            enabled=True, ready=True, health="healthy", conformance_passed=True,
        ),
    )

    you = bundle.registry.resolve(
        provider_id=bundle.primary_provider_id,
        provider_version=bundle.primary_provider_version,
    )
    exa = bundle.registry.resolve(
        provider_id=bundle.fallback_provider_id,
        provider_version=bundle.fallback_provider_version,
    )
    assert isinstance(you, YouSearchProviderAdapter)
    assert isinstance(exa, ExaSearchProviderAdapter)
    assert calls == []


def test_enabled_provider_requires_lazy_secret_provider():
    with pytest.raises(ValueError, match="requires a deployment-injected secret provider"):
        build_default_search_provider_registry(
            you_state=SearchProviderDeploymentState(
                enabled=True, ready=True, health="healthy", conformance_passed=True,
            ),
        )


@pytest.mark.parametrize(
    "state",
    [
        SearchProviderDeploymentState(enabled=True, ready=False, health="healthy", conformance_passed=True),
        SearchProviderDeploymentState(enabled=True, ready=True, health="unknown", conformance_passed=True),
        SearchProviderDeploymentState(enabled=True, ready=True, health="healthy", conformance_passed=False),
    ],
)
def test_enabled_provider_rejects_incomplete_readiness(state):
    with pytest.raises(ValueError, match="positively ready"):
        build_default_search_provider_registry(
            you_api_key_provider=lambda: "secret",
            you_state=state,
        )
