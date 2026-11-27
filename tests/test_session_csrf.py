import time
import unittest

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PrincipalIdentity, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims


class StubVerifier:
    def verify(self, credential):
        now = int(time.time())
        return VerifiedIdentityClaims(
            "https://issuer.example", "subject-1", "client-1",
            now - 60, now + 3600, now - 30,
        )


class SecureSessionResumptionTests(unittest.TestCase):
    def setUp(self):
        repo = InMemoryRegistryRepository()
        repo.add_group(Group("G-1", "Group"))
        repo.add_company(Company("C-1", "G-1", "Company"))
        repo.add_business(Business("B-1", "G-1", "C-1", "Business"))
        repo.add_employee(Employee("EMP-1", "Employee"))
        repo.add_role(JobRole("ROLE-1", "Operator", None))
        repo.add_identity(PrincipalIdentity("PRINCIPAL-1", "EMP-1", status=IdentityStatus.ACTIVE))
        repo.add_assignment(Assignment(
            "ASG-1", "EMP-1", "ROLE-1", Scope("G-1", "C-1", "B-1"),
            AssignmentStatus.ASSIGNED,
        ))
        self.app = FoundationApplication(
            repo, credential_verifier=StubVerifier(),
            expected_issuer="https://issuer.example", expected_audience="client-1",
        )
        self.app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-1", "PRINCIPAL-1", "EMP-1",
        ))

    def test_login_creates_session_bound_csrf_token_and_resumable_context(self):
        context = self.app.authenticate("opaque-credential")
        self.assertTrue(context.session_id)
        self.assertTrue(context.csrf_token)
        self.assertTrue(self.app.verify_csrf_token(context.session_id, context.csrf_token))
        resumed = self.app.resume_session(context.session_id)
        self.assertEqual(resumed.principal.employee_id, "EMP-1")
        self.assertEqual(resumed.authentication_method, "secure_session_cookie")
        self.assertEqual(self.app._trusted_employee_id(resumed), "EMP-1")

    def test_csrf_token_tampering_and_wrong_session_are_rejected(self):
        context = self.app.authenticate("opaque-credential")
        self.assertFalse(self.app.verify_csrf_token(context.session_id, "wrong-token"))
        self.assertFalse(self.app.verify_csrf_token("b" * 32, context.csrf_token))
        self.assertFalse(self.app.verify_csrf_token(context.session_id, ""))

    def test_revoked_or_suspended_session_cannot_be_resumed(self):
        context = self.app.authenticate("opaque-credential")
        self.app.revoke_current_session_as(context, reason="test_logout")
        with self.assertRaises(Exception):
            self.app.resume_session(context.session_id)

    def test_suspended_workforce_identity_invalidates_session_resumption(self):
        context = self.app.authenticate("opaque-credential")
        from group_foundation.models import IdentityStatus
        identity = self.app.repository.identities["PRINCIPAL-1"]
        from dataclasses import replace
        self.app.repository.update_identity(replace(identity, status=IdentityStatus.SUSPENDED))
        with self.assertRaises(Exception):
            self.app.resume_session(context.session_id)


if __name__ == "__main__":
    unittest.main()
