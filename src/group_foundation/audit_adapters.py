"""Reference adapters for the Group-wide Foundation audit append contract.

The in-memory adapter is a deterministic conformance double, not durable storage.
The SQLite adapter is a local/reference implementation only. It creates one
isolated table on the supplied SQLite connection and is not a hosted Supabase
schema, production repository, witness store, or independent durability proof.
"""
from __future__ import annotations

import json
import sqlite3
from threading import RLock

from .audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    ExactEventLookupResult,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)


class InMemoryFoundationAuditAppendAdapter:
    """Atomic in-process reference adapter; never use as a production system of record."""

    def __init__(self) -> None:
        self._events: dict[tuple[str, str], FoundationAuditEnvelopeV1] = {}
        self._lock = RLock()

    def append(
        self,
        envelope: FoundationAuditEnvelopeV1,
        *,
        transaction_ref: str | None = None,
    ) -> FoundationAuditAppendReceipt:
        if not isinstance(envelope, FoundationAuditEnvelopeV1):
            raise TypeError("envelope must be a FoundationAuditEnvelopeV1")
        if transaction_ref is not None:
            raise ValueError("in-memory adapter does not join caller-owned transactions")
        with self._lock:
            stored = self._events.get(envelope.identity)
            if stored is None:
                self._events[envelope.identity] = envelope
                disposition = AppendDisposition.COMMITTED
            elif (
                stored.canonical_immutable_content()
                == envelope.canonical_immutable_content()
            ):
                disposition = AppendDisposition.COMMITTED
            else:
                disposition = AppendDisposition.CONFLICT
            return FoundationAuditAppendReceipt.for_envelope(envelope, disposition)

    def read_exact(
        self, expected: FoundationAuditEnvelopeV1,
    ) -> ExactEventLookupResult:
        if not isinstance(expected, FoundationAuditEnvelopeV1):
            raise TypeError("expected must be a FoundationAuditEnvelopeV1")
        with self._lock:
            stored = self._events.get(expected.identity)
            if stored is None:
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
                )
            disposition = (
                ExactEventDisposition.FOUND_MATCH
                if stored.canonical_immutable_content()
                == expected.canonical_immutable_content()
                else ExactEventDisposition.FOUND_CONFLICT
            )
            return ExactEventLookupResult(expected.identity, disposition, stored)

    def resolve_staged(
        self,
        receipt: FoundationAuditAppendReceipt,
        *,
        transaction_outcome: AppendDisposition,
    ) -> FoundationAuditAppendReceipt:
        if receipt.disposition != AppendDisposition.STAGED:
            raise ValueError("only a STAGED receipt can be resolved")
        if transaction_outcome not in {
            AppendDisposition.COMMITTED, AppendDisposition.REJECTED,
            AppendDisposition.UNKNOWN,
        }:
            raise ValueError("transaction_outcome must be COMMITTED, REJECTED, or UNKNOWN")
        return receipt.resolve(AppendDisposition.UNKNOWN)


