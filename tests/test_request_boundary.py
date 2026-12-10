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


class RealApplicationRequestBoundaryIntegrationTests(unittest.TestCase):
    def setUp(self):
        import time
        from group_foundation.application import FoundationApplication
        from group_foundation.evidence import InMemoryEvidenceContentStore
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.repository import InMemoryRegistryRepository
        from group_foundation.trusted_identity import (
            ExternalIdentityBinding, VerifiedIdentityClaims,
        )

        class Verifier:
            def __init__(self, claims):
                self.claims = claims

            def verify(self, credential):
                if credential != "integration-test-credential":
                    raise ValueError("invalid credential")
                return self.claims

        now = int(time.time())
        self.repo = InMemoryRegistryRepository()
        self.repo.add_employee(Employee("EMP-7", "Integration Employee"))
        self.repo.add_identity(PrincipalIdentity(
            "PRINCIPAL-7", "EMP-7", status=IdentityStatus.ACTIVE
        ))
        self.app = FoundationApplication(
            self.repo,
            credential_verifier=Verifier(VerifiedIdentityClaims(
                "https://issuer.example", "subject-7", "tia-api",
                now - 30, now + 3600, now - 10,
            )),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
            evidence_content_store=InMemoryEvidenceContentStore(),
        )
        self.app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-7", "PRINCIPAL-7", "EMP-7"
        ))
        self.guard = RequestAuthenticationGuard(self.app)

    def test_real_request_context_propagates_correlation_to_evidence_audit(self):
        from group_foundation.models import Business, Company, Group

        self.repo.add_group(Group("G-7", "Group"))
        self.repo.add_company(Company("C-7", "G-7", "Company"))
        self.repo.add_business(Business("B-7", "G-7", "C-7", "Business"))
        context = self.app.authenticate("integration-test-credential")
        record = self.app.register_evidence_as(
            context, evidence_id="EV-REQUEST-7", resource_type="business",
            resource_id="B-7", filename="support.pdf",
            declared_media_type="application/pdf", content=b"evidence bytes",
        )

        request = self.guard.authenticate(
            "integration-test-credential", correlation_id="request-7:trace"
        )
        authentication_events = [
            event for event in self.repo.audit_events
            if event.action == "identity.authentication.success"
            and event.resource_id == request.context.session_id
        ]
        self.assertEqual(1, len(authentication_events))
        self.assertEqual("request-7:trace", authentication_events[0].correlation_id)
        with self.guard.bind(request) as trusted_context:
            self.assertIs(request.context, trusted_context)
            self.assertEqual("EMP-7", request.actor_id)
            self.app.get_evidence_as(trusted_context, record.evidence_id)

        events = [
            event for event in self.repo.audit_events
            if event.resource_type == "evidence"
            and event.resource_id == record.evidence_id
            and event.action == "evidence.metadata_read"
        ]
        self.assertEqual(1, len(events))
        self.assertEqual("request-7:trace", events[0].correlation_id)

    def test_trusted_request_cannot_cross_business_assignment_scope(self):
        from group_foundation.models import (
            AssignmentStatus, Business, Company, Group, Scope,
        )
        from permission_fixtures import seed_permission_catalogue

        self.app.create_group("G-SCOPE", "Scope Group")
        self.app.create_company("C-SCOPE", "G-SCOPE", "Scope Company")
        self.app.create_business("B-SCOPE-A", "G-SCOPE", "C-SCOPE", "Business A")
        self.app.create_business("B-SCOPE-B", "G-SCOPE", "C-SCOPE", "Business B")
        seed_permission_catalogue(self.app)
        self.app.create_role("R-SCOPE-7", "Scoped Role", None)
        self.app.create_assignment(
            "ASN-SCOPE-7", "EMP-7", "R-SCOPE-7",
            Scope("G-SCOPE", "C-SCOPE", "B-SCOPE-A"),
            AssignmentStatus.ASSIGNED,
        )
        self.app.grant_role_permission(
            mapping_id="RPM-SCOPE-7", role_id="R-SCOPE-7",
            permission="business:read",
            scope=Scope("G-SCOPE", "C-SCOPE", "B-SCOPE-A"),
            approved_by="OWNER",
        )
        self.app.grant_business_access(
            grant_id="GR-SCOPE-7", subject_id="EMP-7",
            permission="business:read", business_id="B-SCOPE-A",
            approved_by="OWNER",
        )

        request = self.guard.authenticate("integration-test-credential")
        with self.guard.bind(request) as trusted_context:
            self.app.check_business_access_as(
                trusted_context, permission="business:read",
                business_id="B-SCOPE-A",
            )
            with self.assertRaises(AccessDeniedError):
                self.app.check_business_access_as(
                    trusted_context, permission="business:read",
                    business_id="B-SCOPE-B",
                )

    def test_trusted_registry_reads_return_only_authorized_businesses(self):
        from group_foundation.models import (
            AssignmentStatus, Business, Company, Group, Scope,
        )
        from permission_fixtures import seed_permission_catalogue

        self.app.create_group("G-READ", "Read Group")
        self.app.create_company("C-READ", "G-READ", "Read Company")
        self.app.create_business("B-READ-A", "G-READ", "C-READ", "Authorized Business")
        self.app.create_business("B-READ-B", "G-READ", "C-READ", "Unauthorized Business")
        seed_permission_catalogue(self.app)
        self.app.create_role("R-READ-7", "Read Role", None)
        self.app.create_assignment(
            "ASN-READ-7", "EMP-7", "R-READ-7",
            Scope("G-READ", "C-READ", "B-READ-A"),
            AssignmentStatus.ASSIGNED,
        )
        self.app.grant_role_permission(
            mapping_id="RPM-READ-7", role_id="R-READ-7",
            permission="business:read",
            scope=Scope("G-READ", "C-READ", "B-READ-A"),
            approved_by="OWNER",
        )
        self.app.grant_business_access(
            grant_id="GR-READ-7", subject_id="EMP-7",
            permission="business:read", business_id="B-READ-A",
            approved_by="OWNER",
        )

        request = self.guard.authenticate("integration-test-credential")
        with self.guard.bind(request) as trusted_context:
            visible = self.app.list_businesses_as(
                trusted_context, company_id="C-READ",
            )
            self.assertEqual(["B-READ-A"], [item.business_id for item in visible])
            companies = self.app.list_companies_as(
                trusted_context, group_id="G-READ",
            )
            self.assertEqual(["C-READ"], [item.company_id for item in companies])
            self.assertEqual(
                "B-READ-A",
                self.app.get_business_as(trusted_context, "B-READ-A").business_id,
            )
            with self.assertRaises(AccessDeniedError):
                self.app.get_business_as(trusted_context, "B-READ-B")

    def test_registry_writes_require_trusted_owner_context_and_are_audited(self):
        request = self.guard.authenticate("integration-test-credential")
        with self.guard.bind(request) as trusted_context:
            with self.assertRaises(AccessDeniedError):
                self.app.create_group_as_owner(trusted_context, "G-DENIED", "Denied Group")

            # Model a deployment whose enrolled Owner principal is this authenticated identity.
            self.app.access.owner_id = trusted_context.principal.principal_id
            group = self.app.create_group_as_owner(trusted_context, "G-OWNER", "Owner Group")
            company = self.app.create_company_as_owner(
                trusted_context, "C-OWNER", group.group_id, "Owner Company"
            )
            business = self.app.create_business_as_owner(
                trusted_context, "B-OWNER", group.group_id, company.company_id, "Owner Business"
            )

        self.assertEqual("B-OWNER", business.business_id)
        owner_events = [
            event for event in self.repo.audit_events
            if event.action.startswith("registry.owner_write.")
        ]
        self.assertEqual(3, len(owner_events))
        self.assertTrue(all(event.actor_id == "EMP-7" for event in owner_events))
        self.assertEqual(
            {"G-OWNER", "C-OWNER", "B-OWNER"},
            {event.resource_id for event in owner_events},
        )




    def test_immediate_context_validation_failure_revokes_new_session(self):
        def reject_context(context):
            raise AccessDeniedError("simulated post-authentication context failure")

        self.app._trusted_employee_id = reject_context
        with self.assertRaises(AccessDeniedError):
            self.guard.authenticate(
                "integration-test-credential", correlation_id="post-auth-denial:1",
            )
        sessions = self.app.sessions.list_for_employee("EMP-7")
        self.assertEqual(1, len(sessions))
        self.assertFalse(sessions[0].active)
        self.assertTrue(any(
            event.action == "identity_session.revoke_boundary_validation_failure"
            and event.resource_id == sessions[0].session_id
            and event.outcome == "revoked"
            for event in self.repo.audit_events
        ))
        self.assertTrue(any(
            event.action == "request.authentication_boundary.denied"
            and event.correlation_id == "post-auth-denial:1"
            for event in self.repo.audit_events
        ))

    def test_missing_credential_is_audited_with_request_correlation(self):
        with self.assertRaises(AccessDeniedError):
            self.guard.authenticate("  ", correlation_id="missing-credential:1")
        failures = [
            event for event in self.repo.audit_events
            if event.action == "identity.authentication.failure"
            and event.correlation_id == "missing-credential:1"
        ]
        self.assertEqual(1, len(failures))
        self.assertEqual("SYSTEM", failures[0].actor_id)
        self.assertEqual("denied", failures[0].outcome)
        self.assertEqual("Credential is required", failures[0].reason)

    def test_malformed_provider_claims_are_audited_as_authentication_failure(self):
        from group_foundation.trusted_identity import AuthenticationError

        class MalformedVerifier:
            def verify(self, credential):
                return {"issuer": "https://issuer.example"}

        self.app.authentication.verifier = MalformedVerifier()
        with self.assertRaises(AuthenticationError):
            self.guard.authenticate(
                "integration-test-credential", correlation_id="malformed-claims:1",
            )
        events = [
            event for event in self.repo.audit_events
            if event.action == "identity.authentication.failure"
        ]
        self.assertEqual(1, len(events))
        self.assertEqual("malformed-claims:1", events[0].correlation_id)
        self.assertNotIn("integration-test-credential", repr(events))

    def test_missing_credential_audit_append_rejection_replaces_known_denial(self):
        append_audit = self.repo.append_audit

        def reject_append(event):
            raise RuntimeError("simulated authentication audit append rejection")

        self.repo.append_audit = reject_append
        try:
            with self.assertRaisesRegex(
                RuntimeError, "authentication audit append rejection",
            ):
                self.guard.authenticate(
                    "  ", correlation_id="missing-credential-append-failure:1",
                )
        finally:
            self.repo.append_audit = append_audit

        self.assertFalse(any(
            event.action == "identity.authentication.failure"
            and event.correlation_id == "missing-credential-append-failure:1"
            for event in self.repo.audit_events
        ))

    def test_verifier_failure_audit_append_rejection_replaces_authentication_error(self):
        from group_foundation.trusted_identity import AuthenticationError

        class RejectingVerifier:
            def verify(self, credential):
                raise AuthenticationError("credential rejected")

        self.app.authentication.verifier = RejectingVerifier()
        append_audit = self.repo.append_audit

        def reject_append(event):
            raise RuntimeError("simulated verifier-failure audit append rejection")

        self.repo.append_audit = reject_append
        try:
            with self.assertRaisesRegex(
                RuntimeError, "verifier-failure audit append rejection",
            ):
                self.guard.authenticate(
                    "integration-test-credential",
                    correlation_id="verifier-failure-append-rejection:1",
                )
        finally:
            self.repo.append_audit = append_audit

        self.assertFalse(any(
            event.action == "identity.authentication.failure"
            and event.correlation_id == "verifier-failure-append-rejection:1"
            for event in self.repo.audit_events
        ))


    def test_revoked_session_cannot_reenter_protected_request_boundary(self):
        request = self.guard.authenticate("integration-test-credential")
        with self.guard.bind(request) as trusted_context:
            self.app.revoke_current_session_as(trusted_context)
        with self.assertRaises(AccessDeniedError):
            self.guard.require_context(request)
        denial_events = [
            event for event in self.repo.audit_events
            if event.action == "request.authentication_boundary.denied"
            and event.resource_id == request.correlation_id
        ]
        self.assertEqual(1, len(denial_events))
        self.assertEqual("SYSTEM", denial_events[0].actor_id)
        self.assertEqual("denied", denial_events[0].outcome)
        self.assertEqual(request.correlation_id, denial_events[0].correlation_id)
        self.assertNotIn("integration-test-credential", denial_events[0].reason)
        with self.assertRaises(AccessDeniedError):
            with self.guard.bind(request):
                self.fail("A revoked session must not enter protected work")
