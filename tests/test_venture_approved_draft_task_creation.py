"""Tests for independently permissioned Draft-task creation from approved bindings."""
import sqlite3
import unittest
from contextlib import contextmanager
from dataclasses import replace

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.repository import AuditEvent
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.catalog import CatalogStatus, DepartmentCapabilityCatalog, TaskEnvelopeCatalogBinder
from group_operating_systems.catalog.approval_application import DepartmentCatalogPackageSnapshotResolver
from group_operating_systems.catalog.seeds.operations import build_operations_catalog
from group_operating_systems.strategy.venture_evaluation import (
    IndependentReviewGate,
    SQLiteVentureEvaluationPlanRepository,
    VentureEvaluationPlan,
    VentureWorkPackage,
)
from group_operating_systems.strategy.venture_task_binding_application import (
    SQLiteVentureTaskPackageBindingRepository,
    VentureTaskPackageBindingApplicationService,
)
from group_operating_systems.strategy.venture_approved_draft_task_creation import (
    VentureApprovedDraftTaskCreationService,
    VentureDraftTaskCreationError,
)
from group_operating_systems.tasks.application import TaskCreationApplicationService, TaskCreationError
from group_operating_systems.tasks.sqlite_execution_contracts import SQLiteTaskExecutionContractRepository
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository


SCOPE = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
TASK_REF = "OPS-TASK-001@1.0.0"


def context(principal_id, employee_id=None):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id,
            employee_id=employee_id or "EMP-" + principal_id,
            issuer="https://draft-task-test.invalid",
            subject=principal_id,
        ),
        authenticated_at="2026-11-29T10:00:00Z",
        authentication_method="test-fixture",
        expires_at=1_900_000_000,
        session_id="session-" + principal_id,
    )


