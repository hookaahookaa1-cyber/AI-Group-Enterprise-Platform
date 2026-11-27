"""Safe request correlation propagation for the HTTP adapter."""
from __future__ import annotations

import re
from uuid import uuid4

from group_foundation.correlation import correlation_context

_CORRELATION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_HEADER = b"x-correlation-id"


class CorrelationIdMiddleware:
    """Propagate a bounded correlation ID without trusting arbitrary header text."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        supplied = next(
            (value.decode("latin-1") for key, value in scope.get("headers", ()) if key.lower() == _HEADER),
            "",
        )
        correlation_id = supplied if _CORRELATION_ID.fullmatch(supplied) else uuid4().hex
        state = scope.setdefault("state", {})
        state["correlation_id"] = correlation_id

        async def send_with_correlation(message):
            if message.get("type") == "http.response.start":
                headers = [
                    (key, value)
                    for key, value in message.get("headers", ())
                    if key.lower() != _HEADER
                ]
                headers.append((_HEADER, correlation_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        with correlation_context(correlation_id):
            await self.app(scope, receive, send_with_correlation)
