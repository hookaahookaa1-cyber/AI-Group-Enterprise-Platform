"""Versioned, readiness-gated registry for TIA provider adapters.

Registration is metadata, not authorization or proof of operational readiness.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping


class ProviderKind(str, Enum):
    DISCOVERY = "discovery"
    WEBSITE_INSPECTION = "website_inspection"


class ProviderRegistryError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ProviderContract:
    kind: ProviderKind
    contract_version: str
    capabilities: frozenset[str]
    accepted_data_classifications: frozenset[str]

    def __post_init__(self) -> None:
        if not self.contract_version.strip():
            raise ValueError("contract_version is required")
        if not self.capabilities or any(not item.strip() for item in self.capabilities):
            raise ValueError("at least one non-empty capability is required")
        if not self.accepted_data_classifications:
            raise ValueError("accepted data classifications are required")


@dataclass(frozen=True, slots=True)
class ProviderRegistration:
    provider_id: str
    contract: ProviderContract
    adapter: Any
    enabled: bool = False
    ready: bool = False
    health: str = "unknown"
    conformance_passed: bool = False

    def __post_init__(self) -> None:
        if not self.provider_id.strip():
            raise ValueError("provider_id is required")
        if self.health not in {"unknown", "healthy", "degraded", "unhealthy"}:
            raise ValueError("unsupported provider health state")


class TIAProviderRegistry:
    """Resolve only explicitly enabled, ready and conformant compatible adapters."""

    def __init__(self) -> None:
        self._registrations: dict[tuple[ProviderKind, str, str], ProviderRegistration] = {}

    def register(self, registration: ProviderRegistration) -> None:
        key = (registration.contract.kind, registration.provider_id,
               registration.contract.contract_version)
        if key in self._registrations:
            raise ProviderRegistryError("provider contract registration already exists")
        self._registrations[key] = registration

    def list_registrations(self) -> tuple[ProviderRegistration, ...]:
        return tuple(self._registrations[key] for key in sorted(
            self._registrations, key=lambda item: (item[0].value, item[1], item[2]),
        ))

    def resolve(
        self, *, kind: ProviderKind, provider_id: str, contract_version: str,
        required_capabilities: frozenset[str], data_classification: str,
    ) -> ProviderRegistration:
        key = (kind, provider_id, contract_version)
        registration = self._registrations.get(key)
        if registration is None:
            raise ProviderRegistryError("provider or contract version is not registered")
        contract = registration.contract
        if not required_capabilities.issubset(contract.capabilities):
            raise ProviderRegistryError("provider lacks required capabilities")
        if data_classification not in contract.accepted_data_classifications:
            raise ProviderRegistryError("provider is not approved for this data classification")
        if not registration.enabled:
            raise ProviderRegistryError("provider is disabled")
        if not registration.ready or registration.health != "healthy":
            raise ProviderRegistryError("provider is not positively ready and healthy")
        if not registration.conformance_passed:
            raise ProviderRegistryError("provider has not passed contract conformance")
        return registration
