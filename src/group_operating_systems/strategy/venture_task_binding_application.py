"""Foundation-authorized persistence and review workflow for venture task bindings.

This application service composes the non-authorizing binding policy with trusted
Foundation scope checks, explicit role resolution, immutable SQLite records and
transactional audit. It does not create tasks or activate catalog packages.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import AbstractContextManager
from datetime import datetime, timezone
from typing import Callable, Mapping, Protocol
from uuid import uuid4

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_foundation.repository import AuditEvent
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.catalog import DepartmentCapabilityCatalog
from group_operating_systems.catalog.approval_application import PackageSnapshotResolver
from group_operating_systems.strategy.venture_evaluation import (
    SQLiteVentureEvaluationPlanRepository,
    VentureEvaluationNotFound,
    VentureEvaluationPlan,
)
from group_operating_systems.strategy.venture_task_catalog_readiness import (
    assess_venture_task_catalog_readiness,
)
from group_operating_systems.strategy.venture_task_draft_preview import (
    build_venture_task_draft_preview,
)
from group_operating_systems.strategy.venture_task_package_binding import (
    VentureTaskBindingError,
    VentureTaskPackageBindingProposal,
    VentureTaskPackageBindingReview,
    propose_venture_task_package_binding,
    review_venture_task_package_binding,
)


class VentureTaskBindingApplicationError(RuntimeError):
    """Application, persistence or composition boundary failure."""


class VentureTaskBindingNotFound(VentureTaskBindingApplicationError):
    pass


class VentureTaskBindingConflict(VentureTaskBindingApplicationError):
    pass


class VentureTaskBindingPermissionDenied(VentureTaskBindingApplicationError):
    pass


class VentureTaskBindingAuthorityResolver(Protocol):
    def resolve_preparer(self, employee_id: str, scope: Scope, department_id: str) -> str: ...
    def resolve_independent_reviewer(
        self, preparer_principal_id: str, scope: Scope, department_id: str,
    ) -> str: ...


class DepartmentCatalogBundleProvider(Protocol):
    def resolve(
        self, department_id: str, scope: Scope,
    ) -> tuple[DepartmentCapabilityCatalog, PackageSnapshotResolver]: ...


class SQLiteVentureTaskPackageBindingRepository:
    """Immutable proposal and one-review-per-proposal reference persistence."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A shared Foundation SQLite connection is required")
        self.connection = connection
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS venture_task_binding_proposals (
            binding_id TEXT PRIMARY KEY,
            plan_id TEXT NOT NULL,
            venture_brief_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            company_id TEXT,
            business_id TEXT,
            source_work_package_id TEXT NOT NULL,
            record_json TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_venture_task_bindings_plan
            ON venture_task_binding_proposals(plan_id, source_work_package_id);
        CREATE TABLE IF NOT EXISTS venture_task_binding_reviews (
            binding_id TEXT PRIMARY KEY,
            review_id TEXT NOT NULL UNIQUE,
            record_json TEXT NOT NULL,
            FOREIGN KEY(binding_id) REFERENCES venture_task_binding_proposals(binding_id)
        );
        CREATE TABLE IF NOT EXISTS venture_task_binding_task_links (
            binding_id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL UNIQUE,
            proposal_fingerprint TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(binding_id) REFERENCES venture_task_binding_proposals(binding_id)
        );
        """)

    @staticmethod
    def _serialize_proposal(proposal: VentureTaskPackageBindingProposal) -> str:
        data = {
            "binding_id": proposal.binding_id,
            "plan_id": proposal.plan_id,
            "venture_brief_id": proposal.venture_brief_id,
            "scope": {
                "group_id": proposal.scope.group_id,
                "company_id": proposal.scope.company_id,
                "business_id": proposal.scope.business_id,
            },
            "source_work_package_id": proposal.source_work_package_id,
            "department_id": proposal.department_id,
            "task_package_ref": proposal.task_package_ref,
            "package_fingerprint": proposal.package_fingerprint,
            "mapping_rationale": proposal.mapping_rationale,
            "deliverable_mappings": [list(item) for item in proposal.deliverable_mappings],
            "evidence_mappings": [[source, list(targets)] for source, targets in proposal.evidence_mappings],
            "dependency_binding_refs": [list(item) for item in proposal.dependency_binding_refs],
            "proposed_by_principal_id": proposal.proposed_by_principal_id,
            "proposed_at": proposal.proposed_at,
            "proposal_fingerprint": proposal.proposal_fingerprint,
        }
        return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _deserialize_proposal(raw: str) -> VentureTaskPackageBindingProposal:
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        )
        data["deliverable_mappings"] = tuple(tuple(item) for item in data["deliverable_mappings"])
        data["evidence_mappings"] = tuple(
            (item[0], tuple(item[1])) for item in data["evidence_mappings"]
        )
        data["dependency_binding_refs"] = tuple(
            tuple(item) for item in data["dependency_binding_refs"]
        )
        return VentureTaskPackageBindingProposal(**data)

    @staticmethod
    def _serialize_review(review: VentureTaskPackageBindingReview) -> str:
        data = {
            "review_id": review.review_id,
            "binding_id": review.binding_id,
            "proposal_fingerprint": review.proposal_fingerprint,
            "reviewer_principal_id": review.reviewer_principal_id,
            "outcome": review.outcome.value,
            "rationale": review.rationale,
            "reviewed_at": review.reviewed_at,
        }
        return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _deserialize_review(raw: str) -> VentureTaskPackageBindingReview:
        return VentureTaskPackageBindingReview(**json.loads(raw))

    def create_proposal(self, proposal: VentureTaskPackageBindingProposal) -> None:
        try:
            self.connection.execute(
                """INSERT INTO venture_task_binding_proposals
                   (binding_id, plan_id, venture_brief_id, group_id, company_id,
                    business_id, source_work_package_id, record_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    proposal.binding_id, proposal.plan_id, proposal.venture_brief_id,
                    proposal.scope.group_id, proposal.scope.company_id,
                    proposal.scope.business_id, proposal.source_work_package_id,
                    self._serialize_proposal(proposal),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise VentureTaskBindingConflict("Binding proposal already exists") from exc

    def get_proposal(self, binding_id: str) -> VentureTaskPackageBindingProposal:
        row = self.connection.execute(
            "SELECT record_json FROM venture_task_binding_proposals WHERE binding_id = ?",
            (binding_id,),
        ).fetchone()
        if row is None:
            raise VentureTaskBindingNotFound(binding_id)
        return self._deserialize_proposal(row[0])

    def get_review(self, binding_id: str) -> VentureTaskPackageBindingReview | None:
        row = self.connection.execute(
            "SELECT record_json FROM venture_task_binding_reviews WHERE binding_id = ?",
            (binding_id,),
        ).fetchone()
        return self._deserialize_review(row[0]) if row is not None else None

    def create_review(self, review: VentureTaskPackageBindingReview) -> None:
        try:
            self.connection.execute(
                """INSERT INTO venture_task_binding_reviews
                   (binding_id, review_id, record_json) VALUES (?, ?, ?)""",
                (review.binding_id, review.review_id, self._serialize_review(review)),
            )
        except sqlite3.IntegrityError as exc:
            raise VentureTaskBindingConflict("A review has already been recorded for this binding") from exc

    def attach_task(
        self, *, binding_id: str, task_id: str,
        proposal_fingerprint: str, created_at: str,
    ) -> None:
        try:
            self.connection.execute(
                """INSERT INTO venture_task_binding_task_links
                   (binding_id, task_id, proposal_fingerprint, created_at)
                   VALUES (?, ?, ?, ?)""",
                (binding_id, task_id, proposal_fingerprint, created_at),
            )
        except sqlite3.IntegrityError as exc:
            raise VentureTaskBindingConflict("A task is already linked to this binding or task ID") from exc

    def get_task_link(self, binding_id: str) -> tuple[str, str, str] | None:
        row = self.connection.execute(
            """SELECT task_id, proposal_fingerprint, created_at
               FROM venture_task_binding_task_links WHERE binding_id = ?""",
            (binding_id,),
        ).fetchone()
        return (row[0], row[1], row[2]) if row is not None else None

    def list_for_plan(self, plan_id: str) -> tuple[VentureTaskPackageBindingProposal, ...]:
        rows = self.connection.execute(
            """SELECT record_json FROM venture_task_binding_proposals
               WHERE plan_id = ? ORDER BY source_work_package_id, binding_id""",
            (plan_id,),
        ).fetchall()
        return tuple(self._deserialize_proposal(row[0]) for row in rows)


class VentureTaskPackageBindingApplicationService:
    """Foundation-authorized proposal/review orchestration; no execution operation exists."""

    def __init__(
        self,
        *,
        foundation,
        repository: SQLiteVentureTaskPackageBindingRepository,
        plan_repository: SQLiteVentureEvaluationPlanRepository,
        catalog_provider: DepartmentCatalogBundleProvider,
        authority_resolver: VentureTaskBindingAuthorityResolver,
        permission_refs: Mapping[str, str],
        clock: Callable[[], str] | None = None,
    ) -> None:
        if foundation is None or repository is None or plan_repository is None:
            raise ValueError("Foundation, binding repository and venture plan repository are mandatory")
        if set(permission_refs) != {"create", "read", "review"} or any(
            not isinstance(value, str) or not value.strip()
            for value in permission_refs.values()
        ):
            raise ValueError("Explicit create/read/review Foundation permission references are required")
        foundation_connection = getattr(foundation.repository, "connection", None)
        plan_connection = getattr(plan_repository, "connection", None)
        if (
            foundation_connection is None
            or foundation_connection is not repository.connection
            or foundation_connection is not plan_connection
        ):
            raise ValueError("Foundation, plan and binding repositories must share one SQLite connection")
        if catalog_provider is None or authority_resolver is None:
            raise ValueError("Catalog bundle provider and explicit authority resolver are mandatory")
        self.foundation = foundation
        self.repository = repository
        self.plan_repository = plan_repository
        self.catalog_provider = catalog_provider
        self.authority = authority_resolver
        self.permission_refs = {key: value.strip() for key, value in permission_refs.items()}
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())

    def _authorize(self, context: TrustedRequestContext, action: str, scope: Scope) -> str:
        if not isinstance(context, TrustedRequestContext):
            raise VentureTaskBindingPermissionDenied("Trusted request context is required")
        try:
            self.foundation.check_scope_access_as(
                context, permission=self.permission_refs[action], scope=scope,
            )
        except (AccessDeniedError, PermissionError) as exc:
            raise VentureTaskBindingPermissionDenied("Foundation denied binding access for this scope") from exc
        return context.principal.principal_id

    def _plan(self, plan_id: str) -> VentureEvaluationPlan:
        try:
            plan = self.plan_repository.get(plan_id)
        except VentureEvaluationNotFound as exc:
            raise VentureTaskBindingNotFound(plan_id) from exc
        if not isinstance(plan, VentureEvaluationPlan):
            raise VentureTaskBindingApplicationError("Plan repository returned an invalid record")
        return plan

    def _catalog_bundles(self, plan: VentureEvaluationPlan):
        catalogs = {}
        resolvers = {}
        for department_id in plan.selected_departments:
            bundle = self.catalog_provider.resolve(department_id, plan.scope)
            if not isinstance(bundle, tuple) or len(bundle) != 2:
                raise VentureTaskBindingApplicationError("Catalog provider must return (catalog, snapshot_resolver)")
            catalog, resolver = bundle
            if (
                not isinstance(catalog, DepartmentCapabilityCatalog)
                or resolver is None
                or getattr(resolver, "catalog", None) is not catalog
            ):
                raise VentureTaskBindingApplicationError("Catalog bundle is not authoritative or internally consistent")
            catalogs[department_id] = catalog
            resolvers[department_id] = resolver
        return catalogs, resolvers

    def create(
        self,
        context: TrustedRequestContext,
        *,
        plan_id: str,
        source_work_package_id: str,
        task_package_ref: str,
        mapping_rationale: str,
        deliverable_mappings: tuple[tuple[str, str], ...],
        evidence_mappings: tuple[tuple[str, tuple[str, ...]], ...],
        dependency_binding_refs: tuple[tuple[str, str], ...] = (),
    ) -> VentureTaskPackageBindingProposal:
        plan = self._plan(plan_id)
        actor = self._authorize(context, "create", plan.scope)
        work_package = next(
            (item for item in plan.work_packages if item.package_id == source_work_package_id),
            None,
        )
        if work_package is None:
            raise VentureTaskBindingNotFound(source_work_package_id)
        expected_preparer = self.authority.resolve_preparer(
            context.principal.employee_id, plan.scope, work_package.department_id,
        )
        if actor != expected_preparer:
            raise VentureTaskBindingPermissionDenied("Actor is not the resolved active binding preparer")

        preview = build_venture_task_draft_preview(plan)
        catalogs, resolvers = self._catalog_bundles(plan)
        readiness = assess_venture_task_catalog_readiness(preview, catalogs)
        existing = {
            binding_ref: self.repository.get_proposal(binding_ref)
            for _, binding_ref in dependency_binding_refs
        }
        proposal = propose_venture_task_package_binding(
            binding_id="VBP-" + uuid4().hex.upper(),
            plan=plan,
            preview=preview,
            readiness=readiness,
            department_catalog=catalogs[work_package.department_id],
            package_resolver=resolvers[work_package.department_id],
            source_work_package_id=source_work_package_id,
            task_package_ref=task_package_ref,
            mapping_rationale=mapping_rationale,
            deliverable_mappings=deliverable_mappings,
            evidence_mappings=evidence_mappings,
            dependency_binding_refs=dependency_binding_refs,
            existing_bindings=existing,
            proposed_by_principal_id=actor,
            proposed_at=self.clock(),
        )
        with self.foundation.repository.transaction():
            self.repository.create_proposal(proposal)
            self.foundation.repository.append_audit(AuditEvent(
                event_id="audit:venture-task-binding:create:" + uuid4().hex,
                actor_id=context.principal.employee_id,
                action="venture.task_binding.proposed",
                resource_type="venture_task_binding",
                resource_id=proposal.binding_id,
                scope_key=self._scope_key(plan.scope),
                outcome="proposed",
            ))
        return proposal

    def review(
        self,
        context: TrustedRequestContext,
        binding_id: str,
        *,
        approved: bool,
        rationale: str,
    ) -> VentureTaskPackageBindingReview:
        proposal = self.repository.get_proposal(binding_id)
        plan = self._plan(proposal.plan_id)
        if plan.scope != proposal.scope or plan.venture_brief_id != proposal.venture_brief_id:
            raise VentureTaskBindingApplicationError("Binding proposal no longer matches its source plan")
        actor = self._authorize(context, "review", proposal.scope)
        expected_reviewer = self.authority.resolve_independent_reviewer(
            proposal.proposed_by_principal_id, proposal.scope, proposal.department_id,
        )
        if actor != expected_reviewer:
            raise VentureTaskBindingPermissionDenied("Actor is not the resolved independent binding reviewer")

        catalogs, resolvers = self._catalog_bundles(plan)
        dependency_proposals = {}
        dependency_reviews = {}
        for _, dependency_ref in proposal.dependency_binding_refs:
            dependency_proposals[dependency_ref] = self.repository.get_proposal(dependency_ref)
            dependency_review = self.repository.get_review(dependency_ref)
            if dependency_review is not None:
                dependency_reviews[dependency_ref] = dependency_review

        review = review_venture_task_package_binding(
            proposal,
            review_id="VBR-" + uuid4().hex.upper(),
            reviewer_principal_id=actor,
            approved=approved,
            rationale=rationale,
            reviewed_at=self.clock(),
            department_catalog=catalogs[proposal.department_id],
            package_resolver=resolvers[proposal.department_id],
            dependency_proposals=dependency_proposals,
            dependency_reviews=dependency_reviews,
            dependency_catalogs=catalogs,
            dependency_package_resolvers=resolvers,
        )
        with self.foundation.repository.transaction():
            self.repository.create_review(review)
            self.foundation.repository.append_audit(AuditEvent(
                event_id="audit:venture-task-binding:review:" + uuid4().hex,
                actor_id=context.principal.employee_id,
                action="venture.task_binding.reviewed",
                resource_type="venture_task_binding",
                resource_id=proposal.binding_id,
                scope_key=self._scope_key(proposal.scope),
                outcome=review.outcome.value,
                reason=review.rationale,
            ))
        return review

    def get(
        self, context: TrustedRequestContext, binding_id: str,
    ) -> tuple[VentureTaskPackageBindingProposal, VentureTaskPackageBindingReview | None]:
        proposal = self.repository.get_proposal(binding_id)
        self._authorize(context, "read", proposal.scope)
        with self.foundation.repository.transaction():
            self.foundation.repository.append_audit(AuditEvent(
                event_id="audit:venture-task-binding:read:" + uuid4().hex,
                actor_id=context.principal.employee_id,
                action="venture.task_binding.read",
                resource_type="venture_task_binding",
                resource_id=binding_id,
                scope_key=self._scope_key(proposal.scope),
                outcome="read",
            ))
        return proposal, self.repository.get_review(binding_id)

    def list_for_plan(
        self, context: TrustedRequestContext, plan_id: str,
    ) -> tuple[VentureTaskPackageBindingProposal, ...]:
        plan = self._plan(plan_id)
        self._authorize(context, "read", plan.scope)
        with self.foundation.repository.transaction():
            self.foundation.repository.append_audit(AuditEvent(
                event_id="audit:venture-task-binding:list:" + uuid4().hex,
                actor_id=context.principal.employee_id,
                action="venture.task_binding.list",
                resource_type="venture_evaluation_plan",
                resource_id=plan_id,
                scope_key=self._scope_key(plan.scope),
                outcome="read",
            ))
        return self.repository.list_for_plan(plan_id)

    @staticmethod
    def _scope_key(scope: Scope) -> str:
        return f"group:{scope.group_id}|company:{scope.company_id or '-'}|business:{scope.business_id or '-'}"
