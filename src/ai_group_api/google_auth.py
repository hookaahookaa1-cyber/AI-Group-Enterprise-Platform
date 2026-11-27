"""Opt-in Google login HTTP routes; no route is mounted without configuration."""
from __future__ import annotations

from datetime import datetime, timezone
import re

from fastapi.responses import JSONResponse, RedirectResponse

from group_foundation.trusted_identity import AuthenticationError

SESSION_COOKIE_NAME = "__Host-ai_group_session"
CSRF_COOKIE_NAME = "__Host-ai_group_csrf"


def register_google_auth_routes(app, login_service) -> None:
    """Build login routes around an explicitly configured OIDC login service.

    The callback sets only a Secure, HttpOnly, host-only session cookie. No
    protected business endpoints are added here; state-changing authenticated
    endpoints must add CSRF protection before they are introduced.
    """
    if login_service is None:
        raise ValueError("A configured Google OIDC login service is required")
    async def google_login_start():
        started = login_service.start()
        return RedirectResponse(started.authorization_url, status_code=302)

    async def google_login_callback(
        state: str,
        code: str | None = None,
        error: str | None = None,
    ):
        try:
            context = await login_service.complete(
                state=state, code=code, provider_error=error,
            )
            now = int(datetime.now(timezone.utc).timestamp())
            if (
                not isinstance(context.session_id, str)
                or re.fullmatch(r"[a-f0-9]{32}", context.session_id) is None
                or isinstance(context.expires_at, bool)
                or not isinstance(context.expires_at, int)
                or context.expires_at <= now
                or not isinstance(context.csrf_token, str)
                or re.fullmatch(r"[A-Za-z0-9_-]{32,128}", context.csrf_token) is None
            ):
                raise AuthenticationError("Foundation did not issue a valid bounded session")
        except (AuthenticationError, PermissionError, ValueError):
            return JSONResponse(
                status_code=401,
                content={"error": "authentication_failed"},
            )
        except Exception:
            return JSONResponse(
                status_code=503,
                content={"error": "authentication_unavailable"},
            )

        response = JSONResponse(content={"authenticated": True})
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=context.session_id,
            max_age=context.expires_at - now,
            path="/",
            secure=True,
            httponly=True,
            samesite="lax",
        )
        response.set_cookie(
            key=CSRF_COOKIE_NAME,
            value=context.csrf_token,
            max_age=context.expires_at - now,
            path="/",
            secure=True,
            httponly=False,
            samesite="lax",
        )
        return response

    app.add_api_route("/api/v1/auth/google/start", google_login_start, methods=["GET"], include_in_schema=False)
    app.add_api_route("/api/v1/auth/google/callback", google_login_callback, methods=["GET"], include_in_schema=False)
