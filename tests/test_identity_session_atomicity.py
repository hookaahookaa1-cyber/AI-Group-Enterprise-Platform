import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from group_foundation.application import FoundationApplication
from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims


class IdentitySessionAtomicityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(
            Path(self.temp.name) / "identity-session-atomicity.sqlite3"
        )
        self.repository.add_employee(Employee("EMP-OWNER", "Owner"))
        self.repository.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE,
        ))
        self.repository.add_employee(Employee("EMP-1", "Employee"))
        self.repository.add_identity(PrincipalIdentity(
            "PRINCIPAL-1", "EMP-1", status=IdentityStatus.ACTIVE,
        ))

        class Verifier:
            def verify(inner_self, credential):
                now = int(time.time())
                subjects = {
                    "owner-credential": "owner-subject",
                    "employee-credential": "employee-subject",
                }
                if credential not in subjects:
                    raise ValueError("invalid credential")
                return VerifiedIdentityClaims(
                    "https://identity.example", subjects[credential],
                    "foundation-api", now - 30, now + 3600, now - 10,
                )

        self.owner_app = FoundationApplication(
            self.repository, credential_verifier=Verifier(),
            expected_issuer="https://identity.example",
            expected_audience="foundation-api",
        )
        for subject, principal, employee in (
            ("owner-subject", "OWNER", "EMP-OWNER"),
            ("employee-subject", "PRINCIPAL-1", "EMP-1"),
        ):
            self.owner_app.identity_bindings.add(ExternalIdentityBinding(
                "https://identity.example", subject, principal, employee,
            ))
        self.owner_context = self.owner_app.authenticate("owner-credential")
        self.employee_app = FoundationApplication(
            self.repository, credential_verifier=Verifier(),
            expected_issuer="https://identity.example",
            expected_audience="foundation-api",
        )
        self.employee_context = self.employee_app.authenticate("employee-credential")

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_failed_session_revocation_rolls_back_identity_suspension(self):
        session_id = self.employee_context.session_id
        original_revoke = self.owner_app.sessions.revoke

        def fail_revoke(session_id, *, reason):
            raise RuntimeError("simulated session-store failure")

        with patch.object(self.owner_app.sessions, "revoke", side_effect=fail_revoke):
            with self.assertRaisesRegex(RuntimeError, "simulated session-store failure"):
                self.owner_app.transition_identity_as_owner(
                    self.owner_context, "PRINCIPAL-1",
                    target="suspended", reason="security review",
                )

        self.assertEqual(
            IdentityStatus.ACTIVE,
            self.repository.identities["PRINCIPAL-1"].status,
        )
        self.assertTrue(self.owner_app.sessions.get(session_id).active)
        self.assertFalse(any(
            event.action == "identity.lifecycle.transition"
            and event.resource_id == "PRINCIPAL-1"
            and event.outcome == "suspended"
            for event in self.repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
