import sqlite3
import unittest

from group_foundation.trusted_identity import (
    AuthenticationBoundary, AuthenticationError, ExternalIdentityBinding,
    InMemoryIdentityBindingStore, SQLiteIdentityBindingStore, VerifiedIdentityClaims,
)


class StubVerifier:
    def __init__(self, claims=None, error=None):
        self.claims, self.error = claims, error

    def verify(self, credential):
        if self.error:
            raise self.error
        return self.claims


class TrustedIdentityTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteIdentityBindingStore(self.db)
        self.store.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-123", "PRINCIPAL-1", "EMP-1"
        ))
        self.claims = VerifiedIdentityClaims(
            "https://issuer.example", "subject-123", "tia-api", 900, 1100, 950
        )

    def tearDown(self):
        self.db.close()

    def boundary(self, claims=None, error=None):
        return AuthenticationBoundary(
            StubVerifier(claims or self.claims, error), self.store,
            expected_issuer="https://issuer.example",
            expected_audience="tia-api", clock=lambda: 1000,
        )

    def test_verified_claims_resolve_to_internal_principal(self):
        context = self.boundary().authenticate("opaque-credential")
        self.assertEqual("PRINCIPAL-1", context.principal.principal_id)
        self.assertEqual("EMP-1", context.principal.employee_id)
        self.assertEqual("verified_external_credential", context.authentication_method)

    def test_invalid_signature_or_provider_failure_is_denied(self):
        with self.assertRaises(AuthenticationError):
            self.boundary(error=ValueError("bad signature")).authenticate("bad")

    def test_wrong_issuer_and_audience_are_denied(self):
        cases = (
            VerifiedIdentityClaims("https://evil.example", "subject-123", "tia-api", 900, 1100),
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "other-api", 900, 1100),
        )
        for claims in cases:
            with self.assertRaises(AuthenticationError):
                self.boundary(claims).authenticate("credential")

    def test_expired_future_and_not_before_credentials_are_denied(self):
        cases = (
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "tia-api", 900, 1000),
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "tia-api", 1001, 1100),
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "tia-api", 900, 1100, 1001),
        )
        for claims in cases:
            with self.assertRaises(AuthenticationError):
                self.boundary(claims).authenticate("credential")

    def test_unmapped_and_inactive_external_subjects_are_denied(self):
        unknown = VerifiedIdentityClaims(
            "https://issuer.example", "unknown-subject", "tia-api", 900, 1100
        )
        with self.assertRaises(AuthenticationError):
            self.boundary(unknown).authenticate("credential")
        self.store.set_active("https://issuer.example", "subject-123", False)
        with self.assertRaises(AuthenticationError):
            self.boundary().authenticate("credential")



    def test_external_binding_rejects_malformed_identifiers_and_active_state(self):
        malformed = (
            ExternalIdentityBinding(
                "https://issuer.example", "subject-bad", "PRINCIPAL-BAD", "EMP-BAD",
                active="false",
            ),
            ExternalIdentityBinding(
                None, "subject-bad", "PRINCIPAL-BAD", "EMP-BAD",
            ),
        )
        for binding in malformed:
            with self.subTest(binding=binding), self.assertRaises(ValueError):
                self.store.add(binding)
        with self.assertRaises(ValueError):
            self.store.set_active("https://issuer.example", "subject-123", "false")
        memory_store = InMemoryIdentityBindingStore()
        with self.assertRaises(ValueError):
            memory_store.add(malformed[0])
        memory_store.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-memory", "PRINCIPAL-MEMORY", "EMP-MEMORY",
        ))
        with self.assertRaises(ValueError):
            memory_store.set_active("https://issuer.example", "subject-memory", "false")

    def test_malformed_provider_claims_are_rejected_as_authentication_errors(self):
        malformed = (
            None,
            "not-verified-claims",
            VerifiedIdentityClaims(
                "https://issuer.example", "subject-123", "tia-api", "900", 1100,
            ),
            VerifiedIdentityClaims(
                "https://issuer.example", None, "tia-api", 900, 1100,
            ),
            VerifiedIdentityClaims(
                "https://issuer.example", "subject-123", "tia-api", 900, True,
            ),
            VerifiedIdentityClaims(
                "https://issuer.example", "subject-123", "tia-api", 900, 1100, "950",
            ),
            VerifiedIdentityClaims(
                "https://issuer.example", "subject-123", "tia-api", 1100, 900,
            ),
            VerifiedIdentityClaims(
                "https://issuer.example", "subject-123", "tia-api", -1, 1100,
            ),
            VerifiedIdentityClaims(
                "https://issuer.example", "subject-123", "tia-api", 900, 1100, 1200,
            ),
            VerifiedIdentityClaims(
                "https://issuer.example", "subject-123", "tia-api", 900, 1100, 1100,
            ),
        )
        for claims in malformed:
            boundary = AuthenticationBoundary(
                StubVerifier(claims=claims), self.store,
                expected_issuer="https://issuer.example",
                expected_audience="tia-api", clock=lambda: 1000,
            )
            with self.subTest(claims=claims), self.assertRaises(AuthenticationError):
                boundary.authenticate("credential")

    def test_non_text_credentials_are_rejected_without_attribute_errors(self):
        boundary = self.boundary()
        for credential in (None, b"credential", 123):
            with self.subTest(credential=credential), self.assertRaises(AuthenticationError):
                boundary.authenticate(credential)


    def test_resolved_binding_must_match_verified_issuer_subject_and_state(self):
        invalid_bindings = (
            ExternalIdentityBinding(
                "https://other-issuer.example", "subject-123",
                "PRINCIPAL-1", "EMP-1",
            ),
            ExternalIdentityBinding(
                "https://issuer.example", "other-subject",
                "PRINCIPAL-1", "EMP-1",
            ),
            ExternalIdentityBinding(
                "https://issuer.example", "subject-123",
                "PRINCIPAL-1", "EMP-1", active="false",
            ),
        )
        for invalid_binding in invalid_bindings:
            class MismatchedBindingStore:
                def get(self, issuer, subject):
                    return invalid_binding

            boundary = AuthenticationBoundary(
                StubVerifier(self.claims), MismatchedBindingStore(),
                expected_issuer="https://issuer.example",
                expected_audience="tia-api", clock=lambda: 1000,
            )
            with self.subTest(binding=invalid_binding), self.assertRaises(AuthenticationError):
                boundary.authenticate("credential")

    def test_external_subject_and_internal_identity_uniqueness(self):
        with self.assertRaises(ValueError):
            self.store.add(ExternalIdentityBinding(
                "https://issuer.example", "subject-123", "PRINCIPAL-2", "EMP-2"
            ))
        with self.assertRaises(ValueError):
            self.store.add(ExternalIdentityBinding(
                "https://other.example", "subject-456", "PRINCIPAL-1", "EMP-2"
            ))


