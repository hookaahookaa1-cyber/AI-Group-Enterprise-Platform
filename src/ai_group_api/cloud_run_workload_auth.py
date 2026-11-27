"""Opt-in Cloud Run workload-credential exchange HTTP boundary.

The route accepts only a Google-signed Cloud Run service identity token as
bootstrap proof. The returned internal credential is short-lived and intended
for just-in-time Foundation authorization. No token is logged or cached here.
"""
from __future__ import annotations

import re

from fastapi import Header
from fastapi.responses import JSONResponse

from group_foundation.trusted_identity import AuthenticationError


def register_cloud_run_workload_exchange_route(app, exchange_service) -> None:
    """Mount the exchange route only when its complete service is injected."""
    if exchange_service is None:
        raise ValueError("A configured Cloud Run workload exchange service is required")

    def exchange_cloud_run_workload(authorization: str | None = Header(default=None)):
        if not isinstance(authorization, str):
            return JSONResponse(
                status_code=401,
                content={"error": "workload_authentication_failed"},
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )
        scheme, separator, credential = authorization.partition(" ")
        if (
            not separator or scheme.lower() != "bearer"
            or not credential or credential.strip() != credential
            or re.search(r"\s", credential)
        ):
            return JSONResponse(
                status_code=401,
                content={"error": "workload_authentication_failed"},
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )
        try:
            internal_credential = exchange_service.exchange(credential)
            if not isinstance(internal_credential, str) or not internal_credential.strip():
                raise RuntimeError("Credential exchange returned an invalid result")
        except AuthenticationError:
            return JSONResponse(
                status_code=401,
                content={"error": "workload_authentication_failed"},
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )
        except Exception:
            return JSONResponse(
                status_code=503,
                content={"error": "workload_exchange_unavailable"},
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )
        return JSONResponse(
            status_code=200,
            content={
                "access_token": internal_credential,
                "token_type": "Bearer",
                "expires_in": exchange_service.lifetime_seconds,
            },
            headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
        )

    app.add_api_route(
        "/api/v1/internal/workload-identity/exchange",
        exchange_cloud_run_workload,
        methods=["POST"],
        include_in_schema=False,
    )
