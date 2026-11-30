"""Provider-neutral append-witness protocol and deterministic test store.

The in-memory store is a conformance double only. It is not independent durable
storage and must never be configured as a production witness.
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from typing import Mapping, Protocol


from group_operating_systems.tools.audit import (
    AuditIntegrityError,
    PreparedGroupToolAuditEvent,
    SQLiteGroupToolAuditSink,
)

def _canonical_envelope_json(envelope: Mapping[str, object]) -> str:
    """Serialize the provider-neutral witness envelope in one canonical form."""
    if not isinstance(envelope, Mapping):
        raise TypeError("witness envelope must be a mapping")
    return json.dumps(
        dict(envelope), sort_keys=True,
        separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    )


class AuditWitnessError(RuntimeError):
    """Base class for witness protocol failures."""


class AuditWitnessConflict(AuditWitnessError):
    """The stream head or intent conflicts with an existing witness record."""


class AuditWitnessUnavailable(AuditWitnessError):
    """The witness could not prove the requested state."""


@dataclass(frozen=True, slots=True)
class AuditAppendWitnessIntent:
    intent_id: str
    stream_id: str
    sequence: int
    event_id: str
    previous_hash: str
    event_hash: str
    envelope_json: str
    state: str
    witness_version: int

    def envelope(self) -> dict[str, object]:
        return json.loads(self.envelope_json)


@dataclass(frozen=True, slots=True)
class AuditAppendWitnessReceipt:
    intent_id: str
    stream_id: str
    sequence: int
    event_hash: str
    state: str
    witness_version: int


class AuditAppendWitnessStore(Protocol):
    def read_intent(self, intent_id: str) -> AuditAppendWitnessIntent | None: ...
    def read_head(self, stream_id: str) -> tuple[int, str]: ...
    def prepare_intent(
        self, *, intent_id: str, envelope: Mapping[str, object],
        expected_sequence: int, expected_hash: str,
    ) -> AuditAppendWitnessIntent: ...
    def finalize_intent(
        self, *, intent_id: str, event_hash: str,
    ) -> AuditAppendWitnessReceipt: ...
    def list_prepared(self, stream_id: str) -> tuple[AuditAppendWitnessIntent, ...]: ...


class AuditAppendWitnessAuthorizer(Protocol):
    def authorize(
        self, context: object, *, operation: str,
        event: PreparedGroupToolAuditEvent,
    ) -> None: ...
    def authorize_envelope(
        self, context: object, *, operation: str,
        envelope: dict[str, object],
    ) -> None: ...


class InMemoryAuditAppendWitnessStore:
    """Thread-safe test double; deliberately has no durability/anti-rollback claim."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._intents: dict[str, AuditAppendWitnessIntent] = {}
        self._heads: dict[str, tuple[int, str]] = {}
        self.lose_prepare_response_once = False
        self.lose_finalize_response_once = False

    @staticmethod
    def _json(envelope: Mapping[str, object]) -> str:
        # Backward-compatible test helper; production adapters use the module
        # serializer indirectly through the coordinator's shared validation.
        return _canonical_envelope_json(envelope)

    def read_intent(self, intent_id: str) -> AuditAppendWitnessIntent | None:
        with self._lock:
            return self._intents.get(intent_id)

    def read_head(self, stream_id: str) -> tuple[int, str]:
        with self._lock:
            return self._heads.get(stream_id, (0, ""))

    def prepare_intent(
        self, *, intent_id: str, envelope: Mapping[str, object],
        expected_sequence: int, expected_hash: str,
    ) -> AuditAppendWitnessIntent:
        with self._lock:
            envelope_data = dict(envelope)
            try:
                event_id = str(envelope_data["event_id"])
                stream_id = str(envelope_data["stream_id"])
                sequence_value = envelope_data["sequence"]
                previous_hash = str(envelope_data["previous_hash"])
                event_hash = str(envelope_data["event_hash"])
                envelope_intent_id = str(envelope_data["intent_id"])
            except (KeyError, TypeError, ValueError) as exc:
                raise AuditWitnessConflict("witness envelope is missing required immutable fields") from exc
            if (
                not isinstance(sequence_value, int) or isinstance(sequence_value, bool)
                or sequence_value < 1 or intent_id != event_id or intent_id != envelope_intent_id
            ):
                raise AuditWitnessConflict("witness intent ID or sequence does not match the canonical envelope")
            envelope_json = self._json(envelope_data)
            existing = self._intents.get(intent_id)
            if existing is not None:
                if existing.envelope_json != envelope_json:
                    raise AuditWitnessConflict("intent ID is already bound to another envelope")
                result = existing
            else:
                pending = [
                    item for item in self._intents.values()
                    if item.stream_id == stream_id and item.state == "PREPARED"
                ]
                if pending:
                    raise AuditWitnessConflict("stream already has an unresolved prepared intent")
                sequence, head_hash = self._heads.get(stream_id, (0, ""))
                if (sequence != expected_sequence or sequence_value != sequence + 1
                        or head_hash != expected_hash or previous_hash != head_hash):
                    raise AuditWitnessConflict("witness stream head compare-and-set failed")
                result = AuditAppendWitnessIntent(
                    intent_id=intent_id, stream_id=stream_id,
                    sequence=sequence_value, event_id=event_id,
                    previous_hash=previous_hash, event_hash=event_hash,
                    envelope_json=envelope_json, state="PREPARED", witness_version=1,
                )
                self._intents[intent_id] = result
            if self.lose_prepare_response_once:
                self.lose_prepare_response_once = False
                raise ConnectionError("simulated lost prepare response after commit")
            return result

    def finalize_intent(
        self, *, intent_id: str, event_hash: str,
    ) -> AuditAppendWitnessReceipt:
        with self._lock:
            intent = self._intents.get(intent_id)
            if intent is None or intent.event_hash != event_hash:
                raise AuditWitnessConflict("cannot finalize unknown or mismatched intent")
            if intent.state == "PREPARED":
                sequence, previous_hash = self._heads.get(intent.stream_id, (0, ""))
                if sequence + 1 != intent.sequence or previous_hash != intent.previous_hash:
                    raise AuditWitnessConflict("witness head changed before finalization")
                committed = AuditAppendWitnessIntent(
                    intent_id=intent.intent_id, stream_id=intent.stream_id,
                    sequence=intent.sequence, event_id=intent.event_id,
                    previous_hash=intent.previous_hash, event_hash=intent.event_hash,
                    envelope_json=intent.envelope_json, state="COMMITTED",
                    witness_version=intent.witness_version + 1,
                )
                self._intents[intent_id] = committed
                self._heads[intent.stream_id] = (intent.sequence, intent.event_hash)
                intent = committed
            receipt = AuditAppendWitnessReceipt(
                intent.intent_id, intent.stream_id, intent.sequence,
                intent.event_hash, intent.state, intent.witness_version,
            )
            if self.lose_finalize_response_once:
                self.lose_finalize_response_once = False
                raise ConnectionError("simulated lost finalize response after commit")
            return receipt

    def list_prepared(self, stream_id: str) -> tuple[AuditAppendWitnessIntent, ...]:
        with self._lock:
            return tuple(
                item for item in self._intents.values()
                if item.stream_id == stream_id and item.state == "PREPARED"
            )


