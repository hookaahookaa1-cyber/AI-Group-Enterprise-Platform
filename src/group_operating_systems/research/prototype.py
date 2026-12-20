"""Non-persistent AD-044 prototype identity and definition record.

A prototype is distinct from its evaluation and from an approved product/service.
This reference model does not execute, deploy, adopt or authorize a prototype.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from group_foundation.models import Scope
from .experimentation import ExperimentEnvironment, _identifier, _references, _text, _utc


class PrototypeStatus(StrEnum):
    DRAFT = "draft"
    READY_FOR_EVALUATION = "ready_for_evaluation"


@dataclass(frozen=True, slots=True)
class PrototypeRecord:
    """Immutable identity/definition of a bounded prototype under evaluation."""

    prototype_id: str
    prototype_version: str
    scope: Scope
    title: str
    intended_user_or_need: str
    design_summary: str
    constraints: str
    environment: ExperimentEnvironment
    evidence_refs: tuple[str, ...]
    prepared_by: str
    created_at: datetime
    status: PrototypeStatus = PrototypeStatus.DRAFT
    version: int = 1
    originating_poc_id: str | None = None
    related_research_project_id: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("prototype_id", "prototype_version", "prepared_by"):
            _identifier(getattr(self, field_name), field_name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for field_name in ("title", "intended_user_or_need", "design_summary", "constraints"):
            _text(getattr(self, field_name), field_name)
        object.__setattr__(self, "environment", ExperimentEnvironment(self.environment))
        if self.environment not in {
            ExperimentEnvironment.SYNTHETIC,
            ExperimentEnvironment.ISOLATED_NON_PRODUCTION,
        }:
            raise ValueError("Prototype records are limited to synthetic or isolated non-production environments")
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))
        object.__setattr__(self, "created_at", _utc(self.created_at, "created_at"))
        object.__setattr__(self, "status", PrototypeStatus(self.status))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Prototype record version must be a positive integer")
        if self.originating_poc_id is not None:
            _identifier(self.originating_poc_id, "originating_poc_id")
        if self.related_research_project_id is not None:
            _identifier(self.related_research_project_id, "related_research_project_id")

    @property
    def production_readiness_proven(self) -> bool:
        return False

    @property
    def approved_product_or_service(self) -> bool:
        return False
