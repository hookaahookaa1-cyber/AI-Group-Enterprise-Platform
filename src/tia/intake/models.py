"""Pure domain types for capability-led TIA research intake.

A TIAIntakeSignal is a sourced research lead, not a TradeRequest or D07
OpportunityRecord. This module intentionally contains no persistence or API.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from group_foundation.models import Scope
from tia.capabilities.models import GeographyPrecision


class IntakeSignalKind(StrEnum):
    CAPABILITY = "capability"
    MARKET_GAP = "market_gap"
    SERVICE_GAP = "service_gap"


class IntakeOriginKind(StrEnum):
    PUBLIC_SOURCE = "public_source"
    DIRECT_COUNTERPARTY = "direct_counterparty"
    INTERNAL_RESEARCH = "internal_research"
    OWNER_SUPPLIED = "owner_supplied"


class IntakeSignalStatus(StrEnum):
    RECEIVED = "received"
    TRIAGE = "triage"
    RESEARCH = "research"
    EVIDENCE_REVIEW = "evidence_review"
    PARKED = "parked"
    READY_FOR_D07_REVIEW = "ready_for_d07_review"
    REJECTED = "rejected"
    CLOSED_NO_ACTION = "closed_no_action"


class HypothesisKind(StrEnum):
    BUYER_SEGMENT = "buyer_segment"
    CUSTOMER_PROBLEM = "customer_problem"
    DEMAND = "demand"
    QUANTITY = "quantity"
    PRICE = "price"
    SOLUTION = "solution"
    OTHER = "other"


def _validate_offset_timestamp(value: str, field_name: str) -> None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field_name} must include an explicit UTC offset")


@dataclass(frozen=True, slots=True)
class IntakeGeography:
    """Source-precision geography; a country is not expanded into ports or routes."""

    value: str | None
    precision: GeographyPrecision

    def __post_init__(self) -> None:
        if not isinstance(self.precision, GeographyPrecision):
            raise ValueError("precision must be a GeographyPrecision")
        if self.precision == GeographyPrecision.UNKNOWN:
            if self.value is not None:
                raise ValueError("unknown geography must not carry an inferred value")
        elif not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("a source-stated geography value is required for known precision")


@dataclass(frozen=True, slots=True)
class SignalHypothesis:
    hypothesis_id: str
    kind: HypothesisKind
    statement: str
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("hypothesis_id", "statement"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.kind, HypothesisKind):
            raise ValueError("kind must be a HypothesisKind")
        if not isinstance(self.evidence_ids, tuple):
            raise ValueError("evidence_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("evidence_ids must contain non-empty references")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")


@dataclass(frozen=True, slots=True)
class TIAIntakeSignal:
    """Sourced capability/market research lead with no synthetic buyer-demand fields."""

    signal_id: str
    scope: Scope
    kind: IntakeSignalKind
    origin_kind: IntakeOriginKind
    origin_reference: str
    title: str
    statement: str
    captured_by: str
    captured_at: str
    source_evidence_ids: tuple[str, ...] = ()
    counterparty_ids: tuple[str, ...] = ()
    capability_assertion_ids: tuple[str, ...] = ()
    product_service_refs: tuple[str, ...] = ()
    geography: IntakeGeography | None = None
    hypotheses: tuple[SignalHypothesis, ...] = ()
    status: IntakeSignalStatus = IntakeSignalStatus.RECEIVED
    version: int = 1

    def __post_init__(self) -> None:
        for name in (
            "signal_id", "origin_reference", "title", "statement", "captured_by", "captured_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        _validate_offset_timestamp(self.captured_at, "captured_at")
        if (
            not isinstance(self.scope, Scope)
            or not isinstance(self.scope.group_id, str)
            or not self.scope.group_id.strip()
            or not isinstance(self.scope.business_id, str)
            or not self.scope.business_id.strip()
        ):
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.kind, IntakeSignalKind):
            raise ValueError("kind must be an IntakeSignalKind")
        if not isinstance(self.origin_kind, IntakeOriginKind):
            raise ValueError("origin_kind must be an IntakeOriginKind")
        if self.origin_kind in {IntakeOriginKind.PUBLIC_SOURCE, IntakeOriginKind.DIRECT_COUNTERPARTY}:
            if not self.source_evidence_ids:
                raise ValueError("external-source intake requires at least one evidence reference")
        if self.origin_kind == IntakeOriginKind.DIRECT_COUNTERPARTY and not self.counterparty_ids:
            raise ValueError("direct-counterparty intake requires an explicit counterparty reference")
        for name in (
            "source_evidence_ids", "counterparty_ids",
            "capability_assertion_ids", "product_service_refs",
        ):
            values = getattr(self, name)
            if not isinstance(values, tuple):
                raise ValueError(f"{name} must be a tuple")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} must contain non-empty references")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must be unique")
        if not isinstance(self.hypotheses, tuple) or any(
            not isinstance(item, SignalHypothesis) for item in self.hypotheses
        ):
            raise ValueError("hypotheses must be a tuple of SignalHypothesis values")
        hypothesis_ids = tuple(item.hypothesis_id for item in self.hypotheses)
        if len(set(hypothesis_ids)) != len(hypothesis_ids):
            raise ValueError("hypothesis IDs must be unique")
        source_evidence = set(self.source_evidence_ids)
        for hypothesis in self.hypotheses:
            if not set(hypothesis.evidence_ids).issubset(source_evidence):
                raise ValueError("hypothesis evidence must be included in the signal source evidence references")
        if self.geography is not None and not isinstance(self.geography, IntakeGeography):
            raise ValueError("geography must be an IntakeGeography")
        if not isinstance(self.status, IntakeSignalStatus):
            raise ValueError("status must be an IntakeSignalStatus")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
