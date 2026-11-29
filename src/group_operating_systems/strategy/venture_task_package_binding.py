"""Explicit, reviewable mapping from venture work packages to approved task packages.

This module records a semantic mapping proposal and an independent review result.
It is deliberately non-persistent and non-authorizing: it cannot create tasks,
assign agents, dispatch work, activate catalog entries, or spend funds.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from group_foundation.models import Scope
from group_operating_systems.catalog import CatalogStatus, DepartmentCapabilityCatalog
from group_operating_systems.catalog.approval_application import (
    CatalogPackageSnapshot,
    PackageSnapshotResolver,
)
from group_operating_systems.strategy.venture_evaluation import (
    VentureEvaluationError,
    VentureEvaluationPlan,
)
from group_operating_systems.strategy.venture_task_catalog_readiness import (
    VentureTaskCatalogReadinessReport,
    VentureTaskCatalogReadinessStatus,
)
from group_operating_systems.strategy.venture_task_draft_preview import (
    VentureTaskDraftPreviewSet,
)


class VentureTaskBindingError(VentureEvaluationError):
    """A proposed work-package-to-catalog mapping violates its contract."""


class VentureTaskBindingReviewOutcome(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"


def _required_text(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise VentureTaskBindingError(f"{name} is required")
    return value.strip()


def _sha256(payload: dict) -> str:
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class VentureTaskPackageBindingProposal:
    """Immutable mapping proposal bound to one exact work package and catalog digest."""

    binding_id: str
    plan_id: str
    venture_brief_id: str
    scope: Scope
    source_work_package_id: str
    department_id: str
    task_package_ref: str
    package_fingerprint: str
    mapping_rationale: str
    deliverable_mappings: tuple[tuple[str, str], ...]
    evidence_mappings: tuple[tuple[str, tuple[str, ...]], ...]
    dependency_binding_refs: tuple[tuple[str, str], ...]
    proposed_by_principal_id: str
    proposed_at: str
    proposal_fingerprint: str
    task_creation_authorized: bool = False
    assignment_authorized: bool = False
    dispatch_authorized: bool = False

    def __post_init__(self) -> None:
        for name in (
            "binding_id", "plan_id", "venture_brief_id", "source_work_package_id",
            "department_id", "task_package_ref", "mapping_rationale",
            "proposed_by_principal_id", "proposed_at",
        ):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        if not isinstance(self.scope, Scope):
            raise VentureTaskBindingError("Foundation scope is required")
        for name in ("package_fingerprint", "proposal_fingerprint"):
            if not isinstance(getattr(self, name), str) or not re.fullmatch(
                r"[0-9a-f]{64}", getattr(self, name),
            ):
                raise VentureTaskBindingError(f"{name} must be a lowercase SHA-256 digest")
        if not isinstance(self.deliverable_mappings, tuple) or not self.deliverable_mappings:
            raise VentureTaskBindingError("Every deliverable requires an explicit mapping")
        if not isinstance(self.evidence_mappings, tuple) or not self.evidence_mappings:
            raise VentureTaskBindingError("Every evidence requirement requires an explicit mapping")
        if not isinstance(self.dependency_binding_refs, tuple):
            raise VentureTaskBindingError("dependency_binding_refs must be a tuple")
        for source, target in self.deliverable_mappings:
            _required_text(source, "deliverable source")
            _required_text(target, "deliverable target")
        for source, targets in self.evidence_mappings:
            _required_text(source, "evidence source")
            if not isinstance(targets, tuple) or not targets:
                raise VentureTaskBindingError("Evidence mappings require at least one acceptance criterion")
            for target in targets:
                _required_text(target, "evidence target")
        for package_id, binding_ref in self.dependency_binding_refs:
            _required_text(package_id, "dependency work-package ID")
            _required_text(binding_ref, "dependency binding reference")
        for name, pairs in (
            ("deliverable_mappings", self.deliverable_mappings),
            ("evidence_mappings", self.evidence_mappings),
            ("dependency_binding_refs", self.dependency_binding_refs),
        ):
            keys = tuple(item[0] for item in pairs)
            if len(set(keys)) != len(keys):
                raise VentureTaskBindingError(f"{name} source keys must be unique")
        if len({item[1] for item in self.dependency_binding_refs}) != len(self.dependency_binding_refs):
            raise VentureTaskBindingError("A dependency binding cannot satisfy multiple work packages")
        if self.task_creation_authorized or self.assignment_authorized or self.dispatch_authorized:
            raise VentureTaskBindingError("A binding proposal cannot authorize task lifecycle actions")
        expected = _proposal_fingerprint(self)
        if self.proposal_fingerprint != expected:
            raise VentureTaskBindingError("Proposal fingerprint does not match its canonical content")


@dataclass(frozen=True, slots=True)
class VentureTaskPackageBindingReview:
    """Independent review record bound to the exact immutable proposal fingerprint."""

    review_id: str
    binding_id: str
    proposal_fingerprint: str
    reviewer_principal_id: str
    outcome: VentureTaskBindingReviewOutcome
    rationale: str
    reviewed_at: str
    task_creation_authorized: bool = False
    assignment_authorized: bool = False
    dispatch_authorized: bool = False

    def __post_init__(self) -> None:
        for name in ("review_id", "binding_id", "reviewer_principal_id", "rationale", "reviewed_at"):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        if not isinstance(self.proposal_fingerprint, str) or not re.fullmatch(
            r"[0-9a-f]{64}", self.proposal_fingerprint,
        ):
            raise VentureTaskBindingError("A proposal SHA-256 fingerprint is required")
        object.__setattr__(self, "outcome", VentureTaskBindingReviewOutcome(self.outcome))
        if self.task_creation_authorized or self.assignment_authorized or self.dispatch_authorized:
            raise VentureTaskBindingError("A binding review cannot authorize task lifecycle actions")


def _proposal_fingerprint_values(
    *, binding_id, plan_id, venture_brief_id, scope, source_work_package_id,
    department_id, task_package_ref, package_fingerprint, mapping_rationale,
    deliverable_mappings, evidence_mappings, dependency_binding_refs,
    proposed_by_principal_id, proposed_at,
) -> str:
    payload = {
        "binding_id": binding_id,
        "plan_id": plan_id,
        "venture_brief_id": venture_brief_id,
        "scope": {
            "group_id": scope.group_id,
            "company_id": scope.company_id,
            "business_id": scope.business_id,
        },
        "source_work_package_id": source_work_package_id,
        "department_id": department_id,
        "task_package_ref": task_package_ref,
        "package_fingerprint": package_fingerprint,
        "mapping_rationale": mapping_rationale,
        "deliverable_mappings": [list(item) for item in deliverable_mappings],
        "evidence_mappings": [[source, list(targets)] for source, targets in evidence_mappings],
        "dependency_binding_refs": [list(item) for item in dependency_binding_refs],
        "proposed_by_principal_id": proposed_by_principal_id,
        "proposed_at": proposed_at,
    }
    return _sha256(payload)


def _proposal_fingerprint(proposal: VentureTaskPackageBindingProposal) -> str:
    return _proposal_fingerprint_values(
        binding_id=proposal.binding_id,
        plan_id=proposal.plan_id,
        venture_brief_id=proposal.venture_brief_id,
        scope=proposal.scope,
        source_work_package_id=proposal.source_work_package_id,
        department_id=proposal.department_id,
        task_package_ref=proposal.task_package_ref,
        package_fingerprint=proposal.package_fingerprint,
        mapping_rationale=proposal.mapping_rationale,
        deliverable_mappings=proposal.deliverable_mappings,
        evidence_mappings=proposal.evidence_mappings,
        dependency_binding_refs=proposal.dependency_binding_refs,
        proposed_by_principal_id=proposal.proposed_by_principal_id,
        proposed_at=proposal.proposed_at,
    )


def _package_is_approved(task, catalog: DepartmentCapabilityCatalog) -> bool:
    if task.status != CatalogStatus.APPROVED:
        return False
    service = catalog.get_service(task.service_id)
    prompt = catalog.get_prompt(task.prompt_package_id, task.prompt_package_version)
    evaluation = catalog.get_evaluation(task.evaluation_suite_id, task.evaluation_suite_version)
    if any(item.status != CatalogStatus.APPROVED for item in (service, prompt, evaluation)):
        return False
    return all(
        catalog.get_tool(*reference.rsplit("@", 1)).status == CatalogStatus.APPROVED
        for reference in task.allowed_tool_refs
    )


def propose_venture_task_package_binding(
    *,
    binding_id: str,
    plan: VentureEvaluationPlan,
    preview: VentureTaskDraftPreviewSet,
    readiness: VentureTaskCatalogReadinessReport,
    department_catalog: DepartmentCapabilityCatalog,
    package_resolver: PackageSnapshotResolver,
    source_work_package_id: str,
    task_package_ref: str,
    mapping_rationale: str,
    deliverable_mappings: tuple[tuple[str, str], ...],
    evidence_mappings: tuple[tuple[str, tuple[str, ...]], ...],
    dependency_binding_refs: tuple[tuple[str, str], ...] = (),
    existing_bindings: Mapping[str, VentureTaskPackageBindingProposal] | None = None,
    proposed_by_principal_id: str,
    proposed_at: str,
) -> VentureTaskPackageBindingProposal:
    """Create a reviewable proposal only when every source and target is exact.

    This function does not decide semantic suitability. The proposer supplies
    explicit deliverable/evidence mappings and a rationale for independent review.
    """
    if not isinstance(plan, VentureEvaluationPlan):
        raise VentureTaskBindingError("A VentureEvaluationPlan is required")
    if not isinstance(preview, VentureTaskDraftPreviewSet):
        raise VentureTaskBindingError("A VentureTaskDraftPreviewSet is required")
    if not isinstance(readiness, VentureTaskCatalogReadinessReport):
        raise VentureTaskBindingError("A VentureTaskCatalogReadinessReport is required")
    if not isinstance(department_catalog, DepartmentCapabilityCatalog):
        raise VentureTaskBindingError("An authoritative department catalog is required")
    if package_resolver is None or getattr(package_resolver, "catalog", None) is not department_catalog:
        raise VentureTaskBindingError("Package resolver must be bound to the exact supplied department catalog")
    if (
        preview.plan_id != plan.plan_id
        or preview.venture_brief_id != plan.venture_brief_id
        or preview.scope != plan.scope
        or readiness.plan_id != plan.plan_id
        or readiness.venture_brief_id != plan.venture_brief_id
        or readiness.scope != plan.scope
    ):
        raise VentureTaskBindingError("Plan, preview and readiness report must have identical identity and scope")

    work_package = next(
        (item for item in plan.work_packages if item.package_id == source_work_package_id),
        None,
    )
    preview_item = next(
        (item for item in preview.proposals if item.source_work_package_id == source_work_package_id),
        None,
    )
    readiness_item = next(
        (item for item in readiness.items if item.source_work_package_id == source_work_package_id),
        None,
    )
    if work_package is None or preview_item is None or readiness_item is None:
        raise VentureTaskBindingError("Source work package must exist in plan, preview and readiness report")
    expected_dependency_refs = tuple(
        f"{plan.plan_id}:{dependency_id}" for dependency_id in work_package.depends_on
    )
    if (
        preview_item.department_id != work_package.department_id
        or preview_item.scope != plan.scope
        or preview_item.objective != work_package.purpose
        or preview_item.deliverable_contracts != work_package.deliverable_contracts
        or preview_item.evidence_requirements != work_package.evidence_requirements
        or preview_item.depends_on_proposal_refs != expected_dependency_refs
        or readiness_item.department_id != work_package.department_id
        or readiness_item.status != VentureTaskCatalogReadinessStatus.EXPLICIT_BINDING_REQUIRED
        or task_package_ref not in readiness_item.approved_task_package_refs
    ):
        raise VentureTaskBindingError("Only an approved exact-package candidate for the same department may be bound")

    if not isinstance(task_package_ref, str) or task_package_ref.count("@") != 1:
        raise VentureTaskBindingError("Task package reference must be task_definition_id@version")
    task_id, version = task_package_ref.rsplit("@", 1)
    task = department_catalog.get_task(task_id, version)
    if task.department_id != work_package.department_id or not _package_is_approved(task, department_catalog):
        raise VentureTaskBindingError("Task package or one of its dependencies is not approved for this department")
    snapshot = package_resolver.resolve(task_package_ref, plan.scope)
    if (
        not isinstance(snapshot, CatalogPackageSnapshot)
        or snapshot.package_ref != task_package_ref
        or snapshot.scope != plan.scope
        or snapshot.department_id != work_package.department_id
    ):
        raise VentureTaskBindingError("Authoritative package snapshot does not match the requested binding")

    deliverable_sources = tuple(source for source, _ in deliverable_mappings)
    if (
        set(deliverable_sources) != set(work_package.deliverable_contracts)
        or len(deliverable_sources) != len(work_package.deliverable_contracts)
        or any(target != task.output_contract_ref for _, target in deliverable_mappings)
    ):
        raise VentureTaskBindingError("Every work-package deliverable must map to the exact approved task output contract")

    evidence_sources = tuple(source for source, _ in evidence_mappings)
    if (
        set(evidence_sources) != set(work_package.evidence_requirements)
        or len(evidence_sources) != len(work_package.evidence_requirements)
        or any(
            not set(targets).issubset(set(task.acceptance_criteria))
            for _, targets in evidence_mappings
        )
    ):
        raise VentureTaskBindingError("Every evidence requirement must map to registered task acceptance criteria")

    dependencies = tuple(package_id for package_id, _ in dependency_binding_refs)
    if set(dependencies) != set(work_package.depends_on) or len(dependencies) != len(work_package.depends_on):
        raise VentureTaskBindingError("Every declared work-package dependency must map to one existing binding")
    existing = existing_bindings or {}
    for dependency_id, binding_ref in dependency_binding_refs:
        dependency = existing.get(binding_ref)
        if (
            not isinstance(dependency, VentureTaskPackageBindingProposal)
            or dependency.source_work_package_id != dependency_id
            or dependency.plan_id != plan.plan_id
            or dependency.venture_brief_id != plan.venture_brief_id
            or dependency.scope != plan.scope
        ):
            raise VentureTaskBindingError("Dependency binding must reference the same plan's matching work package")

    values = {
        "binding_id": _required_text(binding_id, "binding_id"),
        "plan_id": plan.plan_id,
        "venture_brief_id": plan.venture_brief_id,
        "scope": plan.scope,
        "source_work_package_id": work_package.package_id,
        "department_id": work_package.department_id,
        "task_package_ref": task_package_ref,
        "package_fingerprint": snapshot.fingerprint,
        "mapping_rationale": _required_text(mapping_rationale, "mapping_rationale"),
        "deliverable_mappings": tuple(
            (_required_text(source, "deliverable source"), _required_text(target, "deliverable target"))
            for source, target in deliverable_mappings
        ),
        "evidence_mappings": tuple(
            (
                _required_text(source, "evidence source"),
                tuple(_required_text(target, "evidence target") for target in targets),
            )
            for source, targets in evidence_mappings
        ),
        "dependency_binding_refs": tuple(
            (_required_text(package_id, "dependency work-package ID"),
             _required_text(binding_ref, "dependency binding reference"))
            for package_id, binding_ref in dependency_binding_refs
        ),
        "proposed_by_principal_id": _required_text(proposed_by_principal_id, "proposed_by_principal_id"),
        "proposed_at": _required_text(proposed_at, "proposed_at"),
    }
    fingerprint = _proposal_fingerprint_values(**values)
    return VentureTaskPackageBindingProposal(
        **values,
        proposal_fingerprint=fingerprint,
    )


def review_venture_task_package_binding(
    proposal: VentureTaskPackageBindingProposal,
    *,
    review_id: str,
    reviewer_principal_id: str,
    approved: bool,
    rationale: str,
    reviewed_at: str,
    department_catalog: DepartmentCapabilityCatalog,
    package_resolver: PackageSnapshotResolver,
    dependency_proposals: Mapping[str, VentureTaskPackageBindingProposal] | None = None,
    dependency_reviews: Mapping[str, VentureTaskPackageBindingReview] | None = None,
    dependency_catalogs: Mapping[str, DepartmentCapabilityCatalog] | None = None,
    dependency_package_resolvers: Mapping[str, PackageSnapshotResolver] | None = None,
) -> VentureTaskPackageBindingReview:
    """Record an independent review of the exact, still-current proposal.

    The caller must separately authenticate the reviewer and enforce Foundation
    permissions. This pure policy rechecks the package digest and approval graph.
    """
    if not isinstance(proposal, VentureTaskPackageBindingProposal):
        raise VentureTaskBindingError("A binding proposal is required")
    if (
        not isinstance(department_catalog, DepartmentCapabilityCatalog)
        or package_resolver is None
        or getattr(package_resolver, "catalog", None) is not department_catalog
    ):
        raise VentureTaskBindingError("Current department catalog and its bound package resolver are required")
    if not isinstance(approved, bool):
        raise VentureTaskBindingError("Review outcome must be an explicit boolean")
    reviewer = _required_text(reviewer_principal_id, "reviewer_principal_id")
    if reviewer == proposal.proposed_by_principal_id:
        raise VentureTaskBindingError("The proposer cannot independently review their own mapping")
    task_id, version = proposal.task_package_ref.rsplit("@", 1)
    task = department_catalog.get_task(task_id, version)
    current = package_resolver.resolve(proposal.task_package_ref, proposal.scope)
    if (
        not isinstance(current, CatalogPackageSnapshot)
        or current.package_ref != proposal.task_package_ref
        or current.scope != proposal.scope
        or current.department_id != proposal.department_id
        or current.fingerprint != proposal.package_fingerprint
        or task.department_id != proposal.department_id
        or not _package_is_approved(task, department_catalog)
    ):
        raise VentureTaskBindingError("The approved task package changed or is no longer eligible for review")

    dependency_proposals = dependency_proposals or {}
    dependency_reviews = dependency_reviews or {}
    dependency_catalogs = dependency_catalogs or {}
    dependency_package_resolvers = dependency_package_resolvers or {}
    for dependency_id, binding_ref in proposal.dependency_binding_refs:
        dependency = dependency_proposals.get(binding_ref)
        review = dependency_reviews.get(binding_ref)
        if (
            not isinstance(dependency, VentureTaskPackageBindingProposal)
            or dependency.source_work_package_id != dependency_id
            or dependency.plan_id != proposal.plan_id
            or dependency.venture_brief_id != proposal.venture_brief_id
            or dependency.scope != proposal.scope
            or not isinstance(review, VentureTaskPackageBindingReview)
            or review.binding_id != binding_ref
            or review.proposal_fingerprint != dependency.proposal_fingerprint
            or review.reviewer_principal_id == dependency.proposed_by_principal_id
            or review.outcome != VentureTaskBindingReviewOutcome.APPROVED
        ):
            raise VentureTaskBindingError("Every dependency binding must have an independent approved review first")
        if reviewer == dependency.proposed_by_principal_id:
            raise VentureTaskBindingError("Reviewer must be independent from every preparer in the dependency chain")

        dependency_catalog = dependency_catalogs.get(dependency.department_id)
        dependency_resolver = dependency_package_resolvers.get(dependency.department_id)
        if dependency.department_id == proposal.department_id:
            dependency_catalog = dependency_catalog or department_catalog
            dependency_resolver = dependency_resolver or package_resolver
        if (
            not isinstance(dependency_catalog, DepartmentCapabilityCatalog)
            or dependency_resolver is None
            or getattr(dependency_resolver, "catalog", None) is not dependency_catalog
        ):
            raise VentureTaskBindingError("A current catalog and bound snapshot resolver are required for every dependency department")
        dependency_task_id, dependency_version = dependency.task_package_ref.rsplit("@", 1)
        dependency_task = dependency_catalog.get_task(dependency_task_id, dependency_version)
        dependency_snapshot = dependency_resolver.resolve(
            dependency.task_package_ref, dependency.scope,
        )
        if (
            not isinstance(dependency_snapshot, CatalogPackageSnapshot)
            or dependency_snapshot.package_ref != dependency.task_package_ref
            or dependency_snapshot.scope != dependency.scope
            or dependency_snapshot.department_id != dependency.department_id
            or dependency_snapshot.fingerprint != dependency.package_fingerprint
            or dependency_task.department_id != dependency.department_id
            or not _package_is_approved(dependency_task, dependency_catalog)
        ):
            raise VentureTaskBindingError("A prerequisite binding references a changed or no-longer-approved task package")

    return VentureTaskPackageBindingReview(
        review_id=review_id,
        binding_id=proposal.binding_id,
        proposal_fingerprint=proposal.proposal_fingerprint,
        reviewer_principal_id=reviewer,
        outcome=(
            VentureTaskBindingReviewOutcome.APPROVED
            if approved else VentureTaskBindingReviewOutcome.REJECTED
        ),
        rationale=rationale,
        reviewed_at=reviewed_at,
    )
