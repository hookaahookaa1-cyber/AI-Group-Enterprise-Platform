"""Foundation session adapter for Owner-only model intelligence reads."""
from __future__ import annotations

from contextlib import contextmanager


class FoundationSessionRequestGuard:
    """Revalidate the session-derived trusted context for service-layer use.

    The HTTP dependency must run first and populate request.state.trusted_context.
    No actor ID or identity claim is accepted from request parameters.
    """

    def __init__(self, foundation_application):
        if foundation_application is None:
            raise ValueError("FoundationApplication is required")
        self.foundation = foundation_application

    @contextmanager
    def bind(self, request):
        context = getattr(getattr(request, "state", None), "trusted_context", None)
        if context is None:
            from group_foundation.errors import AccessDeniedError
            raise AccessDeniedError("Authenticated Foundation session context is required")
        self.foundation._trusted_employee_id(context)
        yield context


def build_owner_model_recommendation_service(runtime, foundation_application, *, owner_employee_id):
    """Compose the read-only recommendation service over the runtime's shared stores.

    owner_employee_id must be explicitly configured from the enrolled Owner workforce
    record; it is never inferred from an email, first login, or request.
    """
    if runtime is None or foundation_application is None:
        raise ValueError("PlatformRuntime and FoundationApplication are required")
    if getattr(runtime, "connection", None) is not getattr(
        getattr(foundation_application, "repository", None), "connection", None
    ):
        raise ValueError("Runtime and FoundationApplication must share the exact SQLite connection")
    from ai_group_platform.authorized_model_recommendations import AuthorizedModelRecommendationService
    guard = FoundationSessionRequestGuard(foundation_application)
    return AuthorizedModelRecommendationService(
        runtime.model_catalog, runtime.model_evaluation_reports, guard,
        owner_employee_id=owner_employee_id,
    )
