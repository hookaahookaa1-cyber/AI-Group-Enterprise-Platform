from __future__ import annotations

import importlib
from collections.abc import Callable
from typing import Any


class RuntimeConfigurationError(ValueError):
    """Raised when a process cannot be configured safely."""


def load_factory(spec: str | None, *, setting_name: str) -> Callable[[], Any]:
    """Resolve an explicit module:callable factory without a fallback."""
    if not isinstance(spec, str) or not spec.strip():
        raise RuntimeConfigurationError(f"{setting_name} must name an explicit module:callable factory")
    module_name, separator, attribute = spec.partition(":")
    module_parts = module_name.split(".")
    if (
        not separator
        or not module_parts
        or any(not part.isidentifier() for part in module_parts)
        or not attribute
        or not attribute.isidentifier()
    ):
        raise RuntimeConfigurationError(f"{setting_name} must use module:callable syntax")
    try:
        module = importlib.import_module(module_name)
        factory = getattr(module, attribute)
    except Exception as exc:
        raise RuntimeConfigurationError(f"{setting_name} could not be loaded") from exc
    if not callable(factory):
        raise RuntimeConfigurationError(f"{setting_name} must resolve to a callable")
    return factory


def env_int(name: str, raw: str | None, *, default: int, minimum: int, maximum: int) -> int:
    """Parse a bounded integer without leaking the raw environment value."""
    if raw is None or raw == "":
        value = default
    else:
        try:
            value = int(raw)
        except (TypeError, ValueError) as exc:
            raise RuntimeConfigurationError(f"{name} must be an integer") from exc
    if isinstance(value, bool) or not minimum <= value <= maximum:
        raise RuntimeConfigurationError(f"{name} must be between {minimum} and {maximum}")
    return value


def env_float(name: str, raw: str | None, *, default: float, minimum: float, maximum: float) -> float:
    """Parse a bounded float without leaking the raw environment value."""
    if raw is None or raw == "":
        value = default
    else:
        try:
            value = float(raw)
        except (TypeError, ValueError) as exc:
            raise RuntimeConfigurationError(f"{name} must be numeric") from exc
    if not minimum <= value <= maximum:
        raise RuntimeConfigurationError(f"{name} must be between {minimum} and {maximum}")
    return value
