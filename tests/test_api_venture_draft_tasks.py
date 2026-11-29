"""HTTP boundary tests for permissioned venture Draft-task creation."""
import unittest

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks.models import TaskRecord


class FakeFoundation:
    def __init__(self):
        self.context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="TASK-CREATOR",
                employee_id="EMP-TASK-CREATOR",
                issuer="https://draft-task-api.invalid",
                subject="task-creator",
            ),
            authenticated_at="2026-11-29T10:00:00Z",
            authentication_method="test-fixture",
            expires_at=1_900_000_000,
            session_id="s" * 32,
        )

    def resume_session(self, session_id):
        if session_id != self.context.session_id:
            raise ValueError("invalid session")
        return self.context

    def verify_csrf_token(self, session_id, token):
        return session_id == self.context.session_id and token == "c" * 43


class FakeDraftTaskService:
    def __init__(self):
        self.calls = []

    def create_draft(self, context, binding_id, *, inputs, priority, due_at):
        self.calls.append((context, binding_id, inputs, priority, due_at))
        return TaskRecord(
            task_id="TASK-VBP-API-001",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            title="D01 – D01-BASE",
            description="Prepare the base operating workflow.",
            created_by=context.principal.employee_id,
            assignee_id=None,
            status=AssignmentStatus.DRAFT,
            due_at=due_at,
            created_at="2026-11-29T10:01:00Z",
            updated_at="2026-11-29T10:01:00Z",
        )


class VentureDraftTaskApiTests(unittest.TestCase):
    def setUp(self):
        self.foundation = FakeFoundation()
        self.service = FakeDraftTaskService()
        self.app = create_app(
            foundation_application=self.foundation,
            venture_task_binding_service=object(),
            venture_draft_task_creation_service=self.service,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)
        self.headers = {"x-csrf-token": "c" * 43}

    def tearDown(self):
        self.client.close()

    def test_create_draft_route_returns_unassigned_non_dispatching_task(self):
        response = self.client.post(
            "/api/v1/strategy/venture-task-bindings/VBP-001/create-draft-task",
            headers=self.headers,
            json={"inputs": {"request_id": "REQ-001"}, "priority": "high"},
        )
        self.assertEqual(201, response.status_code, response.text)
        payload = response.json()
        self.assertEqual("TASK-VBP-API-001", payload["task_id"])
        self.assertEqual("draft", payload["status"])
        self.assertIsNone(payload["assignee_id"])
        self.assertFalse(payload["task_creation_authorized"])
        self.assertFalse(payload["assignment_authorized"])
        self.assertFalse(payload["dispatch_authorized"])
        self.assertEqual(
            ("VBP-001", {"request_id": "REQ-001"}, "high", None),
            (self.service.calls[0][1], self.service.calls[0][2],
             self.service.calls[0][3], self.service.calls[0][4]),
        )

    def test_create_draft_route_requires_csrf(self):
        response = self.client.post(
            "/api/v1/strategy/venture-task-bindings/VBP-001/create-draft-task",
            json={"inputs": {}},
        )
        self.assertEqual(403, response.status_code)
        self.assertEqual([], self.service.calls)

    def test_route_is_opt_in(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn(
            "/api/v1/strategy/venture-task-bindings/{binding_id}/create-draft-task",
            paths,
        )


if __name__ == "__main__":
    unittest.main()
