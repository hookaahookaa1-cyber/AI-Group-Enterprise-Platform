"""Executable probes for EC-12 audit-sink failure semantics.

These tests intentionally describe the required fail-closed contract and are
expected to fail against the current reference implementation. Keep this PR
draft until D02 is reconciled and the implementation satisfies the contract.
"""
import unittest

from group_foundation.errors import AccessDeniedError
from group_foundation.secrets import (
    InMemorySecretAccessPolicy,
    InMemorySecretStore,
    SecretAccessContext,
    SecretAccessService,
    SecretReference,
)


class UnavailableAuditSink:
    def record(self, event):
        raise RuntimeError("audit sink unavailable")


class CountingSecretStore(InMemorySecretStore):
    def __init__(self):
        super().__init__()
        self.put_calls = 0
        self.read_calls = 0

    def put_version(self, reference, value):
        self.put_calls += 1
        return super().put_version(reference, value)

    def get_active(self, reference):
        self.read_calls += 1
        return super().get_active(reference)


class SecretAuditFailureContractProbes(unittest.TestCase):
    def setUp(self):
        self.store = CountingSecretStore()
        self.policy = InMemorySecretAccessPolicy()
        self.audit = UnavailableAuditSink()
        self.service = SecretAccessService(self.store, self.policy, self.audit)
        self.reference = SecretReference("crm/api-token", "business:B-1")
        self.context = SecretAccessContext("agent:outreach", "business:B-1")

    def test_denial_remains_access_denied_when_denial_audit_append_fails(self):
        # No grant: authorization denial must remain the externally visible result
        # even when the audit sink is unavailable.
        with self.assertRaises(AccessDeniedError):
            self.service.retrieve_jit(self.context, self.reference)

        self.assertEqual(0, self.store.read_calls)

    def test_mutation_is_not_started_when_durable_intent_append_is_unavailable(self):
        self.policy.grant(
            self.context.principal_id, self.reference, "secret.write",
        )

        # D02 requires durable intent acknowledgement before provider mutation.
        # A failed/unavailable intent append must therefore prevent put_version.
        with self.assertRaises(RuntimeError):
            self.service.put_version(self.context, self.reference, b"must-not-be-written")

        self.assertEqual(0, self.store.put_calls)
        self.assertEqual((), self.store.list_versions(self.reference))


if __name__ == "__main__":
    unittest.main()