class FoundationRepository:
    def __init__(self, connection):
        self.connection = connection
        connection.execute(
            """CREATE TABLE draft_task_audit (
                event_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL,
                action TEXT NOT NULL, resource_id TEXT NOT NULL,
                scope_key TEXT NOT NULL, outcome TEXT NOT NULL
            )"""
        )

    @contextmanager
    def transaction(self):
        with self.connection:
            yield

    def append_audit(self, event: AuditEvent):
        self.connection.execute(
            """INSERT INTO draft_task_audit
               (event_id, actor_id, action, resource_id, scope_key, outcome)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (event.event_id, event.actor_id, event.action, event.resource_id,
             event.scope_key, event.outcome),
        )


class FakeFoundation:
    def __init__(self, connection):
        self.repository = FoundationRepository(connection)
        self.allowed = {
            "binding.create": {"PREPARER"},
            "binding.review": {"REVIEWER"},
            "binding.read": {"PREPARER", "REVIEWER", "TASK-CREATOR"},
        }

    def check_scope_access_as(self, request_context, *, permission, scope):
        if request_context.principal.principal_id not in self.allowed.get(permission, set()):
            raise PermissionError("explicit binding permission missing")


class ContextVerifier:
    def verify(self, value):
        return value


class ScopedAuthorizer:
    def __init__(self):
        self.allowed = {
            "venture.binding.create_draft_task": {"EMP-TASK-CREATOR"},
            "task.create": {"EMP-TASK-CREATOR"},
        }
        self.calls = []

    def require_scope(self, actor_id, permission, scope):
        self.calls.append((actor_id, permission, scope))
        if actor_id not in self.allowed.get(permission, set()):
            raise PermissionError("explicit task permission missing")


class AuditSink:
    def __init__(self):
        self.events = []

    def record_task_created(self, **event):
        self.events.append(event)


class CatalogProvider:
    def __init__(self, catalog):
        self.catalog = catalog
        self.resolver = DepartmentCatalogPackageSnapshotResolver(catalog)

    def resolve(self, department_id, scope):
        if department_id != "D01":
            raise ValueError("Unexpected department")
        return self.catalog, self.resolver


class BindingAuthority:
    def resolve_preparer(self, employee_id, scope, department_id):
        return "PREPARER"

    def resolve_independent_reviewer(self, preparer_principal_id, scope, department_id):
        return "REVIEWER"


class DraftCreatorResolver:
    def resolve_creator(self, employee_id, scope, department_id):
        return "TASK-CREATOR"


class VentureApprovedDraftTaskCreationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        draft = build_operations_catalog()
        self.catalog = DepartmentCapabilityCatalog(
            services=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.services.values()),
            tasks=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tasks.values()),
            prompts=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.prompts.values()),
            tools=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tools.values()),
            evaluations=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.evaluations.values()),
        )
        self.foundation = FakeFoundation(self.connection)
        self.plan_repository = SQLiteVentureEvaluationPlanRepository(self.connection)
        self.binding_repository = SQLiteVentureTaskPackageBindingRepository(self.connection)
        self.provider = CatalogProvider(self.catalog)
        self.plan = VentureEvaluationPlan(
            plan_id="VEP-DRAFT-CREATION",
            venture_brief_id="VBI-DRAFT-CREATION",
            scope=SCOPE,
            venture_kind="operations workflow",
            selected_departments=("D01",),
            selection_reasons=(("D01", "Required operating workstream"),),
            work_packages=(
                VentureWorkPackage(
                    package_id="D01-BASE", department_id="D01",
                    purpose="Prepare the base operating workflow.",
                    deliverable_contracts=("intake_result",),
                    evidence_requirements=("request provenance",),
                ),
                VentureWorkPackage(
                    package_id="D01-DEPENDENT", department_id="D01",
                    purpose="Prepare dependent operating controls.",
                    deliverable_contracts=("control_result",),
                    evidence_requirements=("control evidence",),
                    depends_on=("D01-BASE",),
                ),
            ),
            independent_review=IndependentReviewGate(),
        )
        self.plan_repository.create(self.plan)
        self.connection.commit()
        self.binding_service = VentureTaskPackageBindingApplicationService(
            foundation=self.foundation,
            repository=self.binding_repository,
            plan_repository=self.plan_repository,
            catalog_provider=self.provider,
            authority_resolver=BindingAuthority(),
            permission_refs={
                "create": "binding.create",
                "read": "binding.read",
                "review": "binding.review",
            },
            clock=lambda: "2026-11-29T10:01:00Z",
        )
        self.task_repository = SQLiteTaskRepository(self.connection)
        self.contract_repository = SQLiteTaskExecutionContractRepository(
            self.connection, self.task_repository,
        )
        self.context_verifier = ContextVerifier()
        self.authorizer = ScopedAuthorizer()
        self.task_audit = AuditSink()
        self.task_creation = TaskCreationApplicationService(
            context_verifier=self.context_verifier,
            authorizer=self.authorizer,
            package_binder=TaskEnvelopeCatalogBinder(self.catalog),
            task_repository=self.task_repository,
            contract_repository=self.contract_repository,
            audit_sink=self.task_audit,
            transaction_context=lambda: self.connection,
            create_permission_ref="task.create",
        )
        self.service = VentureApprovedDraftTaskCreationService(
            context_verifier=self.context_verifier,
            authorizer=self.authorizer,
            creator_resolver=DraftCreatorResolver(),
            binding_repository=self.binding_repository,
            plan_repository=self.plan_repository,
            catalog_provider=self.provider,
            task_creation=self.task_creation,
            draft_creation_permission_ref="venture.binding.create_draft_task",
            clock=lambda: "2026-11-29T10:02:00Z",
        )
        self.task_definition = self.catalog.get_task("OPS-TASK-001", "1.0.0")

    def tearDown(self):
        self.connection.close()

    def create_binding(self, package_id, dependency_refs=()):
        work_package = next(item for item in self.plan.work_packages if item.package_id == package_id)
        deliverables = tuple(
            (item, self.task_definition.output_contract_ref)
            for item in work_package.deliverable_contracts
        )
        criteria = self.task_definition.acceptance_criteria
        evidence = tuple(
            (item, (criteria[index % len(criteria)],))
            for index, item in enumerate(work_package.evidence_requirements)
        )
        return self.binding_service.create(
            context("PREPARER", "EMP-PREPARER"),
            plan_id=self.plan.plan_id,
            source_work_package_id=package_id,
            task_package_ref=TASK_REF,
            mapping_rationale="Explicit reviewed mapping to the approved Operations task.",
            deliverable_mappings=deliverables,
            evidence_mappings=evidence,
            dependency_binding_refs=dependency_refs,
        )

    def approve_binding(self, proposal):
        return self.binding_service.review(
            context("REVIEWER", "EMP-REVIEWER"),
            proposal.binding_id,
            approved=True,
            rationale="Independent review approved the exact mapping.",
        )

    def creator_context(self):
        return context("TASK-CREATOR", "EMP-TASK-CREATOR")

    def test_creates_only_unassigned_draft_task_with_approved_contract_and_audit(self):
        proposal = self.create_binding("D01-BASE")
        self.approve_binding(proposal)
        task = self.service.create_draft(
            self.creator_context(), proposal.binding_id,
            inputs={"request_id": "REQ-001"},
            priority="high",
        )
        envelope = self.contract_repository.get(task.task_id)
        self.assertEqual(AssignmentStatus.DRAFT, task.status)
        self.assertIsNone(task.assignee_id)
        self.assertEqual(AssignmentStatus.DRAFT, envelope.status)
        self.assertIsNone(envelope.assignee_ref)
        self.assertEqual(self.creator_context().principal.principal_id, envelope.requester_ref)
        self.assertEqual("venture-binding:" + proposal.binding_id, envelope.correlation_id)
        self.assertEqual("venture-binding:" + proposal.binding_id, envelope.idempotency_key)
        self.assertEqual(1, len(self.task_audit.events))
        self.assertEqual("task.create", self.authorizer.calls[-1][1])

    def test_unreviewed_or_rejected_binding_cannot_create_task(self):
        unreviewed = self.create_binding("D01-BASE")
        with self.assertRaises(VentureDraftTaskCreationError):
            self.service.create_draft(self.creator_context(), unreviewed.binding_id, inputs={})
        rejected = self.create_binding("D01-BASE")
        self.binding_service.review(
            context("REVIEWER", "EMP-REVIEWER"),
            rejected.binding_id,
            approved=False,
            rationale="Mapping rejected.",
        )
        with self.assertRaises(VentureDraftTaskCreationError):
            self.service.create_draft(self.creator_context(), rejected.binding_id, inputs={})
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM group_task_records"
        ).fetchone()[0])

    def test_requires_both_dedicated_binding_grant_and_task_create_grant(self):
        proposal = self.create_binding("D01-BASE")
        self.approve_binding(proposal)
        self.authorizer.allowed["venture.binding.create_draft_task"] = set()
        with self.assertRaisesRegex(VentureDraftTaskCreationError, "denied Draft-task"):
            self.service.create_draft(self.creator_context(), proposal.binding_id, inputs={})
        self.authorizer.allowed["venture.binding.create_draft_task"] = {"EMP-TASK-CREATOR"}
        self.authorizer.allowed["task.create"] = set()
        with self.assertRaisesRegex(VentureDraftTaskCreationError, "Governed Draft-task creation"):
            self.service.create_draft(self.creator_context(), proposal.binding_id, inputs={})
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM group_task_records"
        ).fetchone()[0])

    def test_creator_must_be_independent_from_proposer_and_reviewer(self):
        proposal = self.create_binding("D01-BASE")
        self.approve_binding(proposal)
        self.service.creator_resolver = type(
            "SelfReviewer", (), {"resolve_creator": lambda *_: "REVIEWER"}
        )()
        with self.assertRaisesRegex(VentureDraftTaskCreationError, "independent"):
            self.service.create_draft(
                context("REVIEWER", "EMP-TASK-CREATOR"),
                proposal.binding_id,
                inputs={},
            )

    def test_dependent_task_requires_approved_prerequisite_binding_and_created_task(self):
        base = self.create_binding("D01-BASE")
        dependent = self.create_binding(
            "D01-DEPENDENT",
            dependency_refs=(("D01-BASE", base.binding_id),),
        )
        self.approve_binding(base)
        self.approve_binding(dependent)
        with self.assertRaisesRegex(VentureDraftTaskCreationError, "must exist"):
            self.service.create_draft(self.creator_context(), dependent.binding_id, inputs={})
        base_task = self.service.create_draft(
            self.creator_context(), base.binding_id, inputs={"base": True},
        )
        dependent_task = self.service.create_draft(
            self.creator_context(), dependent.binding_id, inputs={"dependent": True},
        )
        dependent_envelope = self.contract_repository.get(dependent_task.task_id)
        self.assertEqual((base_task.task_id,), dependent_envelope.dependencies)

    def test_retry_is_idempotent_but_different_payload_is_rejected(self):
        proposal = self.create_binding("D01-BASE")
        self.approve_binding(proposal)
        first = self.service.create_draft(
            self.creator_context(), proposal.binding_id, inputs={"request_id": "REQ-001"},
        )
        second = self.service.create_draft(
            self.creator_context(), proposal.binding_id, inputs={"request_id": "REQ-001"},
        )
        self.assertEqual(first, second)
        self.assertEqual(1, len(self.task_audit.events))
        with self.assertRaisesRegex(VentureDraftTaskCreationError, "different task record"):
            self.service.create_draft(
                self.creator_context(), proposal.binding_id, inputs={"request_id": "REQ-OTHER"},
            )

    def test_creator_must_have_active_context(self):
        proposal = self.create_binding("D01-BASE")
        self.approve_binding(proposal)
        self.context_verifier.verify = lambda _: (_ for _ in ()).throw(RuntimeError("revoked"))
        with self.assertRaisesRegex(VentureDraftTaskCreationError, "invalid or inactive"):
            self.service.create_draft(self.creator_context(), proposal.binding_id, inputs={})


if __name__ == "__main__":
    unittest.main()
