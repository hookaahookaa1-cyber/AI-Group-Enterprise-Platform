"""Provider-neutral JSON codec for immutable TIA reports."""
from __future__ import annotations
import json
from group_foundation.models import Scope
from .models import ReportSection, TIAReport

def dump_tia_report(item: TIAReport) -> str:
    return json.dumps({
        "report_id": item.report_id,
        "request_id": item.request_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "generated_by": item.generated_by,
        "generated_at": item.generated_at,
        "title": item.title,
        "sections": [
            {
                "heading": section.heading,
                "body": section.body,
                "evidence_ids": list(section.evidence_ids),
            }
            for section in item.sections
        ],
        "counterparty_ids": list(item.counterparty_ids),
        "discovery_candidate_ids": list(item.discovery_candidate_ids),
        "rfq_ids": list(item.rfq_ids),
        "offer_ids": list(item.offer_ids),
        "verification_check_ids": list(item.verification_check_ids),
        "analysis_ids": list(item.analysis_ids),
        "risk_review_ids": list(item.risk_review_ids),
        "evidence_ids": list(item.evidence_ids),
        "open_items": list(item.open_items),
        "limitations": list(item.limitations),
        "markdown": item.markdown,
    }, separators=(",", ":"), sort_keys=True)

def load_tia_report(raw: str) -> TIAReport:
    data = json.loads(raw)
    scope = data["scope"]
    return TIAReport(
        report_id=data["report_id"],
        request_id=data["request_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        generated_by=data["generated_by"],
        generated_at=data["generated_at"],
        title=data["title"],
        sections=tuple(
            ReportSection(
                heading=item["heading"],
                body=item["body"],
                evidence_ids=tuple(item["evidence_ids"]),
            )
            for item in data["sections"]
        ),
        counterparty_ids=tuple(data["counterparty_ids"]),
        discovery_candidate_ids=tuple(data["discovery_candidate_ids"]),
        rfq_ids=tuple(data["rfq_ids"]),
        offer_ids=tuple(data["offer_ids"]),
        verification_check_ids=tuple(data["verification_check_ids"]),
        analysis_ids=tuple(data["analysis_ids"]),
        risk_review_ids=tuple(data["risk_review_ids"]),
        evidence_ids=tuple(data["evidence_ids"]),
        open_items=tuple(data["open_items"]),
        limitations=tuple(data["limitations"]),
        markdown=data["markdown"],
    )
