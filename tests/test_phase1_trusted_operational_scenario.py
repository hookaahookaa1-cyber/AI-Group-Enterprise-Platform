import tempfile
import time
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import AssignmentStatus, IdentityStatus, Scope
from group_foundation.request_boundary import RequestAuthenticationGuard
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims


class MultiPrincipalVerifier:
    def __init__(self):
        self.now = int(time.time())

    def verify(self, credential):
        subjects = {
            "owner-token": ("owner-subject",),
            "operator-token": ("operator-subject",),
        }
        if credential not in subjects:
            raise ValueError("invalid credential")
        subject = subjects[credential][0]
        return VerifiedIdentityClaims(
            "https://identity.example",
            subject,
            "holding-api",
            self.now - 30,
            self.now + 3600,
            self.now - 10,
        )


class PhaseOneTrustedOperationalScenarioTests(unittest.TestCase):
    def test_authenticated_business_operation_suspension_and_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "trusted-operations.sqlite3"
            repository = SQLiteRegistryRepository(database)
            seed_app = FoundationApplication(repository)

            seed_app.create_group("G-TRUSTED", "Trusted Operations Group")
            seed_app.create_company("C-TRUSTED", "G-TRUSTED", "Trusted Operations Company")
            seed_app.create_business("B-TRUSTED-A", "G-TRUSTED", "C-TRUSTED", "Authorized Business")
            seed_app.create_business("B-TRUSTED-B", "G-TRUSTED", "C-TRUSTED", "Separate Business")
            seed_app.create_employee("EMP-OWNER", "Enrolled Owner")
            seed_app.create_employee("EMP-OPERATOR", "Authorized Operator")
            seed_app.create_role("ROLE-OPERATOR", "Business Operator")
            seed_app.create_assignment(
                "ASN-OPERATOR-A", "EMP-OPERATOR", "ROLE-OPERATOR",
                Scope("G-TRUSTED", "C-TRUSTED", "B-TRUSTED-A"),
                AssignmentStatus.ASSIGNED,
            )
            seed_app.create_identity("OWNER", "EMP-OWNER", status="active")
            seed_app.create_identity("PRINCIPAL-OPERATOR", "EMP-OPERATOR", status="active")

            seed_app.create_permission_definition(
                permission_id="business:read",
                description="Read business information",
                owner_reserved=False,
                actor_id="OWNER",
            )
            seed_app.transition_permission_definition(
                "business:read", target="active", actor_id="OWNER",
            )
            seed_app.grant_role_permission(
                mapping_id="RPM-OPERATOR-READ", role_id="ROLE-OPERATOR",
                permission="business:read",
                scope=Scope("G-TRUSTED", "C-TRUSTED", "B-TRUSTED-A"),
                approved_by="OWNER",
            )
            seed_app.grant_business_access(
                grant_id="GR-OPERATOR-A", subject_id="EMP-OPERATOR",
                permission="business:read", business_id="B-TRUSTED-A",
                approved_by="OWNER",
            )

            verifier = MultiPrincipalVerifier()
            owner_app = FoundationApplication(
                repository, credential_verifier=verifier,
                expected_issuer="https://identity.example",
                expected_audience="holding-api",
            )
            operator_app = FoundationApplication(
                repository, credential_verifier=verifier,
                expected_issuer="https://identity.example",
                expected_audience="holding-api",
            )
            owner_app.identity_bindings.add(ExternalIdentityBinding(
                "https://identity.example", "owner-subject", "OWNER", "EMP-OWNER",
            ))
            operator_app.identity_bindings.add(ExternalIdentityBinding(
                "https://identity.example", "operator-subject",
                "PRINCIPAL-OPERATOR", "EMP-OPERATOR",
            ))

            owner_guard = RequestAuthenticationGuard(owner_app)
            operator_guard = RequestAuthenticationGuard(operator_app)
            owner_request = owner_guard.authenticate(
                "owner-token", correlation_id="trusted-owner-operation",
            )
            operator_request = operator_guard.authenticate(
                "operator-token", correlation_id="trusted-operator-operation",
            )

            with operator_guard.bind(operator_request) as trusted_context:
                business = operator_app.get_business_as(
                    trusted_context, "B-TRUSTED-A",
                )
                self.assertEqual("Authorized Business", business.name)
                visible = operator_app.list_businesses_as(
                    trusted_context, group_id="G-TRUSTED",
                )
                self.assertEqual(
                    {"B-TRUSTED-A"},
                    {item.business_id for item in visible},
                )
                with self.assertRaises(AccessDeniedError):
                    operator_app.check_business_access_as(
                        trusted_context, permission="business:read",
                        business_id="B-TRUSTED-B",
                    )

            owner_context = owner_guard.require_context(owner_request)
            owner_app.transition_identity_as_owner(
                owner_context,
                "PRINCIPAL-OPERATOR",
                target="suspended",
                reason="Phase 1 acceptance security suspension",
            )

            with self.assertRaises(AccessDeniedError):
                operator_guard.require_context(operator_request)

            operator_session = operator_app.sessions.get(
                operator_request.context.session_id,
            )
            self.assertIsNotNone(operator_session)
            self.assertFalse(operator_session.active)
            self.assertFalse(repository.grants["GR-OPERATOR-A"].active)
            self.assertEqual(
                IdentityStatus.SUSPENDED,
                repository.identities["PRINCIPAL-OPERATOR"].status,
            )

            operator_events = repository.list_audit_events(
                correlation_id="trusted-operator-operation",
            )
            self.assertTrue(any(
                event.action == "business:read" and event.outcome == "allowed"
                for event in operator_events
            ))
            self.assertTrue(any(
                event.action == "request.authentication_boundary.denied"
                and event.outcome == "denied"
                for event in operator_events
            ))

            repository.close()
            reopened = SQLiteRegistryRepository(database)
            try:
                self.assertEqual(
                    IdentityStatus.SUSPENDED,
                    reopened.identities["PRINCIPAL-OPERATOR"].status,
                )
                self.assertFalse(reopened.grants["GR-OPERATOR-A"].active)
                reopened_app = FoundationApplication(reopened)
                persisted_sessions = reopened_app.sessions.list_for_employee("EMP-OPERATOR")
                self.assertEqual(1, len(persisted_sessions))
                self.assertFalse(persisted_sessions[0].active)
                persisted_events = reopened.list_audit_events(
                    correlation_id="trusted-operator-operation",
                )
                self.assertEqual(
                    [event.event_id for event in operator_events],
                    [event.event_id for event in persisted_events],
                )
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main()
