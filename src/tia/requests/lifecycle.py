"""Pure lifecycle and completeness rules for TIA trade requests."""

from __future__ import annotations

from dataclasses import replace

from .models import (
    RequestCompleteness,
    TradeRequest,
    TradeRequestStatus,
)


class TradeRequestValidationError(ValueError):
    """Raised when a trade request cannot enter the requested lifecycle state."""


class TradeRequestLifecycle:
    _TRANSITIONS = {
        TradeRequestStatus.DRAFT: {
            TradeRequestStatus.INCOMPLETE,
            TradeRequestStatus.READY_FOR_DISCOVERY,
            TradeRequestStatus.CLOSED,
        },
        TradeRequestStatus.INCOMPLETE: {
            TradeRequestStatus.DRAFT,
            TradeRequestStatus.READY_FOR_DISCOVERY,
            TradeRequestStatus.CLOSED,
        },
        TradeRequestStatus.READY_FOR_DISCOVERY: {
            TradeRequestStatus.IN_DISCOVERY,
            TradeRequestStatus.ON_HOLD,
            TradeRequestStatus.CLOSED,
        },
        TradeRequestStatus.IN_DISCOVERY: {
            TradeRequestStatus.ON_HOLD,
            TradeRequestStatus.CLOSED,
        },
        TradeRequestStatus.ON_HOLD: {
            TradeRequestStatus.DRAFT,
            TradeRequestStatus.READY_FOR_DISCOVERY,
            TradeRequestStatus.IN_DISCOVERY,
            TradeRequestStatus.CLOSED,
        },
        TradeRequestStatus.CLOSED: set(),
    }

    @staticmethod
    def assess(request: TradeRequest) -> RequestCompleteness:
        missing: list[str] = []
        if not request.target_countries:
            missing.append("target_countries")
        if request.annual_quantity_tonnes is None:
            missing.append("annual_quantity_tonnes")
        return RequestCompleteness(
            missing_fields=tuple(missing),
            open_questions=request.open_questions,
        )

    @classmethod
    def transition(
        cls,
        request: TradeRequest,
        *,
        target: TradeRequestStatus | str,
        actor_id: str,
        occurred_at: str,
    ) -> TradeRequest:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise TradeRequestValidationError("A trusted actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise TradeRequestValidationError("A transition timestamp is required")
        try:
            target_status = TradeRequestStatus(target)
        except (TypeError, ValueError) as exc:
            raise TradeRequestValidationError("Unknown trade request status") from exc
        current = TradeRequestStatus(request.status)
        if target_status not in cls._TRANSITIONS[current]:
            raise TradeRequestValidationError(
                f"Invalid trade request transition: {current.value} -> {target_status.value}"
            )
        completeness = cls.assess(request)
        if target_status in {
            TradeRequestStatus.READY_FOR_DISCOVERY,
            TradeRequestStatus.IN_DISCOVERY,
        } and not completeness.is_searchable:
            raise TradeRequestValidationError(
                "Trade request is missing mandatory discovery fields: "
                + ", ".join(completeness.missing_fields)
            )
        return replace(
            request,
            status=target_status,
            version=request.version + 1,
            updated_at=occurred_at,
            completeness=completeness,
        )
