from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone

_BEARER = re.compile(r"(?i)\\bbearer\\s+[A-Za-z0-9._~+/-]+=*")
_SECRET_FIELD = re.compile(
    r"(?i)\\b(authorization|access_token|refresh_token|api[_-]?key|password|secret)\\b(\\s*[:=]\\s*)([^\\s,;]+)"
)


class SafeJsonFormatter(logging.Formatter):
    """Emit bounded metadata only; never serialize arbitrary LogRecord extras."""

    def format(self, record: logging.LogRecord) -> str:
        message = _BEARER.sub("Bearer [REDACTED]", record.getMessage())
        message = _SECRET_FIELD.sub(r"\\1\\2[REDACTED]", message)
        payload: dict[str, object] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": message[:500],
        }
        event = getattr(record, "event", None)
        if isinstance(event, str) and event:
            payload["event"] = event[:100]
        for field in ("correlation_id", "invocation_id", "outcome"):
            value = getattr(record, field, None)
            if isinstance(value, str) and value and len(value) <= 160:
                payload[field] = value
        for field in ("claimed", "succeeded", "retried", "dead_lettered"):
            value = getattr(record, field, None)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                payload[field] = value
        latency = getattr(record, "latency_ms", None)
        if isinstance(latency, (int, float)) and not isinstance(latency, bool) and latency >= 0:
            payload["latency_ms"] = latency
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_json_logging(level: str = "INFO") -> None:
    normalized = level.upper()
    if normalized not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ValueError("log level must be DEBUG, INFO, WARNING, ERROR or CRITICAL")
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(SafeJsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(normalized)
    access = logging.getLogger("uvicorn.access")
    access.handlers.clear()
    access.propagate = False
    access.disabled = True
