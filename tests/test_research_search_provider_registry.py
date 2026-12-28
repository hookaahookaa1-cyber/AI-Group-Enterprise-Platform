"""Conformance tests for the Group-owned Research search provider registry."""
import pytest

from group_operating_systems.research.search_provider_registry import (
    ResearchSearchProviderRegistry,
    SearchProviderRegistration,
    SearchProviderRegistryError,
    SearchProviderTemporarilyUnavailable,
)


class FakeAdapter:
    provider_id = "fixture-search"
    provider_version = "1.2"

    def search(self, request):
        raise AssertionError("registry tests must not invoke providers")


def registration(**overrides):
    values = dict(
        provider_id="fixture-search",
        provider_version="1.2",
        adapter=FakeAdapter(),
        capabilities=frozenset({"web_search", "multi_language"}),
        accepted_data_classifications=frozenset({"public"}),
        enabled=False,
        ready=False,
        health="unknown",
        conformance_passed=False,
    )
    values.update(overrides)
    return SearchProviderRegistration(**values)


def test_registration_is_metadata_and_does_not_imply_activation():
    registry = ResearchSearchProviderRegistry((registration(),))
    assert len(registry.list_registrations()) == 1
    with pytest.raises(SearchProviderRegistryError, match="disabled"):
        registry.resolve(provider_id="fixture-search", provider_version="1.2")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"ready": True, "health": "healthy", "conformance_passed": True}, "disabled"),
        ({"enabled": True, "health": "healthy", "conformance_passed": True}, "not positively ready"),
        ({"enabled": True, "ready": True, "health": "healthy"}, "not passed contract"),
    ],
)
def test_resolve_fails_closed_for_non_active_lifecycle_states(changes, message):
    registry = ResearchSearchProviderRegistry((registration(**changes),))
    with pytest.raises(SearchProviderRegistryError, match=message):
        registry.resolve(provider_id="fixture-search", provider_version="1.2")




def test_enabled_ready_conformant_but_degraded_or_unhealthy_provider_is_temporarily_unavailable():
    for health in ("degraded", "unhealthy"):
        registry = ResearchSearchProviderRegistry((registration(
            enabled=True, ready=True, health=health, conformance_passed=True,
        ),))
        with pytest.raises(SearchProviderTemporarilyUnavailable):
            registry.resolve(provider_id="fixture-search", provider_version="1.2")


def test_unknown_health_is_not_treated_as_a_safe_failover_signal():
    registry = ResearchSearchProviderRegistry((registration(
        enabled=True, ready=True, health="unknown", conformance_passed=True,
    ),))
    with pytest.raises(SearchProviderRegistryError, match="health is unknown"):
        registry.resolve(provider_id="fixture-search", provider_version="1.2")


def test_resolve_requires_capability_and_data_classification():
    registry = ResearchSearchProviderRegistry((registration(
        enabled=True, ready=True, health="healthy", conformance_passed=True,
    ),))
    with pytest.raises(SearchProviderRegistryError, match="lacks required capabilities"):
        registry.resolve(
            provider_id="fixture-search", provider_version="1.2",
            required_capabilities=frozenset({"web_search", "site_crawl"}),
        )
    with pytest.raises(SearchProviderRegistryError, match="not approved for this data classification"):
        registry.resolve(
            provider_id="fixture-search", provider_version="1.2",
            data_classification="confidential",
        )
    adapter = registry.resolve(provider_id="fixture-search", provider_version="1.2")
    assert adapter.provider_id == "fixture-search"


def test_registry_rejects_duplicate_and_mismatched_adapter_identity():
    registry = ResearchSearchProviderRegistry((registration(),))
    with pytest.raises(SearchProviderRegistryError, match="already registered"):
        registry.register(registration())
    class WrongAdapter(FakeAdapter):
        provider_id = "wrong"
    with pytest.raises(ValueError, match="does not match"):
        registration(adapter=WrongAdapter())


def test_registry_rejects_unknown_provider_version():
    registry = ResearchSearchProviderRegistry((registration(),))
    with pytest.raises(SearchProviderRegistryError, match="not registered"):
        registry.resolve(provider_id="fixture-search", provider_version="9.9")
