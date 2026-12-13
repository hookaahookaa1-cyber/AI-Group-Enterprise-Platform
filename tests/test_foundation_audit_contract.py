"""Contract-level tests for the Group-wide Foundation audit envelope."""
from dataclasses import replace
import unittest

from group_foundation.audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    ExactEventLookupResult,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)


def envelope(**changes):
    base = FoundationAuditEnvelopeV1(
        source_system="group.foundation",
        source_event_id="transition-0001",
        producer_event_name="permission.grant.created",
        actor_ref="principal:owner-1",
        actor_kind="WORKLOAD",
        scope_ref="business:B-1",
        resource_type="permission_grant",
        resource_id="grant-1",
        outcome="SUCCESS",
        occurred_at="2026-12-09T20:00:00Z",
        correlation_id="corr-1",
        provenance_refs=("decision:DEC-1", "task:T-1"),
    )
    return replace(base, **changes)


class FoundationAuditContractTests(unittest.TestCase):
    def test_identity_is_source_namespaced(self):
        first = envelope()
        second = envelope(source_system="tia")
        self.assertNotEqual(first.identity, second.identity)
        self.assertEqual(first.identity, ("group.foundation", "transition-0001"))

    def test_canonical_content_is_deterministic_and_full(self):
        first = envelope(provenance_refs=("task:T-1", "decision:DEC-1"))
        second = envelope(provenance_refs=("task:T-1", "decision:DEC-1"))
        self.assertEqual(first.canonical_immutable_content(), second.canonical_immutable_content())
        reordered = envelope(provenance_refs=("decision:DEC-1", "task:T-1"))
        self.assertNotEqual(
            first.canonical_immutable_content(), reordered.canonical_immutable_content(),
        )
        self.assertNotEqual(
            first.canonical_immutable_content(),
            replace(first, actor_ref="principal:other").canonical_immutable_content(),
        )
        self.assertNotEqual(
            first.canonical_immutable_content(),
            replace(first, scope_ref="business:B-2").canonical_immutable_content(),
        )
        self.assertNotEqual(
            first.canonical_immutable_content(),
            replace(first, outcome="DENIED").canonical_immutable_content(),
        )

    def test_required_references_must_be_nonempty(self):
        with self.assertRaisesRegex(ValueError, "actor_ref"):
            envelope(actor_ref=" ")

    def test_schema_version_is_explicit_and_rejects_boolean(self):
        with self.assertRaisesRegex(ValueError, "schema_version"):
            envelope(schema_version=2)
        with self.assertRaisesRegex(ValueError, "schema_version"):
            envelope(schema_version=True)

    def test_provenance_references_must_be_a_tuple(self):
        with self.assertRaisesRegex(ValueError, "must be a tuple"):
            envelope(provenance_refs=["decision:DEC-1"])

    def test_duplicate_provenance_references_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            envelope(provenance_refs=("decision:DEC-1", "decision:DEC-1"))

    def test_staged_receipt_requires_transaction_owner_reference(self):
        with self.assertRaisesRegex(ValueError, "owning transaction"):
            FoundationAuditAppendReceipt.for_envelope(
                envelope(), AppendDisposition.STAGED,
            )

    def test_unknown_append_receipt_may_retain_transaction_owner_reference(self):
        event = envelope()
        receipt = FoundationAuditAppendReceipt.for_envelope(
            event, AppendDisposition.UNKNOWN, transaction_ref="uow:uncertain",
        )
        self.assertEqual(receipt.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(receipt.transaction_ref, "uow:uncertain")
        still_unknown = receipt.resolve(AppendDisposition.UNKNOWN)
        self.assertEqual(still_unknown.transaction_ref, "uow:uncertain")
        resolved = receipt.resolve(AppendDisposition.REJECTED)
        self.assertEqual(resolved.disposition, AppendDisposition.REJECTED)
        self.assertIsNone(resolved.transaction_ref)

    def test_append_receipt_binds_exact_immutable_content(self):
        event = envelope()
        receipt = FoundationAuditAppendReceipt.for_envelope(
            event, AppendDisposition.COMMITTED,
        )
        self.assertEqual(receipt.identity, event.identity)
        self.assertEqual(receipt.immutable_content, event.canonical_immutable_content())

    def test_staged_receipt_can_only_be_resolved_by_transaction_owner(self):
        event = envelope()
        staged = FoundationAuditAppendReceipt.for_envelope(
            event, AppendDisposition.STAGED, transaction_ref="uow:42",
        )
        committed = staged.resolve(AppendDisposition.COMMITTED)
        self.assertEqual(committed.identity, staged.identity)
        self.assertEqual(committed.immutable_content, staged.immutable_content)
        self.assertIsNone(committed.transaction_ref)
        self.assertEqual(committed.disposition, AppendDisposition.COMMITTED)
        with self.assertRaisesRegex(ValueError, "transaction-bound unresolved"):
            committed.resolve(AppendDisposition.REJECTED)
        with self.assertRaisesRegex(ValueError, "cannot be resolved to STAGED"):
            staged.resolve(AppendDisposition.STAGED)

    def test_resolved_receipt_cannot_claim_staged_transaction(self):
        with self.assertRaisesRegex(ValueError, "must not retain"):
            FoundationAuditAppendReceipt(
                envelope().identity,
                AppendDisposition.COMMITTED,
                envelope().canonical_immutable_content(),
                "tx-1",
            )

    def test_exact_found_result_requires_envelope(self):
        with self.assertRaisesRegex(ValueError, "stored immutable envelope"):
            ExactEventLookupResult(
                envelope().identity, ExactEventDisposition.FOUND_MATCH,
            )

    def test_exact_absence_is_distinct_from_unknown(self):
        absent = ExactEventLookupResult(
            envelope().identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
        )
        unknown = ExactEventLookupResult(
            envelope().identity, ExactEventDisposition.UNKNOWN,
        )
        self.assertNotEqual(absent.disposition, unknown.disposition)

    def test_lookup_rejects_cross_identity_envelope(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            ExactEventLookupResult(
                envelope().identity,
                ExactEventDisposition.FOUND_MATCH,
                envelope(source_event_id="different"),
            )

    def test_found_conflict_preserves_full_stored_event_for_comparison(self):
        stored = envelope(actor_ref="principal:unexpected")
        result = ExactEventLookupResult(
            envelope().identity, ExactEventDisposition.FOUND_CONFLICT, stored,
        )
        self.assertEqual(result.stored_envelope, stored)
        self.assertNotEqual(
            result.stored_envelope.canonical_immutable_content(),
            envelope().canonical_immutable_content(),
        )


if __name__ == "__main__":
    unittest.main()
