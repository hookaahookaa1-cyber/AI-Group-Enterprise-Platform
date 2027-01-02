"""Trusted application facade for TIA business operations.

All protected operations require a Foundation-issued trusted request context,
exact Business scope, and an active Owner-governed permission grant. The TIA
repositories remain persistence adapters and are not authorization boundaries.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, replace
from decimal import Decimal
from uuid import uuid4
from typing import Callable

from group_foundation.repository import AuditEvent
from ai_group_platform.provider_execution import ProviderUsageReceipt
from ai_group_platform.usage import UsageReservationStatus
from group_foundation.errors import RecordNotFoundError
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext

from tia.companies.models import CounterpartyProfile
from tia.capabilities.models import CapabilityFamily, CounterpartyCapabilityAssertion
from tia.companies.repository import CounterpartyRepository
from tia.discovery.ingestion import DiscoveryIngestionService, DiscoveryRunResult
from tia.discovery.country_intelligence import CountryIntelligenceQueryHandoff
from tia.discovery.country_desk_execution import (
    CountryDeskSearchExecution, _compose_country_desk_execution,
    execute_country_desk_search_governed, execute_group_search_request_governed,
)
from tia.discovery.research_run_coverage import (
    TIAResearchProviderAttempt, TIAResearchRunAttemptEvent,
    TIAResearchRunCoverage, idempotency_digest,
)
from group_operating_systems.research.search_provider_failover import GovernedSearchFailoverRouter
from tia.discovery.research_desk import (
    TIAResearchDeskPlan, TIAResearchDeskService,
)
from tia.discovery.search_request import build_group_exploratory_search_request, build_group_search_request
from group_operating_systems.research.search_disclosure import search_request_payload_sha256
from group_operating_systems.research.search_provider import SearchRequest
from group_operating_systems.research.search_provider_runtime import (
    GovernedResearchSearchRuntime, ResearchSearchInvocationError,
    SearchProviderTemporarilyUnavailable, search_provider_attempt_identity,
)
from ai_group_platform.provider_execution import ProviderInvocationNotStarted
from tia.discovery.models import DiscoveryCandidateStatus
from tia.discovery.ports import DiscoveryAdapter
from tia.evidence.models import ClaimAssessment, EvidenceClassification, EvidenceItem
from tia.evidence.repository import (
    EvidenceAlreadyExists, EvidenceNotFound, TIAEvidenceRepository,
)
from tia.requests.models import OperationalModule, TradeRequest, TradeRequestStatus
from tia.requests.lifecycle import TradeRequestLifecycle
from tia.requests.repository import (
    TradeRequestRepository, TradeRequestAlreadyExists, TradeRequestNotFound,
    TradeRequestConcurrencyConflict,
)
from tia.verification.service import CounterpartyVerificationService
from tia.verification.models import VerificationCheck, VerificationOutcome
from tia.website_intelligence.inspection import WebsiteInspectionService
from tia.website_intelligence.ports import WebsiteInspectionAdapter
from tia.outreach.models import RFQDraft
from tia.outreach.lifecycle import RFQDraftLifecycle, RFQValidationError
from tia.outreach.repository import RFQRepository
from tia.offers.models import Offer
from tia.offers.intake import OfferIntakeService
from tia.offers.repository import OfferRepository
from tia.provenance.models import (
    AnalysisInputEvidenceLink, AnalysisInputProvenance, AnalysisInputValueState,
    FieldMappingState, OfferFactEvidenceLink, OfferFactKey,
)
from tia.provenance.repository import (
    AnalysisInputEvidenceLinkRepository, OfferFactEvidenceLinkRepository,
)
from tia.provenance.d03_receipt_binding_repository import (
    TIAEvidenceD03ReceiptBindingAlreadyExists,
    TIAEvidenceD03ReceiptBindingRepository,
)
from tia.provenance.d03_receipt_binding_service import (
    TIAEvidenceD03ReceiptBindingReadService,
)
from tia.provenance.validation import (
    validate_analysis_input_evidence_bindings, validate_analysis_input_evidence_link,
    validate_offer_fact_evidence_link, validate_offer_evidence_coverage,
)
from tia.analysis.landed_cost import LandedCostScenario
from tia.analysis.records import CommercialAnalysisRecord
from tia.analysis.repository_port import CommercialAnalysisNotFound
from tia.analysis.service import CommercialAnalysisService
from tia.analysis.operational import OperationalInput
from tia.analysis.operational_service import OperationalAssessmentRun, OperationalAssessmentService
from tia.analysis.risk import RiskDisposition, RiskFlag, RiskReview, RiskReviewService
from tia.reporting.models import TIAReport
from tia.reporting.service import TIAReportService
from group_foundation.models import ApprovalRequestStatus
from group_foundation.search_disclosure_approval import (
    SEARCH_DISCLOSURE_PURPOSE, FoundationSearchDisclosureApprovalWorkflow,
    SearchDisclosureApprovalCase, search_disclosure_approval_request_id,
    search_disclosure_case_bytes,
)
from tia.research_integration.source_retrieval_contracts import build_authorized_http_retrieval
from group_operating_systems.research.retrieval_policy import (
    RetrievalAuthorizationDisposition, evaluate_source_retrieval_authorization,
)


TIA_WEBSITE_INSPECTION_PURPOSE = "tia.website.inspect"
from tia.research_integration.contracts import D03EvidenceStatus, ResearchReadOutcome, ResearchReadPage
from tia.agents.model_routing import DataClassification
from tia.intake.models import IntakeSignalStatus
from tia.agents.postgres_intake_payload_mapping import IntakePayloadMappingSetWriteOutcome
from tia.agents.task_payload_classification import canonical_payload_digest, payload_leaf_paths
from tia.agents.task_payload_intake_planner import (
    IntakePayloadFieldMappingProposal,
    IntakeTaskPayloadFieldMapping,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
    TIA_INTAKE_MAPPING_POLICY_PURPOSE,
)
from tia.research_integration.coverage_assessment import (
    TIAResearchCoverageEvidenceReader,
    TIAResearchCoverageAssessment,
)
from tia.research_integration.planner import TIAResearchCoveragePlanBuilder
from tia.research_integration.link_repository_port import ResearchProjectLinkRepository
from tia.research_integration.link_models import ResearchProjectLink
from tia.research_integration.link_repository_port import ResearchProjectLinkConflict
from tia.research_integration.ports import D03ResearchReadPort
from tia.research_integration.capability_evidence import (
    CapabilityEvidenceProvenanceLink,
    link_capability_assertion_to_d03_evidence,
)


class TIAAuthorizationError(PermissionError):
    """Raised when a TIA operation lacks trusted, scoped authorization."""


class TIARequestIdempotencyConflict(RuntimeError):
    """A scoped TIA request-create key is bound to a different stored request."""


@dataclass(frozen=True, slots=True)
class TradeRequestCreationOutcome:
    request_id: str
    idempotent_replay: bool
    request: TradeRequest | None = None

@dataclass(frozen=True, slots=True)
class TIAResearchDeskRunOutcome:
    plan: TIAResearchDeskPlan
    execution: CountryDeskSearchExecution | None
    provider_executions: tuple[tuple[str, str, CountryDeskSearchExecution], ...] = ()
    fallback_used: bool = False
    fallback_reason: str | None = None
    failover_summary: object | None = None
    run_id: str | None = None
    coverage_persistence_status: str = "NOT_CONFIGURED"
    prior_run_id: str | None = None


@dataclass(frozen=True, slots=True)
class TIAProjectLinkCreationOutcome:
    project_link: ResearchProjectLink
    created: bool


@dataclass(frozen=True, slots=True)
class TIAProjectEvidenceReadOutcome:
    request_id: str
    request_version: int
    link_status: str
    project_link: ResearchProjectLink | None
    page: ResearchReadPage | None

@dataclass(frozen=True, slots=True)
class TIACapabilityEvidenceProvenancePreviewOutcome:
    request_id: str
    request_version: int
    link_status: str
    page_outcome: str | None
    assertion: CounterpartyCapabilityAssertion
    provenance_link: CapabilityEvidenceProvenanceLink | None
    gaps: tuple[str, ...] = ()

@dataclass(frozen=True, slots=True)
class TIAD03ReceiptBindingHistoryItem:
    binding: TIAEvidenceD03ReceiptBinding
    request_link_status: str


@dataclass(frozen=True, slots=True)
class TIAD03ReceiptBindingHistoryOutcome:
    request_id: str
    current_request_version: int
    counterparty_id: str
    items: tuple[TIAD03ReceiptBindingHistoryItem, ...]
    history_complete: bool
    truncated: bool


@dataclass(frozen=True, slots=True)
class TIAResearchDisclosurePreparationOutcome:
    search_request: SearchRequest
    task_id: str
    approval_request_id: str
    evidence_ref: str
    approval_status: str
    expires_at: str
    idempotent_replay: bool
    additional_provider_preparations: tuple[dict[str, object], ...] = ()
    prior_run_id: str | None = None


@dataclass(frozen=True, slots=True)
class CommercialOperationalAssessmentOutcome:
    """Atomic commercial calculation plus its linked operational assessment."""

    analysis: CommercialAnalysisRecord
    assessment: OperationalAssessmentRun


def _validate_tia_request_idempotency_key(value: str) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value) <= 256
        or any(not 0x21 <= ord(character) <= 0x7E for character in value)
    ):
        raise ValueError("Idempotency-Key must contain 1–256 visible ASCII characters")
    return value


def _canonical_tia_decimal(value: Decimal | None) -> str | None:
    return None if value is None else format(value.normalize(), "f")


def _tia_request_create_fingerprint(request: TradeRequest) -> str:
    completeness = request.completeness
    payload = {
        "profile": "tia-request-create-v1",
        "scope": {
            "group_id": request.scope.group_id,
            "company_id": request.scope.company_id,
            "business_id": request.scope.business_id,
        },
        "title": request.title,
        "buyer_mode": request.buyer_mode.value,
        "product": {
            "product_name": request.product.product_name,
            "grade_or_intended_use": request.product.grade_or_intended_use,
            "epa_dha_min_pct": _canonical_tia_decimal(request.product.epa_dha_min_pct),
            "ffa_max_pct": _canonical_tia_decimal(request.product.ffa_max_pct),
            "volatile_moisture_max_pct": _canonical_tia_decimal(
                request.product.volatile_moisture_max_pct,
            ),
            "insoluble_impurities_max_pct": _canonical_tia_decimal(
                request.product.insoluble_impurities_max_pct,
            ),
            "other_requirements": list(request.product.other_requirements),
        },
        "target_countries": list(request.target_countries),
        "annual_quantity_tonnes": _canonical_tia_decimal(request.annual_quantity_tonnes),
        "trial_lot_min_tonnes": _canonical_tia_decimal(request.trial_lot_min_tonnes),
        "trial_lot_max_tonnes": _canonical_tia_decimal(request.trial_lot_max_tonnes),
        "destination_ports": list(request.destination_ports),
        "open_questions": list(request.open_questions),
        "trade_type": request.trade_type.value,
        "supplier_countries": list(request.supplier_countries),
        "origin_countries": list(request.origin_countries),
        "buyer_country": request.buyer_country,
        "destination_country": request.destination_country,
        "transit_countries": list(request.transit_countries),
        "selected_operational_modules": [
            item.value for item in request.selected_operational_modules
        ],
        "completeness": {
            "missing_fields": list(completeness.missing_fields),
            "open_questions": list(completeness.open_questions),
        },
    }
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    return f"tia-request-create-v1:sha256:{digest}"


def _tia_search_disclosure_task_id(*, business_id: str, request_id: str, request_version: int, plan_digest: str, payload_sha256: str) -> str:
    identity = {"business_id": business_id, "request_id": request_id, "request_version": request_version, "plan_digest": plan_digest, "payload_sha256": payload_sha256}
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "tia-research-disclosure:" + hashlib.sha256(canonical).hexdigest()


def _tia_search_retry_task_id(
    *, business_id: str, prior_run_id: str, search_request: SearchRequest,
    attempt_number: int = 1,
) -> str:
    if isinstance(attempt_number, bool) or not isinstance(attempt_number, int) or attempt_number < 1:
        raise ValueError("retry attempt_number must be a positive integer")
    identity = {
        "profile": "tia-research-retry-task-v1",
        "business_id": business_id,
        "prior_run_id": prior_run_id,
        "request_id": search_request.request_id,
        "request_version": search_request.request_version,
        "plan_digest": search_request.plan_digest,
        "payload_sha256": search_request_payload_sha256(search_request),
    }
    # Preserve the existing first-attempt identity. Only a retry following a
    # durably released NOT_STARTED attempt gets a fresh deterministic identity.
    if attempt_number > 1:
        identity["attempt_number"] = attempt_number
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "tia-research-retry:" + hashlib.sha256(canonical).hexdigest()


def _tia_search_retry_disclosure_idempotency_key(task_id: str) -> str:
    return "tia-retry-disclosure:" + hashlib.sha256(task_id.encode("utf-8")).hexdigest()


def _tia_search_execution_idempotency_key(task_id: str) -> str:
    return "tia-research-execution:" + hashlib.sha256(task_id.encode("utf-8")).hexdigest()


def _tia_exact_subset_search_request(search_request: SearchRequest, query_ids: tuple[str, ...]) -> SearchRequest:
    """Create a separately disclosed request containing only explicitly selected query cells."""
    if not isinstance(search_request, SearchRequest):
        raise TypeError("search_request must be a Group SearchRequest")
    if not isinstance(query_ids, tuple) or not query_ids or any(
        not isinstance(item, str) or not item or item != item.strip() for item in query_ids
    ):
        raise ValueError("query_ids must be a non-empty tuple of exact query IDs")
    if len(query_ids) != len(set(query_ids)):
        raise ValueError("query_ids must not contain duplicates")
    by_id = {query.query_id: query for query in search_request.queries}
    unknown = set(query_ids) - set(by_id)
    if unknown:
        raise ValueError("query_ids must be selected from the current Research Desk plan")
    selected = tuple(by_id[query_id] for query_id in query_ids)
    identity = {
        "profile": "tia-exact-search-subset-v1",
        "original_plan_digest": search_request.plan_digest,
        "request_id": search_request.request_id,
        "request_version": search_request.request_version,
        "selected_query_ids": list(query_ids),
        "selected_query_payloads": [{
            "query_id": query.query_id, "query_text": query.query_text,
            "language": query.language, "country_code": query.country_code,
            "country_role": query.country_role, "country_name": query.country_name,
            "country_text": query.country_text, "country_code_hint": query.country_code_hint,
            "country_role_hint": query.country_role_hint, "source_category": query.source_category,
            "max_results": query.max_results, "query_disposition": query.query_disposition,
            "reason_codes": list(query.reason_codes),
            "country_source_refs": list(query.country_source_refs),
            "language_source_refs": list(query.language_source_refs),
        } for query in selected],
    }
    canonical = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    subset_digest = hashlib.sha256(canonical).hexdigest()
    return SearchRequest(
        request_id=search_request.request_id,
        request_version=search_request.request_version,
        plan_digest="tia-subset-v1:" + subset_digest,
        queries=selected,
        total_result_limit=min(search_request.total_result_limit, sum(q.max_results for q in selected)),
    )


def _tia_idempotent_request_id(actor_id: str, scope: Scope, key: str) -> str:
    identity = {
        "profile": "tia-request-create-id-v1",
        "operation": "tia.request.create",
        "actor_id": actor_id,
        "scope": {
            "group_id": scope.group_id,
            "company_id": scope.company_id,
            "business_id": scope.business_id,
        },
        "key": key,
    }
    canonical = json.dumps(
        identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()[:32].upper()
    return f"REQ-{digest}"


class TIAResearchIntegrationError(RuntimeError):
    """A TIA-to-D03 read or immutable-link contract could not be satisfied."""


class TIAResearchAttemptAlreadyClaimed(TIAResearchIntegrationError):
    """A concurrent request already durably claimed this exact retry attempt."""

    def __init__(self, run_id: str) -> None:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id is required")
        self.run_id = run_id
        super().__init__("The exact TIA research retry attempt has already been claimed")


class TIAApplication:
    """Coordinates TIA modules through Foundation authentication and audit."""

    def __init__(
        self,
        foundation,
        *,
        trade_requests: TradeRequestRepository,
        counterparties: CounterpartyRepository,
        evidence: TIAEvidenceRepository,
        discovery: DiscoveryIngestionService,
        verification: CounterpartyVerificationService,
        website_inspection: WebsiteInspectionService,
        rfqs: RFQRepository | None = None,
        offer_intake: OfferIntakeService | None = None,
        offers: OfferRepository | None = None,
        offer_fact_evidence_links: OfferFactEvidenceLinkRepository | None = None,
        analysis_input_evidence_links: AnalysisInputEvidenceLinkRepository | None = None,
        d03_receipt_bindings: TIAEvidenceD03ReceiptBindingRepository | None = None,
        d03_receipt_binding_reader: TIAEvidenceD03ReceiptBindingReadService | None = None,
        commercial_analysis: CommercialAnalysisService | None = None,
        risk_reviews: RiskReviewService | None = None,
        reporting: TIAReportService | None = None,
        operational_assessment: OperationalAssessmentService | None = None,
        research_read_port: D03ResearchReadPort | None = None,
        research_project_links: ResearchProjectLinkRepository | None = None,
        intake_signals=None,
        intake_payload_mappings=None,
        intake_provenance_reader=None,
        intake_mapping_actor_kind_resolver=None,
        country_desk_search_runtime: GovernedResearchSearchRuntime | None = None,
        country_desk_search_provider_id: str | None = None,
        country_desk_search_provider_version: str | None = None,
        country_desk_search_fallback_runtime: GovernedResearchSearchRuntime | None = None,
        country_desk_search_fallback_provider_id: str | None = None,
        country_desk_search_fallback_provider_version: str | None = None,
        research_desk_service: TIAResearchDeskService | None = None,
        research_run_coverage_repository=None,
        search_disclosure_require_durable_store: bool = True,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.foundation = foundation
        self.trade_requests = trade_requests
        self.counterparties = counterparties
        self.evidence = evidence
        self.discovery = discovery
        self.verification = verification
        self.website_inspection = website_inspection
        self.rfqs = rfqs
        self.offer_intake = offer_intake
        self.offers = offers
        self.offer_fact_evidence_links = offer_fact_evidence_links
        self.analysis_input_evidence_links = analysis_input_evidence_links
        self.d03_receipt_bindings = d03_receipt_bindings
        self.d03_receipt_binding_reader = d03_receipt_binding_reader
        self.commercial_analysis = commercial_analysis
        self.risk_reviews = risk_reviews
        self.reporting = reporting
        self.operational_assessment = operational_assessment
        self.research_read_port = research_read_port
        self.research_project_links = research_project_links
        self.intake_signals = intake_signals
        self.intake_payload_mappings = intake_payload_mappings
        self.intake_provenance_reader = intake_provenance_reader
        self.intake_mapping_actor_kind_resolver = intake_mapping_actor_kind_resolver
        if country_desk_search_runtime is None and (
            country_desk_search_provider_id is not None
            or country_desk_search_provider_version is not None
        ):
            raise ValueError("Country Desk provider identity requires a governed search runtime")
        if country_desk_search_runtime is not None and not isinstance(
            country_desk_search_runtime, GovernedResearchSearchRuntime,
        ):
            raise TypeError("country_desk_search_runtime must be a Group governed Research runtime")
        if country_desk_search_runtime is not None and (
            not isinstance(country_desk_search_provider_id, str)
            or not country_desk_search_provider_id.strip()
            or not isinstance(country_desk_search_provider_version, str)
            or not country_desk_search_provider_version.strip()
        ):
            raise ValueError("governed Country Desk runtime requires an exact provider ID and version")
        self.country_desk_search_runtime = country_desk_search_runtime
        self.country_desk_search_provider_id = country_desk_search_provider_id
        self.country_desk_search_provider_version = country_desk_search_provider_version
        fallback_values = (
            country_desk_search_fallback_runtime,
            country_desk_search_fallback_provider_id,
            country_desk_search_fallback_provider_version,
        )
        if any(value is not None for value in fallback_values):
            if not all(value is not None for value in fallback_values):
                raise ValueError("fallback search runtime requires exact provider ID and version")
            if not isinstance(country_desk_search_fallback_runtime, GovernedResearchSearchRuntime):
                raise TypeError("fallback search runtime must be a Group governed Research runtime")
            if not isinstance(country_desk_search_fallback_provider_id, str) or not country_desk_search_fallback_provider_id.strip():
                raise ValueError("fallback search provider ID is required")
            if not isinstance(country_desk_search_fallback_provider_version, str) or not country_desk_search_fallback_provider_version.strip():
                raise ValueError("fallback search provider version is required")
            if country_desk_search_fallback_provider_id == country_desk_search_provider_id:
                raise ValueError("primary and fallback search provider IDs must differ")
            if country_desk_search_fallback_runtime is country_desk_search_runtime:
                raise ValueError("primary and fallback require separate governed runtime instances")
            if country_desk_search_runtime is None:
                raise ValueError("fallback search cannot be configured without a primary runtime")
        self.country_desk_search_fallback_runtime = country_desk_search_fallback_runtime
        self.country_desk_search_fallback_provider_id = country_desk_search_fallback_provider_id
        self.country_desk_search_fallback_provider_version = country_desk_search_fallback_provider_version
        if research_desk_service is not None and not isinstance(
            research_desk_service, TIAResearchDeskService,
        ):
            raise TypeError("research_desk_service must be a TIAResearchDeskService")
        self.research_desk_service = research_desk_service
        if research_run_coverage_repository is not None and (
            not callable(getattr(research_run_coverage_repository, "add", None))
            or not callable(getattr(research_run_coverage_repository, "get_for_business", None))
        ):
            raise TypeError("research_run_coverage_repository must implement the TIA run coverage repository contract")
        coverage_connection = getattr(research_run_coverage_repository, "connection", None)
        foundation_connection = getattr(getattr(self.foundation, "repository", None), "connection", None)
        if coverage_connection is not None and foundation_connection is not None and coverage_connection is not foundation_connection:
            raise ValueError("Research Run Coverage must share the exact Foundation/TIA PostgreSQL connection")
        self.research_run_coverage_repository = research_run_coverage_repository
        if not isinstance(search_disclosure_require_durable_store, bool):
            raise TypeError("search_disclosure_require_durable_store must be boolean")
        self.search_disclosure_require_durable_store = search_disclosure_require_durable_store
        self.search_disclosure_workflow = None
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def _require_shared_uow(self, *repositories) -> None:
        """Reject split physical connections for a Foundation-audited TIA write."""
        foundation_connection = getattr(getattr(self.foundation, "repository", None), "connection", None)
        if foundation_connection is None:
            return
        for repository in repositories:
            repository_connection = getattr(repository, "connection", None)
            if repository_connection is None:
                repository_connection = getattr(repository, "db", None)
            if repository_connection is not foundation_connection:
                raise TIAAuthorizationError(
                    "TIA business writes and Foundation audit must share the exact database connection"
                )

    def _authorize(self, context: TrustedRequestContext, permission: str, scope) -> str:
        try:
            self.foundation.check_scope_access_as(
                context, permission=permission, scope=scope,
            )
        except RecordNotFoundError as exc:
            raise TIAAuthorizationError("Business scope is not available") from exc
        return context.principal.employee_id

    def _audit(self, actor_id: str, action: str, resource_type: str, resource_id: str, business_id: str) -> None:
        self.foundation.repository.append_audit(AuditEvent(
            event_id=f"tia-audit:{uuid4().hex}",
            actor_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            scope_key=f"business:{business_id}",
            outcome="completed",
        ))

    def _ensure_d03_project_link_audit_in_current_transaction(self, link):
        """Append or reconcile the exact D05 project-link event inside the link UoW."""
        repository = self.foundation.repository
        event_id = "tia-d03-project-link:" + hashlib.sha256(
            link.link_id.encode("utf-8")
        ).hexdigest()
        expected = AuditEvent(
            event_id=event_id,
            actor_id=link.created_by,
            action="tia.research.project.link",
            resource_type="tia_d03_research_project_link",
            resource_id=link.link_id,
            scope_key=f"business:{link.scope.business_id}",
            outcome="completed",
            occurred_at=link.created_at,
            correlation_id=event_id,
        )
        reader = getattr(repository, "list_audit_events", None)
        if not callable(reader):
            raise TIAResearchIntegrationError(
                "Foundation audit history cannot be reconciled for the immutable D03 project link"
            )
        prior = tuple(
            event for event in reader(
                resource_type="tia_d03_research_project_link",
                resource_id=link.link_id,
            )
            if event.action == "tia.research.project.link"
        )
        if len(prior) > 1:
            raise TIAResearchIntegrationError(
                "D03 project link has duplicate Foundation audit events; reconciliation is held"
            )
        if prior:
            event = prior[0]
            # Accept the exact legacy D05 event shape from before deterministic IDs
            # were introduced; do not manufacture a second creation event.
            if (
                event.actor_id != expected.actor_id
                or event.resource_type != expected.resource_type
                or event.resource_id != expected.resource_id
                or event.scope_key != expected.scope_key
                or event.action != expected.action
                or event.outcome != expected.outcome
            ):
                raise TIAResearchIntegrationError(
                    "Existing D03 project-link audit event conflicts with the immutable link"
                )
            return None
        repository.append_audit(expected)
        return expected

    def _persist_trade_request(
        self, actor_id: str, request: TradeRequest,
    ) -> TradeRequest:
        stored = replace(request, created_by=actor_id)
        self.trade_requests.create(stored)
        self._audit(
            actor_id, "tia.request.create", "trade_request",
            stored.request_id, stored.scope.business_id,
        )
        return stored

    def _require_intake_mapping_uow(self) -> None:
        """Require all TIA mapping parents and writes to share one caller-owned TIA connection."""
        if self.intake_signals is None or self.intake_payload_mappings is None:
            raise TIAAuthorizationError("authenticated Intake mapping repositories are not configured")
        connection = getattr(self.intake_payload_mappings, "connection", None)
        if connection is None:
            raise TIAAuthorizationError("Intake mapping repository must expose its caller-owned connection")
        for repository in (self.intake_signals, self.trade_requests):
            if getattr(repository, "connection", None) is not connection:
                raise TIAAuthorizationError(
                    "Intake mapping, signal and TradeRequest writes must share the exact TIA connection"
                )

    def create_intake_payload_mapping_set_as(
        self,
        context: TrustedRequestContext,
        *,
        signal_id: str,
        request_id: str,
        expected_signal_version: int,
        expected_request_version: int,
        task_payload: dict[str, object],
        field_mappings: tuple[IntakePayloadFieldMappingProposal, ...],
        idempotency_key: str,
    ) -> IntakePayloadMappingSetWriteOutcome:
        """Create an authenticated, immutable, source-policy-verified Intake mapping revision.

        Classification is derived here from the approved WP-3 policy: an Intake
        signal/hypothesis aggregate is BUSINESS_CONFIDENTIAL. No caller-supplied
        classification is accepted. Foundation audit delivery is a separate,
        caller-scheduled post-commit relay; this method returns PENDING.
        """
        self._require_intake_mapping_uow()
        if not isinstance(context, TrustedRequestContext):
            raise TIAAuthorizationError("Foundation TrustedRequestContext is required")
        if self.intake_provenance_reader is None:
            raise TIAAuthorizationError("trusted D03 Intake provenance/source-policy reader is not configured")
        key = _validate_tia_request_idempotency_key(idempotency_key)
        if not isinstance(task_payload, dict):
            raise ValueError("task_payload must be a JSON-compatible object")
        if not isinstance(field_mappings, tuple) or not field_mappings or any(
            not isinstance(item, IntakePayloadFieldMappingProposal) for item in field_mappings
        ):
            raise TypeError("classification-free Intake field mapping proposals are required")
        paths = tuple(item.payload_path for item in field_mappings)
        required_paths = tuple(payload_leaf_paths(task_payload))
        if len(set(paths)) != len(paths) or set(paths) != set(required_paths):
            raise TIAAuthorizationError("mapping proposals must cover every exact task payload leaf once")

        scope = self.intake_signals.get_scope_for_signal(signal_id)
        try:
            actor_id = self.foundation.check_scope_access_for_protected_operation_as(
                context,
                permission="tia.intake.payload_mapping.write",
                scope=scope,
            )
        except (RecordNotFoundError, PermissionError) as exc:
            raise TIAAuthorizationError("Intake payload-mapping write is not authorized for this exact Business scope") from exc
        if (
            not isinstance(actor_id, str) or not actor_id.strip()
            or actor_id != context.principal.employee_id
            or not isinstance(context.principal.principal_id, str)
            or not context.principal.principal_id.strip()
        ):
            raise TIAAuthorizationError("Foundation did not resolve the exact authenticated employee/principal")
        actor_kind_resolver = self.intake_mapping_actor_kind_resolver
        resolve_actor_kind = getattr(actor_kind_resolver, "resolve_actor_kind", None)
        if not callable(resolve_actor_kind):
            raise TIAAuthorizationError("trusted Foundation actor-kind resolver is required for Intake mapping audit")
        actor_kind = resolve_actor_kind(context)
        if not isinstance(actor_kind, str) or actor_kind not in {"employee", "virtual_agent_employee"}:
            raise TIAAuthorizationError("Foundation actor kind is missing or outside the approved actor taxonomy")

        signal = self.intake_signals.get_for_business(signal_id, business_id=scope.business_id)
        request = self.trade_requests.get_for_business(request_id, business_id=scope.business_id)
        if signal.scope != scope or request.scope != scope:
            raise TIAAuthorizationError("Intake signal and TradeRequest must share the exact Foundation scope")
        if signal.version != expected_signal_version or request.version != expected_request_version:
            raise TIAAuthorizationError("Intake mapping request references a stale signal or TradeRequest version")
        if request.status in {TradeRequestStatus.CLOSED, TradeRequestStatus.ON_HOLD}:
            raise TIAAuthorizationError("closed or on-hold TradeRequests cannot accept new Intake mapping revisions")
        if signal.status in {
            IntakeSignalStatus.PARKED,
            IntakeSignalStatus.REJECTED,
            IntakeSignalStatus.CLOSED_NO_ACTION,
        }:
            raise TIAAuthorizationError("parked, rejected or closed Intake signals cannot accept new mapping revisions")

        packet = self.intake_provenance_reader.load_provenance_packet(
            context, signal, request_id,
        )
        if (
            packet.signal_id != signal.signal_id
            or not packet.assembled
            or not packet.source_links
        ):
            raise TIAAuthorizationError("complete exact D03 provenance is required before mapping creation")
        approved_sources = self.intake_provenance_reader.load_current_approved_sources(
            context, packet,
        )
        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None:
            raise ValueError("TIA application clock must return a timezone-aware datetime")
        now = now.astimezone(timezone.utc)
        source_policy_receipts = self.intake_provenance_reader.verify_source_policy_for_use(
            context,
            packet,
            approved_sources,
            purpose=TIA_INTAKE_MAPPING_POLICY_PURPOSE,
            now=now,
        )
        source_ids = {item.source_id for item in approved_sources}
        if (
            not approved_sources
            or len(source_ids) != len(approved_sources)
            or {item.source_id for item in source_policy_receipts} != source_ids
        ):
            raise TIAAuthorizationError("trusted D03 source-policy receipts must exactly cover approved packet sources")

        hypotheses = {item.hypothesis_id: item for item in signal.hypotheses}
        links_by_tia_evidence = {
            link.tia_evidence_id: {item.evidence_id for item in link.d03_evidence}
            for link in packet.source_links
        }
        d03_evidence_by_id = {
            item.evidence_id: item
            for link in packet.source_links
            for item in link.d03_evidence
        }
        derived_mappings = []
        for proposal in field_mappings:
            hypothesis = hypotheses.get(proposal.hypothesis_id)
            if hypothesis is None:
                raise TIAAuthorizationError("mapping proposal references a hypothesis outside the exact Intake signal")
            if not set(proposal.tia_evidence_ids).issubset(set(signal.source_evidence_ids)):
                raise TIAAuthorizationError("mapping proposal references TIA evidence outside the exact Intake signal")
            if not set(proposal.tia_evidence_ids).issubset(set(hypothesis.evidence_ids)):
                raise TIAAuthorizationError("mapping proposal evidence is not bound to its exact hypothesis")
            allowed_d03 = set().union(*(
                links_by_tia_evidence.get(evidence_id, set())
                for evidence_id in proposal.tia_evidence_ids
            ))
            if not set(proposal.d03_evidence_ids).issubset(allowed_d03):
                raise TIAAuthorizationError("mapping proposal D03 evidence is not linked to its exact TIA evidence")
            for evidence_id in proposal.d03_evidence_ids:
                evidence_ref = d03_evidence_by_id.get(evidence_id)
                if (
                    evidence_ref is None
                    or evidence_ref.status is not D03EvidenceStatus.VERIFIED
                    or evidence_ref.scope != scope
                ):
                    raise TIAAuthorizationError("mapping proposal requires exact VERIFIED D03 evidence in the same scope")
            derived_mappings.append(IntakeTaskPayloadFieldMapping(
                payload_path=proposal.payload_path,
                hypothesis_id=proposal.hypothesis_id,
                tia_evidence_ids=proposal.tia_evidence_ids,
                d03_evidence_ids=proposal.d03_evidence_ids,
                classification=DataClassification.BUSINESS_CONFIDENTIAL,
            ))

        payload_digest = canonical_payload_digest(task_payload)
        idempotency_digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        with self.intake_payload_mappings.connection.transaction():
            locked_signal = self.intake_signals.get_for_business_for_update(
                signal_id, business_id=scope.business_id,
            )
            locked_request = self.trade_requests.get_for_business_for_update(
                request_id, business_id=scope.business_id,
            )
            if (
                locked_signal.scope != scope
                or locked_request.scope != scope
                or locked_signal.version != expected_signal_version
                or locked_request.version != expected_request_version
            ):
                raise TIAAuthorizationError("Intake signal or TradeRequest changed before mapping-set commit")
            return self.intake_payload_mappings.create_revision(
                signal_id=signal_id,
                request_id=request_id,
                scope=scope,
                parent_signal_version=expected_signal_version,
                parent_request_version=expected_request_version,
                payload_sha256=payload_digest,
                field_mappings=tuple(derived_mappings),
                source_policy_receipts=tuple(source_policy_receipts),
                classification_policy_id=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
                classification_policy_version=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
                created_by=actor_id,
                principal_id=context.principal.principal_id,
                actor_kind=actor_kind,
                idempotency_key_digest=idempotency_digest,
                created_at=now,
            )

    def _canonicalize_new_trade_request_scope(
        self, request: TradeRequest,
    ) -> TradeRequest:
        """Fill omitted Company scope only from the authoritative Foundation Business."""
        business_reader = getattr(self.foundation.repository, "get_business", None)
        if not callable(business_reader):
            raise TIAResearchIntegrationError(
                "Foundation Business read port is unavailable for TradeRequest scope resolution"
            )
        business = business_reader(request.scope.business_id)
        if business is None:
            raise TIAAuthorizationError("Business scope is not available")
        if (
            request.scope.group_id != business.group_id
            or request.scope.business_id != business.business_id
            or request.scope.company_id not in (None, business.company_id)
        ):
            raise TIAAuthorizationError(
                "TradeRequest scope does not match the authoritative Foundation Business"
            )
        canonical_scope = Scope(
            business.group_id, business.company_id, business.business_id,
        )
        return request if request.scope == canonical_scope else replace(
            request, scope=canonical_scope,
        )

    def create_trade_request_idempotently_as(
        self, context: TrustedRequestContext, request: TradeRequest, *,
        idempotency_key: str,
    ) -> TradeRequestCreationOutcome:
        """Create once for an actor/exact-scope/key tuple; exact retries return the original ID.

        Duplicate-key races are isolated in a nested savepoint so replay reconciliation
        can safely read the committed request within the still-valid outer UoW.
        """
        self._require_shared_uow(self.trade_requests)
        request = self._canonicalize_new_trade_request_scope(request)
        key = _validate_tia_request_idempotency_key(idempotency_key)
        fingerprint = _tia_request_create_fingerprint(request)
        repository = self.foundation.repository

        if getattr(repository, "audit_append_staged_is_atomic", False) is True:
            with repository.transaction():
                try:
                    actor = self.foundation.check_scope_access_for_protected_operation_as(
                        context, permission="tia.request.create", scope=request.scope,
                    )
                except RecordNotFoundError as exc:
                    raise TIAAuthorizationError(
                        "Business scope is not available",
                    ) from exc
                request_id = _tia_idempotent_request_id(actor, request.scope, key)
                try:
                    # Isolate a uniqueness race in a savepoint. A duplicate-key
                    # error must not poison the outer UoW that verifies the replay.
                    with repository.transaction():
                        stored = self._persist_trade_request(
                            actor, replace(request, request_id=request_id),
                        )
                except TradeRequestAlreadyExists:
                    return self._reconcile_tia_request_create_replay(
                        actor=actor, request=request, request_id=request_id,
                        fingerprint=fingerprint,
                    )
            return TradeRequestCreationOutcome(stored.request_id, False, stored)

        actor = self._authorize(context, "tia.request.create", request.scope)
        request_id = _tia_idempotent_request_id(actor, request.scope, key)
        with repository.transaction():
            try:
                with repository.transaction():
                    stored = self._persist_trade_request(
                        actor, replace(request, request_id=request_id),
                    )
            except TradeRequestAlreadyExists:
                return self._reconcile_tia_request_create_replay(
                    actor=actor, request=request, request_id=request_id,
                    fingerprint=fingerprint,
                )
        return TradeRequestCreationOutcome(stored.request_id, False, stored)

    def _reconcile_tia_request_create_replay(
        self, *, actor: str, request: TradeRequest, request_id: str,
        fingerprint: str,
    ) -> TradeRequestCreationOutcome:
        existing = self.trade_requests.get_for_business(
            request_id, business_id=request.scope.business_id,
        )
        if (
            existing.scope != request.scope
            or existing.created_by != actor
            or _tia_request_create_fingerprint(existing) != fingerprint
        ):
            raise TIARequestIdempotencyConflict(
                "Idempotency-Key is already bound to a different TIA request",
            )
        return TradeRequestCreationOutcome(existing.request_id, True)

    def create_trade_request_as(
        self, context: TrustedRequestContext, request: TradeRequest,
    ) -> TradeRequest:
        self._require_shared_uow(self.trade_requests)
        request = self._canonicalize_new_trade_request_scope(request)
        repository = self.foundation.repository
        if getattr(repository, "audit_append_staged_is_atomic", False) is True:
            # One concrete W1 protected-operation slice: the scoped authorization
            # receipt, TradeRequest write and TIA action audit share this exact UoW.
            with repository.transaction():
                try:
                    actor = self.foundation.check_scope_access_for_protected_operation_as(
                        context, permission="tia.request.create", scope=request.scope,
                    )
                except RecordNotFoundError as exc:
                    raise TIAAuthorizationError("Business scope is not available") from exc
                stored = self._persist_trade_request(actor, request)
            return stored

        actor = self._authorize(context, "tia.request.create", request.scope)
        with repository.transaction():
            stored = self._persist_trade_request(actor, request)
        return stored

    def list_trade_requests_as(
        self, context: TrustedRequestContext, *, business_id: str, limit: int = 100,
    ) -> tuple[TradeRequest, ...]:
        actor = self._authorize_business(context, "tia.request.read", business_id)
        with self.foundation.repository.transaction():
            expected_scope = self._authoritative_business_scope(business_id)
            records = self.trade_requests.list_for_business(business_id, limit=limit)
            scoped_records = tuple(item for item in records if item.scope == expected_scope)
            self._audit(actor, "tia.request.list", "trade_request_collection", business_id, business_id)
        return scoped_records

    def get_trade_request_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
    ) -> TradeRequest:
        actor = self._authorize_business(context, "tia.request.read", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
            self._audit(actor, "tia.request.read", "trade_request", request_id, business_id)
        return request

    def list_discovery_candidates_as(
        self, context: TrustedRequestContext, *, request_id: str,
        business_id: str, limit: int = 200,
    ):
        if self.discovery is None:
            raise RuntimeError("Discovery repository is not configured")
        actor = self._authorize_business(context, "tia.request.read", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            records = self.discovery.repository.list_for_request(
                request_id, business_id=business_id, limit=limit,
            )
            # The repository filters by Business; retain the complete request scope
            # (including Company) as the authorization boundary for returned records.
            scoped_records = tuple(item for item in records if item.scope == request.scope)
            self._audit(
                actor, "tia.discovery.candidates.list",
                "discovery_candidate_collection", request_id, business_id,
            )
        return scoped_records

    def transition_trade_request_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
        target: TradeRequestStatus | str, expected_version: int, occurred_at: str,
    ) -> TradeRequest:
        self._require_shared_uow(self.trade_requests)
        actor = self._authorize_business(context, "tia.request.transition", business_id)
        with self.foundation.repository.transaction():
            current = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
            if current.version != expected_version:
                raise TradeRequestConcurrencyConflict(request_id)
            updated = TradeRequestLifecycle.transition(
                current, target=target, actor_id=actor, occurred_at=occurred_at,
            )
            self.trade_requests.save(updated, expected_version=expected_version)
            self._audit(actor, "tia.request.transition", "trade_request", request_id, business_id)
        return updated


    def _research_request_as(self, context, *, request_id, business_id):
        return self.get_trade_request_as(
            context, request_id=request_id, business_id=business_id,
        )

    def list_d03_approved_sources_as(
        self, context, *, request_id, business_id, purpose, correlation_id,
        page_size=100, cursor=None,
    ):
        if self.research_read_port is None:
            raise TIAResearchIntegrationError("D03 Research read port is not configured")
        request = self._research_request_as(
            context, request_id=request_id, business_id=business_id,
        )
        return self.research_read_port.list_approved_sources(
            context, scope=request.scope, purpose=purpose,
            correlation_id=correlation_id, page_size=page_size, cursor=cursor,
        )

    def assess_d03_research_coverage_as(
        self, context, *, request_id, business_id, correlation_id,
    ) -> TIAResearchCoverageAssessment:
        """Return a read-only descriptive D03 coverage assessment for one request version.

        TIA request authorization and D03's own research.read authorization
        remain separate gates. The assessment is in-memory only and never
        selects sources or promotes UNKNOWN coverage.
        """
        if self.research_read_port is None:
            raise TIAResearchIntegrationError("D03 Research read port is not configured")
        request = self._research_request_as(
            context, request_id=request_id, business_id=business_id,
        )
        business = self.foundation.repository.get_business(business_id)
        if business is None or request.scope != Scope(
            business.group_id, business.company_id, business.business_id,
        ):
            raise TIAResearchIntegrationError(
                "TradeRequest scope does not match the authoritative Foundation Business scope"
            )
        plan = TIAResearchCoveragePlanBuilder().build(request)
        return TIAResearchCoverageEvidenceReader(self.research_read_port).assess(
            plan, context, correlation_id=correlation_id,
        )


    def evaluate_d03_source_retrieval_authorization_as(
        self, context, *, request_id, business_id, grant_id, source_id,
        source_version, purpose, correlation_id, request_url, now,
    ) -> RetrievalAuthorizationDisposition:
        """Evaluate one D03-persisted grant at point of use; this method performs no fetch."""
        if self.research_read_port is None:
            raise TIAResearchIntegrationError("D03 Research read port is not configured")
        reader = getattr(self.research_read_port, "read_source_retrieval_grant", None)
        if not callable(reader):
            raise TIAResearchIntegrationError("D03 retrieval-grant read operation is not configured")
        request = self._research_request_as(
            context, request_id=request_id, business_id=business_id,
        )
        business = self.foundation.repository.get_business(business_id)
        if business is None or request.scope != Scope(
            business.group_id, business.company_id, business.business_id,
        ):
            raise TIAResearchIntegrationError(
                "TradeRequest scope does not match the authoritative Foundation Business scope"
            )
        grant = reader(
            context, grant_id=grant_id, source_id=source_id,
            source_version=source_version, scope=request.scope,
            purpose=purpose, correlation_id=correlation_id,
        )
        if grant is None:
            return RetrievalAuthorizationDisposition.DENIED
        return evaluate_source_retrieval_authorization(
            grant, source_id=source_id, source_version=source_version,
            scope=request.scope, purpose=purpose, request_url=request_url, now=now,
        )

    def read_d03_active_project_as(
        self, context, *, request_id, business_id, project_id, purpose, correlation_id,
    ):
        if self.research_read_port is None:
            raise TIAResearchIntegrationError("D03 Research read port is not configured")
        request = self._research_request_as(
            context, request_id=request_id, business_id=business_id,
        )
        return self.research_read_port.read_active_project(
            context, scope=request.scope, purpose=purpose,
            correlation_id=correlation_id, project_id=project_id,
        )

    def link_d03_project_as(
        self, context, *, request_id, business_id, project_id, correlation_id,
    ) -> TIAProjectLinkCreationOutcome:
        """Owner-only immutable link to an existing ACTIVE D03 project version."""
        if self.research_read_port is None or self.research_project_links is None:
            raise TIAResearchIntegrationError("D03 Research read port and TIA project-link repository are required")
        if not isinstance(project_id, str) or not project_id or project_id != project_id.strip():
            raise ValueError("D03 project ID must be an exact non-empty identifier")
        actor = self.foundation._require_owner_context(context)
        if getattr(getattr(self.foundation, "repository", None), "connection", None) is None:
            raise TIAResearchIntegrationError(
                "Foundation repository must expose the shared transaction connection for project linking"
            )
        try:
            self._require_shared_uow(self.trade_requests, self.research_project_links)
        except TIAAuthorizationError as exc:
            raise TIAResearchIntegrationError(
                "TIA project link and Foundation audit must share the exact database transaction"
            ) from exc

        with self.foundation.repository.transaction():
            business = self.foundation.repository.get_business(business_id)
            if business is None:
                raise TIAAuthorizationError("Business scope is not available")
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            expected_scope = Scope(
                business.group_id, business.company_id, business.business_id,
            )
            if request.scope != expected_scope:
                raise TIAResearchIntegrationError(
                    "TradeRequest scope does not match the authoritative Foundation Business scope"
                )
            existing = self.research_project_links.get_for_request(
                request_id=request_id, request_version=request.version,
                scope=expected_scope,
            )
            if existing is not None:
                if existing.project_id == project_id:
                    # Reconcile the audit for historical links as well as new links.
                    stored = existing
                else:
                    raise ResearchProjectLinkConflict(
                        "This TIA request version is already immutably linked to another D03 project version"
                    )
            else:
                stored = None

        project_version = None
        if stored is None:
            project_page = self.research_read_port.read_active_project(
                context, scope=request.scope, purpose="TIA project link",
                correlation_id=correlation_id, project_id=project_id,
            )
            if (
                not isinstance(project_page, ResearchReadPage)
                or project_page.scope != request.scope
                or project_page.outcome != ResearchReadOutcome.COMPLETE
                or len(project_page.items) != 1
                or project_page.items[0].project_id != project_id
                or project_page.items[0].status != "active"
            ):
                raise TIAResearchIntegrationError(
                    "Only an exact-scope ACTIVE D03 project can be linked to TIA"
                )
            project_version = project_page.items[0].project_version

        with self.foundation.repository.transaction():
            current_business = self.foundation.repository.get_business(business_id)
            current_request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            current_scope = Scope(
                current_business.group_id, current_business.company_id,
                current_business.business_id,
            ) if current_business is not None else None
            if current_scope is None or current_request.scope != current_scope:
                raise TIAResearchIntegrationError(
                    "TradeRequest scope changed or no longer matches the Foundation Business"
                )
            if current_request.version != request.version:
                raise TIAResearchIntegrationError(
                    "TradeRequest version changed while the D03 project was being verified"
                )

            existing = self.research_project_links.get_for_request(
                request_id=request_id, request_version=current_request.version,
                scope=current_scope,
            )
            created = False
            if existing is not None:
                if existing.project_id != project_id or (
                    project_version is not None and existing.project_version != project_version
                ):
                    raise ResearchProjectLinkConflict(
                        "This TIA request version is already immutably linked to another D03 project version"
                    )
                stored = existing
            elif stored is not None:
                # The immutable link was read before the D03 call; it must still be
                # the exact same row inside the write transaction.
                raise TIAResearchIntegrationError(
                    "Existing D03 project link changed during audit reconciliation"
                )
            else:
                candidate = ResearchProjectLink(
                    link_id=f"tia-d03-link:{uuid4().hex}",
                    request_id=request_id,
                    request_version=current_request.version,
                    project_id=project_id,
                    project_version=project_version,
                    scope=current_scope,
                    created_by=actor,
                    created_at=self.clock().isoformat(),
                )
                try:
                    stored, created = self.research_project_links.create(candidate)
                except ResearchProjectLinkConflict:
                    # A concurrent exact retry may have committed the same binding.
                    # Re-read and reconcile only that exact immutable link.
                    raced = self.research_project_links.get_for_request(
                        request_id=request_id, request_version=current_request.version,
                        scope=current_scope,
                    )
                    if raced is not None and (
                        raced.project_id == project_id and raced.project_version == project_version
                    ):
                        stored = raced
                        created = False
                    else:
                        raise
            audit_to_verify = self._ensure_d03_project_link_audit_in_current_transaction(stored)

        if audit_to_verify is not None:
            lookup = self.foundation.repository.lookup_audit_event(audit_to_verify)
            if getattr(getattr(lookup, "status", None), "value", None) != "FOUND_EXACT":
                raise TIAResearchIntegrationError(
                    "D03 project link committed without an exact Foundation audit acknowledgement"
                )
        return TIAProjectLinkCreationOutcome(stored, created)

    def _validate_research_request_business_scope(self, request, *, business_id):
        business = self.foundation.repository.get_business(business_id)
        if business is None or request.scope != Scope(
            business.group_id, business.company_id, business.business_id,
        ):
            raise TIAResearchIntegrationError(
                "TradeRequest scope does not match the authoritative Foundation Business scope"
            )

    def _list_d03_project_evidence_for_link_as(
        self, context, *, request, link, purpose, correlation_id,
        page_size=100, cursor=None,
    ):
        project_page = self.research_read_port.read_active_project(
            context, scope=request.scope, purpose=purpose,
            correlation_id=correlation_id, project_id=link.project_id,
        )
        if (
            not isinstance(project_page, ResearchReadPage)
            or project_page.scope != request.scope
            or project_page.outcome != ResearchReadOutcome.COMPLETE
            or len(project_page.items) != 1
            or project_page.items[0].project_id != link.project_id
            or project_page.items[0].project_version != link.project_version
            or project_page.items[0].status != "active"
        ):
            raise TIAResearchIntegrationError(
                "D03 project is not the ACTIVE immutable version bound to this TIA request"
            )
        page = self.research_read_port.list_project_evidence(
            context, scope=request.scope, purpose=purpose,
            correlation_id=correlation_id, project_id=link.project_id,
            page_size=page_size, cursor=cursor,
        )
        if not isinstance(page, ResearchReadPage) or page.scope != request.scope:
            raise TIAResearchIntegrationError(
                "D03 evidence page does not match the exact TIA Business scope"
            )
        return page

    def list_d03_project_evidence_as(
        self, context, *, request_id, business_id, project_id, purpose,
        correlation_id, page_size=100, cursor=None,
    ):
        if self.research_read_port is None or self.research_project_links is None:
            raise TIAResearchIntegrationError("D03 Research read port and TIA project-link repository are required")
        request = self._research_request_as(
            context, request_id=request_id, business_id=business_id,
        )
        self._validate_research_request_business_scope(request, business_id=business_id)
        with self.foundation.repository.transaction():
            link = self.research_project_links.get_for_request(
                request_id=request.request_id, request_version=request.version,
                scope=request.scope,
            )
        if link is None or link.project_id != project_id:
            raise TIAResearchIntegrationError(
                "No exact-scope immutable D03 project link exists for this TIA request version"
            )
        return self._list_d03_project_evidence_for_link_as(
            context, request=request, link=link, purpose=purpose,
            correlation_id=correlation_id, page_size=page_size, cursor=cursor,
        )

    def list_current_d03_project_evidence_as(
        self, context, *, request_id, business_id, purpose,
        correlation_id, page_size=100, cursor=None,
    ) -> TIAProjectEvidenceReadOutcome:
        """Read D03 evidence only through the exact project link for the current request version."""
        if self.research_read_port is None or self.research_project_links is None:
            raise TIAResearchIntegrationError("D03 Research read port and TIA project-link repository are required")
        request = self._research_request_as(
            context, request_id=request_id, business_id=business_id,
        )
        self._validate_research_request_business_scope(request, business_id=business_id)
        with self.foundation.repository.transaction():
            history = self.research_project_links.list_for_request(
                request_id=request.request_id, scope=request.scope,
            )
            link = self.research_project_links.get_for_request(
                request_id=request.request_id, request_version=request.version,
                scope=request.scope,
            )
        if link is None:
            return TIAProjectEvidenceReadOutcome(
                request_id=request.request_id,
                request_version=request.version,
                link_status="STALE_LINK" if history else "NOT_LINKED",
                project_link=None,
                page=None,
            )
        page = self._list_d03_project_evidence_for_link_as(
            context, request=request, link=link, purpose=purpose,
            correlation_id=correlation_id, page_size=page_size, cursor=cursor,
        )
        return TIAProjectEvidenceReadOutcome(
            request_id=request.request_id,
            request_version=request.version,
            link_status="LINKED",
            project_link=link,
            page=page,
        )

    def preview_capability_evidence_provenance_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
        counterparty_id: str, evidence_id: str, family: CapabilityFamily,
        activity: str, correlation_id: str,
    ) -> TIACapabilityEvidenceProvenancePreviewOutcome:
        """Preview exact TIA↔D03 source provenance; never persist or verify a capability."""
        if not isinstance(family, CapabilityFamily):
            raise ValueError("A supported capability family is required")
        if not isinstance(activity, str) or not activity.strip() or len(activity) > 500:
            raise ValueError("A source-grounded capability activity is required")
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise ValueError("An exact TIA evidence ID is required")
        if (
            not isinstance(correlation_id, str)
            or not 1 <= len(correlation_id) <= 256
            or any(not 0x21 <= ord(character) <= 0x7E for character in correlation_id)
        ):
            raise ValueError("correlation_id must contain 1–256 visible ASCII characters")

        counterparty = self.get_counterparty_as(
            context, counterparty_id=counterparty_id, business_id=business_id,
        )
        evidence_items = self.list_counterparty_evidence_as(
            context, counterparty_id=counterparty_id, business_id=business_id, limit=500,
        )
        evidence = next((item for item in evidence_items if item.evidence_id == evidence_id), None)
        if evidence is None:
            raise EvidenceNotFound(evidence_id)

        request = self._research_request_as(
            context, request_id=request_id, business_id=business_id,
        )
        if request.scope != counterparty.scope or evidence.scope != counterparty.scope:
            raise TIAAuthorizationError(
                "Capability evidence, counterparty and TradeRequest must share the exact Group/Company/Business scope"
            )
        assertion_id = "CAPA-PREVIEW-" + hashlib.sha256(
            f"{request_id}|{request.version}|{counterparty_id}|{evidence_id}|{family.value}|{activity}".encode("utf-8")
        ).hexdigest()[:24].upper()
        assertion = CounterpartyCapabilityAssertion(
            assertion_id=assertion_id,
            scope=counterparty.scope,
            counterparty_id=counterparty_id,
            family=family,
            activity=activity.strip(),
            claim_key=evidence.claim_key,
            source_wording=evidence.observation,
            evidence_ids=(evidence.evidence_id,),
        )
        d03 = self.list_current_d03_project_evidence_as(
            context, request_id=request_id, business_id=business_id,
            purpose="TIA claim evidence", correlation_id=correlation_id,
            page_size=100, cursor=None,
        )
        if d03.page is None:
            return TIACapabilityEvidenceProvenancePreviewOutcome(
                request_id=request_id, request_version=d03.request_version,
                link_status=d03.link_status, page_outcome=None,
                assertion=assertion, provenance_link=None,
                gaps=("d03_project_not_linked_for_current_request_version",),
            )

        first_page = d03.page
        pages = [first_page]
        page = first_page
        for _ in range(4):
            if page.outcome is ResearchReadOutcome.COMPLETE:
                break
            if (
                page.outcome is not ResearchReadOutcome.INCOMPLETE
                or page.terminal_page
                or not page.next_cursor
                or not page.snapshot_ref
                or not page.ordering
            ):
                break
            next_outcome = self.list_current_d03_project_evidence_as(
                context, request_id=request_id, business_id=business_id,
                purpose="TIA claim evidence", correlation_id=correlation_id,
                page_size=100, cursor=page.next_cursor,
            )
            next_page = next_outcome.page
            if (
                next_page is None
                or next_outcome.link_status != d03.link_status
                or next_outcome.request_version != d03.request_version
                or next_outcome.project_link is None
                or d03.project_link is None
                or next_outcome.project_link.link_id != d03.project_link.link_id
                or next_page.scope != first_page.scope
                or next_page.query_fingerprint != first_page.query_fingerprint
                or next_page.snapshot_ref != first_page.snapshot_ref
                or next_page.ordering != first_page.ordering
                or next_page.outcome not in {
                    ResearchReadOutcome.COMPLETE, ResearchReadOutcome.INCOMPLETE,
                }
            ):
                break
            pages.append(next_page)
            page = next_page

        terminal = (
            page.outcome is ResearchReadOutcome.COMPLETE
            and page.terminal_page is True
            and page.next_cursor is None
        )
        if not terminal:
            return TIACapabilityEvidenceProvenancePreviewOutcome(
                request_id=request_id, request_version=d03.request_version,
                link_status=d03.link_status, page_outcome="incomplete",
                assertion=assertion, provenance_link=None,
                gaps=("d03_evidence_page_not_complete_terminal_or_exhaustive",),
            )
        all_items = tuple(item for current_page in pages for item in current_page.items)
        complete_page = ResearchReadPage(
            outcome=ResearchReadOutcome.COMPLETE,
            scope=first_page.scope,
            query_fingerprint=first_page.query_fingerprint,
            snapshot_ref=first_page.snapshot_ref,
            ordering=first_page.ordering,
            terminal_page=True,
            next_cursor=None,
            items=all_items,
        )
        provenance = link_capability_assertion_to_d03_evidence(
            assertion, (evidence,), complete_page,
            project_id=d03.project_link.project_id, scope=counterparty.scope,
        )
        return TIACapabilityEvidenceProvenancePreviewOutcome(
            request_id=request_id, request_version=d03.request_version,
            link_status=d03.link_status, page_outcome=page.outcome.value,
            assertion=assertion, provenance_link=provenance,
            gaps=provenance.gaps,
        )

    def _authoritative_business_scope(self, business_id: str) -> Scope:
        business_reader = getattr(self.foundation.repository, "get_business", None)
        if not callable(business_reader):
            raise TIAResearchIntegrationError(
                "Foundation Business read port is unavailable for exact scope validation"
            )
        business = business_reader(business_id)
        if business is None:
            raise TIAAuthorizationError("Business scope is not available")
        return Scope(business.group_id, business.company_id, business.business_id)

    def _assert_authoritative_business_scope(self, scope: Scope) -> Scope:
        expected_scope = self._authoritative_business_scope(scope.business_id)
        if scope != expected_scope:
            raise TIAResearchIntegrationError(
                "Record scope does not match the authoritative Foundation Business scope"
            )
        return expected_scope

    def _authorize_business(self, context: TrustedRequestContext, permission: str, business_id: str) -> str:
        return self._authorize(
            context, permission, self._authoritative_business_scope(business_id),
        )

    def _get_trade_request_for_business_exact(
        self, request_id: str, *, business_id: str,
    ):
        """Read a request only when its complete persisted scope matches Foundation."""
        request = self.trade_requests.get_for_business(
            request_id, business_id=business_id,
        )
        expected_scope = self._authoritative_business_scope(business_id)
        if request.scope != expected_scope:
            raise TIAResearchIntegrationError(
                "TradeRequest scope does not match the authoritative Foundation Business scope"
            )
        return request

    def create_counterparty_as(
        self, context: TrustedRequestContext, item: CounterpartyProfile,
    ) -> CounterpartyProfile:
        actor = self._authorize(context, "tia.counterparty.create", item.scope)
        with self.foundation.repository.transaction():
            self.counterparties.create(item)
            self._audit(actor, "tia.counterparty.create", "counterparty", item.counterparty_id, item.scope.business_id)
        return item

    def get_counterparty_as(
        self, context: TrustedRequestContext, *, counterparty_id: str, business_id: str,
    ) -> CounterpartyProfile:
        actor = self._authorize_business(context, "tia.counterparty.read", business_id)
        with self.foundation.repository.transaction():
            item = self.counterparties.get(counterparty_id, business_id=business_id)
            self._assert_authoritative_business_scope(item.scope)
            self._audit(actor, "tia.counterparty.read", "counterparty", counterparty_id, business_id)
        return item

    def list_counterparty_evidence_as(
        self, context: TrustedRequestContext, *,
        counterparty_id: str, business_id: str, limit: int = 200,
    ) -> tuple[EvidenceItem, ...]:
        actor = self._authorize_business(context, "tia.counterparty.read", business_id)
        with self.foundation.repository.transaction():
            counterparty = self.counterparties.get(
                counterparty_id, business_id=business_id,
            )
            self._assert_authoritative_business_scope(counterparty.scope)
            records = self.evidence.list_for_subject(
                counterparty_id, business_id=business_id,
                subject_type="counterparty", limit=limit,
            )
            scoped = tuple(item for item in records if item.scope == counterparty.scope)
            self._audit(
                actor, "tia.evidence.list", "evidence_collection",
                counterparty_id, business_id,
            )
        return scoped

    def list_counterparty_claim_assessments_as(
        self, context: TrustedRequestContext, *,
        counterparty_id: str, business_id: str, limit: int = 200,
    ) -> tuple[ClaimAssessment, ...]:
        actor = self._authorize_business(context, "tia.counterparty.read", business_id)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self.foundation.repository.transaction():
            counterparty = self.counterparties.get(
                counterparty_id, business_id=business_id,
            )
            self._assert_authoritative_business_scope(counterparty.scope)
            assessments = self.evidence.list_assessments_for_subject(
                business_id=business_id, subject_type="counterparty",
                subject_id=counterparty_id, limit=limit,
            )
            scoped = tuple(item for item in assessments if item.scope == counterparty.scope)
            self._audit(
                actor, "tia.evidence.list", "evidence_collection",
                counterparty_id, business_id,
            )
        return scoped

    def list_counterparty_d03_receipt_bindings_as_owner(
        self, context: TrustedRequestContext, *, request_id: str,
        counterparty_id: str, business_id: str, limit: int = 200,
    ) -> TIAD03ReceiptBindingHistoryOutcome:
        """Read immutable TIA-side D03 byte-receipt history for one exact Owner scope."""
        actor = self.foundation._require_owner_context(context)
        authorized_actor = self._authorize_business(
            context, "tia.counterparty.read", business_id,
        )
        if actor != authorized_actor:
            raise TIAAuthorizationError("Owner identity and Business authorization actor do not match")
        if self.d03_receipt_bindings is None or self.research_project_links is None:
            raise TIAResearchIntegrationError(
                "TIA D03 receipt-binding and immutable project-link repositories are required"
            )
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        if getattr(self.foundation.repository, "connection", None) is None:
            raise TIAResearchIntegrationError(
                "Foundation audit repository must expose the shared transaction connection"
            )
        self._require_shared_uow(
            self.trade_requests, self.counterparties, self.evidence,
            self.d03_receipt_bindings, self.research_project_links,
        )

        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            counterparty = self.counterparties.get(
                counterparty_id, business_id=business_id,
            )
            if request.scope != counterparty.scope or request.scope.business_id != business_id:
                raise TIAAuthorizationError(
                    "TradeRequest and Counterparty must share the exact authoritative Business scope"
                )
            evidence_items = self.evidence.list_for_subject(
                counterparty_id, business_id=business_id,
                subject_type="counterparty", limit=500,
            )
            exact_evidence = tuple(
                item for item in evidence_items
                if item.scope == request.scope
                and item.subject_type == "counterparty"
                and item.subject_id == counterparty_id
            )
            truncated = len(evidence_items) >= 500
            history_items = []
            for evidence in exact_evidence:
                records = self.d03_receipt_bindings.list_for_tia_evidence(
                    evidence.evidence_id, business_id=business_id, limit=limit,
                )
                if len(records) >= limit:
                    truncated = True
                for binding in records:
                    if binding.scope != request.scope or binding.tia_evidence_id != evidence.evidence_id:
                        raise TIAResearchIntegrationError(
                            "D03 receipt binding does not match the exact TIA evidence and Business scope"
                        )
                    if binding.tia_request_id != request_id or binding.tia_request_version is None:
                        continue
                    if binding.d03_project_version is None or binding.tia_project_link_id is None:
                        link_status = "LEGACY_UNBOUND"
                    else:
                        link = self.research_project_links.get_for_request(
                            request_id=request_id,
                            request_version=binding.tia_request_version,
                            scope=request.scope,
                        )
                        if link is None:
                            link_status = "LINK_MISSING"
                        elif (
                            link.link_id != binding.tia_project_link_id
                            or link.project_id != binding.d03_project_id
                            or link.project_version != binding.d03_project_version
                        ):
                            link_status = "LINK_CONFLICT"
                        elif binding.tia_request_version == request.version:
                            link_status = "CURRENT"
                        else:
                            link_status = "HISTORICAL"
                    history_items.append(TIAD03ReceiptBindingHistoryItem(
                        binding=binding, request_link_status=link_status,
                    ))
                    if len(history_items) > limit:
                        truncated = True
                        break
                if len(history_items) > limit:
                    break
            history_items.sort(
                key=lambda item: (item.binding.verified_at, item.binding.binding_id),
                reverse=True,
            )
            returned = tuple(history_items[:limit])
            self._audit(
                actor, "tia.evidence.d03_receipt_binding.list",
                "tia_d03_receipt_binding_collection",
                f"{request_id}:{counterparty_id}", business_id,
            )
        return TIAD03ReceiptBindingHistoryOutcome(
            request_id=request_id, current_request_version=request.version,
            counterparty_id=counterparty_id, items=returned,
            history_complete=not truncated, truncated=truncated,
        )

    def assess_claim_as_owner(
        self, context: TrustedRequestContext, *, scope: Scope,
        subject_type: str, subject_id: str, claim_key: str,
        classification: EvidenceClassification, evidence_ids: tuple[str, ...], rationale: str,
        idempotency_key: str,
    ) -> ClaimAssessment:
        """Record an explicitly Owner-authored claim assessment; never infer truth."""
        actor = self.foundation._require_owner_context(context)
        if not isinstance(scope, Scope) or not scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not all(isinstance(value, str) and value.strip() for value in (
            subject_type, subject_id, claim_key, rationale, idempotency_key,
        )):
            raise ValueError("Subject, claim, rationale and idempotency key are required")
        if len(idempotency_key) > 200:
            raise ValueError("Idempotency key exceeds 200 characters")
        if subject_type not in {"counterparty", "trade_request"}:
            raise ValueError("Claim assessment subject must be a counterparty or trade request")
        if not isinstance(evidence_ids, tuple) or not evidence_ids or any(
            not isinstance(value, str) or not value.strip() for value in evidence_ids
        ) or len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError("Unique exact evidence IDs are required")
        if not isinstance(rationale, str) or len(rationale) > 5000:
            raise ValueError("Assessment rationale must not exceed 5000 characters")
        self._require_shared_uow(self.evidence)
        assessment_id = "ASM-" + hashlib.sha256(
            f"{actor}|{scope.business_id}|{idempotency_key}".encode("utf-8")
        ).hexdigest()[:32].upper()
        with self.foundation.repository.transaction():
            if subject_type == "counterparty":
                subject = self.counterparties.get(subject_id, business_id=scope.business_id)
            else:
                subject = self._get_trade_request_for_business_exact(subject_id, business_id=scope.business_id)
            if subject.scope != scope:
                raise TIAAuthorizationError("Claim subject does not match the exact Group/Company/Business scope")
            for evidence_id in evidence_ids:
                evidence = self.evidence.get_evidence(evidence_id, business_id=scope.business_id)
                if (
                    evidence.scope != scope
                    or evidence.subject_type != subject_type
                    or evidence.subject_id != subject_id
                    or evidence.claim_key != claim_key
                ):
                    raise ValueError("Every evidence reference must match the exact scope, subject and claim")
            assessment = ClaimAssessment(
                assessment_id=assessment_id, scope=scope,
                subject_type=subject_type, subject_id=subject_id,
                claim_key=claim_key, classification=classification,
                evidence_ids=evidence_ids, rationale=rationale,
                assessed_by=actor, assessed_at=self.clock().isoformat(),
            )
            try:
                existing = self.evidence.get_assessment(
                    assessment_id, business_id=scope.business_id,
                )
            except EvidenceNotFound:
                existing = None
            def same_assessment(left: ClaimAssessment, right: ClaimAssessment) -> bool:
                return (
                    left.assessment_id == right.assessment_id
                    and left.scope == right.scope
                    and left.subject_type == right.subject_type
                    and left.subject_id == right.subject_id
                    and left.claim_key == right.claim_key
                    and left.classification == right.classification
                    and left.evidence_ids == right.evidence_ids
                    and left.rationale == right.rationale
                    and left.assessed_by == right.assessed_by
                )
            if existing is not None:
                if not same_assessment(existing, assessment):
                    raise EvidenceAlreadyExists(assessment_id)
                return existing
            try:
                self.evidence.add_assessment(assessment)
            except EvidenceAlreadyExists:
                existing = self.evidence.get_assessment(
                    assessment_id, business_id=scope.business_id,
                )
                if not same_assessment(existing, assessment):
                    raise
                return existing
            self._audit(
                actor, "tia.evidence.assess", "claim_assessment",
                assessment_id, scope.business_id,
            )
        return assessment

    def add_evidence_as(
        self, context: TrustedRequestContext, item: EvidenceItem,
    ) -> EvidenceItem:
        actor = self._authorize(context, "tia.evidence.add", item.scope)
        with self.foundation.repository.transaction():
            if item.subject_type == "counterparty":
                subject = self.counterparties.get(
                    item.subject_id, business_id=item.scope.business_id,
                )
                if subject.scope != item.scope:
                    raise TIAAuthorizationError(
                        "Evidence subject must match the exact Group/Company/Business scope"
                    )
            elif item.subject_type == "trade_request":
                subject = self._get_trade_request_for_business_exact(
                    item.subject_id, business_id=item.scope.business_id,
                )
                if subject.scope != item.scope:
                    raise TIAAuthorizationError(
                        "Evidence subject must match the exact Group/Company/Business scope"
                    )
            else:
                raise ValueError("TIA evidence must reference a registered counterparty or trade request")
            self.evidence.add_evidence(item)
            self._audit(actor, "tia.evidence.add", "evidence", item.evidence_id, item.scope.business_id)
        return item

    def run_discovery_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str, adapter: DiscoveryAdapter,
    ) -> DiscoveryRunResult:
        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
            result = self.discovery.run(request, adapter)
            self._audit(actor, "tia.discovery.run", "trade_request", request.request_id, business_id)
        return result

    def plan_country_desk_search_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str, correlation_id: str,
    ) -> TIAResearchDeskPlan:
        """Build an authenticated, exact-request Research Desk plan from trusted ports."""
        if self.research_desk_service is None:
            raise TIAResearchIntegrationError("TIA Research Desk inputs are not configured")
        if (
            not isinstance(correlation_id, str)
            or not 1 <= len(correlation_id) <= 256
            or any(not 0x21 <= ord(character) <= 0x7E for character in correlation_id)
        ):
            raise ValueError("correlation_id must contain 1–256 visible ASCII characters")
        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise ValueError("Research Desk planning requires a request in IN_DISCOVERY status")
        current_time = self.clock()
        if (
            not isinstance(current_time, datetime)
            or current_time.tzinfo is None
            or current_time.utcoffset() != timezone.utc.utcoffset(current_time)
        ):
            raise ValueError("TIA application clock must return a timezone-aware UTC datetime")
        now = current_time.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        plan = self.research_desk_service.plan(
            request, now=now, trusted_context=context, correlation_id=correlation_id,
        )
        if plan.request_id != request.request_id or plan.request_version != request.version:
            raise ValueError("Research Desk plan does not bind the exact current TradeRequest version")
        with self.foundation.repository.transaction():
            self._audit(
                actor, "tia.discovery.run", "country_desk_research_plan",
                request_id, business_id,
            )
        return plan

    def prepare_research_desk_search_disclosure_as(
        self, context: TrustedRequestContext, *, request_id: str,
        business_id: str, idempotency_key: str, correlation_id: str,
    ) -> TIAResearchDisclosurePreparationOutcome:
        """Prepare a separate exact-payload disclosure case for each configured provider."""
        primary = self._prepare_research_desk_search_disclosure_for_provider_as(
            context, request_id=request_id, business_id=business_id,
            idempotency_key=idempotency_key, correlation_id=correlation_id,
            provider_runtime=self.country_desk_search_runtime,
            provider_id=self.country_desk_search_provider_id,
            provider_version=self.country_desk_search_provider_version,
        )
        if self.country_desk_search_fallback_runtime is None:
            return primary
        fallback = self._prepare_research_desk_search_disclosure_for_provider_as(
            context, request_id=request_id, business_id=business_id,
            idempotency_key=idempotency_key, correlation_id=correlation_id,
            provider_runtime=self.country_desk_search_fallback_runtime,
            provider_id=self.country_desk_search_fallback_provider_id,
            provider_version=self.country_desk_search_fallback_provider_version,
        )
        if (
            primary.task_id != fallback.task_id
            or primary.search_request != fallback.search_request
            or search_request_payload_sha256(primary.search_request)
                != search_request_payload_sha256(fallback.search_request)
        ):
            raise TIARequestIdempotencyConflict(
                "TradeRequest or planned query payload changed while preparing provider-specific disclosures",
            )
        return replace(primary, additional_provider_preparations=({
            "provider_id": self.country_desk_search_fallback_provider_id,
            "provider_version": self.country_desk_search_fallback_provider_version,
            "service_id": self.country_desk_search_fallback_runtime.service_id,
            "approval_request_id": fallback.approval_request_id,
            "evidence_ref": fallback.evidence_ref,
            "approval_status": fallback.approval_status,
            "expires_at": fallback.expires_at,
            "idempotent_replay": fallback.idempotent_replay,
        },))

    def _prepare_research_desk_search_disclosure_for_provider_as(
        self, context: TrustedRequestContext, *, request_id: str,
        business_id: str, idempotency_key: str, correlation_id: str,
        provider_runtime: GovernedResearchSearchRuntime,
        provider_id: str, provider_version: str,
        search_request_override: SearchRequest | None = None,
        task_id_override: str | None = None,
        additional_source_lineage_refs: tuple[str, ...] = (),
        prior_run_id: str | None = None,
    ) -> TIAResearchDisclosurePreparationOutcome:
        """Prepare exact provider-bound search disclosure evidence; never invoke or reserve."""
        _validate_tia_request_idempotency_key(idempotency_key)
        if provider_runtime is None:
            raise TIAResearchIntegrationError("Governed Country Desk search runtime is not configured")
        plan = self.plan_country_desk_search_as(
            context, request_id=request_id, business_id=business_id, correlation_id=correlation_id,
        )
        if search_request_override is not None:
            search_request = search_request_override
        elif plan.query_handoff is not None:
            search_request = build_group_search_request(plan.query_handoff.query_plan)
        elif plan.exploratory_plan is not None and plan.exploratory_plan.queries:
            search_request = build_group_exploratory_search_request(plan.exploratory_plan)
        else:
            raise TIAResearchIntegrationError("Research Desk plan contains no outbound search frontier")
        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
            business = self.foundation.repository.get_business(business_id)
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise ValueError("Search disclosure preparation requires a request in IN_DISCOVERY status")
        if business is None or request.scope.business_id != business_id:
            raise TIAAuthorizationError("Search disclosure Business scope is unavailable")
        if search_request.request_id != request.request_id or search_request.request_version != request.version:
            raise ValueError("SearchRequest does not bind the exact current TradeRequest version")
        if search_request_override is not None:
            planned_queries = {
                query.query_id: query for query in (
                    build_group_search_request(plan.query_handoff.query_plan).queries
                    if plan.query_handoff is not None
                    else build_group_exploratory_search_request(plan.exploratory_plan).queries
                )
            }
            if any(planned_queries.get(query.query_id) != query for query in search_request.queries):
                raise ValueError("Subset disclosure query payload differs from the current plan")
        service_id = provider_runtime.service_id
        payload_digest = search_request_payload_sha256(search_request)
        task_id = task_id_override or _tia_search_disclosure_task_id(
            business_id=business_id, request_id=request.request_id, request_version=request.version,
            plan_digest=search_request.plan_digest, payload_sha256=payload_digest,
        )
        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() != timezone.utc.utcoffset(now):
            raise ValueError("TIA application clock must return a timezone-aware UTC datetime")
        now = now.astimezone(timezone.utc)
        created_at = now.isoformat().replace("+00:00", "Z")
        expires_at = (now + timedelta(hours=24)).isoformat().replace("+00:00", "Z")
        lineage = {
            ref for query in search_request.queries
            for ref in (*query.country_source_refs, *query.language_source_refs)
        }
        lineage.add(f"tia-trade-request://{request.request_id}/versions/{request.version}")
        lineage.update(additional_source_lineage_refs)
        _validate_tia_request_idempotency_key(idempotency_key)
        key_digest = hashlib.sha256(idempotency_key.encode("ascii")).hexdigest()
        case = SearchDisclosureApprovalCase(
            authorization_id="search-disclosure-auth:" + hashlib.sha256(
                f"{payload_digest}|{provider_id}|{provider_version}|{service_id}".encode("utf-8"),
            ).hexdigest(),
            approval_request_id=search_disclosure_approval_request_id(
                business_id=business_id, actor_id=actor, task_id=task_id,
                request_id=search_request.request_id, request_version=search_request.request_version,
                plan_digest=search_request.plan_digest, payload_sha256=payload_digest,
                provider_id=provider_id, provider_version=provider_version,
                service_id=service_id, purpose=SEARCH_DISCLOSURE_PURPOSE,
            ),
            group_id=request.scope.group_id, company_id=request.scope.company_id,
            business_id=business_id, actor_id=actor, task_id=task_id,
            request_id=search_request.request_id, request_version=search_request.request_version,
            plan_digest=search_request.plan_digest, payload_sha256=payload_digest,
            provider_id=provider_id, provider_version=provider_version,
            service_id=service_id, purpose=SEARCH_DISCLOSURE_PURPOSE,
            effective_classification="public",
            approved_query_ids=tuple(query.query_id for query in search_request.queries),
            source_lineage_refs=tuple(sorted(lineage)),
            created_at=created_at, expires_at=expires_at,
            idempotency_key_sha256=key_digest,
            approved_query_payloads=tuple(json.dumps({
                "query_id": q.query_id, "query_text": q.query_text, "language": q.language,
                "country_code": q.country_code, "country_role": q.country_role,
                "country_text": q.country_text, "country_code_hint": q.country_code_hint,
                "country_role_hint": q.country_role_hint, "source_category": q.source_category,
                "reason_codes": list(q.reason_codes),
                "country_source_refs": list(q.country_source_refs),
                "language_source_refs": list(q.language_source_refs),
            }, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for q in search_request.queries),
        )
        if self.search_disclosure_workflow is None:
            self.search_disclosure_workflow = FoundationSearchDisclosureApprovalWorkflow(
                self.foundation,
                require_durable_store=self.search_disclosure_require_durable_store,
            )
        repository = self.foundation.repository
        existing = repository.get_approval_request(case.approval_request_id)
        if existing is not None:
            if not existing.evidence_refs:
                raise TIARequestIdempotencyConflict("Existing disclosure approval has incomplete or different payload evidence")
            records = [repository.get_evidence_record_by_ref(ref) for ref in existing.evidence_refs if ref.startswith("evidence://")]
            records = [item for item in records if item is not None and item.filename == "search-disclosure-approval.json"]
            if len(records) != 1:
                raise TIARequestIdempotencyConflict("Existing disclosure approval has different payload evidence")
            evidence = records[0]
            stored_content = self.foundation.evidence.read_verified_content(evidence.evidence_id)
            try:
                stored_case = json.loads(stored_content.decode("utf-8"))
                expected_case = json.loads(search_disclosure_case_bytes(case).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise TIARequestIdempotencyConflict("Existing disclosure evidence is not a valid canonical case") from exc
            # Creation/expiry timestamps are immutable on first submission; a retry
            # at a later wall-clock time must still replay that exact submitted case.
            comparable = {key: value for key, value in expected_case.items()
                          if key not in {"created_at", "expires_at"}}
            if any(stored_case.get(key) != value for key, value in comparable.items()):
                raise TIARequestIdempotencyConflict("Idempotency-Key is already bound to a different payload")
            if stored_case.get("idempotency_key_sha256") != key_digest:
                raise TIARequestIdempotencyConflict("Idempotency-Key is already bound to a different payload")
            case_expiry = stored_case.get("expires_at")
            if not isinstance(case_expiry, str) or not case_expiry:
                raise TIARequestIdempotencyConflict("Existing disclosure evidence has no valid expiry")
            approval, replay = existing, True
        else:
            approval, evidence = self.search_disclosure_workflow.create_and_submit(
                case, requester_id=actor, preparer_id=actor,
            )
            replay = False
        with self.foundation.repository.transaction():
            self._audit(actor, "tia.research.search_disclosure.prepare",
                        "search_disclosure_approval", case.approval_request_id, business_id)
        return TIAResearchDisclosurePreparationOutcome(
            search_request=search_request, task_id=task_id,
            approval_request_id=case.approval_request_id, evidence_ref=evidence.evidence_ref,
            approval_status=approval.status.value,
            expires_at=case_expiry if replay else case.expires_at,
            idempotent_replay=replay, prior_run_id=prior_run_id,
        )

    def _build_research_desk_retry_subset_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
        prior_run_id: str, query_ids: tuple[str, ...] | None, correlation_id: str,
        allow_existing_child: bool = False,
    ) -> tuple:
        """Derive an exact retry subset only from persisted, Business-scoped coverage.

        The execution path may request a verified child record for idempotent replay;
        this never authorizes another provider invocation.
        """
        self._authorize_business(context, "tia.discovery.run", business_id)
        repository = self.research_run_coverage_repository
        if repository is None:
            raise TIAResearchIntegrationError("Persisted Research Run Coverage is required for retry")
        if not isinstance(prior_run_id, str) or not prior_run_id.strip():
            raise ValueError("prior_run_id is required")
        with self.foundation.repository.transaction():
            prior = repository.get_for_business(prior_run_id, business_id=business_id)
            request = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
            recent_runs = repository.list_for_business(request_id, business_id=business_id, limit=200)
            list_attempt_events = getattr(repository, "list_attempt_events_for_business", None)
            if not callable(list_attempt_events):
                raise TIAResearchIntegrationError(
                    "Durable provider-attempt history is required before retry eligibility can be established"
                )
            attempt_events = list_attempt_events(
                prior_run_id, business_id=business_id, limit=200,
            )
            request_events = repository.list_attempt_events_for_request(
                request_id, business_id=business_id, limit=200,
            )
        if len(request_events) == 200:
            raise ValueError(
                "TradeRequest attempt history reached the bounded read limit; retry lineage cannot be proven"
            )
        if any(
            event.request_id != request_id or event.scope != prior.scope
            or event.scope.business_id != business_id
            for event in request_events
        ):
            raise TIAAuthorizationError("TradeRequest attempt history contains a different Business scope")
        child_attempt_events = tuple(
            event for event in request_events if event.prior_run_id == prior.run_id
        )
        if len(attempt_events) == 200:
            raise ValueError(
                "Prior run attempt history reached the bounded read limit; retry eligibility cannot be proven"
            )
        latest_attempts: dict[tuple[str, str], TIAResearchRunAttemptEvent] = {}
        for event in attempt_events:
            if (
                event.run_id != prior.run_id or event.request_id != request_id
                or event.scope != prior.scope or event.scope.business_id != business_id
            ):
                raise TIAAuthorizationError("Prior run attempt history contains a different request or Business scope")
            latest_attempts[(event.provider_id, event.service_id)] = event
        unresolved_attempts = tuple(
            event for event in latest_attempts.values()
            if event.event_type in {"STARTED", "UNKNOWN"}
        )
        if unresolved_attempts:
            raise ValueError(
                "Prior run contains unresolved STARTED or UNKNOWN provider attempts; "
                "retry is blocked until the provider outcome is reconciled"
            )
        recent_run_ids = {item.run_id for item in recent_runs}
        if len(recent_runs) == 200 and prior.run_id not in recent_run_ids:
            raise ValueError("Prior run is outside the bounded retry lineage window; child state cannot be verified")
        retry_children = tuple(item for item in recent_runs if item.prior_run_id == prior.run_id)
        if prior.request_id != request_id or request.request_id != prior.request_id:
            raise ValueError("Prior run does not belong to this TradeRequest")
        if prior.scope != request.scope or prior.scope.business_id != business_id:
            raise TIAAuthorizationError("Prior run Business scope does not match the current request")
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise ValueError("Research retry requires a request in IN_DISCOVERY status")
        if prior.request_version != request.version:
            raise ValueError("Prior run request version is stale")
        plan = self.plan_country_desk_search_as(
            context, request_id=request_id, business_id=business_id, correlation_id=correlation_id,
        )
        if plan.query_handoff is not None:
            full_request = build_group_search_request(plan.query_handoff.query_plan)
        elif plan.exploratory_plan is not None and plan.exploratory_plan.queries:
            full_request = build_group_exploratory_search_request(plan.exploratory_plan)
        else:
            raise TIAResearchIntegrationError("Current Research Desk plan has no search frontier")
        if (
            full_request.request_id != prior.request_id
            or full_request.request_version != prior.request_version
            or full_request.plan_digest != prior.plan_digest
            or search_request_payload_sha256(full_request) != prior.payload_digest
        ):
            raise ValueError("Current Research Desk plan/payload differs from the persisted prior run")
        eligible = (
            set(prior.retryable_query_ids)
            & set(prior.incomplete_query_ids)
        ) - set(prior.completed_query_ids)
        if query_ids is None:
            selected_ids = tuple(sorted(eligible))
        else:
            if not isinstance(query_ids, tuple) or not query_ids:
                raise ValueError("query_ids must be a non-empty exact tuple when supplied")
            if any(not isinstance(item, str) or not item.strip() for item in query_ids):
                raise ValueError("query_ids must contain exact non-empty query IDs")
            if len(query_ids) != len(set(query_ids)):
                raise ValueError("query_ids must not contain duplicates")
            selected = set(query_ids)
            if not selected <= eligible:
                raise ValueError(
                    "Retry query IDs must be a subset of definitively retryable incomplete IDs "
                    "in the persisted prior run"
                )
            selected_ids = tuple(sorted(selected))
        if not selected_ids:
            raise ValueError("Prior run has no definitively retryable incomplete query IDs")
        if set(selected_ids) & set(prior.completed_query_ids):
            raise ValueError("Previously completed query IDs can never be replayed")
        subset = _tia_exact_subset_search_request(full_request, selected_ids)
        expected_subset_digest = search_request_payload_sha256(subset)
        expected_subset_ids = tuple(query.query_id for query in subset.queries)
        not_started_attempt_runs: set[str] = set()
        if child_attempt_events:
            durable_child_run_ids = {item.run_id for item in retry_children}
            latest_child_attempts: dict[tuple[str, str, str], TIAResearchRunAttemptEvent] = {}
            child_event_sequences: dict[tuple[str, str, str], list[TIAResearchRunAttemptEvent]] = {}
            for event in child_attempt_events:
                if event.run_id in durable_child_run_ids:
                    continue
                key = (event.run_id, event.provider_id, event.service_id)
                child_event_sequences.setdefault(key, []).append(event)
                latest_child_attempts[key] = event
            child_states: dict[str, set[str]] = {}
            for (child_run_id, _provider, _service), events in child_event_sequences.items():
                sequence = [event.event_type for event in events]
                if sequence != ["STARTED", "NOT_STARTED"]:
                    raise ValueError(
                        "A durable retry attempt exists without coverage and is not definitively NOT_STARTED; "
                        "reconciliation is required"
                    )
                child_states.setdefault(child_run_id, set()).add(events[-1].event_type)
            if child_states and (
                not self.country_desk_search_fallback_provider_id
                or not self.country_desk_search_fallback_provider_version
                or self.country_desk_search_fallback_runtime is None
            ):
                raise TIAResearchIntegrationError(
                    "Fallback provider identity is required to retry a released NOT_STARTED attempt"
                )
            ordered_not_started_runs = tuple(dict.fromkeys(
                child_run_id for child_run_id, _provider, _service in child_event_sequences
            ))
            for attempt_number, child_run_id in enumerate(ordered_not_started_runs, start=1):
                expected_task_id = _tia_search_retry_task_id(
                    business_id=business_id, prior_run_id=prior.run_id,
                    search_request=subset, attempt_number=attempt_number,
                )
                expected_execution_key = _tia_search_execution_idempotency_key(expected_task_id)
                expected_child_run_id = "TRUN-" + idempotency_digest(
                    f"{business_id}:{request_id}:{expected_execution_key}"
                )
                events_for_run = tuple(
                    event for (run_id, _provider, _service), events in child_event_sequences.items()
                    if run_id == child_run_id for event in events
                )
                if (
                    child_run_id != expected_child_run_id
                    or any(event.idempotency_key_sha256 != idempotency_digest(expected_execution_key)
                           for event in events_for_run)
                ):
                    raise ValueError(
                        "NOT_STARTED retry history does not match its server-derived attempt identity"
                    )
            for event in latest_child_attempts.values():
                if (
                    event.plan_digest != subset.plan_digest
                    or event.payload_digest != expected_subset_digest
                    or event.planned_query_ids != expected_subset_ids
                    or event.provider_id != self.country_desk_search_fallback_provider_id
                    or event.provider_version != self.country_desk_search_fallback_provider_version
                    or event.service_id != self.country_desk_search_fallback_runtime.service_id
                ):
                    raise ValueError(
                        "Prior NOT_STARTED retry history does not match the exact subset/provider identity"
                    )
            not_started_attempt_runs = set(child_states)
        attempt_number = len(not_started_attempt_runs) + 1
        task_id = _tia_search_retry_task_id(
            business_id=business_id, prior_run_id=prior.run_id, search_request=subset,
            attempt_number=attempt_number,
        )
        if not allow_existing_child:
            if retry_children:
                raise ValueError(
                    "Prior run already has a retry child with durable coverage; use its exact persisted child run or reconcile it"
                )
            return plan, prior, subset, task_id
        if len(retry_children) > 1:
            raise ValueError("Prior run has multiple retry children; durable replay is ambiguous")
        if not retry_children:
            return plan, prior, subset, task_id, None

        child = retry_children[0]
        stable_key = _tia_search_execution_idempotency_key(task_id)
        expected_payload_digest = search_request_payload_sha256(subset)
        expected_key_digest = idempotency_digest(stable_key)
        if (
            child.request_id != request_id or child.scope != prior.scope
            or child.request_version != prior.request_version
            or child.plan_digest != full_request.plan_digest
            or child.payload_digest != search_request_payload_sha256(full_request)
            or child.idempotency_key_sha256 != expected_key_digest
            or child.prior_run_id != prior.run_id
        ):
            raise ValueError("Persisted retry child does not match the exact requested subset identity")
        child_attempts_reader = getattr(repository, "list_attempt_events_for_business", None)
        if not callable(child_attempts_reader):
            raise TIAResearchIntegrationError("Durable child attempt history is required for replay")
        child_events = child_attempts_reader(child.run_id, business_id=business_id, limit=200)
        if len(child_events) == 200 or not child_events:
            raise ValueError("Persisted retry child attempt history is incomplete; replay is blocked")
        expected_provider = self.country_desk_search_fallback_provider_id
        expected_version = self.country_desk_search_fallback_provider_version
        expected_service = self.country_desk_search_fallback_runtime.service_id
        latest_child_attempts: dict[tuple[str, str], TIAResearchRunAttemptEvent] = {}
        for event in child_events:
            if (
                event.run_id != child.run_id or event.request_id != request_id
                or event.scope != prior.scope or event.scope.business_id != business_id
                or event.request_version != prior.request_version
                or event.prior_run_id != prior.run_id
                or event.plan_digest != subset.plan_digest
                or event.payload_digest != expected_payload_digest
                or event.idempotency_key_sha256 != expected_key_digest
                or event.planned_query_ids != tuple(query.query_id for query in subset.queries)
                or event.provider_id != expected_provider
                or event.provider_version != expected_version
                or event.service_id != expected_service
            ):
                raise ValueError("Persisted retry child attempt does not match the exact subset/provider identity")
            latest_child_attempts[(event.provider_id, event.service_id)] = event
        if any(event.event_type != "FINALIZED" for event in latest_child_attempts.values()):
            raise ValueError("Persisted retry child has unresolved provider attempts; replay is blocked")
        if not any(
            attempt.provider_id == expected_provider
            and attempt.provider_version == expected_version
            and attempt.service_id == expected_service
            and set(query.query_id for query in subset.queries) <= set(attempt.attempted_query_ids)
            for attempt in child.provider_attempts
        ):
            raise ValueError("Persisted retry coverage does not prove the exact provider subset was attempted")
        return plan, prior, subset, task_id, child

    def prepare_research_desk_retry_disclosure_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
        prior_run_id: str, query_ids: tuple[str, ...] | None,
        idempotency_key: str, correlation_id: str,
    ) -> TIAResearchDisclosurePreparationOutcome:
        """Prepare a distinct disclosure bound to a persisted run and exact retry subset."""
        if self.country_desk_search_fallback_runtime is None:
            raise TIAResearchIntegrationError("Governed fallback search runtime is not configured")
        _plan, prior, subset, task_id = self._build_research_desk_retry_subset_as(
            context, request_id=request_id, business_id=business_id,
            prior_run_id=prior_run_id, query_ids=query_ids, correlation_id=correlation_id,
        )
        _validate_tia_request_idempotency_key(idempotency_key)
        return self._prepare_research_desk_search_disclosure_for_provider_as(
            context, request_id=request_id, business_id=business_id,
            idempotency_key=_tia_search_retry_disclosure_idempotency_key(task_id),
            correlation_id=correlation_id,
            provider_runtime=self.country_desk_search_fallback_runtime,
            provider_id=self.country_desk_search_fallback_provider_id,
            provider_version=self.country_desk_search_fallback_provider_version,
            search_request_override=subset, task_id_override=task_id,
            additional_source_lineage_refs=(f"tia-research-run://{prior.run_id}",),
            prior_run_id=prior.run_id,
        )

    async def run_research_desk_retry_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
        prior_run_id: str, query_ids: tuple[str, ...] | None,
        idempotency_key: str, correlation_id: str,
    ) -> TIAResearchDeskRunOutcome:
        """Execute only the server-eligible subset using a distinct governed invocation."""
        if self.country_desk_search_fallback_runtime is None:
            raise TIAResearchIntegrationError("Governed fallback search runtime is not configured")
        plan, prior, subset, task_id, existing_child = self._build_research_desk_retry_subset_as(
            context, request_id=request_id, business_id=business_id,
            prior_run_id=prior_run_id, query_ids=query_ids, correlation_id=correlation_id,
            allow_existing_child=True,
        )
        _validate_tia_request_idempotency_key(idempotency_key)
        if existing_child is not None:
            return TIAResearchDeskRunOutcome(
                plan=plan, execution=None, run_id=existing_child.run_id,
                coverage_persistence_status="REPLAYED_FROM_DURABLE_COVERAGE",
                prior_run_id=prior.run_id,
            )
        stable_execution_key = _tia_search_execution_idempotency_key(task_id)
        execution = await self._run_group_search_request_as(
            context, request_id=request_id, business_id=business_id,
            search_request=subset, idempotency_key=stable_execution_key,
            correlation_id=correlation_id, audit_resource_type="research_desk_subset_retry",
            task_id_override=task_id,
            provider_runtime=self.country_desk_search_fallback_runtime,
            provider_id=self.country_desk_search_fallback_provider_id,
            provider_version=self.country_desk_search_fallback_provider_version,
            prior_run_id=prior.run_id,
        )
        return self._persist_research_run_coverage_as(
            context, outcome=TIAResearchDeskRunOutcome(
                plan=plan, execution=execution, prior_run_id=prior.run_id,
                run_id=execution.run_id,
            ), business_id=business_id, idempotency_key=stable_execution_key,
            prior_run=prior, attempt_search_request=subset,
        )

    def prepare_research_desk_fallback_subset_disclosure_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
        query_ids: tuple[str, ...], idempotency_key: str, correlation_id: str,
    ) -> TIAResearchDisclosurePreparationOutcome:
        """Prepare an exact, fallback-only disclosure for explicitly selected query IDs."""
        if self.country_desk_search_fallback_runtime is None:
            raise TIAResearchIntegrationError("Governed fallback search runtime is not configured")
        plan = self.plan_country_desk_search_as(
            context, request_id=request_id, business_id=business_id, correlation_id=correlation_id,
        )
        if plan.query_handoff is not None:
            full_request = build_group_search_request(plan.query_handoff.query_plan)
        elif plan.exploratory_plan is not None and plan.exploratory_plan.queries:
            full_request = build_group_exploratory_search_request(plan.exploratory_plan)
        else:
            raise TIAResearchIntegrationError("Research Desk plan contains no outbound search frontier")
        subset = _tia_exact_subset_search_request(full_request, query_ids)
        return self._prepare_research_desk_search_disclosure_for_provider_as(
            context, request_id=request_id, business_id=business_id,
            idempotency_key=idempotency_key, correlation_id=correlation_id,
            provider_runtime=self.country_desk_search_fallback_runtime,
            provider_id=self.country_desk_search_fallback_provider_id,
            provider_version=self.country_desk_search_fallback_provider_version,
            search_request_override=subset,
        )

    def _append_research_run_attempt_event(
        self, *, run_id: str, request: TradeRequest, search_request: SearchRequest,
        idempotency_key: str, event_type: str, provider_id: str,
        provider_version: str, service_id: str, reason_code: str | None = None,
        prior_run_id: str | None = None, usage_reservation_id: str | None = None,
        transactional: bool = True,
    ) -> bool:
        """Append a payload-free lifecycle event; never block immediate discovery."""
        repository = self.research_run_coverage_repository
        if not callable(getattr(repository, "append_attempt_event", None)):
            return False
        try:
            now = self.clock()
            if not isinstance(now, datetime) or now.tzinfo is None:
                return False
            event = TIAResearchRunAttemptEvent(
                event_id="TRAE-" + uuid4().hex,
                run_id=run_id,
                scope=request.scope,
                request_id=request.request_id,
                request_version=request.version,
                plan_digest=search_request.plan_digest,
                payload_digest=search_request_payload_sha256(search_request),
                idempotency_key_sha256=idempotency_digest(idempotency_key),
                planned_query_ids=tuple(query.query_id for query in search_request.queries),
                event_type=event_type,
                provider_id=provider_id,
                provider_version=provider_version,
                service_id=service_id,
                occurred_at=now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                reason_code=reason_code, prior_run_id=prior_run_id,
                usage_reservation_id=usage_reservation_id,
            )
            if transactional:
                with self.foundation.repository.transaction():
                    repository.append_attempt_event(event)
            else:
                repository.append_attempt_event(event)
            return True
        except Exception:
            return False

    def _assert_research_run_attempt_not_replayed(
        self, *, run_id: str, request: TradeRequest, search_request: SearchRequest,
        idempotency_key: str,
        provider_bindings: tuple[tuple[str, str, str], ...],
        business_id: str,
    ) -> None:
        """Block exact-key replay when any durable provider attempt already exists."""
        repository = self.research_run_coverage_repository
        if not callable(getattr(repository, "append_attempt_event", None)):
            return
        reader = getattr(repository, "list_attempt_events_for_business", None)
        if not callable(reader):
            raise TIAResearchIntegrationError(
                "Durable Research Run attempt history cannot be read; provider replay is blocked"
            )
        try:
            events = reader(run_id, business_id=business_id, limit=200)
        except Exception as exc:
            raise TIAResearchIntegrationError(
                "Durable Research Run attempt history could not be reconciled; provider replay is blocked"
            ) from exc
        if len(events) >= 200:
            raise TIAResearchIntegrationError(
                "Research Run attempt history reached its bounded read limit; provider replay is blocked"
            )
        expected_query_ids = tuple(query.query_id for query in search_request.queries)
        expected_key_digest = idempotency_digest(idempotency_key)
        expected_payload_digest = search_request_payload_sha256(search_request)
        for event in events:
            if (
                event.run_id != run_id
                or event.scope != request.scope
                or event.request_id != request.request_id
                or event.request_version != request.version
                or event.plan_digest != search_request.plan_digest
                or event.payload_digest != expected_payload_digest
                or event.idempotency_key_sha256 != expected_key_digest
                or event.planned_query_ids != expected_query_ids
                or (event.provider_id, event.provider_version, event.service_id) not in provider_bindings
            ):
                raise TIAResearchIntegrationError(
                    "Existing Research Run attempt history does not match the exact replay identity"
                )
        if events:
            # STARTED, UNKNOWN and FINALIZED all mean the original governed
            # invocation may already have happened. NOT_STARTED is also kept
            # under the same run identity; a new attempt requires a new,
            # server-derived execution identity rather than blind reuse.
            raise TIAResearchAttemptAlreadyClaimed(run_id)


    def _persist_research_run_coverage_as(
        self, context: TrustedRequestContext, *, outcome: TIAResearchDeskRunOutcome,
        business_id: str, idempotency_key: str,
        prior_run: TIAResearchRunCoverage | None = None,
        attempt_search_request: SearchRequest | None = None,
    ) -> TIAResearchDeskRunOutcome:
        """Persist payload-free run metadata without making discovery depend on storage."""
        repository = self.research_run_coverage_repository
        if repository is None or outcome.execution is None:
            return replace(outcome, coverage_persistence_status=(
                "NOT_CONFIGURED" if repository is None else "NO_SEARCH_FRONTIER"
            ))
        if outcome.run_id is None:
            return replace(outcome, coverage_persistence_status="ATTEMPT_INTENT_UNAVAILABLE")
        try:
            if outcome.plan.query_handoff is not None:
                search_request = build_group_search_request(outcome.plan.query_handoff.query_plan)
            elif outcome.plan.exploratory_plan is not None and outcome.plan.exploratory_plan.queries:
                search_request = build_group_exploratory_search_request(outcome.plan.exploratory_plan)
            else:
                return replace(outcome, coverage_persistence_status="NO_SEARCH_FRONTIER")
            with self.foundation.repository.transaction():
                request = self._get_trade_request_for_business_exact(
                    outcome.plan.request_id, business_id=business_id,
                )
            if request.version != search_request.request_version:
                raise ValueError("Research Run Coverage request version changed after execution")
            finalized_attempt_request = attempt_search_request or search_request
            if (
                finalized_attempt_request.request_id != search_request.request_id
                or finalized_attempt_request.request_version != search_request.request_version
                or not set(query.query_id for query in finalized_attempt_request.queries).issubset(
                    {query.query_id for query in search_request.queries}
                )
            ):
                raise ValueError("Finalized provider attempt must be an exact subset of the persisted plan")
            raw_attempts = outcome.provider_executions or ((
                outcome.execution.search_result.provider_id,
                outcome.execution.search_result.provider_version,
                outcome.execution,
            ),)
            provider_attempts = []
            attempted, completed, incomplete, not_started = set(), set(), set(), set()
            for provider_id, provider_version, execution in raw_attempts:
                runtime = (
                    self.country_desk_search_fallback_runtime
                    if provider_id == self.country_desk_search_fallback_provider_id
                    else self.country_desk_search_runtime
                )
                coverage = execution.coverage
                receipt = execution.usage_receipt
                service_id = runtime.service_id if runtime is not None else None
                if execution.usage_status != UsageReservationStatus.SETTLED.value:
                    raise ValueError("Research Run Coverage requires settled provider usage")
                if not isinstance(execution.usage_reservation_id, str) or not execution.usage_reservation_id.strip():
                    raise ValueError("Research Run Coverage requires a durable usage reservation ID")
                if not isinstance(receipt, ProviderUsageReceipt):
                    raise ValueError("Research Run Coverage requires a verified provider usage receipt")
                if (
                    receipt.provider_id != provider_id
                    or service_id is None
                    or receipt.service_id != service_id
                ):
                    raise ValueError("Provider usage receipt does not match the finalized provider attempt")
                failure_query_ids = {failure.query_id for failure in execution.search_result.failures}
                retryable_query_ids = {
                    failure.query_id for failure in execution.search_result.failures
                    if failure.retryable and failure.category == "provider_rate_limited"
                }
                attempt_incomplete_query_ids = set(coverage.incomplete_query_ids) | failure_query_ids
                provider_attempts.append(TIAResearchProviderAttempt(
                    provider_id=provider_id,
                    provider_version=provider_version,
                    service_id=service_id,
                    usage_reservation_id=execution.usage_reservation_id,
                    attempted_query_ids=coverage.attempted_query_ids,
                    completed_query_ids=coverage.successful_query_ids,
                    incomplete_query_ids=tuple(sorted(attempt_incomplete_query_ids)),
                    not_started_query_ids=coverage.not_started_query_ids,
                    retryable_query_ids=tuple(sorted(retryable_query_ids)),
                ))
                attempted.update(coverage.attempted_query_ids)
                completed.update(coverage.successful_query_ids)
                incomplete.update(attempt_incomplete_query_ids)
                not_started.update(coverage.not_started_query_ids)
            new_attempted = set(attempted)
            new_completed = set(completed)
            new_incomplete = set(incomplete)
            new_not_started = set(not_started)
            new_retryable = set().union(*(set(item.retryable_query_ids) for item in provider_attempts)) if provider_attempts else set()
            if prior_run is not None:
                if prior_run.request_id != request.request_id or prior_run.request_version != request.version:
                    raise ValueError("Prior run does not match the current request version")
                if prior_run.plan_digest != search_request.plan_digest or prior_run.payload_digest != search_request_payload_sha256(search_request):
                    raise ValueError("Prior run plan/payload digest differs from the current plan")
                attempted.update(prior_run.attempted_query_ids)
                completed.update(prior_run.completed_query_ids)
                incomplete.update(prior_run.incomplete_query_ids)
                not_started.update(prior_run.not_started_query_ids)
                retryable = set(prior_run.retryable_query_ids) - new_attempted
                retryable.update(new_retryable)
                provider_attempts = list(prior_run.provider_attempts) + provider_attempts
            else:
                retryable = new_retryable
            completed = set(completed)
            incomplete.difference_update(completed)
            not_started.difference_update(attempted)
            retryable.difference_update(completed)
            incomplete.update(retryable)
            now = self.clock()
            if not isinstance(now, datetime) or now.tzinfo is None:
                raise ValueError("TIA application clock must return a timezone-aware datetime")
            record = TIAResearchRunCoverage(
                run_id=outcome.run_id,
                scope=request.scope,
                request_id=request.request_id,
                request_version=request.version,
                plan_digest=search_request.plan_digest,
                payload_digest=search_request_payload_sha256(search_request),
                idempotency_key_sha256=idempotency_digest(idempotency_key),
                planned_query_ids=tuple(query.query_id for query in search_request.queries),
                attempted_query_ids=tuple(sorted(attempted)),
                completed_query_ids=tuple(sorted(completed)),
                incomplete_query_ids=tuple(sorted(incomplete)),
                not_started_query_ids=tuple(sorted(not_started)),
                provider_attempts=tuple(provider_attempts),
                run_status="PARTIAL" if incomplete or not_started else "COMPLETED",
                created_at=now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                prior_run_id=prior_run.run_id if prior_run is not None else None,
                retryable_query_ids=tuple(sorted(retryable)),
            )
            with self.foundation.repository.transaction():
                persisted = repository.add(record)
                for provider_id, provider_version, execution in raw_attempts:
                    runtime = (
                        self.country_desk_search_fallback_runtime
                        if provider_id == self.country_desk_search_fallback_provider_id
                        else self.country_desk_search_runtime
                    )
                    if runtime is None or not self._append_research_run_attempt_event(
                        run_id=persisted.run_id, request=request, search_request=finalized_attempt_request,
                        idempotency_key=idempotency_key, event_type="FINALIZED",
                        provider_id=provider_id, provider_version=provider_version,
                        service_id=runtime.service_id, reason_code="provider_execution_finalized",
                        prior_run_id=prior_run.run_id if prior_run is not None else None,
                        usage_reservation_id=execution.usage_reservation_id,
                        transactional=False,
                    ):
                        raise RuntimeError("Research Run Coverage attempt finalization could not be persisted")
            return replace(
                outcome, run_id=persisted.run_id,
                coverage_persistence_status="PERSISTED",
            )
        except Exception:
            # Immediate discovery results remain useful if the operational ledger
            # is unavailable. The missing run ID makes subset retry ineligible.
            return replace(outcome, run_id=None, coverage_persistence_status="UNAVAILABLE")

    def list_research_run_attempt_events_as(
        self, context: TrustedRequestContext, *, request_id: str,
        business_id: str, limit: int = 200,
    ) -> tuple[TIAResearchRunAttemptEvent, ...]:
        """Read payload-free attempt lifecycle events in one exact Business request scope."""
        actor = self._authorize_business(context, "tia.request.read", business_id)
        repository = self.research_run_coverage_repository
        if repository is None:
            raise TIAResearchIntegrationError("Research Run Coverage repository is not configured")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
            business = self.foundation.repository.get_business(business_id)
            if business is None or request.scope.business_id != business_id:
                raise TIAAuthorizationError("Research Run Coverage Business scope is unavailable")
            events = repository.list_attempt_events_for_request(
                request_id, business_id=business_id, limit=limit,
            )
            if any(event.scope != request.scope or event.request_id != request_id for event in events):
                raise TIAAuthorizationError("Research Run attempt history contains a different request scope")
            self._audit(actor, "tia.request.read", "research_run_attempt_events", request_id, business_id)
        return events

    def list_research_run_coverage_as(
        self, context: TrustedRequestContext, *, request_id: str,
        business_id: str, limit: int = 50,
    ) -> tuple[TIAResearchRunCoverage, ...]:
        """Read recent payload-free Research Desk runs in one exact Business scope."""
        actor = self._authorize_business(context, "tia.request.read", business_id)
        repository = self.research_run_coverage_repository
        if repository is None:
            raise TIAResearchIntegrationError("Research Run Coverage repository is not configured")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
            business = self.foundation.repository.get_business(business_id)
            if business is None or request.scope.business_id != business_id:
                raise TIAAuthorizationError("Research Run Coverage Business scope is unavailable")
            items = repository.list_for_business(request_id, business_id=business_id, limit=limit)
            if any(
                item.scope != request.scope or item.request_id != request_id
                for item in items
            ):
                raise TIAAuthorizationError(
                    "Research Run Coverage contains a different request scope or request identity"
                )
            self._audit(actor, "tia.request.read", "research_run_coverage", request_id, business_id)
        return items

    async def run_research_desk_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str,
        idempotency_key: str, correlation_id: str,
    ) -> TIAResearchDeskRunOutcome:
        """Plan and, only when a selected frontier exists, run governed search."""
        _validate_tia_request_idempotency_key(idempotency_key)
        plan = self.plan_country_desk_search_as(
            context, request_id=request_id, business_id=business_id,
            correlation_id=correlation_id,
        )
        if plan.query_handoff is not None:
            if self.country_desk_search_fallback_runtime is not None:
                request = build_group_search_request(plan.query_handoff.query_plan)
                task_id = _tia_search_disclosure_task_id(
                    business_id=business_id, request_id=request.request_id,
                    request_version=request.request_version, plan_digest=request.plan_digest,
                    payload_sha256=search_request_payload_sha256(request),
                )
                stable_execution_key = _tia_search_execution_idempotency_key(task_id)
                outcome = await self._run_group_search_request_with_failover_as(
                    context, request_id=request_id, business_id=business_id,
                    search_request=request, plan=plan, idempotency_key=stable_execution_key,
                    correlation_id=correlation_id, audit_resource_type="country_desk_search",
                )
                return self._persist_research_run_coverage_as(
                    context, outcome=outcome, business_id=business_id, idempotency_key=stable_execution_key,
                )
            request = build_group_search_request(plan.query_handoff.query_plan)
            task_id = _tia_search_disclosure_task_id(
                business_id=business_id, request_id=request.request_id,
                request_version=request.request_version, plan_digest=request.plan_digest,
                payload_sha256=search_request_payload_sha256(request),
            )
            stable_execution_key = _tia_search_execution_idempotency_key(task_id)
            execution = await self.run_country_desk_search_as(
                context,
                request_id=request_id,
                business_id=business_id,
                handoff=plan.query_handoff,
                idempotency_key=stable_execution_key,
                correlation_id=correlation_id,
            )
            return self._persist_research_run_coverage_as(
                context, outcome=TIAResearchDeskRunOutcome(
                    plan=plan, execution=execution, run_id=execution.run_id,
                ),
                business_id=business_id, idempotency_key=stable_execution_key,
            )
        if plan.exploratory_plan is not None and plan.exploratory_plan.queries:
            exploratory_request = build_group_exploratory_search_request(plan.exploratory_plan)
            task_id = _tia_search_disclosure_task_id(
                business_id=business_id, request_id=exploratory_request.request_id,
                request_version=exploratory_request.request_version,
                plan_digest=exploratory_request.plan_digest,
                payload_sha256=search_request_payload_sha256(exploratory_request),
            )
            stable_execution_key = _tia_search_execution_idempotency_key(task_id)
            if self.country_desk_search_fallback_runtime is not None:
                outcome = await self._run_group_search_request_with_failover_as(
                    context, request_id=request_id, business_id=business_id,
                    search_request=exploratory_request, plan=plan,
                    idempotency_key=stable_execution_key, correlation_id=correlation_id,
                    audit_resource_type="exploratory_country_desk_search",
                )
                return self._persist_research_run_coverage_as(
                    context, outcome=outcome, business_id=business_id, idempotency_key=stable_execution_key,
                )
            execution = await self._run_group_search_request_as(
                context,
                request_id=request_id,
                business_id=business_id,
                search_request=exploratory_request,
                idempotency_key=stable_execution_key,
                correlation_id=correlation_id,
                audit_resource_type="exploratory_country_desk_search",
            )
            return self._persist_research_run_coverage_as(
                context, outcome=TIAResearchDeskRunOutcome(plan=plan, execution=execution),
                business_id=business_id, idempotency_key=stable_execution_key,
            )
        return TIAResearchDeskRunOutcome(plan=plan, execution=None, coverage_persistence_status="NO_SEARCH_FRONTIER")

    async def _run_group_search_request_with_failover_as(
        self, context: TrustedRequestContext, *, request_id: str, business_id: str,
        search_request: SearchRequest, plan: TIAResearchDeskPlan,
        idempotency_key: str, correlation_id: str, audit_resource_type: str,
    ) -> TIAResearchDeskRunOutcome:
        """Execute reversible provider order through two independent governed runtimes."""
        if self.country_desk_search_runtime is None or self.country_desk_search_fallback_runtime is None:
            raise TIAResearchIntegrationError("Both governed search runtimes are required for failover")
        key = _validate_tia_request_idempotency_key(idempotency_key)
        if not isinstance(search_request, SearchRequest):
            raise TypeError("search_request must be a Group SearchRequest")
        if (
            not isinstance(correlation_id, str)
            or not 1 <= len(correlation_id) <= 256
            or any(not 0x21 <= ord(character) <= 0x7E for character in correlation_id)
        ):
            raise ValueError("correlation_id must contain 1–256 visible ASCII characters")
        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(request_id, business_id=business_id)
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise ValueError("Research Desk search requires a request in IN_DISCOVERY status")
        if search_request.request_id != request.request_id or search_request.request_version != request.version:
            raise ValueError("Group SearchRequest does not bind the exact current TradeRequest version")
        task_id = _tia_search_disclosure_task_id(
            business_id=business_id, request_id=request.request_id, request_version=request.version,
            plan_digest=search_request.plan_digest,
            payload_sha256=search_request_payload_sha256(search_request),
        )

        run_id = "TRUN-" + idempotency_digest(
            f"{business_id}:{request.request_id}:{key}"
        )
        self._assert_research_run_attempt_not_replayed(
            run_id=run_id, request=request, search_request=search_request,
            idempotency_key=key,
            provider_bindings=(
                (self.country_desk_search_provider_id, self.country_desk_search_provider_version,
                 self.country_desk_search_runtime.service_id),
                (self.country_desk_search_fallback_provider_id,
                 self.country_desk_search_fallback_provider_version,
                 self.country_desk_search_fallback_runtime.service_id),
            ),
            business_id=business_id,
        )
        attempt_intent_available = True

        async def invoke(runtime, provider_id, provider_version, key_suffix):
            nonlocal attempt_intent_available
            intent_written = self._append_research_run_attempt_event(
                run_id=run_id, request=request, search_request=search_request,
                idempotency_key=key, event_type="STARTED",
                provider_id=provider_id, provider_version=provider_version,
                service_id=runtime.service_id,
            )
            attempt_intent_available = attempt_intent_available and intent_written
            try:
                return await runtime.execute(
                    search_request, provider_id=provider_id, provider_version=provider_version,
                    business_id=business_id, actor_id=actor, task_id=task_id,
                    correlation_id=correlation_id, idempotency_key=key_suffix,
                )
            except Exception:
                if intent_written:
                    self._append_research_run_attempt_event(
                        run_id=run_id, request=request, search_request=search_request,
                        idempotency_key=key, event_type="UNKNOWN",
                        provider_id=provider_id, provider_version=provider_version,
                        service_id=runtime.service_id, reason_code="provider_execution_raised",
                    )
                raise

        router = GovernedSearchFailoverRouter(
            primary_provider_id=self.country_desk_search_provider_id,
            fallback_provider_id=self.country_desk_search_fallback_provider_id,
            primary_call=lambda supplied, key_suffix: invoke(
                self.country_desk_search_runtime, self.country_desk_search_provider_id,
                self.country_desk_search_provider_version, key_suffix,
            ),
            fallback_call=lambda supplied, key_suffix: invoke(
                self.country_desk_search_fallback_runtime, self.country_desk_search_fallback_provider_id,
                self.country_desk_search_fallback_provider_version, key_suffix,
            ),
        )
        routed = await router.execute(search_request, idempotency_key=key)
        provider_executions = []
        for attempt in routed.attempts:
            provider_id = attempt.provider_id
            if provider_id == self.country_desk_search_provider_id:
                provider_version = self.country_desk_search_provider_version
            else:
                provider_version = self.country_desk_search_fallback_provider_version
            receipt = attempt.execution
            response = receipt.result.response
            composed = _compose_country_desk_execution(
                search_request, response, provider_id=provider_id, provider_version=provider_version,
                usage_receipt=receipt.usage_receipt,
                usage_reservation_id=receipt.reservation.reservation_id,
                usage_status=getattr(receipt.settlement.status, "value", str(receipt.settlement.status)),
            )
            composed = replace(
                composed, run_id=run_id if attempt_intent_available else None,
            )
            provider_executions.append((provider_id, provider_version, composed))
        primary_execution = next(
            (item[2] for item in provider_executions if item[0] == self.country_desk_search_provider_id),
            provider_executions[0][2] if provider_executions else None,
        )
        with self.foundation.repository.transaction():
            self._audit(actor, "tia.discovery.run", audit_resource_type, request_id, business_id)
        return TIAResearchDeskRunOutcome(
            plan=plan, execution=primary_execution,
            provider_executions=tuple(provider_executions),
            run_id=run_id if attempt_intent_available else None,
            fallback_used=routed.fallback_used, fallback_reason=(
                routed.attempts[-1].fallback_reason if routed.fallback_used and routed.attempts else None
            ),
            failover_summary=routed,
        )

    async def _run_group_search_request_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str,
        search_request: SearchRequest,
        idempotency_key: str, correlation_id: str,
        audit_resource_type: str,
        task_id_override: str | None = None,
        provider_runtime: GovernedResearchSearchRuntime | None = None,
        provider_id: str | None = None,
        provider_version: str | None = None,
        prior_run_id: str | None = None,
    ) -> CountryDeskSearchExecution:
        """Execute an exact Group SearchRequest through its deployment-selected governed provider."""
        runtime = provider_runtime or self.country_desk_search_runtime
        selected_provider_id = provider_id or self.country_desk_search_provider_id
        selected_provider_version = provider_version or self.country_desk_search_provider_version
        if runtime is None or not selected_provider_id or not selected_provider_version:
            raise TIAResearchIntegrationError(
                "Governed Country Desk search runtime and provider identity are not configured"
            )
        if not isinstance(search_request, SearchRequest):
            raise TypeError("search_request must be a Group SearchRequest")
        key = _validate_tia_request_idempotency_key(idempotency_key)
        if (
            not isinstance(correlation_id, str)
            or not 1 <= len(correlation_id) <= 256
            or any(not 0x21 <= ord(character) <= 0x7E for character in correlation_id)
        ):
            raise ValueError("correlation_id must contain 1–256 visible ASCII characters")
        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise ValueError("Research Desk search requires a request in IN_DISCOVERY status")
        if (
            search_request.request_id != request.request_id
            or search_request.request_version != request.version
        ):
            raise ValueError("Group SearchRequest does not bind the exact current TradeRequest version")
        payload_digest = search_request_payload_sha256(search_request)
        _attempt_id, expected_reservation_id = search_provider_attempt_identity(
            business_id=business_id, provider_id=selected_provider_id,
            provider_version=selected_provider_version, idempotency_key=key,
        )
        task_id = task_id_override or _tia_search_disclosure_task_id(
            business_id=business_id, request_id=request.request_id, request_version=request.version,
            plan_digest=search_request.plan_digest, payload_sha256=payload_digest,
        )
        run_id = "TRUN-" + idempotency_digest(
            f"{business_id}:{request.request_id}:{key}"
        )
        self._assert_research_run_attempt_not_replayed(
            run_id=run_id, request=request, search_request=search_request,
            idempotency_key=key,
            provider_bindings=((selected_provider_id, selected_provider_version, runtime.service_id),),
            business_id=business_id,
        )
        intent_written = self._append_research_run_attempt_event(
            run_id=run_id, request=request, search_request=search_request,
            idempotency_key=key, event_type="STARTED",
            provider_id=selected_provider_id, provider_version=selected_provider_version,
            service_id=runtime.service_id, prior_run_id=prior_run_id,
            usage_reservation_id=expected_reservation_id,
        )
        if prior_run_id is not None and not intent_written:
            repository = self.research_run_coverage_repository
            read_attempts = getattr(repository, "list_attempt_events_for_business", None)
            if not callable(read_attempts):
                raise TIAResearchIntegrationError(
                    "retry STARTED claim could not be persisted or reconciled; provider invocation is blocked"
                )
            try:
                existing_events = read_attempts(run_id, business_id=business_id, limit=200)
            except Exception as exc:
                raise TIAResearchIntegrationError(
                    "retry STARTED claim could not be reconciled; provider invocation is blocked"
                ) from exc
            exact_claim_exists = any(
                event.event_type == "STARTED"
                and event.run_id == run_id
                and event.scope == request.scope
                and event.request_id == request_id
                and event.request_version == request.version
                and event.plan_digest == search_request.plan_digest
                and event.payload_digest == payload_digest
                and event.idempotency_key_sha256 == idempotency_digest(key)
                and event.planned_query_ids == tuple(query.query_id for query in search_request.queries)
                and event.provider_id == selected_provider_id
                and event.provider_version == selected_provider_version
                and event.service_id == runtime.service_id
                and event.prior_run_id == prior_run_id
                for event in existing_events
            )
            if exact_claim_exists:
                raise TIAResearchAttemptAlreadyClaimed(run_id)
            raise TIAResearchIntegrationError(
                "retry attempt STARTED intent could not be durably persisted; provider invocation is blocked"
            )
        try:
            result = await execute_group_search_request_governed(
                search_request,
                runtime=runtime,
                provider_id=selected_provider_id,
                provider_version=selected_provider_version,
                business_id=business_id,
                actor_id=actor,
                task_id=task_id,
                correlation_id=correlation_id,
                idempotency_key=key,
            )
        except (ProviderInvocationNotStarted, ResearchSearchInvocationError, SearchProviderTemporarilyUnavailable) as exc:
            reservation_id = getattr(exc, "reservation_id", None)
            definitively_not_started = (
                isinstance(exc, (ProviderInvocationNotStarted, SearchProviderTemporarilyUnavailable))
                or (isinstance(exc, ResearchSearchInvocationError) and reservation_id is None)
            )
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key,
                    event_type="NOT_STARTED" if definitively_not_started else "UNKNOWN",
                    provider_id=selected_provider_id, provider_version=selected_provider_version,
                    service_id=runtime.service_id,
                    reason_code=(
                        "provider_invocation_not_started"
                        if definitively_not_started else "provider_result_rejected_after_invocation"
                    ),
                    prior_run_id=prior_run_id,
                    usage_reservation_id=reservation_id or expected_reservation_id,
                )
            raise
        except Exception as exc:
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key, event_type="UNKNOWN",
                    provider_id=selected_provider_id, provider_version=selected_provider_version,
                    service_id=runtime.service_id, reason_code="provider_execution_raised",
                    prior_run_id=prior_run_id,
                    usage_reservation_id=getattr(exc, "reservation_id", None) or expected_reservation_id,
                )
            raise
        if result.usage_reservation_id != expected_reservation_id:
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key, event_type="UNKNOWN",
                    provider_id=selected_provider_id, provider_version=selected_provider_version,
                    service_id=runtime.service_id, reason_code="provider_reservation_identity_mismatch",
                    prior_run_id=prior_run_id,
                    usage_reservation_id=expected_reservation_id,
                )
            raise TIAResearchIntegrationError(
                "Group provider usage reservation identity does not match the TIA attempt intent"
            )
        result = replace(result, run_id=run_id if intent_written else None)
        try:
            with self.foundation.repository.transaction():
                self._audit(
                    actor, "tia.discovery.run", audit_resource_type,
                    request_id, business_id,
                )
        except Exception:
            # The Group runtime has already returned a verified execution. A
            # later TIA audit failure must remain unresolved, never be
            # interpreted as a provider invocation that did not start.
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key, event_type="UNKNOWN",
                    provider_id=selected_provider_id, provider_version=selected_provider_version,
                    service_id=runtime.service_id,
                    reason_code="tia_application_audit_append_failed_after_provider_result",
                    prior_run_id=prior_run_id,
                    usage_reservation_id=result.usage_reservation_id,
                )
            raise
        return result

    async def run_country_desk_search_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str,
        handoff: CountryIntelligenceQueryHandoff,
        idempotency_key: str, correlation_id: str,
    ) -> CountryDeskSearchExecution:
        """Run an authorized Country Desk search without holding a DB transaction over the provider call.

        The provider identity is deployment composition, never caller-selected.
        Group runtime policy and usage audit are authoritative for the external
        provider operation; TIA records its own completed business action after
        the governed invocation returns.
        """
        if self.country_desk_search_runtime is None:
            raise TIAResearchIntegrationError(
                "Governed Country Desk search runtime is not configured"
            )
        if not isinstance(handoff, CountryIntelligenceQueryHandoff):
            raise TypeError("handoff must be a CountryIntelligenceQueryHandoff")
        key = _validate_tia_request_idempotency_key(idempotency_key)
        if (
            not isinstance(correlation_id, str)
            or not 1 <= len(correlation_id) <= 256
            or any(not 0x21 <= ord(character) <= 0x7E for character in correlation_id)
        ):
            raise ValueError("correlation_id must contain 1–256 visible ASCII characters")

        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        # Read and validate the request in a short UoW. Never hold the TIA /
        # Foundation database transaction open while calling an external provider.
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
        if request.status != TradeRequestStatus.IN_DISCOVERY:
            raise ValueError("Country Desk search requires a request in IN_DISCOVERY status")
        if (
            handoff.query_plan.request_id != request.request_id
            or handoff.query_plan.request_version != request.version
        ):
            raise ValueError("Country Desk handoff does not bind the exact current trade request version")

        search_request = build_group_search_request(handoff.query_plan)
        payload_digest = search_request_payload_sha256(search_request)
        task_id = _tia_search_disclosure_task_id(
            business_id=business_id, request_id=request.request_id, request_version=request.version,
            plan_digest=search_request.plan_digest, payload_sha256=payload_digest,
        )
        _attempt_id, expected_reservation_id = search_provider_attempt_identity(
            business_id=business_id, provider_id=self.country_desk_search_provider_id,
            provider_version=self.country_desk_search_provider_version, idempotency_key=key,
        )
        run_id = "TRUN-" + idempotency_digest(
            f"{business_id}:{request.request_id}:{key}"
        )
        self._assert_research_run_attempt_not_replayed(
            run_id=run_id, request=request, search_request=search_request,
            idempotency_key=key,
            provider_bindings=((self.country_desk_search_provider_id,
                                self.country_desk_search_provider_version,
                                self.country_desk_search_runtime.service_id),),
            business_id=business_id,
        )
        intent_written = self._append_research_run_attempt_event(
            run_id=run_id, request=request, search_request=search_request,
            idempotency_key=key, event_type="STARTED",
            provider_id=self.country_desk_search_provider_id,
            provider_version=self.country_desk_search_provider_version,
            service_id=self.country_desk_search_runtime.service_id,
            usage_reservation_id=expected_reservation_id,
        )
        try:
            result = await execute_country_desk_search_governed(
                handoff,
                runtime=self.country_desk_search_runtime,
                provider_id=self.country_desk_search_provider_id,
                provider_version=self.country_desk_search_provider_version,
                business_id=business_id,
                actor_id=actor,
                task_id=task_id,
                correlation_id=correlation_id,
                idempotency_key=key,
            )
        except (ProviderInvocationNotStarted, ResearchSearchInvocationError, SearchProviderTemporarilyUnavailable) as exc:
            reservation_id = getattr(exc, "reservation_id", None)
            definitively_not_started = (
                isinstance(exc, (ProviderInvocationNotStarted, SearchProviderTemporarilyUnavailable))
                or (isinstance(exc, ResearchSearchInvocationError) and reservation_id is None)
            )
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key,
                    event_type="NOT_STARTED" if definitively_not_started else "UNKNOWN",
                    provider_id=self.country_desk_search_provider_id,
                    provider_version=self.country_desk_search_provider_version,
                    service_id=self.country_desk_search_runtime.service_id,
                    reason_code=(
                        "provider_invocation_not_started"
                        if definitively_not_started else "provider_result_rejected_after_invocation"
                    ),
                    usage_reservation_id=reservation_id or expected_reservation_id,
                )
            raise
        except Exception:
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key, event_type="UNKNOWN",
                    provider_id=self.country_desk_search_provider_id,
                    provider_version=self.country_desk_search_provider_version,
                    service_id=self.country_desk_search_runtime.service_id,
                    reason_code="provider_execution_raised",
                    usage_reservation_id=expected_reservation_id,
                )
            raise
        if result.usage_reservation_id != expected_reservation_id:
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key, event_type="UNKNOWN",
                    provider_id=self.country_desk_search_provider_id,
                    provider_version=self.country_desk_search_provider_version,
                    service_id=self.country_desk_search_runtime.service_id,
                    reason_code="provider_reservation_identity_mismatch",
                    usage_reservation_id=expected_reservation_id,
                )
            raise TIAResearchIntegrationError(
                "Country Desk provider usage reservation identity does not match the TIA attempt intent"
            )
        result = replace(result, run_id=run_id if intent_written else None)
        try:
            with self.foundation.repository.transaction():
                self._audit(
                    actor, "tia.discovery.run", "country_desk_search",
                    request_id, business_id,
                )
        except Exception:
            if intent_written:
                self._append_research_run_attempt_event(
                    run_id=run_id, request=request, search_request=search_request,
                    idempotency_key=key, event_type="UNKNOWN",
                    provider_id=self.country_desk_search_provider_id,
                    provider_version=self.country_desk_search_provider_version,
                    service_id=self.country_desk_search_runtime.service_id,
                    reason_code="tia_application_audit_append_failed_after_provider_result",
                    usage_reservation_id=result.usage_reservation_id,
                )
            raise
        return result

    def decide_discovery_candidate_as(
        self, context: TrustedRequestContext, *,
        request_id: str, candidate_id: str, business_id: str,
        decision: str,
    ):
        if decision not in {"accept", "reject"}:
            raise ValueError("decision must be accept or reject")
        if self.discovery is None:
            raise RuntimeError("Discovery repository is not configured")
        actor = self._authorize_business(context, "tia.discovery.run", business_id)
        with self.foundation.repository.transaction():
            candidate = self.discovery.repository.get_for_request(
                candidate_id, request_id=request_id, business_id=business_id,
            )
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            if candidate.scope != request.scope:
                raise ValueError("Discovery candidate scope does not match its trade request")
            counterparty_id = "CP-" + candidate_id.removeprefix("DCR-")
            if candidate.status == DiscoveryCandidateStatus.ACCEPTED:
                if decision == "reject":
                    raise ValueError("An accepted discovery candidate cannot be rejected")
                counterparty = self.counterparties.get(
                    counterparty_id, business_id=business_id,
                )
                self._assert_authoritative_business_scope(counterparty.scope)
                if counterparty.scope != candidate.scope:
                    raise TIAResearchIntegrationError(
                        "Accepted discovery Counterparty must match the exact candidate and TradeRequest scope"
                    )
                return candidate, counterparty
            if candidate.status == DiscoveryCandidateStatus.REJECTED:
                if decision == "accept":
                    raise ValueError("A rejected discovery candidate cannot be accepted")
                return candidate, None
            if candidate.status != DiscoveryCandidateStatus.DISCOVERED:
                raise ValueError("Only discovered candidates can be decided")

        # Complete both standalone Foundation authorization evaluations before
        # opening the caller-owned write UoW.
        if decision == "accept":
            self._authorize(context, "tia.counterparty.create", candidate.scope)

        with self.foundation.repository.transaction():
            if decision == "reject":
                updated = self.discovery.repository.set_status(
                    candidate,
                    expected_status=DiscoveryCandidateStatus.DISCOVERED,
                    target_status=DiscoveryCandidateStatus.REJECTED,
                )
                self._audit(
                    actor, "tia.discovery.run", "discovery_candidate",
                    candidate_id, business_id,
                )
                return updated, None
            counterparty = CounterpartyProfile(
                counterparty_id=counterparty_id,
                scope=candidate.scope,
                legal_name=candidate.legal_name,
                country=candidate.country,
                roles=candidate.roles,
                source_refs=(candidate.source_url,),
                website_url=candidate.website_url,
            )
            self.counterparties.create(counterparty)
            updated = self.discovery.repository.set_status(
                candidate,
                expected_status=DiscoveryCandidateStatus.DISCOVERED,
                target_status=DiscoveryCandidateStatus.ACCEPTED,
            )
            self._audit(
                actor, "tia.counterparty.create", "counterparty",
                counterparty_id, business_id,
            )
            self._audit(
                actor, "tia.discovery.run", "discovery_candidate",
                candidate_id, business_id,
            )
        return updated, counterparty

    def inspect_counterparty_website_as(
        self, context: TrustedRequestContext, *,
        counterparty_id: str, business_id: str,
        grant_id: str, source_id: str, source_version: int,
        adapter: WebsiteInspectionAdapter | None = None,
    ) -> tuple[EvidenceItem, ...]:
        actor = self._authorize_business(context, "tia.website.inspect", business_id)
        if (
            not isinstance(grant_id, str) or not grant_id.strip()
            or not isinstance(source_id, str) or not source_id.strip()
            or isinstance(source_version, bool) or not isinstance(source_version, int)
            or source_version < 1
        ):
            raise ValueError("Exact D03 retrieval grant and source identity are required")
        with self.foundation.repository.transaction():
            item = self.counterparties.get(counterparty_id, business_id=business_id)
            self._assert_authoritative_business_scope(item.scope)

            def authorize_exact_d03_grant(counterparty, trusted_context):
                if self.research_read_port is None:
                    raise TIAResearchIntegrationError("D03 Research read port is not configured")
                source_reader = getattr(self.research_read_port, "read_approved_source", None)
                if not callable(source_reader):
                    raise TIAResearchIntegrationError("D03 exact approved-source policy read is not supported")
                source_page = source_reader(
                    trusted_context,
                    scope=counterparty.scope,
                    source_id=source_id,
                    expected_source_version=source_version,
                    purpose=TIA_WEBSITE_INSPECTION_PURPOSE,
                    correlation_id=f"tia-website-source-policy:{uuid4().hex}",
                )
                if (
                    getattr(getattr(source_page, "outcome", None), "value", None) != "complete"
                    or len(getattr(source_page, "items", ())) != 1
                ):
                    raise TIAResearchIntegrationError(
                        "Exact D03 approved-source policy metadata is incomplete or unavailable"
                    )
                metadata = source_page.items[0]
                reader = getattr(self.research_read_port, "read_source_retrieval_grant", None)
                if not callable(reader):
                    raise TIAResearchIntegrationError("D03 retrieval grant read is not supported")
                grant = reader(
                    trusted_context,
                    grant_id=grant_id,
                    source_id=source_id,
                    source_version=source_version,
                    scope=counterparty.scope,
                    purpose=TIA_WEBSITE_INSPECTION_PURPOSE,
                    correlation_id=f"tia-website-grant:{uuid4().hex}",
                )
                if grant is None:
                    raise TIAResearchIntegrationError("Exact D03 retrieval grant was not found")
                return build_authorized_http_retrieval(
                    metadata,
                    grant,
                    source_id=source_id,
                    source_version=source_version,
                    scope=counterparty.scope,
                    purpose=TIA_WEBSITE_INSPECTION_PURPOSE,
                    request_url=counterparty.website_url,
                    now=datetime.now(timezone.utc).isoformat(),
                )

            records = self.website_inspection.inspect(
                item, adapter, authorization_context=context,
                retrieval_authorizer=authorize_exact_d03_grant,
            )
            for record in records:
                self._audit(actor, "tia.evidence.add.website_inspection", "evidence", record.evidence_id, business_id)
            self._audit(actor, "tia.website.inspect", "counterparty", counterparty_id, business_id)
        return records

    def record_verification_as(
        self, context: TrustedRequestContext, *,
        counterparty_id: str, business_id: str, criterion_key: str,
        outcome: VerificationOutcome, evidence_ids: tuple[str, ...],
        rationale: str, reviewed_at: str,
    ) -> VerificationCheck:
        actor = self._authorize_business(context, "tia.verification.record", business_id)
        with self.foundation.repository.transaction():
            item = self.counterparties.get(counterparty_id, business_id=business_id)
            self._assert_authoritative_business_scope(item.scope)
            check = self.verification.record(
                business_id=business_id,
                group_id=item.scope.group_id,
                counterparty_id=counterparty_id,
                criterion_key=criterion_key,
                outcome=outcome,
                evidence_ids=evidence_ids,
                rationale=rationale,
                reviewed_by=actor,
                reviewed_at=reviewed_at,
                scope=item.scope,
            )
            self._audit(actor, "tia.verification.record", "verification_check", check.check_id, business_id)
        return check

    def list_verification_checks_as(
        self, context: TrustedRequestContext, *,
        counterparty_id: str, business_id: str, limit: int = 200,
    ) -> tuple[VerificationCheck, ...]:
        actor = self._authorize_business(context, "tia.counterparty.read", business_id)
        with self.foundation.repository.transaction():
            counterparty = self.counterparties.get(counterparty_id, business_id=business_id)
            self._assert_authoritative_business_scope(counterparty.scope)
            records = self.verification.verification_repository.list_for_counterparty(
                counterparty_id, business_id=business_id, limit=limit,
            )
            scoped_records = tuple(item for item in records if item.scope == counterparty.scope)
            self._audit(actor, "tia.verification.list", "verification_check_collection", counterparty_id, business_id)
        return scoped_records

    def create_rfq_as(
        self, context: TrustedRequestContext, rfq: RFQDraft,
    ) -> RFQDraft:
        if self.rfqs is None:
            raise RuntimeError("RFQ repository is not configured")
        actor = self._authorize(context, "tia.rfq.create", rfq.scope)
        stored = replace(rfq, created_by=actor)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                rfq.request_id, business_id=rfq.scope.business_id,
            )
            if request.scope != rfq.scope:
                raise ValueError("RFQ and trade request must have identical scope")
            counterparty = self.counterparties.get(
                rfq.counterparty_id, business_id=rfq.scope.business_id,
            )
            self._assert_authoritative_business_scope(counterparty.scope)
            if counterparty.scope != request.scope:
                raise TIAAuthorizationError("RFQ counterparty must match the exact TradeRequest scope")
            self.rfqs.create(stored)
            self._audit(actor, "tia.rfq.create", "rfq_draft", stored.rfq_id, stored.scope.business_id)
        return stored

    def get_rfq_as(
        self, context: TrustedRequestContext, *, rfq_id: str, business_id: str,
    ) -> RFQDraft:
        if self.rfqs is None:
            raise RuntimeError("RFQ repository is not configured")
        actor = self._authorize_business(context, "tia.rfq.read", business_id)
        with self.foundation.repository.transaction():
            item = self.rfqs.get_for_business(rfq_id, business_id=business_id)
            self._assert_authoritative_business_scope(item.scope)
            request = self._get_trade_request_for_business_exact(
                item.request_id, business_id=business_id,
            )
            if item.scope != request.scope:
                raise TIAResearchIntegrationError("RFQ does not match the exact authoritative TradeRequest scope")
            self._audit(actor, "tia.rfq.read", "rfq_draft", rfq_id, business_id)
        return item

    def submit_rfq_for_approval_as(
        self, context: TrustedRequestContext, *, rfq_id: str, business_id: str,
        occurred_at: str,
    ) -> RFQDraft:
        if self.rfqs is None:
            raise RuntimeError("RFQ repository is not configured")
        actor = self._authorize_business(context, "tia.rfq.submit", business_id)
        # RFQ state, Foundation approval request creation/submission, and the
        # TIA action audit share one caller-owned connection and one UoW. The
        # nested Foundation workflow transactions become savepoints under this
        # outer transaction; a failure cannot leave a submitted approval with
        # an unchanged RFQ (or the reverse).
        with self.foundation.repository.transaction():
            item = self.rfqs.get_for_business(rfq_id, business_id=business_id)
            self._assert_authoritative_business_scope(item.scope)
            request = self._get_trade_request_for_business_exact(
                item.request_id, business_id=business_id,
            )
            if request.scope != item.scope:
                raise TIAResearchIntegrationError("RFQ does not match the exact authoritative TradeRequest scope")
            if item.status.value == "ready_for_approval" and item.approval_request_id:
                return item
            approval_id = f"APR-RFQ-{item.rfq_id}"
            existing = self.foundation.repository.get_approval_request(approval_id)
            if existing is None:
                self.foundation.create_approval_request_as(
                    context,
                    request_id=approval_id,
                    action="tia.rfq.dispatch",
                    business_id=business_id,
                )
                self.foundation.submit_approval_request_as(context, approval_id)
            else:
                if (
                    existing.action != "tia.rfq.dispatch"
                    or existing.scope_key != f"business:{business_id}"
                    or existing.requester_id != actor
                    or existing.preparer_id != actor
                ):
                    raise RFQValidationError("Existing approval reference does not match this RFQ and actor")
                if existing.status == ApprovalRequestStatus.DRAFT:
                    self.foundation.submit_approval_request_as(context, approval_id)
                elif existing.status in {
                    ApprovalRequestStatus.REJECTED,
                    ApprovalRequestStatus.WITHDRAWN,
                }:
                    raise RFQValidationError("The linked Foundation approval request is no longer active")
            updated = RFQDraftLifecycle.transition(
                item,
                target="ready_for_approval",
                actor_id=actor,
                occurred_at=occurred_at,
                approval_request_id=approval_id,
            )
            self.rfqs.save(updated, expected_version=item.version)
            self._audit(actor, "tia.rfq.submit_for_approval", "rfq_draft", rfq_id, business_id)
        return updated

    def receive_offer_as(
        self, context: TrustedRequestContext, offer: Offer,
    ) -> Offer:
        if self.offer_intake is None:
            raise RuntimeError("Offer intake service is not configured")
        actor = self._authorize(context, "tia.offer.receive", offer.scope)
        received = replace(offer, created_by=actor)
        with self.foundation.repository.transaction():
            result = self.offer_intake.receive(received)
            self._audit(actor, "tia.offer.receive", "supplier_offer", result.offer_id, result.scope.business_id)
        return result

    def list_offers_as(
        self, context: TrustedRequestContext, *, request_id: str,
        business_id: str, limit: int = 200,
    ) -> tuple[Offer, ...]:
        if self.offers is None:
            raise RuntimeError("Offer repository is not configured")
        actor = self._authorize_business(context, "tia.offer.read", business_id)
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            result = self.offers.list_for_request(
                request_id, business_id=business_id, limit=limit,
            )
            scoped_result = tuple(
                item for item in result
                if item.scope == request.scope and item.request_id == request_id
            )
            self._audit(actor, "tia.offer.read", "trade_request", request_id, business_id)
        return scoped_result


    def record_offer_fact_evidence_link_as(
        self, context: TrustedRequestContext, link: OfferFactEvidenceLink,
    ) -> OfferFactEvidenceLink:
        """Persist one exact Offer-field mapping after Business-scoped evidence read-back.

        Mapping review records the acting Owner/analyst; it is not an independent
        source-claim confirmation or evidence-byte integrity attestation.
        """
        if self.offer_fact_evidence_links is None or self.offers is None:
            raise RuntimeError("Offer fact/evidence mapping persistence is not configured")
        if not isinstance(link, OfferFactEvidenceLink):
            raise TypeError("link must be an OfferFactEvidenceLink")
        actor = self._authorize(context, "tia.analysis.run", link.scope)
        self._require_shared_uow(
            self.offers, self.evidence, self.offer_fact_evidence_links,
        )
        with self.foundation.repository.transaction():
            offer = self.offers.get_for_business(
                link.offer_id, business_id=link.scope.business_id,
            )
            evidence = self.evidence.get_evidence(
                link.evidence_id, business_id=link.scope.business_id,
            )
            persisted = replace(
                link,
                linked_by=actor,
                mapping_reviewed_by=(
                    actor if link.state is not FieldMappingState.UNASSESSED else None
                ),
                mapping_reviewed_at=(
                    link.mapping_reviewed_at
                    if link.state is not FieldMappingState.UNASSESSED else None
                ),
            )
            validate_offer_fact_evidence_link(persisted, offer, evidence)
            result = self.offer_fact_evidence_links.add(persisted)
            self._audit(
                actor, "tia.offer.evidence.map", "offer_fact_evidence_link",
                result.link_id, result.scope.business_id,
            )
        return result

    def list_offer_evidence_mappings_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str, offer_id: str,
    ) -> tuple[Offer, tuple[OfferFactEvidenceLink, ...], tuple[AnalysisInputEvidenceLink, ...]]:
        """Read exact current Offer mapping history under the offer-read permission."""
        if (
            self.offers is None
            or self.offer_fact_evidence_links is None
            or self.analysis_input_evidence_links is None
        ):
            raise RuntimeError("Offer evidence mapping repositories are not configured")
        actor = self._authorize_business(context, "tia.offer.read", business_id)
        self._require_shared_uow(
            self.offers, self.evidence,
            self.offer_fact_evidence_links, self.analysis_input_evidence_links,
        )
        with self.foundation.repository.transaction():
            offer = self.offers.get_for_business(offer_id, business_id=business_id)
            self._assert_authoritative_business_scope(offer.scope)
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            if offer.request_id != request.request_id or offer.scope != request.scope:
                raise OfferNotFound(offer_id)
            fact_links = self.offer_fact_evidence_links.list_for_offer(
                offer_id, business_id=business_id, offer_version=offer.version,
            )
            input_links = self.analysis_input_evidence_links.list_for_offer(
                offer_id, business_id=business_id, offer_version=offer.version,
            )
            if any(
                item.scope != offer.scope
                for item in fact_links + input_links
            ):
                raise TIAResearchIntegrationError(
                    "Offer evidence mappings must match the exact authoritative Offer scope"
                )
            self._audit(
                actor, "tia.offer.evidence_mappings.read",
                "supplier_offer", offer_id, business_id,
            )
        return offer, fact_links, input_links

    def validate_offer_evidence_coverage_as(
        self, context: TrustedRequestContext, *,
        offer_id: str, business_id: str,
    ) -> tuple[OfferFactEvidenceLink, ...]:
        """Read exact current Offer/evidence records and require reviewed fact coverage."""
        if self.offer_fact_evidence_links is None or self.offers is None:
            raise RuntimeError("Offer fact/evidence mapping persistence is not configured")
        actor = self._authorize_business(context, "tia.analysis.run", business_id)
        self._require_shared_uow(
            self.offers, self.evidence, self.offer_fact_evidence_links,
        )
        with self.foundation.repository.transaction():
            offer = self.offers.get_for_business(offer_id, business_id=business_id)
            self._assert_authoritative_business_scope(offer.scope)
            links = self.offer_fact_evidence_links.list_for_offer(
                offer_id, business_id=business_id, offer_version=offer.version,
            )
            evidence_items = tuple(
                self.evidence.get_evidence(evidence_id, business_id=business_id)
                for evidence_id in sorted({item.evidence_id for item in links})
            )
            validate_offer_evidence_coverage(offer, links, evidence_items)
            self._audit(
                actor, "tia.offer.evidence.coverage.read", "supplier_offer",
                offer_id, business_id,
            )
        return links

    def record_analysis_input_evidence_link_as(
        self, context: TrustedRequestContext, link: AnalysisInputEvidenceLink,
    ) -> AnalysisInputEvidenceLink:
        """Persist one reviewed source mapping for a non-Offer calculation input."""
        if self.analysis_input_evidence_links is None or self.offers is None:
            raise RuntimeError("Analysis input evidence mapping persistence is not configured")
        if not isinstance(link, AnalysisInputEvidenceLink):
            raise TypeError("link must be an AnalysisInputEvidenceLink")
        offer_fact_keys = {
            "offer_price_per_tonne", "offer_currency", "offer_quoted_at", "offer_valid_until",
        }
        if link.input_key in offer_fact_keys:
            raise ValueError("Offer scalar facts must use OfferFactEvidenceLink mappings")
        actor = self._authorize(context, "tia.analysis.run", link.scope)
        self._require_shared_uow(
            self.offers, self.evidence, self.analysis_input_evidence_links,
        )
        with self.foundation.repository.transaction():
            offer = self.offers.get_for_business(
                link.offer_id, business_id=link.scope.business_id,
            )
            evidence = self.evidence.get_evidence(
                link.evidence_id, business_id=link.scope.business_id,
            )
            persisted = replace(
                link,
                linked_by=actor,
                mapping_reviewed_by=(
                    actor if link.state is not FieldMappingState.UNASSESSED else None
                ),
                mapping_reviewed_at=(
                    link.mapping_reviewed_at
                    if link.state is not FieldMappingState.UNASSESSED else None
                ),
            )
            validate_analysis_input_evidence_link(persisted, offer, evidence)
            result = self.analysis_input_evidence_links.add(persisted)
            self._audit(
                actor, "tia.analysis.input.evidence.map",
                "analysis_input_evidence_link", result.link_id,
                result.scope.business_id,
            )
        return result

    def _bind_source_stated_analysis_mapping_refs(
        self,
        scenarios: tuple[LandedCostScenario, ...],
        input_provenance: tuple,
    ) -> tuple[AnalysisInputProvenance, ...]:
        """Resolve caller provenance to exact reviewed, persisted mapping identities."""
        if not isinstance(input_provenance, tuple) or any(
            not isinstance(item, AnalysisInputProvenance) for item in input_provenance
        ):
            raise TypeError("input_provenance must be a tuple of AnalysisInputProvenance values")
        scenario_by_offer = {item.offer.offer_id: item for item in scenarios}
        bound = []
        offer_fact_keys = {
            "offer_price_per_tonne": OfferFactKey.PRICE,
            "offer_currency": OfferFactKey.CURRENCY,
            "offer_quoted_at": OfferFactKey.QUOTED_AT,
            "offer_valid_until": OfferFactKey.VALID_UNTIL,
        }
        for provenance in input_provenance:
            if provenance.value_state is not AnalysisInputValueState.SOURCE_STATED:
                bound.append(replace(
                    provenance, source_mapping_refs=(), d03_receipt_binding_refs=(),
                ))
                continue
            if (
                self.offers is None
                or self.offer_fact_evidence_links is None
                or self.analysis_input_evidence_links is None
            ):
                raise RuntimeError("SOURCE_STATED inputs require persisted evidence mapping repositories")
            scenario = scenario_by_offer.get(provenance.offer_id)
            if scenario is None or scenario.offer.scope != provenance.scope:
                raise ValueError("SOURCE_STATED provenance must reference an exact analyzed Offer")
            offer = self.offers.get_for_business(
                provenance.offer_id, business_id=provenance.scope.business_id,
            )
            if offer != scenario.offer:
                raise ValueError("SOURCE_STATED provenance Offer must match the stored Offer version")
            offer_fact_links = self.offer_fact_evidence_links.list_for_offer(
                offer.offer_id, business_id=offer.scope.business_id,
                offer_version=offer.version,
            )
            input_links = self.analysis_input_evidence_links.list_for_offer(
                offer.offer_id, business_id=offer.scope.business_id,
                offer_version=offer.version,
            )
            mapping_refs = []
            for evidence_id in provenance.source_evidence_ids:
                evidence_item = self.evidence.get_evidence(
                    evidence_id, business_id=offer.scope.business_id,
                )
                if evidence_item.scope != offer.scope:
                    raise ValueError("SOURCE_STATED evidence must match the exact Offer Business scope")
                expected_fact = offer_fact_keys.get(provenance.input_key)
                if expected_fact is not None:
                    matches = tuple(
                        item for item in offer_fact_links
                        if item.offer_id == offer.offer_id
                        and item.offer_version == offer.version
                        and item.scope == offer.scope
                        and item.fact_key is expected_fact
                        and item.fact_subkey is None
                        and item.evidence_id == evidence_id
                        and item.fact_value_snapshot == provenance.value_text
                        and item.state is FieldMappingState.MAPPING_REVIEWED
                    )
                    if len(matches) != 1:
                        raise ValueError(
                            f"SOURCE_STATED Offer input {provenance.input_key} requires one exact reviewed mapping per evidence ID"
                        )
                    validate_offer_fact_evidence_link(matches[0], offer, evidence_item)
                else:
                    matches = tuple(
                        item for item in input_links
                        if item.offer_id == offer.offer_id
                        and item.offer_version == offer.version
                        and item.scope == offer.scope
                        and item.input_key == provenance.input_key
                        and item.input_kind is provenance.input_kind
                        and item.input_value_snapshot == provenance.value_text
                        and item.unit == provenance.unit
                        and item.currency == provenance.currency
                        and item.base_currency == provenance.base_currency
                        and item.evidence_id == evidence_id
                        and item.state is FieldMappingState.MAPPING_REVIEWED
                    )
                    if len(matches) != 1:
                        raise ValueError(
                            f"SOURCE_STATED input {provenance.input_key} requires one exact reviewed mapping per evidence ID"
                        )
                    validate_analysis_input_evidence_link(matches[0], offer, evidence_item)
                mapping_refs.append(matches[0].link_id)
            # D03 binding references are never trusted from the caller. A later
            # authenticated D03 read-back step may add server-resolved identities.
            bound.append(replace(
                provenance,
                source_mapping_refs=tuple(mapping_refs),
                d03_receipt_binding_refs=(),
            ))
        return tuple(bound)

    def _prepare_d03_receipt_bindings(
        self,
        context: TrustedRequestContext,
        scenarios: tuple[LandedCostScenario, ...],
        provenance: tuple[AnalysisInputProvenance, ...],
    ):
        """Resolve D03 receipts only through the injected trusted read service."""
        source_stated = tuple(
            item for item in provenance
            if item.value_state is AnalysisInputValueState.SOURCE_STATED
        )
        if not source_stated:
            return (), provenance, ()
        scenario_by_offer = {item.offer.offer_id: item for item in scenarios}
        if self.d03_receipt_binding_reader is None:
            if self.research_project_links is not None:
                for item in source_stated:
                    scenario = scenario_by_offer.get(item.offer_id)
                    if scenario is None:
                        continue
                    request = self._get_trade_request_for_business_exact(
                        scenario.offer.request_id,
                        business_id=item.scope.business_id,
                    )
                    if self.research_project_links.list_for_request(
                        request_id=request.request_id,
                        scope=request.scope,
                    ):
                        raise TIAResearchIntegrationError(
                            "A D03-linked request cannot analyze SOURCE_STATED evidence without the trusted D03 byte-read adapter"
                        )
            return (), provenance, ()
        evidence_ids_by_request = {}
        requests_by_id = {}
        for item in source_stated:
            scenario = scenario_by_offer.get(item.offer_id)
            if scenario is None or scenario.offer.scope != item.scope:
                raise ValueError("D03 receipt preparation requires an exact analyzed Offer")
            request = self._get_trade_request_for_business_exact(
                scenario.offer.request_id,
                business_id=item.scope.business_id,
            )
            if request.scope != item.scope:
                raise ValueError("D03 receipt preparation request must match the exact Offer Business scope")
            requests_by_id[request.request_id] = request
            evidence_ids_by_request.setdefault(request.request_id, set()).update(
                item.source_evidence_ids,
            )

        binding_pairs = []
        binding_by_request_evidence = {}
        for request_id, evidence_ids in sorted(evidence_ids_by_request.items()):
            request = requests_by_id[request_id]
            evidence_items = tuple(
                self.evidence.get_evidence(evidence_id, business_id=request.scope.business_id)
                for evidence_id in sorted(evidence_ids)
            )
            if any(item.scope != request.scope for item in evidence_items):
                raise ValueError("D03 receipt preparation evidence must match the exact request Business scope")
            bindings = self.d03_receipt_binding_reader.prepare(
                context,
                request=request,
                tia_evidence=evidence_items,
                correlation_id=f"tia-analysis:{uuid4().hex}",
            )
            for binding in bindings:
                key = (request_id, binding.tia_evidence_id)
                if key in binding_by_request_evidence:
                    raise TIAResearchIntegrationError(
                        "D03 returned more than one binding for the exact request and TIA evidence identity"
                    )
                binding_by_request_evidence[key] = binding
                binding_pairs.append((request_id, binding))

        if binding_pairs and self.d03_receipt_bindings is None:
            raise RuntimeError("Trusted D03 receipt bindings require the append-only PostgreSQL repository")

        bound = []
        for item in provenance:
            if item.value_state is not AnalysisInputValueState.SOURCE_STATED:
                bound.append(item)
                continue
            scenario = scenario_by_offer[item.offer_id]
            refs = tuple(
                binding_by_request_evidence[(scenario.offer.request_id, evidence_id)].binding_id
                for evidence_id in item.source_evidence_ids
                if (scenario.offer.request_id, evidence_id) in binding_by_request_evidence
            )
            bound.append(replace(item, d03_receipt_binding_refs=refs))
        return (
            tuple(binding_pairs),
            tuple(bound),
            tuple(
                requests_by_id[request_id]
                for request_id in sorted({request_id for request_id, _ in binding_pairs})
            ),
        )

    def _persist_d03_receipt_bindings(self, binding_pairs) -> None:
        if not binding_pairs:
            return
        if self.d03_receipt_bindings is None:
            raise RuntimeError("D03 receipt binding repository is not configured")
        for _, binding in binding_pairs:
            try:
                self.d03_receipt_bindings.add(binding)
            except TIAEvidenceD03ReceiptBindingAlreadyExists:
                existing = tuple(
                    item for item in self.d03_receipt_bindings.list_for_tia_evidence(
                        binding.tia_evidence_id,
                        business_id=binding.scope.business_id,
                    )
                    if item.binding_id == binding.binding_id
                )
                if existing != (binding,):
                    raise TIAResearchIntegrationError(
                        "Existing D03 receipt binding identity conflicts with the exact read-back snapshot"
                    )

    def _assert_d03_binding_request_snapshots(self, request_snapshots, binding_pairs) -> None:
        if not binding_pairs:
            return
        if self.research_project_links is None:
            raise TIAResearchIntegrationError("Exact TIA-to-D03 project-link repository is required")
        bindings_by_request = {}
        for request_id, binding in binding_pairs:
            bindings_by_request.setdefault(request_id, []).append(binding)
        for snapshot in request_snapshots:
            current = self._get_trade_request_for_business_exact(
                snapshot.request_id, business_id=snapshot.scope.business_id,
            )
            if current.version != snapshot.version or current.scope != snapshot.scope:
                raise TIAResearchIntegrationError(
                    "TIA request version or Business scope changed during D03 receipt acquisition"
                )
            link = self.research_project_links.get_for_request(
                request_id=snapshot.request_id,
                request_version=snapshot.version,
                scope=snapshot.scope,
            )
            if link is None:
                raise TIAResearchIntegrationError(
                    "Exact immutable TIA-to-D03 project link changed during receipt acquisition"
                )
            for binding in bindings_by_request.get(snapshot.request_id, ()):
                if (
                    binding.d03_project_id != link.project_id
                    or binding.d03_project_version != link.project_version
                    or binding.tia_request_id != snapshot.request_id
                    or binding.tia_request_version != snapshot.version
                    or binding.tia_project_link_id != link.link_id
                    or binding.scope != link.scope
                ):
                    raise TIAResearchIntegrationError(
                        "D03 receipt binding does not match the exact immutable TIA project link"
                    )

    def _validate_source_stated_analysis_inputs(
        self, record: CommercialAnalysisRecord,
    ) -> None:
        source_stated = tuple(
            item for item in record.input_provenance
            if item.value_state is AnalysisInputValueState.SOURCE_STATED
        )
        if not source_stated:
            return
        if (
            self.offers is None
            or self.offer_fact_evidence_links is None
            or self.analysis_input_evidence_links is None
        ):
            raise RuntimeError(
                "SOURCE_STATED commercial inputs require Offer and analysis-input evidence mapping repositories"
            )
        self._require_shared_uow(
            self.commercial_analysis.offers,
            self.commercial_analysis.analyses,
            self.evidence,
            self.offer_fact_evidence_links,
            self.analysis_input_evidence_links,
        )
        offers_by_id = {}
        for item in source_stated:
            if item.offer_id not in offers_by_id:
                offers_by_id[item.offer_id] = self.offers.get_for_business(
                    item.offer_id, business_id=record.scope.business_id,
                )
        evidence_ids = sorted({
            evidence_id for item in source_stated
            for evidence_id in item.source_evidence_ids
        })
        evidence_items = tuple(
            self.evidence.get_evidence(
                evidence_id, business_id=record.scope.business_id,
            )
            for evidence_id in evidence_ids
        )
        offer_fact_links = tuple(
            link
            for offer in offers_by_id.values()
            for link in self.offer_fact_evidence_links.list_for_offer(
                offer.offer_id, business_id=record.scope.business_id,
                offer_version=offer.version,
            )
        )
        input_links = tuple(
            link
            for offer in offers_by_id.values()
            for link in self.analysis_input_evidence_links.list_for_offer(
                offer.offer_id, business_id=record.scope.business_id,
                offer_version=offer.version,
            )
        )
        requested_binding_refs = {
            binding_ref
            for item in source_stated
            for binding_ref in item.d03_receipt_binding_refs
        }
        d03_binding_records = ()
        if requested_binding_refs:
            if self.d03_receipt_bindings is None or self.research_project_links is None:
                raise RuntimeError(
                    "D03 receipt provenance requires the exact binding and TIA project-link repositories"
                )
            self._require_shared_uow(
                self.d03_receipt_bindings,
                self.research_project_links,
                self.trade_requests,
            )
            collected = []
            for evidence_id in evidence_ids:
                collected.extend(
                    item for item in self.d03_receipt_bindings.list_for_tia_evidence(
                        evidence_id,
                        business_id=record.scope.business_id,
                    )
                    if item.binding_id in requested_binding_refs
                )
            d03_binding_records = tuple(sorted(
                collected,
                key=lambda item: (item.tia_evidence_id, item.binding_id),
            ))
            if (
                len({item.binding_id for item in d03_binding_records}) != len(d03_binding_records)
                or {item.binding_id for item in d03_binding_records} != requested_binding_refs
            ):
                raise TIAResearchIntegrationError(
                    "D03 receipt binding references do not resolve to the exact persisted Business-scoped records"
                )

        validate_analysis_input_evidence_bindings(
            record, tuple(offers_by_id.values()), offer_fact_links,
            input_links, evidence_items,
            d03_receipt_bindings=d03_binding_records,
        )
        if requested_binding_refs:
            bindings_by_id = {item.binding_id: item for item in d03_binding_records}
            for provenance in source_stated:
                if not provenance.d03_receipt_binding_refs:
                    continue
                offer = offers_by_id[provenance.offer_id]
                request = self._get_trade_request_for_business_exact(
                    offer.request_id, business_id=record.scope.business_id,
                )
                if request.scope != provenance.scope:
                    raise TIAResearchIntegrationError(
                        "D03 receipt provenance request does not match the exact offer scope"
                    )
                link = self.research_project_links.get_for_request(
                    request_id=request.request_id,
                    request_version=request.version,
                    scope=request.scope,
                )
                if link is None:
                    raise TIAResearchIntegrationError(
                        "D03 receipt provenance has no current exact TIA project link"
                    )
                for binding_ref in provenance.d03_receipt_binding_refs:
                    binding = bindings_by_id[binding_ref]
                    if (
                        binding.d03_project_id != link.project_id
                        or binding.d03_project_version != link.project_version
                        or binding.tia_request_id != request.request_id
                        or binding.tia_request_version != request.version
                        or binding.tia_project_link_id != link.link_id
                    ):
                        raise TIAResearchIntegrationError(
                            "D03 receipt provenance is not bound to the exact current TIA project version"
                        )

    def analyze_offers_as(
        self, context: TrustedRequestContext, *,
        scenarios: tuple[LandedCostScenario, ...], analyzed_at: str,
        input_provenance: tuple = (),
    ) -> CommercialAnalysisRecord:
        if self.commercial_analysis is None:
            raise RuntimeError("Commercial analysis service is not configured")
        if not scenarios:
            raise ValueError("At least one offer scenario is required")
        scope = scenarios[0].offer.scope
        if any(item.offer.scope != scope for item in scenarios):
            raise ValueError("All analyzed offers must share the exact Business scope")
        if not isinstance(input_provenance, tuple):
            raise TypeError("input_provenance must be a tuple of AnalysisInputProvenance values")
        actor = self._authorize(context, "tia.analysis.run", scope)
        source_stated_requested = any(
            getattr(item, "value_state", None) is AnalysisInputValueState.SOURCE_STATED
            for item in input_provenance
        )
        if source_stated_requested and (
            self.offer_fact_evidence_links is None
            or self.analysis_input_evidence_links is None
        ):
            raise RuntimeError(
                "SOURCE_STATED commercial inputs require exact persisted evidence mapping repositories"
            )
        shared_repositories = [
            self.commercial_analysis.offers,
            self.commercial_analysis.analyses,
            self.evidence,
        ]
        if self.offer_fact_evidence_links is not None:
            shared_repositories.append(self.offer_fact_evidence_links)
        if self.analysis_input_evidence_links is not None:
            shared_repositories.append(self.analysis_input_evidence_links)
        if self.d03_receipt_bindings is not None:
            shared_repositories.append(self.d03_receipt_bindings)
        if self.d03_receipt_binding_reader is not None and self.research_project_links is not None:
            shared_repositories.append(self.research_project_links)
        self._require_shared_uow(*shared_repositories)
        with self.foundation.repository.transaction():
            bound_input_provenance = self._bind_source_stated_analysis_mapping_refs(
                scenarios, input_provenance,
            )
            binding_pairs, bound_input_provenance, request_snapshots = self._prepare_d03_receipt_bindings(
                context, scenarios, bound_input_provenance,
            )
            self._assert_d03_binding_request_snapshots(request_snapshots, binding_pairs)
            self._persist_d03_receipt_bindings(binding_pairs)
            record = self.commercial_analysis.analyze(
                scenarios, analyst_id=actor, analyzed_at=analyzed_at,
                input_provenance=bound_input_provenance,
            )
            self._validate_source_stated_analysis_inputs(record)
            self._audit(actor, "tia.analysis.run", "commercial_analysis", record.analysis_id, scope.business_id)
        return record

    def analyze_offers_and_assess_as(
        self, context: TrustedRequestContext, *,
        scenarios: tuple[LandedCostScenario, ...],
        analyzed_at: str,
        operational_inputs: tuple[OperationalInput, ...],
        assessed_at: str,
        input_provenance: tuple = (),
    ) -> CommercialOperationalAssessmentOutcome:
        """Run versioned landed-cost and per-tonne profitability calculators, then bind
        their exact persisted result to operational readiness in one Foundation/TIA transaction.

        This is deliberately limited to the existing deterministic calculator.
        It does not synthesize missing costs, rates, units, or regulatory outputs.
        """
        if self.commercial_analysis is None or self.operational_assessment is None:
            raise RuntimeError("Commercial analysis and operational assessment services are required")
        if not scenarios:
            raise ValueError("At least one offer scenario is required")
        if any(item.offer.scope != scenarios[0].offer.scope
               or item.offer.request_id != scenarios[0].offer.request_id
               for item in scenarios):
            raise ValueError("All analyzed offers must share one exact request and Business scope")
        if any(not isinstance(item, OperationalInput) for item in operational_inputs):
            raise TypeError("operational_inputs must contain OperationalInput records")
        if len({item.key for item in operational_inputs}) != len(operational_inputs):
            raise ValueError("Operational input keys must be unique")
        request_id = scenarios[0].offer.request_id
        scope = scenarios[0].offer.scope
        # Complete standalone Foundation authorization before opening the
        # shared business transaction. The request read itself then participates
        # in the same UoW as the commercial and operational writes.
        if not isinstance(input_provenance, tuple):
            raise TypeError("input_provenance must be a tuple of AnalysisInputProvenance values")
        actor = self._authorize(context, "tia.analysis.run", scope)
        source_stated_requested = any(
            getattr(item, "value_state", None) is AnalysisInputValueState.SOURCE_STATED
            for item in input_provenance
        )
        if source_stated_requested and (
            self.offer_fact_evidence_links is None
            or self.analysis_input_evidence_links is None
        ):
            raise RuntimeError(
                "SOURCE_STATED commercial inputs require exact persisted evidence mapping repositories"
            )
        shared_repositories = [
            self.trade_requests,
            self.commercial_analysis.offers,
            self.commercial_analysis.analyses,
            self.operational_assessment.assessments,
        ]
        if self.offer_fact_evidence_links is not None:
            shared_repositories.append(self.offer_fact_evidence_links)
        if self.analysis_input_evidence_links is not None:
            shared_repositories.extend((self.analysis_input_evidence_links, self.evidence))
        if self.d03_receipt_bindings is not None:
            shared_repositories.append(self.d03_receipt_bindings)
        if self.d03_receipt_binding_reader is not None and self.research_project_links is not None:
            shared_repositories.append(self.research_project_links)
        self._require_shared_uow(*shared_repositories)
        by_key = {item.key: item for item in operational_inputs}
        existing_reference = by_key.get("landed_cost_analysis_ref")
        with self.foundation.repository.transaction():
            request = self._get_trade_request_for_business_exact(
                request_id, business_id=scope.business_id,
            )
            if request.scope != scope:
                raise ValueError("Commercial scenarios must match the exact stored request scope")
            if OperationalModule.LANDED_COST not in request.selected_operational_modules:
                raise ValueError("Atomic commercial calculation requires LANDED_COST to be selected on the request")
            bound_input_provenance = self._bind_source_stated_analysis_mapping_refs(
                scenarios, input_provenance,
            )
            binding_pairs, bound_input_provenance, request_snapshots = self._prepare_d03_receipt_bindings(
                context, scenarios, bound_input_provenance,
            )
            self._assert_d03_binding_request_snapshots(request_snapshots, binding_pairs)
            self._persist_d03_receipt_bindings(binding_pairs)
            analysis = self.commercial_analysis.analyze(
                scenarios, analyst_id=actor, analyzed_at=analyzed_at,
                input_provenance=bound_input_provenance,
            )
            self._validate_source_stated_analysis_inputs(analysis)
            if existing_reference is not None and existing_reference.value != analysis.analysis_id:
                raise ValueError("Supplied landed_cost_analysis_ref conflicts with the new persisted analysis")
            bound_inputs = tuple(
                item for item in operational_inputs
                if item.key != "landed_cost_analysis_ref"
            ) + (
                OperationalInput(
                    "landed_cost_analysis_ref", analysis.analysis_id,
                    source_reference=f"tia-commercial-analysis:{analysis.analysis_id}",
                    observed_at=analyzed_at,
                ),
            )
            assessment = self.operational_assessment.assess(
                request_id=request_id, business_id=scope.business_id,
                inputs=bound_inputs, assessed_at=assessed_at,
            )
            self._audit(
                actor, "tia.analysis.run", "commercial_analysis",
                analysis.analysis_id, scope.business_id,
            )
            self._audit(
                actor,
                "tia.operational_analysis.reuse" if assessment.reused else "tia.operational_analysis.run",
                "operational_assessment", assessment.record.assessment_id,
                scope.business_id,
            )
        return CommercialOperationalAssessmentOutcome(analysis, assessment)

    def read_analysis_as(
        self, context: TrustedRequestContext, *,
        analysis_id: str, business_id: str,
    ) -> CommercialAnalysisRecord:
        """Read one immutable analysis under a distinct Business-scoped permission."""
        if self.commercial_analysis is None:
            raise RuntimeError("Commercial analysis service is not configured")
        if not isinstance(analysis_id, str) or not analysis_id.strip():
            raise ValueError("analysis_id is required")
        actor = self._authorize_business(context, "tia.analysis.read", business_id)
        repository = self.commercial_analysis.analyses
        self._require_shared_uow(repository)
        with self.foundation.repository.transaction():
            record = repository.get_for_business(
                analysis_id, business_id=business_id,
            )
            self._assert_authoritative_business_scope(record.scope)
            request = self._get_trade_request_for_business_exact(
                record.request_id, business_id=business_id,
            )
            if record.scope != request.scope:
                raise TIAResearchIntegrationError("Commercial analysis does not match the exact authoritative TradeRequest scope")
            self._audit(
                actor, "tia.analysis.read", "commercial_analysis",
                record.analysis_id, business_id,
            )
        return record

    def record_offer_risk_review_as(
        self, context: TrustedRequestContext, *,
        offer_id: str, business_id: str,
        disposition: RiskDisposition, rationale: str,
        flags: tuple[RiskFlag, ...], reviewed_at: str,
    ) -> RiskReview:
        if self.risk_reviews is None:
            raise RuntimeError("Offer risk review service is not configured")
        actor = self._authorize_business(context, "tia.risk.review", business_id)
        with self.foundation.repository.transaction():
            offer = self.risk_reviews.offers.get_for_business(
                offer_id, business_id=business_id,
            )
            self._assert_authoritative_business_scope(offer.scope)
            request = self._get_trade_request_for_business_exact(
                offer.request_id, business_id=business_id,
            )
            if offer.scope != request.scope:
                raise TIAResearchIntegrationError("Risk-reviewed Offer does not match the exact authoritative TradeRequest scope")
            review = self.risk_reviews.record(
                offer_id=offer_id,
                business_id=business_id,
                reviewer_id=actor,
                reviewed_at=reviewed_at,
                disposition=disposition,
                rationale=rationale,
                flags=flags,
            )
            self._audit(actor, "tia.risk.review", "offer_risk_review", review.review_id, business_id)
        return review

    def run_operational_assessment_as(
        self, context: TrustedRequestContext, *, request_id: str,
        business_id: str, inputs: tuple[OperationalInput, ...], assessed_at: str,
    ) -> OperationalAssessmentRun:
        if self.operational_assessment is None:
            raise RuntimeError("Operational assessment service is not configured")
        actor = self._authorize_business(context, "tia.analysis.run", business_id)
        with self.foundation.repository.transaction():
            self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            result = self.operational_assessment.assess(
                request_id=request_id, business_id=business_id,
                inputs=inputs, assessed_at=assessed_at,
            )
            self._audit(
                actor,
                "tia.operational_analysis.reuse" if result.reused else "tia.operational_analysis.run",
                "operational_assessment", result.record.assessment_id, business_id,
            )
        return result

    def generate_report_as(
        self, context: TrustedRequestContext, *,
        request_id: str, business_id: str, generated_at: str,
        additional_open_items: tuple[str, ...] = (),
    ) -> TIAReport:
        if self.reporting is None:
            raise RuntimeError("TIA reporting service is not configured")
        actor = self._authorize_business(context, "tia.report.generate", business_id)
        with self.foundation.repository.transaction():
            self._get_trade_request_for_business_exact(
                request_id, business_id=business_id,
            )
            report = self.reporting.generate(
                request_id=request_id,
                business_id=business_id,
                generated_by=actor,
                generated_at=generated_at,
                additional_open_items=additional_open_items,
            )
            self._audit(actor, "tia.report.generate", "tia_report", report.report_id, business_id)
        return report
