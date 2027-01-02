"""Authenticated HTTP routes for TIA trade-request intake and retrieval."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from tia.analysis.operational import (
    OperationalInput, OperationalInputOrigin, OperationalInputVerificationState,
)
from tia.analysis.operational_repository import OperationalAssessmentAlreadyExists
from tia.application import (
    TIARequestIdempotencyConflict, TIAResearchAttemptAlreadyClaimed,
    TIAResearchIntegrationError,
)
from group_operating_systems.research.search_disclosure import search_request_payload_sha256
from tia.requests.models import (
    BuyerMode, OperationalModule, ProductRequirements, RequestCompleteness,
    RequestStage, TradeRequest, TradeRequestStatus, TradeType,
)
from tia.requests.progressive_requirements import assess_product_requirements
from tia.discovery.models import CandidateSeed
from tia.discovery.sqlite_repository import DiscoveryCandidateNotFound
from tia.companies.models import CounterpartyRole
from tia.requests.sqlite_repository import (
    TradeRequestAlreadyExists, TradeRequestConcurrencyConflict, TradeRequestNotFound,
)
from .dependencies import get_trusted_context, require_csrf


class TIAScopeInput(BaseModel):
    group_id: str = Field(min_length=1, max_length=128)
    company_id: str | None = Field(default=None, max_length=128)
    business_id: str = Field(min_length=1, max_length=128)

    def to_scope(self) -> Scope:
        return Scope(self.group_id, company_id=self.company_id, business_id=self.business_id)


class TIAProductRequirementsInput(BaseModel):
    product_name: str = Field(min_length=1, max_length=300)
    grade_or_intended_use: str | None = Field(default=None, min_length=1, max_length=500)
    epa_dha_min_pct: Decimal | None = Field(default=None, ge=0, le=100)
    ffa_max_pct: Decimal | None = Field(default=None, ge=0, le=100)
    volatile_moisture_max_pct: Decimal | None = Field(default=None, ge=0, le=100)
    insoluble_impurities_max_pct: Decimal | None = Field(default=None, ge=0, le=100)
    other_requirements: list[str] = Field(default_factory=list, max_length=100)


class TIATradeRequestCreateInput(BaseModel):
    scope: TIAScopeInput
    title: str = Field(min_length=1, max_length=300)
    buyer_mode: BuyerMode = BuyerMode.BUYER_FIRST
    product: TIAProductRequirementsInput
    target_countries: list[str] = Field(default_factory=list, max_length=100)
    annual_quantity_tonnes: Decimal | None = Field(default=None, gt=0)
    trial_lot_min_tonnes: Decimal | None = Field(default=None, gt=0)
    trial_lot_max_tonnes: Decimal | None = Field(default=None, gt=0)
    destination_ports: list[str] = Field(default_factory=list, max_length=100)
    trade_type: TradeType = TradeType.UNSPECIFIED
    supplier_countries: list[str] = Field(default_factory=list, max_length=100)
    origin_countries: list[str] = Field(default_factory=list, max_length=100)
    buyer_country: str | None = Field(default=None, min_length=1, max_length=120)
    destination_country: str | None = Field(default=None, min_length=1, max_length=120)
    transit_countries: list[str] = Field(default_factory=list, max_length=100)
    selected_operational_modules: list[OperationalModule] = Field(default_factory=list, max_length=7)
    open_questions: list[str] = Field(default_factory=list, max_length=100)


class TIATradeRequestTransitionInput(BaseModel):
    expected_version: int = Field(ge=1)
    target_status: TradeRequestStatus


class TIADiscoveryCandidateSeedInput(BaseModel):
    legal_name: str = Field(min_length=1, max_length=500)
    country: str = Field(min_length=1, max_length=120)
    roles: list[CounterpartyRole] = Field(min_length=1, max_length=8)
    source_url: str = Field(min_length=8, max_length=2048)
    source_name: str = Field(min_length=1, max_length=300)
    discovered_at: str = Field(min_length=1, max_length=80)
    website_url: str | None = Field(default=None, max_length=2048)


class TIADiscoveryCandidateIngestInput(BaseModel):
    candidates: list[TIADiscoveryCandidateSeedInput] = Field(min_length=1, max_length=500)


class TIADiscoveryCandidateDecisionInput(BaseModel):
    decision: str = Field(pattern="^(accept|reject)$")


class TIAResearchDeskSubsetInput(BaseModel):
    query_ids: list[str] = Field(min_length=1, max_length=100)


class TIAResearchDeskRetryInput(BaseModel):
    prior_run_id: str = Field(min_length=1, max_length=128)
    query_ids: list[str] | None = Field(default=None, min_length=1, max_length=100)


class TIAOperationalInputPayload(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=4000)
    source_reference: str | None = Field(default=None, min_length=1, max_length=500)
    observed_at: str | None = Field(default=None, min_length=1, max_length=80)
    origin: OperationalInputOrigin = OperationalInputOrigin.UNCLASSIFIED
    verification_state: OperationalInputVerificationState = OperationalInputVerificationState.UNASSESSED
    source_evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    source_published_at: str | None = Field(default=None, min_length=1, max_length=80)
    collected_at: str | None = Field(default=None, min_length=1, max_length=80)
    valid_until: str | None = Field(default=None, min_length=1, max_length=80)
    confidence_note: str | None = Field(default=None, min_length=1, max_length=1000)
    assumption_rationale: str | None = Field(default=None, min_length=1, max_length=2000)

class TIAOperationalAssessmentInput(BaseModel):
    inputs: list[TIAOperationalInputPayload] = Field(default_factory=list, max_length=200)


def _request_payload(record: TradeRequest) -> dict[str, object]:
    product = record.product
    return {
        "request_id": record.request_id,
        "scope": {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        },
        "title": record.title,
        "buyer_mode": record.buyer_mode.value,
        "product": {
            "product_name": product.product_name,
            "grade_or_intended_use": product.grade_or_intended_use,
            "epa_dha_min_pct": str(product.epa_dha_min_pct) if product.epa_dha_min_pct is not None else None,
            "ffa_max_pct": str(product.ffa_max_pct) if product.ffa_max_pct is not None else None,
            "volatile_moisture_max_pct": str(product.volatile_moisture_max_pct) if product.volatile_moisture_max_pct is not None else None,
            "insoluble_impurities_max_pct": str(product.insoluble_impurities_max_pct) if product.insoluble_impurities_max_pct is not None else None,
            "other_requirements": list(product.other_requirements),
        },
        "target_countries": list(record.target_countries),
        "annual_quantity_tonnes": str(record.annual_quantity_tonnes) if record.annual_quantity_tonnes is not None else None,
        "trial_lot_min_tonnes": str(record.trial_lot_min_tonnes) if record.trial_lot_min_tonnes is not None else None,
        "trial_lot_max_tonnes": str(record.trial_lot_max_tonnes) if record.trial_lot_max_tonnes is not None else None,
        "destination_ports": list(record.destination_ports),
        "trade_type": record.trade_type.value,
        "supplier_countries": list(record.supplier_countries),
        "origin_countries": list(record.origin_countries),
        "buyer_country": record.buyer_country,
        "destination_country": record.destination_country,
        "transit_countries": list(record.transit_countries),
        "selected_operational_modules": [item.value for item in record.selected_operational_modules],
        "open_questions": list(record.open_questions),
        "status": record.status.value,
        "version": record.version,
        "created_by": record.created_by,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
        "completeness": {
            "missing_fields": list(record.completeness.missing_fields),
            "open_questions": list(record.completeness.open_questions),
        },
    }


def _research_desk_plan_payload(plan) -> dict[str, object]:
    """Project the trusted Research Desk plan into a JSON-safe API response."""
    country_map = plan.adaptive_country_map
    discovery = plan.discovery_plan
    handoff = plan.query_handoff
    exploratory_plan = getattr(plan, "exploratory_plan", None)
    return {
        "request_id": plan.request_id,
        "request_version": plan.request_version,
        "product_key": plan.product_key,
        "reference_snapshot": {
            "snapshot_id": plan.reference_snapshot_id,
            "version": plan.reference_snapshot_version,
        } if plan.reference_snapshot_id is not None else None,
        "disposition": plan.disposition,
        "disposition_reason": plan.disposition_reason,
        "query_count": plan.query_count,
        "source_target_count": plan.source_target_count,
        "coverage_denominator": plan.coverage_denominator,
        "uncovered_cells": plan.uncovered_cells,
        "specification_terms": list(plan.specification_terms),
        "input_issues": [
            {
                "code": issue.code,
                "detail": issue.detail,
                "project_id": issue.project_id,
                "finding_id": issue.finding_id,
            }
            for issue in plan.input_issues
        ],
        "adaptive_country_map": None if country_map is None else {
            "map_version": country_map.map_version,
            "selected_count": country_map.selected_count,
            "exploratory_count": country_map.exploratory_count,
            "deferred_count": country_map.deferred_count,
            "content_digest": country_map.content_digest,
            "candidates": [
                {
                    "country_code": item.country_code,
                    "country_name": item.country_name,
                    "role": item.role,
                    "evidence_states": list(item.evidence_states),
                    "evidence_refs": list(item.evidence_refs),
                    "source_bindings": [
                        {"source_id": source_id, "source_version": source_version}
                        for source_id, source_version in item.source_bindings
                    ],
                    "observed_times": list(item.observed_times),
                    "expiry_times": list(item.expiry_times),
                    "explicit_constraint": item.explicit_constraint,
                    "disposition": item.disposition,
                    "disposition_reason": item.disposition_reason,
                }
                for item in country_map.candidates
            ],
        },
        "discovery_plan": None if discovery is None else {
            "plan_version": discovery.plan_version,
            "content_digest": discovery.content_digest,
            "coverage_denominator": discovery.coverage_denominator,
            "covered_cells": discovery.covered_cells,
            "uncovered_cells": discovery.uncovered_cells,
            "targets": [
                {
                    "country_code": item.country_code,
                    "country_name": item.country_name,
                    "country_role": item.country_role,
                    "language": item.language,
                    "commodity_category": item.commodity_category,
                    "source_category": item.source_category,
                    "source_id": item.source_id,
                    "source_version": item.source_version,
                    "profile_version": item.profile_version,
                    "canonical_domain": item.canonical_domain,
                }
                for item in discovery.targets
            ],
            "coverage": [
                {
                    "country_code": item.country_code,
                    "country_role": item.country_role,
                    "language": item.language,
                    "commodity_category": item.commodity_category,
                    "source_category": item.source_category,
                    "disposition": item.disposition,
                    "matched_target_count": item.matched_target_count,
                }
                for item in discovery.coverage
            ],
            "unmapped_country_leads": [
                {
                    "country_code": item.country_code,
                    "source_category": item.source_category,
                    "languages": list(item.languages),
                    "commodity_categories": list(item.commodity_categories),
                    "source_ids": list(item.source_ids),
                    "disposition": item.disposition,
                }
                for item in discovery.unmapped_country_leads
            ],
        },
        "query_handoff": None if handoff is None else {
            "discovery_plan_digest": handoff.discovery_plan_digest,
            "source_target_count": handoff.source_target_count,
            "unique_query_cell_count": handoff.unique_query_cell_count,
            "catalogue_covered_query_cell_count": handoff.catalogue_covered_query_cell_count,
            "query_plan": {
                "plan_version": handoff.query_plan.plan_version,
                "content_digest": handoff.query_plan.content_digest,
                "queries": [
                    {
                        "query_id": item.query_id,
                        "language": item.language,
                        "country_code": item.country_code,
                        "country_name": item.country_name,
                        "country_role": item.country_role,
                        "source_category": item.source_category,
                        "product_terms": list(item.product_terms),
                        "specification_terms": list(item.specification_terms),
                        "supplier_terms": list(item.supplier_terms),
                        "source_terms": list(item.source_terms),
                        "query_text": item.query_text,
                    }
                    for item in handoff.query_plan.queries
                ],
            },
        },
        "exploratory_plan": None if exploratory_plan is None else {
            "plan_version": exploratory_plan.plan_version,
            "content_digest": plan.exploratory_plan.content_digest,
            "uncovered_reasons": list(plan.exploratory_plan.uncovered_reasons),
            "query_count": len(plan.exploratory_plan.queries),
            "queries": [
                {
                    "query_id": item.query_id,
                    "language": item.language,
                    "country_text": getattr(item, "country_text", None),
                    "country_code_hint": getattr(item, "country_code_hint", None),
                    "country_role_hint": getattr(item, "country_role_hint", None),
                    "source_category": item.source_category,
                    "product_terms": list(item.product_terms),
                    "specification_terms": list(item.specification_terms),
                    "supplier_terms": list(item.supplier_terms),
                    "source_terms": list(item.source_terms),
                    "query_text": item.query_text,
                    "country_evidence_state": getattr(item, "country_evidence_state", "UNKNOWN"),
                    "terms_evidence_state": item.terms_evidence_state,
                    "country_producer": getattr(item, "country_producer", None),
                    "terms_producer": item.terms_producer,
                    "country_confidence": getattr(item, "country_confidence", None),
                    "terms_confidence": item.terms_confidence,
                    "country_source_refs": list(getattr(item, "country_source_refs", ())),
                    "terms_source_refs": list(item.terms_source_refs),
                    "disposition": item.exploratory_disposition,
                    "reason_codes": list(getattr(item, "reason_codes", ())),
                }
                for item in plan.exploratory_plan.queries
            ],
        },
    }


def _research_desk_run_payload(outcome) -> dict[str, object]:
    """Serialize provider-attributed lead-only executions without exposing internal receipts."""
    def provider_execution_payload(execution):
        result = execution.search_result
        coverage = execution.coverage
        return {
            "provider_id": result.provider_id,
            "provider_version": result.provider_version,
            "search_result": {
                "request_id": result.request_id,
                "request_version": result.request_version,
                "plan_digest": result.plan_digest,
                "completed_at": result.completed_at,
                "usage_units": result.usage_units,
                "partial": result.partial,
                "attempted_query_ids": list(result.attempted_query_ids),
                "completed_query_ids": list(result.completed_query_ids),
                "incomplete_query_ids": list(result.incomplete_query_ids),
                "not_started_query_ids": list(result.not_started_query_ids),
                "failures": [
                    {"query_id": item.query_id, "category": item.category, "retryable": item.retryable}
                    for item in result.failures
                ],
                "leads": [
                    {
                        "lead_id": item.lead_id, "request_id": item.request_id,
                        "request_version": item.request_version, "plan_digest": item.plan_digest,
                        "query_id": item.query_id, "rank": item.rank, "url": item.url,
                        "title": item.title, "snippet": item.snippet, "observed_at": item.observed_at,
                        "language": item.language, "country_code": item.country_code,
                        "country_role": item.country_role, "source_category": item.source_category,
                        "country_text": item.country_text, "country_code_hint": item.country_code_hint,
                        "country_role_hint": item.country_role_hint,
                        "country_evidence_state": item.country_evidence_state,
                        "language_evidence_state": getattr(item, "language_evidence_state", "UNKNOWN"),
                        "query_disposition": getattr(item, "query_disposition", "CANONICAL"),
                        "reason_codes": list(item.reason_codes),
                        "country_producer": item.country_producer,
                        "language_producer": getattr(item, "language_producer", None),
                        "country_confidence": item.country_confidence,
                        "language_confidence": getattr(item, "language_confidence", None),
                        "country_source_refs": list(item.country_source_refs),
                        "language_source_refs": list(getattr(item, "language_source_refs", ())),
                        "provider_id": item.provider_id, "provider_version": item.provider_version,
                        "evidence_status": item.evidence_status,
                    }
                    for item in result.leads
                ],
            },
            "coverage": {
                "planned_query_count": coverage.planned_query_count,
                "attempted_query_count": coverage.attempted_query_count,
                "successful_query_count": coverage.successful_query_count,
                "failed_query_count": coverage.failed_query_count,
                "completed_without_results_count": coverage.completed_without_results_count,
                "incomplete_query_count": coverage.incomplete_query_count,
                "not_started_query_count": coverage.not_started_query_count,
                "lead_count": coverage.lead_count,
                "attempted_query_ids": list(coverage.attempted_query_ids),
                "successful_query_ids": list(coverage.successful_query_ids),
                "failed_query_ids": list(coverage.failed_query_ids),
                "incomplete_query_ids": list(coverage.incomplete_query_ids),
                "not_started_query_ids": list(coverage.not_started_query_ids),
                "partial": coverage.partial,
            },
            "usage_status": execution.usage_status,
            "usage_receipt_present": execution.usage_receipt is not None,
        }

    execution = outcome.execution
    if execution is None:
        return {
            "plan": _research_desk_plan_payload(outcome.plan), "execution": None,
            "provider_executions": [],
            "fallback_used": bool(getattr(outcome, "fallback_used", False)),
            "fallback_reason": getattr(outcome, "fallback_reason", None),
            "failover_summary": None,
            "run_id": getattr(outcome, "run_id", None),
            "coverage_persistence_status": getattr(outcome, "coverage_persistence_status", "NOT_CONFIGURED"),
            "prior_run_id": getattr(outcome, "prior_run_id", None),
        }
    result = execution.search_result
    coverage = execution.coverage
    return {
        "plan": _research_desk_plan_payload(outcome.plan),
        "execution": {
            "search_result": {
                "request_id": result.request_id,
                "request_version": result.request_version,
                "plan_digest": result.plan_digest,
                "provider_id": result.provider_id,
                "provider_version": result.provider_version,
                "completed_at": result.completed_at,
                "usage_units": result.usage_units,
                "partial": result.partial,
                "attempted_query_ids": list(result.attempted_query_ids),
                "completed_query_ids": list(result.completed_query_ids),
                "incomplete_query_ids": list(result.incomplete_query_ids),
                "not_started_query_ids": list(result.not_started_query_ids),
                "failures": [
                    {
                        "query_id": item.query_id,
                        "category": item.category,
                        "retryable": item.retryable,
                    }
                    for item in result.failures
                ],
                "leads": [
                    {
                        "lead_id": item.lead_id,
                        "request_id": item.request_id,
                        "request_version": item.request_version,
                        "plan_digest": item.plan_digest,
                        "query_id": item.query_id,
                        "rank": item.rank,
                        "url": item.url,
                        "title": item.title,
                        "snippet": item.snippet,
                        "observed_at": item.observed_at,
                        "language": item.language,
                        "country_code": item.country_code,
                        "country_role": item.country_role,
                        "source_category": item.source_category,
                        "country_text": item.country_text,
                        "country_code_hint": item.country_code_hint,
                        "country_role_hint": item.country_role_hint,
                        "country_evidence_state": item.country_evidence_state,
                        "language_evidence_state": getattr(item, "language_evidence_state", "UNKNOWN"),
                        "query_disposition": getattr(item, "query_disposition", "CANONICAL"),
                        "reason_codes": list(item.reason_codes),
                        "country_producer": item.country_producer,
                        "language_producer": getattr(item, "language_producer", None),
                        "country_confidence": item.country_confidence,
                        "language_confidence": getattr(item, "language_confidence", None),
                        "country_source_refs": list(item.country_source_refs),
                        "language_source_refs": list(getattr(item, "language_source_refs", ())),
                        "provider_id": item.provider_id,
                        "provider_version": item.provider_version,
                        "evidence_status": item.evidence_status,
                    }
                    for item in result.leads
                ],
            },
            "coverage": {
                "planned_query_count": coverage.planned_query_count,
                "attempted_query_count": coverage.attempted_query_count,
                "successful_query_count": coverage.successful_query_count,
                "failed_query_count": coverage.failed_query_count,
                "completed_without_results_count": coverage.completed_without_results_count,
                "incomplete_query_count": coverage.incomplete_query_count,
                "not_started_query_count": coverage.not_started_query_count,
                "lead_count": coverage.lead_count,
                "attempted_query_ids": list(coverage.attempted_query_ids),
                "successful_query_ids": list(coverage.successful_query_ids),
                "failed_query_ids": list(coverage.failed_query_ids),
                "incomplete_query_ids": list(coverage.incomplete_query_ids),
                "not_started_query_ids": list(coverage.not_started_query_ids),
                "partial": coverage.partial,
            },
            "usage_status": execution.usage_status,
            "usage_receipt_present": execution.usage_receipt is not None,
        },
        "provider_executions": [
            {
                "provider_id": provider_id,
                "provider_version": provider_version,
                **provider_execution_payload(provider_run),
            }
            for provider_id, provider_version, provider_run
            in getattr(outcome, "provider_executions", ())
        ],
        "fallback_used": bool(getattr(outcome, "fallback_used", False)),
        "fallback_reason": getattr(outcome, "fallback_reason", None),
        "failover_summary": (
            {
                "primary_provider_id": outcome.failover_summary.primary_provider_id,
                "fallback_provider_id": outcome.failover_summary.fallback_provider_id,
                "fallback_used": outcome.failover_summary.fallback_used,
                "fallback_blocked_reason": outcome.failover_summary.fallback_blocked_reason,
                "completed_query_ids": list(outcome.failover_summary.completed_query_ids),
                "failed_query_ids": list(outcome.failover_summary.failed_query_ids),
                "leads": [
                    {
                        "provider_id": item.provider_id, "query_id": item.lead.query_id,
                        "rank": item.lead.rank, "url": item.lead.url,
                        "title": item.lead.title, "snippet": item.lead.snippet,
                        "observed_at": item.lead.observed_at,
                    }
                    for item in outcome.failover_summary.leads
                ],
            }
            if getattr(outcome, "failover_summary", None) is not None else None
        ),
        "run_id": getattr(outcome, "run_id", None),
        "coverage_persistence_status": getattr(outcome, "coverage_persistence_status", "NOT_CONFIGURED"),
        "prior_run_id": getattr(outcome, "prior_run_id", None),
    }


def register_tia_request_routes(app, tia_application) -> None:
    if tia_application is None:
        raise ValueError("A Foundation-authorized TIA application is required")

    def translate_error(exc: Exception) -> None:
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="tia_access_denied") from exc
        if isinstance(exc, TIAResearchAttemptAlreadyClaimed):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "tia_research_attempt_already_claimed",
                    "run_id": exc.run_id,
                    "next_action": "read_research_run_history_or_retry_for_durable_replay",
                },
            ) from exc
        if isinstance(exc, TIAResearchIntegrationError):
            raise HTTPException(status_code=503, detail="tia_research_integration_unavailable") from exc
        if isinstance(exc, DiscoveryCandidateNotFound):
            raise HTTPException(status_code=404, detail="tia_discovery_candidate_not_found") from exc
        if isinstance(exc, TradeRequestNotFound):
            raise HTTPException(status_code=404, detail="tia_trade_request_not_found") from exc
        if isinstance(exc, (TradeRequestAlreadyExists, TradeRequestConcurrencyConflict)):
            raise HTTPException(status_code=409, detail="tia_trade_request_conflict") from exc
        if isinstance(exc, TIARequestIdempotencyConflict):
            raise HTTPException(
                status_code=409, detail="tia_request_idempotency_conflict",
            ) from exc
        if isinstance(exc, OperationalAssessmentAlreadyExists):
            raise HTTPException(status_code=409, detail="tia_operational_assessment_conflict") from exc
        if isinstance(exc, (ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_tia_trade_request") from exc
        raise exc

    async def create_trade_request(
        payload: TIATradeRequestCreateInput,
        request: Request,
        response: Response,
        idempotency_key: str | None = Header(
            default=None, alias="Idempotency-Key", min_length=1, max_length=256,
        ),
        context=Depends(require_csrf),
    ):
        try:
            product = payload.product
            now = datetime.now(timezone.utc).isoformat()
            record = TradeRequest(
                request_id="REQ-" + uuid4().hex[:16].upper(),
                scope=payload.scope.to_scope(),
                title=payload.title,
                buyer_mode=payload.buyer_mode,
                product=ProductRequirements(
                    product_name=product.product_name,
                    grade_or_intended_use=product.grade_or_intended_use,
                    epa_dha_min_pct=product.epa_dha_min_pct,
                    ffa_max_pct=product.ffa_max_pct,
                    volatile_moisture_max_pct=product.volatile_moisture_max_pct,
                    insoluble_impurities_max_pct=product.insoluble_impurities_max_pct,
                    other_requirements=tuple(product.other_requirements),
                ),
                target_countries=tuple(payload.target_countries),
                annual_quantity_tonnes=payload.annual_quantity_tonnes,
                trial_lot_min_tonnes=payload.trial_lot_min_tonnes,
                trial_lot_max_tonnes=payload.trial_lot_max_tonnes,
                destination_ports=tuple(payload.destination_ports),
                trade_type=payload.trade_type,
                supplier_countries=tuple(payload.supplier_countries),
                origin_countries=tuple(payload.origin_countries),
                buyer_country=payload.buyer_country,
                destination_country=payload.destination_country,
                transit_countries=tuple(payload.transit_countries),
                selected_operational_modules=tuple(payload.selected_operational_modules),
                open_questions=tuple(payload.open_questions),
                created_by="UNTRUSTED_HTTP_CALLER",
                created_at=now,
                completeness=RequestCompleteness(open_questions=tuple(payload.open_questions)),
            )
            if idempotency_key is not None:
                outcome = tia_application.create_trade_request_idempotently_as(
                    context, record, idempotency_key=idempotency_key,
                )
                if outcome.idempotent_replay:
                    response.status_code = 200
                    return {
                        "request_id": outcome.request_id,
                        "idempotent_replay": True,
                    }
                if outcome.request is None:
                    raise RuntimeError("created TIA request outcome is missing its record")
                return {
                    **_request_payload(outcome.request),
                    "idempotent_replay": False,
                }

            created = tia_application.create_trade_request_as(context, record)
            return _request_payload(created)
        except Exception as exc:
            translate_error(exc)

    async def list_trade_requests(
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=100, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            records = tia_application.list_trade_requests_as(
                context, business_id=business_id, limit=limit,
            )
            return {"items": [_request_payload(item) for item in records], "count": len(records)}
        except Exception as exc:
            translate_error(exc)

    async def get_trade_request(
        request_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(get_trusted_context),
    ):
        try:
            record = tia_application.get_trade_request_as(
                context, request_id=request_id, business_id=business_id,
            )
            return _request_payload(record)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests", create_trade_request,
        methods=["POST"], status_code=201, tags=["tia-requests"],
    )
    app.add_api_route(
        "/api/v1/tia/requests", list_trade_requests,
        methods=["GET"], tags=["tia-requests"],
    )
    app.add_api_route(
        "/api/v1/tia/requests/{request_id}", get_trade_request,
        methods=["GET"], tags=["tia-requests"],
    )

    async def get_product_requirements(
        request_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        stage: RequestStage = Query(default=RequestStage.INITIAL_DISCOVERY),
        context=Depends(get_trusted_context),
    ):
        try:
            record = tia_application.get_trade_request_as(
                context, request_id=request_id, business_id=business_id,
            )
            assessment = assess_product_requirements(record, stage=stage)
            return {
                "request_id": record.request_id,
                "request_version": record.version,
                "product_family": assessment.product_family,
                "stage": assessment.stage.value,
                "is_ready_for_stage": assessment.is_ready_for_stage,
                "missing_fields": list(assessment.missing_fields),
                "clarification_questions": list(assessment.clarification_questions),
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/product-requirements",
        get_product_requirements, methods=["GET"], tags=["tia-requests"],
    )

    async def plan_research_desk(
        request_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        """Plan a request-bound adaptive Country Desk; this endpoint performs no search I/O."""
        try:
            correlation_id = getattr(request.state, "correlation_id", None)
            if not isinstance(correlation_id, str) or not correlation_id:
                correlation_id = "tia-research-desk:" + uuid4().hex
            plan = tia_application.plan_country_desk_search_as(
                context,
                request_id=request_id,
                business_id=business_id,
                correlation_id=correlation_id,
            )
            return _research_desk_plan_payload(plan)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/plan",
        plan_research_desk, methods=["POST"], tags=["tia-research"],
    )

    async def prepare_research_desk_search_disclosure(
        request_id: str, request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        idempotency_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=256),
        context=Depends(require_csrf),
    ):
        """Prepare exact outbound query payload for Foundation review; no provider call."""
        try:
            correlation_id = getattr(request.state, "correlation_id", None)
            if not isinstance(correlation_id, str) or not correlation_id:
                correlation_id = "tia-search-disclosure:" + uuid4().hex
            outcome = tia_application.prepare_research_desk_search_disclosure_as(
                context, request_id=request_id, business_id=business_id,
                idempotency_key=idempotency_key, correlation_id=correlation_id,
            )
            return {
                "request_id": outcome.search_request.request_id,
                "request_version": outcome.search_request.request_version,
                "plan_digest": outcome.search_request.plan_digest,
                "payload_sha256": search_request_payload_sha256(outcome.search_request),
                "task_id": outcome.task_id,
                "provider_id": tia_application.country_desk_search_provider_id,
                "provider_version": tia_application.country_desk_search_provider_version,
                "service_id": tia_application.country_desk_search_runtime.service_id,
                "approval_request_id": outcome.approval_request_id,
                "evidence_ref": outcome.evidence_ref,
                "approval_status": outcome.approval_status,
                "expires_at": outcome.expires_at,
                "idempotent_replay": outcome.idempotent_replay,
                "additional_provider_preparations": list(outcome.additional_provider_preparations),
                "queries": [{
                    "query_id": q.query_id, "query_text": q.query_text,
                    "language": q.language, "country_code": q.country_code,
                    "country_role": q.country_role, "country_text": q.country_text,
                    "country_code_hint": q.country_code_hint, "country_role_hint": q.country_role_hint,
                    "source_category": q.source_category, "reason_codes": list(q.reason_codes),
                    "country_source_refs": list(q.country_source_refs),
                    "language_source_refs": list(q.language_source_refs),
                } for q in outcome.search_request.queries],
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/disclosure",
        prepare_research_desk_search_disclosure, methods=["POST"], tags=["tia-research"],
    )

    async def prepare_research_desk_subset_disclosure(
        request_id: str, payload: TIAResearchDeskSubsetInput, request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        idempotency_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=256),
        context=Depends(require_csrf),
    ):
        """Prepare a separately approved fallback disclosure for exact selected query IDs."""
        try:
            correlation_id = getattr(request.state, "correlation_id", None)
            if not isinstance(correlation_id, str) or not correlation_id:
                correlation_id = "tia-search-subset-disclosure:" + uuid4().hex
            outcome = tia_application.prepare_research_desk_fallback_subset_disclosure_as(
                context, request_id=request_id, business_id=business_id,
                query_ids=tuple(payload.query_ids), idempotency_key=idempotency_key,
                correlation_id=correlation_id,
            )
            runtime = tia_application.country_desk_search_fallback_runtime
            return {
                "request_id": outcome.search_request.request_id,
                "request_version": outcome.search_request.request_version,
                "plan_digest": outcome.search_request.plan_digest,
                "payload_sha256": search_request_payload_sha256(outcome.search_request),
                "task_id": outcome.task_id,
                "provider_id": tia_application.country_desk_search_fallback_provider_id,
                "provider_version": tia_application.country_desk_search_fallback_provider_version,
                "service_id": runtime.service_id,
                "approval_request_id": outcome.approval_request_id,
                "evidence_ref": outcome.evidence_ref,
                "approval_status": outcome.approval_status,
                "expires_at": outcome.expires_at,
                "idempotent_replay": outcome.idempotent_replay,
                "queries": [{
                    "query_id": q.query_id, "query_text": q.query_text,
                    "language": q.language, "country_code": q.country_code,
                    "country_role": q.country_role, "country_text": q.country_text,
                    "country_code_hint": q.country_code_hint, "country_role_hint": q.country_role_hint,
                    "source_category": q.source_category, "reason_codes": list(q.reason_codes),
                    "country_source_refs": list(q.country_source_refs),
                    "language_source_refs": list(q.language_source_refs),
                } for q in outcome.search_request.queries],
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/subset-disclosure",
        prepare_research_desk_subset_disclosure, methods=["POST"], tags=["tia-research"],
    )

    async def list_research_desk_runs(
        request_id: str, request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=50, ge=1, le=200),
        context=Depends(get_trusted_context),
    ):
        """Read payload-free Research Desk run history for one exact Business request."""
        try:
            records = tia_application.list_research_run_coverage_as(
                context, request_id=request_id, business_id=business_id, limit=limit,
            )
            retried_parent_ids = {item.prior_run_id for item in records if item.prior_run_id}
            return {
                "request_id": request_id,
                "count": len(records),
                "items": [{
                    "run_id": item.run_id,
                    "prior_run_id": item.prior_run_id,
                    "request_version": item.request_version,
                    "plan_digest": item.plan_digest,
                    "payload_digest": item.payload_digest,
                    "run_status": item.run_status,
                    "created_at": item.created_at,
                    "prior_run_id": item.prior_run_id,
                    "planned_query_ids": list(item.planned_query_ids),
                    "attempted_query_ids": list(item.attempted_query_ids),
                    "completed_query_ids": list(item.completed_query_ids),
                    "incomplete_query_ids": list(item.incomplete_query_ids),
                    "not_started_query_ids": list(item.not_started_query_ids),
                    "retryable_query_ids": list(item.retryable_query_ids),
                    "eligible_retry_query_ids": [] if item.run_id in retried_parent_ids else sorted(
                        set(item.retryable_query_ids)
                        & set(item.incomplete_query_ids)
                        - set(item.completed_query_ids)
                    ),
                    "provider_attempts": [{
                        "provider_id": attempt.provider_id,
                        "provider_version": attempt.provider_version,
                        "service_id": attempt.service_id,
                        "attempted_query_ids": list(attempt.attempted_query_ids),
                        "completed_query_ids": list(attempt.completed_query_ids),
                        "incomplete_query_ids": list(attempt.incomplete_query_ids),
                        "not_started_query_ids": list(attempt.not_started_query_ids),
                        "retryable_query_ids": list(attempt.retryable_query_ids),
                    } for attempt in item.provider_attempts],
                } for item in records],
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/runs",
        list_research_desk_runs, methods=["GET"], tags=["tia-research"],
    )

    async def list_research_desk_attempts(
        request_id: str, request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=200, ge=1, le=200),
        context=Depends(get_trusted_context),
    ):
        """Read payload-free provider-attempt lifecycle events for one exact request."""
        try:
            events = tia_application.list_research_run_attempt_events_as(
                context, request_id=request_id, business_id=business_id, limit=limit,
            )
            return {
                "request_id": request_id,
                "count": len(events),
                "truncated": len(events) == limit,
                "items": [{
                    "event_id": item.event_id,
                    "run_id": item.run_id,
                    "request_version": item.request_version,
                    "plan_digest": item.plan_digest,
                    "payload_digest": item.payload_digest,
                    "event_type": item.event_type,
                    "provider_id": item.provider_id,
                    "provider_version": item.provider_version,
                    "service_id": item.service_id,
                    "planned_query_ids": list(item.planned_query_ids),
                    "occurred_at": item.occurred_at,
                    "reason_code": item.reason_code,
                } for item in events],
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/attempts",
        list_research_desk_attempts, methods=["GET"], tags=["tia-research"],
    )

    async def prepare_research_desk_retry_disclosure(
        request_id: str, payload: TIAResearchDeskRetryInput, request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        idempotency_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=256),
        context=Depends(require_csrf),
    ):
        """Prepare a distinct disclosure for the server-eligible subset of a persisted prior run."""
        try:
            correlation_id = getattr(request.state, "correlation_id", None)
            if not isinstance(correlation_id, str) or not correlation_id:
                correlation_id = "tia-research-retry-disclosure:" + uuid4().hex
            outcome = tia_application.prepare_research_desk_retry_disclosure_as(
                context, request_id=request_id, business_id=business_id,
                prior_run_id=payload.prior_run_id,
                query_ids=tuple(payload.query_ids) if payload.query_ids is not None else None,
                idempotency_key=idempotency_key, correlation_id=correlation_id,
            )
            runtime = tia_application.country_desk_search_fallback_runtime
            return {
                "request_id": outcome.search_request.request_id,
                "request_version": outcome.search_request.request_version,
                "prior_run_id": outcome.prior_run_id,
                "plan_digest": outcome.search_request.plan_digest,
                "payload_sha256": search_request_payload_sha256(outcome.search_request),
                "task_id": outcome.task_id,
                "provider_id": tia_application.country_desk_search_fallback_provider_id,
                "provider_version": tia_application.country_desk_search_fallback_provider_version,
                "service_id": runtime.service_id,
                "approval_request_id": outcome.approval_request_id,
                "evidence_ref": outcome.evidence_ref,
                "approval_status": outcome.approval_status,
                "expires_at": outcome.expires_at,
                "idempotent_replay": outcome.idempotent_replay,
                "queries": [{
                    "query_id": q.query_id, "query_text": q.query_text,
                    "language": q.language, "country_code": q.country_code,
                    "country_role": q.country_role, "country_text": q.country_text,
                    "country_code_hint": q.country_code_hint, "country_role_hint": q.country_role_hint,
                    "source_category": q.source_category, "reason_codes": list(q.reason_codes),
                    "country_source_refs": list(q.country_source_refs),
                    "language_source_refs": list(q.language_source_refs),
                } for q in outcome.search_request.queries],
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/retry-disclosure",
        prepare_research_desk_retry_disclosure, methods=["POST"], tags=["tia-research"],
    )

    async def run_research_desk_retry(
        request_id: str, payload: TIAResearchDeskRetryInput, request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        idempotency_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=256),
        context=Depends(require_csrf),
    ):
        """Execute only the exact server-eligible subset after separate disclosure approval."""
        try:
            correlation_id = getattr(request.state, "correlation_id", None)
            if not isinstance(correlation_id, str) or not correlation_id:
                correlation_id = "tia-research-retry:" + uuid4().hex
            outcome = await tia_application.run_research_desk_retry_as(
                context, request_id=request_id, business_id=business_id,
                prior_run_id=payload.prior_run_id,
                query_ids=tuple(payload.query_ids) if payload.query_ids is not None else None,
                idempotency_key=idempotency_key, correlation_id=correlation_id,
            )
            return _research_desk_run_payload(outcome)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/retry",
        run_research_desk_retry, methods=["POST"], tags=["tia-research"],
    )

    async def run_research_desk(
        request_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        idempotency_key: str = Header(
            alias="Idempotency-Key", min_length=1, max_length=256,
        ),
        context=Depends(require_csrf),
    ):
        """Explicitly execute the internally planned, Group-governed Country Desk search."""
        try:
            correlation_id = getattr(request.state, "correlation_id", None)
            if not isinstance(correlation_id, str) or not correlation_id:
                correlation_id = "tia-research-desk:" + uuid4().hex
            outcome = await tia_application.run_research_desk_as(
                context,
                request_id=request_id,
                business_id=business_id,
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
            )
            return _research_desk_run_payload(outcome)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-desk/run",
        run_research_desk, methods=["POST"], tags=["tia-research"],
    )

    async def get_research_coverage(
        request_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(get_trusted_context),
    ):
        try:
            assessment = tia_application.assess_d03_research_coverage_as(
                context,
                request_id=request_id,
                business_id=business_id,
                correlation_id="tia-coverage:" + uuid4().hex,
            )
            return {
                "request_id": assessment.request_id,
                "request_version": assessment.request_version,
                "scope": {
                    "group_id": assessment.scope.group_id,
                    "company_id": assessment.scope.company_id,
                    "business_id": assessment.scope.business_id,
                },
                "outcome": assessment.outcome.value,
                "read_complete": assessment.read_complete,
                "is_blocked": assessment.is_blocked,
                "blocking_gaps": list(assessment.blocking_gaps),
                "gap_codes": list(assessment.gap_codes),
                "selected_source_ids": list(assessment.selected_source_ids),
                "requirements": [
                    {
                        "geography_role": item.geography_role.value,
                        "country": item.country,
                        "product": item.query.products[0],
                        "coverage_state": item.coverage_state.value,
                        "source_ids": list(item.source_ids),
                    }
                    for item in assessment.requirements
                ],
                "source_coverage": [
                    {
                        "source_id": item.source_id,
                        "source_version": item.source_version,
                        "trust_tier": item.trust_tier,
                        "permitted_use": item.permitted_use,
                        "assertions": [
                            {
                                "assertion_id": assertion.assertion_id,
                                "assertion_version": assertion.assertion_version,
                                "dimension": assertion.dimension,
                                "coverage_disposition": assertion.coverage_disposition,
                                "claim_label": assertion.claim_label,
                                "evidence_refs": list(assertion.evidence_refs),
                                "freshness_state": assertion.freshness_state,
                                "status": assertion.status,
                                "canonical_ref": assertion.canonical_ref,
                                "taxonomy_id": assertion.taxonomy_id,
                                "taxonomy_version": assertion.taxonomy_version,
                                "coverage_period_start": assertion.coverage_period_start,
                                "coverage_period_end": assertion.coverage_period_end,
                                "limitations": assertion.limitations,
                            }
                            for assertion in item.assertions
                        ],
                    }
                    for item in assessment.source_coverage
                ],
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/research-coverage",
        get_research_coverage, methods=["GET"], tags=["tia-research"],
    )
    async def transition_trade_request(
        request_id: str,
        payload: TIATradeRequestTransitionInput,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            updated = tia_application.transition_trade_request_as(
                context,
                request_id=request_id,
                business_id=business_id,
                target=payload.target_status,
                expected_version=payload.expected_version,
                occurred_at=datetime.now(timezone.utc).isoformat(),
            )
            return _request_payload(updated)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}", transition_trade_request,
        methods=["PATCH"], tags=["tia-requests"],
    )


    async def run_operational_assessment(
        request_id: str,
        payload: TIAOperationalAssessmentInput,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            inputs = tuple(OperationalInput(
                key=item.key, value=item.value,
                source_reference=item.source_reference, observed_at=item.observed_at,
                origin=item.origin, verification_state=item.verification_state,
                source_evidence_ids=tuple(item.source_evidence_ids),
                source_published_at=item.source_published_at,
                collected_at=item.collected_at, valid_until=item.valid_until,
                confidence_note=item.confidence_note,
                assumption_rationale=item.assumption_rationale,
            ) for item in payload.inputs)
            result = tia_application.run_operational_assessment_as(
                context, request_id=request_id, business_id=business_id,
                inputs=inputs, assessed_at=datetime.now(timezone.utc).isoformat(),
            )
            return {
                "assessment_id": result.record.assessment_id,
                "request_id": result.record.request_id,
                "version": result.record.version,
                "assessed_at": result.record.assessed_at,
                "input_fingerprint": result.record.input_fingerprint,
                "reused": result.reused,
                "changed_modules": [item.value for item in result.changed_modules],
                "inputs": [{
                    "key": item.key, "value": item.value,
                    "origin": item.origin.value,
                    "verification_state": item.verification_state.value,
                    "source_reference": item.source_reference,
                    "source_evidence_ids": list(item.source_evidence_ids),
                    "source_published_at": item.source_published_at,
                    "observed_at": item.observed_at,
                    "collected_at": item.collected_at,
                    "valid_until": item.valid_until,
                    "confidence_note": item.confidence_note,
                    "assumption_rationale": item.assumption_rationale,
                } for item in result.record.inputs],
                "results": [{
                    "module": item.module.value, "status": item.status.value,
                    "required_inputs": list(item.required_inputs),
                    "supplied_inputs": list(item.supplied_inputs),
                    "missing_inputs": list(item.missing_inputs),
                    "stale_inputs": list(item.stale_inputs),
                    "qualified_review_required": item.qualified_review_required,
                    "limitations": list(item.limitations),
                } for item in result.record.results],
            }
        except Exception as exc:
            translate_error(exc)

    if getattr(tia_application, "operational_assessment", None) is not None:
        app.add_api_route(
            "/api/v1/tia/requests/{request_id}/operational-assessments",
            run_operational_assessment, methods=["POST"], status_code=200,
            tags=["tia-operational-analysis"],
        )
    async def list_discovery_candidates(
        request_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=200, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            records = tia_application.list_discovery_candidates_as(
                context, request_id=request_id,
                business_id=business_id, limit=limit,
            )
            return {
                "items": [
                    {
                        "candidate_id": item.candidate_id,
                        "request_id": item.request_id,
                        "legal_name": item.legal_name,
                        "country": item.country,
                        "roles": [role.value for role in item.roles],
                        "source_url": item.source_url,
                        "source_name": item.source_name,
                        "discovered_at": item.discovered_at,
                        "website_url": item.website_url,
                        "status": item.status.value,
                    }
                    for item in records
                ],
                "count": len(records),
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/discovery-candidates",
        list_discovery_candidates, methods=["GET"], tags=["tia-discovery"],
    )

    async def ingest_discovery_candidates(
        request_id: str,
        payload: TIADiscoveryCandidateIngestInput,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            seeds = tuple(
                CandidateSeed(
                    legal_name=item.legal_name,
                    country=item.country,
                    roles=tuple(item.roles),
                    source_url=item.source_url,
                    source_name=item.source_name,
                    discovered_at=item.discovered_at,
                    website_url=item.website_url,
                )
                for item in payload.candidates
            )

            class _SubmittedSeeds:
                def discover(self, _trade_request):
                    return iter(seeds)

            result = tia_application.run_discovery_as(
                context,
                request_id=request_id,
                business_id=business_id,
                adapter=_SubmittedSeeds(),
            )
            return {
                "request_id": result.request_id,
                "accepted_count": result.accepted_count,
                "duplicate_count": result.duplicate_count,
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/discovery-candidates",
        ingest_discovery_candidates, methods=["POST"], status_code=200,
        tags=["tia-discovery"],
    )

    async def decide_discovery_candidate(
        request_id: str,
        candidate_id: str,
        payload: TIADiscoveryCandidateDecisionInput,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            candidate, counterparty = tia_application.decide_discovery_candidate_as(
                context,
                request_id=request_id,
                candidate_id=candidate_id,
                business_id=business_id,
                decision=payload.decision,
            )
            return {
                "candidate_id": candidate.candidate_id,
                "request_id": candidate.request_id,
                "status": candidate.status.value,
                "counterparty_id": counterparty.counterparty_id if counterparty else None,
            }
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/discovery-candidates/{candidate_id}/decision",
        decide_discovery_candidate, methods=["POST"], status_code=200,
        tags=["tia-discovery"],
    )
