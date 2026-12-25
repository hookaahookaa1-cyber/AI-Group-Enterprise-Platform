"""Unified readiness engine for TIA's independently selectable operational analyses.

This module assesses whether each selected analysis has the minimum declared
inputs. It does not fetch live tariffs, freight quotes, tax rules, permits or
shipping schedules, and it does not make legal/tax determinations.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from tia.requests.models import OperationalModule, TradeRequest


class OperationalAnalysisStatus(str, Enum):
    NOT_SELECTED = "not_selected"
    INCOMPLETE = "incomplete"
    STALE_INPUTS = "stale_inputs"
    READY_FOR_ANALYST = "ready_for_analyst"
    REVIEW_REQUIRED = "review_required"


class OperationalCalculationStatus(str, Enum):
    NOT_CALCULATED = "not_calculated"
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    UNVERSIONED = "unversioned"


class CalculationFreshnessStatus(str, Enum):
    NOT_ASSESSED = "not_assessed"
    FRESH = "fresh"
    STALE_INPUTS = "stale_inputs"
    UNKNOWN = "unknown"


class OperationalInputOrigin(str, Enum):
    """Declared origin; UNCLASSIFIED preserves legacy inputs without inference."""

    UNCLASSIFIED = "unclassified"
    SOURCE_STATED = "source_stated"
    OWNER_PROVIDED = "owner_provided"
    ANALYST_ASSUMPTION = "analyst_assumption"


class OperationalInputVerificationState(str, Enum):
    """Recorded appraisal state, not an independent Foundation/D03 authorization."""

    UNASSESSED = "unassessed"
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    CONFLICTING = "conflicting"
    STALE = "stale"
    NOT_FOUND = "not_found"
    INACCESSIBLE = "inaccessible"
    NOT_STATED = "not_stated"


@dataclass(frozen=True, slots=True)
class OperationalInput:
    key: str
    value: str
    source_reference: str | None = None
    observed_at: str | None = None
    origin: OperationalInputOrigin = OperationalInputOrigin.UNCLASSIFIED
    verification_state: OperationalInputVerificationState = OperationalInputVerificationState.UNASSESSED
    source_evidence_ids: tuple[str, ...] = ()
    source_published_at: str | None = None
    collected_at: str | None = None
    valid_until: str | None = None
    confidence_note: str | None = None
    assumption_rationale: str | None = None

    def __post_init__(self) -> None:
        for name in ("key", "value"):
            item = getattr(self, name)
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.origin, OperationalInputOrigin):
            raise ValueError("origin must be an OperationalInputOrigin")
        if not isinstance(self.verification_state, OperationalInputVerificationState):
            raise ValueError("verification_state must be an OperationalInputVerificationState")
        for name in (
            "source_reference", "observed_at", "source_published_at", "collected_at",
            "valid_until", "confidence_note", "assumption_rationale",
        ):
            item = getattr(self, name)
            if item is not None and (not isinstance(item, str) or not item.strip()):
                raise ValueError(f"{name} must be non-empty text when provided")
        if not isinstance(self.source_evidence_ids, tuple):
            raise ValueError("source_evidence_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.source_evidence_ids):
            raise ValueError("source_evidence_ids must contain non-empty references")
        if len(set(self.source_evidence_ids)) != len(self.source_evidence_ids):
            raise ValueError("source_evidence_ids must be unique")
        # observed_at retains the legacy free-form/date-only contract; new
        # provenance timestamps require explicit ISO-8601 offsets.
        for name in ("source_published_at", "collected_at", "valid_until"):
            value = getattr(self, name)
            if value is not None:
                try:
                    from datetime import datetime
                    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                except (AttributeError, TypeError, ValueError) as exc:
                    raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
                if parsed.tzinfo is None or parsed.utcoffset() is None:
                    raise ValueError(f"{name} must include an explicit UTC offset")
        if self.origin is OperationalInputOrigin.SOURCE_STATED and not all((
            self.source_reference, self.source_evidence_ids, self.observed_at, self.collected_at,
        )):
            raise ValueError("source-stated input requires source/evidence references and observed/collected timestamps")
        if self.origin is OperationalInputOrigin.ANALYST_ASSUMPTION and self.assumption_rationale is None:
            raise ValueError("analyst-assumption input requires an explicit rationale")
        if self.verification_state is OperationalInputVerificationState.VERIFIED and self.origin is not OperationalInputOrigin.SOURCE_STATED:
            raise ValueError("verified input must be explicitly source-stated")


@dataclass(frozen=True, slots=True)
class OperationalAnalysisResult:
    module: OperationalModule
    status: OperationalAnalysisStatus
    required_inputs: tuple[str, ...]
    supplied_inputs: tuple[str, ...]
    missing_inputs: tuple[str, ...]
    stale_inputs: tuple[str, ...]
    qualified_review_required: bool
    limitations: tuple[str, ...]
    calculation_status: OperationalCalculationStatus = OperationalCalculationStatus.NOT_CALCULATED
    calculation_ref: str | None = None
    calculator_id: str | None = None
    calculator_version: str | None = None
    calculation_input_fingerprint: str | None = None
    dependency_calculation_refs: tuple[str, ...] = ()
    calculation_freshness_status: CalculationFreshnessStatus = CalculationFreshnessStatus.NOT_ASSESSED
    freshness_checked_at: str | None = None
    calculation_stale_inputs: tuple[str, ...] = ()
    calculation_unknown_inputs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.module, OperationalModule):
            raise ValueError("module must be an OperationalModule")
        if not isinstance(self.status, OperationalAnalysisStatus):
            raise ValueError("status must be an OperationalAnalysisStatus")
        if not isinstance(self.calculation_status, OperationalCalculationStatus):
            raise ValueError("calculation_status must be an OperationalCalculationStatus")
        if not isinstance(self.dependency_calculation_refs, tuple) or any(
            not isinstance(item, str) or not item.strip()
            for item in self.dependency_calculation_refs
        ):
            raise ValueError("dependency_calculation_refs must contain non-empty references")
        if len(set(self.dependency_calculation_refs)) != len(self.dependency_calculation_refs):
            raise ValueError("dependency_calculation_refs must be unique")
        if not isinstance(self.calculation_freshness_status, CalculationFreshnessStatus):
            raise ValueError("calculation_freshness_status must be a CalculationFreshnessStatus")
        for name in ("calculation_stale_inputs", "calculation_unknown_inputs"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must contain non-empty input references")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} references must be unique")
        if self.calculation_freshness_status is CalculationFreshnessStatus.NOT_ASSESSED:
            if self.freshness_checked_at is not None or self.calculation_stale_inputs or self.calculation_unknown_inputs:
                raise ValueError("NOT_ASSESSED freshness cannot carry a check time or input states")
        else:
            if not isinstance(self.freshness_checked_at, str) or not self.freshness_checked_at.strip():
                raise ValueError("Assessed calculation freshness requires freshness_checked_at")
            if (
                self.calculation_freshness_status is CalculationFreshnessStatus.FRESH
                and (self.calculation_stale_inputs or self.calculation_unknown_inputs)
            ):
                raise ValueError("FRESH calculation state cannot carry stale or unknown inputs")
            if (
                self.calculation_freshness_status is CalculationFreshnessStatus.STALE_INPUTS
                and not self.calculation_stale_inputs
            ):
                raise ValueError("STALE_INPUTS requires at least one expired input")
            if (
                self.calculation_freshness_status is CalculationFreshnessStatus.UNKNOWN
                and not self.calculation_unknown_inputs
            ):
                raise ValueError("UNKNOWN freshness requires at least one unknown input")
        metadata = (
            self.calculation_ref, self.calculator_id,
            self.calculator_version, self.calculation_input_fingerprint,
        )
        if self.calculation_status is OperationalCalculationStatus.NOT_CALCULATED:
            if any(value is not None for value in metadata) or self.dependency_calculation_refs:
                raise ValueError("NOT_CALCULATED cannot carry calculator references or fingerprints")
        if self.calculation_status in {
            OperationalCalculationStatus.NOT_CALCULATED,
            OperationalCalculationStatus.UNVERSIONED,
        } and self.calculation_freshness_status is not CalculationFreshnessStatus.NOT_ASSESSED:
            raise ValueError("Uncalculated or unversioned results cannot claim assessed freshness")
        if self.calculation_status in {
            OperationalCalculationStatus.COMPLETE,
            OperationalCalculationStatus.INCOMPLETE,
        } and self.calculation_freshness_status is CalculationFreshnessStatus.NOT_ASSESSED:
            raise ValueError("Versioned calculator results require an explicit freshness assessment")
        elif self.calculation_status is OperationalCalculationStatus.UNVERSIONED:
            if (
                not isinstance(self.calculation_ref, str) or not self.calculation_ref.strip()
                or any(value is not None for value in metadata[1:])
            ):
                raise ValueError("UNVERSIONED requires only an exact legacy calculation reference")
        else:
            if any(not isinstance(value, str) or not value.strip() for value in metadata):
                raise ValueError("Calculated module results require exact calculator metadata and a result reference")
            if len(self.calculation_input_fingerprint) != 64 or any(
                char not in "0123456789abcdef"
                for char in self.calculation_input_fingerprint
            ):
                raise ValueError("calculation_input_fingerprint must be a lowercase SHA-256 digest")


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
            stale: list[str] = []
            if selected:
                by_key = {item.key: item for item in inputs}
                for key in required:
                    item = by_key.get(key)
                    if item is None:
                        continue
                    if item.verification_state is OperationalInputVerificationState.STALE:
                        stale.append(key)
                        continue
                    if item.valid_until is not None:
                        try:
                            assessed = datetime.fromisoformat(assessed_at.replace("Z", "+00:00"))
                            expiry = datetime.fromisoformat(item.valid_until.replace("Z", "+00:00"))
                        except ValueError as exc:
                            raise ValueError("assessed_at must be ISO-8601 when an input has valid_until") from exc
                        if assessed.tzinfo is None or assessed.utcoffset() is None:
                            raise ValueError("assessed_at must include an explicit UTC offset when valid_until is supplied")
                        if expiry <= assessed:
                            stale.append(key)
            stale_inputs = tuple(stale)
            if not selected:
                status = OperationalAnalysisStatus.NOT_SELECTED
            elif missing:
                status = OperationalAnalysisStatus.INCOMPLETE
            elif stale_inputs:
                status = OperationalAnalysisStatus.STALE_INPUTS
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
                stale_inputs=stale_inputs if selected else (),
                qualified_review_required=module in cls._QUALIFIED_REVIEW_MODULES,
                limitations=cls._LIMITATIONS[module],
            ))
        return OperationalAnalysisAssessment(
            request_id=request.request_id,
            assessed_at=assessed_at,
            results=tuple(results),
        )
