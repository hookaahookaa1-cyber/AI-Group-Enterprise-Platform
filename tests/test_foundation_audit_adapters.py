"""Conformance tests for Group Foundation in-memory and SQLite audit adapters."""
import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from group_foundation.audit_adapters import (
    InMemoryFoundationAuditAppendAdapter,
    SQLiteFoundationAuditAppendAdapter,
)
from ai_group_platform.unit_of_work import SQLiteRepositoryUnitOfWorkFactory, UnitOfWorkOutcome
from group_foundation.models import Group
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.audit_contract import (
    AppendDisposition,
    FoundationAuditAppendReceipt,
    ExactEventDisposition,
    ExactEventLookupResult,
    FoundationAuditEnvelopeV1,
)


def envelope(**changes):
    values = dict(
        source_system="tia",
        source_event_id="invocation-1:started",
        producer_event_name="tia.tool.invoke.started",
        actor_ref="principal:worker-1",
        actor_kind="WORKLOAD",
        scope_ref="business:B-1",
        resource_type="tool_invocation",
        resource_id="invocation-1",
        outcome="STARTED",
        occurred_at="2026-12-09T20:00:00Z",
        correlation_id="corr-1",
        provenance_refs=("task:T-1",),
    )
    values.update(changes)
    return FoundationAuditEnvelopeV1(**values)


class InMemoryFoundationAuditAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = InMemoryFoundationAuditAppendAdapter()
        self.event = envelope()

    def test_append_and_exact_readback_match(self):
        receipt = self.adapter.append(self.event)
        self.assertEqual(receipt.disposition, AppendDisposition.COMMITTED)
        lookup = self.adapter.read_exact(self.event)
        self.assertEqual(lookup.disposition, ExactEventDisposition.FOUND_MATCH)
        self.assertEqual(lookup.stored_envelope, self.event)

    def test_same_identity_same_content_is_idempotent(self):
        first = self.adapter.append(self.event)
        second = self.adapter.append(self.event)
        self.assertEqual(first.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(second.disposition, AppendDisposition.COMMITTED)

    def test_same_identity_different_content_reports_conflict_without_overwrite(self):
        self.adapter.append(self.event)
        conflicting = replace(self.event, actor_ref="principal:other")
        receipt = self.adapter.append(conflicting)
        self.assertEqual(receipt.disposition, AppendDisposition.CONFLICT)
        lookup = self.adapter.read_exact(conflicting)
        self.assertEqual(lookup.disposition, ExactEventDisposition.FOUND_CONFLICT)
        self.assertEqual(lookup.stored_envelope, self.event)

    def test_exact_absence_is_complete_for_in_memory_store(self):
        self.assertEqual(
            self.adapter.read_exact(self.event).disposition,
            ExactEventDisposition.NOT_FOUND_COMPLETE,
        )

    def test_same_event_id_in_different_source_namespaces_is_independent(self):
        first = self.adapter.append(self.event)
        second_event = replace(self.event, source_system="group.foundation")
        second = self.adapter.append(second_event)
        self.assertEqual(first.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(second.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(
            self.adapter.read_exact(second_event).disposition,
            ExactEventDisposition.FOUND_MATCH,
        )

    def test_in_memory_adapter_rejects_caller_owned_transaction(self):
        with self.assertRaisesRegex(ValueError, "does not join"):
            self.adapter.append(self.event, transaction_ref="uow:1")


class SQLiteFoundationAuditAdapterTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)
        self.adapter = SQLiteFoundationAuditAppendAdapter(self.connection)
        self.event = envelope()

    def tearDown(self):
        self.connection.close()

    def test_standalone_append_commits_and_exact_readback_matches(self):
        receipt = self.adapter.append(self.event)
        self.assertEqual(receipt.disposition, AppendDisposition.COMMITTED)
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(
            self.adapter.read_exact(self.event).disposition,
            ExactEventDisposition.FOUND_MATCH,
        )

    def test_begin_failure_is_unknown_even_when_exact_event_is_already_durable(self):
        self.adapter.append(self.event)

        class BeginFailureAdapter(SQLiteFoundationAuditAppendAdapter):
            def _begin(self):
                raise sqlite3.OperationalError("database is locked")

        adapter = BeginFailureAdapter(self.connection)
        receipt = adapter.append(self.event)
        self.assertEqual(receipt.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(
            adapter.read_exact(self.event).disposition,
            ExactEventDisposition.FOUND_MATCH,
        )

    def test_begin_failure_without_exact_absence_proof_is_unknown(self):
        class BeginFailureAdapter(SQLiteFoundationAuditAppendAdapter):
            def _begin(self):
                raise sqlite3.OperationalError("database is locked")

        adapter = BeginFailureAdapter(self.connection)
        receipt = adapter.append(self.event)
        self.assertEqual(receipt.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(
            adapter.read_exact(self.event).disposition,
            ExactEventDisposition.NOT_FOUND_COMPLETE,
        )

    def test_same_identity_same_content_is_idempotent(self):
        first = self.adapter.append(self.event)
        second = self.adapter.append(self.event)
        self.assertEqual(first.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(second.disposition, AppendDisposition.COMMITTED)
        count = self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit_contract_events"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_same_identity_different_content_reports_conflict_without_overwrite(self):
        self.adapter.append(self.event)
        conflicting = replace(self.event, outcome="DENIED")
        receipt = self.adapter.append(conflicting)
        self.assertEqual(receipt.disposition, AppendDisposition.CONFLICT)
        lookup = self.adapter.read_exact(conflicting)
        self.assertEqual(lookup.disposition, ExactEventDisposition.FOUND_CONFLICT)
        self.assertEqual(lookup.stored_envelope, self.event)

    def test_exact_absence_is_authoritative(self):
        self.assertEqual(
            self.adapter.read_exact(self.event).disposition,
            ExactEventDisposition.NOT_FOUND_COMPLETE,
        )

    def test_staged_resolution_preserves_conflict_after_rollback(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:conflict")
        self.connection.rollback()

        conflicting = replace(self.event, actor_ref="principal:other")
        inserted = self.adapter.append(conflicting)
        self.assertEqual(inserted.disposition, AppendDisposition.COMMITTED)

        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.CONFLICT)
        self.assertEqual(
            self.adapter.read_exact(self.event).disposition,
            ExactEventDisposition.FOUND_CONFLICT,
        )
        self.assertEqual(
            self.adapter.read_exact(conflicting).disposition,
            ExactEventDisposition.FOUND_MATCH,
        )

    def test_caller_owned_transaction_requires_reference(self):
        self.connection.execute("BEGIN IMMEDIATE")
        with self.assertRaisesRegex(ValueError, "transaction_ref"):
            self.adapter.append(self.event)
        self.connection.rollback()

    def test_caller_owned_transaction_returns_staged_until_commit(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:commit-1")
        self.assertEqual(staged.disposition, AppendDisposition.STAGED)
        self.assertEqual(staged.transaction_ref, "uow:commit-1")
        self.assertEqual(
            self.adapter.read_exact(self.event).disposition,
            ExactEventDisposition.UNKNOWN,
        )
        self.connection.commit()
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)
        self.assertIsNone(resolved.transaction_ref)

    def test_outer_rollback_resolves_staged_receipt_as_rejected(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:rollback-1")
        self.connection.rollback()
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.REJECTED)
        self.assertEqual(
            self.adapter.read_exact(self.event).disposition,
            ExactEventDisposition.NOT_FOUND_COMPLETE,
        )

    def test_exact_readback_resolves_unknown_commit_acknowledgement(self):
        class LostCommitAckAdapter(SQLiteFoundationAuditAppendAdapter):
            def _commit(self):
                self._connection.commit()
                raise RuntimeError("simulated lost commit acknowledgement")

        adapter = LostCommitAckAdapter(self.connection)
        receipt = adapter.append(self.event)
        self.assertEqual(receipt.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(
            adapter.read_exact(self.event).disposition,
            ExactEventDisposition.FOUND_MATCH,
        )

    def test_transaction_reference_is_rejected_without_active_transaction(self):
        with self.assertRaisesRegex(ValueError, "only inside"):
            self.adapter.append(self.event, transaction_ref="uow:orphan")

    def test_staged_resolution_waits_until_transaction_ends(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:active")
        early = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(early.disposition, AppendDisposition.STAGED)
        self.assertEqual(early.transaction_ref, staged.transaction_ref)
        self.connection.commit()
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)

    def test_staged_resolution_rejects_invalid_owner_outcome(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:invalid")
        self.connection.rollback()
        with self.assertRaisesRegex(ValueError, "transaction_outcome"):
            self.adapter.resolve_staged(
                staged, transaction_outcome=AppendDisposition.STAGED,
            )

    def test_unknown_exact_readback_preserves_receipt_for_safe_retry(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:retry-readback")
        self.connection.commit()
        exact_read = self.adapter.read_exact
        attempts = {"count": 0}

        def transient_unknown(expected):
            attempts["count"] += 1
            if attempts["count"] == 1:
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.UNKNOWN,
                )
            return exact_read(expected)

        self.adapter.read_exact = transient_unknown
        first = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(first.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(first.transaction_ref, staged.transaction_ref)

        second = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(second.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(attempts["count"], 2)

    def test_owner_commit_claim_without_exact_event_remains_unknown(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:commit-mismatch")
        self.connection.rollback()
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(resolved.transaction_ref, staged.transaction_ref)

    def test_exact_absence_is_unknown_while_another_writer_is_uncommitted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = f"{directory}/foundation-audit-writer.sqlite"
            writer = sqlite3.connect(path, isolation_level=None)
            reader = sqlite3.connect(path, isolation_level=None, timeout=0.05)
            try:
                writer_adapter = SQLiteFoundationAuditAppendAdapter(writer)
                reader_adapter = SQLiteFoundationAuditAppendAdapter(reader)
                writer.execute("BEGIN IMMEDIATE")
                staged = writer_adapter.append(self.event, transaction_ref="uow:writer")
                self.assertEqual(staged.disposition, AppendDisposition.STAGED)
                self.assertEqual(
                    reader_adapter.read_exact(self.event).disposition,
                    ExactEventDisposition.UNKNOWN,
                )
                writer.commit()
                self.assertEqual(
                    reader_adapter.read_exact(self.event).disposition,
                    ExactEventDisposition.FOUND_MATCH,
                )
            finally:
                if writer.in_transaction:
                    writer.rollback()
                writer.close()
                reader.close()


    def test_existing_durable_exact_event_is_committed_even_if_outer_uow_rolls_back(self):
        durable = self.adapter.append(self.event)
        self.assertEqual(durable.disposition, AppendDisposition.COMMITTED)
        self.connection.execute("BEGIN IMMEDIATE")
        duplicate = self.adapter.append(
            self.event, transaction_ref="uow:duplicate-existing",
        )
        self.assertEqual(duplicate.disposition, AppendDisposition.COMMITTED)
        self.assertIsNone(duplicate.transaction_ref)
        self.connection.rollback()

    def test_duplicate_of_new_event_inside_same_uow_keeps_both_receipts_staged(self):
        self.connection.execute("BEGIN IMMEDIATE")
        first = self.adapter.append(self.event, transaction_ref="uow:two-receipts")
        second = self.adapter.append(self.event, transaction_ref="uow:two-receipts")
        self.assertEqual(first.disposition, AppendDisposition.STAGED)
        self.assertEqual(second.disposition, AppendDisposition.STAGED)
        self.connection.commit()
        first_resolved = self.adapter.resolve_staged(
            first, transaction_outcome=AppendDisposition.COMMITTED,
        )
        second_resolved = self.adapter.resolve_staged(
            second, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(first_resolved.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(second_resolved.disposition, AppendDisposition.COMMITTED)

    def test_append_error_inside_caller_transaction_preserves_resolvable_owner_reference(self):
        class AppendErrorAdapter(SQLiteFoundationAuditAppendAdapter):
            def _insert_or_compare(self, envelope):
                raise sqlite3.OperationalError("simulated insert uncertainty")

        adapter = AppendErrorAdapter(self.connection)
        self.connection.execute("BEGIN IMMEDIATE")
        receipt = adapter.append(self.event, transaction_ref="uow:append-error")
        self.assertEqual(receipt.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(receipt.transaction_ref, "uow:append-error")
        self.connection.rollback()
        resolved = adapter.resolve_staged(
            receipt, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.REJECTED)
        self.assertIsNone(resolved.transaction_ref)

    def test_append_error_inside_committed_caller_transaction_remains_unknown_without_event(self):
        class AppendErrorAdapter(SQLiteFoundationAuditAppendAdapter):
            def _insert_or_compare(self, envelope):
                raise sqlite3.OperationalError("simulated insert uncertainty")

        adapter = AppendErrorAdapter(self.connection)
        self.connection.execute("BEGIN IMMEDIATE")
        receipt = adapter.append(self.event, transaction_ref="uow:append-error-commit")
        self.connection.commit()
        resolved = adapter.resolve_staged(
            receipt, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(resolved.transaction_ref, receipt.transaction_ref)

    def test_malformed_transaction_bound_receipt_remains_unknown(self):
        malformed = FoundationAuditAppendReceipt(
            identity=self.event.identity,
            disposition=AppendDisposition.UNKNOWN,
            immutable_content="{not-json",
            transaction_ref="uow:malformed",
        )
        resolved = self.adapter.resolve_staged(
            malformed, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(resolved.transaction_ref, "uow:malformed")

    def test_staged_receipt_resolves_after_adapter_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = f"{directory}/staged-restart.sqlite"
            first_connection = sqlite3.connect(path, isolation_level=None)
            first_adapter = SQLiteFoundationAuditAppendAdapter(first_connection)
            first_connection.execute("BEGIN IMMEDIATE")
            staged = first_adapter.append(
                self.event, transaction_ref="uow:before-restart",
            )
            receipt_bytes = json.dumps({
                "identity": list(staged.identity),
                "disposition": staged.disposition.value,
                "immutable_content": staged.immutable_content,
                "transaction_ref": staged.transaction_ref,
            })
            first_connection.commit()
            first_connection.close()

            receipt_data = json.loads(receipt_bytes)
            recovered_receipt = FoundationAuditAppendReceipt(
                identity=tuple(receipt_data["identity"]),
                disposition=AppendDisposition(receipt_data["disposition"]),
                immutable_content=receipt_data["immutable_content"],
                transaction_ref=receipt_data["transaction_ref"],
            )
            reopened = sqlite3.connect(path, isolation_level=None)
            try:
                restarted_adapter = SQLiteFoundationAuditAppendAdapter(reopened)
                self.assertEqual({}, restarted_adapter._staged_by_transaction)
                resolved = restarted_adapter.resolve_staged(
                    recovered_receipt, transaction_outcome=AppendDisposition.COMMITTED,
                )
                self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)
                self.assertIsNone(resolved.transaction_ref)
                self.assertEqual(
                    restarted_adapter.read_exact(self.event).disposition,
                    ExactEventDisposition.FOUND_MATCH,
                )
            finally:
                reopened.close()

    def test_staged_receipt_cannot_be_resolved_by_another_transaction_reference(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:actual")
        self.connection.commit()
        forged = replace(staged, transaction_ref="uow:other")
        resolved = self.adapter.resolve_staged(
            forged, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.UNKNOWN)

    def test_rollback_claim_conflicting_with_visible_staged_event_remains_unknown(self):
        self.connection.execute("BEGIN IMMEDIATE")
        staged = self.adapter.append(self.event, transaction_ref="uow:rollback-contradiction")
        self.connection.commit()
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.UNKNOWN)

    def test_event_survives_connection_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = f"{directory}/foundation-audit.sqlite"
            first_connection = sqlite3.connect(path, isolation_level=None)
            first_adapter = SQLiteFoundationAuditAppendAdapter(first_connection)
            receipt = first_adapter.append(self.event)
            self.assertEqual(receipt.disposition, AppendDisposition.COMMITTED)
            first_connection.close()

            reopened = sqlite3.connect(path, isolation_level=None)
            try:
                second_adapter = SQLiteFoundationAuditAppendAdapter(reopened)
                lookup = second_adapter.read_exact(self.event)
                self.assertEqual(lookup.disposition, ExactEventDisposition.FOUND_MATCH)
            finally:
                reopened.close()

    def test_concurrent_same_identity_appends_resolve_to_one_event(self):
        with tempfile.TemporaryDirectory() as directory:
            path = f"{directory}/foundation-audit-concurrent.sqlite"
            bootstrap = sqlite3.connect(path, isolation_level=None)
            SQLiteFoundationAuditAppendAdapter(bootstrap)
            bootstrap.close()
            barrier = threading.Barrier(2)

            def append_once():
                connection = sqlite3.connect(path, isolation_level=None, timeout=5)
                try:
                    adapter = SQLiteFoundationAuditAppendAdapter(connection)
                    barrier.wait(timeout=5)
                    return adapter.append(self.event).disposition
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(lambda _: append_once(), range(2)))

            self.assertEqual(results, [AppendDisposition.COMMITTED, AppendDisposition.COMMITTED])
            verify = sqlite3.connect(path, isolation_level=None)
            try:
                count = verify.execute(
                    "SELECT COUNT(*) FROM foundation_audit_contract_events"
                ).fetchone()[0]
                self.assertEqual(count, 1)
            finally:
                verify.close()



class FoundationAuditUnitOfWorkIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)
        self.adapter = SQLiteFoundationAuditAppendAdapter(self.connection)
        self.factory = SQLiteRepositoryUnitOfWorkFactory(
            self.connection, repositories={"foundation_audit": self.adapter},
        )
        self.event = envelope()

    def tearDown(self):
        self.connection.close()

    def test_outer_unit_of_work_resolves_staged_append_as_committed(self):
        with self.factory.transaction() as uow:
            self.assertIs(uow.repository("foundation_audit"), self.adapter)
            staged = self.adapter.append(
                self.event, transaction_ref=uow.transaction_ref,
            )
            self.assertEqual(staged.disposition, AppendDisposition.STAGED)
            self.assertEqual(staged.transaction_ref, uow.transaction_ref)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.COMMITTED)
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)

    def test_outer_unit_of_work_rollback_resolves_staged_append_as_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "abort outer work"):
            with self.factory.transaction() as uow:
                staged = self.adapter.append(
                    self.event, transaction_ref=uow.transaction_ref,
                )
                raise RuntimeError("abort outer work")
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.REJECTED)

    def test_lost_outer_commit_ack_is_resolved_by_exact_readback(self):
        class LostCommitAckFactory(SQLiteRepositoryUnitOfWorkFactory):
            def _commit(self):
                super()._commit()
                raise RuntimeError("lost outer commit acknowledgement")

        factory = LostCommitAckFactory(
            self.connection, repositories={"foundation_audit": self.adapter},
        )
        with self.assertRaisesRegex(RuntimeError, "lost outer commit acknowledgement"):
            with factory.transaction() as uow:
                staged = self.adapter.append(
                    self.event, transaction_ref=uow.transaction_ref,
                )
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.UNKNOWN)
        resolved = self.adapter.resolve_staged(
            staged, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)



class FoundationAuditRegistryUnitOfWorkIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)
        self.registry = SQLiteRegistryRepository(connection=self.connection)
        self.audit = SQLiteFoundationAuditAppendAdapter(self.connection)
        self.factory = SQLiteRepositoryUnitOfWorkFactory(
            self.connection,
            repositories={"registry": self.registry, "foundation_audit": self.audit},
        )
        self.event = envelope(source_event_id="registry:group:G-UOW:created")

    def tearDown(self):
        self.registry.close()
        self.connection.close()

    def test_registry_and_foundation_append_commit_in_one_shared_uow(self):
        with self.factory.transaction() as uow:
            uow.repository("registry").add_group(Group("G-UOW", "Unit of Work Group"))
            staged = uow.repository("foundation_audit").append(
                self.event, transaction_ref=uow.transaction_ref,
            )
            self.assertEqual(staged.disposition, AppendDisposition.STAGED)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.COMMITTED)
        resolved = self.audit.resolve_staged(
            staged, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)
        self.assertIn("G-UOW", self.registry.groups)
        self.assertEqual(
            self.audit.read_exact(self.event).disposition,
            ExactEventDisposition.FOUND_MATCH,
        )

    def test_audit_append_unknown_aborts_registry_and_audit_as_one_uow(self):
        class AppendErrorAdapter(SQLiteFoundationAuditAppendAdapter):
            def _insert_or_compare(self, envelope):
                raise sqlite3.OperationalError("simulated audit append uncertainty")

        failing_audit = AppendErrorAdapter(self.connection)
        factory = SQLiteRepositoryUnitOfWorkFactory(
            self.connection,
            repositories={"registry": self.registry, "foundation_audit": failing_audit},
        )
        staged = None
        with self.assertRaisesRegex(RuntimeError, "audit append was not confirmed"):
            with factory.transaction() as uow:
                self.assertIs(
                    uow.repository("registry").connection,
                    uow.repository("foundation_audit").connection,
                )
                uow.repository("registry").add_group(
                    Group("G-AUDIT-UNKNOWN", "Audit Unknown Group"),
                )
                staged = uow.repository("foundation_audit").append(
                    envelope(source_event_id="registry:group:G-AUDIT-UNKNOWN:created"),
                    transaction_ref=uow.transaction_ref,
                )
                self.assertEqual(staged.disposition, AppendDisposition.UNKNOWN)
                self.assertEqual(staged.transaction_ref, uow.transaction_ref)
                raise RuntimeError("audit append was not confirmed")

        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        resolved = failing_audit.resolve_staged(
            staged, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.REJECTED)
        self.assertIsNone(
            self.connection.execute(
                "SELECT group_id FROM groups WHERE group_id = ?",
                ("G-AUDIT-UNKNOWN",),
            ).fetchone(),
        )
        self.assertEqual(
            failing_audit.read_exact(
                envelope(source_event_id="registry:group:G-AUDIT-UNKNOWN:created"),
            ).disposition,
            ExactEventDisposition.NOT_FOUND_COMPLETE,
        )

    def test_shared_uow_rollback_refreshes_registry_cache_and_rejects_audit(self):
        with self.assertRaisesRegex(RuntimeError, "abort shared work"):
            with self.factory.transaction() as uow:
                uow.repository("registry").add_group(Group("G-ROLLBACK", "Rollback Group"))
                staged = uow.repository("foundation_audit").append(
                    self.event, transaction_ref=uow.transaction_ref,
                )
                self.assertIn("G-ROLLBACK", self.registry.groups)
                raise RuntimeError("abort shared work")
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        resolved = self.audit.resolve_staged(
            staged, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.REJECTED)
        self.assertNotIn("G-ROLLBACK", self.registry.groups)
        self.assertIsNone(
            self.connection.execute(
                "SELECT group_id FROM groups WHERE group_id = ?", ("G-ROLLBACK",),
            ).fetchone(),
        )
        self.assertEqual(
            self.audit.read_exact(self.event).disposition,
            ExactEventDisposition.NOT_FOUND_COMPLETE,
        )


if __name__ == "__main__":
    unittest.main()
