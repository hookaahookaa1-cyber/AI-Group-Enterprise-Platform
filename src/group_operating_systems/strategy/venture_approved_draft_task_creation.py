"""Permissioned conversion of an independently approved venture binding into a Draft task.

The service revalidates the binding, source plan, catalog package and prerequisite
bindings before delegating to the existing TaskCreationApplicationService. It
creates one unassigned Draft task only; assignment and dispatch remain separate.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Callable, Protocol

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.catalog.approval_application import CatalogPackageSnapshot
from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
from group_operating_systems.strategy.venture_evaluation import (
    SQLiteVentureEvaluationPlanRepository,
    VentureEvaluationNotFound,
)
from group_operating_systems.strategy.venture_task_binding_application import (
    SQLiteVentureTaskPackageBindingRepository,
    VentureTaskBindingNotFound,
)
from group_operating_systems.strategy.venture_task_catalog_readiness import (
    assess_venture_task_catalog_readiness,
)
from group_operating_systems.strategy.venture_task_draft_preview import (
    build_venture_task_draft_preview,
)
from group_operating_systems.strategy.venture_task_package_binding import (
    VentureTaskBindingError,
    VentureTaskBindingReviewOutcome,
    propose_venture_task_package_binding,
)
from group_operating_systems.tasks.application import (
    ScopedTaskAuthorizer,
    TaskCreationApplicationService,
    TaskCreationError,
    TrustedRequestContextVerifier,
)
from group_operating_systems.tasks.contracts import TaskExecutionEnvelope
from group_operating_systems.tasks.models import TaskRecord
from group_operating_systems.tasks.sqlite_execution_contracts import (
    TaskExecutionContractNotFound,
)
from group_operating_systems.tasks.sqlite_repository import TaskNotFound


class VentureDraftTaskCreationError(RuntimeError):
    """Approved venture binding could not be converted into a Draft task."""


class VentureDraftTaskCreationPermissionDenied(VentureDraftTaskCreationError):
    """Foundation denied the dedicated binding or task-creation authority."""


class VentureDraftTaskCreatorResolver(Protocol):
    def resolve_creator(
        self, employee_id: str, scope: Scope, department_id: str,
    ) -> str:
        """Resolve the active authorized task creator principal for this scope."""
        ...


class VentureApprovedDraftTaskCreationService:
    """Create one unassigned Draft task from an approved binding under two grants."""

    def __init__(
        self,
        *,
        context_verifier: TrustedRequestContextVerifier,
        authorizer: ScopedTaskAuthorizer,
        creator_resolver: VentureDraftTaskCreatorResolver,
        binding_repository: SQLiteVentureTaskPackageBindingRepository,
        plan_repository: SQLiteVentureEvaluationPlanRepository,
        catalog_provider,
        task_creation: TaskCreationApplicationService,
        draft_creation_permission_ref: str,
        clock: Callable[[], str] | None = None,
    ) -> None:
        if not isinstance(draft_creation_permission_ref, str) or not draft_creation_permission_ref.strip():
            raise ValueError("An explicit venture-binding-to-Draft-task permission is required")
        if not isinstance(binding_repository, SQLiteVentureTaskPackageBindingRepository):
            raise TypeError("Binding repository is required")
        if not isinstance(plan_repository, SQLiteVentureEvaluationPlanRepository):
            raise TypeError("Venture evaluation plan repository is required")
        if not isinstance(task_creation, TaskCreationApplicationService):
            raise TypeError("Existing governed TaskCreationApplicationService is required")
        connection = binding_repository.connection
        if (
            getattr(plan_repository, "connection", None) is not connection
            or getattr(task_creation.task_repository, "_connection", None) is not connection
            or getattr(task_creation.contract_repository, "_connection", None) is not connection
        ):
            raise ValueError("Plan, binding, task and task-contract repositories must share one SQLite connection")
        if context_verifier is None or authorizer is None or creator_resolver is None or catalog_provider is None:
            raise ValueError("Trusted context, scoped authorizer, creator resolver and catalog provider are mandatory")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.creator_resolver = creator_resolver
        self.bindings = binding_repository
        self.plans = plan_repository
        self.catalog_provider = catalog_provider
        self.task_creation = task_creation
        self.permission_ref = draft_creation_permission_ref.strip()
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())

    @staticmethod
    def task_id_for_binding(binding_id: str) -> str:
        digest = hashlib.sha256(binding_id.encode("utf-8")).hexdigest()[:24].upper()
        return "TASK-VBP-" + digest

    def create_draft(
        self,
        context: TrustedRequestContext,
        binding_id: str,
        *,
        inputs: Mapping[str, object],
        priority: str = "normal",
        due_at: str | None = None,
    ) -> TaskRecord:
        if not isinstance(context, TrustedRequestContext):
            raise VentureDraftTaskCreationError("Trusted request context is required")
        if not isinstance(inputs, Mapping):
            raise VentureDraftTaskCreationError("Task inputs must be an explicit mapping")
        if not isinstance(priority, str) or not priority.strip():
            raise VentureDraftTaskCreationError("An explicit task priority is required")
        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise VentureDraftTaskCreationError("Trusted request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise VentureDraftTaskCreationError("Context verifier returned an invalid trusted context")

        try:
            proposal = self.bindings.get_proposal(binding_id)
            review = self.bindings.get_review(binding_id)
        except VentureTaskBindingNotFound:
            raise
        if (
            review is None
            or review.outcome != VentureTaskBindingReviewOutcome.APPROVED
            or review.binding_id != proposal.binding_id
            or review.proposal_fingerprint != proposal.proposal_fingerprint
        ):
            raise VentureDraftTaskCreationError("An independent approved review of this exact binding is required")

        try:
            plan = self.plans.get(proposal.plan_id)
        except VentureEvaluationNotFound as exc:
            raise VentureDraftTaskCreationError("Source venture evaluation plan is unavailable") from exc
        if (
            plan.scope != proposal.scope
            or plan.venture_brief_id != proposal.venture_brief_id
            or plan.status != "draft"
            or plan.dispatch_authorized
        ):
            raise VentureDraftTaskCreationError("Binding no longer matches an eligible source venture plan")

        try:
            self.authorizer.require_scope(
                trusted.principal.employee_id,
                self.permission_ref,
                proposal.scope,
            )
        except Exception as exc:
            raise VentureDraftTaskCreationPermissionDenied("Foundation denied Draft-task creation from this binding") from exc

        expected_creator = self.creator_resolver.resolve_creator(
            trusted.principal.employee_id, proposal.scope, proposal.department_id,
        )
        if expected_creator != trusted.principal.principal_id:
            raise VentureDraftTaskCreationPermissionDenied("Actor is not the resolved active Draft-task creator")
        if trusted.principal.principal_id in {
            proposal.proposed_by_principal_id, review.reviewer_principal_id,
        }:
            raise VentureDraftTaskCreationPermissionDenied("Draft-task creator must be independent of proposer and reviewer")

        bundle = self.catalog_provider.resolve(proposal.department_id, proposal.scope)
        if not isinstance(bundle, tuple) or len(bundle) != 2:
            raise VentureDraftTaskCreationError("Authoritative department catalog bundle is unavailable")
        catalog, resolver = bundle
        if (
            not isinstance(catalog, DepartmentCapabilityCatalog)
            or resolver is None
            or getattr(resolver, "catalog", None) is not catalog
            or getattr(self.task_creation.package_binder, "catalog", None) is not catalog
        ):
            raise VentureDraftTaskCreationError("Task creation binder and current catalog bundle must be identical")
        snapshot = resolver.resolve(proposal.task_package_ref, proposal.scope)
        if (
            not isinstance(snapshot, CatalogPackageSnapshot)
            or snapshot.package_ref != proposal.task_package_ref
            or snapshot.scope != proposal.scope
            or snapshot.department_id != proposal.department_id
            or snapshot.fingerprint != proposal.package_fingerprint
        ):
            raise VentureDraftTaskCreationError("Approved task package changed after binding review")

        preview = build_venture_task_draft_preview(plan)
        readiness = assess_venture_task_catalog_readiness(preview, {proposal.department_id: catalog})
        work_package = next(
            (item for item in plan.work_packages if item.package_id == proposal.source_work_package_id),
            None,
        )
        if work_package is None:
            raise VentureDraftTaskCreationError("Source work package no longer exists")
        reconstructed = propose_venture_task_package_binding(
            binding_id=proposal.binding_id,
            plan=plan,
            preview=preview,
            readiness=readiness,
            department_catalog=catalog,
            package_resolver=resolver,
            source_work_package_id=proposal.source_work_package_id,
            task_package_ref=proposal.task_package_ref,
            mapping_rationale=proposal.mapping_rationale,
            deliverable_mappings=proposal.deliverable_mappings,
            evidence_mappings=proposal.evidence_mappings,
            dependency_binding_refs=proposal.dependency_binding_refs,
            existing_bindings={
                ref: self.bindings.get_proposal(ref)
                for _, ref in proposal.dependency_binding_refs
            },
            proposed_by_principal_id=proposal.proposed_by_principal_id,
            proposed_at=proposal.proposed_at,
        )
        if reconstructed.proposal_fingerprint != proposal.proposal_fingerprint:
            raise VentureDraftTaskCreationError("Binding proposal no longer matches its canonical source and catalog")

        dependency_task_ids = []
        for dependency_package_id, dependency_binding_id in proposal.dependency_binding_refs:
            dependency = self.bindings.get_proposal(dependency_binding_id)
            dependency_review = self.bindings.get_review(dependency_binding_id)
            if (
                dependency.source_work_package_id != dependency_package_id
                or dependency.plan_id != proposal.plan_id
                or dependency.scope != proposal.scope
                or dependency_review is None
                or dependency_review.outcome != VentureTaskBindingReviewOutcome.APPROVED
                or dependency_review.proposal_fingerprint != dependency.proposal_fingerprint
            ):
                raise VentureDraftTaskCreationError("Every prerequisite binding must be independently approved first")
            dependency_task_id = self.task_id_for_binding(dependency_binding_id)
            try:
                dependency_task = self.task_creation.task_repository.get(dependency_task_id)
                dependency_envelope = self.task_creation.contract_repository.get(dependency_task_id)
            except (TaskNotFound, TaskExecutionContractNotFound) as exc:
                raise VentureDraftTaskCreationError("Prerequisite Draft task must exist before dependent task creation") from exc
            if (
                dependency_task.scope != proposal.scope
                or dependency_envelope.correlation_id != "venture-binding:" + dependency_binding_id
                or dependency_envelope.status != AssignmentStatus.DRAFT
                or dependency_task.assignee_id is not None
            ):
                raise VentureDraftTaskCreationError("Prerequisite task does not match its approved binding")
            dependency_task_ids.append(dependency_task_id)

        task_definition_id, task_version = proposal.task_package_ref.rsplit("@", 1)
        definition = catalog.get_task(task_definition_id, task_version)
        task_id = self.task_id_for_binding(binding_id)
        try:
            existing = self.task_creation.task_repository.get(task_id)
        except TaskNotFound:
            existing = None
        try:
            existing_envelope = self.task_creation.contract_repository.get(task_id)
        except TaskExecutionContractNotFound:
            existing_envelope = None
        if (existing is None) != (existing_envelope is None):
            raise VentureDraftTaskCreationError("Task record and immutable execution contract are inconsistent")
        created_at = existing.created_at if existing is not None else self.clock()
        correlation_id = "venture-binding:" + binding_id
        envelope = TaskExecutionEnvelope(
            task_id=task_id,
            task_type=definition.task_type,
            task_type_version=definition.version,
            scope=proposal.scope,
            requester_ref=trusted.principal.principal_id,
            accountable_owner_ref=definition.owner_ref,
            objective=work_package.purpose,
            priority=priority.strip(),
            input_contract_ref=definition.input_contract_ref,
            inputs=dict(inputs),
            required_competencies=definition.required_competencies,
            required_capabilities=definition.required_capabilities,
            required_permission_refs=definition.required_permission_refs,
            allowed_tool_refs=definition.allowed_tool_refs,
            workflow_ref=definition.workflow_ref,
            output_contract_ref=definition.output_contract_ref,
            acceptance_criteria=definition.acceptance_criteria,
            idempotency_key="venture-binding:" + binding_id,
            correlation_id=correlation_id,
            created_at=created_at,
            updated_at=created_at,
            status=AssignmentStatus.DRAFT,
            assignee_ref=None,
            due_at=due_at,
            dependencies=tuple(dependency_task_ids),
            reviewer_ref=definition.reviewer_ref,
            approval_policy_ref=definition.approval_policy_ref,
        )
        task = TaskRecord(
            task_id=task_id,
            scope=proposal.scope,
            title=f"{proposal.department_id} – {proposal.source_work_package_id}",
            description=work_package.purpose,
            created_by=trusted.principal.employee_id,
            assignee_id=None,
            status=AssignmentStatus.DRAFT,
            due_at=due_at,
            version=1,
            created_at=created_at,
            updated_at=created_at,
            history=(),
        )

        # Enforce the existing task.create permission here as well as inside
        # TaskCreationApplicationService, so retries and new writes share the same gate.
        try:
            self.task_creation.authorizer.require_scope(
                trusted.principal.employee_id,
                self.task_creation.create_permission_ref,
                proposal.scope,
            )
        except Exception as exc:
            raise VentureDraftTaskCreationPermissionDenied(
                "Foundation denied task creation for this actor or scope"
            ) from exc

        # Stable task identity + idempotency key makes retries safe.
        if existing is not None:
            if existing != task or existing_envelope != envelope:
                raise VentureDraftTaskCreationError("Binding already produced a different task record")
            return existing

        try:
            return self.task_creation.create_task(trusted, task, envelope)
        except TaskCreationError as exc:
            raise VentureDraftTaskCreationError("Governed Draft-task creation was rejected") from exc
