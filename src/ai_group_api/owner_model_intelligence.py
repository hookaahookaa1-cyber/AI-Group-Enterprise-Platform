"""Safe composition for the Owner-only model intelligence HTTP surface.

The Owner employee ID is explicit and is never inferred from the principal ID,
email address, or first registered identity.
"""
from __future__ import annotations

from contextlib import contextmanager

from .google_auth import SESSION_COOKIE_NAME


class FoundationSessionRequestGuard:
    """Revalidate a browser session against the same Foundation application."""

    def __init__(self, foundation_application):
        if foundation_application is None:
            raise ValueError("FoundationApplication is required")
        self.foundation_application = foundation_application

    @contextmanager
    def bind(self, request):
        session_id = request.cookies.get(SESSION_COOKIE_NAME)
        if not isinstance(session_id, str) or not session_id:
            raise PermissionError("An authenticated Owner session is required")
        context = self.foundation_application.resume_session(session_id)
        # resume_session is Foundation's public session boundary. It verifies
        # expiry, revocation, external binding and active workforce identity,
        # then issues a fresh trusted context for this request.
        yield context


def _validate_owner_employee(foundation_application, owner_employee_id: str) -> None:
    if not isinstance(owner_employee_id, str) or not owner_employee_id.strip():
        raise ValueError("An explicitly configured Owner employee ID is required")
    access = getattr(foundation_application, "access", None)
    principal_id = getattr(access, "owner_id", None)
    repository = getattr(foundation_application, "repository", None)
    identities = getattr(repository, "identities", None)
    if not isinstance(principal_id, str) or not principal_id.strip() or not isinstance(identities, dict):
        raise ValueError("Foundation must expose its enrolled Owner principal and workforce identities")
    matches = [
        identity for identity in identities.values()
        if getattr(identity, "identity_id", None) == principal_id
        and getattr(identity, "employee_id", None) == owner_employee_id
        and getattr(getattr(identity, "status", None), "value", getattr(identity, "status", None)) == "active"
    ]
    if len(matches) != 1:
        raise ValueError(
            "Configured Owner employee ID must match exactly one Active workforce identity "
            "linked to the enrolled Owner principal"
        )


def build_owner_model_intelligence_services(runtime, foundation_application, *, owner_employee_id: str):
    """Build all read/config services over the same durable runtime and identity store."""
    repository = getattr(foundation_application, "repository", None)
    if repository is None or getattr(repository, "connection", None) is not runtime.connection:
        raise ValueError("FoundationApplication and PlatformRuntime must share the exact SQLite connection")
    _validate_owner_employee(foundation_application, owner_employee_id)
    guard = FoundationSessionRequestGuard(foundation_application)

    from ai_group_platform.authorized_model_catalog import AuthorizedModelCatalogService
    from ai_group_platform.authorized_evaluation_reports import AuthorizedEvaluationReportService
    from ai_group_platform.authorized_model_recommendations import AuthorizedModelRecommendationService
    from ai_group_platform.authorized_model_configuration import AuthorizedModelConfigurationService

    return {
        "model_configuration_service": AuthorizedModelConfigurationService(
            runtime.model_configurations, guard, owner_id=owner_employee_id,
        ),
        "model_catalog_service": AuthorizedModelCatalogService(
            runtime.model_catalog, guard, owner_id=owner_employee_id,
        ),
        "evaluation_report_service": AuthorizedEvaluationReportService(
            runtime.model_evaluation_reports, guard, owner_id=owner_employee_id,
        ),
        "model_recommendation_service": AuthorizedModelRecommendationService(
            runtime.model_catalog, runtime.model_evaluation_reports, guard,
            owner_employee_id=owner_employee_id,
        ),
    }


def create_owner_model_intelligence_app(
    runtime, foundation_application, *, owner_employee_id: str, **app_options,
):
    """Create the API with all Owner model-intelligence routes explicitly wired."""
    from .app import create_app

    services = build_owner_model_intelligence_services(
        runtime, foundation_application, owner_employee_id=owner_employee_id,
    )
    if "foundation_application" in app_options or any(key in app_options for key in services):
        raise ValueError("Foundation and model intelligence services are composed by this factory")
    return create_app(
        foundation_application=foundation_application,
        **services,
        **app_options,
    )
