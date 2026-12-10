"""Unified readiness engine for TIA's independently selectable operational analyses.

This module assesses whether each selected analysis has the minimum declared
inputs. It does not fetch live tariffs, freight quotes, tax rules, permits or
shipping schedules, and it does not make legal/tax determinations.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from tia.requests.models import OperationalModule, TradeRequest


class OperationalAnalysisStatus(str, Enum):
    NOT_SELECTED = "not_selected"
    INCOMPLETE = "incomplete"
    READY_FOR_ANALYST = "ready_for_analyst"
    REVIEW_REQUIRED = "review_required"


@dataclass(frozen=True, slots=True)
class OperationalInput:
    key: str
    value: str
    source_reference: str | None = None
    observed_at: str | None = None

    def __post_init__(self) -> None:
        for name in ("key", "value"):
            item = getattr(self, name)
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"{name} is required")
        for name in ("source_reference", "observed_at"):
            item = getattr(self, name)
            if item is not None and (not isinstance(item, str) or not item.strip()):
                raise ValueError(f"{name} must be non-empty text when provided")


@dataclass(frozen=True, slots=True)
class OperationalAnalysisResult:
    module: OperationalModule
    status: OperationalAnalysisStatus
    required_inputs: tuple[str, ...]
    supplied_inputs: tuple[str, ...]
    missing_inputs: tuple[str, ...]
    qualified_review_required: bool
    limitations: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OperationalAnalysisAssessment:
    request_id: str
    assessed_at: str
    results: tuple[OperationalAnalysisResult, ...]

    @property
    def selected_results(self) -> tuple[OperationalAnalysisResult, ...]:
        return tuple(
            item for item in self.results
            if item.status != OperationalAnalysisStatus.NOT_SELECTED
        )


class OperationalAnalysisEngine:
    """Assess all seven modules without allowing one module to block another."""

    _REQUIREMENTS: dict[OperationalModule, tuple[str, ...]] = {
        OperationalModule.SHIPPING_FEASIBILITY: (
            "origin_port", "destination_port", "cargo_description",
            "cargo_quantity", "ready_date", "transport_mode",
        ),
        OperationalModule.LANDED_COST: (
            "offer_price", "offer_currency", "offer_fx_rate",
            "required_cost_components",
        ),
        OperationalModule.PROFITABILITY: (
            "landed_cost_analysis_ref", "selling_price", "selling_currency",
            "selling_fx_rate", "saleable_quantity",
        ),
        OperationalModule.LICENSING_COMPLIANCE: (
            "product_classification", "origin_country", "destination_country",
            "end_use", "parties_screening_status", "official_rule_evidence_ref",
            "qualified_review_ref",
        ),
        OperationalModule.CUSTOMS_TRADE: (
            "hs_code", "origin_country", "destination_country",
            "customs_regime", "customs_value", "customs_value_currency",
            "incoterm", "official_tariff_evidence_ref", "qualified_review_ref",
        ),
        OperationalModule.FREIGHT_INSURANCE: (
            "origin_port", "destination_port", "cargo_quantity",
            "cargo_weight_or_volume", "cargo_value", "cargo_currency",
            "incoterm", "insurance_coverage",
        ),
        OperationalModule.TAX: (
            "transaction_structure", "legal_entities", "relevant_jurisdictions",
            "title_transfer", "tax_base", "tax_base_currency",
            "official_tax_evidence_ref", "qualified_tax_review_ref",
        ),
    }

    _QUALIFIED_REVIEW_MODULES = {
        OperationalModule.LICENSING_COMPLIANCE,
        OperationalModule.CUSTOMS_TRADE,
        OperationalModule.TAX,
    }

    _LIMITATIONS = {
        OperationalModule.SHIPPING_FEASIBILITY: (
            "Route feasibility is not confirmed without current carrier, port, "
            "equipment, schedule and capacity evidence.",
        ),
        OperationalModule.LANDED_COST: (
            "Use LandedCostCalculator with explicit cost components and FX rates. "
            "No Incoterm inclusion, freight, duty, insurance or tax is inferred.",
        ),
        OperationalModule.PROFITABILITY: (
            "Profitability is not established until landed cost, selling terms, "
            "quantity and all relevant fees are evidenced.",
        ),
        OperationalModule.LICENSING_COMPLIANCE: (
            "This is a document/evidence readiness check, not a legal eligibility "
            "or sanctions-clearance determination.",
        ),
        OperationalModule.CUSTOMS_TRADE: (
            "No HS classification, tariff, customs valuation or clearance outcome "
            "is inferred from product name or destination alone.",
        ),
        OperationalModule.FREIGHT_INSURANCE: (
            "No freight or insurance premium is estimated without a current quote "
            "and defined coverage/route/cargo details.",
        ),
        OperationalModule.TAX: (
            "No tax base, rate, liability or filing position is inferred. "
            "Jurisdiction-specific qualified review and current official evidence are required.",
        ),
    }

    @classmethod
    def assess(
        cls,
        request: TradeRequest,
        inputs: tuple[OperationalInput, ...],
        *,
        assessed_at: str,
    ) -> OperationalAnalysisAssessment:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if not isinstance(assessed_at, str) or not assessed_at.strip():
            raise ValueError("assessed_at is required")
        if any(not isinstance(item, OperationalInput) for item in inputs):
            raise TypeError("inputs must contain OperationalInput records")
        keys = [item.key for item in inputs]
        if len(keys) != len(set(keys)):
            raise ValueError("Operational input keys must be unique")
        supplied = set(keys)
        results: list[OperationalAnalysisResult] = []
        for module in OperationalModule:
            required = cls._REQUIREMENTS[module]
            present = tuple(sorted(supplied.intersection(required)))
            missing = tuple(key for key in required if key not in supplied)
            selected = module in request.selected_operational_modules
            if not selected:
                status = OperationalAnalysisStatus.NOT_SELECTED
            elif missing:
                status = OperationalAnalysisStatus.INCOMPLETE
            elif module in cls._QUALIFIED_REVIEW_MODULES:
                status = OperationalAnalysisStatus.REVIEW_REQUIRED
            else:
                status = OperationalAnalysisStatus.READY_FOR_ANALYST
            results.append(OperationalAnalysisResult(
                module=module,
                status=status,
                required_inputs=required,
                supplied_inputs=present,
                missing_inputs=missing if selected else (),
                qualified_review_required=module in cls._QUALIFIED_REVIEW_MODULES,
                limitations=cls._LIMITATIONS[module],
            ))
        return OperationalAnalysisAssessment(
            request_id=request.request_id,
            assessed_at=assessed_at,
            results=tuple(results),
        )
