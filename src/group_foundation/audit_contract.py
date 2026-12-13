"""Group-wide, provider-neutral Foundation audit append contract types.

This module defines the additive v1 contract boundary only. It does not select
an identity derivation algorithm, assign event policy, or claim durable storage.
Adapters and producers must satisfy the contract before being treated as
conformant.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class AppendDisposition(StrEnum):
    """Append state; only the outer transaction owner may resolve final state."""

    STAGED = "STAGED"
    COMMITTED = "COMMITTED"
    REJECTED = "REJECTED"
    CONFLICT = "CONFLICT"
    UNKNOWN = "UNKNOWN"


class ExactEventDisposition(StrEnum):
    FOUND_MATCH = "FOUND_MATCH"
    FOUND_CONFLICT = "FOUND_CONFLICT"
    NOT_FOUND_COMPLETE = "NOT_FOUND_COMPLETE"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class FoundationAuditEnvelopeV1:
    """Immutable, source-namespaced event envelope.

    Values are opaque references supplied by the producer's approved contract.
    This type deliberately does not infer scope hierarchy, actor identity,
    policy eligibility, timestamp grammar, or field classification.
    """

    source_system: str
    source_event_id: str
    producer_event_name: str
    actor_ref: str
    actor_kind: str
    scope_ref: str
    resource_type: str
    resource_id: str
    outcome: str
    occurred_at: str
    correlation_id: str
    policy_class_ref: str | None = None
    provenance_refs: tuple[str, ...] = ()
    schema_version: int = 1

    def __post_init__(self) -> None:
        required = (
            "source_system", "source_event_id", "producer_event_name",
            "actor_ref", "actor_kind", "scope_ref", "resource_type",
            "resource_id", "outcome", "occurred_at", "correlation_id",
        )
        for name in required:
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.policy_class_ref is not None and (
            not isinstance(self.policy_class_ref, str) or not self.policy_class_ref.strip()
        ):
            raise ValueError("policy_class_ref must be None or a non-empty string")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("FoundationAuditEnvelopeV1 requires schema_version=1")
        if not isinstance(self.provenance_refs, tuple):
            raise ValueError("provenance_refs must be a tuple of references")
        if any(not isinstance(ref, str) or not ref.strip() for ref in self.provenance_refs):
            raise ValueError("provenance_refs must contain only non-empty references")
        if len(set(self.provenance_refs)) != len(self.provenance_refs):
            raise ValueError("provenance_refs must not contain duplicates")
        # Preserve provenance order: its semantics are producer-owned and may be causal.

    @property
    def identity(self) -> tuple[str, str]:
        """The source namespace and durable source transition identity."""
        return (self.source_system, self.source_event_id)

    def canonical_immutable_content(self) -> str:
        """Serialize every immutable field; a digest is not an equality substitute."""
        payload = {
            "schema_version": self.schema_version,
            "source_system": self.source_system,
            "source_event_id": self.source_event_id,
            "producer_event_name": self.producer_event_name,
            "policy_class_ref": self.policy_class_ref,
            "actor_ref": self.actor_ref,
            "actor_kind": self.actor_kind,
            "scope_ref": self.scope_ref,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "outcome": self.outcome,
            "occurred_at": self.occurred_at,
            "correlation_id": self.correlation_id,
            "provenance_refs": list(self.provenance_refs),
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


@dataclass(frozen=True, slots=True)
class FoundationAuditAppendReceipt:
    """Receipt bound to one exact identity and its complete immutable content."""

    identity: tuple[str, str]
    disposition: AppendDisposition
    immutable_content: str
    transaction_ref: str | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.identity, tuple)
            or len(self.identity) != 2
            or any(not isinstance(part, str) or not part.strip() for part in self.identity)
        ):
            raise ValueError("identity must be a (source_system, source_event_id) pair")
        if not isinstance(self.disposition, AppendDisposition):
            raise ValueError("disposition must be an AppendDisposition")
        if not isinstance(self.immutable_content, str) or not self.immutable_content:
            raise ValueError("immutable_content must bind the complete canonical event content")
        if self.disposition == AppendDisposition.STAGED or (
            self.disposition == AppendDisposition.UNKNOWN and self.transaction_ref is not None
        ):
            if not isinstance(self.transaction_ref, str) or not self.transaction_ref.strip():
                raise ValueError("unresolved receipt must identify its owning transaction")
        elif self.transaction_ref is not None:
            raise ValueError("resolved receipts must not retain a staged transaction reference")

    @classmethod
    def for_envelope(
        cls,
        envelope: FoundationAuditEnvelopeV1,
        disposition: AppendDisposition,
        *,
        transaction_ref: str | None = None,
    ) -> "FoundationAuditAppendReceipt":
        return cls(
            identity=envelope.identity,
            disposition=disposition,
            immutable_content=envelope.canonical_immutable_content(),
            transaction_ref=transaction_ref,
        )

    def resolve(self, disposition: AppendDisposition) -> "FoundationAuditAppendReceipt":
        """Resolve a transaction-bound STAGED/UNKNOWN receipt after its owner finishes."""
        if self.disposition not in {AppendDisposition.STAGED, AppendDisposition.UNKNOWN} or self.transaction_ref is None:
            raise ValueError("only a transaction-bound unresolved receipt can be resolved by its transaction owner")
        if disposition == AppendDisposition.STAGED:
            raise ValueError("a staged receipt cannot be resolved to STAGED")
        return FoundationAuditAppendReceipt(
            identity=self.identity,
            disposition=disposition,
            immutable_content=self.immutable_content,
            transaction_ref=self.transaction_ref if disposition == AppendDisposition.UNKNOWN else None,
        )


@dataclass(frozen=True, slots=True)
class ExactEventLookupResult:
    """Proof result for an authoritative exact-identity lookup."""

    identity: tuple[str, str]
    disposition: ExactEventDisposition
    stored_envelope: FoundationAuditEnvelopeV1 | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.identity, tuple)
            or len(self.identity) != 2
            or any(not isinstance(part, str) or not part.strip() for part in self.identity)
        ):
            raise ValueError("identity must be a (source_system, source_event_id) pair")
        if not isinstance(self.disposition, ExactEventDisposition):
            raise ValueError("disposition must be an ExactEventDisposition")
        if self.disposition in {
            ExactEventDisposition.FOUND_MATCH,
            ExactEventDisposition.FOUND_CONFLICT,
        } and self.stored_envelope is None:
            raise ValueError("FOUND results must include the stored immutable envelope")
        if self.disposition in {
            ExactEventDisposition.NOT_FOUND_COMPLETE,
            ExactEventDisposition.UNKNOWN,
        } and self.stored_envelope is not None:
            raise ValueError("absence/unknown results must not include a stored envelope")
        if self.stored_envelope is not None and self.stored_envelope.identity != self.identity:
            raise ValueError("stored envelope identity does not match lookup identity")


class FoundationAuditAppendPort(Protocol):
    """Adapter port with explicit standalone-vs-caller-owned transaction semantics.

    With no transaction_ref, the adapter may own a standalone transaction and
    return a resolved disposition. With transaction_ref, it must join that exact
    caller-owned transaction and return STAGED; only that transaction owner may
    resolve the receipt after commit/rollback. An adapter must never silently
    commit a caller-owned transaction.
    """

    def append(
        self,
        envelope: FoundationAuditEnvelopeV1,
        *,
        transaction_ref: str | None = None,
    ) -> FoundationAuditAppendReceipt: ...

    def read_exact(self, expected: FoundationAuditEnvelopeV1) -> ExactEventLookupResult: ...

    def resolve_staged(
        self,
        receipt: FoundationAuditAppendReceipt,
        *,
        transaction_outcome: AppendDisposition,
    ) -> FoundationAuditAppendReceipt: ...
