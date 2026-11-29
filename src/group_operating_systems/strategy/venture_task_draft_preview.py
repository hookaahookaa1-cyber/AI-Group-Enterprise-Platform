"""Non-persistent D01 task-draft previews for venture evaluation work packages.

The preview is deliberately separate from Operations task creation: it produces
reviewable proposals only and cannot create, assign, dispatch, or execute tasks.
"""
from __future__ import annotations

from dataclasses import dataclass

from group_foundation.models import Scope
from group_operating_systems.strategy.venture_evaluation import (
    VentureEvaluationError,
    VentureEvaluationPlan,
)


@dataclass(frozen=True, slots=True)
class VentureTaskDraftPreview:
    """A proposed task shape with no persisted task identity or assignee."""

    proposal_ref: str
    plan_id: str
    venture_brief_id: str
    scope: Scope
    department_id: str
    title: str
    objective: str
    deliverable_contracts: tuple[str, ...]
    evidence_requirements: tuple[str, ...]
    depends_on_proposal_refs: tuple[str, ...]
    source_work_package_id: str
    task_type: None = None
    task_id: None = None
    assignee_ref: None = None
    task_creation_authorized: bool = False
    assignment_authorized: bool = False
    dispatch_authorized: bool = False

    def __post_init__(self) -> None:
        for name in (
            "proposal_ref", "plan_id", "venture_brief_id", "department_id",
            "title", "objective", "source_work_package_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureEvaluationError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise VentureEvaluationError("A Foundation scope is required")
        for name in (
            "deliverable_contracts", "evidence_requirements",
            "depends_on_proposal_refs",
        ):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise VentureEvaluationError(f"{name} must be a tuple of non-empty text")
            if len(set(values)) != len(values):
                raise VentureEvaluationError(f"{name} must contain unique values")
        if self.task_type is not None or self.task_id is not None or self.assignee_ref is not None:
            raise VentureEvaluationError("A preview cannot bind a catalog task, task ID, or assignee")
        if self.task_creation_authorized or self.assignment_authorized or self.dispatch_authorized:
            raise VentureEvaluationError("A preview must never authorize task creation, assignment, or dispatch")


@dataclass(frozen=True, slots=True)
class VentureTaskDraftPreviewSet:
    """Immutable, non-persistent preview of all work packages in one plan."""

    plan_id: str
    venture_brief_id: str
    scope: Scope
    proposals: tuple[VentureTaskDraftPreview, ...]
    persisted: bool = False
    task_creation_authorized: bool = False
    assignment_authorized: bool = False
    dispatch_authorized: bool = False

    def __post_init__(self) -> None:
        if (
            not isinstance(self.plan_id, str) or not self.plan_id.strip()
            or not isinstance(self.venture_brief_id, str) or not self.venture_brief_id.strip()
        ):
            raise VentureEvaluationError("Plan and venture brief references are required")
        if not isinstance(self.scope, Scope):
            raise VentureEvaluationError("A Foundation scope is required")
        if not isinstance(self.proposals, tuple) or not self.proposals:
            raise VentureEvaluationError("At least one work-package preview is required")
        if any(not isinstance(item, VentureTaskDraftPreview) for item in self.proposals):
            raise VentureEvaluationError("Every proposal must be a VentureTaskDraftPreview")
        if any(item.plan_id != self.plan_id for item in self.proposals):
            raise VentureEvaluationError("All proposals must belong to the same evaluation plan")
        if any(item.venture_brief_id != self.venture_brief_id for item in self.proposals):
            raise VentureEvaluationError("All proposals must belong to the same venture brief")
        if any(item.scope != self.scope for item in self.proposals):
            raise VentureEvaluationError("All proposals must preserve the plan scope")
        refs = tuple(item.proposal_ref for item in self.proposals)
        if len(set(refs)) != len(refs):
            raise VentureEvaluationError("Proposal references must be unique")
        known = set(refs)
        for proposal in self.proposals:
            if set(proposal.depends_on_proposal_refs) - known:
                raise VentureEvaluationError("A proposal dependency is not present in the preview")
        if self.persisted or self.task_creation_authorized or self.assignment_authorized or self.dispatch_authorized:
            raise VentureEvaluationError("Preview sets must remain non-persistent and non-dispatchable")


def build_venture_task_draft_preview(
    plan: VentureEvaluationPlan,
) -> VentureTaskDraftPreviewSet:
    """Translate plan work packages into proposals without touching Operations storage."""
    if not isinstance(plan, VentureEvaluationPlan):
        raise VentureEvaluationError("A VentureEvaluationPlan is required")
    if plan.status != "draft" or plan.dispatch_authorized:
        raise VentureEvaluationError("Only non-dispatchable draft evaluation plans can be previewed")

    package_refs = {
        item.package_id: f"{plan.plan_id}:{item.package_id}" for item in plan.work_packages
    }
    proposals = tuple(
        VentureTaskDraftPreview(
            proposal_ref=package_refs[package.package_id],
            plan_id=plan.plan_id,
            venture_brief_id=plan.venture_brief_id,
            scope=plan.scope,
            department_id=package.department_id,
            title=f"{package.department_id} – {package.package_id}",
            objective=package.purpose,
            deliverable_contracts=package.deliverable_contracts,
            evidence_requirements=package.evidence_requirements,
            depends_on_proposal_refs=tuple(
                package_refs[item] for item in package.depends_on
            ),
            source_work_package_id=package.package_id,
        )
        for package in plan.work_packages
    )
    return VentureTaskDraftPreviewSet(
        plan_id=plan.plan_id,
        venture_brief_id=plan.venture_brief_id,
        scope=plan.scope,
        proposals=proposals,
    )
