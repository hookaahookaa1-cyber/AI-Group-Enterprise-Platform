"""ToolBroker adapters for versioned TIA Discovery and Website providers.

Provider implementations remain synchronous domain ports. These wrappers
confine their invocation to the async ToolBroker boundary and serialize only
typed, scope-bound task inputs and provenance-bearing outputs.
"""
from __future__ import annotations

import asyncio
from decimal import Decimal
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


def _request_from_payload(payload: Mapping[str, object], scope) -> TradeRequest:
    from tia.requests.models import (
        BuyerMode, ProductRequirements, RequestCompleteness, TradeRequest,
        TradeRequestStatus,
    )
    try:
        product_data = payload["product"]
        completeness_data = payload.get("completeness", {})
        if not isinstance(product_data, Mapping) or not isinstance(completeness_data, Mapping):
            raise TypeError
        product = ProductRequirements(
            product_name=str(product_data["product_name"]),
            grade_or_intended_use=str(product_data["grade_or_intended_use"]),
            epa_dha_min_pct=Decimal(product_data["epa_dha_min_pct"]) if product_data.get("epa_dha_min_pct") is not None else None,
            ffa_max_pct=Decimal(product_data["ffa_max_pct"]) if product_data.get("ffa_max_pct") is not None else None,
            volatile_moisture_max_pct=Decimal(product_data["volatile_moisture_max_pct"]) if product_data.get("volatile_moisture_max_pct") is not None else None,
            insoluble_impurities_max_pct=Decimal(product_data["insoluble_impurities_max_pct"]) if product_data.get("insoluble_impurities_max_pct") is not None else None,
            other_requirements=tuple(product_data.get("other_requirements", ())),
        )
        completeness = RequestCompleteness(
            missing_fields=tuple(completeness_data.get("missing_fields", ())),
            open_questions=tuple(completeness_data.get("open_questions", ())),
        )
        return TradeRequest(
            request_id=str(payload["request_id"]), scope=scope,
            title=str(payload["title"]), buyer_mode=BuyerMode(payload["buyer_mode"]),
            product=product, target_countries=tuple(payload["target_countries"]),
            annual_quantity_tonnes=Decimal(payload["annual_quantity_tonnes"]) if payload.get("annual_quantity_tonnes") is not None else None,
            trial_lot_min_tonnes=Decimal(payload["trial_lot_min_tonnes"]) if payload.get("trial_lot_min_tonnes") is not None else None,
            trial_lot_max_tonnes=Decimal(payload["trial_lot_max_tonnes"]) if payload.get("trial_lot_max_tonnes") is not None else None,
            destination_ports=tuple(payload.get("destination_ports", ())),
            open_questions=tuple(payload.get("open_questions", ())),
            status=TradeRequestStatus(payload["status"]),
            version=int(payload["version"]), created_by=str(payload["created_by"]),
            created_at=str(payload.get("created_at", "")),
            updated_at=str(payload.get("updated_at", "")),
            completeness=completeness,
        )
    except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
        raise GovernedProviderAdapterError("Discovery task payload does not match TIA.DiscoveryRequest.v1") from exc


def serialize_trade_request(request: TradeRequest) -> dict[str, object]:
    product = request.product
    return {
        "request_id": request.request_id, "title": request.title,
        "buyer_mode": request.buyer_mode.value,
        "product": {
            "product_name": product.product_name,
            "grade_or_intended_use": product.grade_or_intended_use,
            "epa_dha_min_pct": str(product.epa_dha_min_pct) if product.epa_dha_min_pct is not None else None,
            "ffa_max_pct": str(product.ffa_max_pct) if product.ffa_max_pct is not None else None,
            "volatile_moisture_max_pct": str(product.volatile_moisture_max_pct) if product.volatile_moisture_max_pct is not None else None,
            "insoluble_impurities_max_pct": str(product.insoluble_impurities_max_pct) if product.insoluble_impurities_max_pct is not None else None,
            "other_requirements": list(product.other_requirements),
        },
        "target_countries": list(request.target_countries),
        "annual_quantity_tonnes": str(request.annual_quantity_tonnes) if request.annual_quantity_tonnes is not None else None,
        "trial_lot_min_tonnes": str(request.trial_lot_min_tonnes) if request.trial_lot_min_tonnes is not None else None,
        "trial_lot_max_tonnes": str(request.trial_lot_max_tonnes) if request.trial_lot_max_tonnes is not None else None,
        "destination_ports": list(request.destination_ports),
        "open_questions": list(request.open_questions),
        "status": request.status.value, "version": request.version,
        "created_by": request.created_by, "created_at": request.created_at,
        "updated_at": request.updated_at,
        "completeness": {
            "missing_fields": list(request.completeness.missing_fields),
            "open_questions": list(request.completeness.open_questions),
        },
    }


def _counterparty_from_payload(payload: Mapping[str, object], scope) -> CounterpartyProfile:
    from tia.companies.models import CounterpartyProfile, CounterpartyRole, CounterpartyStatus
    try:
        return CounterpartyProfile(
            counterparty_id=str(payload["counterparty_id"]), scope=scope,
            legal_name=str(payload["legal_name"]), country=str(payload["country"]),
            roles=tuple(CounterpartyRole(item) for item in payload["roles"]),
            source_refs=tuple(payload["source_refs"]),
            website_url=str(payload["website_url"]),
            status=CounterpartyStatus(payload["status"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise GovernedProviderAdapterError("Website task payload does not match TIA.WebsiteInspectionRequest.v1") from exc


def serialize_counterparty(counterparty: CounterpartyProfile) -> dict[str, object]:
    return {
        "counterparty_id": counterparty.counterparty_id,
        "legal_name": counterparty.legal_name, "country": counterparty.country,
        "roles": [role.value for role in counterparty.roles],
        "source_refs": list(counterparty.source_refs),
        "website_url": counterparty.website_url,
        "status": counterparty.status.value,
    }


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
        from tia.discovery.models import CandidateSeed
        from tia.agents.tool_broker import ToolCallResult
        _assert_provider_eligible(self.registration, "company_search")
        request = _request_from_payload(payload, scope)
        seeds = await asyncio.to_thread(lambda: tuple(self.registration.adapter.discover(request)))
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
        counterparty = _counterparty_from_payload(payload, scope)
        result = await asyncio.to_thread(
            self.registration.adapter.inspect, counterparty.website_url,
        )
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
