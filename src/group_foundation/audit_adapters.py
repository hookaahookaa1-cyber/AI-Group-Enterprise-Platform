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
                disposition = AppendDisposition.REJECTED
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

    def _insert_or_compare(self, envelope: FoundationAuditEnvelopeV1) -> bool:
        content = envelope.canonical_immutable_content()
        existing = self._connection.execute(
            f"""
            SELECT immutable_content
            FROM {self._TABLE}
            WHERE source_system = ? AND source_event_id = ?
            """,
            envelope.identity,
        ).fetchone()
        if existing is not None:
            return existing[0] == content
        self._connection.execute(
            f"""
            INSERT INTO {self._TABLE}
                (source_system, source_event_id, immutable_content)
            VALUES (?, ?, ?)
            """,
            (*envelope.identity, content),
        )
        return True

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
                matched = self._insert_or_compare(envelope)
            except sqlite3.Error:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.UNKNOWN,
                )
            disposition = (
                AppendDisposition.STAGED if matched else AppendDisposition.REJECTED
            )
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, disposition,
                transaction_ref=transaction_ref if matched else None,
            )

        if transaction_ref is not None:
            raise ValueError("transaction_ref is valid only inside an active caller transaction")

        try:
            self._connection.execute("BEGIN IMMEDIATE")
        except sqlite3.Error:
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.REJECTED,
            )

        try:
            matched = self._insert_or_compare(envelope)
            if not matched:
                self._rollback()
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.REJECTED,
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
        if receipt.disposition != AppendDisposition.STAGED:
            raise ValueError("only a STAGED receipt can be resolved")
        if transaction_outcome not in {
            AppendDisposition.COMMITTED, AppendDisposition.REJECTED,
            AppendDisposition.UNKNOWN,
        }:
            raise ValueError("transaction_outcome must be COMMITTED, REJECTED, or UNKNOWN")
        if self._connection.in_transaction:
            return receipt.resolve(AppendDisposition.UNKNOWN)

        expected = self._decode_envelope(receipt.immutable_content)
        if expected.identity != receipt.identity:
            return receipt.resolve(AppendDisposition.UNKNOWN)
        lookup = self.read_exact(expected)
        if lookup.disposition == ExactEventDisposition.FOUND_MATCH:
            return receipt.resolve(AppendDisposition.COMMITTED)
        if lookup.disposition == ExactEventDisposition.FOUND_CONFLICT:
            return receipt.resolve(AppendDisposition.REJECTED)
        if lookup.disposition == ExactEventDisposition.NOT_FOUND_COMPLETE:
            if transaction_outcome == AppendDisposition.COMMITTED:
                return receipt.resolve(AppendDisposition.UNKNOWN)
            return receipt.resolve(AppendDisposition.REJECTED)
        return receipt.resolve(AppendDisposition.UNKNOWN)
