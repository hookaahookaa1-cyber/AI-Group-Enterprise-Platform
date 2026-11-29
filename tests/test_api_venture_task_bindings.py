"""HTTP tests for authenticated venture task binding proposal and review routes."""
import hashlib
import sqlite3
import unittest
from dataclasses import replace

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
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
    VentureTaskPackageBindingApplicationService,
)
from group_operating_systems.strategy.venture_task_draft_preview import build_venture_task_draft_preview
from group_operating_systems.strategy.venture_task_catalog_readiness import assess_venture_task_catalog_readiness


SCOPE = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
TASK_REF = "OPS-TASK-001@1.0.0"


def actor(principal_id):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id, employee_id="EMP-" + principal_id,
            issuer="https://api-binding.invalid", subject=principal_id,
        ),
        authenticated_at="2026-11-29T10:00:00Z",
        authentication_method="test-fixture",
        expires_at=1_900_000_000,
        session_id="s" * 32,
    )


class ApiFoundation:
    def __init__(self):
        self.current_context = actor("PREPARER")
        self.allowed = {
            "binding.create": {"PREPARER"},
            "binding.read": {"PREPARER", "REVIEWER"},
            "binding.review": {"REVIEWER"},
        }

    def resume_session(self, session_id):
        if session_id != "s" * 32:
            raise ValueError("invalid session")
        return self.current_context

    def verify_csrf_token(self, session_id, token):
        return session_id == "s" * 32 and token == "c" * 43

    def check_scope_access_as(self, request_context, *, permission, scope):
        if request_context.principal.principal_id not in self.allowed.get(permission, set()):
            raise PermissionError("explicit grant missing")


class FoundationRepository:
    def __init__(self, connection):
        self.connection = connection
        connection.execute(
            """CREATE TABLE api_binding_audit (
                event_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL,
                action TEXT NOT NULL, resource_id TEXT NOT NULL,
                scope_key TEXT NOT NULL, outcome TEXT NOT NULL
            )"""
        )

    def transaction(self):
        return self.connection

    def append_audit(self, event: AuditEvent):
        self.connection.execute(
            """INSERT INTO api_binding_audit
               (event_id, actor_id, action, resource_id, scope_key, outcome)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (event.event_id, event.actor_id, event.action, event.resource_id,
             event.scope_key, event.outcome),
        )


class AuthorityResolver:
    def resolve_preparer(self, employee_id, scope, department_id):
        return "PREPARER"

    def resolve_independent_reviewer(self, preparer_principal_id, scope, department_id):
        return "REVIEWER"


class CatalogProvider:
    def __init__(self, catalog):
        self.catalog = catalog
        self.resolver = DepartmentCatalogPackageSnapshotResolver(catalog)

    def resolve(self, department_id, scope):
        return self.catalog, self.resolver


class VentureTaskBindingApiTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        draft = build_operations_catalog()
        self.catalog = DepartmentCapabilityCatalog(
            services=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.services.values()),
            tasks=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tasks.values()),
            prompts=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.prompts.values()),
            tools=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tools.values()),
            evaluations=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.evaluations.values()),
        )
        self.foundation = ApiFoundation()
        self.foundation.repository = FoundationRepository(self.db)
        self.plan_repository = SQLiteVentureEvaluationPlanRepository(self.db)
        self.binding_repository = SQLiteVentureTaskPackageBindingRepository(self.db)
        self.plan = VentureEvaluationPlan(
            plan_id="VEP-API-BINDING",
            venture_brief_id="VBI-API-BINDING",
            scope=SCOPE,
            venture_kind="operations workflow",
            selected_departments=("D01",),
            selection_reasons=(("D01", "Required Operations workstream"),),
            work_packages=(
                VentureWorkPackage(
                    package_id="D01-BASE", department_id="D01",
                    purpose="Prepare base workflow.",
                    deliverable_contracts=("intake_result",),
                    evidence_requirements=("request evidence",),
                ),
            ),
            independent_review=IndependentReviewGate(),
        )
        self.plan_repository.create(self.plan)
        self.service = VentureTaskPackageBindingApplicationService(
            foundation=self.foundation,
            repository=self.binding_repository,
            plan_repository=self.plan_repository,
            catalog_provider=CatalogProvider(self.catalog),
            authority_resolver=AuthorityResolver(),
            permission_refs={
                "create": "binding.create", "read": "binding.read",
                "review": "binding.review",
            },
            clock=lambda: "2026-11-29T10:01:00Z",
        )
        self.app = create_app(
            foundation_application=self.foundation,
            venture_evaluation_service=object(),
            venture_task_binding_service=self.service,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)
        self.headers = {"x-csrf-token": "c" * 43}
        task = self.catalog.get_task("OPS-TASK-001", "1.0.0")
        self.payload = {
            "plan_id": self.plan.plan_id,
            "source_work_package_id": "D01-BASE",
            "task_package_ref": TASK_REF,
            "mapping_rationale": "Explicitly map the base work package to the approved Operations intake package.",
            "deliverable_mappings": [["intake_result", task.output_contract_ref]],
            "evidence_mappings": [["request evidence", [task.acceptance_criteria[0]]]],
            "dependency_binding_refs": [],
        }

    def tearDown(self):
        self.client.close()
        self.db.close()

    def test_create_get_and_independent_review_routes(self):
        created = self.client.post(
            "/api/v1/strategy/venture-task-bindings",
            headers=self.headers, json=self.payload,
        )
        self.assertEqual(created.status_code, 201, created.text)
        proposal = created.json()
        self.assertEqual(TASK_REF, proposal["task_package_ref"])
        self.assertFalse(proposal["task_creation_authorized"])
        fetched = self.client.get(
            f"/api/v1/strategy/venture-task-bindings/{proposal['binding_id']}"
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertIsNone(fetched.json()["review"])

        self.foundation.current_context = actor("REVIEWER")
        reviewed = self.client.post(
            f"/api/v1/strategy/venture-task-bindings/{proposal['binding_id']}/review",
            headers=self.headers,
            json={"approved": True, "rationale": "Independent mapping review passed."},
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.text)
        self.assertEqual("approved", reviewed.json()["outcome"])
        self.assertFalse(reviewed.json()["task_creation_authorized"])

    def test_binding_routes_are_opt_in_and_mutations_require_csrf(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn("/api/v1/strategy/venture-task-bindings", paths)
        denied = self.client.post(
            "/api/v1/strategy/venture-task-bindings",
            json=self.payload,
        )
        self.assertEqual(403, denied.status_code)

    def test_plan_binding_list_requires_scoped_read(self):
        created = self.client.post(
            "/api/v1/strategy/venture-task-bindings",
            headers=self.headers, json=self.payload,
        )
        self.assertEqual(201, created.status_code)
        listed = self.client.get(
            f"/api/v1/strategy/venture-evaluation-plans/{self.plan.plan_id}/task-bindings"
        )
        self.assertEqual(200, listed.status_code)
        self.assertEqual(1, listed.json()["count"])


if __name__ == "__main__":
    unittest.main()