if __name__ == "__main__":
    unittest.main()


class TrustedApplicationIntegrationTests(unittest.TestCase):
    def setUp(self):
        from group_foundation.application import FoundationApplication
        from group_foundation.models import (
            Assignment, AssignmentStatus, Business, Company, Employee, Group,
            IdentityStatus, JobRole, PrincipalIdentity, Scope,
        )
        from group_foundation.repository import InMemoryRegistryRepository
        self.repo = InMemoryRegistryRepository()
        self.repo.add_group(Group("G-1", "Group"))
        self.repo.add_company(Company("C-1", "G-1", "Company"))
        self.repo.add_business(Business("B-1", "G-1", "C-1", "Business"))
        self.repo.add_employee(Employee("EMP-1", "Employee"))
        self.repo.add_role(JobRole("ROLE-1", "Operator", None))
        self.repo.add_identity(PrincipalIdentity("PRINCIPAL-1", "EMP-1", status=IdentityStatus.ACTIVE))
        self.repo.add_assignment(Assignment(
            "ASG-1", "EMP-1", "ROLE-1", Scope("G-1", "C-1", "B-1"),
            AssignmentStatus.ASSIGNED,
        ))
        import time
        now = int(time.time())
        self.verifier = StubVerifier(VerifiedIdentityClaims(
            "https://issuer.example", "subject-123", "tia-api", now - 100, now + 3600, now - 50
        ))
        self.app = FoundationApplication(
            self.repo, credential_verifier=self.verifier,
            expected_issuer="https://issuer.example", expected_audience="tia-api",
        )
        self.app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-123", "PRINCIPAL-1", "EMP-1"
        ))

    def test_scoped_approval_request_uses_authenticated_actor_and_group_scope(self):
        from group_foundation.models import Scope
        self.app.create_permission_definition(
            permission_id="company.registry.create",
            description="Create a platform Company record",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            "company.registry.create", target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-COMPANY-GROUP", action="company.registry.create",
            scope_key="group:G-1", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule(
            "AR-COMPANY-GROUP", target="active", actor_id="OWNER",
        )
        context = self.app.authenticate("credential")
        request = self.app.create_scoped_approval_request_as(
            context, request_id="APR-GROUP-SCOPED",
            action="company.registry.create", scope=Scope("G-1"),
            evidence_refs=("company-blueprint://CBP-001@1",),
        )
        self.assertEqual(request.scope_key, "group:G-1")
        self.assertEqual(request.requester_id, "EMP-1")
        self.assertEqual(request.preparer_id, "EMP-1")

    def test_authenticated_context_is_required_and_actor_is_derived(self):
        from group_foundation.errors import AccessDeniedError
        from group_foundation.trusted_identity import TrustedRequestContext, TrustedPrincipal
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access_as(
                TrustedRequestContext(TrustedPrincipal("PRINCIPAL-1", "EMP-1",
                    "https://issuer.example", "subject-123"), "now", "forged"),
                permission="read", business_id="B-1",
            )
        context = self.app.authenticate("credential")
        with self.assertRaises(TypeError):
            self.app.check_business_access_as(
                context, permission="read", business_id="B-1", actor_id="OWNER"
            )

    def test_register_evidence_as_currently_does_not_require_exact_scope_permission(self):
        from group_foundation.evidence import EvidenceRegistryService, InMemoryEvidenceContentStore

        store = InMemoryEvidenceContentStore()
        self.app.evidence = EvidenceRegistryService(self.repo, store)
        context = self.app.authenticate("credential")

        # The fixture has an active authenticated employee and a valid Business
        # resource, but deliberately creates no scoped evidence-registration grant.
        record = self.app.register_evidence_as(
            context,
            evidence_id="EV-FACADE-NO-SCOPE-GRANT",
            resource_type="business",
            resource_id="B-1",
            filename="scope-check.txt",
            declared_media_type="text/plain",
            content=b"facade scope characterization",
        )

        # Characterizes the current facade gap only; it is not the desired policy.
        self.assertEqual("EMP-1", record.uploaded_by)
        self.assertEqual(
            b"facade scope characterization",
            store.get_scoped("business:B-1", record.storage_key),
        )

    def test_inactive_workforce_identity_is_denied_after_authentication(self):
        from dataclasses import replace
        from group_foundation.errors import AccessDeniedError
        from group_foundation.models import IdentityStatus
        self.repo.update_identity(replace(
            self.repo.identities["PRINCIPAL-1"], status=IdentityStatus.SUSPENDED
        ))
        with self.assertRaises(AccessDeniedError):
            self.app.authenticate("credential")

    def test_binding_deactivation_invalidates_an_issued_context(self):
        from group_foundation.errors import AccessDeniedError
        context = self.app.authenticate("credential")
        self.app.identity_bindings.set_active(
            "https://issuer.example", "subject-123", False
        )
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access_as(
                context, permission="read", business_id="B-1"
            )


    def test_sqlite_external_binding_survives_repository_reopen(self):
        import tempfile
        from pathlib import Path
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.sqlite_repository import SQLiteRegistryRepository

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "identity.sqlite3"
            repository = SQLiteRegistryRepository(path)
            repository.add_employee(Employee("EMP-PERSIST", "Persistent Employee"))
            repository.add_identity(PrincipalIdentity(
                "PRINCIPAL-PERSIST", "EMP-PERSIST", status=IdentityStatus.ACTIVE
            ))
            from group_foundation.application import FoundationApplication
            app = FoundationApplication(
                repository, credential_verifier=self.verifier,
                expected_issuer="https://issuer.example", expected_audience="tia-api",
            )
            app.identity_bindings.add(ExternalIdentityBinding(
                "https://issuer.example", "subject-123", "PRINCIPAL-PERSIST", "EMP-PERSIST"
            ))
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                reopened_app = FoundationApplication(
                    reopened, credential_verifier=self.verifier,
                    expected_issuer="https://issuer.example", expected_audience="tia-api",
                )
                context = reopened_app.authenticate("credential")
                self.assertEqual("EMP-PERSIST", context.principal.employee_id)
            finally:
                reopened.close()


    def test_owner_cannot_prepare_review_or_approve_the_same_request(self):
        import time
        from group_foundation.application import FoundationApplication
        from group_foundation.errors import AccessDeniedError
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity, ApprovalRequestStatus
        from group_foundation.repository import ApprovalRequest
        from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims

        self.repo.add_employee(Employee("EMP-OWNER", "Owner"))
        self.repo.add_identity(PrincipalIdentity("OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE))
        owner_now = int(time.time())
        owner_verifier = StubVerifier(VerifiedIdentityClaims(
            "https://issuer.example", "owner-subject", "tia-api",
            owner_now - 30, owner_now + 3600, owner_now - 10,
        ))
        owner_app = FoundationApplication(
            self.repo, credential_verifier=owner_verifier,
            expected_issuer="https://issuer.example", expected_audience="tia-api",
        )
        owner_app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "owner-subject", "OWNER", "EMP-OWNER"
        ))
        owner_context = owner_app.authenticate("owner-credential")
        with self.assertRaises(AccessDeniedError):
            owner_app.create_approval_request_as(
                owner_context, request_id="APR-OWNER", action="finance.commit",
                business_id="B-1",
            )
        self.repo.approval_requests["APR-SELF"] = ApprovalRequest(
            "APR-SELF", "finance.commit", "business:B-1",
            "EMP-OWNER", "EMP-OWNER", ApprovalRequestStatus.DRAFT,
        )
        with self.assertRaises(AccessDeniedError):
            owner_app.decide_approval_request_as_owner(
                owner_context, "APR-SELF", approved=True,
            )
        with self.assertRaises(AccessDeniedError):
            owner_app.review_approval_request_as(
                owner_context, "APR-SELF", approved=True,
            )



    def test_issued_context_registry_releases_unreferenced_contexts(self):
        import gc
        context = self.app.authenticate("credential")
        context_id = id(context)
        self.assertIn(context_id, self.app._issued_contexts)
        del context
        gc.collect()
        self.assertNotIn(context_id, self.app._issued_contexts)

    def test_session_revocation_invalidates_current_context(self):
        from group_foundation.errors import AccessDeniedError
        context = self.app.authenticate("credential")
        self.app.revoke_current_session_as(context)
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access_as(context, permission="read", business_id="B-1")

    def test_session_revocation_persists_after_sqlite_reopen(self):
        import tempfile
        from pathlib import Path
        from group_foundation.application import FoundationApplication
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.sqlite_repository import SQLiteRegistryRepository
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sessions.sqlite3"
            first = SQLiteRegistryRepository(path)
            first.add_employee(Employee("EMP-SESSION", "Session Employee"))
            first.add_identity(PrincipalIdentity("PRINCIPAL-SESSION", "EMP-SESSION", status=IdentityStatus.ACTIVE))
            first_app = FoundationApplication(first, credential_verifier=self.verifier,
                expected_issuer="https://issuer.example", expected_audience="tia-api")
            first_app.identity_bindings.add(ExternalIdentityBinding(
                "https://issuer.example", "subject-123", "PRINCIPAL-SESSION", "EMP-SESSION"))
            context = first_app.authenticate("credential")
            first_app.revoke_current_session_as(context)
            session_id = context.session_id
            first.close()
            reopened = SQLiteRegistryRepository(path)
            try:
                second_app = FoundationApplication(reopened, credential_verifier=self.verifier,
                    expected_issuer="https://issuer.example", expected_audience="tia-api")
                self.assertIsNotNone(second_app.sessions.get(session_id))
                self.assertFalse(second_app.sessions.get(session_id).active)
            finally:
                reopened.close()

    def test_owner_can_revoke_another_session_but_non_owner_cannot(self):
        from group_foundation.errors import AccessDeniedError
        owner_app, owner_context = self._owner_app_context()
        target_context = self.app.authenticate("credential")
        with self.assertRaises(AccessDeniedError):
            self.app.revoke_session_as_owner(self.app.authenticate("credential"),
                session_id=target_context.session_id, reason="security review")
        owner_app.revoke_session_as_owner(owner_context,
            session_id=target_context.session_id, reason="security review")
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access_as(target_context, permission="read", business_id="B-1")

    def _owner_app_context(self):
        import time
        from group_foundation.application import FoundationApplication
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
        self.repo.add_employee(Employee("EMP-OWNER-SESSION", "Owner"))
        self.repo.add_identity(PrincipalIdentity("OWNER", "EMP-OWNER-SESSION", status=IdentityStatus.ACTIVE))
        now = int(time.time())
        verifier = StubVerifier(VerifiedIdentityClaims("https://issuer.example",
            "owner-session-subject", "tia-api", now - 20, now + 3600, now - 10))
        owner_app = FoundationApplication(self.repo, credential_verifier=verifier,
            expected_issuer="https://issuer.example", expected_audience="tia-api")
        owner_app.identity_bindings.add(ExternalIdentityBinding("https://issuer.example",
            "owner-session-subject", "OWNER", "EMP-OWNER-SESSION"))
        return owner_app, owner_app.authenticate("owner-session-credential")



    def test_external_identity_deactivation_revokes_sessions_and_reactivation_does_not_restore(self):
        from group_foundation.errors import AccessDeniedError
        owner_app, owner_context = self._owner_app_context()
        employee_context = self.app.authenticate("credential")
        session_id = employee_context.session_id

        with self.assertRaises(ValueError):
            owner_app.set_external_identity_active(
                owner_context, issuer="https://issuer.example",
                subject="subject-123", active=False,
            )
        owner_app.set_external_identity_active(
            owner_context, issuer="https://issuer.example",
            subject="subject-123", active=False, reason="security incident",
        )
        self.assertFalse(owner_app.sessions.get(session_id).active)
        self.assertTrue(any(
            event.action == "identity_session.revoke_external_identity"
            and event.resource_id == session_id
            for event in self.repo.audit_events
        ))

        owner_app.set_external_identity_active(
            owner_context, issuer="https://issuer.example",
            subject="subject-123", active=True,
        )
        self.assertFalse(owner_app.sessions.get(session_id).active)
        with self.assertRaises(AccessDeniedError):
            self.app._trusted_employee_id(employee_context)

        replacement_context = self.app.authenticate("credential")
        self.assertEqual("EMP-1", self.app._trusted_employee_id(replacement_context))


    def test_binding_deactivation_rolls_back_if_session_revocation_fails(self):
        import tempfile
        import time
        from pathlib import Path
        from group_foundation.application import FoundationApplication
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.sqlite_repository import SQLiteRegistryRepository

        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteRegistryRepository(Path(directory) / "binding-atomicity.sqlite3")
            try:
                repository.add_employee(Employee("EMP-1", "Employee"))
                repository.add_identity(PrincipalIdentity(
                    "PRINCIPAL-1", "EMP-1", status=IdentityStatus.ACTIVE,
                ))
                repository.add_employee(Employee("EMP-OWNER", "Owner"))
                repository.add_identity(PrincipalIdentity(
                    "OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE,
                ))
                now = int(time.time())
                employee_app = FoundationApplication(
                    repository,
                    credential_verifier=StubVerifier(VerifiedIdentityClaims(
                        "https://issuer.example", "employee-subject", "tia-api",
                        now - 30, now + 3600, now - 10,
                    )),
                    expected_issuer="https://issuer.example", expected_audience="tia-api",
                )
                employee_app.identity_bindings.add(ExternalIdentityBinding(
                    "https://issuer.example", "employee-subject",
                    "PRINCIPAL-1", "EMP-1",
                ))
                owner_app = FoundationApplication(
                    repository,
                    credential_verifier=StubVerifier(VerifiedIdentityClaims(
                        "https://issuer.example", "owner-subject", "tia-api",
                        now - 30, now + 3600, now - 10,
                    )),
                    expected_issuer="https://issuer.example", expected_audience="tia-api",
                )
                owner_app.identity_bindings.add(ExternalIdentityBinding(
                    "https://issuer.example", "owner-subject", "OWNER", "EMP-OWNER",
                ))
                employee_context = employee_app.authenticate("employee-credential")
                owner_context = owner_app.authenticate("owner-credential")
                session_id = employee_context.session_id
                original_revoke = owner_app.sessions.revoke

                def fail_target_session(target_id, *, reason=""):
                    if target_id == session_id:
                        raise RuntimeError("simulated session revocation failure")
                    return original_revoke(target_id, reason=reason)

                owner_app.sessions.revoke = fail_target_session
                with self.assertRaisesRegex(RuntimeError, "simulated session revocation failure"):
                    owner_app.set_external_identity_active(
                        owner_context, issuer="https://issuer.example",
                        subject="employee-subject", active=False, reason="security incident",
                    )

                binding = owner_app.identity_bindings.get(
                    "https://issuer.example", "employee-subject",
                )
                self.assertTrue(binding.active)
                self.assertTrue(employee_app.sessions.get(session_id).active)
                self.assertFalse(any(
                    event.action == "external_identity.state"
                    and event.resource_id == "PRINCIPAL-1"
                    and event.outcome == "inactive"
                    for event in repository.audit_events
                ))
            finally:
                repository.close()

    def test_suspending_workforce_identity_revokes_all_active_sessions(self):
        from group_foundation.errors import AccessDeniedError
        owner_app, owner_context = self._owner_app_context()
        employee_context = self.app.authenticate("credential")
        session_id = employee_context.session_id
        owner_app.transition_identity_as_owner(
            owner_context, "PRINCIPAL-1", target="suspended", reason="security investigation"
        )
        self.assertFalse(owner_app.sessions.get(session_id).active)
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access_as(
                employee_context, permission="read", business_id="B-1"
            )


    def test_owner_cannot_deactivate_own_only_external_identity_binding(self):
        from group_foundation.errors import AccessDeniedError
        owner_app, owner_context = self._owner_app_context()
        session_id = owner_context.session_id

        with self.assertRaises(AccessDeniedError):
            owner_app.set_external_identity_active(
                owner_context,
                issuer="https://issuer.example",
                subject="owner-session-subject",
                active=False,
                reason="security incident",
            )

        binding = owner_app.identity_bindings.get(
            "https://issuer.example", "owner-session-subject",
        )
        self.assertTrue(binding.active)
        self.assertTrue(owner_app.sessions.get(session_id).active)
        self.assertEqual(
            "EMP-OWNER-SESSION",
            owner_app._trusted_employee_id(owner_context),
        )

    def test_owner_cannot_suspend_or_revoke_own_only_workforce_identity(self):
        from group_foundation.errors import AccessDeniedError
        from group_foundation.models import IdentityStatus
        owner_app, owner_context = self._owner_app_context()
        session_id = owner_context.session_id

        for target in ("suspended", "revoked"):
            with self.subTest(target=target), self.assertRaises(AccessDeniedError):
                owner_app.transition_identity_as_owner(
                    owner_context, "OWNER", target=target,
                    reason="security incident",
                )

        self.assertEqual(
            IdentityStatus.ACTIVE,
            self.repo.identities["OWNER"].status,
        )
        self.assertTrue(owner_app.sessions.get(session_id).active)
        self.assertEqual(
            "EMP-OWNER-SESSION",
            owner_app._trusted_employee_id(owner_context),
        )

    def test_owner_can_list_and_bulk_revoke_employee_sessions(self):
        from group_foundation.errors import AccessDeniedError
        owner_app, owner_context = self._owner_app_context()
        first = self.app.authenticate("credential")
        second = self.app.authenticate("credential")
        sessions = owner_app.list_employee_sessions_as_owner(
            owner_context, employee_id="EMP-1"
        )
        self.assertEqual(2, len(sessions))
        self.assertTrue(all(not hasattr(item, "subject") for item in sessions))
        self.assertTrue(all(not hasattr(item, "issuer") for item in sessions))
        revoked = owner_app.revoke_employee_sessions_as_owner(
            owner_context, employee_id="EMP-1", reason="account containment"
        )
        self.assertEqual({first.session_id, second.session_id}, set(revoked))
        for context in (first, second):
            with self.assertRaises(AccessDeniedError):
                self.app.check_business_access_as(context, permission="read", business_id="B-1")

    def test_non_owner_cannot_list_or_bulk_revoke_sessions(self):
        from group_foundation.errors import AccessDeniedError
        context = self.app.authenticate("credential")
        with self.assertRaises(AccessDeniedError):
            self.app.list_employee_sessions_as_owner(context, employee_id="EMP-1")
        with self.assertRaises(AccessDeniedError):
            self.app.revoke_employee_sessions_as_owner(
                context, employee_id="EMP-1", reason="not authorized"
            )


    def test_authentication_success_and_failure_are_audited_without_credentials(self):
        from group_foundation.trusted_identity import AuthenticationError
        context = self.app.authenticate("super-secret-test-credential")
        events = self.repo.list_audit_events(resource_type="identity_session")
        self.assertTrue(any(e.action == "identity.authentication.success" and
                            e.resource_id == context.session_id for e in events))
        failing_app = __import__(
            "group_foundation.application", fromlist=["FoundationApplication"]
        ).FoundationApplication(
            self.repo, credential_verifier=StubVerifier(error=ValueError("bad signature")),
            expected_issuer="https://issuer.example", expected_audience="tia-api",
        )
        with self.assertRaises(AuthenticationError):
            failing_app.authenticate("never-log-this-credential")
        failures = self.repo.list_audit_events(resource_type="authentication_attempt")
        self.assertTrue(any(e.action == "identity.authentication.failure" for e in failures))
        self.assertNotIn("never-log-this-credential", repr(failures))
        self.assertNotIn("super-secret-test-credential", repr(events))


    def test_trusted_context_rejects_session_record_binding_mismatch(self):
        from dataclasses import replace
        from group_foundation.errors import AccessDeniedError
        context = self.app.authenticate("credential")
        stored = self.app.sessions.get(context.session_id)
        self.app.sessions._items[context.session_id] = replace(
            stored, subject="different-external-subject"
        )
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access_as(
                context, permission="read", business_id="B-1"
            )


    def test_protected_request_rejects_binding_store_subject_mismatch(self):
        from group_foundation.errors import AccessDeniedError
        from group_foundation.trusted_identity import ExternalIdentityBinding
        context = self.app.authenticate("credential")

        class InconsistentBindingStore:
            def get(self, issuer, subject):
                return ExternalIdentityBinding(
                    "https://other-issuer.example", "other-subject",
                    context.principal.principal_id, context.principal.employee_id,
                )

        self.app.identity_bindings = InconsistentBindingStore()
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access_as(
                context, permission="read", business_id="B-1",
            )


class TrustedEvidenceAccessAuditTests(unittest.TestCase):
    def setUp(self):
        TrustedApplicationIntegrationTests.setUp(self)
        from group_foundation.application import FoundationApplication
        from group_foundation.evidence import InMemoryEvidenceContentStore
        self.store = InMemoryEvidenceContentStore()
        self.app = FoundationApplication(
            self.repo, credential_verifier=self.verifier,
            expected_issuer="https://issuer.example", expected_audience="tia-api",
            evidence_content_store=self.store,
        )
        self.context = self.app.authenticate("credential")

    def test_metadata_read_is_audited_without_exposing_content(self):
        record = self.app.register_evidence_as(
            self.context, evidence_id="EV-AUDIT-1", resource_type="business",
            resource_id="B-1", filename="quote.pdf",
            declared_media_type="application/pdf", content=b"private quote bytes",
        )
        result = self.app.get_evidence_as(self.context, record.evidence_id)
        self.assertEqual(record.evidence_id, result.evidence_id)
        event = self.repo.audit_events[-1]
        self.assertEqual("evidence.metadata_read", event.action)
        self.assertEqual("allowed", event.outcome)
        self.assertNotIn("private quote bytes", repr(event))

    def test_missing_evidence_lookup_is_audited_as_denied(self):
        from group_foundation.errors import RecordNotFoundError
        with self.assertRaises(RecordNotFoundError):
            self.app.get_evidence_as(self.context, "EV-DOES-NOT-EXIST")
        event = self.repo.audit_events[-1]
        self.assertEqual("evidence.metadata_read", event.action)
        self.assertEqual("denied", event.outcome)
        self.assertEqual("EV-DOES-NOT-EXIST", event.resource_id)

    def test_integrity_verification_access_and_result_are_both_audited(self):
        record = self.app.register_evidence_as(
            self.context, evidence_id="EV-AUDIT-2", resource_type="business",
            resource_id="B-1", filename="quote.pdf",
            declared_media_type="application/pdf", content=b"private quote bytes",
        )
        verified = self.app.verify_evidence_integrity_as(self.context, record.evidence_id)
        self.assertEqual("integrity_verified", verified.status.value)
        actions = [event.action for event in self.repo.audit_events
                   if event.resource_id == record.evidence_id]
        self.assertIn("evidence.integrity_verify", actions)
        self.assertIn("evidence.integrity_check", actions)


    def test_non_uploader_evidence_metadata_and_integrity_access_are_denied_and_audited(self):
        from group_foundation.errors import AccessDeniedError
        self.repo.add_employee(__import__(
            "group_foundation.models", fromlist=["Employee"]
        ).Employee("EMP-OTHER-EVIDENCE", "Other Uploader"))
        record = self.app.evidence.register(
            evidence_id="EV-OTHER-UPLOADER", resource_type="business",
            resource_id="B-1", filename="private.pdf",
            declared_media_type="application/pdf", content=b"private bytes",
            uploaded_by="EMP-OTHER-EVIDENCE",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.get_evidence_as(self.context, record.evidence_id)
        metadata_event = self.repo.audit_events[-1]
        self.assertEqual("evidence.metadata_read", metadata_event.action)
        self.assertEqual("denied", metadata_event.outcome)
        with self.assertRaises(AccessDeniedError):
            self.app.verify_evidence_integrity_as(self.context, record.evidence_id)
        integrity_event = self.repo.audit_events[-1]
        self.assertEqual("evidence.integrity_verify", integrity_event.action)
        self.assertEqual("denied", integrity_event.outcome)

        import time
        from group_foundation.application import FoundationApplication
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
        self.repo.add_employee(Employee("EMP-OWNER-EVIDENCE", "Evidence Owner"))
        self.repo.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER-EVIDENCE", status=IdentityStatus.ACTIVE,
        ))
        now = int(time.time())
        owner_app = FoundationApplication(
            self.repo,
            credential_verifier=StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "owner-evidence-subject", "tia-api",
                now - 30, now + 3600, now - 10,
            )),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
            evidence_content_store=self.store,
        )
        owner_app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "owner-evidence-subject",
            "OWNER", "EMP-OWNER-EVIDENCE",
        ))
        owner_context = owner_app.authenticate("owner-evidence-credential")
        self.assertEqual(
            record.evidence_id,
            owner_app.get_evidence_as(owner_context, record.evidence_id).evidence_id,
        )
        self.assertEqual("allowed", self.repo.audit_events[-1].outcome)


