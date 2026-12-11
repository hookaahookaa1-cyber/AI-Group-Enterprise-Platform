"""Provider-neutral JSON codec for immutable operational assessment records."""
from __future__ import annotations
import json
from group_foundation.models import Scope
from tia.requests.models import OperationalModule
from .operational import OperationalAnalysisResult, OperationalAnalysisStatus, OperationalInput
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
                "qualified_review_required": value.qualified_review_required,
                "limitations": list(value.limitations),
            }
            for value in item.results
        ],
        "module_fingerprints": [list(value) for value in item.module_fingerprints],
        "input_fingerprint": item.input_fingerprint,
    }, separators=(",", ":"), sort_keys=True)

def load_operational_assessment(raw: str) -> OperationalAssessmentRecord:
    data = json.loads(raw)
    scope = data["scope"]
    return OperationalAssessmentRecord(
        assessment_id=data["assessment_id"],
        request_id=data["request_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        version=data["version"],
        assessed_at=data["assessed_at"],
        inputs=tuple(OperationalInput(**value) for value in data["inputs"]),
        results=tuple(
            OperationalAnalysisResult(
                module=OperationalModule(value["module"]),
                status=OperationalAnalysisStatus(value["status"]),
                required_inputs=tuple(value["required_inputs"]),
                supplied_inputs=tuple(value["supplied_inputs"]),
                missing_inputs=tuple(value["missing_inputs"]),
                qualified_review_required=value["qualified_review_required"],
                limitations=tuple(value["limitations"]),
            )
            for value in data["results"]
        ),
        module_fingerprints=tuple(tuple(value) for value in data["module_fingerprints"]),
        input_fingerprint=data["input_fingerprint"],
    )
