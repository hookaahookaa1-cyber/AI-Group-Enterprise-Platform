"""Foundation application and persistence tests for venture task package bindings."""
import hashlib
import sqlite3
import unittest
from contextlib import contextmanager
from dataclasses import replace

from group_foundation.models import Scope
from group_foundation.repository import AuditEvent
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.catalog import CatalogStatus, DepartmentCapabilityCatalog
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
    VentureTaskBindingConflict,
    VentureTaskBindingError,
    VentureTaskBindingPermissionDenied,
    VentureTaskPackageBindingApplicationService,
)
from group_operating_systems.strategy.venture_task_draft_preview import build_venture_task_draft_preview
from group_operating_systems.strategy.venture_task_catalog_readiness import assess_venture_task_catalog_readiness


SCOPE = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
TASK_REF = "OPS-TASK-001@1.0.0"


def context(principal_id, employee_id=None):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id,
            employee_id=employee_id or "EMP-" + principal_id,
            issuer="https://binding-test.invalid",
            subject=principal_id,
        ),
        authenticated_at="2026-11-29T10:00:00Z",
        authentication_method="test-fixture",
        expires_at=1_900_000_000,
        session_id="session-" + principal_id,
    )


class FakeFoundationRepository:
    def __init__(self, connection):
        self.connection = connection
        self.fail_audit = False
        connection.execute(
            """CREATE TABLE binding_test_audit (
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
            """INSERT INTO binding_test_audit
               (event_id, actor_id, action, resource_id, scope_key, outcome)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (event.event_id, event.actor_id, event.action, event.resource_id,
             event.scope_key, event.outcome),
        )
        if self.fail_audit:
            raise RuntimeError("simulated audit sink failure")


class FakeFoundation:
    def __init__(self, connection):
        self.repository = FakeFoundationRepository(connection)
        self.allowed = {
            "binding.create": {"PREPARER"},
            "binding.read": {"PREPARER", "REVIEWER"},
            "binding.review": {"REVIEWER"},
        }
        self.calls = []

    def check_scope_access_as(self, request_context, *, permission, scope):
        self.calls.append((request_context.principal.principal_id, permission, scope))
        if request_context.principal.principal_id not in self.allowed.get(permission, set()):
            raise PermissionError("explicit Foundation grant missing")


class CatalogProvider:
    def __init__(self, catalog):
        self.catalog = catalog
        self.resolver = DepartmentCatalogPackageSnapshotResolver(catalog)

    def resolve(self, department_id, scope):
        if department_id != "D01":
            empty_catalog = DepartmentCapabilityCatalog(
                services=(), tasks=(), prompts=(), tools=(), evaluations=(),
            )
            return empty_catalog, DepartmentCatalogPackageSnapshotResolver(empty_catalog)
        return self.catalog, self.resolver


class AuthorityResolver:
    def resolve_preparer(self, employee_id, scope, department_id):
        return "PREPARER"

    def resolve_independent_reviewer(self, preparer_principal_id, scope, department_id):
        return "REVIEWER"


