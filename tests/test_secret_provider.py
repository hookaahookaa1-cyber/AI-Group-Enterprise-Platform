import unittest

from group_foundation.errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from group_foundation.secrets import (
    InMemorySecretAccessPolicy,
    InMemorySecretAuditStore,
    InMemorySecretStore,
    SecretAccessContext,
    SecretAccessService,
    SecretReference,
    SecretStorePort,
    SecretVersionState,
)


class CountingSecretStore(InMemorySecretStore):
    def __init__(self):
        super().__init__()
        self.read_count = 0

    def get_active(self, reference):
        self.read_count += 1
        return super().get_active(reference)


class UnavailableSecretAudit:
    def __init__(self, *, error="secret audit append unavailable"):
        self.error = error
        self.attempts = []

    def record(self, event):
        self.attempts.append(event)
        raise RuntimeError(self.error)


class SecretProviderBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.store = CountingSecretStore()
        self.policy = InMemorySecretAccessPolicy()
        self.audit = InMemorySecretAuditStore()
        self.service = SecretAccessService(self.store, self.policy, self.audit)
        self.reference = SecretReference("crm/api-token", "business:B-1")
        self.context = SecretAccessContext("agent:outreach", "business:B-1")

    def test_reference_adapter_satisfies_secret_store_port(self):
        self.assertIsInstance(self.store, SecretStorePort)

    def test_no_default_permission_and_denial_is_audited_without_secret_material(self):
        with self.assertRaises(AccessDeniedError):
            self.service.retrieve_jit(self.context, self.reference)
        self.assertEqual(1, len(self.audit.events))
        event = self.audit.events[0]
        self.assertEqual(("secret.read", "denied"), (event.action, event.outcome))
        self.assertNotIn("token-value", repr(event))

    def test_denial_audit_append_failure_preserves_access_denied_and_emits_safe_diagnostic(self):
        unavailable_audit = UnavailableSecretAudit(error="sensitive repository detail must not be logged")
        service = SecretAccessService(self.store, self.policy, unavailable_audit)

        with self.assertLogs("group_foundation.secrets", level="ERROR") as captured:
            with self.assertRaises(AccessDeniedError):
                service.retrieve_jit(self.context, self.reference)

        self.assertEqual(1, len(unavailable_audit.attempts))
        self.assertEqual("denied", unavailable_audit.attempts[0].outcome)
        self.assertEqual(0, self.store.read_count)
        self.assertEqual(1, len(captured.records))
        self.assertEqual(captured.records[0].failure_code, "secret_denial_audit_append_failed")
        self.assertEqual(captured.records[0].failure_type, "RuntimeError")
        self.assertNotIn(self.reference.secret_id, captured.output[0])
        self.assertNotIn(self.reference.scope_key, captured.output[0])
        self.assertNotIn("sensitive repository detail", captured.output[0])

    def test_logging_failure_does_not_replace_secret_access_denial(self):
        from unittest.mock import patch

        unavailable_audit = UnavailableSecretAudit()
        service = SecretAccessService(self.store, self.policy, unavailable_audit)

        with patch(
            "group_foundation.secrets._logger.error",
            side_effect=RuntimeError("logging handler unavailable"),
        ):
            with self.assertRaises(AccessDeniedError):
                service.retrieve_jit(self.context, self.reference)

        self.assertEqual(1, len(unavailable_audit.attempts))
        self.assertEqual("denied", unavailable_audit.attempts[0].outcome)
        self.assertEqual(0, self.store.read_count)

    def test_allowed_retrieval_audit_append_failure_hides_material_after_store_read(self):
        self.policy.grant(self.context.principal_id, self.reference, "secret.write", "secret.activate", "secret.read")
        staged = self.store.put_version(self.reference, b"append-failure-secret-sentinel")
        self.store.activate_version(self.reference, staged.version_id)
        unavailable_audit = UnavailableSecretAudit()
        service = SecretAccessService(self.store, self.policy, unavailable_audit)
        with self.assertRaisesRegex(RuntimeError, "secret audit append unavailable") as raised:
            service.retrieve_jit(self.context, self.reference)
        self.assertEqual(1, self.store.read_count)
        self.assertEqual(1, len(unavailable_audit.attempts))
        self.assertEqual("allowed", unavailable_audit.attempts[0].outcome)
        self.assertNotIn("append-failure-secret-sentinel", str(raised.exception))
        self.assertNotIn("append-failure-secret-sentinel", repr(unavailable_audit.attempts))

    def test_put_version_persists_provider_mutation_when_audit_append_fails(self):
        self.policy.grant(self.context.principal_id, self.reference, "secret.write")
        unavailable_audit = UnavailableSecretAudit()
        service = SecretAccessService(self.store, self.policy, unavailable_audit)

        with self.assertRaisesRegex(RuntimeError, "secret audit append unavailable"):
            service.put_version(self.context, self.reference, b"stage-sentinel")

        versions = self.store.list_versions(self.reference)
        self.assertEqual(1, len(versions))
        self.assertEqual(SecretVersionState.STAGED, versions[0].state)
        self.assertEqual("staged", unavailable_audit.attempts[0].outcome)

    def test_activate_version_persists_provider_mutation_when_audit_append_fails(self):
        staged = self.store.put_version(self.reference, b"activate-sentinel")
        self.policy.grant(self.context.principal_id, self.reference, "secret.activate")
        unavailable_audit = UnavailableSecretAudit()
        service = SecretAccessService(self.store, self.policy, unavailable_audit)

        with self.assertRaisesRegex(RuntimeError, "secret audit append unavailable"):
            service.activate_version(self.context, self.reference, staged.version_id)

        versions = {item.version_id: item for item in self.store.list_versions(self.reference)}
        self.assertEqual(SecretVersionState.ACTIVE, versions[staged.version_id].state)
        self.assertEqual("active", unavailable_audit.attempts[0].outcome)

    def test_retire_version_persists_provider_mutation_when_audit_append_fails(self):
        staged = self.store.put_version(self.reference, b"retire-sentinel")
        self.policy.grant(self.context.principal_id, self.reference, "secret.retire")
        unavailable_audit = UnavailableSecretAudit()
        service = SecretAccessService(self.store, self.policy, unavailable_audit)

        with self.assertRaisesRegex(RuntimeError, "secret audit append unavailable"):
            service.retire_version(self.context, self.reference, staged.version_id)

        versions = {item.version_id: item for item in self.store.list_versions(self.reference)}
        self.assertEqual(SecretVersionState.RETIRED, versions[staged.version_id].state)
        self.assertEqual("retired", unavailable_audit.attempts[0].outcome)

    def test_secret_is_staged_then_activated_and_retrieved_just_in_time(self):
        self.policy.grant(
            self.context.principal_id, self.reference,
            "secret.write", "secret.activate", "secret.read",
        )
        staged = self.service.put_version(self.context, self.reference, b"token-value-1")
        self.assertEqual(SecretVersionState.STAGED, staged.state)
        with self.assertRaises(RecordNotFoundError):
            self.service.retrieve_jit(self.context, self.reference)

        active = self.service.activate_version(self.context, self.reference, staged.version_id)
        self.assertEqual(SecretVersionState.ACTIVE, active.state)
        first = self.service.retrieve_jit(self.context, self.reference)
        second = self.service.retrieve_jit(self.context, self.reference)
        self.assertEqual(b"token-value-1", first.value)
        self.assertEqual(first.value, second.value)
        self.assertEqual(3, self.store.read_count)
        self.assertIn("value=<redacted>", repr(first))
        self.assertNotIn("token-value-1", repr(first))
        self.assertNotIn("token-value-1", repr(self.audit.events))
        self.assertEqual(
            ["staged", "not_found", "active", "allowed", "allowed"],
            [event.outcome for event in self.audit.events],
        )

    def test_rotation_activates_new_version_before_old_version_is_retired(self):
        self.policy.grant(
            self.context.principal_id, self.reference,
            "secret.write", "secret.activate", "secret.read", "secret.retire",
        )
        v1 = self.service.put_version(self.context, self.reference, b"first-secret")
        self.service.activate_version(self.context, self.reference, v1.version_id)
        v2 = self.service.put_version(self.context, self.reference, b"second-secret")
        with self.assertRaises(InvalidRecordError):
            self.service.retire_version(self.context, self.reference, v1.version_id)
        self.service.activate_version(self.context, self.reference, v2.version_id)
        states = {item.version_id: item.state for item in self.store.list_versions(self.reference)}
        self.assertEqual(SecretVersionState.INACTIVE, states[v1.version_id])
        retired = self.service.retire_version(self.context, self.reference, v1.version_id)
        self.assertEqual(SecretVersionState.RETIRED, retired.state)
        self.assertEqual(b"second-secret", self.service.retrieve_jit(self.context, self.reference).value)
        with self.assertRaises(InvalidRecordError):
            self.service.activate_version(self.context, self.reference, v1.version_id)

    def test_secret_reference_is_resource_scoped_even_with_known_secret_id(self):
        self.policy.grant(
            self.context.principal_id, self.reference,
            "secret.write", "secret.activate", "secret.read",
        )
        staged = self.service.put_version(self.context, self.reference, b"tenant-one-secret")
        self.service.activate_version(self.context, self.reference, staged.version_id)
        other_scope = SecretReference(self.reference.secret_id, "business:B-2")
        other_context = SecretAccessContext(self.context.principal_id, "business:B-2")
        with self.assertRaises(AccessDeniedError):
            self.service.retrieve_jit(other_context, other_scope)

    def test_secret_values_are_never_part_of_audit_records(self):
        self.policy.grant(
            self.context.principal_id, self.reference,
            "secret.write", "secret.activate", "secret.read",
        )
        staged = self.service.put_version(self.context, self.reference, b"do-not-log-this")
        self.service.activate_version(self.context, self.reference, staged.version_id)
        self.service.retrieve_jit(self.context, self.reference)
        for event in self.audit.events:
            self.assertFalse(hasattr(event, "value"))
            self.assertNotIn("do-not-log-this", repr(event))

    def test_version_listing_requires_explicit_read_permission(self):
        self.policy.grant(self.context.principal_id, self.reference, "secret.write")
        with self.assertRaises(AccessDeniedError):
            self.service.list_versions(self.context, self.reference)
        self.assertEqual("denied", self.audit.events[-1].outcome)


if __name__ == "__main__":
    unittest.main()
