import unittest

from ai_group_api.app import create_app


class ModelManagementRouteRegistrationTests(unittest.TestCase):
    def test_model_management_routes_are_not_mounted_without_explicit_service(self):
        app = create_app()
        paths = {route.path for route in app.routes}
        self.assertNotIn("/api/v1/ai/model-configurations/{scope_id}", paths)

    def test_owner_model_management_routes_are_mounted_when_service_is_injected(self):
        service = object()
        app = create_app(model_configuration_service=service, foundation_application=object())
        routes = [route for route in app.routes if getattr(route, "path", "").startswith("/api/v1/ai/model-configurations/")]
        self.assertEqual(len(routes), 3)
        self.assertEqual(
            {method for route in routes for method in route.methods},
            {"GET", "PUT", "POST"},
        )

    def test_model_catalog_routes_are_opt_in(self):
        app = create_app()
        paths = {route.path for route in app.routes}
        self.assertNotIn("/api/v1/ai/model-candidates", paths)

    def test_model_catalog_routes_mount_only_when_service_is_injected(self):
        app = create_app(model_catalog_service=object(), foundation_application=object())
        routes = [route for route in app.routes if getattr(route, "path", "").startswith("/api/v1/ai/model-candidates")]
        self.assertEqual(len(routes), 3)
        self.assertEqual({method for route in routes for method in route.methods}, {"GET"})

if __name__ == "__main__":
    unittest.main()
