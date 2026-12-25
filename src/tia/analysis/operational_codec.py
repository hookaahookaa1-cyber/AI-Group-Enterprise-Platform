"""Provider-neutral JSON codec for immutable operational assessment records."""
from __future__ import annotations
import json
from group_foundation.models import Scope
from tia.requests.models import OperationalModule
from .operational import (
    OperationalAnalysisResult, OperationalAnalysisStatus, OperationalCalculationStatus, CalculationFreshnessStatus, OperationalInput,
    OperationalInputOrigin, OperationalInputVerificationState,
)
from .operational_records import OperationalAssessmentRecord

def dump_operational_assessment(item: OperationalAssessmentRecord) -> str:
    return json.dumps({
        "assessment_id": item.assessment_id,
        "request_id": item.request_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "version": item.version,
        "assessed_at": item.assessed_at,
        "inputs": [
            {
                "key": value.key,
                "value": value.value,
                "source_reference": value.source_reference,
                "observed_at": value.observed_at,
                "origin": value.origin.value,
                "verification_state": value.verification_state.value,
                "source_evidence_ids": list(value.source_evidence_ids),
                "source_published_at": value.source_published_at,
                "collected_at": value.collected_at,
                "valid_until": value.valid_until,
                "confidence_note": value.confidence_note,
                "assumption_rationale": value.assumption_rationale,
            }
            for value in item.inputs
        ],
        "results": [
            {
                "module": value.module.value,
                "status": value.status.value,
                "required_inputs": list(value.required_inputs),
                "supplied_inputs": list(value.supplied_inputs),
                "missing_inputs": list(value.missing_inputs),
                "stale_inputs": list(value.stale_inputs),
                "qualified_review_required": value.qualified_review_required,
                "limitations": list(value.limitations),
                "calculation_status": value.calculation_status.value,
                "calculation_ref": value.calculation_ref,
                "calculator_id": value.calculator_id,
                "calculator_version": value.calculator_version,
                "calculation_input_fingerprint": value.calculation_input_fingerprint,
                "dependency_calculation_refs": list(value.dependency_calculation_refs),
                "calculation_freshness_status": value.calculation_freshness_status.value,
                "freshness_checked_at": value.freshness_checked_at,
                "calculation_stale_inputs": list(value.calculation_stale_inputs),
                "calculation_unknown_inputs": list(value.calculation_unknown_inputs),
            }
            for value in item.results
        ],
        "module_fingerprints": [list(value) for value in item.module_fingerprints],
        "input_fingerprint": item.input_fingerprint,
    }, separators=(",", ":"), sort_keys=True)

def load_operational_assessment(raw: str) -> OperationalAssessmentRecord:
    data = json.loads(raw)
    scope = data["scope"]

    def load_result(value):
        calculation_status = OperationalCalculationStatus(value.get(
            "calculation_status", OperationalCalculationStatus.NOT_CALCULATED.value,
        ))
        freshness_value = value.get("calculation_freshness_status")
        if freshness_value is None and calculation_status in {
            OperationalCalculationStatus.COMPLETE, OperationalCalculationStatus.INCOMPLETE,
        }:
            # Pre-freshness v1 assessments remain readable but freshness is unknown.
            freshness_value = CalculationFreshnessStatus.UNKNOWN.value
            freshness_checked_at = data["assessed_at"]
            unknown_inputs = ("freshness_metadata_not_recorded",)
        else:
            freshness_value = freshness_value or CalculationFreshnessStatus.NOT_ASSESSED.value
            freshness_checked_at = value.get("freshness_checked_at")
            unknown_inputs = tuple(value.get("calculation_unknown_inputs", ()))
        return OperationalAnalysisResult(
            module=OperationalModule(value["module"]),
            status=OperationalAnalysisStatus(value["status"]),
            required_inputs=tuple(value["required_inputs"]),
            supplied_inputs=tuple(value["supplied_inputs"]),
            missing_inputs=tuple(value["missing_inputs"]),
            stale_inputs=tuple(value.get("stale_inputs", ())),
            qualified_review_required=value["qualified_review_required"],
            limitations=tuple(value["limitations"]),
            calculation_status=calculation_status,
            calculation_ref=value.get("calculation_ref"),
            calculator_id=value.get("calculator_id"),
            calculator_version=value.get("calculator_version"),
            calculation_input_fingerprint=value.get("calculation_input_fingerprint"),
            dependency_calculation_refs=tuple(value.get("dependency_calculation_refs", ())),
            calculation_freshness_status=CalculationFreshnessStatus(freshness_value),
            freshness_checked_at=freshness_checked_at,
            calculation_stale_inputs=tuple(value.get("calculation_stale_inputs", ())),
            calculation_unknown_inputs=unknown_inputs,
        )

    return OperationalAssessmentRecord(
        assessment_id=data["assessment_id"],
        request_id=data["request_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        version=data["version"],
        assessed_at=data["assessed_at"],
        inputs=tuple(OperationalInput(
            key=value["key"], value=value["value"],
            source_reference=value.get("source_reference"),
            observed_at=value.get("observed_at"),
            origin=OperationalInputOrigin(value.get("origin", OperationalInputOrigin.UNCLASSIFIED.value)),
            verification_state=OperationalInputVerificationState(value.get(
                "verification_state", OperationalInputVerificationState.UNASSESSED.value,
            )),
            source_evidence_ids=tuple(value.get("source_evidence_ids", ())),
            source_published_at=value.get("source_published_at"),
            collected_at=value.get("collected_at"),
            valid_until=value.get("valid_until"),
            confidence_note=value.get("confidence_note"),
            assumption_rationale=value.get("assumption_rationale"),
        ) for value in data["inputs"]),
        results=tuple(load_result(value) for value in data["results"]),
        module_fingerprints=tuple(tuple(value) for value in data["module_fingerprints"]),
        input_fingerprint=data["input_fingerprint"],
    )
