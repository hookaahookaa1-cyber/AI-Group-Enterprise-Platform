"""Portable API process entrypoint.

No module-level default ASGI app is used. The deployment must name an explicit
factory that composes the approved services and returns an ASGI application.
"""
from __future__ import annotations

import os
from typing import Any

from ai_group_platform.runtime_entrypoints import RuntimeConfigurationError, env_int, load_factory
from ai_group_platform.structured_logging import configure_json_logging


def build_configured_app() -> Any:
    factory = load_factory(os.environ.get("AI_GROUP_API_FACTORY"), setting_name="AI_GROUP_API_FACTORY")
    app = factory()
    if not callable(app):
        raise RuntimeConfigurationError("AI_GROUP_API_FACTORY must return an ASGI application")
    return app


def graceful_shutdown_seconds() -> int:
    """Stay within Cloud Run's 10-second SIGTERM grace period."""
    return env_int(
        "AI_GROUP_API_GRACEFUL_SHUTDOWN_SECONDS",
        os.environ.get("AI_GROUP_API_GRACEFUL_SHUTDOWN_SECONDS"),
        default=8, minimum=1, maximum=9,
    )


def main() -> int:
    configure_json_logging(os.environ.get("AI_GROUP_LOG_LEVEL", "INFO"))
    try:
        import uvicorn
    except ImportError as exc:
        raise RuntimeConfigurationError("Install the server extra to run the API process") from exc
    app = build_configured_app()
    host = os.environ.get("AI_GROUP_API_HOST", "0.0.0.0")
    if not host.strip():
        raise RuntimeConfigurationError("AI_GROUP_API_HOST must be non-empty")
    raw_port = os.environ.get("AI_GROUP_API_PORT", os.environ.get("PORT"))
    port = env_int("AI_GROUP_API_PORT", raw_port, default=8080, minimum=1, maximum=65535)
    graceful = graceful_shutdown_seconds()
    uvicorn.run(
        app, host=host, port=port, access_log=False, log_config=None,
        timeout_graceful_shutdown=graceful,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
