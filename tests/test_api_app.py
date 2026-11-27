import asyncio
import unittest

from ai_group_api.app import create_app
from ai_group_platform.health import HealthRegistry, HealthState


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
        response = asyncio.run(self._route(app, "/api/v1/health/ready").endpoint())
        self.assertEqual(response.status_code, 503)
        self.assertIn(b'"ready":false', response.body)

    def test_readiness_uses_injected_platform_health_registry(self):
        health = HealthRegistry()
        health.record("api-runtime", HealthState.HEALTHY, critical=True)
        app = create_app(health_registry=health)
        response = asyncio.run(self._route(app, "/api/v1/health/ready").endpoint())
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'"ready":true', response.body)

    def test_unhealthy_critical_dependency_blocks_readiness(self):
        health = HealthRegistry()
        health.record("database", HealthState.UNHEALTHY, critical=True, reason_code="CONNECTION_FAILED")
        app = create_app(health_registry=health)
        response = asyncio.run(self._route(app, "/api/v1/health/ready").endpoint())
        self.assertEqual(response.status_code, 503)
        self.assertIn(b'"state":"UNHEALTHY"', response.body)


if __name__ == "__main__":
    unittest.main()
