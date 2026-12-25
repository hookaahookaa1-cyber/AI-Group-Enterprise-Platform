"""Idempotent orchestration for versioned operational readiness assessments."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from dataclasses import dataclass, replace
from uuid import uuid4

from tia.requests.models import OperationalModule
from tia.requests.repository import TradeRequestRepository

from .operational import (
    OperationalAnalysisEngine, OperationalInput, OperationalCalculationStatus,
    CalculationFreshnessStatus,
)
from .operational_records import OperationalAssessmentRecord
from .operational_repository_port import (
    OperationalAssessmentAlreadyExists,
    OperationalAssessmentRepository,
)
from .repository_port import CommercialAnalysisNotFound, CommercialAnalysisRepository
from .landed_cost import LandedCostStatus, ProfitabilityStatus


@dataclass(frozen=True, slots=True)
class OperationalAssessmentRun:
    record: OperationalAssessmentRecord
    reused: bool
    changed_modules: tuple[OperationalModule, ...]


class OperationalAssessmentConcurrencyConflict(RuntimeError):
    """Assessment history kept changing beyond the bounded retry window."""


class OperationalAssessmentService:
    """Persists readiness, stored calculation references and declared expiry state; it never recalculates or refreshes sources."""

    MAX_CONCURRENCY_ATTEMPTS = 3

    def __init__(
        self, *,
        requests: TradeRequestRepository,
        assessments: OperationalAssessmentRepository,
        commercial_analyses: CommercialAnalysisRepository | None = None,
    ) -> None:
        self.requests = requests
        self.assessments = assessments
        self.commercial_analyses = commercial_analyses

    @staticmethod
    def _digest(value: object) -> str:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    # A module's declared upstream analyses participate in its invalidation
    # fingerprint. Keep this graph conservative: only dependencies that are
    # explicit in the current domain contract belong here.
    _DEPENDENCIES = {
        OperationalModule.PROFITABILITY: (OperationalModule.LANDED_COST,),
    }

    @classmethod
    def _module_fingerprints(
        cls, inputs: tuple[OperationalInput, ...], selected: tuple[OperationalModule, ...],
        assessed_at: str,
        calculation_freshness: dict[str, tuple[str, tuple[str, ...], tuple[str, ...], str | None]] | None = None,
    ) -> tuple[tuple[str, str], ...]:
        by_key = {item.key: item for item in inputs}
        calculation_freshness = calculation_freshness or {}
        selected_set = set(selected)
        assessed = None
        selected_required_keys = {
            key
            for module in selected
            for key in OperationalAnalysisEngine._REQUIREMENTS[module]
        }
        if any(
            item.valid_until is not None and item.key in selected_required_keys
            for item in inputs
        ):
            try:
                assessed = datetime.fromisoformat(assessed_at.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError("assessed_at must be ISO-8601 when an input has valid_until") from exc
            if assessed.tzinfo is None or assessed.utcoffset() is None:
                raise ValueError("assessed_at must include an explicit UTC offset when valid_until is supplied")

        base_payloads = {}
        for module in OperationalModule:
            required = OperationalAnalysisEngine._REQUIREMENTS[module]
            is_selected = module in selected_set
            base_payloads[module] = {
                "selected": is_selected,
                "calculation_freshness": calculation_freshness.get(module.value),
                "inputs": [
                    {
                        "key": key,
                        "value": by_key[key].value,
                        "source_reference": by_key[key].source_reference,
                        "observed_at": by_key[key].observed_at,
                        "origin": by_key[key].origin.value,
                        "verification_state": by_key[key].verification_state.value,
                        "source_evidence_ids": list(by_key[key].source_evidence_ids),
                        "source_published_at": by_key[key].source_published_at,
                        "collected_at": by_key[key].collected_at,
                        "valid_until": by_key[key].valid_until,
                        # Time passing can invalidate an otherwise unchanged
                        # source. Fingerprint the boundary state, not assessed_at
                        # itself, so repeated assessments before expiry still reuse.
                        "valid_until_expired": (
                            assessed is not None
                            and by_key[key].valid_until is not None
                            and datetime.fromisoformat(
                                by_key[key].valid_until.replace("Z", "+00:00")
                            ) <= assessed
                        ),
                        "confidence_note": by_key[key].confidence_note,
                        "assumption_rationale": by_key[key].assumption_rationale,
                    }
                    for key in sorted(required) if is_selected and key in by_key
                ],
            }

        fingerprints = {}
        visiting = set()

        def fingerprint_for(module):
            if module in fingerprints:
                return fingerprints[module]
            if module in visiting:
                raise ValueError("Operational analysis dependency graph contains a cycle")
            visiting.add(module)
            dependencies = {}
            if module in selected_set:
                for dependency in cls._DEPENDENCIES.get(module, ()):
                    if dependency in selected_set:
                        dependencies[dependency.value] = fingerprint_for(dependency)
            payload = {
                **base_payloads[module],
                "dependencies": dependencies,
            }
            fingerprints[module] = cls._digest(payload)
            visiting.remove(module)
            return fingerprints[module]

        return tuple(
            (module.value, fingerprint_for(module))
            for module in OperationalModule
        )


    @staticmethod
    def _calculation_freshness(analysis, *, module: OperationalModule, checked_at: str):
        """Assess declared expiry metadata and bind module reuse to calculator inputs."""
        calculation_fingerprint = getattr(
            analysis,
            "landed_cost_input_fingerprint"
            if module is OperationalModule.LANDED_COST
            else "profitability_input_fingerprint",
            None,
        )
        try:
            as_of = datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
            if as_of.tzinfo is None or as_of.utcoffset() is None:
                raise ValueError("checked_at must include an explicit UTC offset")
        except (AttributeError, TypeError, ValueError):
            return (
                CalculationFreshnessStatus.UNKNOWN,
                (),
                ("freshness_check_timestamp",),
                calculation_fingerprint,
            )

        stale: list[str] = []
        unknown: list[str] = []
        provenance = {}
        for item in analysis.input_provenance:
            provenance[(item.offer_id, item.input_key)] = item

        def inspect_validity(label: str, valid_until: str | None) -> None:
            if valid_until is None:
                unknown.append(label)
                return
            try:
                expiry = datetime.fromisoformat(valid_until.replace("Z", "+00:00"))
                if expiry.tzinfo is None or expiry.utcoffset() is None:
                    raise ValueError("valid_until must include an explicit UTC offset")
            except (AttributeError, TypeError, ValueError):
                unknown.append(label)
                return
            if expiry <= as_of:
                stale.append(label)

        for snapshot in analysis.scenario_snapshots:
            offer_id = snapshot.offer_id
            inspect_validity(f"{offer_id}:offer.valid_until", snapshot.offer_valid_until)
            if (
                not getattr(snapshot, "offer_source_reference", None)
                or not getattr(snapshot, "offer_source_evidence_ids", ())
            ):
                unknown.append(f"{offer_id}:offer_source_evidence")
            cost_keys = [
                ("offer_price_per_tonne", "offer_price"),
                ("offer_fx_rate_to_base", "offer_fx_rate"),
            ]
            components_by_key = {item.key: item for item in snapshot.cost_components}
            for component_key in sorted(set(snapshot.required_component_keys) | set(components_by_key)):
                cost_keys.append((component_key, f"cost_component:{component_key}"))
                if component_key in components_by_key:
                    cost_keys.append((
                        f"component_fx_rate_to_base:{component_key}",
                        f"fx_rate:{component_key}",
                    ))
            if module is OperationalModule.PROFITABILITY:
                cost_keys.extend([
                    ("selling_price", "selling_price_per_tonne"),
                    ("selling_fx_rate", "selling_price_fx_rate_to_base"),
                    ("selling_currency",),
                ])
            for aliases in cost_keys:
                matched_key = next(
                    (key for key in aliases if (offer_id, key) in provenance),
                    None,
                )
                label = f"{offer_id}:{aliases[0]}"
                if matched_key is None:
                    unknown.append(label)
                    continue
                item = provenance[(offer_id, matched_key)]
                if item.value_state.value != "source_stated":
                    unknown.append(label)
                    continue
                inspect_validity(label, item.valid_until)

        stale_values = tuple(sorted(set(stale)))
        unknown_values = tuple(sorted(set(unknown)))
        if stale_values:
            return CalculationFreshnessStatus.STALE_INPUTS, stale_values, unknown_values, calculation_fingerprint
        if unknown_values:
            return CalculationFreshnessStatus.UNKNOWN, (), unknown_values, calculation_fingerprint
        return CalculationFreshnessStatus.FRESH, (), (), calculation_fingerprint

    def _load_linked_analysis(
        self, *, request, business_id: str, inputs: tuple[OperationalInput, ...],
    ):
        selected = set(request.selected_operational_modules)
        if self.commercial_analyses is None or not selected.intersection({
            OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY,
        }):
            return None
        reference = next((item for item in inputs if item.key == "landed_cost_analysis_ref"), None)
        if reference is None:
            return None
        try:
            analysis = self.commercial_analyses.get_for_business(
                reference.value, business_id=business_id,
            )
        except CommercialAnalysisNotFound as exc:
            raise ValueError("Operational calculation reference must identify an existing Business-scoped analysis") from exc
        if analysis.request_id != request.request_id or analysis.scope != request.scope:
            raise ValueError("Operational calculation reference must belong to the exact request and Business scope")
        return analysis

    def _validate_profitability_reference(
        self, *, request, inputs: tuple[OperationalInput, ...], analysis,
    ) -> None:
        """Keep Profitability bound to complete, versioned, exact-scope stored outputs."""
        if OperationalModule.PROFITABILITY not in request.selected_operational_modules:
            return
        if self.commercial_analyses is None:
            # A readiness-only composition is not calculation acceptance.
            return
        by_key = {item.key: item for item in inputs}
        if by_key.get("landed_cost_analysis_ref") is None:
            return
        if analysis is None:
            return
        if analysis.result_contract_version < 1 or not analysis.profitability_results:
            raise ValueError("Profitability requires a versioned persisted calculator result")
        if not analysis.ranking_complete or any(
            result.status is not LandedCostStatus.COMPLETE
            or result.total_landed_cost_per_tonne is None
            for result in analysis.results
        ):
            raise ValueError("Profitability requires complete landed-cost results for every analyzed offer")
        if len(analysis.profitability_results) != len(analysis.results) or any(
            result.status is not ProfitabilityStatus.COMPLETE
            or result.gross_margin_per_tonne is None
            or result.gross_margin_percent is None
            or result.landed_cost_input_fingerprint != analysis.landed_cost_input_fingerprint
            for result in analysis.profitability_results
        ):
            raise ValueError("Profitability requires complete typed per-tonne results bound to the exact landed-cost fingerprint")
        snapshots = analysis.scenario_snapshots
        if any(
            snapshot.selling_price_per_tonne is None
            or snapshot.selling_price_currency is None
            or snapshot.selling_price_fx_rate_to_base is None
            for snapshot in snapshots
        ):
            raise ValueError("Profitability requires explicit selling price, currency, and FX in the landed-cost snapshot")
        # Saleable quantity is an operational-readiness input, not a dependency
        # of the persisted per-tonne margin calculation. Validate the selling
        # terms even when quantity is still missing.
        # Validate every supplied selling term independently. Missing quantity
        # or another selling field keeps readiness incomplete, but must not let
        # a conflicting supplied value bypass exact snapshot comparison.
        from decimal import Decimal, InvalidOperation
        supplied_price = None
        supplied_fx = None
        selling_currency = None
        saleable_quantity = None
        try:
            if "selling_price" in by_key:
                supplied_price = Decimal(by_key["selling_price"].value)
            if "selling_fx_rate" in by_key:
                supplied_fx = Decimal(by_key["selling_fx_rate"].value)
            if "selling_currency" in by_key:
                selling_currency = by_key["selling_currency"].value
            if "saleable_quantity" in by_key:
                saleable_quantity = Decimal(by_key["saleable_quantity"].value)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("Supplied Profitability numeric inputs must be valid Decimals") from exc
        for name, value in (
            ("selling_price", supplied_price),
            ("selling_fx_rate", supplied_fx),
            ("saleable_quantity", saleable_quantity),
        ):
            if value is not None and (not value.is_finite() or value <= 0):
                raise ValueError(f"{name} must be a positive finite value")
        for snapshot in snapshots:
            if supplied_price is not None and Decimal(snapshot.selling_price_per_tonne) != supplied_price:
                raise ValueError("Profitability selling inputs must exactly match every persisted landed-cost scenario snapshot")
            if selling_currency is not None and snapshot.selling_price_currency != selling_currency:
                raise ValueError("Profitability selling inputs must exactly match every persisted landed-cost scenario snapshot")
            if supplied_fx is not None and Decimal(snapshot.selling_price_fx_rate_to_base) != supplied_fx:
                raise ValueError("Profitability selling inputs must exactly match every persisted landed-cost scenario snapshot")
        if any(result.base_currency != analysis.base_currency for result in analysis.results):
            raise ValueError("Profitability landed-cost results must share the persisted analysis base currency")

    @staticmethod
    def _attach_calculation_state(
        assessment, *, selected: tuple[OperationalModule, ...], analysis,
        assessed_at: str,
        freshness_by_module: dict[str, tuple[CalculationFreshnessStatus, tuple[str, ...], tuple[str, ...]]],
    ):
        if analysis is None:
            return assessment
        selected_set = set(selected)
        projected = []
        for result in assessment.results:
            if result.module not in selected_set or result.module not in {
                OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY,
            }:
                projected.append(result)
                continue
            if analysis.result_contract_version < 1:
                projected.append(replace(
                    result,
                    calculation_status=OperationalCalculationStatus.UNVERSIONED,
                    calculation_ref=analysis.analysis_id,
                ))
                continue
            if result.module is OperationalModule.LANDED_COST:
                complete = analysis.ranking_complete and all(
                    item.status is LandedCostStatus.COMPLETE
                    and item.total_landed_cost_per_tonne is not None
                    for item in analysis.results
                )
                projected.append(replace(
                    result,
                    calculation_status=(
                        OperationalCalculationStatus.COMPLETE
                        if complete else OperationalCalculationStatus.INCOMPLETE
                    ),
                    calculation_ref=analysis.analysis_id,
                    calculator_id=analysis.landed_cost_calculator_id,
                    calculator_version=analysis.landed_cost_calculator_version,
                    calculation_input_fingerprint=analysis.landed_cost_input_fingerprint,
                    calculation_freshness_status=freshness_by_module[OperationalModule.LANDED_COST.value][0],
                    freshness_checked_at=assessed_at,
                    calculation_stale_inputs=freshness_by_module[OperationalModule.LANDED_COST.value][1],
                    calculation_unknown_inputs=freshness_by_module[OperationalModule.LANDED_COST.value][2],
                ))
                continue
            complete = (
                len(analysis.profitability_results) == len(analysis.results)
                and all(item.status is ProfitabilityStatus.COMPLETE for item in analysis.profitability_results)
            )
            projected.append(replace(
                result,
                calculation_status=(
                    OperationalCalculationStatus.COMPLETE
                    if complete else OperationalCalculationStatus.INCOMPLETE
                ),
                calculation_ref=analysis.analysis_id,
                calculator_id=analysis.profitability_calculator_id,
                calculator_version=analysis.profitability_calculator_version,
                calculation_input_fingerprint=analysis.profitability_input_fingerprint,
                dependency_calculation_refs=(f"LANDED_COST:{analysis.analysis_id}",),
                calculation_freshness_status=freshness_by_module[OperationalModule.PROFITABILITY.value][0],
                freshness_checked_at=assessed_at,
                calculation_stale_inputs=freshness_by_module[OperationalModule.PROFITABILITY.value][1],
                calculation_unknown_inputs=freshness_by_module[OperationalModule.PROFITABILITY.value][2],
            ))
        return replace(assessment, results=tuple(projected))

    def assess(
        self, *, request_id: str, business_id: str,
        inputs: tuple[OperationalInput, ...], assessed_at: str,
    ) -> OperationalAssessmentRun:
        request = self.requests.get_for_business(request_id, business_id=business_id)
        if any(not isinstance(item, OperationalInput) for item in inputs):
            raise TypeError("inputs must contain OperationalInput records")
        if len({item.key for item in inputs}) != len(inputs):
            raise ValueError("Operational input keys must be unique")
        if not isinstance(assessed_at, str) or not assessed_at.strip():
            raise ValueError("assessed_at is required")

        linked_analysis = self._load_linked_analysis(
            request=request, business_id=business_id, inputs=inputs,
        )
        self._validate_profitability_reference(
            request=request, inputs=inputs, analysis=linked_analysis,
        )
        freshness_by_module = {}
        if linked_analysis is not None and linked_analysis.result_contract_version >= 1:
            for module in request.selected_operational_modules:
                if module in {OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY}:
                    freshness_by_module[module.value] = self._calculation_freshness(
                        linked_analysis, module=module, checked_at=assessed_at,
                    )
        freshness_fingerprints = {
            key: (value[0].value, value[1], value[2], value[3])
            for key, value in freshness_by_module.items()
        }
        fingerprints = self._module_fingerprints(
            inputs, request.selected_operational_modules, assessed_at,
            calculation_freshness=freshness_fingerprints,
        )
        fingerprint_map = dict(fingerprints)

        # The unique (business, request, version) constraint is the final arbiter
        # when two callers assess the same request concurrently. Re-read after a
        # collision: identical work is reused; changed work advances from the
        # winner's version. Retries are deliberately bounded and never blind.
        for attempt in range(self.MAX_CONCURRENCY_ATTEMPTS):
            previous = self.assessments.latest_for_request(request_id, business_id=business_id)
            if previous is not None and previous.scope != request.scope:
                raise ValueError("Assessment history must match the exact request scope")
            changed = tuple(
                module for module in OperationalModule
                if previous is None
                or dict(previous.module_fingerprints).get(module.value) != fingerprint_map[module.value]
            )
            if previous is not None and not changed:
                return OperationalAssessmentRun(previous, True, ())

            fresh = OperationalAnalysisEngine.assess(request, inputs, assessed_at=assessed_at)
            if previous is not None:
                old_results = {item.module: item for item in previous.results}
                fresh = replace(
                    fresh,
                    results=tuple(
                        fresh_result if fresh_result.module in changed
                        else old_results[fresh_result.module]
                        for fresh_result in fresh.results
                    ),
                )
            # Readiness results for unchanged modules are reusable, but their
            # attached calculator reference/fingerprint must still follow the
            # latest immutable commercial analysis snapshot.
            fresh = self._attach_calculation_state(
                fresh, selected=request.selected_operational_modules,
                analysis=linked_analysis, assessed_at=assessed_at,
                freshness_by_module=freshness_by_module,
            )
            record = OperationalAssessmentRecord(
                assessment_id=f"OPS-{uuid4().hex}",
                request_id=request_id,
                scope=request.scope,
                version=previous.version + 1 if previous else 1,
                assessed_at=assessed_at,
                inputs=tuple(sorted(inputs, key=lambda item: item.key)),
                results=fresh.results,
                module_fingerprints=fingerprints,
                input_fingerprint=self._digest(fingerprints),
            )
            try:
                return OperationalAssessmentRun(self.assessments.add(record), False, changed)
            except OperationalAssessmentAlreadyExists as exc:
                if attempt + 1 == self.MAX_CONCURRENCY_ATTEMPTS:
                    raise OperationalAssessmentConcurrencyConflict(
                        "Operational assessment history changed during all bounded retry attempts"
                    ) from exc

        raise OperationalAssessmentConcurrencyConflict(
            "Operational assessment could not be persisted after bounded retries"
        )
