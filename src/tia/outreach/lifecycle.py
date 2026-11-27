"""RFQ draft lifecycle; approval decisions remain in the Group Foundation."""

from __future__ import annotations

from dataclasses import replace

from .models import RFQDraft, RFQStatus


class RFQValidationError(ValueError):
    pass


class RFQDraftLifecycle:
    _TRANSITIONS = {
        RFQStatus.DRAFT: {RFQStatus.READY_FOR_APPROVAL, RFQStatus.CANCELLED},
        RFQStatus.READY_FOR_APPROVAL: {RFQStatus.DRAFT, RFQStatus.REJECTED, RFQStatus.CANCELLED},
        RFQStatus.REJECTED: {RFQStatus.DRAFT, RFQStatus.CANCELLED},
        RFQStatus.CANCELLED: set(),
    }

    @classmethod
    def transition(
        cls, rfq: RFQDraft, *, target: RFQStatus | str,
        actor_id: str, occurred_at: str,
        approval_request_id: str | None = None,
    ) -> RFQDraft:
        if not isinstance(rfq, RFQDraft):
            raise TypeError("rfq must be an RFQDraft")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise RFQValidationError("A trusted actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise RFQValidationError("A transition timestamp is required")
        try:
            target_status = RFQStatus(target)
        except (TypeError, ValueError) as exc:
            raise RFQValidationError("Unknown RFQ status") from exc
        if target_status not in cls._TRANSITIONS[rfq.status]:
            raise RFQValidationError(
                f"Invalid RFQ transition: {rfq.status.value} -> {target_status.value}"
            )
        if target_status == RFQStatus.READY_FOR_APPROVAL:
            if not approval_request_id or not approval_request_id.strip():
                raise RFQValidationError("A Foundation approval request reference is required")
        elif approval_request_id is not None:
            raise RFQValidationError("Approval request reference is only set when submitting for approval")
        return replace(
            rfq,
            status=target_status,
            approval_request_id=approval_request_id,
            version=rfq.version + 1,
            updated_at=occurred_at,
        )
