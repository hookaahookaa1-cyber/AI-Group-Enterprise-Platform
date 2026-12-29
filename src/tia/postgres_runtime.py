"""Explicit PostgreSQL composition for the TIA HTTP application.

This factory composes caller-managed PostgreSQL repositories with the supplied
Foundation application. It does not apply migrations, start workers, activate
external providers, or perform outbound commercial actions. The deployment
owns connection lifetime, schema preparation, and authentication configuration.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import hashlib
from types import MappingProxyType
from typing import Callable, Mapping

from ai_group_api.app import create_app
from fastapi import FastAPI

from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
from ai_group_platform.provider_account_rate_limit import PostgreSQLProviderAccountRateLimiter
from ai_group_platform.provider_execution import GovernedProviderExecutor
from ai_group_platform.provider_circuit_breaker import (
    PostgreSQLProviderCircuitStore, ProviderCircuitPolicy,
)
from group_operating_systems.research.search_provider_registry import ResearchSearchProviderRegistry
from group_operating_systems.research.search_provider_runtime import (
    GovernedResearchSearchRuntime, SearchInvocationAudit, SearchUsageProfile,
)
from tia.agents.reconciliation_outbox import ReconciliationOutboxRelay
from tia.application import TIAApplication
from tia.analysis.operational_postgres_repository import (
    PostgreSQLOperationalAssessmentRepository,
)
from tia.analysis.operational_service import OperationalAssessmentService
from tia.analysis.postgres_repository import (
    PostgreSQLCommercialAnalysisRepository,
    PostgreSQLRiskReviewRepository,
)
from tia.analysis.risk import RiskReviewService
from tia.analysis.service import CommercialAnalysisService
from tia.companies.postgres_repository import PostgreSQLCounterpartyRepository
from tia.discovery.ingestion import DiscoveryIngestionService
from tia.discovery.postgres_repository import PostgreSQLDiscoveryRepository
from tia.discovery.research_run_coverage import PostgreSQLTIAResearchRunCoverageRepository
from tia.evidence.postgres_repository import PostgreSQLTIAEvidenceRepository
from tia.offers.intake import OfferIntakeService
from tia.offers.postgres_repository import PostgreSQLOfferRepository
from tia.provenance.postgres_repository import (
    PostgreSQLOfferFactEvidenceLinkRepository,
    PostgreSQLAnalysisInputEvidenceLinkRepository,
)
from tia.provenance.postgres_d03_receipt_binding_repository import (
    PostgreSQLTIAEvidenceD03ReceiptBindingRepository,
)
from tia.outreach.postgres_repository import PostgreSQLRFQRepository
from tia.reporting.postgres_repository import PostgreSQLTIAReportRepository
from tia.reporting.service import TIAReportService
from tia.requests.postgres_repository import PostgreSQLTradeRequestRepository
from tia.intake.postgres_repository import PostgreSQLIntakeSignalRepository
from tia.agents.postgres_intake_payload_mapping import PostgreSQLIntakePayloadMappingRepository
from tia.verification.postgres_repository import PostgreSQLVerificationRepository
from tia.verification.service import CounterpartyVerificationService
from tia.website_intelligence.inspection import WebsiteInspectionService
from tia.website_intelligence.pinned_http import PinnedWebsiteHTTPFetcher
from tia.website_intelligence.postgres_retrieval_limiter import (
    PostgreSQLSharedRetrievalReservationLimiter,
    RetrievalReservationLimiter,
)


@dataclass(frozen=True, slots=True)
class PostgreSQLTIAComposition:
    """Composed API and TIA application; connection lifecycle remains caller-owned."""

    api_app: FastAPI
    tia_application: TIAApplication
    repositories: Mapping[str, object]
    provider_usage_audit_relay: ReconciliationOutboxRelay | None = None
    provider_usage_guard: PostgreSQLProviderUsageGuard | None = None
    provider_usage_guards: tuple[PostgreSQLProviderUsageGuard, ...] = ()
    provider_account_rate_limiters: tuple[PostgreSQLProviderAccountRateLimiter, ...] = ()


@dataclass(frozen=True, slots=True)
class PostgreSQLTIAResearchSearchRuntime:
    """Search runtime, persistent usage guard and Foundation audit relay over one connection."""

    runtime: GovernedResearchSearchRuntime
    usage_guard: PostgreSQLProviderUsageGuard
    audit_relay: ReconciliationOutboxRelay
    account_rate_limiter: PostgreSQLProviderAccountRateLimiter | None = None
    provider_circuit_store: PostgreSQLProviderCircuitStore | None = None


def _build_postgres_search_usage_audit(foundation_repository) -> SearchInvocationAudit:
    """Build exact D05-approved usage outbox metadata from the immutable Business scope."""
    def business_metadata(business_id: str) -> tuple[str, str]:
        business = foundation_repository.get_business(business_id)
        if business is None:
            raise ValueError("provider usage audit requires the exact Foundation Business")
        group_id = getattr(business, "group_id", None)
        company_id = getattr(business, "company_id", None)
        if not isinstance(group_id, str) or not group_id or not isinstance(company_id, str) or not company_id:
            raise ValueError("Foundation Business is missing Group or Company scope")
        return group_id, company_id

    def reservation_event(**event) -> dict[str, str]:
        group_id, company_id = business_metadata(event["business_id"])
        reservation_id = event["reservation_id"]
        return {
            "event_id": f"provider-usage-reserved:{reservation_id}",
            "group_id": group_id, "company_id": company_id,
            "business_id": event["business_id"], "actor_id": event["actor_id"],
            "task_id": event["task_id"], "correlation_id": event["correlation_id"],
            "provider_id": event["provider_id"], "service_id": event["service_id"],
            "tool_id": "tia.research.search", "idempotency_key": event["idempotency_key"],
            "payload_digest": event["payload_digest"], "currency": event["currency"],
        }

    def settlement_event(**event) -> dict[str, str]:
        reservation, receipt = event["reservation"], event["receipt"]
        group_id, company_id = business_metadata(event["business_id"])
        return {
            "event_id": f"provider-usage-settled:{reservation.reservation_id}",
            "group_id": group_id, "company_id": company_id,
            "business_id": event["business_id"], "actor_id": event["actor_id"],
            "task_id": event["task_id"], "correlation_id": event["correlation_id"],
            "provider_id": event["provider_id"], "service_id": event["service_id"],
            "tool_id": "tia.research.search", "idempotency_key": receipt.attempt_id,
            "payload_digest": event["payload_digest"],
            "provider_request_id": receipt.provider_request_id,
            "provider_receipt_ref": receipt.provider_receipt_ref,
            "actual_units": str(receipt.units), "actual_cost": str(receipt.actual_cost),
            "cost_basis": receipt.cost_basis, "currency": receipt.currency, "outcome": "usage_settled",
        }

    def release_event(**event) -> dict[str, str]:
        reservation = event["reservation"]
        group_id, company_id = business_metadata(event["business_id"])
        return {
            "event_id": f"provider-usage-not-invoked:{reservation.reservation_id}",
            "group_id": group_id, "company_id": company_id,
            "business_id": event["business_id"], "actor_id": event["actor_id"],
            "task_id": event["task_id"], "correlation_id": event["correlation_id"],
            "provider_id": event["provider_id"], "service_id": event["service_id"],
            "tool_id": "tia.research.search", "idempotency_key": reservation.idempotency_key,
            "payload_digest": event["payload_digest"], "currency": event["currency"],
        }

    return SearchInvocationAudit(
        usage_event=lambda **event: None,
        reservation_event=reservation_event,
        settlement_event=settlement_event,
        pre_invocation_release_event=release_event,
    )


def build_postgres_tia_research_search_runtime(
    connection, *, foundation_repository, registry: ResearchSearchProviderRegistry,
    provider_id: str, provider_version: str, usage_profile: SearchUsageProfile,
    receipt_verifier, classification_resolver,
    paid_usage_approval_verifier: Callable | None = None,
    provider_account_ref: str | None = None,
) -> PostgreSQLTIAResearchSearchRuntime:
    """Compose governed search over the exact Foundation/TIA PostgreSQL connection.

    This creates no policy, provider registration, credential, activation or worker.
    The provider-specific adapter and receipt verifier are injected by deployment;
    an exact Business policy must already exist in the provider-usage tables.
    """
    if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
        raise TypeError("caller-managed PostgreSQL connection is required")
    if getattr(foundation_repository, "connection", None) is not connection:
        raise ValueError("Foundation and Search Usage must share the exact PostgreSQL connection")
    if not callable(getattr(foundation_repository, "get_business", None)):
        raise TypeError("Foundation repository must resolve the exact Business scope")
    if not isinstance(registry, ResearchSearchProviderRegistry):
        raise TypeError("Group Research search provider registry is required")
    if (
        not isinstance(provider_id, str) or not provider_id.strip()
        or not isinstance(provider_version, str) or not provider_version.strip()
    ):
        raise ValueError("exact search provider ID and version are required")
    matching_registration = next((
        item for item in registry.list_registrations()
        if item.provider_id == provider_id and item.provider_version == provider_version
    ), None)
    if matching_registration is None:
        raise ValueError("exact search provider/version must be registered before composition")
    if matching_registration.enabled and matching_registration.ready and provider_account_ref is None:
        raise ValueError("enabled PostgreSQL search providers require an account-wide rate-limit reference")
    if not isinstance(usage_profile, SearchUsageProfile):
        raise TypeError("exact SearchUsageProfile is required")
    # Non-zero metered cost includes consumption of a provider's free-credit allowance.
    if (
        usage_profile.reserved_cost > Decimal("0")
        or usage_profile.reserved_cost_per_query > Decimal("0")
    ) and not callable(paid_usage_approval_verifier):
        raise ValueError("non-zero Search usage cost requires an explicit Foundation Owner approval verifier")
    if not callable(getattr(receipt_verifier, "verify", None)):
        raise TypeError("provider-specific usage evidence verifier is required")
    if not callable(getattr(classification_resolver, "resolve", None)):
        raise TypeError("trusted SearchRequest classification resolver is required")
    if not callable(getattr(foundation_repository, "append_audit", None)) or not callable(
        getattr(foundation_repository, "list_audit_events", None)
    ):
        raise TypeError("Foundation repository must support exact audit append and read-back")
    account_rate_limiter = None
    provider_circuit_store = None
    invocation_guard = None
    if provider_account_ref is not None:
        if not isinstance(provider_account_ref, str) or not provider_account_ref.strip():
            raise ValueError("provider_account_ref must be non-empty opaque account reference")
        account_rate_limiter = PostgreSQLProviderAccountRateLimiter(connection)
        # Fail closed at composition if the account's deployment-supplied limits are absent.
        account_rate_limiter.get_limit(
            account_ref=provider_account_ref, provider_id=provider_id,
            service_id=usage_profile.service_id,
        )
        provider_circuit_store = PostgreSQLProviderCircuitStore(connection)
        def invocation_guard(*, attempt_id, provider_id, service_id, occurred_at):
            digest = hashlib.sha256(attempt_id.encode("utf-8")).hexdigest()
            reservation = account_rate_limiter.reserve(
                account_ref=provider_account_ref, provider_id=provider_id,
                service_id=service_id, idempotency_key=attempt_id,
                reservation_id=f"search-account-rate:{digest}",
                occurred_at=occurred_at,
            )
            account_rate_limiter.mark_invoked(
                reservation.reservation_id, occurred_at=occurred_at,
            )
    usage_guard = PostgreSQLProviderUsageGuard(
        connection, approval_verifier=paid_usage_approval_verifier,
    )
    runtime = GovernedResearchSearchRuntime(
        registry=registry, executor=GovernedProviderExecutor(usage_guard),
        usage_profile=usage_profile, receipt_verifier=receipt_verifier,
        audit=_build_postgres_search_usage_audit(foundation_repository),
        classification_resolver=classification_resolver,
        invocation_guard=invocation_guard,
        circuit_store=provider_circuit_store,
        circuit_account_ref=provider_account_ref,
        circuit_policy=ProviderCircuitPolicy(),
    )
    relay = ReconciliationOutboxRelay(
        outbox_store=None, foundation_repository=foundation_repository,
    )
    return PostgreSQLTIAResearchSearchRuntime(
        runtime, usage_guard, relay, account_rate_limiter, provider_circuit_store,
    )


def build_postgres_tia_composition(
    connection,
    *,
    foundation_application,
    google_oidc_service=None,
    health_registry=None,
    research_read_port=None,
    research_project_links=None,
    website_retrieval_authorizer=None,
    website_retrieval_limiter: RetrievalReservationLimiter | None = None,
    website_automated_retrieval_enabled: bool = False,
    website_activated_source_ids: tuple[str, ...] = (),
    d03_research_application_service=None,
    intake_mapping_actor_kind_resolver=None,
    country_desk_search_runtime=None,
    country_desk_search_provider_id: str | None = None,
    country_desk_search_provider_version: str | None = None,
    country_desk_search_registry: ResearchSearchProviderRegistry | None = None,
    country_desk_search_usage_profile: SearchUsageProfile | None = None,
    country_desk_search_receipt_verifier=None,
    country_desk_search_classification_resolver=None,
    country_desk_search_paid_usage_approval_verifier: Callable | None = None,
    country_desk_search_provider_account_ref: str | None = None,
    country_desk_search_fallback_runtime=None,
    country_desk_search_fallback_provider_id: str | None = None,
    country_desk_search_fallback_provider_version: str | None = None,
    country_desk_search_fallback_registry: ResearchSearchProviderRegistry | None = None,
    country_desk_search_fallback_usage_profile: SearchUsageProfile | None = None,
    country_desk_search_fallback_receipt_verifier=None,
    country_desk_search_fallback_classification_resolver=None,
    country_desk_search_fallback_paid_usage_approval_verifier: Callable | None = None,
    country_desk_search_fallback_provider_account_ref: str | None = None,
    research_desk_service=None,
    research_desk_reference_data_provider=None,
) -> PostgreSQLTIAComposition:
    """Build all TIA business services and HTTP routes over one exact connection.

    All required schemas must already be prepared and verified by the caller.
    Every PostgreSQL adapter is caller-transaction-managed and must receive the
    exact connection used by Foundation. This function never commits, closes,
    or migrates that connection. D03 may be supplied as its already-composed
    Application Service; TIA wraps it in the authorized cross-domain adapter.
    D03 persistence and transaction ownership remain entirely outside this
    PostgreSQL composition and are not made atomic with TIA/Foundation writes.
    """
    if not callable(getattr(connection, "cursor", None)):
        raise TypeError("A caller-managed PostgreSQL connection is required")
    foundation_repository = getattr(foundation_application, "repository", None)
    if foundation_repository is None:
        raise TypeError("A FoundationApplication with a PostgreSQL repository is required")
    if getattr(foundation_repository, "connection", None) is not connection:
        raise ValueError("Foundation and TIA must share the exact PostgreSQL connection")
    search_audit_relay = None
    search_usage_guard = None
    search_usage_guards = []
    search_account_rate_limiters = []
    search_config = (
        country_desk_search_registry, country_desk_search_usage_profile,
        country_desk_search_receipt_verifier, country_desk_search_classification_resolver,
        country_desk_search_paid_usage_approval_verifier,
    )
    if country_desk_search_runtime is not None and any(value is not None for value in search_config):
        raise ValueError("Supply either a precomposed governed search runtime or its PostgreSQL composition inputs")
    if country_desk_search_runtime is not None and country_desk_search_provider_account_ref is not None:
        raise ValueError("provider_account_ref belongs in the precomposed runtime's invocation guard")
    if country_desk_search_runtime is None and any(value is not None for value in search_config):
        if any(value is None for value in search_config[:4]):
            raise ValueError("PostgreSQL search composition requires registry, usage profile, receipt verifier and classification resolver")
        if not isinstance(country_desk_search_provider_id, str) or not country_desk_search_provider_id.strip():
            raise ValueError("PostgreSQL search composition requires exact provider_id")
        if not isinstance(country_desk_search_provider_version, str) or not country_desk_search_provider_version.strip():
            raise ValueError("PostgreSQL search composition requires exact provider_version")
        search_composition = build_postgres_tia_research_search_runtime(
            connection, foundation_repository=foundation_repository,
            registry=country_desk_search_registry,
            provider_id=country_desk_search_provider_id,
            provider_version=country_desk_search_provider_version,
            usage_profile=country_desk_search_usage_profile,
            receipt_verifier=country_desk_search_receipt_verifier,
            classification_resolver=country_desk_search_classification_resolver,
            paid_usage_approval_verifier=country_desk_search_paid_usage_approval_verifier,
            provider_account_ref=country_desk_search_provider_account_ref,
        )
        country_desk_search_runtime = search_composition.runtime
        search_audit_relay = search_composition.audit_relay
        search_usage_guard = search_composition.usage_guard
        search_usage_guards.append(search_composition.usage_guard)
        if search_composition.account_rate_limiter is not None:
            search_account_rate_limiters.append(search_composition.account_rate_limiter)
    elif country_desk_search_runtime is not None:
        from group_operating_systems.research.search_provider_runtime import GovernedResearchSearchRuntime
        if not isinstance(country_desk_search_runtime, GovernedResearchSearchRuntime):
            raise TypeError("country_desk_search_runtime must be a Group governed Research runtime")
        if country_desk_search_runtime.account_rate_limit_required_for(
            country_desk_search_provider_id, country_desk_search_provider_version,
        ):
            raise ValueError("enabled precomposed PostgreSQL TIA Search runtime must enforce account-wide rate limits")
        usage_guard = country_desk_search_runtime.usage_guard
        if not isinstance(usage_guard, PostgreSQLProviderUsageGuard) or usage_guard.connection is not connection:
            raise ValueError("PostgreSQL TIA Search requires the exact shared PostgreSQL provider-usage guard")
        search_audit_relay = ReconciliationOutboxRelay(
            outbox_store=None, foundation_repository=foundation_repository,
        )
        search_usage_guard = usage_guard
        search_usage_guards.append(usage_guard)

    fallback_requested = any(value is not None for value in (
        country_desk_search_fallback_runtime, country_desk_search_fallback_provider_id,
        country_desk_search_fallback_provider_version,
        country_desk_search_fallback_registry, country_desk_search_fallback_usage_profile,
        country_desk_search_fallback_receipt_verifier,
        country_desk_search_fallback_classification_resolver,
        country_desk_search_fallback_paid_usage_approval_verifier,
        country_desk_search_fallback_provider_account_ref,
    ))
    fallback_config = (
        country_desk_search_fallback_registry,
        country_desk_search_fallback_usage_profile,
        country_desk_search_fallback_receipt_verifier,
        country_desk_search_fallback_classification_resolver,
        country_desk_search_fallback_paid_usage_approval_verifier,
    )
    if fallback_requested and country_desk_search_fallback_runtime is None and not any(value is not None for value in fallback_config):
        raise ValueError("fallback provider identity requires its governed runtime composition")
    if country_desk_search_fallback_runtime is not None and any(value is not None for value in fallback_config):
        raise ValueError("Supply either a precomposed fallback runtime or its PostgreSQL composition inputs")
    if country_desk_search_fallback_runtime is not None and country_desk_search_fallback_provider_account_ref is not None:
        raise ValueError("fallback provider_account_ref belongs in the precomposed runtime's invocation guard")
    if country_desk_search_fallback_runtime is None and any(value is not None for value in fallback_config):
        if any(value is None for value in fallback_config[:4]):
            raise ValueError("PostgreSQL fallback composition requires registry, usage profile, receipt verifier and classification resolver")
        if country_desk_search_runtime is None:
            raise ValueError("PostgreSQL fallback requires a configured primary search runtime")
        if not isinstance(country_desk_search_fallback_provider_id, str) or not country_desk_search_fallback_provider_id.strip():
            raise ValueError("PostgreSQL fallback requires exact provider_id")
        if not isinstance(country_desk_search_fallback_provider_version, str) or not country_desk_search_fallback_provider_version.strip():
            raise ValueError("PostgreSQL fallback requires exact provider_version")
        if country_desk_search_fallback_provider_id == country_desk_search_provider_id:
            raise ValueError("primary and fallback provider IDs must differ")
        fallback_composition = build_postgres_tia_research_search_runtime(
            connection, foundation_repository=foundation_repository,
            registry=country_desk_search_fallback_registry,
            provider_id=country_desk_search_fallback_provider_id,
            provider_version=country_desk_search_fallback_provider_version,
            usage_profile=country_desk_search_fallback_usage_profile,
            receipt_verifier=country_desk_search_fallback_receipt_verifier,
            classification_resolver=country_desk_search_fallback_classification_resolver,
            paid_usage_approval_verifier=country_desk_search_fallback_paid_usage_approval_verifier,
            provider_account_ref=country_desk_search_fallback_provider_account_ref,
        )
        country_desk_search_fallback_runtime = fallback_composition.runtime
        if country_desk_search_fallback_runtime is country_desk_search_runtime:
            raise ValueError("primary and fallback require separate governed runtime instances")
        search_usage_guards.append(fallback_composition.usage_guard)
        if fallback_composition.account_rate_limiter is not None:
            search_account_rate_limiters.append(fallback_composition.account_rate_limiter)
    elif country_desk_search_fallback_runtime is not None:
        from group_operating_systems.research.search_provider_runtime import GovernedResearchSearchRuntime
        if not isinstance(country_desk_search_fallback_runtime, GovernedResearchSearchRuntime):
            raise TypeError("fallback runtime must be a Group governed Research runtime")
        if country_desk_search_fallback_runtime.account_rate_limit_required_for(
            country_desk_search_fallback_provider_id, country_desk_search_fallback_provider_version,
        ):
            raise ValueError("enabled precomposed PostgreSQL TIA fallback runtime must enforce account-wide rate limits")
        fallback_guard = country_desk_search_fallback_runtime.usage_guard
        if not isinstance(fallback_guard, PostgreSQLProviderUsageGuard) or fallback_guard.connection is not connection:
            raise ValueError("PostgreSQL TIA fallback requires the exact shared PostgreSQL provider-usage guard")
        if not isinstance(country_desk_search_fallback_provider_id, str) or not country_desk_search_fallback_provider_id.strip():
            raise ValueError("PostgreSQL fallback requires exact provider_id")
        if not isinstance(country_desk_search_fallback_provider_version, str) or not country_desk_search_fallback_provider_version.strip():
            raise ValueError("PostgreSQL fallback requires exact provider_version")
        if country_desk_search_fallback_provider_id == country_desk_search_provider_id:
            raise ValueError("primary and fallback provider IDs must differ")
        if country_desk_search_fallback_runtime is country_desk_search_runtime:
            raise ValueError("primary and fallback require separate governed runtime instances")
        search_usage_guards.append(fallback_guard)

    if d03_research_application_service is not None:
        if research_read_port is not None:
            raise ValueError(
                "Supply either the D03 application service or an explicit research read port, not both"
            )
        from tia.research_integration.d03_adapter import D03ResearchApplicationServiceAdapter

        if not callable(getattr(d03_research_application_service, "read_source_retrieval_grant", None)):
            raise TypeError(
                "D03 application service must expose the authorized retrieval-grant read operation"
            )
        if not callable(getattr(d03_research_application_service, "read_approved_source", None)):
            raise TypeError(
                "D03 application service must expose the exact approved-source policy read operation"
            )
        research_read_port = D03ResearchApplicationServiceAdapter(
            d03_research_application_service,
        )

    if research_desk_reference_data_provider is not None:
        if research_desk_service is not None:
            raise ValueError(
                "Supply either a precomposed Research Desk service or its reference-data provider, not both"
            )
        if research_read_port is None or research_project_links is None:
            raise ValueError(
                "D03-backed Research Desk composition requires the authorized D03 read port and TIA project links"
            )
        from tia.discovery.research_desk_inputs import build_d03_backed_research_desk_service

        research_desk_service = build_d03_backed_research_desk_service(
            reference_data=research_desk_reference_data_provider,
            project_links=research_project_links,
            d03_reader=research_read_port,
        )

    d03_receipt_binding_reader = None
    if d03_research_application_service is not None and research_project_links is not None:
        from tia.agents.d03_evidence_readback import D03ResearchEvidenceReadBackAdapter
        from tia.provenance.d03_receipt_binding_service import (
            TIAEvidenceD03ReceiptBindingReadService,
        )

        d03_receipt_binding_reader = TIAEvidenceD03ReceiptBindingReadService(
            research_read_port=research_read_port,
            evidence_readback=D03ResearchEvidenceReadBackAdapter(
                d03_research_application_service,
            ),
            project_links=research_project_links,
        )

    if research_project_links is not None and getattr(
        research_project_links, "connection", None,
    ) is not connection:
        raise ValueError(
            "TIA research project links must share the exact PostgreSQL connection; "
            "a separate SQLite or independently managed store is not accepted"
        )

    repositories = {
        "trade_requests": PostgreSQLTradeRequestRepository(connection),
        "intake_signals": PostgreSQLIntakeSignalRepository(connection),
        "intake_payload_mappings": PostgreSQLIntakePayloadMappingRepository(connection),
        "counterparties": PostgreSQLCounterpartyRepository(connection),
        "evidence": PostgreSQLTIAEvidenceRepository(connection),
        "discovery": PostgreSQLDiscoveryRepository(connection),
        "research_run_coverage": PostgreSQLTIAResearchRunCoverageRepository(connection),
        "verifications": PostgreSQLVerificationRepository(connection),
        "offers": PostgreSQLOfferRepository(connection),
        "offer_fact_evidence_links": PostgreSQLOfferFactEvidenceLinkRepository(connection),
        "analysis_input_evidence_links": PostgreSQLAnalysisInputEvidenceLinkRepository(connection),
        "d03_receipt_bindings": PostgreSQLTIAEvidenceD03ReceiptBindingRepository(connection),
        "rfqs": PostgreSQLRFQRepository(connection),
        "commercial_analyses": PostgreSQLCommercialAnalysisRepository(connection),
        "risk_reviews": PostgreSQLRiskReviewRepository(connection),
        "operational_assessments": PostgreSQLOperationalAssessmentRepository(connection),
        "reports": PostgreSQLTIAReportRepository(connection),
    }
    for name, repository in repositories.items():
        if getattr(repository, "connection", None) is not connection:
            raise ValueError(f"{name} repository did not retain the shared PostgreSQL connection")

    requests = repositories["trade_requests"]
    intake_provenance_reader = None
    if d03_research_application_service is not None and research_project_links is not None:
        source_policy_verifier = getattr(d03_research_application_service, "source_policy_verifier", None)
        if (
            callable(getattr(d03_research_application_service, "verify_source_policy_for_use", None))
            and callable(getattr(source_policy_verifier, "verify_source_policy", None))
        ):
            from tia.agents.postgres_authenticated_d03_intake_reader import (
                build_postgres_authenticated_d03_intake_mapping_reader,
            )
            intake_provenance_reader = build_postgres_authenticated_d03_intake_mapping_reader(
                trade_requests=requests,
                project_links=research_project_links,
                tia_evidence=repositories["evidence"],
                research_application_service=d03_research_application_service,
            )
    counterparties = repositories["counterparties"]
    evidence = repositories["evidence"]
    discovery = repositories["discovery"]
    verifications = repositories["verifications"]
    offers = repositories["offers"]
    rfqs = repositories["rfqs"]
    analyses = repositories["commercial_analyses"]
    risk_reviews = repositories["risk_reviews"]
    operational_assessments = repositories["operational_assessments"]
    reports = repositories["reports"]

    discovery_service = DiscoveryIngestionService(discovery)
    verification_service = CounterpartyVerificationService(evidence, verifications)
    if website_automated_retrieval_enabled and not isinstance(
        website_retrieval_limiter, PostgreSQLSharedRetrievalReservationLimiter,
    ):
        raise TypeError(
            "PostgreSQL TIA automated website retrieval requires the shared PostgreSQL limiter"
        )
    website_fetcher = PinnedWebsiteHTTPFetcher(
        automated_retrieval_enabled=website_automated_retrieval_enabled,
        activated_source_ids=website_activated_source_ids,
        retrieval_limiter=website_retrieval_limiter,
    )
    website_inspection_service = WebsiteInspectionService(
        evidence, fetcher=website_fetcher,
        retrieval_authorizer=website_retrieval_authorizer,
    )
    offer_intake = OfferIntakeService(
        requests=requests,
        counterparties=counterparties,
        evidence=evidence,
        offers=offers,
    )
    commercial_analysis = CommercialAnalysisService(
        offers=offers,
        analyses=analyses,
    )
    risk_review_service = RiskReviewService(
        offers=offers,
        evidence=evidence,
        reviews=risk_reviews,
    )
    operational_assessment_service = OperationalAssessmentService(
        requests=requests,
        assessments=operational_assessments,
        commercial_analyses=analyses,
    )
    reporting_service = TIAReportService(
        requests=requests,
        discovery=discovery,
        counterparties=counterparties,
        evidence=evidence,
        verifications=verifications,
        offers=offers,
        analyses=analyses,
        risk_reviews=risk_reviews,
        rfqs=rfqs,
        reports=reports,
        operational_assessments=operational_assessments,
        d03_receipt_bindings=repositories["d03_receipt_bindings"],
    )
    tia_application = TIAApplication(
        foundation_application,
        trade_requests=requests,
        counterparties=counterparties,
        evidence=evidence,
        discovery=discovery_service,
        verification=verification_service,
        website_inspection=website_inspection_service,
        rfqs=rfqs,
        offer_intake=offer_intake,
        offers=offers,
        offer_fact_evidence_links=repositories["offer_fact_evidence_links"],
        analysis_input_evidence_links=repositories["analysis_input_evidence_links"],
        d03_receipt_bindings=repositories["d03_receipt_bindings"],
        d03_receipt_binding_reader=d03_receipt_binding_reader,
        commercial_analysis=commercial_analysis,
        risk_reviews=risk_review_service,
        reporting=reporting_service,
        operational_assessment=operational_assessment_service,
        research_read_port=research_read_port,
        research_project_links=research_project_links,
        intake_signals=repositories["intake_signals"],
        intake_payload_mappings=repositories["intake_payload_mappings"],
        intake_provenance_reader=intake_provenance_reader,
        intake_mapping_actor_kind_resolver=intake_mapping_actor_kind_resolver,
        country_desk_search_runtime=country_desk_search_runtime,
        country_desk_search_provider_id=country_desk_search_provider_id,
        country_desk_search_provider_version=country_desk_search_provider_version,
        country_desk_search_fallback_runtime=country_desk_search_fallback_runtime,
        country_desk_search_fallback_provider_id=country_desk_search_fallback_provider_id,
        country_desk_search_fallback_provider_version=country_desk_search_fallback_provider_version,
        research_desk_service=research_desk_service,
        research_run_coverage_repository=repositories["research_run_coverage"],
    )
    api_app = create_app(
        health_registry=health_registry,
        google_oidc_service=google_oidc_service,
        foundation_application=foundation_application,
        tia_application=tia_application,
    )
    return PostgreSQLTIAComposition(
        api_app=api_app,
        tia_application=tia_application,
        repositories=MappingProxyType(repositories),
        provider_usage_audit_relay=search_audit_relay,
        provider_usage_guard=search_usage_guard,
        provider_usage_guards=tuple(search_usage_guards),
        provider_account_rate_limiters=tuple(search_account_rate_limiters),
    )
