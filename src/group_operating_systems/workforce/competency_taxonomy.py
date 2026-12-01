"""Governed, versioned competency taxonomy contracts for D09.

This module deliberately ships no competency seeds: taxonomy content requires
separate domain-owner review and approval. Existing free-text IDs are not
silently promoted or synonym-mapped.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class TaxonomyStatus(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    RETIRED = "retired"


def _text(value: str, name: str, *, limit: int = 512) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError(f"{name} must be non-empty text <= {limit} characters")
    return value.strip()


def _approval_metadata(approved_by: str | None, approved_at: str | None, evidence_ref: str | None) -> None:
    if not all((approved_by, approved_at, evidence_ref)):
        raise ValueError("Approval requires approver, timestamp and evidence")
    timestamp = _text(approved_at, "approved_at")
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("approved_at must be ISO-8601") from exc
    if parsed.tzinfo is None:
        raise ValueError("approved_at must include a timezone")
    if not _text(evidence_ref, "approval_evidence_ref").startswith("evidence://"):
        raise ValueError("approval_evidence_ref must use a registered evidence:// reference")


@dataclass(frozen=True, slots=True)
class CompetencyDefinition:
    competency_id: str
    taxonomy_id: str
    taxonomy_version: str
    name: str
    family: str
    definition: str
    evidence_criteria: tuple[str, ...]
    owner_department_id: str
    status: TaxonomyStatus = TaxonomyStatus.DRAFT
    approved_by: str | None = None
    approved_at: str | None = None
    approval_evidence_ref: str | None = None

    def __post_init__(self) -> None:
        for field in (
            "competency_id", "taxonomy_id", "taxonomy_version", "name",
            "family", "definition", "owner_department_id",
        ):
            object.__setattr__(self, field, _text(getattr(self, field), field))
        object.__setattr__(self, "status", TaxonomyStatus(self.status))
        if not isinstance(self.evidence_criteria, tuple) or not self.evidence_criteria:
            raise ValueError("evidence_criteria must be a non-empty tuple")
        criteria = tuple(_text(item, "evidence_criteria", limit=2000) for item in self.evidence_criteria)
        if len(set(criteria)) != len(criteria):
            raise ValueError("evidence_criteria must be unique")
        object.__setattr__(self, "evidence_criteria", criteria)
        for field in ("approved_by", "approved_at", "approval_evidence_ref"):
            value = getattr(self, field)
            if value is not None:
                object.__setattr__(self, field, _text(value, field))
        if self.status == TaxonomyStatus.APPROVED:
            _approval_metadata(self.approved_by, self.approved_at, self.approval_evidence_ref)


@dataclass(frozen=True, slots=True)
class CompetencyAlias:
    alias_id: str
    taxonomy_id: str
    taxonomy_version: str
    canonical_competency_id: str
    source_system: str
    source_value: str
    status: TaxonomyStatus = TaxonomyStatus.DRAFT
    approved_by: str | None = None
    approved_at: str | None = None
    approval_evidence_ref: str | None = None

    def __post_init__(self) -> None:
        for field in (
            "alias_id", "taxonomy_id", "taxonomy_version", "canonical_competency_id",
            "source_system", "source_value",
        ):
            object.__setattr__(self, field, _text(getattr(self, field), field))
        object.__setattr__(self, "status", TaxonomyStatus(self.status))
        for field in ("approved_by", "approved_at", "approval_evidence_ref"):
            value = getattr(self, field)
            if value is not None:
                object.__setattr__(self, field, _text(value, field))
        if self.status == TaxonomyStatus.APPROVED:
            _approval_metadata(self.approved_by, self.approved_at, self.approval_evidence_ref)


@dataclass(frozen=True, slots=True)
class CompetencyTaxonomy:
    taxonomy_id: str
    version: str
    owner_department_id: str
    definitions: tuple[CompetencyDefinition, ...]
    aliases: tuple[CompetencyAlias, ...] = ()
    status: TaxonomyStatus = TaxonomyStatus.DRAFT
    approved_by: str | None = None
    approved_at: str | None = None
    approval_evidence_ref: str | None = None

    def __post_init__(self) -> None:
        for field in ("taxonomy_id", "version", "owner_department_id"):
            object.__setattr__(self, field, _text(getattr(self, field), field))
        object.__setattr__(self, "status", TaxonomyStatus(self.status))
        if not isinstance(self.definitions, tuple) or any(
            not isinstance(item, CompetencyDefinition) for item in self.definitions
        ):
            raise TypeError("definitions must be a tuple of CompetencyDefinition")
        if not isinstance(self.aliases, tuple) or any(
            not isinstance(item, CompetencyAlias) for item in self.aliases
        ):
            raise TypeError("aliases must be a tuple of CompetencyAlias")
        ids = [item.competency_id for item in self.definitions]
        if len(ids) != len(set(ids)):
            raise ValueError("competency IDs must be unique within a taxonomy version")
        for item in self.definitions:
            if (item.taxonomy_id, item.taxonomy_version) != (self.taxonomy_id, self.version):
                raise ValueError("definition taxonomy identity/version mismatch")
        alias_ids = [item.alias_id for item in self.aliases]
        if len(alias_ids) != len(set(alias_ids)):
            raise ValueError("alias IDs must be unique within a taxonomy version")
        alias_keys = [(item.source_system, item.source_value) for item in self.aliases]
        if len(alias_keys) != len(set(alias_keys)):
            raise ValueError("each source-system alias value may map only once per taxonomy version")
        for item in self.aliases:
            if (item.taxonomy_id, item.taxonomy_version) != (self.taxonomy_id, self.version):
                raise ValueError("alias taxonomy identity/version mismatch")
            if item.canonical_competency_id not in ids:
                raise ValueError("alias must target a competency in this exact taxonomy version")
        for field in ("approved_by", "approved_at", "approval_evidence_ref"):
            value = getattr(self, field)
            if value is not None:
                object.__setattr__(self, field, _text(value, field))
        if self.status == TaxonomyStatus.APPROVED:
            _approval_metadata(self.approved_by, self.approved_at, self.approval_evidence_ref)
            if not self.definitions or any(item.status != TaxonomyStatus.APPROVED for item in self.definitions):
                raise ValueError("Approved taxonomy requires all definitions to be approved")
            if any(item.status not in (TaxonomyStatus.APPROVED, TaxonomyStatus.RETIRED) for item in self.aliases):
                raise ValueError("Approved taxonomy cannot contain draft or in-review aliases")

    def resolve(self, competency_id: str, *, source_system: str | None = None) -> str | None:
        """Resolve only against an approved taxonomy and approved, explicit aliases."""
        candidate = _text(competency_id, "competency_id")
        if self.status != TaxonomyStatus.APPROVED:
            return None
        canonical = {
            item.competency_id for item in self.definitions
            if item.status == TaxonomyStatus.APPROVED
        }
        if candidate in canonical:
            return candidate
        if source_system is None:
            return None
        source = _text(source_system, "source_system")
        matches = [
            item.canonical_competency_id for item in self.aliases
            if item.status == TaxonomyStatus.APPROVED
            and item.source_system == source
            and item.source_value == candidate
        ]
        if len(matches) != 1:
            return None
        return matches[0]
