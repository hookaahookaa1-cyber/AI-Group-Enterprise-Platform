"""Owner-approved department selection and non-dispatch venture evaluation plans.

This is a planning contract only: it does not create D01 tasks, assign employees,
start research, approve a venture, spend money, or make external commitments.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from group_foundation.models import Scope
from group_operating_systems.strategy.venture_intake import (
    VentureIntakeBrief,
    VentureIntakeStatus,
)


class VentureEvaluationError(ValueError):
    """Raised when an intake brief cannot safely enter evaluation planning."""


class VentureDepartment(StrEnum):
    D01_OPERATIONS = "D01"
    D02_TECHNOLOGY = "D02"
    D03_RESEARCH = "D03"
    D04_KNOWLEDGE = "D04"
    D05_LEGAL = "D05"
    D06_FINANCE = "D06"
    D07_STRATEGY = "D07"
    D08_MARKETING_SALES = "D08"
    D09_HR = "D09"


@dataclass(frozen=True, slots=True)
class VentureProfile:
    """Explicit venture characteristics used for conditional department selection."""

    venture_kind: str
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.venture_kind, str) or not self.venture_kind.strip():
            raise VentureEvaluationError("venture_kind is required")
        if not isinstance(self.tags, tuple):
            raise VentureEvaluationError("tags must be a tuple")
        normalized = tuple(tag.strip().lower() for tag in self.tags if isinstance(tag, str))
        if len(normalized) != len(self.tags) or any(not tag for tag in normalized):
            raise VentureEvaluationError("tags must contain non-empty text values")
        if len(set(normalized)) != len(normalized):
            raise VentureEvaluationError("tags must be unique")
        object.__setattr__(self, "tags", normalized)


@dataclass(frozen=True, slots=True)
class VentureWorkPackage:
    package_id: str
    department_id: str
    purpose: str
    deliverable_contracts: tuple[str, ...]
    evidence_requirements: tuple[str, ...]
    depends_on: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("package_id", "department_id", "purpose"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureEvaluationError(f"{name} is required")
        for name in ("deliverable_contracts", "evidence_requirements", "depends_on"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(value, str) or not value.strip() for value in values
            ):
                raise VentureEvaluationError(f"{name} must be a tuple of non-empty text")
            if len(set(values)) != len(values):
                raise VentureEvaluationError(f"{name} must be unique")


@dataclass(frozen=True, slots=True)
class IndependentReviewGate:
    required: bool = True
    reviewer_must_be_distinct_from_preparers: bool = True
    reviewer_must_be_distinct_from_owner_decider: bool = True
    review_areas: tuple[str, ...] = (
        "evidence provenance and freshness",
        "material assumptions and contradictions",
        "financial model integrity and scenario sensitivity",
        "legal, operational, technology and safety risks",
        "recommendation completeness and confidence calibration",
    )


@dataclass(frozen=True, slots=True)
class VentureEvaluationPlan:
    plan_id: str
    venture_brief_id: str
    scope: Scope
    venture_kind: str
    selected_departments: tuple[str, ...]
    selection_reasons: tuple[tuple[str, str], ...]
    work_packages: tuple[VentureWorkPackage, ...]
    independent_review: IndependentReviewGate
    status: str = "draft"
    dispatch_authorized: bool = False
    owner_approval_required_for_commitments: bool = True

    def __post_init__(self) -> None:
        for name in ("plan_id", "venture_brief_id", "venture_kind"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureEvaluationError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise VentureEvaluationError("Foundation scope is required")
        if self.status != "draft":
            raise VentureEvaluationError("Evaluation plans start in draft status")
        if self.dispatch_authorized:
            raise VentureEvaluationError("Planning must never authorize task dispatch")
        if not self.owner_approval_required_for_commitments:
            raise VentureEvaluationError("Owner approval is mandatory for commitments")
        package_ids = tuple(item.package_id for item in self.work_packages)
        if len(set(package_ids)) != len(package_ids):
            raise VentureEvaluationError("Work package IDs must be unique")
        known = set(package_ids)
        for package in self.work_packages:
            if package.package_id in package.depends_on:
                raise VentureEvaluationError("A work package cannot depend on itself")
            if set(package.depends_on) - known:
                raise VentureEvaluationError("Work package dependency is unknown")
        _assert_acyclic(self.work_packages)
        if not self.independent_review.required:
            raise VentureEvaluationError("Independent challenge is mandatory")
        if not self.independent_review.reviewer_must_be_distinct_from_preparers:
            raise VentureEvaluationError("Independent reviewer must be separate from preparers")
        if not self.independent_review.reviewer_must_be_distinct_from_owner_decider:
            raise VentureEvaluationError("Independent reviewer must be separate from Owner decision-maker")


def _assert_acyclic(packages: tuple[VentureWorkPackage, ...]) -> None:
    dependencies = {item.package_id: set(item.depends_on) for item in packages}
    visited: set[str] = set()
    active: set[str] = set()

    def visit(package_id: str) -> None:
        if package_id in active:
            raise VentureEvaluationError("Work package dependency graph contains a cycle")
        if package_id in visited:
            return
        active.add(package_id)
        for dependency in dependencies[package_id]:
            visit(dependency)
        active.remove(package_id)
        visited.add(package_id)

    for package_id in dependencies:
        visit(package_id)


_REQUIRED_REASONS = {
    "D07": "Mandatory strategy coordination, existing D07 opportunity and business-case lifecycle remains the system of record.",
    "D03": "Mandatory market and customer research workstream.",
    "D06": "Mandatory financial scenario, unit-economics and funding assessment.",
    "D05": "Mandatory legal, compliance, jurisdiction and commitment-risk screening.",
    "D01": "Mandatory operating model, capacity, workflow and execution-readiness assessment.",
}

_CONDITIONAL_RULES = {
    "D02": (
        {"digital", "software", "ai", "platform", "data", "automation", "technology"},
        "Selected because the venture depends materially on digital, software, AI, data or technology capability.",
    ),
    "D08": (
        {"b2b_sales", "consumer_market", "marketplace", "brand_led", "subscription", "sales_channel"},
        "Selected because customer acquisition, selling channels, brand or market launch is material.",
    ),
    "D09": (
        {"labor_intensive", "shift_work", "multi_site", "professional_staff", "large_workforce"},
        "Selected because staffing, shifts, multiple sites or specialist workforce capacity is material.",
    ),
    "D04": (
        {"knowledge_product", "training", "research_content", "content", "licensing", "knowledge_assets"},
        "Selected because the venture depends on structured knowledge, training, research content or licensed IP.",
    ),
}

_DEPARTMENT_DELIVERABLES = {
    "D03": (
        ("market_and_customer_evidence_map", "segment_and_competitor_assessment", "market_sizing_inputs"),
        ("Attributable primary or secondary sources", "Source date, geography and limitations", "Explicit evidence gaps"),
    ),
    "D06": (
        ("conservative_base_upside_scenarios", "unit_economics_and_break_even", "cash_flow_and_funding_need"),
        ("Versioned input assumptions", "Evidence refs or explicit evidence-gap labels", "Sensitivity assumptions"),
    ),
    "D05": (
        ("jurisdiction_and_regulatory_issue_list", "contract_ip_privacy_and_permit_checklist", "legal_red_flags_and_expert_referrals"),
        ("Applicable jurisdiction and activity assumptions", "Authoritative legal sources or expert-review gaps"),
    ),
    "D01": (
        ("operating_workflow_and_capacity_model", "roles_dependencies_and_human_checkpoints", "pilot_operating_requirements"),
        ("Capacity and process assumptions", "Operational constraints and service dependencies"),
    ),
    "D02": (
        ("technology_options_and_mvp_scope", "architecture_effort_and_dependency_assessment", "security_privacy_and_data_risks"),
        ("Architecture assumptions", "Dependency and security evidence", "Estimate ranges and unknowns"),
    ),
    "D08": (
        ("go_to_market_and_channel_hypotheses", "acquisition_funnel_and_cac_hypothesis", "pilot_customer_validation_plan"),
        ("Channel and customer evidence", "Pricing and acquisition assumptions", "Testable pilot metrics"),
    ),
    "D09": (
        ("workforce_and_competency_requirements", "staffing_capacity_and_training_plan", "people_related_operating_risks"),
        ("Role and workload assumptions", "Qualification and availability evidence"),
    ),
    "D04": (
        ("knowledge_asset_inventory", "content_training_or_ip_delivery_model", "knowledge_quality_and_ownership_risks"),
        ("Source and ownership provenance", "Quality, currency and licensing evidence"),
    ),
}


def build_venture_evaluation_plan(
    brief: VentureIntakeBrief,
    profile: VentureProfile,
    *,
    plan_id: str,
) -> VentureEvaluationPlan:
    """Build a deterministic draft plan for a discovery-ready intake brief only."""
    if not isinstance(brief, VentureIntakeBrief):
        raise VentureEvaluationError("VentureIntakeBrief is required")
    if brief.status != VentureIntakeStatus.READY_FOR_DISCOVERY:
        raise VentureEvaluationError("Only discovery-ready venture briefs can be planned")
    if not isinstance(profile, VentureProfile):
        raise VentureEvaluationError("An explicit VentureProfile is required")
    if not isinstance(plan_id, str) or not plan_id.strip():
        raise VentureEvaluationError("plan_id is required")

    selected = ["D07", "D03", "D06", "D05", "D01"]
    reasons = list(_REQUIRED_REASONS.items())
    for department_id, (triggers, reason) in _CONDITIONAL_RULES.items():
        matched = sorted(triggers.intersection(profile.tags))
        if matched:
            selected.append(department_id)
            reasons.append((department_id, reason + " Matched tags: " + ", ".join(matched) + "."))

    packages: list[VentureWorkPackage] = [
        VentureWorkPackage(
            package_id="D07-INTAKE",
            department_id="D07",
            purpose="Coordinate evaluation scope, hypotheses, unknowns, evidence standards and workstream boundaries.",
            deliverable_contracts=("evaluation_scope_and_question_register", "department_work_package_brief"),
            evidence_requirements=("Original venture intake version", "Explicit assumptions and unknowns"),
        )
    ]
    for department_id in ("D03", "D06", "D05", "D01", "D02", "D08", "D09", "D04"):
        if department_id not in selected:
            continue
        deliverables, evidence = _DEPARTMENT_DELIVERABLES[department_id]
        dependencies = ("D03-WORK",) if department_id == "D06" else ("D07-INTAKE",)
        packages.append(VentureWorkPackage(
            package_id=department_id + "-WORK",
            department_id=department_id,
            purpose=reason_for_department(department_id, reasons),
            deliverable_contracts=deliverables,
            evidence_requirements=evidence,
            depends_on=dependencies,
        ))

    synthesis_dependencies = tuple(item.package_id for item in packages if item.department_id != "D07")
    packages.append(VentureWorkPackage(
        package_id="D07-SYNTHESIS",
        department_id="D07",
        purpose="Reconcile accepted departmental outputs into the existing D07 opportunity and business-case lifecycle.",
        deliverable_contracts=("consolidated_venture_evaluation_dossier", "recommendation_and_unresolved_issue_register"),
        evidence_requirements=("Traceable departmental deliverables", "Fact/estimate/assumption/recommendation classification", "Per-axis confidence and evidence gaps"),
        depends_on=synthesis_dependencies,
    ))
    return VentureEvaluationPlan(
        plan_id=plan_id,
        venture_brief_id=brief.brief_id,
        scope=brief.scope,
        venture_kind=profile.venture_kind.strip(),
        selected_departments=tuple(selected),
        selection_reasons=tuple(reasons),
        work_packages=tuple(packages),
        independent_review=IndependentReviewGate(),
    )


def reason_for_department(department_id: str, reasons: list[tuple[str, str]]) -> str:
    for selected_id, reason in reasons:
        if selected_id == department_id:
            return reason
    raise VentureEvaluationError("Selected department has no selection rationale")
