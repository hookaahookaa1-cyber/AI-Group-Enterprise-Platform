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
    OperationalAnalysisEngine, OperationalInput,
)
from .operational_records import OperationalAssessmentRecord
from .operational_repository_port import (
    OperationalAssessmentAlreadyExists,
    OperationalAssessmentRepository,
)
from .repository_port import CommercialAnalysisNotFound, CommercialAnalysisRepository
from .landed_cost import LandedCostStatus


@dataclass(frozen=True, slots=True)
class OperationalAssessmentRun:
    record: OperationalAssessmentRecord
    reused: bool
    changed_modules: tuple[OperationalModule, ...]


class OperationalAssessmentConcurrencyConflict(RuntimeError):
    """Assessment history kept changing beyond the bounded retry window."""


class OperationalAssessmentService:
    """Persists readiness only; it does not perform live operational calculations."""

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
    ) -> tuple[tuple[str, str], ...]:
        by_key = {item.key: item for item in inputs}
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


    def _validate_profitability_reference(self, *, request, business_id: str, inputs: tuple[OperationalInput, ...]) -> None:
        """Bind profitability readiness to a complete, exact-scope stored landed-cost analysis.

        This validation is enabled in the production PostgreSQL composition, which
        supplies the commercial-analysis repository. Lightweight readiness-only
        compositions may omit it, but must not be treated as calculation acceptance.
        """
        if OperationalModule.PROFITABILITY not in request.selected_operational_modules:
            return
        if self.commercial_analyses is None:
            # A readiness-only composition is intentionally not calculation acceptance.
            return
        by_key = {item.key: item for item in inputs}
        reference = by_key.get("landed_cost_analysis_ref")
        if reference is None:
            # Let the readiness engine report missing reference as INCOMPLETE.
            return
        try:
            analysis = self.commercial_analyses.get_for_business(
                reference.value, business_id=business_id,
            )
        except CommercialAnalysisNotFound as exc:
            raise ValueError("Profitability must reference an existing Business-scoped landed-cost analysis") from exc
        if analysis.request_id != request.request_id or analysis.scope != request.scope:
            raise ValueError("Landed-cost analysis reference must belong to the exact request and Business scope")
        if not analysis.ranking_complete or any(
            result.status is not LandedCostStatus.COMPLETE
            or result.total_landed_cost_per_tonne is None
            or result.gross_margin_per_tonne is None
            or result.gross_margin_percent is None
            for result in analysis.results
        ):
            raise ValueError("Profitability requires complete landed-cost and gross-margin results for every analyzed offer")
        snapshots = analysis.scenario_snapshots
        if any(
            snapshot.selling_price_per_tonne is None
            or snapshot.selling_price_currency is None
            or snapshot.selling_price_fx_rate_to_base is None
            for snapshot in snapshots
        ):
            raise ValueError("Profitability requires explicit selling price, currency, and FX in the landed-cost snapshot")
        # Missing operational inputs remain an INCOMPLETE readiness result;
        # only fully supplied selling terms are compared with the stored snapshot.
        if any(key not in by_key for key in (
            "selling_price", "selling_currency", "selling_fx_rate", "saleable_quantity",
        )):
            return
        # The operational inputs must identify the same selling terms used by
        # the persisted calculation; accepting a second, conflicting set would
        # make the readiness result unrelated to the stored margin.
        from decimal import Decimal, InvalidOperation
        try:
            supplied_price = Decimal(by_key["selling_price"].value)
            supplied_fx = Decimal(by_key["selling_fx_rate"].value)
            saleable_quantity = Decimal(by_key["saleable_quantity"].value)
            selling_currency = by_key["selling_currency"].value
        except (KeyError, InvalidOperation, ValueError) as exc:
            raise ValueError("Profitability requires numeric selling price, selling FX, and saleable quantity") from exc
        if (
            not supplied_price.is_finite() or supplied_price <= 0
            or not supplied_fx.is_finite() or supplied_fx <= 0
            or not saleable_quantity.is_finite() or saleable_quantity <= 0
        ):
            raise ValueError("Profitability selling price, FX, and saleable quantity must be positive finite values")
        if any(
            Decimal(snapshot.selling_price_per_tonne) != supplied_price
            or snapshot.selling_price_currency != selling_currency
            or Decimal(snapshot.selling_price_fx_rate_to_base) != supplied_fx
            for snapshot in snapshots
        ):
            raise ValueError("Profitability selling inputs must exactly match every persisted landed-cost scenario snapshot")
        if any(result.base_currency != analysis.base_currency for result in analysis.results):
            raise ValueError("Profitability landed-cost results must share the persisted analysis base currency")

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

        self._validate_profitability_reference(
            request=request, business_id=business_id, inputs=inputs,
        )
        fingerprints = self._module_fingerprints(
            inputs, request.selected_operational_modules, assessed_at,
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
