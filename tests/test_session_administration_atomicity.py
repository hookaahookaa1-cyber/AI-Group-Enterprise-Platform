import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from group_foundation.application import FoundationApplication
from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import AuthenticationError, ExternalIdentityBinding, VerifiedIdentityClaims


class SessionAdministrationAtomicityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "session-administration.sqlite3"
        self.repository = SQLiteRegistryRepository(self.db_path)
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

        self.verifier = Verifier()
        self.owner_app = FoundationApplication(
            self.repository, credential_verifier=self.verifier,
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
            self.repository, credential_verifier=self.verifier,
            expected_issuer="https://identity.example",
            expected_audience="foundation-api",
        )
        self.employee_contexts = (
            self.employee_app.authenticate("employee-credential"),
            self.employee_app.authenticate("employee-credential"),
        )

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_authentication_failure_audit_commits_before_rejection_returns(self):
        with self.assertRaises(AuthenticationError):
            self.owner_app.authenticate("invalid-credential")

        self.assertFalse(self.repository.connection.in_transaction)
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertTrue(any(
                event.action == "identity.authentication.failure"
                for event in reopened.list_audit_events(
                    resource_type="authentication_attempt",
                    resource_id="credential_attempt",
                )
            ))
        finally:
            reopened.close()

    def test_audit_history_read_event_commits_before_facade_returns(self):
        self.owner_app.audit_history_as_owner(self.owner_context)

        self.assertFalse(self.repository.connection.in_transaction)
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertTrue(any(
                event.action == "audit_history.read"
                for event in reopened.list_audit_events(
                    resource_type="audit_history",
                )
            ))
        finally:
            reopened.close()

    def test_session_inventory_audit_commits_before_return_and_survives_reopen(self):
        self.owner_app.list_employee_sessions_as_owner(
            self.owner_context, employee_id="EMP-1",
        )

        self.assertFalse(self.repository.connection.in_transaction)
        self.assertTrue(any(
            event.action == "identity_session.inventory"
            and event.resource_id == "EMP-1"
            for event in self.repository.list_audit_events(
                resource_type="employee", resource_id="EMP-1",
            )
        ))

        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertTrue(any(
                event.action == "identity_session.inventory"
                and event.resource_id == "EMP-1"
                for event in reopened.list_audit_events(
                    resource_type="employee", resource_id="EMP-1",
                )
            ))
        finally:
            reopened.close()

    def test_session_inventory_audit_failure_rolls_back_and_leaves_connection_idle(self):
        append_audit = self.repository.append_audit

        def fail_after_append(event):
            if event.action == "identity_session.inventory":
                append_audit(event)
                raise RuntimeError("simulated inventory audit acknowledgement failure")
            return append_audit(event)

        with patch.object(self.repository, "append_audit", side_effect=fail_after_append):
            with self.assertRaisesRegex(RuntimeError, "inventory audit acknowledgement failure"):
                self.owner_app.list_employee_sessions_as_owner(
                    self.owner_context, employee_id="EMP-1",
                )

        self.assertFalse(self.repository.connection.in_transaction)
        self.assertFalse(any(
            event.action == "identity_session.inventory"
            and event.resource_id == "EMP-1"
            for event in self.repository.list_audit_events(
                resource_type="employee", resource_id="EMP-1",
            )
        ))

    def test_bulk_revoke_failure_rolls_back_all_sessions_and_audit(self):
        original_revoke = self.owner_app.sessions.revoke
        calls = 0

        def fail_second_revoke(session_id, *, reason):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError("simulated second session failure")
            return original_revoke(session_id, reason=reason)

        with patch.object(self.owner_app.sessions, "revoke", side_effect=fail_second_revoke):
            with self.assertRaisesRegex(RuntimeError, "simulated second session failure"):
                self.owner_app.revoke_employee_sessions_as_owner(
                    self.owner_context, employee_id="EMP-1", reason="containment",
                )

        self.assertTrue(all(
            self.owner_app.sessions.get(context.session_id).active
            for context in self.employee_contexts
        ))
        self.assertFalse(any(
            event.action == "identity_session.revoke_employee"
            and event.scope_key == "employee:EMP-1"
            for event in self.repository.audit_events
        ))

    def test_admin_revoke_audit_failure_rolls_back_session(self):
        context = self.employee_contexts[0]
        append_audit = self.repository.append_audit

        def fail_admin_event(event):
            if event.action == "identity_session.revoke_admin":
                raise RuntimeError("simulated admin audit failure")
            return append_audit(event)

        with patch.object(self.repository, "append_audit", side_effect=fail_admin_event):
            with self.assertRaisesRegex(RuntimeError, "simulated admin audit failure"):
                self.owner_app.revoke_session_as_owner(
                    self.owner_context, session_id=context.session_id,
                    reason="containment",
                )

        self.assertTrue(self.owner_app.sessions.get(context.session_id).active)

    def test_admin_revoke_baseexception_rolls_back_session_and_audit(self):
        class SimulatedCancellation(BaseException):
            pass

        context = self.employee_contexts[0]
        append_audit = self.repository.append_audit

        def cancel_admin_event(event):
            if event.action == "identity_session.revoke_admin":
                raise SimulatedCancellation("simulated cancellation during audit append")
            return append_audit(event)

        with patch.object(self.repository, "append_audit", side_effect=cancel_admin_event):
            with self.assertRaisesRegex(SimulatedCancellation, "simulated cancellation"):
                self.owner_app.revoke_session_as_owner(
                    self.owner_context, session_id=context.session_id,
                    reason="containment",
                )

        self.assertFalse(self.repository.connection.in_transaction)
        self.assertTrue(self.owner_app.sessions.get(context.session_id).active)
        self.assertFalse(any(
            event.action == "identity_session.revoke_admin"
            and event.resource_id == context.session_id
            for event in self.repository.audit_events
        ))

    def test_self_logout_audit_failure_rolls_back_session(self):
        session_id = self.owner_context.session_id
        append_audit = self.repository.append_audit

        def fail_self_event(event):
            if event.action == "identity_session.revoke_self":
                raise RuntimeError("simulated self-logout audit failure")
            return append_audit(event)

        with patch.object(self.repository, "append_audit", side_effect=fail_self_event):
            with self.assertRaisesRegex(RuntimeError, "simulated self-logout audit failure"):
                self.owner_app.revoke_current_session_as(self.owner_context)

        self.assertTrue(self.owner_app.sessions.get(session_id).active)



    def test_audit_history_filters_and_returns_matching_events_in_chronological_order(self):
        from group_foundation.repository import AuditEvent

        events = (
            AuditEvent(
                event_id="history:later", actor_id="EMP-1", action="case.updated",
                resource_type="case", resource_id="CASE-1", scope_key="business:B-1",
                outcome="allowed", occurred_at="2026-01-03T00:00:00+00:00",
                correlation_id="corr-history",
            ),
            AuditEvent(
                event_id="history:other-resource", actor_id="EMP-1", action="case.updated",
                resource_type="case", resource_id="CASE-2", scope_key="business:B-1",
                outcome="allowed", occurred_at="2026-01-01T00:00:00+00:00",
                correlation_id="corr-history",
            ),
            AuditEvent(
                event_id="history:earlier", actor_id="EMP-1", action="case.created",
                resource_type="case", resource_id="CASE-1", scope_key="business:B-1",
                outcome="allowed", occurred_at="2026-01-02T00:00:00+00:00",
                correlation_id="corr-history",
            ),
            AuditEvent(
                event_id="history:other-correlation", actor_id="EMP-1", action="case.created",
                resource_type="case", resource_id="CASE-1", scope_key="business:B-1",
                outcome="allowed", occurred_at="2026-01-04T00:00:00+00:00",
                correlation_id="corr-other",
            ),
        )
        for event in events:
            self.repository.append_audit(event)

        history = self.owner_app.audit_history_as_owner(
            self.owner_context, correlation_id="corr-history",
            resource_type="case", resource_id="CASE-1",
        )

        self.assertEqual(
            ["history:earlier", "history:later"],
            [event.event_id for event in history],
        )
        self.assertTrue(all(
            event.correlation_id == "corr-history"
            and event.resource_type == "case"
            and event.resource_id == "CASE-1"
            for event in history
        ))

    def test_owner_audit_history_append_failure_prevents_history_return(self):
        append_audit = self.repository.append_audit

        def fail_history_read(event):
            if event.action == "audit_history.read":
                raise RuntimeError("simulated audit history append failure")
            return append_audit(event)

        with patch.object(self.repository, "append_audit", side_effect=fail_history_read):
            with self.assertRaisesRegex(RuntimeError, "audit history append failure"):
                self.owner_app.audit_history_as_owner(self.owner_context)

    def test_audit_history_result_has_no_snapshot_or_completeness_receipt(self):
        history = self.owner_app.audit_history_as_owner(self.owner_context)

        self.assertIsInstance(history, tuple)
        self.assertFalse(hasattr(history, "snapshot_id"))
        self.assertFalse(hasattr(history, "high_water_mark"))
        self.assertFalse(hasattr(history, "expected_count"))
        self.assertFalse(hasattr(history, "next_cursor"))
        self.assertFalse(hasattr(history, "complete"))


if __name__ == "__main__":
    unittest.main()
