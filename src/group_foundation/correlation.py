"""Correlation context shared by audit events within one business operation."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from uuid import uuid4
from typing import Iterator

_current_correlation_id: ContextVar[str | None] = ContextVar(
    "tia_correlation_id", default=None
)


def current_correlation_id() -> str:
    """Return the active operation ID, or a fresh ID outside an explicit context."""
    return _current_correlation_id.get() or uuid4().hex


@contextmanager
def correlation_context(correlation_id: str | None = None) -> Iterator[str]:
    """Bind one correlation ID to all audit events created in this context.

    ContextVar keeps concurrent async/task contexts isolated. Callers may pass
    an upstream request/message ID or let the context generate one.
    """
    value = correlation_id or uuid4().hex
    if not value.strip():
        raise ValueError("Correlation ID cannot be blank")
    token = _current_correlation_id.set(value)
    try:
        yield value
    finally:
        _current_correlation_id.reset(token)
