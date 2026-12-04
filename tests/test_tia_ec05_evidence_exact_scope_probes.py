"""EC-05 exact-scope evidence authorization acceptance probe.

This test is intentionally expected to fail against the current facade: a
trusted, registered employee without an evidence.register scope grant can
currently register evidence. It records the missing control without changing
runtime behavior.
"""
import time
import unittest

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.evidence import InMemoryEvidenceContentStore
from group_foundation.models import (
    Business, Company, Employee, Group, IdentityStatus, PrincipalIdentity,
)
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.trusted_identity import (
    ExternalIdentityBinding, VerifiedIdentityClaims,
)


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        if credential != "ec05-probe-credential":
            raise ValueError("invalid credential")
        return self.claims


class CountingEvidenceContentStore(InMemoryEvidenceContentStore):
    def __init__(self):
        super().__init__()
        self.put_calls = 0

    def put_scoped(self, scope_key, storage_key, content):
        self.put_calls += 1
        return super().put_scoped(scope_key, storage_key, content)


class EvidenceExactScopeAuthorizationProbe(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryRegistryRepository()
        self.repository.add_group(Group("G-1", "Group"))
        self.repository.add_company(Company("C-1", "G-1", "Company"))
        self.repository.add_business(Business("B-1", "G-1", "C-1", "Business"))
        self.repository.add_employee(Employee("EMP-1", "Registered Employee"))
        self.repository.add_identity(PrincipalIdentity(
            "PRINCIPAL-1", "EMP-1", status=IdentityStatus.ACTIVE,
        ))

        now = int(time.time())
        claims = VerifiedIdentityClaims(
            "https://issuer.example", "subject-1", "tia-api",
            now - 30, now + 3600, now - 10,
        )
        self.content_store = CountingEvidenceContentStore()
        self.app = FoundationApplication(
            self.repository,
            credential_verifier=StubVerifier(claims),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
            evidence_content_store=self.content_store,
        )
        self.app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-1", "PRINCIPAL-1", "EMP-1",
        ))
        self.context = self.app.authenticate("ec05-probe-credential")

    def test_registered_employee_without_exact_scope_permission_cannot_register(self):
        # No permission catalogue entry, active assignment, role mapping, or
        # explicit scoped grant for evidence.register is configured.
        with self.assertRaises(AccessDeniedError):
            self.app.register_evidence_as(
                self.context,
                evidence_id="EV-EC05-UNAUTHORIZED",
                resource_type="business",
                resource_id="B-1",
                filename="evidence.pdf",
                declared_media_type="application/pdf",
                content=b"non-secret test evidence",
            )

        self.assertEqual(0, self.content_store.put_calls)
        self.assertNotIn("EV-EC05-UNAUTHORIZED", self.repository.evidence_records)
        self.assertFalse(any(
            event.action == "evidence.register"
            and event.resource_id == "EV-EC05-UNAUTHORIZED"
            for event in self.repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
