"""Provider-neutral JSON codec for manually reviewed TIA offer risks."""
from __future__ import annotations
import json
from group_foundation.models import Scope
from .risk import RiskDisposition, RiskFlag, RiskReview, RiskSeverity

def dump_risk_review(item: RiskReview) -> str:
    return json.dumps({
        "review_id": item.review_id,
        "offer_id": item.offer_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "reviewer_id": item.reviewer_id,
        "reviewed_at": item.reviewed_at,
        "disposition": item.disposition.value,
        "rationale": item.rationale,
        "flags": [
            {
                "risk_key": flag.risk_key,
                "severity": flag.severity.value,
                "rationale": flag.rationale,
                "evidence_ids": list(flag.evidence_ids),
                "mitigation": flag.mitigation,
            }
            for flag in item.flags
        ],
    }, separators=(",", ":"), sort_keys=True)

def load_risk_review(raw: str) -> RiskReview:
    data = json.loads(raw)
    scope = data["scope"]
    return RiskReview(
        review_id=data["review_id"],
        offer_id=data["offer_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        reviewer_id=data["reviewer_id"],
        reviewed_at=data["reviewed_at"],
        disposition=RiskDisposition(data["disposition"]),
        rationale=data["rationale"],
        flags=tuple(
            RiskFlag(
                risk_key=flag["risk_key"],
                severity=RiskSeverity(flag["severity"]),
                rationale=flag["rationale"],
                evidence_ids=tuple(flag["evidence_ids"]),
                mitigation=flag.get("mitigation", ""),
            )
            for flag in data["flags"]
        ),
    )

