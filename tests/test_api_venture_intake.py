"""HTTP acceptance tests for the opt-in D07 venture intake routes.

All authentication and authorization actors are synthetic test fixtures.
"""
import sqlite3
import unittest

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_intake import (
    SQLiteVentureIntakeRepository, VentureIntakeApplicationService,
)


class FakeFoundation:
    def __init__(self):
        self.context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="principal-owner", employee_id="EMP-OWNER",
                issuer="https://synthetic.invalid", subject="owner-subject",
            ),
            authenticated_at="2026-11-29T09:00:00+00:00",
            authentication_method="synthetic_test_fixture",
            expires_at=1795950000, session_id="s" * 32,
        )

    def resume_session(self, session_id):
        if session_id != "s" * 32:
            raise ValueError("invalid session")
        return self.context

    def verify_csrf_token(self, session_id, token):
        return session_id == "s" * 32 and token == "c" * 43


class ContextVerifier:
    def verify(self, context):
        return context


class Authorizer:
    def require_scope(self, employee, permission, scope):
        if employee != "EMP-OWNER" or not permission or not isinstance(scope, Scope):
            raise PermissionError("denied")


class Audit:
    def __init__(self):
        self.events = []
        self.reads = []

    def record_strategy_event(self, **event):
        self.events.append(event)

    def record_strategy_read(self, **event):
        self.reads.append(event)


class VentureIntakeApiTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.foundation = FakeFoundation()
        self.audit = Audit()
        self.service = VentureIntakeApplicationService(
            context_verifier=ContextVerifier(), authorizer=Authorizer(),
            repository=SQLiteVentureIntakeRepository(self.db), audit_sink=self.audit,
            transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_intake.create",
                "read": "strategy.venture_intake.read",
                "update": "strategy.venture_intake.update",
            },
            clock=lambda: "2026-11-29T10:00:00Z",
        )
        self.app = create_app(
            foundation_application=self.foundation,
            venture_intake_service=self.service,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)
        self.headers = {"x-csrf-token": "c" * 43}

    def tearDown(self):
        self.client.close()
        self.db.close()

    def test_routes_are_opt_in_and_require_foundation_composition(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn("/api/v1/strategy/venture-intakes", paths)
        with self.assertRaises(ValueError):
            create_app(venture_intake_service=self.service)

    def test_create_list_get_and_update_use_session_and_csrf_boundaries(self):
        response = self.client.post(
            "/api/v1/strategy/venture-intakes",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-001", "company_id": "CO-001",
                    "business_id": "BUS-HOLDING",
                },
                "title": "Regional cold-chain service",
                "initial_description": "Explore a managed cold-chain service for exporters.",
                "assumptions": ["Initial target is food exporters."],
                "unknowns": ["Willingness to pay is not validated."],
                "unverified_source_refs": ["https://example.invalid/market-note"],
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        created = response.json()
        self.assertEqual(created["status"], "draft")
        self.assertEqual(created["created_by"], "EMP-OWNER")
        self.assertEqual(created["unverified_source_refs"], ["https://example.invalid/market-note"])
        brief_id = created["brief_id"]

        listed = self.client.get(
            "/api/v1/strategy/venture-intakes",
            params={
                "group_id": "GRP-001", "company_id": "CO-001",
                "business_id": "BUS-HOLDING",
            },
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)

        fetched = self.client.get(f"/api/v1/strategy/venture-intakes/{brief_id}")
        self.assertEqual(fetched.status_code, 200, fetched.text)

        updated = self.client.patch(
            f"/api/v1/strategy/venture-intakes/{brief_id}",
            headers=self.headers,
            json={
                "expected_version": 1,
                "status": "clarifying",
                "problem_hypothesis": "Temperature integrity is hard to maintain.",
            },
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["version"], 2)
        self.assertEqual(updated.json()["status"], "clarifying")

    def test_mutations_fail_without_csrf_and_reads_fail_without_session(self):
        payload = {
            "scope": {"group_id": "GRP-001"},
            "title": "Idea", "initial_description": "Initial idea",
        }
        denied_post = self.client.post("/api/v1/strategy/venture-intakes", json=payload)
        self.assertEqual(denied_post.status_code, 403)
        self.client.cookies.delete(SESSION_COOKIE_NAME)
        denied_get = self.client.get(
            "/api/v1/strategy/venture-intakes", params={"group_id": "GRP-001"}
        )
        self.assertEqual(denied_get.status_code, 401)


if __name__ == "__main__":
    unittest.main()