class VentureTaskBindingApplicationTests(unittest.TestCase):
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
        self.repository = SQLiteVentureTaskPackageBindingRepository(self.connection)
        self.provider = CatalogProvider(self.catalog)
        self.authority = AuthorityResolver()
        self.plan = VentureEvaluationPlan(
            plan_id="VEP-APP-BINDING",
            venture_brief_id="VBI-APP-BINDING",
            scope=SCOPE,
            venture_kind="operations workflow",
            selected_departments=("D01",),
            selection_reasons=(("D01", "Required operations workstream"),),
            work_packages=(
                VentureWorkPackage(
                    package_id="D01-BASE", department_id="D01",
                    purpose="Prepare the base operating workflow.",
                    deliverable_contracts=("intake_result", "triage_result"),
                    evidence_requirements=("request provenance", "scope evidence"),
                ),
                VentureWorkPackage(
                    package_id="D01-DEPENDENT", department_id="D01",
                    purpose="Prepare dependent controls.",
                    deliverable_contracts=("control_result",),
                    evidence_requirements=("control evidence",),
                    depends_on=("D01-BASE",),
                ),
            ),
            independent_review=IndependentReviewGate(),
        )
        self.plan_repository.create(self.plan)
        self.connection.commit()
        self.service = VentureTaskPackageBindingApplicationService(
            foundation=self.foundation,
            repository=self.repository,
            plan_repository=self.plan_repository,
            catalog_provider=self.provider,
            authority_resolver=self.authority,
            permission_refs={
                "create": "binding.create",
                "read": "binding.read",
                "review": "binding.review",
            },
            clock=lambda: "2026-11-29T10:01:00Z",
        )
        self.task = self.catalog.get_task("OPS-TASK-001", "1.0.0")

    def tearDown(self):
        self.connection.close()

    def test_constructor_rejects_caller_owned_transaction_without_committing_it(self):
        self.connection.execute(
            "CREATE TABLE constructor_guard_sentinel (value TEXT PRIMARY KEY)"
        )
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            "INSERT INTO constructor_guard_sentinel (value) VALUES (?)", ("preserve-me",)
        )

        with self.assertRaisesRegex(RuntimeError, "idle connection"):
            SQLiteVentureTaskPackageBindingRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(
            ("preserve-me",),
            self.connection.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone(),
        )
        self.connection.rollback()
        self.assertIsNone(self.connection.execute(
            "SELECT value FROM constructor_guard_sentinel"
        ).fetchone())

    def mapping_inputs(self, package_id):
        package = next(item for item in self.plan.work_packages if item.package_id == package_id)
        deliverables = tuple((item, self.task.output_contract_ref) for item in package.deliverable_contracts)
        criteria = self.task.acceptance_criteria
        evidence = tuple(
            (item, (criteria[index % len(criteria)],))
            for index, item in enumerate(package.evidence_requirements)
        )
        return deliverables, evidence

    def create(self, package_id="D01-BASE", dependencies=()):
        deliverables, evidence = self.mapping_inputs(package_id)
        return self.service.create(
            context("PREPARER", "EMP-PREPARER"),
            plan_id=self.plan.plan_id,
            source_work_package_id=package_id,
            task_package_ref=TASK_REF,
            mapping_rationale="Explicit test mapping for the approved operations package.",
            deliverable_mappings=deliverables,
            evidence_mappings=evidence,
            dependency_binding_refs=dependencies,
        )

    def test_create_persists_exact_proposal_and_foundation_audit(self):
        proposal = self.create()
        restored = self.repository.get_proposal(proposal.binding_id)
        self.assertEqual(proposal, restored)
        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM binding_test_audit"
        ).fetchone()[0])
        self.assertEqual(("PREPARER", "binding.create", SCOPE), self.foundation.calls[-1])

    def test_create_fails_without_explicit_foundation_grant(self):
        self.foundation.allowed["binding.create"] = set()
        with self.assertRaises(VentureTaskBindingPermissionDenied):
            self.create()
        self.assertEqual(0, len(self.repository.list_for_plan(self.plan.plan_id)))

    def test_create_requires_resolved_preparer_identity(self):
        with self.assertRaises(VentureTaskBindingPermissionDenied):
            self.service.create(
                context("REVIEWER", "EMP-REVIEWER"),
                plan_id=self.plan.plan_id,
                source_work_package_id="D01-BASE",
                task_package_ref=TASK_REF,
                mapping_rationale="Wrong preparer.",
                deliverable_mappings=self.mapping_inputs("D01-BASE")[0],
                evidence_mappings=self.mapping_inputs("D01-BASE")[1],
            )

    def test_functional_assessment_persists_without_independent_reviewer(self):
        proposal = self.create()
        review = self.service.review(
            context("REVIEWER", "EMP-REVIEWER"),
            proposal.binding_id,
            approved=True,
            rationale="Functional assessment passed.",
        )
        self.assertEqual(proposal.binding_id, review.binding_id)
        restored_proposal, restored_review = self.service.get(
            context("REVIEWER"), proposal.binding_id,
        )
        self.assertEqual(proposal, restored_proposal)
        self.assertEqual(review, restored_review)

    def test_proposer_can_perform_functional_assessment(self):
        proposal = self.create()
        with self.assertRaises(VentureTaskBindingPermissionDenied):
            self.service.review(
                context("PREPARER"), proposal.binding_id,
                approved=True, rationale="Self review attempt.",
            )

    def test_dependent_binding_requires_predecessor_review(self):
        base = self.create()
        dependent = self.create(
            "D01-DEPENDENT",
            dependencies=(("D01-BASE", base.binding_id),),
        )
        with self.assertRaises(VentureTaskBindingError):
            self.service.review(
                context("REVIEWER"), dependent.binding_id,
                approved=True, rationale="Review dependent before predecessor.",
            )
        self.service.review(
            context("REVIEWER"), base.binding_id,
            approved=True, rationale="Approve predecessor.",
        )
        review = self.service.review(
            context("REVIEWER"), dependent.binding_id,
            approved=True, rationale="Approve dependent after predecessor.",
        )
        self.assertEqual("approved", review.outcome.value)

    def test_audit_failure_rolls_back_proposal_and_review_writes(self):
        self.foundation.repository.fail_audit = True
        with self.assertRaises(RuntimeError):
            self.create()
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM venture_task_binding_proposals"
        ).fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM binding_test_audit"
        ).fetchone()[0])

        self.foundation.repository.fail_audit = False
        proposal = self.create()
        audit_count = self.connection.execute(
            "SELECT COUNT(*) FROM binding_test_audit"
        ).fetchone()[0]
        self.foundation.repository.fail_audit = True
        with self.assertRaises(RuntimeError):
            self.service.review(
                context("REVIEWER"), proposal.binding_id,
                approved=True, rationale="Audit rollback test.",
            )
        self.assertIsNone(self.repository.get_review(proposal.binding_id))
        self.assertEqual(audit_count, self.connection.execute(
            "SELECT COUNT(*) FROM binding_test_audit"
        ).fetchone()[0])

    def test_only_one_review_can_be_recorded_per_binding(self):
        proposal = self.create()
        self.service.review(
            context("REVIEWER"), proposal.binding_id,
            approved=False, rationale="Mapping is not suitable.",
        )
        with self.assertRaises(VentureTaskBindingConflict):
            self.service.review(
                context("REVIEWER"), proposal.binding_id,
                approved=True, rationale="Attempt second decision.",
            )

    def test_list_for_plan_requires_read_permission_and_is_audited(self):
        self.create()
        self.foundation.allowed["binding.read"] = set()
        with self.assertRaises(VentureTaskBindingPermissionDenied):
            self.service.list_for_plan(context("REVIEWER"), self.plan.plan_id)
        self.foundation.allowed["binding.read"] = {"REVIEWER"}
        items = self.service.list_for_plan(context("REVIEWER"), self.plan.plan_id)
        self.assertEqual(1, len(items))
        self.assertEqual(2, self.connection.execute(
            "SELECT COUNT(*) FROM binding_test_audit"
        ).fetchone()[0])

    def test_repositories_must_share_foundation_transaction_connection(self):
        other = sqlite3.connect(":memory:")
        with self.assertRaises(ValueError):
            VentureTaskPackageBindingApplicationService(
                foundation=self.foundation,
                repository=SQLiteVentureTaskPackageBindingRepository(other),
                plan_repository=self.plan_repository,
                catalog_provider=self.provider,
                authority_resolver=self.authority,
                permission_refs={
                    "create": "binding.create", "read": "binding.read",
                    "review": "binding.review",
                },
            )
        other.close()


if __name__ == "__main__":
    unittest.main()