class AuditHistoryAccessAuditTests(unittest.TestCase):
    def setUp(self):
        TrustedApplicationIntegrationTests.setUp(self)

    def test_non_owner_audit_history_access_is_denied_and_audited(self):
        from group_foundation.errors import AccessDeniedError
        context = self.app.authenticate("credential")
        with self.assertRaises(AccessDeniedError):
            self.app.audit_history_as_owner(context)
        event = self.repo.audit_events[-1]
        self.assertEqual("audit_history.read", event.action)
        self.assertEqual("audit_history", event.resource_type)
        self.assertEqual("denied", event.outcome)
        self.assertEqual("EMP-1", event.actor_id)

    def test_owner_audit_history_access_is_allowed_and_audited(self):
        import time
        from group_foundation.application import FoundationApplication
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.trusted_identity import (
            ExternalIdentityBinding, VerifiedIdentityClaims,
        )

        self.repo.add_employee(Employee("EMP-OWNER", "Owner"))
        self.repo.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE
        ))
        now = int(time.time())

        class OwnerVerifier:
            def verify(self, credential):
                if credential != "owner-credential":
                    raise ValueError("invalid credential")
                return VerifiedIdentityClaims(
                    "https://issuer.example", "owner-subject", "tia-api",
                    now - 30, now + 3600, now - 10,
                )

        self.app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "owner-subject", "OWNER", "EMP-OWNER"
        ))
        owner_app = FoundationApplication(
            self.repo, credential_verifier=OwnerVerifier(),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
        )
        owner_context = owner_app.authenticate("owner-credential")
        history = owner_app.audit_history_as_owner(
            owner_context, resource_type="audit_history"
        )
        self.assertTrue(any(
            event.action == "audit_history.read" and event.outcome == "allowed"
            and event.actor_id == "EMP-OWNER"
            for event in history
        ))


