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
from .google_auth import create_google_auth_router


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
    app.state.health_registry = registry
    app.add_middleware(CorrelationIdMiddleware)
    if google_oidc_service is not None:
        app.include_router(create_google_auth_router(google_oidc_service))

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

    return app


app = create_app()
