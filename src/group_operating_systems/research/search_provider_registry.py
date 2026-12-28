"""Group-owned, readiness-gated registry for Research search adapters.

This is the D03 Research search capability registry, not the future Group-wide
provider lifecycle/catalog. Registration is metadata; it never activates a
provider or supplies credentials.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .search_provider import SearchProviderAdapter


class SearchProviderRegistryError(ValueError):
    """A search adapter is absent, incompatible or not eligible for resolution."""


class SearchProviderTemporarilyUnavailable(SearchProviderRegistryError):
    """An enabled, ready and conformant provider is known degraded/unhealthy before invocation."""


@dataclass(frozen=True, slots=True)
class SearchProviderRegistration:
    provider_id: str
    provider_version: str
    adapter: SearchProviderAdapter
    capabilities: frozenset[str]
    accepted_data_classifications: frozenset[str] = frozenset({"public"})
    enabled: bool = False
    ready: bool = False
    health: str = "unknown"
    conformance_passed: bool = False

    def __post_init__(self) -> None:
        for name in ("provider_id", "provider_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} must be non-empty text of at most 128 characters")
        for name in ("capabilities", "accepted_data_classifications"):
            values = getattr(self, name)
            if not isinstance(values, frozenset) or not values or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must be a non-empty immutable set of strings")
        if not all(isinstance(value, bool) for value in (
            self.enabled, self.ready, self.conformance_passed
        )):
            raise ValueError("provider lifecycle flags must be boolean")
        if self.health not in {"unknown", "healthy", "degraded", "unhealthy"}:
            raise ValueError("unsupported provider health state")
        if not callable(getattr(self.adapter, "search", None)):
            raise TypeError("search adapter must implement search(request)")
        if getattr(self.adapter, "provider_id", None) != self.provider_id:
            raise ValueError("adapter provider_id does not match its registration")
        if getattr(self.adapter, "provider_version", None) != self.provider_version:
            raise ValueError("adapter provider_version does not match its registration")


class ResearchSearchProviderRegistry:
    """Resolve only explicitly enabled, ready, healthy, conformant adapters."""

    def __init__(self, registrations: Iterable[SearchProviderRegistration] = ()) -> None:
        self._registrations: dict[tuple[str, str], SearchProviderRegistration] = {}
        for registration in registrations:
            self.register(registration)

    def register(self, registration: SearchProviderRegistration) -> None:
        if not isinstance(registration, SearchProviderRegistration):
            raise TypeError("registration must be a SearchProviderRegistration")
        key = (registration.provider_id, registration.provider_version)
        if key in self._registrations:
            raise SearchProviderRegistryError("search provider version is already registered")
        self._registrations[key] = registration

    def list_registrations(self) -> tuple[SearchProviderRegistration, ...]:
        return tuple(
            self._registrations[key]
            for key in sorted(self._registrations)
        )

    def resolve(
        self,
        *,
        provider_id: str,
        provider_version: str,
        required_capabilities: frozenset[str] = frozenset({"web_search"}),
        data_classification: str = "public",
    ) -> SearchProviderAdapter:
        registration = self._registrations.get((provider_id, provider_version))
        if registration is None:
            raise SearchProviderRegistryError("search provider or version is not registered")
        if not required_capabilities.issubset(registration.capabilities):
            raise SearchProviderRegistryError("search provider lacks required capabilities")
        if data_classification not in registration.accepted_data_classifications:
            raise SearchProviderRegistryError("search provider is not approved for this data classification")
        if not registration.enabled:
            raise SearchProviderRegistryError("search provider is disabled")
        if not registration.ready:
            raise SearchProviderRegistryError("search provider is not positively ready")
        if not registration.conformance_passed:
            raise SearchProviderRegistryError("search provider has not passed contract conformance")
        if registration.health in {"degraded", "unhealthy"}:
            raise SearchProviderTemporarilyUnavailable(
                "search provider is enabled and conformant but its current health is degraded/unhealthy"
            )
        if registration.health != "healthy":
            raise SearchProviderRegistryError("search provider health is unknown; failover is not authorized")
        return registration.adapter
