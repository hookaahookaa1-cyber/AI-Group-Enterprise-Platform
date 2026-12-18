"""Pure domain types for sourced counterparty capability assertions.

These immutable records do not provide persistence, authorization, verification,
or a claim that a counterparty currently has the stated capability.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from group_foundation.models import Scope


class CapabilityFamily(StrEnum):
    GOODS_SUPPLY_MANUFACTURE = "goods_supply_manufacture"
    EXPORT_IMPORT_DISTRIBUTION = "export_import_distribution"
    TRANSPORT_FREIGHT = "transport_freight"
    PORT_TERMINAL_OPERATIONS = "port_terminal_operations"
    WAREHOUSING_HANDLING = "warehousing_handling"
    INSPECTION_TESTING = "inspection_testing"


class CapabilityAssessmentState(StrEnum):
    UNASSESSED = "unassessed"
    UNVERIFIED = "unverified"
    CONFLICTING = "conflicting"
    OUTDATED = "outdated"
    REJECTED = "rejected"
    UNKNOWN = "unknown"


class GeographyPrecision(StrEnum):
    COUNTRY = "country"
    REGION = "region"
    PORT = "port"
    SITE = "site"
    ROUTE = "route"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class CapabilityGeography:
    """Geography exactly as supported by the source; never inferred or expanded."""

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
class CapabilityDimension:
    """One source-stated dimension, retaining its original value and measurement basis."""

    key: str
    source_value: str
    unit: str | None = None
    period: str | None = None
    basis: str | None = None
    location: str | None = None
    resource_holder: str | None = None
    conditions: str | None = None

    def __post_init__(self) -> None:
        for name in ("key", "source_value"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("unit", "period", "basis", "location", "resource_holder", "conditions"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty text when provided")


@dataclass(frozen=True, slots=True)
class CounterpartyCapabilityAssertion:
    """A versioned, evidence-linked capability claim attached to an existing party."""

    assertion_id: str
    scope: Scope
    counterparty_id: str
    family: CapabilityFamily
    activity: str
    claim_key: str
    source_wording: str
    evidence_ids: tuple[str, ...]
    dimensions: tuple[CapabilityDimension, ...] = ()
    geography: CapabilityGeography | None = None
    product_service_ref: str | None = None
    assessment_state: CapabilityAssessmentState = CapabilityAssessmentState.UNASSESSED
    version: int = 1
    supersedes_assertion_id: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None

    def __post_init__(self) -> None:
        for name in ("assertion_id", "counterparty_id", "activity", "claim_key", "source_wording"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if (
            not isinstance(self.scope, Scope)
            or not isinstance(self.scope.group_id, str)
            or not self.scope.group_id.strip()
            or not isinstance(self.scope.business_id, str)
            or not self.scope.business_id.strip()
        ):
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.family, CapabilityFamily):
            raise ValueError("family must be a CapabilityFamily")
        if not isinstance(self.assessment_state, CapabilityAssessmentState):
            raise ValueError("assessment_state must be a CapabilityAssessmentState")
        if not isinstance(self.evidence_ids, tuple) or not self.evidence_ids:
            raise ValueError("At least one evidence reference is required")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("evidence_ids must contain non-empty references")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")
        if not isinstance(self.dimensions, tuple) or any(
            not isinstance(item, CapabilityDimension) for item in self.dimensions
        ):
            raise ValueError("dimensions must be a tuple of CapabilityDimension values")
        dimension_keys = tuple(item.key for item in self.dimensions)
        if len(set(dimension_keys)) != len(dimension_keys):
            raise ValueError("dimension keys must be unique within an assertion")
        if self.geography is not None and not isinstance(self.geography, CapabilityGeography):
            raise ValueError("geography must be a CapabilityGeography")
        if self.product_service_ref is not None and (
            not isinstance(self.product_service_ref, str) or not self.product_service_ref.strip()
        ):
            raise ValueError("product_service_ref must be non-empty text when provided")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if self.supersedes_assertion_id is not None:
            if not isinstance(self.supersedes_assertion_id, str) or not self.supersedes_assertion_id.strip():
                raise ValueError("supersedes_assertion_id must be non-empty text when provided")
            if self.supersedes_assertion_id == self.assertion_id:
                raise ValueError("an assertion cannot supersede itself")
        for name in ("effective_from", "effective_to"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty text when provided")
