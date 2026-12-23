"""Per-field TIA intake provenance manifest contract.

D03 ResearchEvidence and its approved document-storage contract remain the
canonical owners of research evidence. This contract does not create a second
Foundation evidence master or duplicate source bytes. A trusted attestor must
read the exact D03 document object, verify its registered content hash and
scope, and bind the resulting integrity receipt to the exact D03 evidence row.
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
class D03EvidenceIntegrityReceipt:
    """Receipt from a trusted read-back of the canonical D03 evidence object."""

    evidence_id: str
    evidence_version: int
    project_id: str
    source_id: str
    source_version: int
    document_ref: str
    content_hash: str
    size_bytes: int
    scope: Scope
    storage_verifier_id: str
    policy_verification_ref: str
    transfer_authorization_ref: str
    purpose: str
    destination_class: str
    verification_ref: str
    verified_at: datetime

    def __post_init__(self) -> None:
        for name in (
            "evidence_id", "project_id", "source_id", "document_ref",
            "content_hash", "storage_verifier_id", "verification_ref",
            "policy_verification_ref", "transfer_authorization_ref",
            "purpose", "destination_class",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("evidence_version", "source_version", "size_bytes"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact D03/Foundation scope is required")
        if self.purpose != MODEL_PROCESSING_PURPOSE:
            raise ValueError("D03 receipt purpose must be model_processing")
        if self.destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION:
            raise ValueError("D03 receipt destination must be unpaid_external_model")
        if not isinstance(self.verified_at, datetime) or self.verified_at.tzinfo is None or self.verified_at.utcoffset() is None:
            raise ValueError("verified_at must be timezone-aware")


class D03EvidenceObjectReadBackVerifier(Protocol):
    """Trusted port that reads bytes from D03's canonical document storage."""

    def read_and_verify_evidence_object(
        self, evidence_id: str, *, evidence_version: int, project_id: str,
        source_id: str, source_version: int, document_ref: str,
        content_hash: str, scope: Scope, context: object,
        destination_class: str, correlation_id: str,
    ) -> D03EvidenceIntegrityReceipt:
        """Re-authorize and read the exact D03 evidence row/object or raise."""
        ...


@dataclass(frozen=True, slots=True)
class TaskPayloadEvidenceBinding:
    """One D03 ResearchEvidence row bound to its canonical stored document."""

    research_evidence_id: str
    document_ref: str
    content_hash: str
    project_id: str
    source_id: str
    source_version: int
    evidence_version: int
    integrity_receipt: D03EvidenceIntegrityReceipt

    def __post_init__(self) -> None:
        for name in (
            "research_evidence_id", "document_ref", "content_hash",
            "project_id", "source_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("source_version", "evidence_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive D03 record version")
        if not isinstance(self.integrity_receipt, D03EvidenceIntegrityReceipt):
            raise ValueError("typed D03 evidence integrity receipt is required")
        receipt = self.integrity_receipt
        if (
            receipt.evidence_id != self.research_evidence_id
            or receipt.evidence_version != self.evidence_version
            or receipt.project_id != self.project_id
            or receipt.source_id != self.source_id
            or receipt.source_version != self.source_version
            or receipt.document_ref != self.document_ref
            or receipt.content_hash != self.content_hash
        ):
            raise ValueError("D03 integrity receipt must match the exact evidence, source, project, version, document and content hash")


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
            raise ValueError("each payload field requires typed D03 evidence bindings")
        ids = tuple(item.research_evidence_id for item in evidence)
        if len(set(ids)) != len(ids):
            raise ValueError("D03 evidence identities must be unique within a field binding")
        for item in evidence:
            if (item.source_id, item.source_version, item.project_id) != (
                self.source_id, self.source_version, self.project_id,
            ):
                raise ValueError("D03 evidence must match the exact source version and project")
            receipt = item.integrity_receipt
            if (
                receipt.policy_verification_ref != self.policy_verification_ref
                or receipt.transfer_authorization_ref != self.transfer_authorization_ref
                or receipt.purpose != self.permitted_use
                or receipt.destination_class != self.destination_class
            ):
                raise ValueError("D03 evidence receipts must share this exact field-level policy and transfer decision")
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

    This validates typed receipts, not the underlying bytes. Only the trusted
    D03 attestor may issue a receipt after exact scoped document read-back.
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
                receipt = evidence.integrity_receipt
                if receipt.scope != manifest.scope:
                    raise TaskPayloadProvenanceError("D03 evidence read-back scope does not match the task")
                verified_at = receipt.verified_at.astimezone(timezone.utc)
                issued_at = manifest.issued_at.astimezone(timezone.utc)
                if not issued_at <= verified_at <= current:
                    raise TaskPayloadProvenanceError(
                        "D03 evidence read-back receipt must be fresh within this manifest attestation window"
                    )
            classes.append(binding.classification)
        if covered != required:
            raise TaskPayloadProvenanceError("manifest does not cover every payload leaf")
        return max(classes, key=_RANK.__getitem__)
    except TaskPayloadProvenanceError:
        raise
    except (TaskPayloadClassificationError, TypeError, ValueError, AttributeError) as exc:
        raise TaskPayloadProvenanceError("trusted payload provenance could not be validated") from exc


class TaskPayloadProvenanceAttestor(Protocol):
    """Trusted D03 intake adapter that re-reads canonical evidence before attesting."""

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

    def _resolve(self, task: object, *, execution_context=None) -> DataClassification:
        try:
            if execution_context is None:
                manifest = self._attestor.attest_task_payload(task)
            else:
                manifest = self._attestor.attest_task_payload(
                    task, execution_context=execution_context,
                )
            return validate_task_payload_provenance(
                task, manifest, now=self._clock(),
            )
        except TaskPayloadProvenanceError:
            raise
        except Exception as exc:
            raise TaskPayloadProvenanceError(
                "trusted task payload provenance attestation could not be established"
            ) from exc

    def resolve(self, task: object) -> DataClassification:
        """Resolve only when the configured context provider supports task-only access."""
        return self._resolve(task)

    def resolve_for_execution(self, execution_context: object) -> DataClassification:
        """Resolve with the exact ephemeral Foundation-authenticated worker context."""
        task = getattr(execution_context, "task", None)
        if task is None:
            raise TaskPayloadProvenanceError("AgentExecutionContext is required for D03 provenance")
        return self._resolve(task, execution_context=execution_context)
