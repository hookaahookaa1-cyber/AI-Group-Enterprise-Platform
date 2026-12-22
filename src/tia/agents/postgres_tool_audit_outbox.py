"""PostgreSQL source outbox for immutable TIA ToolBroker audit intents."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
import hashlib
import json
from uuid import NAMESPACE_URL, uuid5

from group_foundation.audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    FoundationAuditAppendPort,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)


TIA_TOOL_AUDIT_SOURCE_SYSTEM = "tia.tool_broker"
TIA_TOOL_AUDIT_POLICY_CLASS_REFS = frozenset({
    "D05-W1-FND061-001/FOUNDATION_ONLY/READ_ONLY",
    "D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE",
    "D05-W1-FND061-001/WITNESS_REQUIRED/EXTERNAL_SIDE_EFFECT",
    "D05-W1-FND061-001/UNKNOWN_NOT_PROVABLE/ROLE_ONLY",
})
TIA_TOOL_AUDIT_OUTCOMES = frozenset({
    "not_executed_destination_fence_unavailable",
    "not_executed_fence_unavailable",
    "not_executed_stale_lease",
    "idempotent_replay",
    "started",
    "not_executed_before_provider",
    "outcome_unknown",
    "completed",
})

_QUARANTINE_CODES = frozenset({
    "TIA_WITNESS_CONFLICT",
    "FOUNDATION_EVENT_CONFLICT",
    "FOUNDATION_APPEND_REJECTED",
    "FOUNDATION_OUTCOME_UNKNOWN",
    "FOUNDATION_READBACK_INCOMPLETE",
    "FOUNDATION_RECEIPT_MISMATCH",
})


class TIAAuditOutboxState(StrEnum):
    PENDING = "PENDING"
    DELIVERED = "DELIVERED"
    QUARANTINED = "QUARANTINED"


class TIAAuditOutboxError(RuntimeError):
    """Bounded source-outbox failure; never contains payload or raw exception text."""


class TIAAuditOutboxConflict(TIAAuditOutboxError):
    """One semantic transition key was presented with different immutable content."""


class TIAAuditOutboxCorrupt(TIAAuditOutboxError):
    """A persisted source row cannot be reconstructed as its exact typed envelope."""


@dataclass(frozen=True, slots=True)
class TIAAuditIntent:
    """Immutable envelope plus semantic transition key for atomic ledger writes."""

    envelope: FoundationAuditEnvelopeV1
    transition_key: str


@dataclass(frozen=True, slots=True)
class TIAAuditOutboxRecord:
    outbox_id: str
    transition_key_sha256: str
    envelope: FoundationAuditEnvelopeV1
    created_at: datetime
    delivery_state: TIAAuditOutboxState
    attempt_count: int
    last_attempt_at: datetime | None
    foundation_content_sha256: str | None
    delivered_at: datetime | None
    hold_code: str | None
    held_at: datetime | None


def transition_key_sha256(transition_key: str) -> str:
    if not isinstance(transition_key, str) or not transition_key.strip():
        raise ValueError("transition_key must be a non-empty semantic transition identity")
    encoded = transition_key.encode("utf-8")
    framed = (
        b"tia-tool-audit-transition:v1" + bytes((0,))
        + len(encoded).to_bytes(8, "big") + encoded
    )
    return hashlib.sha256(framed).hexdigest()


def source_event_id_for_transition_key(transition_key: str) -> str:
    digest = transition_key_sha256(transition_key)
    intent_uuid = uuid5(NAMESPACE_URL, f"tia.tool.invoke:v1:{digest}")
    return f"tia.tool.invoke:v1:{intent_uuid}"


def _canonical_bytes(envelope: FoundationAuditEnvelopeV1) -> bytes:
    values = (
        envelope.source_system, envelope.source_event_id,
        envelope.producer_event_name, envelope.actor_ref, envelope.actor_kind,
        envelope.scope_ref, envelope.resource_type, envelope.resource_id,
        envelope.outcome, envelope.occurred_at, envelope.correlation_id,
        envelope.policy_class_ref or "", *envelope.provenance_refs,
    )
    if any(chr(0) in value for value in values):
        raise ValueError("PostgreSQL text references cannot contain NUL")
    return envelope.canonical_immutable_content().encode("utf-8")


class PostgreSQLTIAToolAuditOutbox:
    """Immutable source-intent outbox; accepts caller-owned transaction writes."""

    _COLUMNS = (
        "outbox_id,transition_key_sha256,source_system,source_event_id,"
        "schema_version,immutable_content,created_at,delivery_state,attempt_count,"
        "last_attempt_at,foundation_content_sha256,delivered_at,hold_code,held_at"
    )

    def __init__(self, connection):
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _require_idle(connection) -> None:
        if connection.info.transaction_status != 0:
            raise RuntimeError("TIA audit outbox operation requires an idle connection")

    @staticmethod
    def _validate_intent(
        envelope: FoundationAuditEnvelopeV1, transition_key: str,
    ) -> tuple[str, str, bytes]:
        if not isinstance(envelope, FoundationAuditEnvelopeV1):
            raise TypeError("envelope must be a FoundationAuditEnvelopeV1")
        if envelope.source_system != TIA_TOOL_AUDIT_SOURCE_SYSTEM:
            raise ValueError("source_system is not the TIA ToolBroker source")
        if envelope.producer_event_name != "tia.tool.invoke":
            raise ValueError("producer_event_name must be the fixed TIA producer action")
        if envelope.outcome not in TIA_TOOL_AUDIT_OUTCOMES:
            raise ValueError("outcome is not one of the eight D02-selected semantic rows")
        if envelope.policy_class_ref not in TIA_TOOL_AUDIT_POLICY_CLASS_REFS:
            raise ValueError("policy_class_ref is not one of the exact D05 FND061 actor/effect dispositions")
        key_hash = transition_key_sha256(transition_key)
        expected_event_id = source_event_id_for_transition_key(transition_key)
        if envelope.source_event_id != expected_event_id:
            raise ValueError("source_event_id does not match the stable transition identity")
        return key_hash, expected_event_id, _canonical_bytes(envelope)

    def _record_from_row(self, row) -> TIAAuditOutboxRecord:
        try:
            payload = json.loads(bytes(row[5]).decode("utf-8"))
            payload["provenance_refs"] = tuple(payload["provenance_refs"])
            envelope = FoundationAuditEnvelopeV1(**payload)
            state = TIAAuditOutboxState(row[7])
            if (
                row[0] != envelope.source_event_id
                or row[2] != envelope.source_system
                or row[3] != envelope.source_event_id
                or row[4] != envelope.schema_version
            ):
                raise ValueError("persisted identity projection mismatch")
            return TIAAuditOutboxRecord(
                outbox_id=row[0],
                transition_key_sha256=row[1].strip(),
                envelope=envelope,
                created_at=row[6],
                delivery_state=state,
                attempt_count=row[8],
                last_attempt_at=row[9],
                foundation_content_sha256=row[10].strip() if row[10] else None,
                delivered_at=row[11],
                hold_code=row[12],
                held_at=row[13],
            )
        except Exception as exc:
            raise TIAAuditOutboxCorrupt("persisted TIA audit intent is not reconstructable") from exc

    def _select_by_id_in_current_transaction(self, outbox_id: str, *, for_update: bool = False):
        suffix = " FOR UPDATE" if for_update else ""
        row = self._connection.execute(
            f"SELECT {self._COLUMNS} FROM tia_tool_audit_outbox WHERE outbox_id=%s{suffix}",
            (outbox_id,),
        ).fetchone()
        return self._record_from_row(row) if row is not None else None

    def persist_in_current_transaction(
        self,
        envelope: FoundationAuditEnvelopeV1,
        *,
        transition_key: str,
    ) -> TIAAuditOutboxRecord:
        """Persist intent without committing; caller owns the exact TIA transaction."""
        if self._connection.info.transaction_status == 0:
            raise RuntimeError("persist_in_current_transaction requires an active caller transaction")
        key_hash, event_id, immutable_content = self._validate_intent(envelope, transition_key)
        inserted = self._connection.execute(
            """INSERT INTO tia_tool_audit_outbox
               (outbox_id,transition_key_sha256,source_system,source_event_id,
                schema_version,immutable_content)
               VALUES (%s,%s,%s,%s,%s,%s)
               ON CONFLICT (transition_key_sha256) DO NOTHING
               RETURNING outbox_id""",
            (
                event_id, key_hash, envelope.source_system, event_id,
                envelope.schema_version, immutable_content,
            ),
        ).fetchone()
        if inserted is not None:
            record = self._select_by_id_in_current_transaction(event_id)
            if record is None:
                raise TIAAuditOutboxCorrupt("inserted TIA audit intent could not be read back")
            return record

        existing = self._connection.execute(
            f"""SELECT {self._COLUMNS} FROM tia_tool_audit_outbox
                WHERE transition_key_sha256=%s FOR UPDATE""",
            (key_hash,),
        ).fetchone()
        if existing is None:
            raise TIAAuditOutboxConflict("transition identity conflicts with another persisted source identity")
        record = self._record_from_row(existing)
        if (
            record.outbox_id != event_id
            or record.envelope.identity != envelope.identity
            or record.envelope.canonical_immutable_content() != envelope.canonical_immutable_content()
        ):
            raise TIAAuditOutboxConflict("transition identity already binds different immutable content")
        return record

    def persist_intent_in_current_transaction(
        self, intent: TIAAuditIntent,
    ) -> TIAAuditOutboxRecord:
        if not isinstance(intent, TIAAuditIntent):
            raise TypeError("intent must be a TIAAuditIntent")
        return self.persist_in_current_transaction(
            intent.envelope, transition_key=intent.transition_key,
        )

    def assert_intent_in_current_transaction(
        self, intent: TIAAuditIntent,
    ) -> TIAAuditOutboxRecord:
        """Prove an earlier ledger transition committed its exact source intent."""
        if not isinstance(intent, TIAAuditIntent):
            raise TypeError("intent must be a TIAAuditIntent")
        if self._connection.info.transaction_status == 0:
            raise RuntimeError("assert_intent_in_current_transaction requires an active transaction")
        key_hash, event_id, _ = self._validate_intent(
            intent.envelope, intent.transition_key,
        )
        row = self._connection.execute(
            f"""SELECT {self._COLUMNS} FROM tia_tool_audit_outbox
                WHERE transition_key_sha256=%s FOR UPDATE""",
            (key_hash,),
        ).fetchone()
        if row is None:
            raise TIAAuditOutboxConflict("expected source intent is absent from the invocation transaction")
        record = self._record_from_row(row)
        if (
            record.outbox_id != event_id
            or record.envelope.identity != intent.envelope.identity
            or record.envelope.canonical_immutable_content()
                != intent.envelope.canonical_immutable_content()
        ):
            raise TIAAuditOutboxConflict("persisted source intent does not match the exact semantic transition")
        return record

    @staticmethod
    def intent_matches_record(
        intent: TIAAuditIntent, record: TIAAuditOutboxRecord | None,
    ) -> bool:
        return bool(
            record is not None
            and record.outbox_id == intent.envelope.source_event_id
            and record.envelope.identity == intent.envelope.identity
            and record.envelope.canonical_immutable_content()
                == intent.envelope.canonical_immutable_content()
        )

    def record(
        self,
        envelope: FoundationAuditEnvelopeV1,
        *,
        transition_key: str,
    ) -> TIAAuditOutboxRecord:
        """Persist a standalone source intent (for transitions without a ledger row)."""
        self._require_idle(self._connection)
        try:
            with self._connection.transaction():
                record = self.persist_in_current_transaction(
                    envelope, transition_key=transition_key,
                )
            return record
        except Exception:
            # A lost commit acknowledgement is resolved only by the same
            # deterministic transition key and full immutable-content equality.
            try:
                existing = self.get_by_transition_key(transition_key)
            except Exception as exc:
                raise TIAAuditOutboxError("source intent commit outcome remains UNKNOWN") from exc
            if (
                existing is not None
                and existing.envelope.identity == envelope.identity
                and existing.envelope.canonical_immutable_content()
                    == envelope.canonical_immutable_content()
            ):
                return existing
            raise

    def _read_one(self, query: str, params: tuple) -> TIAAuditOutboxRecord | None:
        self._require_idle(self._connection)
        with self._connection.transaction():
            row = self._connection.execute(query, params).fetchone()
        return self._record_from_row(row) if row is not None else None

    def get(self, outbox_id: str) -> TIAAuditOutboxRecord | None:
        return self._read_one(
            f"SELECT {self._COLUMNS} FROM tia_tool_audit_outbox WHERE outbox_id=%s",
            (outbox_id,),
        )

    def get_by_transition_key(self, transition_key: str) -> TIAAuditOutboxRecord | None:
        key_hash = transition_key_sha256(transition_key)
        return self._read_one(
            f"SELECT {self._COLUMNS} FROM tia_tool_audit_outbox WHERE transition_key_sha256=%s",
            (key_hash,),
        )

    def pending(self, *, limit: int = 100) -> tuple[TIAAuditOutboxRecord, ...]:
        if not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        self._require_idle(self._connection)
        with self._connection.transaction():
            rows = self._connection.execute(
                f"""SELECT {self._COLUMNS} FROM tia_tool_audit_outbox
                    WHERE delivery_state='PENDING'
                    ORDER BY created_at,outbox_id LIMIT %s""",
                (limit,),
            ).fetchall()
        return tuple(self._record_from_row(row) for row in rows)

    def quarantined(self, *, limit: int = 100) -> tuple[TIAAuditOutboxRecord, ...]:
        if not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        self._require_idle(self._connection)
        with self._connection.transaction():
            rows = self._connection.execute(
                f"""SELECT {self._COLUMNS} FROM tia_tool_audit_outbox
                    WHERE delivery_state='QUARANTINED'
                    ORDER BY held_at,outbox_id LIMIT %s""",
                (limit,),
            ).fetchall()
        return tuple(self._record_from_row(row) for row in rows)

    @staticmethod
    def _delivery_lock_key(outbox_id: str) -> int:
        framed = b"tia-tool-audit-delivery-lock:v1" + bytes((0,)) + outbox_id.encode("utf-8")
        return int.from_bytes(hashlib.sha256(framed).digest()[:8], "big", signed=True)

    @contextmanager
    def delivery_lock(self, outbox_id: str):
        """Serialize delivery without holding a database transaction across Foundation I/O."""
        self._require_idle(self._connection)
        lock_key = self._delivery_lock_key(outbox_id)
        acquired = bool(self._connection.execute(
            "SELECT pg_try_advisory_lock(%s)", (lock_key,),
        ).fetchone()[0])
        self._connection.commit()  # session-level lock survives transaction boundaries
        try:
            yield acquired
        finally:
            if acquired:
                try:
                    if self._connection.info.transaction_status != 0:
                        self._connection.rollback()
                    self._connection.execute(
                        "SELECT pg_advisory_unlock(%s)", (lock_key,),
                    )
                    self._connection.commit()
                except Exception:
                    # A lost connection releases its session-level lock server-side.
                    try:
                        self._connection.rollback()
                    except Exception:
                        pass

    def record_attempt(self, outbox_id: str) -> TIAAuditOutboxRecord:
        self._require_idle(self._connection)
        with self._connection.transaction():
            self._connection.execute(
                """UPDATE tia_tool_audit_outbox
                   SET attempt_count=attempt_count+1,last_attempt_at=now()
                   WHERE outbox_id=%s AND delivery_state='PENDING'
                   RETURNING outbox_id""",
                (outbox_id,),
            ).fetchone()
            record = self._select_by_id_in_current_transaction(outbox_id)
            if record is None:
                raise KeyError(outbox_id)
            return record

    def mark_delivered(
        self, outbox_id: str, *, foundation_content_sha256: str,
    ) -> TIAAuditOutboxRecord:
        current = self.get(outbox_id)
        if current is None:
            raise KeyError(outbox_id)
        expected_hash = hashlib.sha256(
            _canonical_bytes(current.envelope)
        ).hexdigest()
        if foundation_content_sha256 != expected_hash:
            raise ValueError("Foundation content hash does not match the immutable source preimage")
        try:
            self._require_idle(self._connection)
            with self._connection.transaction():
                self._connection.execute(
                    """UPDATE tia_tool_audit_outbox
                       SET delivery_state='DELIVERED',
                           foundation_content_sha256=%s,
                           delivered_at=now()
                       WHERE outbox_id=%s AND delivery_state='PENDING'""",
                    (foundation_content_sha256, outbox_id),
                )
                record = self._select_by_id_in_current_transaction(outbox_id)
                if record is None:
                    raise KeyError(outbox_id)
                if record.delivery_state is TIAAuditOutboxState.QUARANTINED:
                    raise TIAAuditOutboxConflict("quarantined source intent cannot be acknowledged")
                if (
                    record.delivery_state is not TIAAuditOutboxState.DELIVERED
                    or record.foundation_content_sha256 != expected_hash
                ):
                    raise TIAAuditOutboxConflict("Foundation delivery acknowledgement was not durably confirmed")
            return record
        except Exception:
            existing = self.get(outbox_id)
            if (
                existing is not None
                and existing.delivery_state is TIAAuditOutboxState.DELIVERED
                and existing.foundation_content_sha256 == expected_hash
            ):
                return existing
            raise

    def quarantine(self, outbox_id: str, *, hold_code: str) -> TIAAuditOutboxRecord:
        if hold_code not in _QUARANTINE_CODES:
            raise ValueError("hold_code is not an approved bounded Foundation disposition")
        try:
            self._require_idle(self._connection)
            with self._connection.transaction():
                self._connection.execute(
                    """UPDATE tia_tool_audit_outbox
                       SET delivery_state='QUARANTINED',hold_code=%s,held_at=now()
                       WHERE outbox_id=%s AND delivery_state='PENDING'""",
                    (hold_code, outbox_id),
                )
                record = self._select_by_id_in_current_transaction(outbox_id)
                if record is None:
                    raise KeyError(outbox_id)
                if record.delivery_state is TIAAuditOutboxState.DELIVERED:
                    raise TIAAuditOutboxConflict("delivered source intent cannot be quarantined")
                if (
                    record.delivery_state is not TIAAuditOutboxState.QUARANTINED
                    or record.hold_code != hold_code
                ):
                    raise TIAAuditOutboxConflict("source intent quarantine was not durably confirmed")
            return record
        except Exception:
            existing = self.get(outbox_id)
            if (
                existing is not None
                and existing.delivery_state is TIAAuditOutboxState.QUARANTINED
                and existing.hold_code == hold_code
            ):
                return existing
            raise


@dataclass(frozen=True, slots=True)
class TIAAuditOutboxRelayResult:
    outbox_id: str
    delivery_state: TIAAuditOutboxState
    hold_code: str | None = None


class PostgreSQLTIAFoundationAuditOutboxRelay:
    """Delivers immutable TIA source intents to the Foundation typed append port."""

    def __init__(
        self,
        outbox: PostgreSQLTIAToolAuditOutbox,
        foundation_append_port: FoundationAuditAppendPort,
        witness_coordinator=None,
    ):
        if not callable(getattr(foundation_append_port, "append", None)):
            raise TypeError("foundation_append_port must implement typed append")
        if not callable(getattr(foundation_append_port, "read_exact", None)):
            raise TypeError("foundation_append_port must implement authoritative exact read-back")
        if witness_coordinator is not None and not callable(
            getattr(witness_coordinator, "deliver", None)
        ):
            raise TypeError("witness_coordinator must implement TIA deliver")
        self._outbox = outbox
        self._foundation = foundation_append_port
        self._witness = witness_coordinator

    @property
    def outbox(self):
        return self._outbox

    @property
    def witness_coordinator(self):
        return self._witness

    def _read_exact(self, envelope: FoundationAuditEnvelopeV1):
        try:
            result = self._foundation.read_exact(envelope)
        except Exception:
            return None
        if (
            result is None
            or getattr(result, "identity", None) != envelope.identity
            or not isinstance(getattr(result, "disposition", None), ExactEventDisposition)
        ):
            return None
        stored = getattr(result, "stored_envelope", None)
        if result.disposition is ExactEventDisposition.FOUND_MATCH:
            if (
                not isinstance(stored, FoundationAuditEnvelopeV1)
                or stored.identity != envelope.identity
                or stored.canonical_immutable_content()
                    != envelope.canonical_immutable_content()
            ):
                return "CONFLICT"
            return "MATCH"
        if result.disposition is ExactEventDisposition.FOUND_CONFLICT:
            return "CONFLICT"
        if result.disposition is ExactEventDisposition.NOT_FOUND_COMPLETE:
            return "ABSENT"
        return None

    @staticmethod
    def _witness_required(envelope: FoundationAuditEnvelopeV1) -> bool:
        return bool(
            isinstance(envelope.policy_class_ref, str)
            and "/WITNESS_REQUIRED/" in envelope.policy_class_ref
        )

    def _confirm_or_hold(
        self, record: TIAAuditOutboxRecord,
    ) -> TIAAuditOutboxRelayResult | None:
        lookup = self._read_exact(record.envelope)
        if lookup == "MATCH":
            if self._witness_required(record.envelope):
                # Foundation-only confirmation is insufficient for D05
                # WITNESS_REQUIRED effects. Keep the same source intent pending.
                return TIAAuditOutboxRelayResult(
                    record.outbox_id, TIAAuditOutboxState.PENDING,
                    "FOUNDATION_WITNESS_REQUIRED",
                )
            expected_hash = hashlib.sha256(
                record.envelope.canonical_immutable_content().encode("utf-8")
            ).hexdigest()
            delivered = self._outbox.mark_delivered(
                record.outbox_id, foundation_content_sha256=expected_hash,
            )
            return TIAAuditOutboxRelayResult(
                delivered.outbox_id, delivered.delivery_state,
            )
        if lookup == "CONFLICT":
            held = self._outbox.quarantine(
                record.outbox_id, hold_code="FOUNDATION_EVENT_CONFLICT",
            )
            return TIAAuditOutboxRelayResult(
                held.outbox_id, held.delivery_state, held.hold_code,
            )
        if lookup == "ABSENT":
            return None
        # UNKNOWN/unavailable read-back is not evidence of absence. Keep the
        # source row PENDING so a later exact lookup can safely resolve it.
        return TIAAuditOutboxRelayResult(
            record.outbox_id, TIAAuditOutboxState.PENDING,
            "FOUNDATION_READBACK_INCOMPLETE",
        )

    def deliver_one(self, outbox_id: str) -> TIAAuditOutboxRelayResult:
        with self._outbox.delivery_lock(outbox_id) as acquired:
            record = self._outbox.get(outbox_id)
            if record is None:
                raise KeyError(outbox_id)
            if not acquired or record.delivery_state is not TIAAuditOutboxState.PENDING:
                return TIAAuditOutboxRelayResult(
                    record.outbox_id, record.delivery_state, record.hold_code,
                )

            record = self._outbox.record_attempt(outbox_id)
            if record.delivery_state is not TIAAuditOutboxState.PENDING:
                return TIAAuditOutboxRelayResult(
                    record.outbox_id, record.delivery_state, record.hold_code,
                )

            if self._witness_required(record.envelope):
                if self._witness is None:
                    return TIAAuditOutboxRelayResult(
                        record.outbox_id, TIAAuditOutboxState.PENDING,
                        "FOUNDATION_WITNESS_REQUIRED",
                    )
                try:
                    # Coordinator orders PREPARED witness -> Foundation exact
                    # append/read-back -> COMMITTED witness receipt. Source ACK
                    # is written only after all three steps are proven.
                    self._witness.deliver(record.envelope)
                except Exception as exc:
                    from .audit_witness import TIAAuditWitnessConflict
                    if isinstance(exc, TIAAuditWitnessConflict):
                        held = self._outbox.quarantine(
                            record.outbox_id, hold_code="TIA_WITNESS_CONFLICT",
                        )
                        return TIAAuditOutboxRelayResult(
                            held.outbox_id, held.delivery_state, held.hold_code,
                        )
                    return TIAAuditOutboxRelayResult(
                        record.outbox_id, TIAAuditOutboxState.PENDING,
                        "TIA_WITNESS_OUTCOME_UNKNOWN",
                    )
                expected_hash = hashlib.sha256(
                    record.envelope.canonical_immutable_content().encode("utf-8")
                ).hexdigest()
                delivered = self._outbox.mark_delivered(
                    record.outbox_id, foundation_content_sha256=expected_hash,
                )
                return TIAAuditOutboxRelayResult(
                    delivered.outbox_id, delivered.delivery_state,
                )

            # Exact primary read-back resolves prior lost acknowledgements before
            # any new append attempt. Absence is the only permission to append.
            confirmed = self._confirm_or_hold(record)
            if confirmed is not None:
                return confirmed

            expected_content = record.envelope.canonical_immutable_content()
            expected_hash = hashlib.sha256(expected_content.encode("utf-8")).hexdigest()
            try:
                receipt = self._foundation.append(record.envelope)
            except Exception:
                # Append may have committed before its acknowledgement was lost.
                return self._confirm_or_hold(record) or TIAAuditOutboxRelayResult(
                    record.outbox_id, TIAAuditOutboxState.PENDING,
                    "FOUNDATION_OUTCOME_UNKNOWN",
                )

            if (
                not isinstance(receipt, FoundationAuditAppendReceipt)
                or receipt.identity != record.envelope.identity
                or receipt.immutable_content != expected_content
            ):
                held = self._outbox.quarantine(
                    outbox_id, hold_code="FOUNDATION_RECEIPT_MISMATCH",
                )
                return TIAAuditOutboxRelayResult(
                    held.outbox_id, held.delivery_state, held.hold_code,
                )

            if receipt.disposition is AppendDisposition.COMMITTED:
                if self._witness_required(record.envelope):
                    return TIAAuditOutboxRelayResult(
                        record.outbox_id, TIAAuditOutboxState.PENDING,
                        "FOUNDATION_WITNESS_REQUIRED",
                    )
                delivered = self._outbox.mark_delivered(
                    outbox_id, foundation_content_sha256=expected_hash,
                )
                return TIAAuditOutboxRelayResult(
                    delivered.outbox_id, delivered.delivery_state,
                )

            if receipt.disposition in {
                AppendDisposition.UNKNOWN, AppendDisposition.STAGED,
            }:
                return self._confirm_or_hold(record) or TIAAuditOutboxRelayResult(
                    record.outbox_id, TIAAuditOutboxState.PENDING,
                    "FOUNDATION_OUTCOME_UNKNOWN",
                )

            if receipt.disposition is AppendDisposition.CONFLICT:
                confirmed = self._confirm_or_hold(record)
                if confirmed is not None:
                    return confirmed
                held = self._outbox.quarantine(
                    outbox_id, hold_code="FOUNDATION_EVENT_CONFLICT",
                )
                return TIAAuditOutboxRelayResult(
                    held.outbox_id, held.delivery_state, held.hold_code,
                )

            held = self._outbox.quarantine(
                outbox_id, hold_code="FOUNDATION_APPEND_REJECTED",
            )
            return TIAAuditOutboxRelayResult(
                held.outbox_id, held.delivery_state, held.hold_code,
            )

    def relay_pending(self, *, limit: int = 100) -> tuple[TIAAuditOutboxRelayResult, ...]:
        pending = self._outbox.pending(limit=limit)
        return tuple(self.deliver_one(record.outbox_id) for record in pending)
