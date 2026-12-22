"""TIA-owned independent EC-08 witness contract and reference coordinator.

The in-memory store is a conformance double only. It is not a durable or
independently administered production witness.
"""
from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass
from typing import Protocol

from group_foundation.audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    FoundationAuditAppendPort,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)


TIA_AUDIT_WITNESS_VERSION = 1
TIA_AUDIT_WITNESS_STREAM_ID = "tia.ec08.tool-invoke.v1"
TIA_AUDIT_WITNESS_POLICY_CLASS_REFS = frozenset({
    "D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE",
    "D05-W1-FND061-001/WITNESS_REQUIRED/EXTERNAL_SIDE_EFFECT",
})
TIA_AUDIT_WITNESS_OUTCOMES = frozenset({
    "not_executed_destination_fence_unavailable",
    "not_executed_fence_unavailable",
    "not_executed_stale_lease",
    "idempotent_replay",
    "started",
    "not_executed_before_provider",
    "outcome_unknown",
    "completed",
})
TIA_AUDIT_WITNESS_GENESIS_HASH = "0" * 64
_WITNESS_DOMAIN = b"tia-ec08-independent-witness:v1"


class TIAAuditWitnessError(RuntimeError):
    """Base class for bounded TIA witness failures."""


class TIAAuditWitnessConflict(TIAAuditWitnessError):
    """An immutable intent, event or stream-head compare-and-set conflicts."""


class TIAAuditWitnessUnavailable(TIAAuditWitnessError):
    """The witness or Foundation cannot prove the exact required state."""


@dataclass(frozen=True, slots=True)
class TIAAuditWitnessIntent:
    intent_id: str
    stream_id: str
    sequence: int
    event_id: str
    previous_hash: str
    event_hash: str
    envelope_json: str
    state: str
    witness_version: int


@dataclass(frozen=True, slots=True)
class TIAAuditWitnessReceipt:
    intent_id: str
    stream_id: str
    sequence: int
    event_id: str
    event_hash: str
    envelope_sha256: str
    state: str
    witness_version: int


class TIAAuditWitnessStore(Protocol):
    """TIA-specific durable adapter boundary; no Group Tool event types."""

    def read_intent(self, intent_id: str) -> TIAAuditWitnessIntent | None: ...
    def read_head(self, stream_id: str) -> tuple[int, str]: ...
    def prepare_intent(
        self, *, intent_id: str, stream_id: str, event_id: str,
        envelope_json: str, event_hash: str, expected_sequence: int,
        expected_hash: str,
    ) -> TIAAuditWitnessIntent: ...
    def finalize_intent(
        self, *, intent_id: str, event_hash: str,
    ) -> TIAAuditWitnessReceipt: ...
    def list_prepared(self, stream_id: str) -> tuple[TIAAuditWitnessIntent, ...]: ...


def _canonical_envelope(envelope: FoundationAuditEnvelopeV1) -> str:
    if not isinstance(envelope, FoundationAuditEnvelopeV1):
        raise TypeError("TIA witness requires FoundationAuditEnvelopeV1")
    return envelope.canonical_immutable_content()


def _event_hash(
    *, stream_id: str, sequence: int, previous_hash: str, envelope_json: str,
) -> str:
    stream = stream_id.encode("utf-8")
    content = envelope_json.encode("utf-8")
    previous = previous_hash.encode("ascii")
    framed = (
        _WITNESS_DOMAIN + b"\x00"
        + len(stream).to_bytes(4, "big") + stream
        + sequence.to_bytes(8, "big")
        + len(previous).to_bytes(2, "big") + previous
        + len(content).to_bytes(8, "big") + content
    )
    return hashlib.sha256(framed).hexdigest()