class TrustedAuthenticationAtomicityTests(unittest.TestCase):
    def test_failed_success_audit_rolls_back_new_sqlite_session(self):
        import tempfile
        import time
        from pathlib import Path
        from group_foundation.application import FoundationApplication
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.sqlite_repository import SQLiteRegistryRepository

        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "authentication-atomicity.sqlite3"
            repository = SQLiteRegistryRepository(database)
            repository.add_employee(Employee("EMP-ATOMIC", "Atomic Employee"))
            repository.add_identity(PrincipalIdentity(
                "PRINCIPAL-ATOMIC", "EMP-ATOMIC", status=IdentityStatus.ACTIVE
            ))
            now = int(time.time())
            verifier = StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "atomic-subject", "tia-api",
                now - 30, now + 3600, now - 10,
            ))
            app = FoundationApplication(
                repository, credential_verifier=verifier,
                expected_issuer="https://issuer.example", expected_audience="tia-api",
            )
            app.identity_bindings.add(ExternalIdentityBinding(
                "https://issuer.example", "atomic-subject",
                "PRINCIPAL-ATOMIC", "EMP-ATOMIC",
            ))

            append_audit = repository.append_audit

            def fail_success_audit(event):
                if event.action == "identity.authentication.success":
                    raise RuntimeError("simulated audit persistence failure")
                append_audit(event)

            repository.append_audit = fail_success_audit
            with self.assertRaisesRegex(RuntimeError, "simulated audit persistence failure"):
                app.authenticate("valid-test-credential")
            self.assertEqual((), app.sessions.list_for_employee("EMP-ATOMIC"))

            repository.append_audit = append_audit
            repository.close()
            reopened = SQLiteRegistryRepository(database)
            try:
                reopened_app = FoundationApplication(reopened)
                self.assertEqual((), reopened_app.sessions.list_for_employee("EMP-ATOMIC"))
                self.assertFalse(any(
                    event.action == "identity.authentication.success"
                    for event in reopened.audit_events
                ))
            finally:
                reopened.close()


    def test_success_audit_append_then_error_rolls_back_new_sqlite_session(self):
        import tempfile
        import time
        from pathlib import Path
        from group_foundation.application import FoundationApplication
        from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
        from group_foundation.sqlite_repository import SQLiteRegistryRepository

        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "authentication-append-then-error.sqlite3"
            repository = SQLiteRegistryRepository(database)
            repository.add_employee(Employee("EMP-APPEND", "Append Employee"))
            repository.add_identity(PrincipalIdentity(
                "PRINCIPAL-APPEND", "EMP-APPEND", status=IdentityStatus.ACTIVE
            ))
            now = int(time.time())
            verifier = StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "append-subject", "tia-api",
                now - 30, now + 3600, now - 10,
            ))
            app = FoundationApplication(
                repository, credential_verifier=verifier,
                expected_issuer="https://issuer.example", expected_audience="tia-api",
            )
            app.identity_bindings.add(ExternalIdentityBinding(
                "https://issuer.example", "append-subject",
                "PRINCIPAL-APPEND", "EMP-APPEND",
            ))

            append_audit = repository.append_audit

            def append_then_raise(event):
                append_audit(event)
                if event.action == "identity.authentication.success":
                    raise RuntimeError("simulated success audit post-append failure")

            repository.append_audit = append_then_raise
            with self.assertRaisesRegex(
                RuntimeError, "success audit post-append failure",
            ):
                app.authenticate("valid-test-credential")
            self.assertEqual((), app.sessions.list_for_employee("EMP-APPEND"))
            self.assertFalse(any(
                event.action == "identity.authentication.success"
                for event in repository.audit_events
            ))

            repository.close()
            reopened = SQLiteRegistryRepository(database)
            try:
                reopened_app = FoundationApplication(reopened)
                self.assertEqual((), reopened_app.sessions.list_for_employee("EMP-APPEND"))
                self.assertFalse(any(
                    event.action == "identity.authentication.success"
                    for event in reopened.audit_events
                ))
            finally:
                reopened.close()


