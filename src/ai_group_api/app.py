"""FastAPI application factory for the platform HTTP boundary.

This module intentionally exposes only non-sensitive liveness/readiness probes.
Business operations, identity and authorization remain in platform services.
"""

from __future__ import annotations

from collections.abc import Callable

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from ai_group_platform.health import HealthRegistry
from .middleware import CorrelationIdMiddleware
from .google_auth import register_google_auth_routes


def _snapshot_payload(snapshot) -> dict[str, object]:
    return {
        "state": snapshot.state.value,
        "ready": snapshot.ready,
        "checks": [
            {
                "service_id": check.service_id,
                "state": check.state.value,
                "critical": check.critical,
                "checked_at": check.checked_at.isoformat(),
                "latency_ms": check.latency_ms,
                "reason_code": check.reason_code,
            }
            for check in snapshot.checks
        ],
    }


def create_app(
    *,
    health_registry: HealthRegistry | None = None,
    health_check: Callable[[], object] | None = None,
    google_oidc_service=None,
    foundation_application=None,
    model_configuration_service=None,
    model_catalog_service=None,
    evaluation_report_service=None,
    model_recommendation_service=None,
    cloud_run_workload_exchange_service=None,
    venture_intake_service=None,
    venture_classification_service=None,
    company_blueprint_service=None,
    company_provisioning_service=None,
    venture_evaluation_service=None,
    venture_evaluation_report_service=None,
    venture_owner_decision_service=None,
    catalog_approval_service=None,
    venture_task_binding_service=None,
    venture_draft_task_creation_service=None,
    tia_application=None,
) -> FastAPI:
    """Create an API app with injected platform health; no provider is activated."""
    registry = health_registry if health_registry is not None else HealthRegistry()
    app = FastAPI(
        title="AI Group Platform API",
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    oidc_foundation = getattr(google_oidc_service, "foundation_application", None)
    if foundation_application is not None and oidc_foundation is not None and foundation_application is not oidc_foundation:
        raise ValueError("Google OIDC service and API must share the same FoundationApplication")
    if foundation_application is None:
        foundation_application = oidc_foundation
    if tia_application is not None:
        if foundation_application is None:
            raise ValueError("TIA routes require the authenticated Foundation application")
        if getattr(tia_application, "foundation", None) is not foundation_application:
            raise ValueError("TIA application and API must share the same FoundationApplication")
    app.state.foundation_application = foundation_application
    app.state.health_registry = registry
    app.add_middleware(CorrelationIdMiddleware)
    @app.get("/api/v1/health/live", tags=["health"])
    async def liveness() -> dict[str, str]:
        """Indicate that the HTTP process is responding; no dependency claims."""
        return {"status": "alive"}

    @app.get("/api/v1/health/ready", tags=["health"])
    def readiness() -> JSONResponse:
        """Report readiness only from explicitly registered critical checks."""
        try:
            if health_check is not None:
                health_check()
            snapshot = registry.snapshot()
            payload = _snapshot_payload(snapshot)
            return JSONResponse(
                status_code=200 if snapshot.ready else 503,
                content=payload,
            )
        except Exception:
            # Do not leak internal probe errors or mark the process ready.
            return JSONResponse(
                status_code=503,
                content={"state": "UNKNOWN", "ready": False, "checks": []},
            )

    if google_oidc_service is not None:
        register_google_auth_routes(app, google_oidc_service, foundation_application=foundation_application)
    if cloud_run_workload_exchange_service is not None:
        from .cloud_run_workload_auth import register_cloud_run_workload_exchange_route
        register_cloud_run_workload_exchange_route(app, cloud_run_workload_exchange_service)
    if model_configuration_service is not None:
        from .model_management import register_model_management_routes
        if foundation_application is None:
            raise ValueError("Model management routes require the authenticated Foundation application")
        register_model_management_routes(app, model_configuration_service)
    if model_catalog_service is not None:
        from .model_catalog import register_model_catalog_routes
        if foundation_application is None:
            raise ValueError("Model catalogue routes require the authenticated Foundation application")
        register_model_catalog_routes(app, model_catalog_service)
    if evaluation_report_service is not None:
        from .model_evaluations import register_evaluation_report_routes
        if foundation_application is None:
            raise ValueError("Evaluation report routes require the authenticated Foundation application")
        register_evaluation_report_routes(app, evaluation_report_service)
    if model_recommendation_service is not None:
        from .model_recommendations import register_model_recommendation_routes
        if foundation_application is None:
            raise ValueError("Model recommendation routes require the authenticated Foundation application")
        register_model_recommendation_routes(app, model_recommendation_service)
    if venture_intake_service is not None:
        from .venture_intake import register_venture_intake_routes
        if foundation_application is None:
            raise ValueError("Venture intake routes require the authenticated Foundation application")
        register_venture_intake_routes(app, venture_intake_service)
    if venture_classification_service is not None:
        from .venture_classification import register_venture_classification_routes
        if foundation_application is None or venture_intake_service is None:
            raise ValueError("Venture classification routes require Foundation and venture intake services")
        register_venture_classification_routes(app, venture_classification_service)
    if company_blueprint_service is not None:
        from .company_blueprints import register_company_blueprint_routes
        if (
            foundation_application is None or venture_intake_service is None
            or venture_classification_service is None
        ):
            raise ValueError("Company Blueprint routes require Foundation, venture intake and classification services")
        register_company_blueprint_routes(app, company_blueprint_service)
    if company_provisioning_service is not None:
        from .company_provisioning import register_company_provisioning_routes
        if foundation_application is None:
            raise ValueError("Company provisioning routes require Foundation")
        register_company_provisioning_routes(app, company_provisioning_service)
    if venture_evaluation_service is not None:
        from .venture_evaluation import register_venture_evaluation_routes
        if (
            foundation_application is None or venture_intake_service is None
            or venture_classification_service is None
        ):
            raise ValueError("Venture evaluation routes require Foundation, intake and classification services")
        register_venture_evaluation_routes(
            app, intake_service=venture_intake_service,
            evaluation_service=venture_evaluation_service,
            classification_service=venture_classification_service,
        )
    if venture_evaluation_report_service is not None:
        from .venture_evaluation_report import register_venture_report_routes
        if foundation_application is None or venture_evaluation_service is None:
            raise ValueError("Venture report routes require Foundation and venture evaluation services")
        register_venture_report_routes(
            app, evaluation_service=venture_evaluation_service,
            report_service=venture_evaluation_report_service,
        )
    if venture_owner_decision_service is not None:
        from .venture_owner_decision import register_venture_owner_decision_routes
        if foundation_application is None or venture_evaluation_report_service is None:
            raise ValueError("Owner decision routes require Foundation and verified report services")
        register_venture_owner_decision_routes(app, venture_owner_decision_service)
    if catalog_approval_service is not None:
        from .catalog_approvals import register_catalog_approval_routes
        if foundation_application is None:
            raise ValueError("Catalog approval routes require the authenticated Foundation application")
        register_catalog_approval_routes(app, catalog_approval_service)
    if venture_task_binding_service is not None:
        from .venture_task_bindings import register_venture_task_binding_routes
        if foundation_application is None:
            raise ValueError("Venture task binding routes require the authenticated Foundation application")
        register_venture_task_binding_routes(app, venture_task_binding_service)
    if venture_draft_task_creation_service is not None:
        from .venture_draft_tasks import register_venture_draft_task_creation_routes
        if foundation_application is None or venture_task_binding_service is None:
            raise ValueError("Venture Draft-task routes require Foundation and binding services")
        register_venture_draft_task_creation_routes(app, venture_draft_task_creation_service)
    if tia_application is not None:
        from .tia_requests import register_tia_request_routes
        from .tia_commercial import register_tia_commercial_routes
        from .tia_outreach import register_tia_outreach_routes
        from .tia_analysis import register_tia_analysis_routes
        from .tia_reporting import register_tia_reporting_routes
        from .tia_research_approvals import register_tia_research_approval_routes
        from .tia_d03_evidence import register_tia_d03_evidence_routes
        register_tia_request_routes(app, tia_application)
        register_tia_commercial_routes(app, tia_application)
        register_tia_outreach_routes(app, tia_application)
        register_tia_analysis_routes(app, tia_application)
        register_tia_reporting_routes(app, tia_application)
        register_tia_research_approval_routes(app, tia_application)
        register_tia_d03_evidence_routes(app, tia_application)
    return app


app = create_app()
