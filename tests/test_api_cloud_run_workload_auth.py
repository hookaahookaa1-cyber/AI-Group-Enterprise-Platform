import asyncio
import unittest
from types import SimpleNamespace

from ai_group_api.app import create_app
from group_foundation.trusted_identity import AuthenticationError


class FakeExchange:
    lifetime_seconds = 600

    def __init__(self, *, credential="internal-short-lived-token", error=None):
        self.credential = credential
        self.error = error
        self.received = []

    def exchange(self, credential):
        self.received.append(credential)
        if self.error:
            raise self.error
        return self.credential


class CloudRunWorkloadExchangeHttpTests(unittest.TestCase):
    path = "/api/v1/internal/workload-identity/exchange"

    def route(self, app):
        return next(route for route in app.routes if getattr(route, "path", None) == self.path)

    def test_route_is_not_mounted_without_explicit_exchange_service(self):
        app = create_app()
        self.assertNotIn(self.path, {route.path for route in app.routes})

    def test_success_returns_only_bounded_internal_credential_and_no_store_headers(self):
        service = FakeExchange()
        app = create_app(cloud_run_workload_exchange_service=service)
        response = self.route(app).endpoint(authorization="Bearer google-bootstrap-token")
        self.assertEqual(200, response.status_code)
        self.assertEqual({
            "access_token": "internal-short-lived-token",
            "token_type": "Bearer",
            "expires_in": 600,
        }, response.body and __import__("json").loads(response.body))
        self.assertEqual(["google-bootstrap-token"], service.received)
        self.assertEqual("no-store", response.headers["cache-control"])
        self.assertEqual("no-cache", response.headers["pragma"])

    def test_missing_or_malformed_bearer_is_rejected_without_exchange(self):
        service = FakeExchange()
        app = create_app(cloud_run_workload_exchange_service=service)
        endpoint = self.route(app).endpoint
        for authorization in (None, "", "Basic token", "Bearer ", "Bearer token with-space"):
            response = endpoint(authorization=authorization)
            self.assertEqual(401, response.status_code)
        self.assertEqual([], service.received)

    def test_invalid_bootstrap_credential_is_generic_401(self):
        service = FakeExchange(error=AuthenticationError("sensitive verifier detail"))
        app = create_app(cloud_run_workload_exchange_service=service)
        response = self.route(app).endpoint(authorization="Bearer invalid-token")
        self.assertEqual(401, response.status_code)
        self.assertNotIn(b"sensitive verifier detail", response.body)
        self.assertEqual("no-store", response.headers["cache-control"])

    def test_exchange_dependency_failure_is_generic_503(self):
        service = FakeExchange(error=RuntimeError("database password must not leak"))
        app = create_app(cloud_run_workload_exchange_service=service)
        response = self.route(app).endpoint(authorization="Bearer valid-shaped-token")
        self.assertEqual(503, response.status_code)
        self.assertNotIn(b"database password", response.body)

    def test_invalid_issuer_output_is_not_returned(self):
        service = FakeExchange(credential=" ")
        app = create_app(cloud_run_workload_exchange_service=service)
        response = self.route(app).endpoint(authorization="Bearer bootstrap")
        self.assertEqual(503, response.status_code)
        self.assertNotIn(b"access_token", response.body)


if __name__ == "__main__":
    unittest.main()
