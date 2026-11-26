"""Correlation context shared by audit events within one business operation."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator
from uuid import uuid4

_current_correlation_id: ContextVar[str | None] = ContextVar(
    "tia_correlation_id", default=None
)


def current_correlation_id() -> str:
    """Return the active operation ID, or a fresh ID outside an explicit context."""
    return _current_correlation_id.get() or uuid4().hex


@contextmanager
def correlation_context(correlation_id: str | None = None) -> Iterator[str]:
    """Bind one correlation ID to all audit events created in this context."""
    value = correlation_id if correlation_id is not None else uuid4().hex
    if not value.strip():
        raise ValueError("Correlation ID cannot be blank")
    token = _current_correlation_id.set(value)
    try:
        yield value
    finally:
        _current_correlation_id.reset(token)
