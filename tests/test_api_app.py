import asyncio
import unittest

from ai_group_api.app import create_app
from ai_group_api.middleware import CorrelationIdMiddleware
from ai_group_platform.health import HealthRegistry, HealthState
from group_foundation.correlation import current_correlation_id


class FastApiApplicationTests(unittest.TestCase):
    def _route(self, app, path):
        return next(route for route in app.routes if getattr(route, "path", None) == path)

    def test_factory_registers_versioned_health_routes_and_openapi(self):
        app = create_app()
        paths = {route.path for route in app.routes}
        self.assertIn("/api/v1/health/live", paths)
        self.assertIn("/api/v1/health/ready", paths)
        self.assertIn("/api/openapi.json", paths)
        self.assertEqual(app.title, "AI Group Platform API")

    def test_liveness_does_not_claim_dependency_readiness(self):
        app = create_app()
        endpoint = self._route(app, "/api/v1/health/live").endpoint
        self.assertEqual(asyncio.run(endpoint()), {"status": "alive"})

    def test_readiness_is_unavailable_until_critical_checks_are_registered(self):
        app = create_app()
        response = self._route(app, "/api/v1/health/ready").endpoint()
        self.assertEqual(response.status_code, 503)
        self.assertIn(b'"ready":false', response.body)

    def test_readiness_uses_injected_platform_health_registry(self):
        health = HealthRegistry()
        health.record("api-runtime", HealthState.HEALTHY, critical=True)
        app = create_app(health_registry=health)
        response = self._route(app, "/api/v1/health/ready").endpoint()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'"ready":true', response.body)

    def test_readiness_runs_composed_platform_probe(self):
        health = HealthRegistry()
        def probe():
            health.record("platform-runtime", HealthState.HEALTHY, critical=True)
        app = create_app(health_registry=health, health_check=probe)
        response = self._route(app, "/api/v1/health/ready").endpoint()
        self.assertEqual(response.status_code, 200)

    def test_probe_exception_fails_closed_without_leaking_error(self):
        def probe():
            raise RuntimeError("sensitive internal detail")
        app = create_app(health_check=probe)
        response = self._route(app, "/api/v1/health/ready").endpoint()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"sensitive internal detail", response.body)

    def test_unhealthy_critical_dependency_blocks_readiness(self):
        health = HealthRegistry()
        health.record("database", HealthState.UNHEALTHY, critical=True, reason_code="CONNECTION_FAILED")
        app = create_app(health_registry=health)
        response = self._route(app, "/api/v1/health/ready").endpoint()
        self.assertEqual(response.status_code, 503)
        self.assertIn(b'"state":"UNHEALTHY"', response.body)


class CorrelationMiddlewareTests(unittest.TestCase):
    def _run(self, supplied_id):
        observed = {}
        async def inner(scope, receive, send):
            observed["context_id"] = current_correlation_id()
            observed["scope_id"] = scope["state"]["correlation_id"]
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})
        middleware = CorrelationIdMiddleware(inner)
        sent = []
        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}
        async def send(message):
            sent.append(message)
        headers = [] if supplied_id is None else [(b"x-correlation-id", supplied_id.encode("latin-1"))]
        scope = {"type": "http", "method": "GET", "path": "/", "headers": headers, "state": {}}
        asyncio.run(middleware(scope, receive, send))
        response_start = next(item for item in sent if item["type"] == "http.response.start")
        response_headers = dict(response_start["headers"])
        return observed, response_headers

    def test_valid_correlation_id_is_propagated_and_returned(self):
        observed, headers = self._run("trace-123:abc")
        self.assertEqual(observed["context_id"], "trace-123:abc")
        self.assertEqual(observed["scope_id"], "trace-123:abc")
        self.assertEqual(headers[b"x-correlation-id"], b"trace-123:abc")

    def test_untrusted_malformed_correlation_id_is_replaced(self):
        observed, headers = self._run("bad value with spaces")
        generated = headers[b"x-correlation-id"].decode("ascii")
        self.assertEqual(observed["context_id"], generated)
        self.assertNotEqual(generated, "bad value with spaces")
        self.assertLessEqual(len(generated), 128)


if __name__ == "__main__":
    unittest.main()
