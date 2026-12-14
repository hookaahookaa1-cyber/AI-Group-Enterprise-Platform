"""Configuration-driven model routing with fail-closed data and spend controls.

This module deliberately contains no provider SDKs, credentials, network calls,
or UI concerns. The admin surface can edit validated target and route records;
agents resolve a workload key and remain independent of vendor/model names.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping, Sequence


class ModelRoutingError(RuntimeError):
    """Base error for invalid or unavailable model routing."""


class ModelRouteNotFound(ModelRoutingError):
    pass


class NoEligibleModel(ModelRoutingError):
    pass


class ModelTier(str, Enum):
    LOCAL = "local"
    FREE = "free"
    PAID = "paid"


class DataClassification(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    BUSINESS_CONFIDENTIAL = "business_confidential"
    RESTRICTED = "restricted"


@dataclass(frozen=True, slots=True)
class ModelTarget:
    target_id: str
    provider_id: str
    model_id: str
    tier: ModelTier
    allowed_classifications: tuple[DataClassification, ...]
    enabled: bool = True
    adapter_contract_version: str = "1.0.0"
    provider_account_id: str | None = None
    provider_project_id: str | None = None
    quota_scope_id: str | None = None
    api_surface: str | None = None
    secret_reference_id: str | None = None

    def __post_init__(self) -> None:
        for name, value in (("target_id", self.target_id), ("provider_id", self.provider_id), ("model_id", self.model_id)):
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} must be non-empty text <=128 characters")
        if not isinstance(self.tier, ModelTier):
            raise ValueError("tier must be a ModelTier")
        if not isinstance(self.enabled, bool):
            raise ValueError("enabled must be boolean")
        if not isinstance(self.adapter_contract_version, str) or not self.adapter_contract_version.strip() or len(self.adapter_contract_version) > 32:
            raise ValueError("adapter_contract_version must be non-empty text <=32 characters")
        provider_identity = (
            self.provider_account_id, self.provider_project_id, self.quota_scope_id,
            self.api_surface, self.secret_reference_id,
        )
        if any(value is not None for value in provider_identity):
            names = (
                "provider_account_id", "provider_project_id", "quota_scope_id",
                "api_surface", "secret_reference_id",
            )
            for name, value in zip(names, provider_identity):
                if value is not None and (
                    not isinstance(value, str) or not value.strip() or len(value) > 160
                ):
                    raise ValueError(f"{name} must be non-empty text <=160 characters when provided")
            if not all((self.quota_scope_id, self.api_surface, self.secret_reference_id)):
                raise ValueError("quota_scope_id, api_surface and secret_reference_id are required together")
        classifications = tuple(self.allowed_classifications)
        if not classifications or any(not isinstance(item, DataClassification) for item in classifications):
            raise ValueError("at least one valid data classification is required")
        if len(set(classifications)) != len(classifications):
            raise ValueError("data classifications must be unique")
        if self.tier == ModelTier.FREE and any(
            item in {DataClassification.BUSINESS_CONFIDENTIAL, DataClassification.RESTRICTED}
            for item in classifications
        ):
            raise ValueError("free-tier targets cannot be approved for confidential or restricted data")
        object.__setattr__(self, "allowed_classifications", classifications)

    @property
    def has_provider_execution_identity(self) -> bool:
        return all((self.quota_scope_id, self.api_surface, self.secret_reference_id))


@dataclass(frozen=True, slots=True)
class ModelRoute:
    workload_id: str
    primary_target_id: str
    fallback_target_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.workload_id.strip() or not self.primary_target_id.strip():
            raise ValueError("workload and primary target identifiers are required")
        fallbacks = tuple(self.fallback_target_ids)
        if any(not isinstance(item, str) or not item.strip() for item in fallbacks):
            raise ValueError("fallback target identifiers must be non-empty")
        if self.primary_target_id in fallbacks or len(set(fallbacks)) != len(fallbacks):
            raise ValueError("route targets must be unique")
        object.__setattr__(self, "fallback_target_ids", fallbacks)


@dataclass(frozen=True, slots=True)
class ModelSelection:
    workload_id: str
    target: ModelTarget
    route_position: int


class ConfiguredModelRouter:
    """Resolve a configured primary/fallback chain without implicit paid escalation."""

    def __init__(self, *, targets: Sequence[ModelTarget], routes: Sequence[ModelRoute]):
        target_map = {item.target_id: item for item in targets}
        route_map = {item.workload_id: item for item in routes}
        if len(target_map) != len(targets) or len(route_map) != len(routes):
            raise ValueError("target IDs and workload route IDs must be unique")
        for route in route_map.values():
            for target_id in (route.primary_target_id, *route.fallback_target_ids):
                if target_id not in target_map:
                    raise ValueError(f"route references unknown target: {target_id}")
        self._targets: Mapping[str, ModelTarget] = MappingProxyType(target_map)
        self._routes: Mapping[str, ModelRoute] = MappingProxyType(route_map)

    def select(
        self,
        workload_id: str,
        *,
        data_classification: DataClassification,
        available_target_ids: Sequence[str],
    ) -> ModelSelection:
        if not isinstance(data_classification, DataClassification):
            raise ValueError("data_classification must be a DataClassification")
        route = self._routes.get(workload_id)
        if route is None:
            raise ModelRouteNotFound(workload_id)
        available = frozenset(available_target_ids)
        ordered = (route.primary_target_id, *route.fallback_target_ids)
        for position, target_id in enumerate(ordered):
            target = self._targets[target_id]
            if not target.enabled or target_id not in available:
                continue
            if data_classification not in target.allowed_classifications:
                continue
            if target.tier == ModelTier.PAID:
                continue
            return ModelSelection(workload_id, target, position)
        raise NoEligibleModel(
            "no configured route target is available and eligible for this data classification and spend policy"
        )

    def get_route(self, workload_id: str) -> ModelRoute:
        try:
            return self._routes[workload_id]
        except KeyError as exc:
            raise ModelRouteNotFound(workload_id) from exc

    def list_routes(self) -> tuple[ModelRoute, ...]:
        return tuple(self._routes[key] for key in sorted(self._routes))

    def list_targets(self) -> tuple[ModelTarget, ...]:
        return tuple(self._targets[key] for key in sorted(self._targets))
