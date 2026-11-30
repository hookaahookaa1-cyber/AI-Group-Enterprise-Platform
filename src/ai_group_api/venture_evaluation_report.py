"""Authenticated HTTP boundary for immutable venture recommendation reports."""
from __future__ import annotations

from decimal import Decimal
from typing import Literal

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_operating_systems.strategy.venture_evaluation import (
    VentureEvaluationNotFound,
)
from group_operating_systems.strategy.venture_evaluation_report import (
    ClaimClassification, VentureRecommendation, VentureEvaluationClaim,
    VentureReportSection, VentureReportError,
    VentureEvaluationReportNotFound, VentureEvaluationReportConflict,
    build_venture_evaluation_report,
)
from .dependencies import get_trusted_context, require_csrf


class ClaimInput(BaseModel):
    claim_id: str = Field(min_length=1, max_length=128)
    statement: str = Field(min_length=1, max_length=5000)
    classification: Literal["sourced_fact", "estimate", "assumption", "recommendation"]
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    assumption_refs: list[str] = Field(default_factory=list, max_length=100)
    rationale: str = Field(default="", max_length=5000)


class ReportSectionInput(BaseModel):
    section_key: str = Field(min_length=1, max_length=128)
    narrative: str = Field(min_length=1, max_length=20000)
    claim_refs: list[str] = Field(default_factory=list, max_length=200)
    evidence_refs: list[str] = Field(default_factory=list, max_length=200)
    assumptions: list[str] = Field(default_factory=list, max_length=200)
    unknowns: list[str] = Field(default_factory=list, max_length=200)
    confidence: Decimal = Field(ge=0, le=1)
    confidence_rationale: str = Field(min_length=1, max_length=5000)
    source_quality_notes: str = Field(min_length=1, max_length=5000)
    source_freshness_notes: str = Field(min_length=1, max_length=5000)


class DepartmentOutputInput(BaseModel):
    department_id: str = Field(min_length=1, max_length=16)
    output_refs: list[str] = Field(min_length=1, max_length=100)


class VentureReportCreateInput(BaseModel):
    recommendation: Literal["proceed", "limited_pilot", "more_information", "defer", "reject"]
    recommendation_rationale: str = Field(min_length=1, max_length=10000)
    sections: list[ReportSectionInput] = Field(min_length=12, max_length=12)
    claims: list[ClaimInput] = Field(min_length=1, max_length=500)
    department_output_refs: list[DepartmentOutputInput] = Field(min_length=1, max_length=9)
    independent_review_ref: str = Field(min_length=1, max_length=512)
    independent_reviewer_employee_ref: str = Field(min_length=1, max_length=128)
    preparer_employee_refs: list[str] = Field(min_length=1, max_length=100)
    critical_vetoes: list[str] = Field(default_factory=list, max_length=100)
    pilot_success_criteria: list[str] = Field(default_factory=list, max_length=100)


def _report(report) -> dict[str, object]:
    return {
        "report_id": report.report_id,
        "plan_id": report.plan_id,
        "classification_id": report.classification_id,
        "venture_brief_id": report.venture_brief_id,
        "scope": {
            "group_id": report.scope.group_id,
            "company_id": report.scope.company_id,
            "business_id": report.scope.business_id,
        },
        "recommendation": report.recommendation.value,
        "recommendation_rationale": report.recommendation_rationale,
        "sections": [
            {
                "section_key": item.section_key,
                "narrative": item.narrative,
                "claim_refs": list(item.claim_refs),
                "evidence_refs": list(item.evidence_refs),
                "assumptions": list(item.assumptions),
                "unknowns": list(item.unknowns),
                "confidence": str(item.confidence),
                "confidence_rationale": item.confidence_rationale,
                "source_quality_notes": item.source_quality_notes,
                "source_freshness_notes": item.source_freshness_notes,
            }
            for item in report.sections
        ],
        "claims": [
            {
                "claim_id": item.claim_id,
                "statement": item.statement,
                "classification": item.classification.value,
                "evidence_refs": list(item.evidence_refs),
                "assumption_refs": list(item.assumption_refs),
                "rationale": item.rationale,
            }
            for item in report.claims
        ],
        "department_output_refs": [
            {"department_id": department, "output_refs": list(refs)}
            for department, refs in report.department_output_refs
        ],
        "independent_review_ref": report.independent_review_ref,
        "independent_reviewer_employee_ref": report.independent_reviewer_employee_ref,
        "preparer_employee_refs": list(report.preparer_employee_refs),
        "critical_vetoes": list(report.critical_vetoes),
        "pilot_success_criteria": list(report.pilot_success_criteria),
        "owner_decision_required": report.owner_decision_required,
        "requires_owner_risk_acceptance": report.requires_owner_risk_acceptance,
        "formation_authorized": report.formation_authorized,
        "external_commitments_authorized": report.external_commitments_authorized,
    }


