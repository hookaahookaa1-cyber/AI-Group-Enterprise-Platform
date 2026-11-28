"""Provider-neutral contract for independently anchoring Group Tool audit chains."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext


@dataclass(frozen=True, slots=True)
class AuditChainAnchor:
    sequence: int
    event_hash: str
    anchored_at: datetime
    anchor_ref: str

    def __post_init__(self):
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("anchor sequence must be a positive integer")
        if not isinstance(self.event_hash, str) or re.fullmatch(r"[a-f0-9]{64}", self.event_hash) is None:
            raise ValueError("anchor event_hash must be a lowercase SHA-256 digest")
        if not isinstance(self.anchored_at, datetime) or self.anchored_at.tzinfo is None or self.anchored_at.utcoffset() is None:
            raise ValueError("anchor timestamp must be timezone-aware")
        if not isinstance(self.anchor_ref, str) or not self.anchor_ref.strip():
            raise ValueError("anchor_ref is required")


class AuditAnchorStore(Protocol):
    """Independent store contract; production implementation must be outside the audit DB."""

    def read_latest_anchor(self) -> AuditChainAnchor | None:
        ...

    def compare_and_set_anchor(
        self, *, expected_sequence: int | None, anchor: AuditChainAnchor,
    ) -> bool:
        """Atomically replace the anchor only if its current sequence matches."""
        ...


@dataclass(frozen=True, slots=True)
class AuditAnchorVerification:
    valid: bool
    anchored: bool
    anchor_sequence: int | None
    current_sequence: int
    unanchored_events: int
    reason_code: str | None


class AuditAnchorError(RuntimeError):
    pass


class AuditAnchorConflict(AuditAnchorError):
    pass


class AuditChainAnchorCoordinator:
    """Coordinates a verified local chain with an independently controlled anchor port."""

    def __init__(
        self, audit_sink, anchor_store: AuditAnchorStore, context_verifier, authorizer, *,
        group_id: str, anchor_permission: str = "group.tool.audit.anchor",
        verify_permission: str = "group.tool.audit.integrity.read", clock=None,
    ) -> None:
        if audit_sink is None or not callable(getattr(audit_sink, "verify_chain", None)):
            raise ValueError("a Group Tool audit sink is required")
        if not callable(getattr(audit_sink, "chain_head", None)) or not callable(getattr(audit_sink, "hash_at", None)):
            raise ValueError("audit sink must expose chain_head and hash_at")
        if anchor_store is None or not callable(getattr(anchor_store, "compare_and_set_anchor", None)):
            raise ValueError("an independent audit anchor store is required")
        if context_verifier is None or not callable(getattr(context_verifier, "verify", None)):
            raise ValueError("a Foundation trusted-context verifier is required")
        if authorizer is None or not callable(getattr(authorizer, "require_scope", None)):
            raise ValueError("a Foundation scope authorizer is required")
        if not isinstance(group_id, str) or not group_id.strip():
            raise ValueError("group_id is required")
        self.audit_sink = audit_sink
        self.anchor_store = anchor_store
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.group_id = group_id
        self.anchor_permission = anchor_permission
        self.verify_permission = verify_permission
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def _authorize(self, context: TrustedRequestContext, permission: str) -> None:
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("A Foundation trusted request context is required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise PermissionError("Foundation verifier returned an invalid principal")
        self.authorizer.require_scope(
            trusted.principal.employee_id, permission, Scope(self.group_id),
        )

    def anchor_current(self, context: TrustedRequestContext) -> AuditChainAnchor:
        self._authorize(context, self.anchor_permission)
        integrity = self.audit_sink.verify_chain()
        if not integrity.valid:
            raise AuditAnchorError("Local audit chain integrity verification failed")
        sequence, event_hash = self.audit_sink.chain_head()
        if sequence < 1 or not event_hash:
            raise AuditAnchorError("An empty audit chain cannot be anchored")
        previous = self.anchor_store.read_latest_anchor()
        if previous is not None:
            if self.audit_sink.hash_at(previous.sequence) != previous.event_hash:
                raise AuditAnchorError("Local audit chain does not match the previous independent anchor")
            if sequence < previous.sequence:
                raise AuditAnchorError("Local audit chain is behind the previous independent anchor")
            if sequence == previous.sequence:
                return previous
        anchored_at = self.clock()
        if not isinstance(anchored_at, datetime) or anchored_at.tzinfo is None or anchored_at.utcoffset() is None:
            raise ValueError("anchor clock must return a timezone-aware datetime")
        anchor = AuditChainAnchor(
            sequence=sequence, event_hash=event_hash,
            anchored_at=anchored_at.astimezone(timezone.utc), anchor_ref=uuid4().hex,
        )
        expected = previous.sequence if previous is not None else None
        if not self.anchor_store.compare_and_set_anchor(
            expected_sequence=expected, anchor=anchor,
        ):
            raise AuditAnchorConflict("Independent anchor changed concurrently; retry after rereading")
        return anchor

    def verify(self, context: TrustedRequestContext) -> AuditAnchorVerification:
        self._authorize(context, self.verify_permission)
        integrity = self.audit_sink.verify_chain()
        current_sequence, _ = self.audit_sink.chain_head()
        anchor = self.anchor_store.read_latest_anchor()
        if not integrity.valid:
            return AuditAnchorVerification(
                False, anchor is not None, anchor.sequence if anchor else None,
                current_sequence, max(0, current_sequence - (anchor.sequence if anchor else 0)),
                "AUDIT_CHAIN_INVALID",
            )
        if anchor is None:
            return AuditAnchorVerification(
                False, False, None, current_sequence, current_sequence,
                "AUDIT_CHAIN_NOT_ANCHORED",
            )
        if anchor.sequence > current_sequence or self.audit_sink.hash_at(anchor.sequence) != anchor.event_hash:
            return AuditAnchorVerification(
                False, True, anchor.sequence, current_sequence, 0,
                "AUDIT_ANCHOR_MISMATCH",
            )
        unanchored = current_sequence - anchor.sequence
        return AuditAnchorVerification(
            True, True, anchor.sequence, current_sequence, unanchored,
            "AUDIT_EVENTS_UNANCHORED" if unanchored else None,
        )
