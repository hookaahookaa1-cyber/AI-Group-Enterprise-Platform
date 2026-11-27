"""FastAPI dependencies for Foundation-backed browser sessions and CSRF."""
from __future__ import annotations

import hmac

from fastapi import Depends, HTTPException, Request

from .google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME


def get_trusted_context(request: Request):
    foundation = getattr(request.app.state, "foundation_application", None)
    if foundation is None:
        raise HTTPException(status_code=503, detail="identity_unavailable")
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_id:
        raise HTTPException(status_code=401, detail="authentication_required")
    try:
        context = foundation.resume_session(session_id)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="authentication_required") from exc
    request.state.trusted_context = context
    return context


def require_csrf(request: Request, context=Depends(get_trusted_context)):
    """Require a matching CSRF cookie/header and its session-stored digest."""
    if request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
        header_token = request.headers.get("x-csrf-token")
        if (
            not isinstance(cookie_token, str)
            or not cookie_token
            or not isinstance(header_token, str)
            or not hmac.compare_digest(cookie_token, header_token)
        ):
            raise HTTPException(status_code=403, detail="csrf_validation_failed")
        foundation = request.app.state.foundation_application
        if context.session_id is None or not foundation.verify_csrf_token(context.session_id, cookie_token):
            raise HTTPException(status_code=403, detail="csrf_validation_failed")
    return context
