"""Explicit PostgreSQL composition for the TIA HTTP application.

This factory composes caller-managed PostgreSQL repositories with the supplied
Foundation application. It does not apply migrations, start workers, activate
external providers, or perform outbound commercial actions. The deployment
owns connection lifetime, schema preparation, and authentication configuration.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from ai_group_api.app import create_app
from fastapi import FastAPI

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
    country_desk_search_runtime=None,
    country_desk_search_provider_id: str | None = None,
    country_desk_search_provider_version: str | None = None,
    research_desk_service=None,
    research_desk_reference_data_provider=None,
    product_reference_provider=None,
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
        "counterparties": PostgreSQLCounterpartyRepository(connection),
        "evidence": PostgreSQLTIAEvidenceRepository(connection),
        "discovery": PostgreSQLDiscoveryRepository(connection),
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
    if (
        research_desk_reference_data_provider is not None
        and product_reference_provider is not None
    ):
        raise ValueError(
            "Supply either a complete Research Desk reference-data provider or a product reference provider, not both"
        )
    if research_desk_service is not None and (
        research_desk_reference_data_provider is not None
        or product_reference_provider is not None
    ):
        raise ValueError(
            "Supply either a complete Research Desk service or reference-data provider dependencies, not both"
        )
    if research_desk_service is None:
        from tia.discovery.research_desk import TIAResearchDeskService
        from tia.discovery.research_desk_inputs import build_tia_research_desk_inputs_provider
        from tia.discovery.research_desk_reference_data import BabelTIAResearchDeskReferenceDataProvider

        reference_data_provider = research_desk_reference_data_provider or (
            BabelTIAResearchDeskReferenceDataProvider(
                product_references=product_reference_provider,
            )
        )
        inputs_provider = build_tia_research_desk_inputs_provider(
            reference_data=reference_data_provider,
            project_links=research_project_links,
            d03_reader=research_read_port,
        )
        research_desk_service = TIAResearchDeskService(inputs_provider)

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
        country_desk_search_runtime=country_desk_search_runtime,
        country_desk_search_provider_id=country_desk_search_provider_id,
        country_desk_search_provider_version=country_desk_search_provider_version,
        research_desk_service=research_desk_service,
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
    )
