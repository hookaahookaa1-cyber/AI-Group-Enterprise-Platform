import unittest
from types import SimpleNamespace

from fastapi import HTTPException
from starlette.requests import Request

from ai_group_api.dependencies import get_trusted_context, require_csrf
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME


class FakeFoundation:
    def __init__(self, *, csrf_valid=True):
        self.csrf_valid = csrf_valid
        self.context = SimpleNamespace(session_id="a" * 32)
        self.resumed = []

    def resume_session(self, session_id):
        self.resumed.append(session_id)
        if session_id != "a" * 32:
            raise ValueError("invalid session")
        return self.context

    def verify_csrf_token(self, session_id, token):
        return self.csrf_valid and session_id == "a" * 32 and token == "c" * 43


class SessionDependencyTests(unittest.TestCase):
    def _request(self, foundation, *, method="GET", session_id="a" * 32, csrf_cookie="c" * 43, csrf_header="c" * 43):
        cookie = f"{SESSION_COOKIE_NAME}={session_id}; {CSRF_COOKIE_NAME}={csrf_cookie}"
        headers = [(b"cookie", cookie.encode("ascii"))]
        if csrf_header is not None:
            headers.append((b"x-csrf-token", csrf_header.encode("ascii")))
        app = SimpleNamespace(state=SimpleNamespace(foundation_application=foundation))
        scope = {
            "type": "http", "method": method, "path": "/protected",
            "headers": headers, "query_string": b"", "app": app,
            "scheme": "https", "server": ("example.test", 443),
            "client": ("127.0.0.1", 12345),
        }
        return Request(scope)

    def test_session_cookie_resolves_to_foundation_trusted_context(self):
        foundation = FakeFoundation()
        request = self._request(foundation)
        context = get_trusted_context(request)
        self.assertIs(context, foundation.context)
        self.assertEqual(foundation.resumed, ["a" * 32])

    def test_missing_or_invalid_session_fails_closed(self):
        foundation = FakeFoundation()
        request = self._request(foundation, session_id="bad")
        with self.assertRaises(HTTPException) as error:
            get_trusted_context(request)
        self.assertEqual(error.exception.status_code, 401)

    def test_mutating_request_requires_matching_cookie_and_header(self):
        foundation = FakeFoundation()
        request = self._request(foundation, method="POST", csrf_header="different")
        context = get_trusted_context(request)
        with self.assertRaises(HTTPException) as error:
            require_csrf(request, context)
        self.assertEqual(error.exception.status_code, 403)

    def test_mutating_request_requires_session_bound_csrf_digest(self):
        foundation = FakeFoundation(csrf_valid=False)
        request = self._request(foundation, method="DELETE")
        context = get_trusted_context(request)
        with self.assertRaises(HTTPException) as error:
            require_csrf(request, context)
        self.assertEqual(error.exception.status_code, 403)

    def test_read_only_request_does_not_require_csrf_header(self):
        foundation = FakeFoundation()
        request = self._request(foundation, method="GET", csrf_header=None)
        context = get_trusted_context(request)
        self.assertIs(require_csrf(request, context), context)


if __name__ == "__main__":
    unittest.main()