class AuditAppendWitnessCoordinator:
    """Fail-closed PREPARED -> local commit -> COMMITTED append coordinator."""

    def __init__(
        self, audit_sink: SQLiteGroupToolAuditSink,
        witness_store: AuditAppendWitnessStore,
        authorizer: AuditAppendWitnessAuthorizer,
    ) -> None:
        if not isinstance(audit_sink, SQLiteGroupToolAuditSink):
            raise TypeError("a SQLiteGroupToolAuditSink reference sink is required")
        for method in ("read_intent", "read_head", "prepare_intent",
                       "finalize_intent", "list_prepared"):
            if not callable(getattr(witness_store, method, None)):
                raise ValueError(f"witness store must implement {method}")
        if not callable(getattr(authorizer, "authorize", None)):
            raise ValueError("a Foundation-bound witness authorizer port is required")
        self.audit_sink = audit_sink
        self.witness_store = witness_store
        self.authorizer = authorizer

    @staticmethod
    def _intent_id(event: PreparedGroupToolAuditEvent) -> str:
        # The immutable event ID is also the stable append-intent ID in schema v1.
        return event.event_id

    def _authorize(self, context: object, operation: str,
                   event: PreparedGroupToolAuditEvent) -> None:
        self.authorizer.authorize(context, operation=operation, event=event)

    def _local_event_matches(self, event: PreparedGroupToolAuditEvent) -> bool:
        row = self.audit_sink.connection.execute(
            """SELECT event_id, principal_id, employee_id, task_id, correlation_id,
                      group_id, company_id, business_id, tool_ref, idempotency_key,
                      payload_digest, outcome, approval_ref, occurred_at, prev_hash, event_hash
               FROM group_tool_audit_events WHERE event_id=?""",
            (event.event_id,),
        ).fetchone()
        if row is None:
            return False
        return tuple(row) == (*event.fields, event.previous_hash, event.event_hash)

    def _validate_intent(
        self, event: PreparedGroupToolAuditEvent, intent: AuditAppendWitnessIntent,
    ) -> None:
        if not isinstance(intent, AuditAppendWitnessIntent):
            raise AuditWitnessUnavailable("witness adapter returned an invalid intent record")
        expected = (
            event.event_id, event.stream_id, event.sequence, event.event_id,
            event.previous_hash, event.event_hash,
            _canonical_envelope_json(event.canonical_envelope()),
        )
        actual = (
            intent.intent_id, intent.stream_id, intent.sequence, intent.event_id,
            intent.previous_hash, intent.event_hash, intent.envelope_json,
        )
        if (
            actual != expected
            or intent.state not in {"PREPARED", "COMMITTED"}
            or isinstance(intent.witness_version, bool)
            or not isinstance(intent.witness_version, int)
            or intent.witness_version < 1
        ):
            raise AuditWitnessConflict("witness intent metadata does not match the prepared event")

    def _validate_receipt(
        self, event: PreparedGroupToolAuditEvent, receipt: AuditAppendWitnessReceipt,
    ) -> None:
        expected = (event.event_id, event.stream_id, event.sequence, event.event_hash, "COMMITTED")
        if not isinstance(receipt, AuditAppendWitnessReceipt):
            raise AuditWitnessUnavailable(
                "witness adapter returned an invalid receipt record"
            )
        actual = (
            receipt.intent_id, receipt.stream_id, receipt.sequence,
            receipt.event_hash, receipt.state,
        )
        if (
            actual != expected
            or isinstance(receipt.witness_version, bool)
            or not isinstance(receipt.witness_version, int)
            or receipt.witness_version < 1
        ):
            raise AuditWitnessUnavailable(
                "witness did not return an exact committed receipt for the prepared event"
            )

    def _prepare_or_resolve(
        self, context: object, event: PreparedGroupToolAuditEvent, *, authorized: bool = False,
    ) -> AuditAppendWitnessIntent:
        if not authorized:
            self._authorize(context, "prepare", event)
        intent_id = self._intent_id(event)
        try:
            return self.witness_store.prepare_intent(
                intent_id=intent_id, envelope=event.canonical_envelope(),
                expected_sequence=event.sequence - 1,
                expected_hash=event.previous_hash,
            )
        except (ConnectionError, TimeoutError):
            # Unknown write outcome: resolve the SAME stable intent and compare exact bytes.
            resolved = self.witness_store.read_intent(intent_id)
            if resolved is None or resolved.envelope_json != _canonical_envelope_json(event.canonical_envelope()):
                raise AuditWitnessUnavailable("prepare outcome is unknown and cannot be resolved")
            return resolved

    def _finalize_or_resolve(
        self, context: object, event: PreparedGroupToolAuditEvent,
    ) -> AuditAppendWitnessReceipt:
        self._authorize(context, "finalize", event)
        intent_id = self._intent_id(event)
        try:
            receipt = self.witness_store.finalize_intent(
                intent_id=intent_id, event_hash=event.event_hash,
            )
        except (ConnectionError, TimeoutError):
            resolved = self.witness_store.read_intent(intent_id)
            if (resolved is None or resolved.state != "COMMITTED"
                    or resolved.event_hash != event.event_hash):
                raise AuditWitnessUnavailable("finalize outcome is unknown and cannot be resolved")
            receipt = AuditAppendWitnessReceipt(
                resolved.intent_id, resolved.stream_id, resolved.sequence,
                resolved.event_hash, resolved.state, resolved.witness_version,
            )
        self._validate_receipt(event, receipt)
        return receipt

    def append(
        self, context: object, event: PreparedGroupToolAuditEvent,
    ) -> AuditAppendWitnessReceipt:
        if not isinstance(event, PreparedGroupToolAuditEvent):
            raise TypeError("event must be a PreparedGroupToolAuditEvent")
        # Authenticate and authorize BEFORE persisting even the local outbox event.
        self._authorize(context, "stage", event)
        # Persist the full payload-free event locally; only its minimized canonical
        # envelope is ever passed across the independent witness adapter boundary.
        self.audit_sink.stage_prepared_event(event)
        outbox_rows = self.audit_sink.list_outbox_events(event.stream_id, include_completed=True)
        outbox_state = next((state for item, state in outbox_rows if item.event_id == event.event_id), None)
        if outbox_state is None:
            raise AuditIntegrityError("prepared audit event was not durably staged")
        if outbox_state == "COMPLETED":
            intent = self.witness_store.read_intent(event.event_id)
            if intent is None:
                raise AuditWitnessUnavailable("completed outbox event lacks its committed witness receipt")
            self._validate_intent(event, intent)
            if intent.state != "COMMITTED":
                raise AuditWitnessUnavailable("completed outbox event lacks a COMMITTED witness intent")
            if not self._local_event_matches(event):
                raise AuditIntegrityError("completed outbox event is absent or altered locally")
            return AuditAppendWitnessReceipt(
                intent.intent_id, intent.stream_id, intent.sequence,
                intent.event_hash, intent.state, intent.witness_version,
            )

        intent = self._prepare_or_resolve(context, event)
        self._validate_intent(event, intent)
        if outbox_state == "PENDING_WITNESS":
            self.audit_sink.set_outbox_state(
                event.event_id, expected_state="PENDING_WITNESS", new_state="WITNESSED",
            )
            outbox_state = "WITNESSED"
        if not self.audit_sink.verify_chain().valid:
            raise AuditIntegrityError("local audit chain is invalid; witness append is blocked")
        if outbox_state == "WITNESSED":
            if self._local_event_matches(event):
                raise AuditIntegrityError("local event exists while outbox still claims WITNESSED")
            try:
                self.audit_sink.append_prepared(event)
            except Exception:
                # A commit response can be lost. Continue only if exact local row exists
                # and the same transaction advanced the outbox state.
                if not self._local_event_matches(event):
                    raise
        if not self._local_event_matches(event):
            raise AuditIntegrityError("local append did not persist the exact witnessed event")
        if not self.audit_sink.verify_chain().valid:
            raise AuditIntegrityError("local audit chain failed verification after append")
        receipt = self._finalize_or_resolve(context, event)
        self.audit_sink.set_outbox_state(
            event.event_id, expected_state="LOCAL_COMMITTED", new_state="COMPLETED",
        )
        return receipt

    def reconcile_outbox(self, context: object, stream_id: str) -> tuple[str, ...]:
        """Resume durable staged events in sequence order after process restart."""
        if not self.audit_sink.verify_chain().valid:
            raise AuditIntegrityError("local audit chain is invalid; outbox recovery is blocked")
        completed: list[str] = []
        for event, state in self.audit_sink.list_outbox_events(stream_id):
            self._authorize(context, "recovery", event)
            if state == "PENDING_WITNESS":
                intent = self._prepare_or_resolve(context, event)
                self._validate_intent(event, intent)
                self.audit_sink.set_outbox_state(
                    event.event_id, expected_state="PENDING_WITNESS", new_state="WITNESSED",
                )
                state = "WITNESSED"
            else:
                intent = self.witness_store.read_intent(event.event_id)
                if intent is None:
                    raise AuditWitnessUnavailable("outbox event has no matching witness intent")
                self._validate_intent(event, intent)
            if state == "WITNESSED":
                if self._local_event_matches(event):
                    raise AuditIntegrityError("outbox state disagrees with an existing local event")
                self.audit_sink.append_prepared(event)
                state = "LOCAL_COMMITTED"
            elif state == "LOCAL_COMMITTED":
                if not self._local_event_matches(event):
                    raise AuditIntegrityError("locally committed outbox event is missing or altered")
            if state != "LOCAL_COMMITTED":
                raise AuditIntegrityError("unsupported audit outbox recovery state")
            if not self.audit_sink.verify_chain().valid:
                raise AuditIntegrityError("local audit chain failed verification during recovery")
            receipt = self._finalize_or_resolve(context, event)
            if receipt.state != "COMMITTED":
                raise AuditWitnessUnavailable("witness did not confirm COMMITTED during recovery")
            self.audit_sink.set_outbox_state(
                event.event_id, expected_state="LOCAL_COMMITTED", new_state="COMPLETED",
            )
            completed.append(event.event_id)
        return tuple(completed)

    def reconcile_prepared(self, context: object, stream_id: str) -> tuple[str, ...]:
        """Finalize exact locally committed intents; quarantine intents with no local row.

        This deliberately does not replay absent events: no independent durable payload
        outbox exists in this increment, so silent sequence reuse or reconstruction is unsafe.
        """
        if not self.audit_sink.verify_chain().valid:
            raise AuditIntegrityError("local audit chain is invalid; witness recovery is blocked")
        resolved: list[str] = []
        for intent in self.witness_store.list_prepared(stream_id):
            envelope = intent.envelope()
            self._authorize_envelope(context, "recovery", envelope)
            row = self.audit_sink.connection.execute(
                "SELECT event_hash, prev_hash FROM group_tool_audit_events WHERE event_id=?",
                (intent.event_id,),
            ).fetchone()
            if row is None:
                raise AuditWitnessUnavailable(
                    "prepared witness intent has no exact local event; recovery is quarantined"
                )
            if row != (intent.event_hash, intent.previous_hash):
                raise AuditIntegrityError("local event conflicts with prepared witness intent")
            # Finalize using a reconstructed immutable event from the local record.
            event = self._event_from_local(intent)
            self._validate_intent(event, intent)
            self._finalize_or_resolve(context, event)
            resolved.append(intent.intent_id)
        return tuple(resolved)

    def _authorize_envelope(self, context: object, operation: str,
                            envelope: dict[str, object]) -> None:
        authorize_envelope = getattr(self.authorizer, "authorize_envelope", None)
        if not callable(authorize_envelope):
            raise PermissionError("authorizer does not support scoped recovery authorization")
        authorize_envelope(context, operation=operation, envelope=envelope)

    def _event_from_local(self, intent: AuditAppendWitnessIntent) -> PreparedGroupToolAuditEvent:
        row = self.audit_sink.connection.execute(
            """SELECT event_id, principal_id, employee_id, task_id, correlation_id,
                      group_id, company_id, business_id, tool_ref, idempotency_key,
                      payload_digest, outcome, approval_ref, occurred_at
               FROM group_tool_audit_events WHERE event_id=?""",
            (intent.event_id,),
        ).fetchone()
        if row is None:
            raise AuditIntegrityError("prepared witness event is absent locally")
        e = intent.envelope()
        event = PreparedGroupToolAuditEvent(
            sequence=int(e["sequence"]), event_id=str(row[0]),
            principal_id=str(row[1]), employee_id=str(row[2]), task_id=str(row[3]),
            correlation_id=str(row[4]), group_id=str(row[5]),
            company_id=row[6], business_id=row[7], tool_ref=str(row[8]),
            idempotency_key=str(row[9]), payload_digest=str(row[10]),
            outcome=str(row[11]), approval_ref=row[12], occurred_at=str(row[13]),
            previous_hash=str(intent.previous_hash), event_hash=str(intent.event_hash),
            schema_version=int(e["schema_version"]), stream_id=str(intent.stream_id),
        )
        if _canonical_envelope_json(event.canonical_envelope()) != intent.envelope_json:
            raise AuditIntegrityError("reconstructed local event differs from witness envelope")
        return event