class SQLiteFoundationAuditAppendAdapter:
    """SQLite reference adapter with explicit caller-owned transaction participation.

    When no transaction is active, append owns a BEGIN IMMEDIATE/COMMIT cycle.
    When a caller transaction is active, the caller must supply its transaction
    reference; append joins it and returns STAGED. The outer owner must call
    resolve_staged only after its transaction has ended.
    """

    _TABLE = "foundation_audit_contract_events"

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("connection must be a sqlite3.Connection")
        if connection.in_transaction:
            raise RuntimeError("adapter initialization requires an idle connection")
        self._connection = connection
        self._staged_by_transaction: dict[str, dict[tuple[str, str], int]] = {}
        self._connection.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {self._TABLE} (
                source_system TEXT NOT NULL,
                source_event_id TEXT NOT NULL,
                immutable_content TEXT NOT NULL,
                PRIMARY KEY (source_system, source_event_id)
            )
            """
        )

    @property
    def connection(self) -> sqlite3.Connection:
        """Exact connection identity for safe composition checks."""
        return self._connection

    @staticmethod
    def _decode_envelope(content: str) -> FoundationAuditEnvelopeV1:
        payload = json.loads(content)
        payload["provenance_refs"] = tuple(payload["provenance_refs"])
        return FoundationAuditEnvelopeV1(**payload)

    def _lookup_unchecked(
        self, expected: FoundationAuditEnvelopeV1,
    ) -> ExactEventLookupResult:
        row = self._connection.execute(
            f"""
            SELECT immutable_content
            FROM {self._TABLE}
            WHERE source_system = ? AND source_event_id = ?
            """,
            expected.identity,
        ).fetchone()
        if row is None:
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
            )
        stored = self._decode_envelope(row[0])
        disposition = (
            ExactEventDisposition.FOUND_MATCH
            if stored.canonical_immutable_content()
            == expected.canonical_immutable_content()
            else ExactEventDisposition.FOUND_CONFLICT
        )
        return ExactEventLookupResult(expected.identity, disposition, stored)

    def read_exact(
        self, expected: FoundationAuditEnvelopeV1,
    ) -> ExactEventLookupResult:
        if not isinstance(expected, FoundationAuditEnvelopeV1):
            raise TypeError("expected must be a FoundationAuditEnvelopeV1")
        if self._connection.in_transaction:
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )
        try:
            # Serialize the absence check against concurrent writers. In WAL mode,
            # a plain SELECT can observe an older snapshot while another connection
            # is still committing; that must not be reported as complete absence.
            self._connection.execute("BEGIN IMMEDIATE")
            result = self._lookup_unchecked(expected)
            self._connection.rollback()
            return result
        except sqlite3.Error:
            if self._connection.in_transaction:
                try:
                    self._connection.rollback()
                except sqlite3.Error:
                    pass
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )

    def _existing_content(self, envelope: FoundationAuditEnvelopeV1) -> str | None:
        row = self._connection.execute(
            f"""
            SELECT immutable_content
            FROM {self._TABLE}
            WHERE source_system = ? AND source_event_id = ?
            """,
            envelope.identity,
        ).fetchone()
        return None if row is None else row[0]

    def _insert_or_compare(self, envelope: FoundationAuditEnvelopeV1) -> tuple[bool, bool]:
        """Return (content_matches, inserted_in_current_transaction)."""
        content = envelope.canonical_immutable_content()
        existing = self._existing_content(envelope)
        if existing is not None:
            return existing == content, False
        self._connection.execute(
            f"""
            INSERT INTO {self._TABLE}
                (source_system, source_event_id, immutable_content)
            VALUES (?, ?, ?)
            """,
            (*envelope.identity, content),
        )
        return True, True

    def _begin(self) -> None:
        """Isolated seam for deterministic transaction-begin fault injection."""
        self._connection.execute("BEGIN IMMEDIATE")

    def _commit(self) -> None:
        """Isolated seam for deterministic lost-ack fault injection in tests."""
        self._connection.commit()

    def _rollback(self) -> None:
        self._connection.rollback()

    def append(
        self,
        envelope: FoundationAuditEnvelopeV1,
        *,
        transaction_ref: str | None = None,
    ) -> FoundationAuditAppendReceipt:
        if not isinstance(envelope, FoundationAuditEnvelopeV1):
            raise TypeError("envelope must be a FoundationAuditEnvelopeV1")

        if self._connection.in_transaction:
            if not isinstance(transaction_ref, str) or not transaction_ref.strip():
                raise ValueError(
                    "caller-owned transaction requires a non-empty transaction_ref"
                )
            try:
                matched, inserted = self._insert_or_compare(envelope)
            except sqlite3.Error:
                # Preserve the caller-owned transaction reference so the outer
                # owner can reconcile this uncertain append after commit/rollback.
                pending = self._staged_by_transaction.setdefault(transaction_ref, {})
                pending[envelope.identity] = pending.get(envelope.identity, 0) + 1
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.UNKNOWN,
                    transaction_ref=transaction_ref,
                )
            if not matched:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.CONFLICT,
                )
            if not inserted:
                # An exact event already durable before this transaction is not
                # made contingent on the caller's later commit/rollback.
                staged_elsewhere = any(
                    envelope.identity in identities
                    for ref, identities in self._staged_by_transaction.items()
                    if ref != transaction_ref
                )
                if staged_elsewhere:
                    return FoundationAuditAppendReceipt.for_envelope(
                        envelope, AppendDisposition.UNKNOWN,
                    )
                if envelope.identity not in self._staged_by_transaction.get(transaction_ref, set()):
                    return FoundationAuditAppendReceipt.for_envelope(
                        envelope, AppendDisposition.COMMITTED,
                    )
            pending = self._staged_by_transaction.setdefault(transaction_ref, {})
            pending[envelope.identity] = pending.get(envelope.identity, 0) + 1
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.STAGED, transaction_ref=transaction_ref,
            )

        if transaction_ref is not None:
            raise ValueError("transaction_ref is valid only inside an active caller transaction")

        try:
            self._begin()
        except sqlite3.Error:
            # Failure to acquire this attempt's transaction does not prove that
            # an earlier attempt with the same identity did not commit.
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.UNKNOWN,
            )

        try:
            matched, _inserted = self._insert_or_compare(envelope)
            if not matched:
                self._rollback()
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.CONFLICT,
                )
            self._commit()
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.COMMITTED,
            )
        except Exception:
            if self._connection.in_transaction:
                try:
                    self._rollback()
                except sqlite3.Error:
                    return FoundationAuditAppendReceipt.for_envelope(
                        envelope, AppendDisposition.UNKNOWN,
                    )
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.REJECTED,
                )
            # The transaction is no longer active but the acknowledgement path
            # failed; do not guess whether COMMIT completed.
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.UNKNOWN,
            )

    def resolve_staged(
        self,
        receipt: FoundationAuditAppendReceipt,
        *,
        transaction_outcome: AppendDisposition,
    ) -> FoundationAuditAppendReceipt:
        if receipt.disposition not in {AppendDisposition.STAGED, AppendDisposition.UNKNOWN}:
            raise ValueError("only a transaction-bound unresolved receipt can be resolved")
        if receipt.transaction_ref is None:
            raise ValueError("unresolved receipt must retain its transaction reference")
        if transaction_outcome not in {
            AppendDisposition.COMMITTED, AppendDisposition.REJECTED,
            AppendDisposition.UNKNOWN,
        }:
            raise ValueError("transaction_outcome must be COMMITTED, REJECTED, or UNKNOWN")
        if self._connection.in_transaction:
            return receipt

        transaction_ref = receipt.transaction_ref
        if transaction_ref is None:
            return receipt
        # Same-process bookkeeping detects a mismatched local transaction
        # reference. After process/adapter restart that map is intentionally
        # absent; the serialized receipt plus the outer owner's outcome and an
        # authoritative exact read-back are sufficient to reconcile the event.
        local_owners = [
            ref for ref, identities in self._staged_by_transaction.items()
            if receipt.identity in identities
        ]
        if local_owners and transaction_ref not in local_owners:
            return receipt.resolve(AppendDisposition.UNKNOWN)
        staged_identities = self._staged_by_transaction.get(transaction_ref)

        try:
            expected = self._decode_envelope(receipt.immutable_content)
        except (TypeError, ValueError, json.JSONDecodeError):
            return receipt.resolve(AppendDisposition.UNKNOWN)
        if expected.identity != receipt.identity:
            return receipt.resolve(AppendDisposition.UNKNOWN)
        lookup = self.read_exact(expected)
        # Keep the staged receipt registered whenever reconciliation remains
        # ambiguous. A later exact read-back may succeed after a transient
        # lock, I/O, or consistency failure; consuming the receipt here would
        # make that safe retry impossible.
        if lookup.disposition == ExactEventDisposition.FOUND_MATCH:
            if transaction_outcome == AppendDisposition.REJECTED:
                return receipt.resolve(AppendDisposition.UNKNOWN)
            resolved = receipt.resolve(AppendDisposition.COMMITTED)
        elif lookup.disposition == ExactEventDisposition.FOUND_CONFLICT:
            resolved = receipt.resolve(AppendDisposition.CONFLICT)
        elif lookup.disposition == ExactEventDisposition.NOT_FOUND_COMPLETE:
            if transaction_outcome == AppendDisposition.COMMITTED:
                return receipt.resolve(AppendDisposition.UNKNOWN)
            resolved = receipt.resolve(AppendDisposition.REJECTED)
        else:
            return receipt.resolve(AppendDisposition.UNKNOWN)

        if staged_identities is not None and receipt.identity in staged_identities:
            staged_identities[receipt.identity] -= 1
            if staged_identities[receipt.identity] <= 0:
                del staged_identities[receipt.identity]
            if not staged_identities:
                self._staged_by_transaction.pop(transaction_ref, None)
        return resolved
