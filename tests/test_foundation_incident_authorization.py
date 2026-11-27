import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from ai_group_platform.contracts import EventContractRegistry
from ai_group_platform.incidents import IncidentSeverity, IncidentStatus, SQLiteIncidentRegistry
from ai_group_platform.runtime import PlatformRuntime
from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import AssignmentStatus, RolePermissionGrant, Scope
from group_foundation.repository import PermissionGrant
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        if credential != "valid-credential":
            raise ValueError("invalid credential")
        return self.claims


class FoundationIncidentAuthorizationTests(unittest.TestCase):
    def test_trusted_actor_and_business_permission_are_required_for_incident_transition(self):
        import time
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteRegistryRepository(Path(directory) / "incidents.sqlite3")
            try:
                foundation = FoundationApplication(
                    repository,
                    credential_verifier=StubVerifier(VerifiedIdentityClaims(
                        "https://issuer.example", "subject-1", "tia-api",
                        int(time.time()) - 60, int(time.time()) + 3600,
                        int(time.time()) - 30,
                    )),
                    expected_issuer="https://issuer.example",
                    expected_audience="tia-api",
                )
                foundation.create_group("G-1", "Group")
                foundation.create_company("C-1", "G-1", "Company")
                foundation.create_business("B-1", "G-1", "C-1", "Business")
                foundation.create_employee("EMP-OPS", "Operator")
                foundation.create_role("ROLE-OPS", "Operations")
                foundation.create_assignment(
                    "ASG-OPS", "EMP-OPS", "ROLE-OPS", Scope("G-1", "C-1", "B-1"),
                    AssignmentStatus.ASSIGNED,
                )
                foundation.create_identity("PRINCIPAL-OPS", "EMP-OPS", status="active")
                foundation.create_permission_definition(
                    permission_id="incident:manage", description="Manage operational incidents",
                    owner_reserved=False, actor_id="OWNER",
                )
                foundation.transition_permission_definition(
                    "incident:manage", target="active", actor_id="OWNER",
                )
                repository.add_grant(PermissionGrant(
                    "GR-INCIDENT", "EMP-OPS", "incident:manage", "B-1", "OWNER",
                ))
                repository.add_role_permission(RolePermissionGrant(
                    "RPM-INCIDENT", "ROLE-OPS", "incident:manage",
                    Scope("G-1", "C-1", "B-1"), "OWNER",
                ))
                foundation.identity_bindings.add(ExternalIdentityBinding(
                    "https://issuer.example", "subject-1", "PRINCIPAL-OPS", "EMP-OPS",
                ))
                context = foundation.authenticate("valid-credential")
                runtime = PlatformRuntime(
                    repository.connection, consumer_name="incident-auth-test",
                    contracts=EventContractRegistry(), handlers={},
                )
                incident, _ = runtime.incidents.open_or_get(
                    business_id="B-1", service_id="event-outbox",
                    fingerprint="health:event-outbox:OUTBOX_UNAVAILABLE",
                    severity=IncidentSeverity.CRITICAL, reason_code="OUTBOX_UNAVAILABLE",
                    occurred_at=datetime(2026, 11, 27, 12, tzinfo=timezone.utc),
                )
                updated = foundation.transition_incident_as(
                    context, runtime.incidents, incident_id=incident.incident_id,
                    business_id="B-1", target=IncidentStatus.ACKNOWLEDGED,
                    reason_code="OPERATOR_ACKNOWLEDGED",
                )
                self.assertEqual(updated.acknowledged_by, "EMP-OPS")
                self.assertEqual(updated.status, IncidentStatus.ACKNOWLEDGED)

                from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
                forged = TrustedRequestContext(
                    TrustedPrincipal("PRINCIPAL-OPS", "EMP-OPS", "https://issuer.example", "subject-1"),
                    "forged", "forged-session",
                )
                with self.assertRaises(AccessDeniedError):
                    foundation.transition_incident_as(
                        forged, runtime.incidents, incident_id=incident.incident_id,
                        business_id="B-1", target=IncidentStatus.MITIGATING,
                        reason_code="MITIGATION_STARTED",
                    )
            finally:
                repository.close()

    def test_incident_registry_on_separate_database_is_rejected(self):
        import sqlite3
        import time
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.repository import InMemoryRegistryRepository

        repository = InMemoryRegistryRepository()
        repository.add_employee(Employee("EMP-1", "Employee"))
        repository.add_identity(PrincipalIdentity("P-1", "EMP-1", status=IdentityStatus.ACTIVE))
        now = int(time.time())
        foundation = FoundationApplication(
            repository, credential_verifier=StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "subject-1", "tia-api",
                now - 60, now + 3600, now - 30,
            )), expected_issuer="https://issuer.example", expected_audience="tia-api",
        )
        foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-1", "P-1", "EMP-1",
        ))
        trusted_context = foundation.authenticate("valid-credential")
        other = sqlite3.connect(":memory:")
        try:
            incidents = SQLiteIncidentRegistry(other)
            with self.assertRaisesRegex(AccessDeniedError, "same durable Foundation database"):
                foundation.transition_incident_as(
                    trusted_context, incidents, incident_id="INC-1", business_id="B-1",
                    target=IncidentStatus.ACKNOWLEDGED, reason_code="ACKNOWLEDGED",
                )
        finally:
            other.close()


if __name__ == "__main__":
    unittest.main()
