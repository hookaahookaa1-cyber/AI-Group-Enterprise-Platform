import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from group_foundation.application import FoundationApplication
from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims


class RegistryOwnerWriteAtomicityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(
            Path(self.temp.name) / "registry-owner-atomicity.sqlite3"
        )

        class Verifier:
            def verify(inner_self, credential):
                if credential != "owner-test-credential":
                    raise ValueError("invalid credential")
                now = int(time.time())
                return VerifiedIdentityClaims(
                    "https://owner-issuer.example", "owner-subject",
                    "foundation-api", now - 30, now + 3600, now - 10,
                )

        self.repository.add_employee(Employee("EMP-OWNER", "Owner"))
        self.repository.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE,
        ))
        self.app = FoundationApplication(
            self.repository, credential_verifier=Verifier(),
            expected_issuer="https://owner-issuer.example",
            expected_audience="foundation-api",
        )
        self.app.identity_bindings.add(ExternalIdentityBinding(
            "https://owner-issuer.example", "owner-subject", "OWNER", "EMP-OWNER",
        ))
        self.context = self.app.authenticate("owner-test-credential")

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_failed_owner_audit_rolls_back_registry_record_and_system_event(self):
        append_audit = self.repository.append_audit

        def fail_owner_event(event):
            if event.action == "registry.owner_write.group":
                raise RuntimeError("simulated Owner audit failure")
            append_audit(event)

        with patch.object(self.repository, "append_audit", side_effect=fail_owner_event):
            with self.assertRaisesRegex(RuntimeError, "simulated Owner audit failure"):
                self.app.create_group_as_owner(
                    self.context, "G-ATOMIC", "Atomic Group",
                )

        self.assertNotIn("G-ATOMIC", self.repository.groups)
        self.assertFalse(any(
            event.action == "registry.create.group" and event.resource_id == "G-ATOMIC"
            for event in self.repository.audit_events
        ))
        self.assertFalse(any(
            event.action == "registry.owner_write.group" and event.resource_id == "G-ATOMIC"
            for event in self.repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
