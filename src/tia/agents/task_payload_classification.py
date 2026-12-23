"""Exact-task, payload-bound classification attestation for TIA model routing.

A trusted intake/D03 service must attest complete payload provenance and provider
transfer permission. This validator never infers PUBLIC from caller labels,
URLs, source approval, or evidence status, and does not activate a provider.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Callable, Protocol
from collections.abc import Mapping

from group_foundation.models import Scope
from .model_routing import DataClassification

_RANK = {
    DataClassification.PUBLIC: 0,
    DataClassification.INTERNAL: 1,
    DataClassification.BUSINESS_CONFIDENTIAL: 2,
    DataClassification.RESTRICTED: 3,
}


class TaskPayloadClassificationError(RuntimeError):
    """Exact task payload classification is missing, stale, or inconsistent."""


def _canonical_payload_value(value: object) -> object:
    """Convert immutable Mapping/tuple task payloads to canonical JSON values."""
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise TaskPayloadClassificationError("payload keys must be strings")
        return {
            key: _canonical_payload_value(value[key])
            for key in sorted(value)
        }
    if isinstance(value, (list, tuple)):
        return [_canonical_payload_value(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TaskPayloadClassificationError("task payload contains a non-JSON value")


def canonical_payload_digest(payload: object) -> str:
    try:
        normalized = _canonical_payload_value(payload)
        raw = json.dumps(normalized, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise TaskPayloadClassificationError("task payload cannot be fingerprinted") from exc
    return sha256(raw).hexdigest()


def payload_leaf_paths(value: object, prefix: str = "") -> tuple[str, ...]:
    if isinstance(value, Mapping) and value:
        paths = []
        for key in value:
            if not isinstance(key, str):
                raise TaskPayloadClassificationError("payload keys must be strings")
        for key in sorted(value):
            escaped = key.replace("~", "~0").replace("/", "~1")
            paths.extend(payload_leaf_paths(value[key], f"{prefix}/{escaped}"))
        return tuple(paths)
    if isinstance(value, (list, tuple)) and value:
        return tuple(path for i, item in enumerate(value)
                     for path in payload_leaf_paths(item, f"{prefix}/{i}"))
    return (prefix or "$",)


@dataclass(frozen=True, slots=True)
class TaskPayloadSourceBinding:
    source_id: str
    source_version: int
    payload_paths: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    policy_verification_ref: str
    permitted_use: str
    classification: DataClassification
    provider_transfer_allowed: bool

    def __post_init__(self) -> None:
        for name in ("source_id", "policy_verification_ref", "permitted_use"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.classification, DataClassification):
            raise ValueError("source classification must be typed")
        if not isinstance(self.provider_transfer_allowed, bool):
            raise ValueError("provider transfer permission must be explicit")
        paths, refs = tuple(self.payload_paths), tuple(self.evidence_refs)
        if not paths or any(not isinstance(x, str) or not x for x in paths) or len(set(paths)) != len(paths):
            raise ValueError("source binding requires unique exact payload paths")
        if not refs or any(not isinstance(x, str) or not x.strip() for x in refs) or len(set(refs)) != len(refs):
            raise ValueError("source binding requires unique evidence references")
        object.__setattr__(self, "payload_paths", paths)
        object.__setattr__(self, "evidence_refs", refs)


@dataclass(frozen=True, slots=True)
class TaskPayloadClassificationAttestation:
    attestation_ref: str
    verifier_id: str
    task_id: str
    request_id: str
    role_id: str
    input_contract: str
    scope: Scope
    payload_sha256: str
    classification: DataClassification
    source_bindings: tuple[TaskPayloadSourceBinding, ...]
    issued_at: datetime
    expires_at: datetime

    def __post_init__(self) -> None:
        for name in ("attestation_ref", "verifier_id", "task_id", "request_id", "role_id", "input_contract"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if (not isinstance(self.payload_sha256, str) or len(self.payload_sha256) != 64
                or any(c not in "0123456789abcdef" for c in self.payload_sha256)):
            raise ValueError("payload_sha256 must be a lowercase SHA-256 digest")
        if not isinstance(self.classification, DataClassification):
            raise ValueError("attestation classification must be typed")
        bindings = tuple(self.source_bindings)
        if not bindings or any(not isinstance(x, TaskPayloadSourceBinding) for x in bindings):
            raise ValueError("typed source bindings are required")
        for name in ("issued_at", "expires_at"):
            value = getattr(self, name)
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must be timezone-aware")
        if self.expires_at <= self.issued_at:
            raise ValueError("attestation expiry must follow issuance")
        object.__setattr__(self, "source_bindings", bindings)


class TaskPayloadClassificationAttestor(Protocol):
    """Trusted intake/D03 service; implementation must verify source policy."""
    def attest_task_payload(self, task: object) -> TaskPayloadClassificationAttestation:
        """Return an exact-task receipt or raise if provenance is incomplete."""


class AttestedTaskClassificationResolver:
    """Validate a trusted receipt and derive the most restrictive source class."""

    def __init__(self, attestor: TaskPayloadClassificationAttestor, *,
                 clock: Callable[[], datetime] | None = None) -> None:
        if not callable(getattr(attestor, "attest_task_payload", None)):
            raise TypeError("trusted task payload attestor is required")
        self._attestor = attestor
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def resolve(self, task: object) -> DataClassification:
        try:
            receipt = self._attestor.attest_task_payload(task)
            if not isinstance(receipt, TaskPayloadClassificationAttestation):
                raise TaskPayloadClassificationError("trusted attestor returned an invalid receipt")
            expected = (getattr(task, "task_id", None), getattr(task, "request_id", None),
                        getattr(task, "role_id", None), getattr(task, "input_contract", None),
                        getattr(task, "scope", None),
                        canonical_payload_digest(getattr(task, "input_payload", None)))
            actual = (receipt.task_id, receipt.request_id, receipt.role_id,
                      receipt.input_contract, receipt.scope, receipt.payload_sha256)
            if actual != expected:
                raise TaskPayloadClassificationError("attestation does not match exact task, scope or payload")
            now = self._clock()
            if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
                raise TaskPayloadClassificationError("classification clock must be timezone-aware")
            now = now.astimezone(timezone.utc)
            if not receipt.issued_at.astimezone(timezone.utc) <= now < receipt.expires_at.astimezone(timezone.utc):
                raise TaskPayloadClassificationError("classification attestation is not currently valid")

            required = set(payload_leaf_paths(getattr(task, "input_payload", None)))
            covered: set[str] = set()
            classes = []
            for binding in receipt.source_bindings:
                if not binding.provider_transfer_allowed:
                    raise TaskPayloadClassificationError("source policy denies provider transfer")
                if binding.permitted_use != "model_processing":
                    raise TaskPayloadClassificationError("source permitted use excludes model_processing")
                for path in binding.payload_paths:
                    if path not in required or path in covered:
                        raise TaskPayloadClassificationError("source bindings contain unknown or duplicate payload paths")
                    covered.add(path)
                classes.append(binding.classification)
            if covered != required:
                raise TaskPayloadClassificationError("attestation does not cover every payload field")
            derived = max(classes, key=_RANK.__getitem__)
            if receipt.classification is not derived:
                raise TaskPayloadClassificationError("attested class is not the most restrictive source class")
            return derived
        except TaskPayloadClassificationError:
            raise
        except Exception as exc:
            raise TaskPayloadClassificationError("trusted task payload classification could not be established") from exc
