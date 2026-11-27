import asyncio
import time
import unittest
from types import SimpleNamespace
from http.cookies import SimpleCookie

from ai_group_api.app import create_app
from ai_group_api.google_auth import SESSION_COOKIE_NAME
from group_foundation.trusted_identity import AuthenticationError


class FakeFoundation:
    def __init__(self):
        self.revoked = []

    def revoke_current_session_as(self, context, *, reason):
        self.revoked.append((context, reason))


class FakeLoginService:
    def __init__(self, *, fail=False, session_id="a" * 32, foundation_application=None):
        self.fail = fail
        self.session_id = session_id
        self.foundation_application = foundation_application
        self.started = False
        self.completed = []

    def start(self):
        self.started = True
        return SimpleNamespace(authorization_url="https://accounts.google.com/o/oauth2/v2/auth?state=opaque")

    async def complete(self, *, state, code=None, provider_error=None):
        self.completed.append((state, code, provider_error))
        if self.fail:
            raise AuthenticationError("internal detail must not be returned")
        return SimpleNamespace(session_id=self.session_id, expires_at=int(time.time()) + 3600, csrf_token="c" * 43)


class FastApiGoogleAuthRouteTests(unittest.TestCase):
    def _route(self, app, path):
        return next(route for route in app.routes if getattr(route, "path", None) == path)

    def test_login_routes_are_not_mounted_without_explicit_service(self):
        app = create_app()
        paths = {route.path for route in app.routes}
        self.assertNotIn("/api/v1/auth/google/start", paths)
        self.assertNotIn("/api/v1/auth/google/callback", paths)

    def test_start_route_redirects_only_to_configured_service_url(self):
        service = FakeLoginService()
        app = create_app(google_oidc_service=service)
        response = asyncio.run(self._route(app, "/api/v1/auth/google/start").endpoint())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["location"], "https://accounts.google.com/o/oauth2/v2/auth?state=opaque")
        self.assertTrue(service.started)

    def test_callback_sets_secure_host_only_http_only_session_cookie(self):
        service = FakeLoginService()
        app = create_app(google_oidc_service=service)
        response = asyncio.run(self._route(app, "/api/v1/auth/google/callback").endpoint(
            state="opaque-state", code="one-time-code", error=None,
        ))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.body, b'{"authenticated":true}')
        cookie = SimpleCookie()
        for key, value in response.raw_headers:
            if key.lower() == b"set-cookie":
                cookie.load(value.decode("latin-1"))
        morsel = cookie[SESSION_COOKIE_NAME]
        self.assertEqual(morsel.value, "a" * 32)
        self.assertTrue(morsel["secure"])
        self.assertTrue(morsel["httponly"])
        self.assertEqual(morsel["samesite"], "lax")
        self.assertEqual(morsel["path"], "/")
        self.assertEqual(morsel["domain"], "")
        self.assertNotIn(b"a" * 32, response.body)
        csrf = cookie["__Host-ai_group_csrf"]
        self.assertEqual(csrf.value, "c" * 43)
        self.assertTrue(csrf["secure"])
        self.assertFalse(csrf["httponly"])
        self.assertEqual(csrf["samesite"], "lax")
        self.assertEqual(csrf["path"], "/")

    def test_malformed_session_identifier_is_not_issued_as_cookie(self):
        service = FakeLoginService(session_id="not-a-session-id")
        app = create_app(google_oidc_service=service)
        response = asyncio.run(self._route(app, "/api/v1/auth/google/callback").endpoint(
            state="opaque-state", code="one-time-code", error=None,
        ))
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("set-cookie", response.headers)

    def test_logout_requires_configured_foundation_and_clears_both_cookies(self):
        service = FakeLoginService()
        foundation = FakeFoundation()
        app = create_app(google_oidc_service=service, foundation_application=foundation)
        route = self._route(app, "/api/v1/auth/logout")
        context = SimpleNamespace(session_id="a" * 32)
        response = asyncio.run(route.endpoint(context=context))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.body, b'{"logged_out":true}')
        self.assertEqual(foundation.revoked, [(context, "browser_logout")])
        deleted = [value.decode("latin-1") for key, value in response.raw_headers if key.lower() == b"set-cookie"]
        self.assertEqual(len(deleted), 2)
        self.assertTrue(any(SESSION_COOKIE_NAME in item for item in deleted))
        self.assertTrue(any("__Host-ai_group_csrf" in item for item in deleted))

    def test_callback_error_is_generic_and_does_not_set_cookie(self):
        service = FakeLoginService(fail=True)
        app = create_app(google_oidc_service=service)
        response = asyncio.run(self._route(app, "/api/v1/auth/google/callback").endpoint(
            state="opaque-state", code="bad-code", error=None,
        ))
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.body, b'{"error":"authentication_failed"}')
        self.assertNotIn("set-cookie", response.headers)
        self.assertNotIn(b"internal detail", response.body)


if __name__ == "__main__":
    unittest.main()
