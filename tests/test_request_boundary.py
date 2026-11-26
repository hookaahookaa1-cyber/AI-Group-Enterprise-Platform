import unittest

from group_foundation.correlation import current_correlation_id
from group_foundation.errors import AccessDeniedError
from group_foundation.request_boundary import RequestAuthenticationGuard
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext


class FakeApplication:
    def __init__(self):
        self.context = TrustedRequestContext(
            principal=TrustedPrincipal("PRINCIPAL-7", "EMP-7", "issuer", "subject"),
            authenticated_at="2026-01-01T00:00:00+00:00",
            authentication_method="test",
            expires_at=4102444800,
            session_id="session-7",
        )
        self.credential_seen = None
        self.accepted = True

    def authenticate(self, credential):
        self.credential_seen = credential
        if not self.accepted:
            raise AccessDeniedError("denied")
        return self.context

    def _trusted_employee_id(self, context):
        if context is not self.context:
            raise AccessDeniedError("untrusted context")
        return context.principal.employee_id


class RequestAuthenticationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.application = FakeApplication()
        self.guard = RequestAuthenticationGuard(self.application)

    def test_actor_is_derived_from_verified_context_not_caller_input(self):
        request = self.guard.authenticate("secret-credential")
        self.assertEqual("EMP-7", request.actor_id)
        self.assertEqual("secret-credential", self.application.credential_seen)
        self.assertFalse(hasattr(request, "credential"))

    def test_missing_credential_is_rejected_before_application_call(self):
        with self.assertRaises(AccessDeniedError):
            self.guard.authenticate(" ")
        self.assertIsNone(self.application.credential_seen)

    def test_untrusted_or_forged_request_context_is_denied(self):
        forged = TrustedRequestContext(
            principal=TrustedPrincipal("P-FORGED", "EMP-OWNER", "issuer", "subject"),
            authenticated_at="2026-01-01T00:00:00+00:00",
            authentication_method="test",
            expires_at=4102444800,
            session_id="session-forged",
        )
        from group_foundation.request_boundary import AuthenticatedRequest
        with self.assertRaises(AccessDeniedError):
            self.guard.require_context(AuthenticatedRequest(forged, "corr-1"))

    def test_correlation_id_is_validated_and_bound_for_request_scope(self):
        request = self.guard.authenticate("secret", correlation_id="req-123:abc")
        with self.guard.bind(request) as context:
            self.assertIs(self.application.context, context)
            self.assertEqual("req-123:abc", current_correlation_id())
        self.assertNotEqual("req-123:abc", current_correlation_id())

    def test_unsafe_correlation_id_is_rejected(self):
        for value in ("", "bad value", "line\nbreak", "x" * 129):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.guard.authenticate("secret", correlation_id=value)

    def test_context_is_revalidated_before_binding(self):
        request = self.guard.authenticate("secret")
        self.application.accepted = False
        # The fake app models revocation/expiry by refusing the original context.
        original = self.application._trusted_employee_id
        self.application._trusted_employee_id = lambda context: (_ for _ in ()).throw(
            AccessDeniedError("revoked")
        )
        with self.assertRaises(AccessDeniedError):
            self.guard.require_context(request)


if __name__ == "__main__":
    unittest.main()