class InMemoryTIAAuditWitnessStore:
    """Thread-safe reference adapter for tests; no durability or anti-rollback claim."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._intents: dict[str, TIAAuditWitnessIntent] = {}
        self._heads: dict[str, tuple[int, str]] = {}
        self.lose_prepare_response_once = False
        self.lose_finalize_response_once = False

    def read_intent(self, intent_id: str) -> TIAAuditWitnessIntent | None:
        with self._lock:
            return self._intents.get(intent_id)

    def read_head(self, stream_id: str) -> tuple[int, str]:
        with self._lock:
            return self._heads.get(stream_id, (0, TIA_AUDIT_WITNESS_GENESIS_HASH))

    def prepare_intent(
        self, *, intent_id: str, stream_id: str, event_id: str,
        envelope_json: str, event_hash: str, expected_sequence: int,
        expected_hash: str,
    ) -> TIAAuditWitnessIntent:
        with self._lock:
            existing = self._intents.get(intent_id)
            if existing is not None:
                expected = (
                    stream_id, event_id, envelope_json, event_hash,
                )
                actual = (
                    existing.stream_id, existing.event_id,
                    existing.envelope_json, existing.event_hash,
                )
                if actual != expected:
                    raise TIAAuditWitnessConflict("stable intent identity is bound to different immutable content")
                result = existing
            else:
                sequence, head_hash = self._heads.get(
                    stream_id, (0, TIA_AUDIT_WITNESS_GENESIS_HASH),
                )
                if sequence != expected_sequence or head_hash != expected_hash:
                    raise TIAAuditWitnessConflict("witness stream head compare-and-set failed")
                if any(
                    item.stream_id == stream_id and item.state == "PREPARED"
                    for item in self._intents.values()
                ):
                    raise TIAAuditWitnessConflict("witness stream has an unresolved prepared intent")
                if not isinstance(event_hash, str) or len(event_hash) != 64:
                    raise TIAAuditWitnessConflict("event hash is not a SHA-256 digest")
                result = TIAAuditWitnessIntent(
                    intent_id=intent_id, stream_id=stream_id,
                    sequence=sequence + 1, event_id=event_id,
                    previous_hash=head_hash, event_hash=event_hash,
                    envelope_json=envelope_json, state="PREPARED",
                    witness_version=TIA_AUDIT_WITNESS_VERSION,
                )
                self._intents[intent_id] = result
            if self.lose_prepare_response_once:
                self.lose_prepare_response_once = False
                raise TimeoutError("simulated unknown prepare response")
            return result

    def finalize_intent(
        self, *, intent_id: str, event_hash: str,
    ) -> TIAAuditWitnessReceipt:
        with self._lock:
            intent = self._intents.get(intent_id)
            if intent is None or intent.event_hash != event_hash:
                raise TIAAuditWitnessConflict("cannot finalize unknown or mismatched TIA intent")
            if intent.state == "PREPARED":
                sequence, head_hash = self._heads.get(
                    intent.stream_id, (0, TIA_AUDIT_WITNESS_GENESIS_HASH),
                )
                if sequence + 1 != intent.sequence or head_hash != intent.previous_hash:
                    raise TIAAuditWitnessConflict("witness head changed before finalization")
                intent = TIAAuditWitnessIntent(
                    intent_id=intent.intent_id, stream_id=intent.stream_id,
                    sequence=intent.sequence, event_id=intent.event_id,
                    previous_hash=intent.previous_hash, event_hash=intent.event_hash,
                    envelope_json=intent.envelope_json, state="COMMITTED",
                    witness_version=intent.witness_version + 1,
                )
                self._intents[intent_id] = intent
                self._heads[intent.stream_id] = (intent.sequence, intent.event_hash)
            receipt = TIAAuditWitnessReceipt(
                intent_id=intent.intent_id, stream_id=intent.stream_id,
                sequence=intent.sequence, event_id=intent.event_id,
                event_hash=intent.event_hash,
                envelope_sha256=hashlib.sha256(intent.envelope_json.encode("utf-8")).hexdigest(),
                state=intent.state, witness_version=intent.witness_version,
            )
            if self.lose_finalize_response_once:
                self.lose_finalize_response_once = False
                raise TimeoutError("simulated unknown finalize response")
            return receipt

    def list_prepared(self, stream_id: str) -> tuple[TIAAuditWitnessIntent, ...]:
        with self._lock:
            return tuple(
                item for item in self._intents.values()
                if item.stream_id == stream_id and item.state == "PREPARED"
            )


class TIAAuditWitnessCoordinator:
    """PREPARE witness -> exact Foundation append/read-back -> COMMITTED receipt."""

    def __init__(
        self,
        foundation: FoundationAuditAppendPort,
        witness_store: TIAAuditWitnessStore,
    ) -> None:
        for method in ("append", "read_exact"):
            if not callable(getattr(foundation, method, None)):
                raise TypeError(f"Foundation port must implement {method}")
        for method in ("read_intent", "read_head", "prepare_intent", "finalize_intent", "list_prepared"):
            if not callable(getattr(witness_store, method, None)):
                raise TypeError(f"TIA witness store must implement {method}")
        self.foundation = foundation
        self.witness_store = witness_store

    @staticmethod
    def _intent_id(envelope: FoundationAuditEnvelopeV1) -> str:
        return f"tia.ec08.witness:v1:{envelope.source_event_id}"

    @staticmethod
    def _require_witness_policy(envelope: FoundationAuditEnvelopeV1) -> None:
        if (
            envelope.source_system != "tia.tool_broker"
            or envelope.producer_event_name != "tia.tool.invoke"
            or envelope.policy_class_ref not in TIA_AUDIT_WITNESS_POLICY_CLASS_REFS
            or envelope.outcome not in TIA_AUDIT_WITNESS_OUTCOMES
            or envelope.actor_kind != "worker"
        ):
            raise ValueError(
                "TIA witness coordinator accepts only exact D05 worker-attributed "
                "tia.tool.invoke WITNESS_REQUIRED events"
            )

    def _validate_intent(
        self, envelope: FoundationAuditEnvelopeV1, intent: TIAAuditWitnessIntent,
    ) -> None:
        canonical = _canonical_envelope(envelope)
        expected_id = self._intent_id(envelope)
        expected = (expected_id, TIA_AUDIT_WITNESS_STREAM_ID, envelope.source_event_id, canonical)
        actual = (intent.intent_id, intent.stream_id, intent.event_id, intent.envelope_json)
        if (
            actual != expected
            or intent.state not in {"PREPARED", "COMMITTED"}
            or type(intent.sequence) is not int or intent.sequence < 1
            or type(intent.witness_version) is not int
            or intent.witness_version != (1 if intent.state == "PREPARED" else 2)
            or not isinstance(intent.previous_hash, str) or len(intent.previous_hash) != 64
            or not isinstance(intent.event_hash, str) or len(intent.event_hash) != 64
            or intent.event_hash != _event_hash(
                stream_id=intent.stream_id, sequence=intent.sequence,
                previous_hash=intent.previous_hash, envelope_json=intent.envelope_json,
            )
        ):
            raise TIAAuditWitnessConflict("TIA witness intent does not match exact immutable source event")

    def _prepare_or_resolve(
        self, envelope: FoundationAuditEnvelopeV1,
    ) -> TIAAuditWitnessIntent:
        intent_id = self._intent_id(envelope)
        canonical = _canonical_envelope(envelope)
        existing = self.witness_store.read_intent(intent_id)
        if existing is not None:
            self._validate_intent(envelope, existing)
            return existing
        sequence, head_hash = self.witness_store.read_head(TIA_AUDIT_WITNESS_STREAM_ID)
        event_hash = _event_hash(
            stream_id=TIA_AUDIT_WITNESS_STREAM_ID,
            sequence=sequence + 1, previous_hash=head_hash,
            envelope_json=canonical,
        )
        try:
            intent = self.witness_store.prepare_intent(
                intent_id=intent_id, stream_id=TIA_AUDIT_WITNESS_STREAM_ID,
                event_id=envelope.source_event_id, envelope_json=canonical,
                event_hash=event_hash, expected_sequence=sequence,
                expected_hash=head_hash,
            )
        except (ConnectionError, TimeoutError):
            intent = self.witness_store.read_intent(intent_id)
            if intent is None:
                raise TIAAuditWitnessUnavailable("TIA witness prepare outcome remains UNKNOWN")
        self._validate_intent(envelope, intent)
        return intent

    def _foundation_exact(self, envelope: FoundationAuditEnvelopeV1) -> str:
        try:
            result = self.foundation.read_exact(envelope)
        except Exception as exc:
            raise TIAAuditWitnessUnavailable("Foundation exact read-back is unavailable") from exc
        if (
            result is None or getattr(result, "identity", None) != envelope.identity
            or not isinstance(getattr(result, "disposition", None), ExactEventDisposition)
        ):
            raise TIAAuditWitnessUnavailable("Foundation exact read-back returned an invalid result")
        stored = getattr(result, "stored_envelope", None)
        if result.disposition is ExactEventDisposition.FOUND_MATCH:
            if (
                not isinstance(stored, FoundationAuditEnvelopeV1)
                or stored.canonical_immutable_content() != envelope.canonical_immutable_content()
            ):
                raise TIAAuditWitnessConflict("Foundation exact event content conflicts with TIA source intent")
            return "MATCH"
        if result.disposition is ExactEventDisposition.FOUND_CONFLICT:
            raise TIAAuditWitnessConflict("Foundation contains a conflicting event under the TIA source identity")
        if result.disposition is ExactEventDisposition.NOT_FOUND_COMPLETE:
            return "ABSENT"
        raise TIAAuditWitnessUnavailable("Foundation exact read-back cannot prove match or complete absence")

    def _append_foundation_or_resolve(self, envelope: FoundationAuditEnvelopeV1) -> None:
        lookup = self._foundation_exact(envelope)
        if lookup == "MATCH":
            return
        try:
            receipt = self.foundation.append(envelope)
        except Exception:
            if self._foundation_exact(envelope) == "MATCH":
                return
            raise TIAAuditWitnessUnavailable("Foundation append outcome remains UNKNOWN")
        if (
            not isinstance(receipt, FoundationAuditAppendReceipt)
            or receipt.identity != envelope.identity
            or receipt.immutable_content != envelope.canonical_immutable_content()
        ):
            raise TIAAuditWitnessConflict("Foundation append receipt does not bind the exact TIA event")
        if receipt.disposition is AppendDisposition.COMMITTED:
            if self._foundation_exact(envelope) != "MATCH":
                raise TIAAuditWitnessUnavailable("Foundation COMMITTED receipt lacks exact primary read-back")
            return
        if receipt.disposition in {AppendDisposition.UNKNOWN, AppendDisposition.STAGED}:
            if self._foundation_exact(envelope) == "MATCH":
                return
            raise TIAAuditWitnessUnavailable("Foundation append remains unresolved")
        raise TIAAuditWitnessConflict("Foundation rejected or conflicted with the TIA witness event")

    def _finalize_or_resolve(
        self, envelope: FoundationAuditEnvelopeV1, intent: TIAAuditWitnessIntent,
    ) -> TIAAuditWitnessReceipt:
        if intent.state == "COMMITTED":
            receipt = TIAAuditWitnessReceipt(
                intent_id=intent.intent_id, stream_id=intent.stream_id,
                sequence=intent.sequence, event_id=intent.event_id,
                event_hash=intent.event_hash,
                envelope_sha256=hashlib.sha256(intent.envelope_json.encode("utf-8")).hexdigest(),
                state=intent.state, witness_version=intent.witness_version,
            )
        else:
            try:
                receipt = self.witness_store.finalize_intent(
                    intent_id=intent.intent_id, event_hash=intent.event_hash,
                )
            except (ConnectionError, TimeoutError):
                resolved = self.witness_store.read_intent(intent.intent_id)
                if resolved is None or resolved.state != "COMMITTED":
                    raise TIAAuditWitnessUnavailable("TIA witness finalize outcome remains UNKNOWN")
                self._validate_intent(envelope, resolved)
                receipt = TIAAuditWitnessReceipt(
                    intent_id=resolved.intent_id, stream_id=resolved.stream_id,
                    sequence=resolved.sequence, event_id=resolved.event_id,
                    event_hash=resolved.event_hash,
                    envelope_sha256=hashlib.sha256(resolved.envelope_json.encode("utf-8")).hexdigest(),
                    state=resolved.state, witness_version=resolved.witness_version,
                )
        expected = (
            intent.intent_id, intent.stream_id, intent.sequence, intent.event_id,
            intent.event_hash, hashlib.sha256(intent.envelope_json.encode("utf-8")).hexdigest(),
            "COMMITTED",
        )
        actual = (
            receipt.intent_id, receipt.stream_id, receipt.sequence, receipt.event_id,
            receipt.event_hash, receipt.envelope_sha256, receipt.state,
        )
        expected_witness_version = (
            intent.witness_version if intent.state == "COMMITTED"
            else intent.witness_version + 1
        )
        if (
            actual != expected or type(receipt.witness_version) is not int
            or receipt.witness_version != expected_witness_version
        ):
            raise TIAAuditWitnessUnavailable("TIA witness did not return the exact COMMITTED receipt")
        return receipt

    def deliver(self, envelope: FoundationAuditEnvelopeV1) -> TIAAuditWitnessReceipt:
        self._require_witness_policy(envelope)
        intent = self._prepare_or_resolve(envelope)
        # A COMMITTED witness with absent Foundation content indicates a restore or
        # loss discrepancy; never silently append or mint a replacement event.
        if intent.state == "COMMITTED":
            if self._foundation_exact(envelope) != "MATCH":
                raise TIAAuditWitnessUnavailable("COMMITTED TIA witness lacks its exact Foundation event")
        else:
            self._append_foundation_or_resolve(envelope)
        return self._finalize_or_resolve(envelope, intent)
