"""Per-field TIA intake provenance manifest contract.

This module validates a typed manifest returned by a trusted intake attestor.
It does not fetch evidence bytes or mint transfer authorization. A production
attestor must independently read the Foundation evidence object, verify its
registered size/SHA-256 and exact scope, and obtain a current D03 transfer
decision before issuing this manifest.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from group_foundation.models import Scope
from .model_routing import DataClassification
from .task_payload_classification import (
    TaskPayloadClassificationError,
    _RANK,
    canonical_payload_digest,
    payload_leaf_paths,
)

MODEL_PROCESSING_PURPOSE = "model_processing"
UNPAID_EXTERNAL_MODEL_DESTINATION = "unpaid_external_model"


class TaskPayloadProvenanceError(RuntimeError):
    """The task's field-level source/evidence provenance is missing or invalid."""


@dataclass(frozen=True, slots=True)
class TaskPayloadEvidenceBinding:
    """One D03 evidence record linked to its Foundation evidence object."""

    research_evidence_id: str
    foundation_evidence_id: str
    foundation_evidence_ref: str
    project_id: str
    source_id: str
    source_version: int
    content_sha256: str
    size_bytes: int
    integrity_verification_ref: str
    integrity_verified_at: datetime

    def __post_init__(self) -> None:
        for name in (
            "research_evidence_id", "foundation_evidence_id",
            "foundation_evidence_ref", "project_id", "source_id",
            "integrity_verification_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive D03 source-record version")
        if (
            not isinstance(self.content_sha256, str)
            or len(self.content_sha256) != 64
            or any(char not in "0123456789abcdef" for char in self.content_sha256)
        ):
            raise ValueError("content_sha256 must be a lowercase SHA-256 digest")
        if isinstance(self.size_bytes, bool) or not isinstance(self.size_bytes, int) or self.size_bytes < 1:
            raise ValueError("size_bytes must be a positive integer")
        if not isinstance(self.integrity_verified_at, datetime) or self.integrity_verified_at.tzinfo is None or self.integrity_verified_at.utcoffset() is None:
            raise ValueError("integrity_verified_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class TaskPayloadFieldBinding:
    """Exact provenance and authorization for one JSON-pointer leaf."""

    payload_path: str
    source_id: str
    source_version: int
    project_id: str
    evidence: tuple[TaskPayloadEvidenceBinding, ...]
    policy_verification_ref: str
    permitted_use: str
    destination_class: str
    transfer_authorization_ref: str
    transfer_allowed: bool
    classification: DataClassification

    def __post_init__(self) -> None:
        for name in (
            "payload_path", "source_id", "project_id",
            "policy_verification_ref", "permitted_use", "destination_class",
            "transfer_authorization_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.transfer_allowed, bool):
            raise ValueError("transfer_allowed must be explicit")
        if not isinstance(self.classification, DataClassification):
            raise ValueError("classification must be typed")
        evidence = tuple(self.evidence)
        if not evidence or any(not isinstance(item, TaskPayloadEvidenceBinding) for item in evidence):
            raise ValueError("each payload field requires typed evidence bindings")
        ids = tuple(item.research_evidence_id for item in evidence)
        foundation_ids = tuple(item.foundation_evidence_id for item in evidence)
        if len(set(ids)) != len(ids) or len(set(foundation_ids)) != len(foundation_ids):
            raise ValueError("evidence identities must be unique within a field binding")
        for item in evidence:
            if (item.source_id, item.source_version, item.project_id) != (
                self.source_id, self.source_version, self.project_id,
            ):
                raise ValueError("evidence must match the exact source version and project")
        object.__setattr__(self, "evidence", evidence)


@dataclass(frozen=True, slots=True)
class TaskPayloadProvenanceManifest:
    """Short-lived trusted provenance manifest bound to one immutable task payload."""

    manifest_ref: str
    attestor_id: str
    task_id: str
    request_id: str
    role_id: str
    input_contract: str
    scope: Scope
    payload_sha256: str
    issued_at: datetime
    expires_at: datetime
    field_bindings: tuple[TaskPayloadFieldBinding, ...]

    def __post_init__(self) -> None:
        for name in (
            "manifest_ref", "attestor_id", "task_id", "request_id",
            "role_id", "input_contract",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if (
            not isinstance(self.payload_sha256, str)
            or len(self.payload_sha256) != 64
            or any(char not in "0123456789abcdef" for char in self.payload_sha256)
        ):
            raise ValueError("payload_sha256 must be a lowercase SHA-256 digest")
        for name in ("issued_at", "expires_at"):
            value = getattr(self, name)
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must be timezone-aware")
        if self.expires_at <= self.issued_at:
            raise ValueError("manifest expiry must follow issuance")
        bindings = tuple(self.field_bindings)
        if not bindings or any(not isinstance(item, TaskPayloadFieldBinding) for item in bindings):
            raise ValueError("typed field bindings are required")
        object.__setattr__(self, "field_bindings", bindings)


def validate_task_payload_provenance(
    task: object,
    manifest: TaskPayloadProvenanceManifest,
    *,
    now: datetime | None = None,
) -> DataClassification:
    """Validate exact task binding, complete field coverage and restrictive class.

    This is structural/receipt validation. It deliberately does not claim that
    the referenced evidence bytes were fetched; that guarantee belongs to the
    trusted attestor which issued the manifest.
    """
    try:
        if not isinstance(manifest, TaskPayloadProvenanceManifest):
            raise TaskPayloadProvenanceError("trusted intake returned no typed provenance manifest")
        payload = getattr(task, "input_payload", None)
        expected = (
            getattr(task, "task_id", None), getattr(task, "request_id", None),
            getattr(task, "role_id", None), getattr(task, "input_contract", None),
            getattr(task, "scope", None), canonical_payload_digest(payload),
        )
        actual = (
            manifest.task_id, manifest.request_id, manifest.role_id,
            manifest.input_contract, manifest.scope, manifest.payload_sha256,
        )
        if actual != expected:
            raise TaskPayloadProvenanceError("manifest does not match exact task, scope or payload")
        current = now or datetime.now(timezone.utc)
        if not isinstance(current, datetime) or current.tzinfo is None or current.utcoffset() is None:
            raise TaskPayloadProvenanceError("manifest validation clock must be timezone-aware")
        current = current.astimezone(timezone.utc)
        if not manifest.issued_at.astimezone(timezone.utc) <= current < manifest.expires_at.astimezone(timezone.utc):
            raise TaskPayloadProvenanceError("provenance manifest is not currently valid")

        required = set(payload_leaf_paths(payload))
        covered: set[str] = set()
        classes: list[DataClassification] = []
        for binding in manifest.field_bindings:
            if binding.payload_path not in required or binding.payload_path in covered:
                raise TaskPayloadProvenanceError("manifest contains an unknown or duplicate payload path")
            covered.add(binding.payload_path)
            if (
                binding.permitted_use != MODEL_PROCESSING_PURPOSE
                or binding.destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
                or binding.transfer_allowed is not True
            ):
                raise TaskPayloadProvenanceError("source policy does not authorize this model-processing destination")
            for evidence in binding.evidence:
                if evidence.integrity_verified_at.astimezone(timezone.utc) > current:
                    raise TaskPayloadProvenanceError("evidence integrity verification is from the future")
            classes.append(binding.classification)
        if covered != required:
            raise TaskPayloadProvenanceError("manifest does not cover every payload leaf")
        return max(classes, key=_RANK.__getitem__)
    except TaskPayloadProvenanceError:
        raise
    except (TaskPayloadClassificationError, TypeError, ValueError, AttributeError) as exc:
        raise TaskPayloadProvenanceError("trusted payload provenance could not be validated") from exc


class TaskPayloadProvenanceAttestor(Protocol):
    """Trusted intake adapter that reads exact D03 and Foundation evidence state."""

    def attest_task_payload(self, task: object) -> TaskPayloadProvenanceManifest:
        """Return a short-lived exact-task manifest or raise on any uncertainty."""
        ...


class ManifestTaskClassificationResolver:
    """Adapt trusted provenance manifests to TIA's existing classification port."""

    def __init__(self, attestor: TaskPayloadProvenanceAttestor, *, clock=None) -> None:
        if not callable(getattr(attestor, "attest_task_payload", None)):
            raise TypeError("trusted task payload provenance attestor is required")
        self._attestor = attestor
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def resolve(self, task: object) -> DataClassification:
        try:
            manifest = self._attestor.attest_task_payload(task)
            return validate_task_payload_provenance(
                task, manifest, now=self._clock(),
            )
        except TaskPayloadProvenanceError:
            raise
        except Exception as exc:
            raise TaskPayloadProvenanceError(
                "trusted task payload provenance attestation could not be established"
            ) from exc
