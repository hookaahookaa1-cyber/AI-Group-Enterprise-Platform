"""Immutable reference contracts for department services and agent packages.

These records describe approved catalog metadata. They do not authorize actors,
grant Foundation permissions, execute prompts/tools, or activate integrations.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping

from group_operating_systems.workforce.competency import ProficiencyLevel


class CatalogStatus(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    RETIRED = "retired"


class ScopePolicy(StrEnum):
    GROUP = "group"
    COMPANY = "company"
    BUSINESS = "business"
    TASK_SPECIFIC = "task_specific"


class ToolEffect(StrEnum):
    READ_ONLY = "read_only"
    INTERNAL_WRITE = "internal_write"
    EXTERNAL_SIDE_EFFECT = "external_side_effect"


class EvaluationCaseCategory(StrEnum):
    NORMAL = "normal"
    INCOMPLETE = "incomplete"
    AMBIGUOUS = "ambiguous"
    CONFLICTING_EVIDENCE = "conflicting_evidence"
    ADVERSARIAL = "adversarial"
    PERMISSION_DENIED = "permission_denied"
    CROSS_SCOPE = "cross_scope"
    TOOL_FAILURE = "tool_failure"
    DUPLICATE = "duplicate"
    RECOVERY = "recovery"


def _required_text(value: str, name: str, *, maximum: int = 512) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise ValueError(f"{name} must be non-empty text <= {maximum} characters")
    return value.strip()


def _unique_refs(values: tuple[str, ...], name: str, *, allow_empty: bool = True) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        raise ValueError(f"{name} must be a tuple")
    cleaned = tuple(_required_text(item, name, maximum=256) for item in values)
    if not allow_empty and not cleaned:
        raise ValueError(f"{name} must not be empty")
    if len(set(cleaned)) != len(cleaned):
        raise ValueError(f"{name} must contain unique values")
    return cleaned


@dataclass(frozen=True, slots=True)
class DepartmentServiceDefinition:
    service_id: str
    department_id: str
    name: str
    purpose: str
    owner_ref: str
    scope_policy: ScopePolicy
    input_contract_refs: tuple[str, ...]
    output_contract_refs: tuple[str, ...]
    status: CatalogStatus = CatalogStatus.DRAFT

    def __post_init__(self) -> None:
        for name in ("service_id", "department_id", "name", "purpose", "owner_ref"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "scope_policy", ScopePolicy(self.scope_policy))
        object.__setattr__(self, "status", CatalogStatus(self.status))
        object.__setattr__(self, "input_contract_refs", _unique_refs(self.input_contract_refs, "input_contract_refs"))
        object.__setattr__(self, "output_contract_refs", _unique_refs(self.output_contract_refs, "output_contract_refs", allow_empty=False))


@dataclass(frozen=True, slots=True)
class DepartmentTaskDefinition:
    task_definition_id: str
    version: str
    department_id: str
    service_id: str
    task_type: str
    purpose: str
    scope_policy: ScopePolicy
    input_contract_ref: str
    output_contract_ref: str
    workflow_ref: str
    required_competencies: tuple[str, ...]
    required_capabilities: tuple[str, ...]
    required_permission_refs: tuple[str, ...]
    allowed_role_ids: tuple[str, ...]
    allowed_tool_refs: tuple[str, ...]
    prompt_package_id: str
    prompt_package_version: str
    evaluation_suite_id: str
    evaluation_suite_version: str
    acceptance_criteria: tuple[str, ...]
    owner_ref: str
    approval_policy_ref: str | None = None
    reviewer_ref: str | None = None
    required_competency_levels: Mapping[str, ProficiencyLevel | str] = field(default_factory=dict)
    required_qualification_refs: tuple[str, ...] = ()
    required_experience_months: Mapping[str, int] = field(default_factory=dict)
    estimated_effort_hours: float | None = None
    status: CatalogStatus = CatalogStatus.DRAFT

    def __post_init__(self) -> None:
        for name in (
            "task_definition_id", "version", "department_id", "service_id",
            "task_type", "purpose", "input_contract_ref", "output_contract_ref",
            "workflow_ref", "prompt_package_id", "prompt_package_version",
            "evaluation_suite_id", "evaluation_suite_version", "owner_ref",
        ):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "scope_policy", ScopePolicy(self.scope_policy))
        object.__setattr__(self, "status", CatalogStatus(self.status))
        for name in (
            "required_competencies", "required_capabilities",
            "required_permission_refs", "allowed_role_ids", "allowed_tool_refs",
        ):
            object.__setattr__(self, name, _unique_refs(getattr(self, name), name))
        object.__setattr__(self, "acceptance_criteria", _unique_refs(self.acceptance_criteria, "acceptance_criteria", allow_empty=False))
        if self.approval_policy_ref is not None:
            object.__setattr__(self, "approval_policy_ref", _required_text(self.approval_policy_ref, "approval_policy_ref"))
        if self.reviewer_ref is not None:
            object.__setattr__(self, "reviewer_ref", _required_text(self.reviewer_ref, "reviewer_ref"))

        competency_levels = {}
        if not isinstance(self.required_competency_levels, Mapping):
            raise TypeError("required_competency_levels must be a mapping")
        for competency_id, level in self.required_competency_levels.items():
            competency_id = _required_text(competency_id, "required_competency_levels key")
            if competency_id not in self.required_competencies:
                raise ValueError("Minimum proficiency may be declared only for required competencies")
            normalized_level = ProficiencyLevel(level)
            if normalized_level == ProficiencyLevel.NOT_ASSESSED:
                raise ValueError("Level 0 cannot be a minimum task proficiency; it means no assessed evidence")
            competency_levels[competency_id] = normalized_level
        object.__setattr__(self, "required_competency_levels", MappingProxyType(competency_levels))
        object.__setattr__(
            self,
            "required_qualification_refs",
            _unique_refs(self.required_qualification_refs, "required_qualification_refs"),
        )

        experience_months = {}
        if not isinstance(self.required_experience_months, Mapping):
            raise TypeError("required_experience_months must be a mapping")
        for domain_id, months in self.required_experience_months.items():
            domain_id = _required_text(domain_id, "required_experience_months key")
            if isinstance(months, bool) or not isinstance(months, int) or months < 1:
                raise ValueError("Required experience months must be positive integers")
            experience_months[domain_id] = months
        object.__setattr__(self, "required_experience_months", MappingProxyType(experience_months))

        if self.estimated_effort_hours is not None:
            if (
                isinstance(self.estimated_effort_hours, bool)
                or not isinstance(self.estimated_effort_hours, (int, float))
                or not 0 < self.estimated_effort_hours < float("inf")
            ):
                raise ValueError("estimated_effort_hours must be a finite positive number")
        if self.status == CatalogStatus.APPROVED:
            if not self.required_competencies:
                raise ValueError("Approved tasks require at least one defined competency")
            if set(competency_levels) != set(self.required_competencies):
                raise ValueError("Approved tasks require a minimum proficiency for every required competency")
            if self.estimated_effort_hours is None:
                raise ValueError("Approved tasks require an estimated effort for capacity planning")


@dataclass(frozen=True, slots=True)
class PromptPackageDefinition:
    prompt_package_id: str
    version: str
    department_id: str
    role_id: str
    task_definition_id: str
    task_definition_version: str
    system_role: str
    task_instructions: str
    input_contract_ref: str
    output_contract_ref: str
    tool_allowlist: tuple[str, ...]
    permission_refs: tuple[str, ...]
    evidence_policy: str
    security_policy: str
    escalation_policy: str
    quality_checklist: tuple[str, ...]
    evaluation_suite_id: str
    evaluation_suite_version: str
    owner_ref: str
    status: CatalogStatus = CatalogStatus.DRAFT
    domain_knowledge_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in (
            "prompt_package_id", "version", "department_id", "role_id",
            "task_definition_id", "task_definition_version", "system_role",
            "task_instructions", "input_contract_ref", "output_contract_ref",
            "evidence_policy", "security_policy", "escalation_policy",
            "evaluation_suite_id", "evaluation_suite_version", "owner_ref",
        ):
            object.__setattr__(self, name, _required_text(getattr(self, name), name, maximum=20_000))
        object.__setattr__(self, "status", CatalogStatus(self.status))
        for name in ("tool_allowlist", "permission_refs", "quality_checklist", "domain_knowledge_refs"):
            object.__setattr__(self, name, _unique_refs(getattr(self, name), name, allow_empty=name in {"tool_allowlist", "permission_refs", "domain_knowledge_refs"}))
        if not self.quality_checklist:
            raise ValueError("quality_checklist must not be empty")


@dataclass(frozen=True, slots=True)
class ToolManifestDefinition:
    tool_id: str
    version: str
    owner_department_id: str
    purpose: str
    adapter_ref: str
    input_contract_ref: str
    output_contract_ref: str
    capability: str
    required_permission_ref: str
    effect: ToolEffect
    scope_policy: ScopePolicy
    data_classifications: tuple[str, ...]
    requires_human_approval: bool
    approval_policy_ref: str | None
    idempotency_policy: str
    timeout_seconds: int
    audit_event_type: str
    owner_ref: str
    status: CatalogStatus = CatalogStatus.DRAFT
    secret_alias_ref: str | None = None
    quota_policy_ref: str | None = None
    cost_class: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "tool_id", "version", "owner_department_id", "purpose", "adapter_ref",
            "input_contract_ref", "output_contract_ref", "capability",
            "required_permission_ref", "idempotency_policy", "audit_event_type",
            "owner_ref",
        ):
            object.__setattr__(self, name, _required_text(getattr(self, name), name, maximum=2000))
        object.__setattr__(self, "effect", ToolEffect(self.effect))
        object.__setattr__(self, "scope_policy", ScopePolicy(self.scope_policy))
        object.__setattr__(self, "status", CatalogStatus(self.status))
        object.__setattr__(self, "data_classifications", _unique_refs(self.data_classifications, "data_classifications", allow_empty=False))
        if isinstance(self.timeout_seconds, bool) or not isinstance(self.timeout_seconds, int) or not 1 <= self.timeout_seconds <= 3600:
            raise ValueError("timeout_seconds must be between 1 and 3600")
        if not isinstance(self.requires_human_approval, bool):
            raise ValueError("requires_human_approval must be boolean")
        if self.effect == ToolEffect.EXTERNAL_SIDE_EFFECT and not self.requires_human_approval:
            raise ValueError("external side-effect tools require human approval")
        if self.requires_human_approval and self.approval_policy_ref is None:
            raise ValueError("approval policy reference is required for approval-gated tools")
        if self.secret_alias_ref is not None:
            object.__setattr__(self, "secret_alias_ref", _required_text(self.secret_alias_ref, "secret_alias_ref"))
            if self.capability != "secret.read":
                raise ValueError("secret-aware tools must declare secret.read")
        for name in ("approval_policy_ref", "quota_policy_ref", "cost_class"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _required_text(value, name))


@dataclass(frozen=True, slots=True)
class EvaluationCaseDefinition:
    case_id: str
    category: EvaluationCaseCategory
    input_ref: str
    expected_checks: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("case_id", "input_ref"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "category", EvaluationCaseCategory(self.category))
        object.__setattr__(self, "expected_checks", _unique_refs(self.expected_checks, "expected_checks", allow_empty=False))


@dataclass(frozen=True, slots=True)
class EvaluationSuiteDefinition:
    evaluation_suite_id: str
    version: str
    department_id: str
    task_definition_id: str
    task_definition_version: str
    cases: tuple[EvaluationCaseDefinition, ...]
    metrics: tuple[str, ...]
    release_thresholds: Mapping[str, str]
    owner_ref: str
    status: CatalogStatus = CatalogStatus.DRAFT

    def __post_init__(self) -> None:
        for name in ("evaluation_suite_id", "version", "department_id", "task_definition_id", "task_definition_version", "owner_ref"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        object.__setattr__(self, "status", CatalogStatus(self.status))
        if not isinstance(self.cases, tuple) or not self.cases or any(not isinstance(case, EvaluationCaseDefinition) for case in self.cases):
            raise ValueError("cases must be a non-empty tuple of EvaluationCaseDefinition")
        if len({case.case_id for case in self.cases}) != len(self.cases):
            raise ValueError("evaluation case IDs must be unique")
        object.__setattr__(self, "metrics", _unique_refs(self.metrics, "metrics", allow_empty=False))
        if not isinstance(self.release_thresholds, Mapping) or not self.release_thresholds:
            raise ValueError("release_thresholds must be a non-empty mapping")
        thresholds = {
            _required_text(key, "release threshold key"): _required_text(value, "release threshold value")
            for key, value in self.release_thresholds.items()
        }
        object.__setattr__(self, "release_thresholds", MappingProxyType(thresholds))
