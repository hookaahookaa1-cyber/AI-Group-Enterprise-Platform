"""Non-authorizing readiness assessment for venture work-package catalog bindings.

This module reports whether department catalogs contain approved task packages
that could be considered for an explicit work-package binding. It deliberately
does not infer semantic equivalence, select a task definition, create tasks,
assign employees, or dispatch work.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from group_foundation.models import Scope
from group_operating_systems.catalog import (
    CatalogStatus,
    DepartmentCapabilityCatalog,
)
from group_operating_systems.strategy.venture_evaluation import VentureEvaluationError
from group_operating_systems.strategy.venture_task_draft_preview import (
    VentureTaskDraftPreviewSet,
)


class VentureTaskCatalogReadinessStatus(StrEnum):
    CATALOG_NOT_SUPPLIED = "catalog_not_supplied"
    TASK_DEFINITIONS_MISSING = "task_definitions_missing"
    NO_APPROVED_TASK_PACKAGE = "no_approved_task_package"
    EXPLICIT_BINDING_REQUIRED = "explicit_binding_required"


@dataclass(frozen=True, slots=True)
class VentureTaskCatalogReadinessItem:
    """Department catalog facts for one proposal; candidates are not bindings."""

    source_work_package_id: str
    department_id: str
    status: VentureTaskCatalogReadinessStatus
    department_task_definition_refs: tuple[str, ...] = ()
    approved_task_package_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("source_work_package_id", "department_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureEvaluationError(f"{name} is required")
        object.__setattr__(
            self, "status", VentureTaskCatalogReadinessStatus(self.status)
        )
        for name in ("department_task_definition_refs", "approved_task_package_refs"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(value, str) or not value.strip() for value in values
            ):
                raise VentureEvaluationError(f"{name} must be a tuple of non-empty references")
            if len(set(values)) != len(values):
                raise VentureEvaluationError(f"{name} must contain unique references")
        if not set(self.approved_task_package_refs).issubset(
            set(self.department_task_definition_refs)
        ):
            raise VentureEvaluationError(
                "Approved task package references must exist in the department catalog"
            )
        if self.status == VentureTaskCatalogReadinessStatus.CATALOG_NOT_SUPPLIED:
            if self.department_task_definition_refs or self.approved_task_package_refs:
                raise VentureEvaluationError("A missing catalog cannot contain task references")
        elif self.status == VentureTaskCatalogReadinessStatus.TASK_DEFINITIONS_MISSING:
            if self.department_task_definition_refs or self.approved_task_package_refs:
                raise VentureEvaluationError("A catalog without department tasks cannot contain task references")
        elif self.status == VentureTaskCatalogReadinessStatus.NO_APPROVED_TASK_PACKAGE:
            if not self.department_task_definition_refs or self.approved_task_package_refs:
                raise VentureEvaluationError("No-approved-package status requires draft/non-approved task definitions")
        elif self.status == VentureTaskCatalogReadinessStatus.EXPLICIT_BINDING_REQUIRED:
            if not self.approved_task_package_refs:
                raise VentureEvaluationError("Explicit binding requires at least one approved task package")


@dataclass(frozen=True, slots=True)
class VentureTaskCatalogReadinessReport:
    """Immutable catalog-readiness facts; never authorizes task lifecycle actions."""

    plan_id: str
    venture_brief_id: str
    scope: Scope
    items: tuple[VentureTaskCatalogReadinessItem, ...]
    task_creation_authorized: bool = False
    assignment_authorized: bool = False
    dispatch_authorized: bool = False

    def __post_init__(self) -> None:
        for name in ("plan_id", "venture_brief_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureEvaluationError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise VentureEvaluationError("A Foundation scope is required")
        if not isinstance(self.items, tuple) or not self.items:
            raise VentureEvaluationError("At least one catalog-readiness item is required")
        if any(not isinstance(item, VentureTaskCatalogReadinessItem) for item in self.items):
            raise VentureEvaluationError("Every readiness item must use the declared contract")
        refs = tuple(item.source_work_package_id for item in self.items)
        if len(set(refs)) != len(refs):
            raise VentureEvaluationError("Work-package readiness items must be unique")
        if self.task_creation_authorized or self.assignment_authorized or self.dispatch_authorized:
            raise VentureEvaluationError("Catalog readiness must never authorize task lifecycle actions")


def _is_approved_task_package(
    task,
    catalog: DepartmentCapabilityCatalog,
) -> bool:
    """Check every catalog component required by TaskEnvelopeCatalogBinder."""
    if task.status != CatalogStatus.APPROVED:
        return False
    service = catalog.get_service(task.service_id)
    prompt = catalog.get_prompt(task.prompt_package_id, task.prompt_package_version)
    evaluation = catalog.get_evaluation(
        task.evaluation_suite_id, task.evaluation_suite_version
    )
    if any(
        item.status != CatalogStatus.APPROVED
        for item in (service, prompt, evaluation)
    ):
        return False
    for tool_ref in task.allowed_tool_refs:
        tool_id, version = tool_ref.rsplit("@", 1)
        if catalog.get_tool(tool_id, version).status != CatalogStatus.APPROVED:
            return False
    return True


def assess_venture_task_catalog_readiness(
    preview: VentureTaskDraftPreviewSet,
    department_catalogs: Mapping[str, DepartmentCapabilityCatalog],
) -> VentureTaskCatalogReadinessReport:
    """Report catalog availability without guessing a package-to-task mapping.

    An approved task package is only a possible department candidate. A separate,
    explicit and reviewable mapping to the venture work package is still required
    before a caller may build an execution envelope or invoke task creation.
    """
    if not isinstance(preview, VentureTaskDraftPreviewSet):
        raise VentureEvaluationError("A VentureTaskDraftPreviewSet is required")
    if not isinstance(department_catalogs, Mapping):
        raise VentureEvaluationError("Department catalogs must be supplied as a mapping")

    catalogs: dict[str, DepartmentCapabilityCatalog] = {}
    for department_id, catalog in department_catalogs.items():
        if not isinstance(department_id, str) or not department_id.strip():
            raise VentureEvaluationError("Department catalog keys must be non-empty IDs")
        if not isinstance(catalog, DepartmentCapabilityCatalog):
            raise VentureEvaluationError("Every department catalog must be a DepartmentCapabilityCatalog")
        catalogs[department_id] = catalog

    items = []
    for proposal in preview.proposals:
        catalog = catalogs.get(proposal.department_id)
        if catalog is None:
            items.append(VentureTaskCatalogReadinessItem(
                source_work_package_id=proposal.source_work_package_id,
                department_id=proposal.department_id,
                status=VentureTaskCatalogReadinessStatus.CATALOG_NOT_SUPPLIED,
            ))
            continue

        tasks = tuple(
            task for task in catalog.tasks.values()
            if task.department_id == proposal.department_id
        )
        task_refs = tuple(
            f"{task.task_definition_id}@{task.version}" for task in tasks
        )
        if not tasks:
            items.append(VentureTaskCatalogReadinessItem(
                source_work_package_id=proposal.source_work_package_id,
                department_id=proposal.department_id,
                status=VentureTaskCatalogReadinessStatus.TASK_DEFINITIONS_MISSING,
            ))
            continue

        approved_refs = tuple(
            f"{task.task_definition_id}@{task.version}"
            for task in tasks
            if _is_approved_task_package(task, catalog)
        )
        status = (
            VentureTaskCatalogReadinessStatus.EXPLICIT_BINDING_REQUIRED
            if approved_refs
            else VentureTaskCatalogReadinessStatus.NO_APPROVED_TASK_PACKAGE
        )
        items.append(VentureTaskCatalogReadinessItem(
            source_work_package_id=proposal.source_work_package_id,
            department_id=proposal.department_id,
            status=status,
            department_task_definition_refs=task_refs,
            approved_task_package_refs=approved_refs,
        ))

    return VentureTaskCatalogReadinessReport(
        plan_id=preview.plan_id,
        venture_brief_id=preview.venture_brief_id,
        scope=preview.scope,
        items=tuple(items),
    )
