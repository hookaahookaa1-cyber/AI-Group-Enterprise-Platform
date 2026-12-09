"""Authenticated API for evidence-backed offer risk reviews and TIA reports."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from tia.analysis.risk import RiskDisposition, RiskFlag, RiskReview, RiskSeverity
from tia.evidence.sqlite_repository import EvidenceNotFound
from tia.requests.sqlite_repository import TradeRequestNotFound
from .dependencies import get_trusted_context, require_csrf


class TIARiskFlagInput(BaseModel):
    risk_key: str = Field(min_length=1, max_length=128)
    severity: RiskSeverity
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_ids: list[str] = Field(min_length=1, max_length=100)
    mitigation: str = Field(default="", max_length=3000)


class TIARiskReviewCreateInput(BaseModel):
    disposition: RiskDisposition
    rationale: str = Field(min_length=1, max_length=10000)
    flags: list[TIARiskFlagInput] = Field(min_length=1, max_length=100)


class TIAReportGenerateInput(BaseModel):
    request_id: str = Field(min_length=1, max_length=128)
    additional_open_items: list[str] = Field(default_factory=list, max_length=200)


def _risk_review_payload(item: RiskReview) -> dict[str, object]:
    return {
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
    }


def _report_payload(item) -> dict[str, object]:
    return {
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
    }


def register_tia_reporting_routes(app, tia_application) -> None:
    if tia_application is None:
        raise ValueError("A Foundation-authorized TIA application is required")

    def translate_error(exc: Exception) -> None:
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="tia_access_denied") from exc
        if isinstance(exc, (TradeRequestNotFound, EvidenceNotFound)):
            raise HTTPException(status_code=404, detail="tia_report_source_not_found") from exc
        if isinstance(exc, (ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_tia_review_or_report") from exc
        raise exc

    async def create_risk_review(
        offer_id: str,
        payload: TIARiskReviewCreateInput,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            review = tia_application.record_offer_risk_review_as(
                context,
                offer_id=offer_id,
                business_id=business_id,
                disposition=payload.disposition,
                rationale=payload.rationale,
                flags=tuple(
                    RiskFlag(
                        risk_key=flag.risk_key,
                        severity=flag.severity,
                        rationale=flag.rationale,
                        evidence_ids=tuple(flag.evidence_ids),
                        mitigation=flag.mitigation,
                    )
                    for flag in payload.flags
                ),
                reviewed_at=datetime.now(timezone.utc).isoformat(),
            )
            return _risk_review_payload(review)
        except Exception as exc:
            translate_error(exc)

    async def generate_report(
        payload: TIAReportGenerateInput,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            report = tia_application.generate_report_as(
                context,
                request_id=payload.request_id,
                business_id=business_id,
                generated_at=datetime.now(timezone.utc).isoformat(),
                additional_open_items=tuple(payload.additional_open_items),
            )
            return _report_payload(report)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/offers/{offer_id}/risk-reviews", create_risk_review,
        methods=["POST"], status_code=201, tags=["tia-risk"],
    )
    app.add_api_route(
        "/api/v1/tia/reports", generate_report,
        methods=["POST"], status_code=201, tags=["tia-reporting"],
    )
