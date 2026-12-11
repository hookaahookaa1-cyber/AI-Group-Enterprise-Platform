"""Provider-neutral JSON codec for TIA criterion-level verification checks."""
from __future__ import annotations
import json
from group_foundation.models import Scope
from .models import VerificationCheck, VerificationOutcome

def dump_verification_check(item: VerificationCheck) -> str:
    return json.dumps({
        "check_id": item.check_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "counterparty_id": item.counterparty_id,
        "criterion_key": item.criterion_key,
        "outcome": item.outcome.value,
        "evidence_ids": list(item.evidence_ids),
        "rationale": item.rationale,
        "reviewed_by": item.reviewed_by,
        "reviewed_at": item.reviewed_at,
    }, separators=(",", ":"), sort_keys=True)

def load_verification_check(raw: str) -> VerificationCheck:
    data = json.loads(raw)
    scope = data["scope"]
    return VerificationCheck(
        check_id=data["check_id"],
        scope=Scope(scope["group_id"], company_id=scope.get("company_id"), business_id=scope.get("business_id")),
        counterparty_id=data["counterparty_id"],
        criterion_key=data["criterion_key"],
        outcome=VerificationOutcome(data["outcome"]),
        evidence_ids=tuple(data["evidence_ids"]),
        rationale=data["rationale"],
        reviewed_by=data["reviewed_by"],
        reviewed_at=data["reviewed_at"],
    )
