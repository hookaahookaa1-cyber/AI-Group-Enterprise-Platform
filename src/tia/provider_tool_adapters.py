"""ToolBroker adapters for versioned TIA Discovery and Website providers.

Provider implementations remain synchronous domain ports. These wrappers
confine their invocation to the async ToolBroker boundary and serialize only
typed, scope-bound task inputs and provenance-bearing outputs.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Mapping

from typing import TYPE_CHECKING

from tia.provider_registry import (
    ProviderKind, ProviderRegistration, TIAProviderRegistry,
)

if TYPE_CHECKING:
    from tia.companies.models import CounterpartyProfile
    from tia.requests.models import TradeRequest
    from tia.agents.tool_broker import ToolAdapter


class GovernedProviderAdapterError(RuntimeError):
    """A provider did not satisfy its registered typed contract."""


def provider_tool_id(registration: ProviderRegistration) -> str:
    return (
        f"tia.provider.{registration.contract.kind.value}:"
        f"{registration.provider_id}@{registration.contract.contract_version}"
    )


def build_provider_tool_bindings(
    registry: TIAProviderRegistry,
) -> tuple[tuple[ToolSpec, ...], Mapping[str, ToolAdapter]]:
    """Create immutable ToolBroker declarations for all registered providers.

    Registration does not imply readiness: ToolBroker may contain disabled or
    unready bindings, but execution services resolve readiness before invoking.
    """
    from tia.agents.tool_broker import ToolEffect, ToolSpec

    specs: list[ToolSpec] = []
    adapters: dict[str, ToolAdapter] = {}
    for registration in registry.list_registrations():
        tool_id = provider_tool_id(registration)
        if getattr(registration.adapter, "provider_id", None) != registration.provider_id:
            raise ValueError("Provider adapter identity does not match its registry provider_id")
        if getattr(registration.adapter, "contract_version", None) != registration.contract.contract_version:
            raise ValueError("Provider adapter contract version does not match its registry registration")
        if registration.contract.kind == ProviderKind.DISCOVERY:
            if not callable(getattr(registration.adapter, "discover", None)):
                raise ValueError("Discovery provider does not implement discover(request)")
            spec = ToolSpec(
                tool_id=tool_id,
                capability="approved_source.search",
                input_contract="TIA.DiscoveryRequest.v1",
                output_contract="TIA.CandidateSeedSet.v1",
                effect=ToolEffect.READ_ONLY,
            )
            adapters[tool_id] = _DiscoveryToolAdapter(registration, spec)
        elif registration.contract.kind == ProviderKind.WEBSITE_INSPECTION:
            if not callable(getattr(registration.adapter, "inspect", None)):
                raise ValueError("Website provider does not implement inspect(url)")
            spec = ToolSpec(
                tool_id=tool_id,
                capability="public_page.inspect",
                input_contract="TIA.WebsiteInspectionRequest.v1",
                output_contract="TIA.WebsiteInspectionResult.v1",
                effect=ToolEffect.READ_ONLY,
            )
            adapters[tool_id] = _WebsiteInspectionToolAdapter(registration, spec)
        else:
            raise ValueError("Unsupported TIA provider kind")
        specs.append(spec)
    return tuple(specs), adapters


@dataclass(frozen=True, slots=True)
class PublicDiscoveryProfile:
    """Minimal explicitly task-approved public search terms; no private request fields."""
    search_terms: str
    target_countries: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.search_terms, str) or not self.search_terms.strip() or len(self.search_terms) > 1000:
            raise ValueError("public search terms must be non-empty and bounded")
        if len(self.target_countries) > 50 or any(
            not isinstance(item, str) or not item.strip() or len(item) > 100
            for item in self.target_countries
        ):
            raise ValueError("public target countries must be bounded non-empty strings")


def _public_discovery_profile_from_payload(payload: Mapping[str, object]) -> PublicDiscoveryProfile:
    try:
        return PublicDiscoveryProfile(
            search_terms=payload["search_terms"],
            target_countries=tuple(payload["target_countries"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise GovernedProviderAdapterError("Payload does not match TIA.PublicDiscoveryProfile.v1") from exc


def serialize_public_discovery_profile(profile: PublicDiscoveryProfile) -> dict[str, object]:
    return {
        "search_terms": profile.search_terms,
        "target_countries": list(profile.target_countries),
    }


def _website_url_from_payload(payload: Mapping[str, object]) -> str:
    value = payload.get("website_url")
    if not isinstance(value, str) or not value.startswith(("https://", "http://")) or len(value) > 2048:
        raise GovernedProviderAdapterError("Payload must contain one bounded public HTTP(S) website URL")
    return value


def serialize_website_url(url: str) -> dict[str, object]:
    return {"website_url": url}


def _assert_provider_eligible(registration: ProviderRegistration, required_capability: str) -> None:
    if not registration.enabled or not registration.ready or registration.health != "healthy":
        raise GovernedProviderAdapterError("Provider is not enabled, ready and healthy")
    if not registration.conformance_passed:
        raise GovernedProviderAdapterError("Provider has not passed contract conformance")
    if required_capability not in registration.contract.capabilities:
        raise GovernedProviderAdapterError("Provider registration lacks the required capability")
    if "public" not in registration.contract.accepted_data_classifications:
        raise GovernedProviderAdapterError("Provider is not approved for public-only TIA inputs")
    if getattr(registration.adapter, "provider_id", None) != registration.provider_id:
        raise GovernedProviderAdapterError("Provider adapter identity does not match its registration")
    if getattr(registration.adapter, "contract_version", None) != registration.contract.contract_version:
        raise GovernedProviderAdapterError("Provider adapter contract version does not match its registration")


class _DiscoveryToolAdapter:
    def __init__(self, registration: ProviderRegistration, spec: ToolSpec) -> None:
        self.registration, self.spec = registration, spec

    async def invoke(self, payload, *, scope, correlation_id, idempotency_key):
        from tia.agents.tool_broker import ToolCallResult
        _assert_provider_eligible(self.registration, "company_search")
        profile = _public_discovery_profile_from_payload(payload)
        seeds = await asyncio.to_thread(lambda: tuple(self.registration.adapter.discover(profile)))
        from tia.discovery.models import CandidateSeed
        if any(not isinstance(seed, CandidateSeed) for seed in seeds):
            raise GovernedProviderAdapterError("Discovery provider returned a non-CandidateSeed result")
        return ToolCallResult(
            tool_id=self.spec.tool_id, output_contract=self.spec.output_contract,
            payload={
                "provider_id": self.registration.provider_id,
                "contract_version": self.registration.contract.contract_version,
                "seeds": [{
                    "legal_name": seed.legal_name, "country": seed.country,
                    "roles": [role.value for role in seed.roles],
                    "source_url": seed.source_url, "source_name": seed.source_name,
                    "discovered_at": seed.discovered_at, "website_url": seed.website_url,
                } for seed in seeds],
            },
        )


class _WebsiteInspectionToolAdapter:
    def __init__(self, registration: ProviderRegistration, spec: ToolSpec) -> None:
        self.registration, self.spec = registration, spec

    async def invoke(self, payload, *, scope, correlation_id, idempotency_key):
        from tia.website_intelligence.models import WebsiteInspectionResult
        from tia.agents.tool_broker import ToolCallResult
        _assert_provider_eligible(self.registration, "public_website_inspection")
        website_url = _website_url_from_payload(payload)
        result = await asyncio.to_thread(self.registration.adapter.inspect, website_url)
        if result.requested_url != website_url:
            raise GovernedProviderAdapterError("Website provider result does not match requested URL")
        if not isinstance(result, WebsiteInspectionResult):
            raise GovernedProviderAdapterError("Website provider returned an invalid WebsiteInspectionResult")
        return ToolCallResult(
            tool_id=self.spec.tool_id, output_contract=self.spec.output_contract,
            payload={
                "provider_id": self.registration.provider_id,
                "contract_version": self.registration.contract.contract_version,
                "requested_url": result.requested_url, "final_url": result.final_url,
                "page_title": result.page_title, "inspected_at": result.inspected_at,
                "facts": [{
                    "claim_key": fact.claim_key, "observation": fact.observation,
                    "polarity": fact.polarity.value, "context": fact.context,
                } for fact in result.facts],
            },
        )
