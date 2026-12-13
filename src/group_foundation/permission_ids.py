"""Shared bounded grammar for Foundation permission identifiers."""

from __future__ import annotations

import re

MAX_PERMISSION_ID_UTF8_BYTES = 128
_PERMISSION_SEGMENT_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
_PERMISSION_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*(?:[.:][A-Za-z0-9][A-Za-z0-9_-]*)*")


def is_valid_permission_segment(value: object) -> bool:
    """Return whether value is one unseparated identifier segment."""
    if not isinstance(value, str):
        return False
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return bool(encoded) and _PERMISSION_SEGMENT_PATTERN.fullmatch(value) is not None


def is_valid_permission_id(value: object) -> bool:
    """Return whether value exactly satisfies D04-W1-EC02-002."""
    if not isinstance(value, str):
        return False
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    if not 1 <= len(encoded) <= MAX_PERMISSION_ID_UTF8_BYTES:
        return False
    return _PERMISSION_ID_PATTERN.fullmatch(value) is not None