def register_venture_report_routes(app, *, evaluation_service, report_service) -> None:
    if evaluation_service is None or report_service is None:
        raise ValueError("Foundation-authorized evaluation and report services are required")

    def translate_error(exc):
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="venture_report_access_denied") from exc
        if isinstance(exc, VentureEvaluationNotFound):
            raise HTTPException(status_code=404, detail="venture_evaluation_not_found") from exc
        if isinstance(exc, VentureEvaluationReportNotFound):
            raise HTTPException(status_code=404, detail="venture_report_not_found") from exc
        if isinstance(exc, VentureEvaluationReportConflict):
            raise HTTPException(status_code=409, detail="venture_report_conflict") from exc
        if isinstance(exc, VentureReportError) or isinstance(exc, (ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_venture_report_request") from exc
        raise exc

    async def create_report(
        plan_id: str,
        payload: VentureReportCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            plan = evaluation_service.get(
                context, plan_id, correlation_id=request.state.correlation_id,
            )
            sections = tuple(
                VentureReportSection(
                    section_key=item.section_key,
                    narrative=item.narrative,
                    claim_refs=tuple(item.claim_refs),
                    evidence_refs=tuple(item.evidence_refs),
                    assumptions=tuple(item.assumptions),
                    unknowns=tuple(item.unknowns),
                    confidence=item.confidence,
                    confidence_rationale=item.confidence_rationale,
                    source_quality_notes=item.source_quality_notes,
                    source_freshness_notes=item.source_freshness_notes,
                )
                for item in payload.sections
            )
            claims = tuple(
                VentureEvaluationClaim(
                    claim_id=item.claim_id,
                    statement=item.statement,
                    classification=ClaimClassification(item.classification),
                    evidence_refs=tuple(item.evidence_refs),
                    assumption_refs=tuple(item.assumption_refs),
                    rationale=item.rationale,
                )
                for item in payload.claims
            )
            outputs = tuple(
                (item.department_id, tuple(item.output_refs))
                for item in payload.department_output_refs
            )
            report = build_venture_evaluation_report(
                plan,
                report_id="VER-" + __import__("uuid").uuid4().hex.upper(),
                recommendation=VentureRecommendation(payload.recommendation),
                recommendation_rationale=payload.recommendation_rationale,
                sections=sections,
                claims=claims,
                department_output_refs=outputs,
                independent_review_ref=payload.independent_review_ref,
                independent_reviewer_employee_ref=payload.independent_reviewer_employee_ref,
                preparer_employee_refs=tuple(payload.preparer_employee_refs),
                critical_vetoes=tuple(payload.critical_vetoes),
                pilot_success_criteria=tuple(payload.pilot_success_criteria),
            )
            saved = report_service.create(
                context, report, correlation_id=request.state.correlation_id,
            )
            return _report(saved)
        except Exception as exc:
            translate_error(exc)

    async def get_report(
        report_id: str,
        request: Request,
        context=Depends(get_trusted_context),
    ):
        try:
            return _report(report_service.get(
                context, report_id, correlation_id=request.state.correlation_id,
            ))
        except Exception as exc:
            translate_error(exc)

    async def list_reports(
        request: Request,
        group_id: str = Query(min_length=1, max_length=128),
        company_id: str | None = Query(default=None, max_length=128),
        business_id: str | None = Query(default=None, max_length=128),
        limit: int = Query(default=100, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            reports = report_service.list_for_scope(
                context, Scope(group_id, company_id=company_id, business_id=business_id),
                limit=limit, correlation_id=request.state.correlation_id,
            )
            return {"items": [_report(item) for item in reports], "count": len(reports)}
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-plans/{plan_id}/reports",
        create_report, methods=["POST"], status_code=201,
        tags=["strategy-venture-reports"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-reports/{report_id}",
        get_report, methods=["GET"], tags=["strategy-venture-reports"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-reports",
        list_reports, methods=["GET"], tags=["strategy-venture-reports"],
    )