class EC05FacadeCharacterizationTests(unittest.TestCase):
    """Current-behavior characterization only; these tests do not approve policy."""

    def setUp(self):
        TrustedEvidenceAccessAuditTests.setUp(self)

    def test_uploader_metadata_read_is_currently_allowed_outside_active_business_scope(self):
        from group_foundation.models import Business

        self.repo.add_business(Business("B-2", "G-1", "C-1", "Other Business"))
        record = self.app.evidence.register(
            evidence_id="EV-CROSS-SCOPE-READ", resource_type="business",
            resource_id="B-2", filename="other.pdf",
            declared_media_type="application/pdf", content=b"other business evidence",
            uploaded_by="EMP-1",
        )
        result = self.app.get_evidence_as(self.context, record.evidence_id)
        self.assertEqual(record.evidence_id, result.evidence_id)
        event = self.repo.audit_events[-1]
        self.assertEqual("evidence.metadata_read", event.action)
        self.assertEqual("allowed", event.outcome)
        self.assertEqual("business:B-2", event.scope_key)

    def test_integrity_access_audit_failure_prevents_verifier_invocation(self):
        record = self.app.register_evidence_as(
            self.context, evidence_id="EV-VERIFY-AUDIT-FAIL",
            resource_type="business", resource_id="B-1",
            filename="quote.pdf", declared_media_type="application/pdf",
            content=b"private quote bytes",
        )
        original_append = self.repo.append_audit
        verifier_calls = []
        original_verify = self.app.evidence.verify_integrity

        def fail_access_audit(event):
            if event.action == "evidence.integrity_verify":
                raise RuntimeError("simulated integrity access-audit failure")
            original_append(event)

        def observe_verify(*args, **kwargs):
            verifier_calls.append((args, kwargs))
            return original_verify(*args, **kwargs)

        self.repo.append_audit = fail_access_audit
        self.app.evidence.verify_integrity = observe_verify
        with self.assertRaisesRegex(RuntimeError, "integrity access-audit failure"):
            self.app.verify_evidence_integrity_as(self.context, record.evidence_id)
        self.assertEqual([], verifier_calls)
        self.assertFalse(any(
            event.action == "evidence.integrity_check"
            and event.resource_id == record.evidence_id
            for event in self.repo.audit_events
        ))

    def test_verifier_failure_occurs_after_allowed_access_audit(self):
        record = self.app.register_evidence_as(
            self.context, evidence_id="EV-VERIFY-FAULT",
            resource_type="business", resource_id="B-1",
            filename="quote.pdf", declared_media_type="application/pdf",
            content=b"private quote bytes",
        )

        def fail_verification(*args, **kwargs):
            raise RuntimeError("simulated verifier failure")

        self.app.evidence.verify_integrity = fail_verification
        with self.assertRaisesRegex(RuntimeError, "verifier failure"):
            self.app.verify_evidence_integrity_as(self.context, record.evidence_id)
        events = [
            event for event in self.repo.audit_events
            if event.resource_id == record.evidence_id
            and event.action in {"evidence.integrity_verify", "evidence.integrity_check"}
        ]
        self.assertEqual(["evidence.integrity_verify"], [event.action for event in events])
        self.assertEqual("allowed", events[0].outcome)

    def test_audit_history_append_failure_replaces_non_owner_denial(self):
        def fail_history_audit(event):
            if event.action == "audit_history.read":
                raise RuntimeError("simulated history audit append failure")
            return original_append(event)

        original_append = self.repo.append_audit
        self.repo.append_audit = fail_history_audit
        with self.assertRaisesRegex(RuntimeError, "history audit append failure"):
            self.app.audit_history_as_owner(self.context)

    def test_metadata_read_audit_append_failure_prevents_metadata_return(self):
        record = self.app.register_evidence_as(
            self.context, evidence_id="EV-READ-AUDIT-FAIL",
            resource_type="business", resource_id="B-1",
            filename="quote.pdf", declared_media_type="application/pdf",
            content=b"private quote bytes",
        )
        original_append = self.repo.append_audit

        def fail_metadata_audit(event):
            if event.action == "evidence.metadata_read":
                raise RuntimeError("simulated metadata audit append failure")
            original_append(event)

        self.repo.append_audit = fail_metadata_audit
        with self.assertRaisesRegex(RuntimeError, "metadata audit append failure"):
            self.app.get_evidence_as(self.context, record.evidence_id)
