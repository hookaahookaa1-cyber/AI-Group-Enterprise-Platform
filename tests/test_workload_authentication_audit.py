import tempfile
import time
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PrincipalIdentity, Scope,
)
from group_foundation.repository import AuditEvent
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import (
    ExternalIdentityBinding, VerifiedIdentityClaims,
)


ISSUER = "https://workload-issuer.example"
AUDIENCE = "tia-internal-api"
EMPLOYEE = "EMP-WORKLOAD-AUDIT"
PRINCIPAL = "PRINCIPAL-WORKLOAD-AUDIT"
ROLE = "ROLE-WORKLOAD-AUDIT"
SCOPE = Scope("G-WORKLOAD", "C-WORKLOAD", "B-WORKLOAD")


class StubWorkloadVerifier:
    def __init__(self, *, credential_id="workload-jti-1", error=None):
        now = int(time.time())
        self.claims = VerifiedIdentityClaims(
            issuer=ISSUER,
            subject="workload-subject",
            audience=AUDIENCE,
            issued_at=now - 30,
            expires_at=now + 300,
            not_before=now - 10,
            credential_id=credential_id,
        )
        self.error = error

    def verify(self, credential):
        if self.error is not None:
            raise self.error
        return self.claims


class WorkloadAuthenticationFoundationAuditTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.database = Path(self.tempdir.name) / "workload-auth-audit.sqlite3"
        self.repository = SQLiteRegistryRepository(self.database)
        self._seed_scope()
        self._seed_identity()
        self.app = self._app(StubWorkloadVerifier())
        self.app.identity_bindings.add(ExternalIdentityBinding(
            ISSUER, "workload-subject", PRINCIPAL, EMPLOYEE,
        ))

    def tearDown(self):
        self.repository.close()
        self.tempdir.cleanup()

    def _seed_scope(self):
        self.repository.add_group(Group("G-WORKLOAD", "Workload Group"))
        self.repository.add_company(Company(
            "C-WORKLOAD", "G-WORKLOAD", "Workload Company",
        ))
        self.repository.add_business(Business(
            "B-WORKLOAD", "G-WORKLOAD", "C-WORKLOAD", "Workload Business",
        ))
        self.repository.add_role(JobRole(ROLE, "Workload Operator", None))

    def _seed_identity(self, *, workforce_type="virtual", identity_status=IdentityStatus.ACTIVE,
                       principal_type="virtual_agent", assignment=True):
        self.repository.add_employee(Employee(
            EMPLOYEE, "Workload Agent", workforce_type=workforce_type,
        ))
        self.repository.add_identity(PrincipalIdentity(
            PRINCIPAL, EMPLOYEE, principal_type=principal_type, status=identity_status,
        ))
        if assignment:
            self.repository.add_assignment(self._assignment())

    def _assignment(self):
        return Assignment(
            "ASG-WORKLOAD-AUDIT", EMPLOYEE, ROLE, SCOPE,
            AssignmentStatus.ASSIGNED,
        )

    def _app(self, verifier):
        return FoundationApplication(
            self.repository,
            workload_credential_verifier=verifier,
            workload_expected_issuer=ISSUER,
            workload_expected_audience=AUDIENCE,
        )

    def _events(self, action):
        return tuple(
            event for event in self.repository.audit_events
            if event.action == action
        )

    def _assert_event_tuple(self, event, *, actor, action, resource_type,
                            resource_id, scope_key, outcome):
        self.assertEqual(
            (actor, action, resource_type, resource_id, scope_key, outcome),
            (event.actor_id, event.action, event.resource_type, event.resource_id,
             event.scope_key, event.outcome),
        )
        self.assertTrue(event.event_id.startswith("audit:workload-authentication:"))

    def test_fnd039_workload_credential_failure_persists_exact_foundation_tuple(self):
        failing = self._app(StubWorkloadVerifier(error=ValueError("invalid signature")))
        with self.assertRaises(AccessDeniedError):
            failing.authenticate_virtual_agent(
                "credential-must-not-be-recorded", role_id=ROLE, scope=SCOPE,
            )
        events = self._events("identity.workload.authentication.failure")
        self.assertEqual(1, len(events))
        self._assert_event_tuple(
            events[0], actor="SYSTEM",
            action="identity.workload.authentication.failure",
            resource_type="workload_credential", resource_id="credential_attempt",
            scope_key="identity:workload", outcome="denied",
        )
        self.assertNotIn("credential-must-not-be-recorded", repr(events))
        self.assertNotIn("invalid signature", repr(events))

    def test_fnd040_inactive_or_nonvirtual_principal_persists_exact_foundation_tuple(self):
        self.repository.employees[EMPLOYEE] = Employee(
            EMPLOYEE, "Not a Virtual Agent", workforce_type="human",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.authenticate_virtual_agent(
                "valid-workload-credential", role_id=ROLE, scope=SCOPE,
            )
        events = self._events("identity.workload.authentication.denied")
        self.assertEqual(1, len(events))
        self._assert_event_tuple(
            events[0], actor="SYSTEM",
            action="identity.workload.authentication.denied",
            resource_type="workload_identity", resource_id=PRINCIPAL,
            scope_key=f"employee:{EMPLOYEE}", outcome="denied",
        )

    def test_fnd041_missing_exact_active_assignment_persists_exact_foundation_tuple(self):
        self.repository.assignments.clear()
        with self.assertRaises(AccessDeniedError):
            self.app.authenticate_virtual_agent(
                "valid-workload-credential", role_id=ROLE, scope=SCOPE,
            )
        events = self._events("identity.workload.assignment.denied")
        self.assertEqual(1, len(events))
        self._assert_event_tuple(
            events[0], actor=EMPLOYEE,
            action="identity.workload.assignment.denied",
            resource_type="workload_identity", resource_id=PRINCIPAL,
            scope_key=f"business:{SCOPE.business_id}", outcome="denied",
        )

    def test_fnd042_success_persists_exact_foundation_tuple_and_bounded_session(self):
        context = self.app.authenticate_virtual_agent(
            "valid-workload-credential", role_id=ROLE, scope=SCOPE,
        )
        events = self._events("identity.workload.authentication.success")
        self.assertEqual(1, len(events))
        self._assert_event_tuple(
            events[0], actor=EMPLOYEE,
            action="identity.workload.authentication.success",
            resource_type="workload_identity", resource_id=PRINCIPAL,
            scope_key=f"employee:{EMPLOYEE}", outcome="authenticated",
        )
        session = self.app.sessions.get(context.session_id)
        self.assertIsNotNone(session)
        self.assertTrue(session.active)
        self.assertEqual(EMPLOYEE, session.employee_id)
        self.assertEqual(PRINCIPAL, session.principal_id)

    def test_fnd039_to_fnd041_append_rejection_and_append_then_error_are_characterized(self):
        cases = (
            ("FND-039", "identity.workload.authentication.failure",
             lambda credential_id: StubWorkloadVerifier(
                 credential_id=credential_id, error=ValueError("invalid signature"),
             )),
            ("FND-040", "identity.workload.authentication.denied",
             lambda credential_id: StubWorkloadVerifier(credential_id=credential_id)),
            ("FND-041", "identity.workload.assignment.denied",
             lambda credential_id: StubWorkloadVerifier(credential_id=credential_id)),
        )
        for failure_mode in ("reject", "append_then_error"):
            for case_id, action, verifier_factory in cases:
                with self.subTest(failure_mode=failure_mode, case_id=case_id):
                    self.repository.employees[EMPLOYEE] = Employee(
                        EMPLOYEE, "Workload Agent", workforce_type="virtual",
                    )
                    self.repository.assignments.clear()
                    if case_id == "FND-040":
                        self.repository.employees[EMPLOYEE] = Employee(
                            EMPLOYEE, "Not Virtual", workforce_type="human",
                        )
                    elif case_id != "FND-041":
                        self.repository.add_assignment(self._assignment())
                    else:
                        self.repository.add_assignment(self._assignment())
                        self.repository.assignments.clear()

                    self.app = self._app(verifier_factory(f"{case_id}-{failure_mode}"))
                    original_append = self.repository.append_audit

                    def injected_append(event):
                        if event.action == action:
                            if failure_mode == "append_then_error":
                                original_append(event)
                            raise RuntimeError(f"injected {failure_mode} {case_id}")
                        return original_append(event)

                    self.repository.append_audit = injected_append
                    try:
                        with self.assertRaisesRegex(RuntimeError, f"injected {failure_mode}"):
                            self.app.authenticate_virtual_agent(
                                "valid-workload-credential", role_id=ROLE, scope=SCOPE,
                            )
                    finally:
                        self.repository.append_audit = original_append

                    self.assertEqual((), self._events(action))
                    self.assertFalse(any(
                        event.action == action for event in self.repository.audit_events
                    ))

    def test_fnd042_success_append_rejection_rolls_back_session_and_event_after_reopen(self):
        original_append = self.repository.append_audit

        def reject_success(event):
            if event.action == "identity.workload.authentication.success":
                raise RuntimeError("injected FND-042 append rejection")
            return original_append(event)

        self.repository.append_audit = reject_success
        try:
            with self.assertRaisesRegex(RuntimeError, "FND-042 append rejection"):
                self.app.authenticate_virtual_agent(
                    "valid-workload-credential", role_id=ROLE, scope=SCOPE,
                )
        finally:
            self.repository.append_audit = original_append

        self.assertEqual((), self.app.sessions.list_for_employee(EMPLOYEE))
        self.assertEqual((), self._events("identity.workload.authentication.success"))
        reopened = SQLiteRegistryRepository(self.database)
        try:
            reopened_app = FoundationApplication(reopened)
            self.assertEqual((), reopened_app.sessions.list_for_employee(EMPLOYEE))
            self.assertFalse(any(
                event.action == "identity.workload.authentication.success"
                for event in reopened.audit_events
            ))
        finally:
            reopened.close()

    def test_fnd042_success_append_then_error_rolls_back_session_and_event_after_reopen(self):
        original_append = self.repository.append_audit

        def append_then_error(event):
            original_append(event)
            if event.action == "identity.workload.authentication.success":
                raise RuntimeError("injected FND-042 append-then-error")

        self.repository.append_audit = append_then_error
        try:
            with self.assertRaisesRegex(RuntimeError, "FND-042 append-then-error"):
                self.app.authenticate_virtual_agent(
                    "valid-workload-credential", role_id=ROLE, scope=SCOPE,
                )
        finally:
            self.repository.append_audit = original_append

        self.assertEqual((), self.app.sessions.list_for_employee(EMPLOYEE))
        self.assertEqual((), self._events("identity.workload.authentication.success"))
        reopened = SQLiteRegistryRepository(self.database)
        try:
            reopened_app = FoundationApplication(reopened)
            self.assertEqual((), reopened_app.sessions.list_for_employee(EMPLOYEE))
            self.assertFalse(any(
                event.action == "identity.workload.authentication.success"
                for event in reopened.audit_events
            ))
        finally:
            reopened.close()


if __name__ == "__main__":
    unittest.main()
