"""Typed Foundation audit sink for the bounded D03 coverage-read action."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone
from typing import Callable
from uuid import uuid4

from group_foundation.repository import (
    AuditAppendReceipt,
    AuditAppendStatus,
    AuditEvent,
    audit_event_content_sha256,
)


_EVENT_ID = re.compile(r"research-coverage-read:[0-9a-f]{32}")
_QUERY_FINGERPRINT = re.compile(r"[0-9a-f]{64}")


def _bounded_text(value: object, maximum_utf8_bytes: int) -> bool:
    if not isinstance(value, str) or value != value.strip():
        return False
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return (
        1 <= len(encoded) <= maximum_utf8_bytes
        and all(unicodedata.category(character) != "Cc" for character in value)
    )


def _is_valid_coverage_read_event(event: AuditEvent) -> bool:
    if not isinstance(event, AuditEvent):
        return False
    if not _bounded_text(event.event_id, 128) or not _EVENT_ID.fullmatch(event.event_id):
        return False
    if not _bounded_text(event.actor_id, 128):
        return False
    if event.action != "research.source.coverage.read":
        return False
    if event.resource_type != "research_source_coverage_collection":
        return False
    if not isinstance(event.resource_id, str) or not _QUERY_FINGERPRINT.fullmatch(event.resource_id):
        return False
    if not _bounded_text(event.scope_key, 137) or not event.scope_key.startswith("business:"):
        return False
    if not isinstance(event.outcome, str) or event.outcome not in {
        "complete", "incomplete", "denied", "not_found", "unknown",
    }:
        return False
    if event.reason != "":
        return False
    if not _bounded_text(event.correlation_id, 128):
        return False
    if not _bounded_text(event.occurred_at, 64):
        return False
    try:
        occurred_at = datetime.fromisoformat(event.occurred_at.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    return occurred_at.tzinfo is not None and occurred_at.utcoffset() == timezone.utc.utcoffset(occurred_at)


class ResearchCoverageAuditSink:
    """Append one EC-05 read event and accept only an exact committed receipt."""

    def __init__(self, foundation_audit_repository, *, clock: Callable[[], str]) -> None:
        if not callable(getattr(foundation_audit_repository, "append_audit_once", None)):
            raise TypeError("Foundation typed append_audit_once repository is required")
        if not callable(clock):
            raise TypeError("UTC clock is required")
        self._repository = foundation_audit_repository
        self._clock = clock

    def record_coverage_read(
        self, *, trusted, scope, query_fingerprint: str, outcome: str, correlation_id: str,
    ) -> bool:
        if not (
            getattr(scope, "group_id", None)
            and getattr(scope, "company_id", None)
            and getattr(scope, "business_id", None)
        ):
            return False
        event = AuditEvent(
            event_id=f"research-coverage-read:{uuid4().hex}",
            actor_id=trusted.principal.employee_id,
            action="research.source.coverage.read",
            resource_type="research_source_coverage_collection",
            resource_id=query_fingerprint,
            scope_key=f"business:{scope.business_id}",
            outcome=getattr(outcome, "value", outcome),
            reason="",
            occurred_at=self._clock(),
            correlation_id=correlation_id,
        )
        if not _is_valid_coverage_read_event(event):
            return False
        expected_fingerprint = audit_event_content_sha256(event)
        try:
            receipt = self._repository.append_audit_once(event)
        except Exception:
            return False
        return (
            isinstance(receipt, AuditAppendReceipt)
            and receipt.status is AuditAppendStatus.COMMITTED
            and receipt.event_id == event.event_id
            and receipt.content_sha256 == expected_fingerprint
        )
