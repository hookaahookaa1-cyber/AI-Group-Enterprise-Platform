"""HTTP acceptance tests for authenticated TIA trade-request routes."""
from contextlib import contextmanager
import sqlite3
import unittest

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
from group_foundation.models import Scope
from tia.application import TIAApplication
from tia.companies.sqlite_repository import SQLiteCounterpartyRepository
from tia.evidence.sqlite_repository import SQLiteTIAEvidenceRepository
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository


class _Principal:
    employee_id = "EMP-TIA-OWNER"


class _Context:
    principal = _Principal()
    session_id = "s" * 32


class _Business:
    group_id = "GRP-TIA"
    company_id = "CO-TIA"
    business_id = "BUS-TIA"


class _Businesses:
    def get(self, business_id):
        return _Business() if business_id == "BUS-TIA" else None


class _FoundationRepository:
    def __init__(self, connection):
        self.connection = connection
        self.businesses = _Businesses()
        self.audit_events = []

    @contextmanager
    def transaction(self):
        try:
            yield
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def append_audit(self, event):
        self.audit_events.append(event)


class _Foundation:
    def __init__(self, connection):
        self.repository = _FoundationRepository(connection)

    def resume_session(self, session_id):
        if session_id != "s" * 32:
            raise ValueError("invalid session")
        return _Context()

    def verify_csrf_token(self, session_id, token):
        return session_id == "s" * 32 and token == "c" * 43

    def check_scope_access_as(self, context, *, permission, scope):
        if context.principal.employee_id != "EMP-TIA-OWNER" or not isinstance(scope, Scope):
            raise PermissionError("denied")
        if scope.business_id != "BUS-TIA" or permission not in {
            "tia.request.create", "tia.request.read", "tia.request.transition",
            "tia.counterparty.create", "tia.counterparty.read", "tia.evidence.add",
        }:
            raise PermissionError("denied")


class TIARequestApiTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", check_same_thread=False)
        self.foundation = _Foundation(self.connection)
        self.repository = SQLiteTradeRequestRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.tia = TIAApplication(
            self.foundation,
            trade_requests=self.repository,
            counterparties=self.counterparties,
            evidence=self.evidence,
            discovery=None,
            verification=None,
            website_inspection=None,
        )
        self.app = create_app(
            foundation_application=self.foundation,
            tia_application=self.tia,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)
        self.headers = {"x-csrf-token": "c" * 43}

    def tearDown(self):
        self.client.close()
        self.connection.close()

    def test_routes_are_opt_in_and_require_the_same_foundation(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn("/api/v1/tia/requests", paths)
        self.assertNotIn("/api/v1/tia/counterparties", paths)
        self.assertNotIn("/api/v1/tia/evidence", paths)
        with self.assertRaises(ValueError):
            create_app(tia_application=self.tia)

    def test_create_list_and_get_trade_request(self):
        response = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Crude Fish Oil — Food Grade",
                "buyer_mode": "buyer_first",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                    "epa_dha_min_pct": "25", "ffa_max_pct": "10",
                    "volatile_moisture_max_pct": "0.2",
                    "insoluble_impurities_max_pct": "0.2",
                },
                "target_countries": ["Peru", "Morocco", "Mauritania"],
                "annual_quantity_tonnes": "30000",
                "trial_lot_min_tonnes": "500",
                "trial_lot_max_tonnes": "1000",
                "destination_ports": ["Shenzhen", "Shanghai"],
                "open_questions": ["Confirm buyer's TOTOX requirement."],
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        created = response.json()
        self.assertTrue(created["request_id"].startswith("REQ-"))
        self.assertEqual(created["created_by"], "EMP-TIA-OWNER")
        self.assertEqual(created["status"], "draft")
        self.assertEqual(created["product"]["epa_dha_min_pct"], "25")
        self.assertNotIn("30 meq/kg", str(created).lower())

        listed = self.client.get(
            "/api/v1/tia/requests", params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)
        self.assertEqual(listed.json()["items"][0]["request_id"], created["request_id"])

        fetched = self.client.get(
            f"/api/v1/tia/requests/{created['request_id']}",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json(), created)

        transitioned = self.client.patch(
            f"/api/v1/tia/requests/{created['request_id']}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 1, "target_status": "ready_for_discovery"},
        )
        self.assertEqual(transitioned.status_code, 200, transitioned.text)
        self.assertEqual(transitioned.json()["status"], "ready_for_discovery")
        self.assertEqual(transitioned.json()["version"], 2)

        stale = self.client.patch(
            f"/api/v1/tia/requests/{created['request_id']}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 1, "target_status": "in_discovery"},
        )
        self.assertEqual(stale.status_code, 409, stale.text)
        actions = {event.action for event in self.foundation.repository.audit_events}
        self.assertTrue({
            "tia.request.create", "tia.request.list", "tia.request.read",
            "tia.request.transition",
        }.issubset(actions))



    def test_counterparty_and_source_evidence_intake(self):
        created = self.client.post(
            "/api/v1/tia/counterparties",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "legal_name": "Pacific Marine Oils Ltd.",
                "country": "Peru",
                "roles": ["manufacturer", "exporter"],
                "source_refs": ["https://example.com/about", "https://example.com/products"],
                "website_url": "https://example.com",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        counterparty = created.json()
        self.assertTrue(counterparty["counterparty_id"].startswith("CP-"))
        self.assertEqual(counterparty["normalized_name"], "pacific marine oils ltd.")
        self.assertEqual(counterparty["roles"], ["manufacturer", "exporter"])
        self.assertEqual(counterparty["status"], "discovered")

        fetched = self.client.get(
            f"/api/v1/tia/counterparties/{counterparty['counterparty_id']}",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json(), counterparty)

        evidence = self.client.post(
            "/api/v1/tia/evidence",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "subject_type": "counterparty",
                "subject_id": counterparty["counterparty_id"],
                "claim_key": "manufacturer_identity",
                "source_url": "https://example.com/about",
                "source_name": "Company About page",
                "collected_at": "2026-12-09T10:00:00Z",
                "observation": "The company website describes an oil processing facility.",
                "polarity": "supports",
            },
        )
        self.assertEqual(evidence.status_code, 201, evidence.text)
        item = evidence.json()
        self.assertTrue(item["evidence_id"].startswith("EVD-"))
        self.assertEqual(item["subject_id"], counterparty["counterparty_id"])
        self.assertEqual(item["claim_key"], "manufacturer_identity")
        self.assertEqual(item["polarity"], "supports")

        actions = {event.action for event in self.foundation.repository.audit_events}
        self.assertTrue({
            "tia.counterparty.create", "tia.counterparty.read", "tia.evidence.add",
        }.issubset(actions))

    def test_evidence_intake_rejects_wrong_business_scope_before_write(self):
        response = self.client.post(
            "/api/v1/tia/evidence",
            headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-OTHER"},
                "subject_type": "trade_request",
                "subject_id": "REQ-MISSING",
                "claim_key": "buyer_requirement",
                "source_url": "https://example.com/request",
                "source_name": "Buyer request",
                "collected_at": "2026-12-09T10:00:00Z",
                "observation": "Requested food-grade material.",
            },
        )
        self.assertEqual(response.status_code, 403, response.text)
        count = self.connection.execute(
            "SELECT COUNT(*) FROM tia_source_evidence"
        ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_incomplete_request_cannot_enter_discovery(self):
        response = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-TIA"},
                "title": "Incomplete request",
                "product": {"product_name": "Fish Oil", "grade_or_intended_use": "Food"},
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        request_id = response.json()["request_id"]
        transition = self.client.patch(
            f"/api/v1/tia/requests/{request_id}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 1, "target_status": "ready_for_discovery"},
        )
        self.assertEqual(transition.status_code, 422, transition.text)

    def test_mutations_require_csrf_and_reads_require_a_session(self):
        denied_post = self.client.post(
            "/api/v1/tia/requests",
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-TIA"},
                "title": "Request",
                "product": {"product_name": "Fish Oil", "grade_or_intended_use": "Food"},
            },
        )
        self.assertEqual(denied_post.status_code, 403)
        self.client.cookies.delete(SESSION_COOKIE_NAME)
        denied_get = self.client.get(
            "/api/v1/tia/requests", params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(denied_get.status_code, 401)

    def test_wrong_business_scope_is_denied(self):
        response = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-OTHER"},
                "title": "Cross-business request",
                "product": {"product_name": "Fish Oil", "grade_or_intended_use": "Food"},
            },
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
