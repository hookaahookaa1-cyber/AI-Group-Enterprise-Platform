"""Application boundary for Foundation-owned typed audit append."""

from __future__ import annotations

from .errors import AuditAppendNotConfirmedError
from .repository import AuditAppendStatus, AuditEvent, audit_event_content_sha256


_ALLOWED_APPEND_RESULT_CODES = {
    "COMMITTED_INSERTED",
    "ALREADY_COMMITTED",
    "STAGED_IN_CALLER_UNIT_OF_WORK",
    "PREWRITE_VALIDATION_REJECTED",
    "CALLER_TRANSACTION_ACTIVE",
    "EVENT_ID_CONTENT_CONFLICT",
    "COMMIT_OUTCOME_UNKNOWN",
    "LOOKUP_UNAVAILABLE",
    "NOT_AUTHORITATIVE_PRIMARY",
    "ACK_LOSS_CONFIRMED",
}


def append_audit_once_confirmed(
    repository: object, event: AuditEvent, *, allow_staged: bool = False,
) -> None:
    """Require a versioned COMMITTED receipt bound to the exact immutable event.

    The repository adapter owns the append transaction and any exact same-ID
    read-back. This helper never retries with a new event ID.
    """
    append_once = getattr(repository, "append_audit_once", None)
    if not callable(append_once):
        raise AuditAppendNotConfirmedError("Authorization audit append was not confirmed")
    try:
        receipt = append_once(event)
    except Exception as exc:
        raise AuditAppendNotConfirmedError(
            "Authorization audit append was not confirmed"
        ) from exc
    expected_fingerprint = audit_event_content_sha256(event)
    common_valid = (
        getattr(receipt, "schema", None) == "tia.foundation.audit-append.v1"
        and getattr(receipt, "event_id", None) == event.event_id
        and getattr(receipt, "content_sha256", None) == expected_fingerprint
        and getattr(receipt, "result_code", None) in _ALLOWED_APPEND_RESULT_CODES
    )
    if common_valid and getattr(receipt, "status", None) is AuditAppendStatus.COMMITTED:
        return
    staged_valid = (
        common_valid
        and allow_staged
        and getattr(repository, "audit_append_staged_is_atomic", False) is True
        and getattr(receipt, "status", None) is AuditAppendStatus.STAGED
        and getattr(receipt, "result_code", None) == "STAGED_IN_CALLER_UNIT_OF_WORK"
        and isinstance(getattr(receipt, "transaction_ref", None), str)
        and bool(receipt.transaction_ref)
    )
    if not staged_valid:
        raise AuditAppendNotConfirmedError("Authorization audit append was not confirmed")
