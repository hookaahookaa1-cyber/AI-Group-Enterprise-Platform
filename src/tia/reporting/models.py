"""Structured TIA commercial intelligence report records."""

from __future__ import annotations

from dataclasses import dataclass

from group_foundation.models import Scope


@dataclass(frozen=True, slots=True)
class ReportSection:
    heading: str
    body: str
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.heading, str) or not self.heading.strip():
            raise ValueError("section heading is required")
        if not isinstance(self.body, str):
            raise ValueError("section body must be text")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("section evidence IDs must be non-empty")


@dataclass(frozen=True, slots=True)
class TIAReport:
    report_id: str
    request_id: str
    scope: Scope
    generated_by: str
    generated_at: str
    title: str
    sections: tuple[ReportSection, ...]
    counterparty_ids: tuple[str, ...]
    discovery_candidate_ids: tuple[str, ...]
    rfq_ids: tuple[str, ...]
    offer_ids: tuple[str, ...]
    verification_check_ids: tuple[str, ...]
    analysis_ids: tuple[str, ...]
    risk_review_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    open_items: tuple[str, ...]
    limitations: tuple[str, ...]
    markdown: str

    def __post_init__(self) -> None:
        for name in ("report_id", "request_id", "generated_by", "generated_at", "title", "markdown"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not self.sections or any(not isinstance(item, ReportSection) for item in self.sections):
            raise ValueError("At least one valid report section is required")
        for name in (
            "counterparty_ids", "discovery_candidate_ids", "rfq_ids", "offer_ids",
            "verification_check_ids", "analysis_ids", "risk_review_ids", "evidence_ids",
            "open_items", "limitations",
        ):
            values = getattr(self, name)
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} entries must be non-empty")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} entries must be unique")
