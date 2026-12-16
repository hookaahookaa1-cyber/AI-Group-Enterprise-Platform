"""Pure, non-persistent decomposition of TIA coverage requirements into research layers.

This module creates a deterministic planning DAG only. It does not select D03
sources, schedule workers, persist task/run state, call providers, or authorize
execution. Every task remains a draft regardless of its planning frontier.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
import json

from group_foundation.models import Scope

from .planner import TIAResearchPlanDraft


class ResearchLayer(StrEnum):
    COVERAGE_GAP_ASSESSMENT = "coverage_gap_assessment"
    MARKET_CONTEXT = "market_context"
    COMPANY_DISCOVERY = "company_discovery"
    WEBSITE_INTELLIGENCE = "website_intelligence"
    EVIDENCE_REVIEW = "evidence_review"
    COMPLETENESS_REVIEW = "completeness_review"


class ResearchTaskDisposition(StrEnum):
    DRAFT = "draft"
    BLOCKED_BY_DEPENDENCY = "blocked_by_dependency"


@dataclass(frozen=True, slots=True)
class ResearchLayerTask:
    """One deterministic, non-runnable task placeholder in a research DAG."""

    task_id: str
    layer: ResearchLayer
    geography_role: str
    country: str
    product_name: str
    depends_on: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    disposition: ResearchTaskDisposition = ResearchTaskDisposition.DRAFT
    execution_enabled: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or len(self.task_id) != 64:
            raise ValueError("task_id must be a SHA-256 hex digest")
        try:
            int(self.task_id, 16)
        except ValueError as exc:
            raise ValueError("task_id must be a SHA-256 hex digest") from exc
        if not isinstance(self.layer, ResearchLayer):
            raise ValueError("layer must be a ResearchLayer")
        for name in ("geography_role", "country", "product_name"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if (
            not isinstance(self.depends_on, tuple)
            or any(not isinstance(item, str) or not item.strip() for item in self.depends_on)
            or len(set(self.depends_on)) != len(self.depends_on)
        ):
            raise ValueError("depends_on must be a unique immutable tuple of non-empty task IDs")
        if self.source_ids:
            raise ValueError("the planning-only layer planner cannot select source IDs")
        if self.disposition is not ResearchTaskDisposition.DRAFT:
            raise ValueError("tasks remain DRAFT until a separately authorized run lifecycle exists")
        if self.execution_enabled:
            raise ValueError("planning-only tasks cannot enable execution")


@dataclass(frozen=True, slots=True)
class TIALayeredResearchPlanDraft:
    """Immutable task DAG bound to one exact TIA request version and scope."""

    request_id: str
    request_version: int
    scope: Scope
    product_name: str
    coverage_plan: TIAResearchPlanDraft
    tasks: tuple[ResearchLayerTask, ...]
    blocking_gaps: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("request_id is required")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be positive")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation Scope is required")
        if not isinstance(self.coverage_plan, TIAResearchPlanDraft):
            raise ValueError("the existing TIA coverage plan is required")
        if (
            self.coverage_plan.request_id != self.request_id
            or self.coverage_plan.request_version != self.request_version
            or self.coverage_plan.scope != self.scope
            or self.coverage_plan.product_name != self.product_name
        ):
            raise ValueError("layered plan identity must exactly match its coverage plan")
        if not isinstance(self.tasks, tuple) or any(not isinstance(task, ResearchLayerTask) for task in self.tasks):
            raise ValueError("tasks must be an immutable tuple of ResearchLayerTask values")
        ids = tuple(task.task_id for task in self.tasks)
        if len(set(ids)) != len(ids):
            raise ValueError("task IDs must be unique")

        expected_geographies = {
            (requirement.geography_role.value, requirement.country)
            for requirement in self.coverage_plan.requirements
        }
        expected_task_keys = {
            (role, country, layer)
            for role, country in expected_geographies
            for layer in ResearchLayer
        }
        actual_task_keys = tuple(
            (task.geography_role, task.country, task.layer)
            for task in self.tasks
        )
        if len(set(actual_task_keys)) != len(actual_task_keys) or set(actual_task_keys) != expected_task_keys:
            raise ValueError("tasks must contain exactly one of each research layer for every explicit geography requirement")
        for task in self.tasks:
            if task.product_name != self.product_name:
                raise ValueError("every task must preserve the exact plan product")
            expected_id = TIALayeredResearchPlanBuilder._task_id(
                self.coverage_plan, task.geography_role, task.country, task.layer
            )
            if task.task_id != expected_id:
                raise ValueError("task ID must match its exact request, scope, product, geography and layer identity")

        tasks_by_id = {task.task_id: task for task in self.tasks}
        known = set(ids)
        if any(dependency not in known for task in self.tasks for dependency in task.depends_on):
            raise ValueError("every dependency must reference a task in this plan")
        for task in self.tasks:
            for dependency_id in task.depends_on:
                dependency = tasks_by_id[dependency_id]
                if (
                    dependency.geography_role != task.geography_role
                    or dependency.country != task.country
                    or dependency.product_name != task.product_name
                ):
                    raise ValueError("task dependencies must remain within the same product and exact geography role/country")

        # The public immutable draft can be constructed independently of the
        # builder, so validate the graph invariant here rather than relying on
        # the builder's current topological construction order.
        dependencies_by_task = {task.task_id: task.depends_on for task in self.tasks}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(task_id: str) -> None:
            if task_id in visiting:
                raise ValueError("task dependencies must form an acyclic DAG")
            if task_id in visited:
                return
            visiting.add(task_id)
            for dependency in dependencies_by_task[task_id]:
                visit(dependency)
            visiting.remove(task_id)
            visited.add(task_id)

        for task_id in ids:
            visit(task_id)

        if not isinstance(self.blocking_gaps, tuple) or any(
            not isinstance(gap, str) or not gap.strip() for gap in self.blocking_gaps
        ):
            raise ValueError("blocking_gaps must contain non-empty strings")
        if any(task.execution_enabled or task.source_ids for task in self.tasks):
            raise ValueError("a planning draft cannot enable execution or select sources")

    @property
    def is_blocked(self) -> bool:
        return bool(self.blocking_gaps)

    @property
    def execution_enabled(self) -> bool:
        return False

    def next_planning_frontier(self, completed_task_ids: tuple[str, ...] = ()) -> tuple[ResearchLayerTask, ...]:
        """Return dependency-ready draft placeholders, never executable work.

        The caller-supplied completion set is only a planning simulation. This
        method neither records completion nor verifies D03 review/approval.
        """
        if not isinstance(completed_task_ids, tuple) or any(
            not isinstance(item, str) or not item for item in completed_task_ids
        ):
            raise ValueError("completed_task_ids must be a tuple of non-empty task IDs")
        if len(set(completed_task_ids)) != len(completed_task_ids):
            raise ValueError("completed_task_ids must be unique")
        known = {task.task_id for task in self.tasks}
        if not set(completed_task_ids).issubset(known):
            raise ValueError("completed_task_ids contain tasks outside this plan")
        completed = set(completed_task_ids)
        tasks_by_id = {task.task_id: task for task in self.tasks}
        if any(
            not set(tasks_by_id[task_id].depends_on).issubset(completed)
            for task_id in completed
        ):
            raise ValueError("completed_task_ids must be dependency-closed")
        return tuple(
            task for task in self.tasks
            if task.task_id not in completed and set(task.depends_on).issubset(completed)
        )


class TIALayeredResearchPlanBuilder:
    """Decompose an existing coverage draft into deterministic per-geography layers."""

    _LAYERS = (
        ResearchLayer.COVERAGE_GAP_ASSESSMENT,
        ResearchLayer.MARKET_CONTEXT,
        ResearchLayer.COMPANY_DISCOVERY,
        ResearchLayer.WEBSITE_INTELLIGENCE,
        ResearchLayer.EVIDENCE_REVIEW,
        ResearchLayer.COMPLETENESS_REVIEW,
    )

    def build(self, coverage_plan: TIAResearchPlanDraft) -> TIALayeredResearchPlanDraft:
        if not isinstance(coverage_plan, TIAResearchPlanDraft):
            raise TypeError("coverage_plan must be a TIAResearchPlanDraft")

        tasks: list[ResearchLayerTask] = []
        for requirement in coverage_plan.requirements:
            prior: dict[ResearchLayer, str] = {}
            for layer in self._LAYERS:
                if layer is ResearchLayer.COVERAGE_GAP_ASSESSMENT:
                    dependencies: tuple[str, ...] = ()
                elif layer in {ResearchLayer.MARKET_CONTEXT, ResearchLayer.COMPANY_DISCOVERY}:
                    dependencies = (prior[ResearchLayer.COVERAGE_GAP_ASSESSMENT],)
                elif layer is ResearchLayer.WEBSITE_INTELLIGENCE:
                    dependencies = (prior[ResearchLayer.COMPANY_DISCOVERY],)
                elif layer is ResearchLayer.EVIDENCE_REVIEW:
                    dependencies = (
                        prior[ResearchLayer.MARKET_CONTEXT],
                        prior[ResearchLayer.COMPANY_DISCOVERY],
                        prior[ResearchLayer.WEBSITE_INTELLIGENCE],
                    )
                else:
                    dependencies = (prior[ResearchLayer.EVIDENCE_REVIEW],)

                task_id = self._task_id(
                    coverage_plan,
                    requirement.geography_role.value,
                    requirement.country,
                    layer,
                )
                task = ResearchLayerTask(
                    task_id=task_id,
                    layer=layer,
                    geography_role=requirement.geography_role.value,
                    country=requirement.country,
                    product_name=coverage_plan.product_name,
                    depends_on=dependencies,
                )
                tasks.append(task)
                prior[layer] = task_id

        gaps = list(coverage_plan.blocking_gaps)
        if not coverage_plan.requirements:
            gaps.append("LAYERED_PLAN_NOT_CREATED_WITHOUT_EXPLICIT_GEOGRAPHY")
        elif coverage_plan.coverage_is_unknown:
            gaps.append("D03_GOVERNED_COVERAGE_UNKNOWN_SOURCE_SELECTION_DISABLED")
        gaps.append("PLANNING_ONLY_NO_PERSISTENCE_OR_EXECUTION_AUTHORIZED")

        return TIALayeredResearchPlanDraft(
            request_id=coverage_plan.request_id,
            request_version=coverage_plan.request_version,
            scope=coverage_plan.scope,
            product_name=coverage_plan.product_name,
            coverage_plan=coverage_plan,
            tasks=tuple(tasks),
            blocking_gaps=tuple(dict.fromkeys(gaps)),
        )

    @staticmethod
    def _task_id(
        plan: TIAResearchPlanDraft,
        geography_role: str,
        country: str,
        layer: ResearchLayer,
    ) -> str:
        identity = {
            "request_id": plan.request_id,
            "request_version": plan.request_version,
            "scope": {
                "group_id": plan.scope.group_id,
                "company_id": plan.scope.company_id,
                "business_id": plan.scope.business_id,
            },
            "product_name": plan.product_name,
            "geography_role": geography_role,
            "country": country,
            "layer": layer.value,
        }
        encoded = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return sha256(encoded).hexdigest()
