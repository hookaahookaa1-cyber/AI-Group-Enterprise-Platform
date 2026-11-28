"""Explicit Group default-country and activity-specific jurisdiction context.

This module records jurisdiction context only. It does not calculate taxes,
determine legal obligations, or infer entity registration, currency or governing law.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import re


DEFAULT_COUNTRY_CODE = "EG"


class JurisdictionContextError(ValueError):
    """Invalid or insufficiently explicit jurisdiction context."""


class CrossBorderReviewStatus(StrEnum):
    NOT_APPLICABLE = "not_applicable"
    PENDING_REVIEW = "pending_review"
    DETERMINED = "determined"


@dataclass(frozen=True, slots=True)
class ActivityJurisdictionContext:
    """Jurisdiction context for one activity or transaction.

    With no cross-border flag, Egypt is always the default and sole context.
    Cross-border context must explicitly include Egypt and at least one other
    country, a connection type and evidence. A determination is separate and
    requires reviewer, decision reference and approval evidence.
    """

    cross_border: bool = False
    country_codes: tuple[str, ...] = (DEFAULT_COUNTRY_CODE,)
    connection_type: str | None = None
    evidence_refs: tuple[str, ...] = ()
    review_status: CrossBorderReviewStatus = CrossBorderReviewStatus.NOT_APPLICABLE
    reviewed_by: str | None = None
    determination_ref: str | None = None
    owner_approval_ref: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "review_status", CrossBorderReviewStatus(self.review_status))
        if not isinstance(self.country_codes, tuple) or not self.country_codes:
            raise JurisdictionContextError("country_codes must be a non-empty tuple")
        if any(not isinstance(code, str) or not re.fullmatch(r"[A-Z]{2}", code) for code in self.country_codes):
            raise JurisdictionContextError("Country codes must be uppercase ISO alpha-2 codes")
        if len(set(self.country_codes)) != len(self.country_codes):
            raise JurisdictionContextError("Country codes must be unique")
        if not isinstance(self.evidence_refs, tuple) or any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise JurisdictionContextError("Evidence references must be non-empty strings")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise JurisdictionContextError("Evidence references must be unique")

        if not self.cross_border:
            if self.country_codes != (DEFAULT_COUNTRY_CODE,):
                raise JurisdictionContextError("Non-cross-border activities must use Egypt (EG) as the sole default country")
            if self.connection_type or self.evidence_refs:
                raise JurisdictionContextError("Cross-border details are not allowed when cross_border is false")
            if self.review_status != CrossBorderReviewStatus.NOT_APPLICABLE:
                raise JurisdictionContextError("Non-cross-border context cannot have a cross-border review status")
            if any((self.reviewed_by, self.determination_ref, self.owner_approval_ref)):
                raise JurisdictionContextError("Non-cross-border context cannot carry cross-border approval")
            return

        if DEFAULT_COUNTRY_CODE not in self.country_codes or len(self.country_codes) < 2:
            raise JurisdictionContextError("Cross-border activities must explicitly include EG and at least one other country")
        if not isinstance(self.connection_type, str) or not self.connection_type.strip():
            raise JurisdictionContextError("Cross-border connection_type is required")
        if not self.evidence_refs:
            raise JurisdictionContextError("Cross-border evidence_refs are required")
        if self.review_status == CrossBorderReviewStatus.NOT_APPLICABLE:
            raise JurisdictionContextError("Cross-border context requires pending_review or determined status")
        if self.review_status == CrossBorderReviewStatus.DETERMINED:
            if not all((self.reviewed_by, self.determination_ref, self.owner_approval_ref)):
                raise JurisdictionContextError("Determined cross-border context requires reviewer, determination and Owner approval evidence")
        elif any((self.reviewed_by, self.determination_ref, self.owner_approval_ref)):
            raise JurisdictionContextError("Pending cross-border review cannot carry determination/approval evidence")

    @classmethod
    def egypt_default(cls) -> "ActivityJurisdictionContext":
        return cls()

    @classmethod
    def cross_border_pending(
        cls, *, country_codes: tuple[str, ...], connection_type: str,
        evidence_refs: tuple[str, ...],
    ) -> "ActivityJurisdictionContext":
        return cls(
            cross_border=True,
            country_codes=country_codes,
            connection_type=connection_type,
            evidence_refs=evidence_refs,
            review_status=CrossBorderReviewStatus.PENDING_REVIEW,
        )

    @classmethod
    def cross_border_determined(
        cls, *, country_codes: tuple[str, ...], connection_type: str,
        evidence_refs: tuple[str, ...], reviewed_by: str,
        determination_ref: str, owner_approval_ref: str,
    ) -> "ActivityJurisdictionContext":
        return cls(
            cross_border=True,
            country_codes=country_codes,
            connection_type=connection_type,
            evidence_refs=evidence_refs,
            review_status=CrossBorderReviewStatus.DETERMINED,
            reviewed_by=reviewed_by,
            determination_ref=determination_ref,
            owner_approval_ref=owner_approval_ref,
        )

    @property
    def is_determined(self) -> bool:
        return (
            not self.cross_border
            or self.review_status == CrossBorderReviewStatus.DETERMINED
        )

    def require_determined(self) -> None:
        if not self.is_determined:
            raise JurisdictionContextError(
                "Cross-border legal/tax determination is pending; jurisdiction-sensitive activation is blocked"
            )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-safe representation for durable repository storage."""
        return {
            "cross_border": self.cross_border,
            "country_codes": list(self.country_codes),
            "connection_type": self.connection_type,
            "evidence_refs": list(self.evidence_refs),
            "review_status": self.review_status.value,
            "reviewed_by": self.reviewed_by,
            "determination_ref": self.determination_ref,
            "owner_approval_ref": self.owner_approval_ref,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object] | None) -> "ActivityJurisdictionContext":
        """Restore a stored context, defaulting legacy records to Egypt."""
        if data is None:
            return cls.egypt_default()
        return cls(
            cross_border=bool(data.get("cross_border", False)),
            country_codes=tuple(data.get("country_codes", (DEFAULT_COUNTRY_CODE,))),
            connection_type=data.get("connection_type"),
            evidence_refs=tuple(data.get("evidence_refs", ())),
            review_status=CrossBorderReviewStatus(data.get("review_status", CrossBorderReviewStatus.NOT_APPLICABLE.value)),
            reviewed_by=data.get("reviewed_by"),
            determination_ref=data.get("determination_ref"),
            owner_approval_ref=data.get("owner_approval_ref"),
        )

    def allows_jurisdiction(self, jurisdiction_code: str) -> bool:
        if not isinstance(jurisdiction_code, str) or not re.fullmatch(r"[A-Z]{2}", jurisdiction_code):
            return False
        return jurisdiction_code in self.country_codes
