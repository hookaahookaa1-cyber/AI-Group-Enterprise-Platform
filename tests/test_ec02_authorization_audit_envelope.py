"""Source-specific immutable event contract for EC-02 authorization audits."""

from dataclasses import replace
import unittest

from group_foundation.access_control import AccessController
from group_foundation.repository import (
    AuditAppendReceipt, AuditAppendStatus, AuditEvent, InMemoryRegistryRepository,
    audit_event_content_sha256,
)
from group_foundation.scoped_access import _is_valid_authorization_audit_event


class AuthorizationAuditEnvelopeTests(unittest.TestCase):
    def make_denied_event(self, **overrides):
        event = AuditEvent(
            event_id=f"scope-authz-denied:{'a' * 32}",
            actor_id="EMP-001",
            action="group.task.read",
            resource_type="business",
            resource_id="BUS-001",
            scope_key="business:BUS-001",
            outcome="denied",
            reason="Actor is not a registered employee",
        )
        return replace(event, **overrides) if overrides else event

    def test_exact_ec02_denial_envelope_is_valid(self):
        self.assertTrue(_is_valid_authorization_audit_event(self.make_denied_event()))

    def test_exact_ec02_allowed_envelope_requires_empty_reason(self):
        event = self.make_denied_event(
            event_id=f"authz-allowed:{'b' * 32}",
            outcome="allowed",
            reason="",
        )
        self.assertTrue(_is_valid_authorization_audit_event(event))
        self.assertFalse(_is_valid_authorization_audit_event(
            replace(event, reason="access allowed")
        ))

    def test_each_fixed_ec02_event_id_prefix_is_accepted(self):
        prefixes = (
            "authz-denied:business-not-found:",
            "authz-denied:permission-catalogue:",
            "authz-denied:unknown-employee:",
            "authz-denied:assignment:",
            "authz-denied:role-permission:",
            "authz-denied:",
            "identity-denied:",
            "owner-approval-denied:",
            "authz-allowed:",
            "scope-authz-denied:",
            "scope-authz-allowed:",
        )
        for prefix in prefixes:
            with self.subTest(prefix=prefix):
                event = self.make_denied_event(
                    event_id=f"{prefix}{'f' * 32}",
                    outcome="allowed" if prefix.endswith("allowed:") else "denied",
                    reason="" if prefix.endswith("allowed:") else "Actor is not a registered employee",
                )
                self.assertTrue(_is_valid_authorization_audit_event(event))

    def test_group_company_and_business_scope_keys_are_supported(self):
        for resource_type, resource_id in (
            ("group", "GRP-001"),
            ("company", "CO-001"),
            ("business", "BUS-001"),
        ):
            with self.subTest(resource_type=resource_type):
                event = self.make_denied_event(
                    resource_type=resource_type,
                    resource_id=resource_id,
                    scope_key=f"{resource_type}:{resource_id}",
                )
                self.assertTrue(_is_valid_authorization_audit_event(event))

    def test_identifier_and_scope_fields_accept_exact_utf8_byte_limits(self):
        resource_id = "R" * 128
        event = self.make_denied_event(
            actor_id="A" * 128,
            resource_id=resource_id,
            scope_key=f"business:{resource_id}",
            correlation_id="C" * 128,
        )
        self.assertEqual(len(event.scope_key.encode("utf-8")), 137)
        self.assertTrue(_is_valid_authorization_audit_event(event))

    def test_utf8_byte_limit_is_not_character_count(self):
        self.assertTrue(_is_valid_authorization_audit_event(
            self.make_denied_event(actor_id="é" * 64)
        ))
        self.assertFalse(_is_valid_authorization_audit_event(
            self.make_denied_event(actor_id="é" * 65)
        ))

    def test_invalid_actor_resource_scope_action_and_event_id_are_rejected(self):
        invalid_events = (
            self.make_denied_event(actor_id="A" * 129),
            self.make_denied_event(resource_id="R" * 129, scope_key=f"business:{'R' * 129}"),
            self.make_denied_event(scope_key="company:BUS-001"),
            self.make_denied_event(resource_type="unknown"),
            self.make_denied_event(resource_type=[]),
            self.make_denied_event(outcome=[]),
            self.make_denied_event(action="not a permission"),
            self.make_denied_event(event_id=f"scope-authz-denied:EMP-001:{'a' * 32}"),
        )
        for event in invalid_events:
            with self.subTest(event=event):
                self.assertFalse(_is_valid_authorization_audit_event(event))

    def test_invalid_reason_outcome_timestamp_and_correlation_are_rejected(self):
        invalid_events = (
            self.make_denied_event(reason="database exception: private data"),
            self.make_denied_event(outcome="pending"),
            self.make_denied_event(occurred_at="2026-12-13T15:00:00"),
            self.make_denied_event(occurred_at="2026-12-13T15:00:00+02:00"),
            self.make_denied_event(correlation_id="C" * 129),
            self.make_denied_event(actor_id=" EMP-001"),
            self.make_denied_event(actor_id="EMP-001\u0085"),
            self.make_denied_event(resource_id="BUS-001\n"),
        )
        for event in invalid_events:
            with self.subTest(event=event):
                self.assertFalse(_is_valid_authorization_audit_event(event))

    def test_invalid_event_is_rejected_before_repository_adapter(self):
        repository = InMemoryRegistryRepository()
        access = AccessController(repository, owner_id="OWNER")
        calls = []

        def append_once(event):
            calls.append(event)
            return AuditAppendReceipt(
                AuditAppendStatus.COMMITTED,
                event.event_id,
                audit_event_content_sha256(event),
                "COMMITTED_INSERTED",
            )

        repository.append_audit_once = append_once
        invalid = self.make_denied_event(actor_id="A" * 129)

        self.assertEqual(access._append_authorization_audit(invalid), (False, "InvalidEvent"))
        self.assertEqual(calls, [])

    def test_valid_event_uses_exact_typed_receipt(self):
        repository = InMemoryRegistryRepository()
        access = AccessController(repository, owner_id="OWNER")
        calls = []

        def append_once(event):
            calls.append(event)
            return AuditAppendReceipt(
                AuditAppendStatus.COMMITTED,
                event.event_id,
                audit_event_content_sha256(event),
                "COMMITTED_INSERTED",
            )

        repository.append_audit_once = append_once
        event = self.make_denied_event()

        self.assertEqual(access._append_authorization_audit(event), (True, ""))
        self.assertEqual(calls, [event])


if __name__ == "__main__":
    unittest.main()
