"""Trusted Intake/D03 composition for exact per-field TIA provenance manifests.

The plan provider is an explicit trusted port: it must derive field-to-evidence
links and classifications from authenticated Intake records, not caller labels.
This attestor rebinds that plan to the immutable task payload and rechecks every
D03 evidence object and transfer decision before issuing a short-lived manifest.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, Protocol

from group_foundation.models import Scope

from .d03_evidence_readback import (
    D03EvidenceReadBackRequest,
    D03ResearchEvidenceReadBackAdapter,
)
from .model_routing import DataClassification
from .task_payload_classification import canonical_payload_digest, payload_leaf_paths
from .task_payload_provenance import (
    MODEL_PROCESSING_PURPOSE,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
    D03EvidenceIntegrityReceipt,
    TaskPayloadEvidenceBinding,
    TaskPayloadFieldBinding,
    TaskPayloadProvenanceError,
    TaskPayloadProvenanceManifest,
    ManifestTaskClassificationResolver,
    validate_task_payload_provenance,
)


@dataclass(frozen=True, slots=True)
class TaskPayloadEvidencePlan:
    """Exact D03 evidence record selected for one trusted Intake field."""

    evidence_id: str
    evidence_version: int
    document_ref: str
    content_hash: str

    def __post_init__(self) -> None:
        for name in ("evidence_id", "document_ref", "content_hash"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.evidence_version, bool) or not isinstance(self.evidence_version, int) or self.evidence_version < 1:
            raise ValueError("evidence_version must be a positive D03 record version")


@dataclass(frozen=True, slots=True)
class TaskPayloadFieldPlan:
    """Trusted Intake mapping from one payload leaf to one D03 source/project."""

    payload_path: str
    source_id: str
    source_version: int
    project_id: str
    evidence: tuple[TaskPayloadEvidencePlan, ...]
    classification: DataClassification

    def __post_init__(self) -> None:
        for name in ("payload_path", "source_id", "project_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive D03 source-record version")
        if not isinstance(self.classification, DataClassification):
            raise ValueError("field classification must be typed")
        evidence = tuple(self.evidence)
        if not evidence or any(not isinstance(item, TaskPayloadEvidencePlan) for item in evidence):
            raise ValueError("each payload leaf requires exact D03 evidence records")
        ids = tuple(item.evidence_id for item in evidence)
        if len(set(ids)) != len(ids):
            raise ValueError("D03 evidence IDs must be unique within a payload field")
        object.__setattr__(self, "evidence", evidence)


@dataclass(frozen=True, slots=True)
class TaskPayloadProvenancePlan:
    """Short-lived trusted Intake plan, not yet a verified D03 manifest."""

    plan_ref: str
    planner_id: str
    task_id: str
    request_id: str
    role_id: str
    input_contract: str
    scope: Scope
    payload_sha256: str
    issued_at: datetime
    expires_at: datetime
    field_plans: tuple[TaskPayloadFieldPlan, ...]
    mapping_set_id: str
    mapping_set_version: int
    mapping_set_digest: str
    parent_signal_version: int
    parent_request_version: int
    classification_policy_id: str
    classification_policy_version: str
    source_policy_receipts_digest: str

    def __post_init__(self) -> None:
        for name in ("plan_ref", "planner_id", "task_id", "request_id", "role_id", "input_contract"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Group/Company/Business scope is required")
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
            raise ValueError("plan expiry must follow issuance")
        for name in ("mapping_set_id", "classification_policy_id", "classification_policy_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("mapping_set_version", "parent_signal_version", "parent_request_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("mapping_set_digest", "source_policy_receipts_digest"):
            value = getattr(self, name)
            if (
                not isinstance(value, str) or len(value) != 64
                or any(char not in "0123456789abcdef" for char in value)
            ):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        plans = tuple(self.field_plans)
        if not plans or any(not isinstance(item, TaskPayloadFieldPlan) for item in plans):
            raise ValueError("typed per-field provenance plans are required")
        object.__setattr__(self, "field_plans", plans)


class TaskPayloadProvenancePlanProvider(Protocol):
    """Trusted Intake source for payload-leaf to D03 evidence mapping/classification."""

    def plan_task_payload(self, task: object) -> TaskPayloadProvenancePlan:
        """Return an exact-task plan from authenticated Intake provenance records."""
        ...


class TaskTrustedContextProvider(Protocol):
    """Resolve the authenticated Foundation context used for D03 re-authorization."""

    def context_for_task(self, task: object, *, execution_context=None) -> object:
        """Return a fresh TrustedRequestContext for the exact task worker/scope."""
        ...

    def close_context(self, context: object) -> None:
        """Close the temporary Foundation authentication session."""
        ...


class D03TaskPayloadProvenanceAttestor:
    """Build a manifest only after exact-task and D03 batch read-back verification."""

    def __init__(
        self,
        plan_provider: TaskPayloadProvenancePlanProvider,
        evidence_readback: D03ResearchEvidenceReadBackAdapter,
        context_provider: TaskTrustedContextProvider,
        *,
        attestor_id: str,
        clock: Callable[[], datetime] | None = None,
        maximum_manifest_lifetime: timedelta = timedelta(minutes=5),
    ) -> None:
        if not callable(getattr(plan_provider, "plan_task_payload", None)):
            raise TypeError("trusted Intake provenance plan provider is required")
        if not callable(getattr(evidence_readback, "read_and_verify_evidence_objects", None)):
            raise TypeError("D03 batch evidence read-back adapter is required")
        if (
            not callable(getattr(context_provider, "context_for_task", None))
            or not callable(getattr(context_provider, "close_context", None))
        ):
            raise TypeError("trusted task context provider with explicit session cleanup is required")
        if not isinstance(attestor_id, str) or not attestor_id.strip():
            raise ValueError("attestor_id is required")
        if (
            not isinstance(maximum_manifest_lifetime, timedelta)
            or maximum_manifest_lifetime <= timedelta(0)
            or maximum_manifest_lifetime > timedelta(minutes=5)
        ):
            raise ValueError("manifest lifetime must be positive and no greater than five minutes")
        self._plans = plan_provider
        self._readback = evidence_readback
        self._contexts = context_provider
        self._attestor_id = attestor_id
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._maximum_manifest_lifetime = maximum_manifest_lifetime

    def attest_task_payload(
        self, task: object, *, execution_context=None,
    ) -> TaskPayloadProvenanceManifest:
        try:
            plan = self._plans.plan_task_payload(task)
            if not isinstance(plan, TaskPayloadProvenancePlan):
                raise TaskPayloadProvenanceError("trusted Intake returned no typed provenance plan")
            payload = getattr(task, "input_payload", None)
            expected = (
                getattr(task, "task_id", None),
                getattr(task, "request_id", None),
                getattr(task, "role_id", None),
                getattr(task, "input_contract", None),
                getattr(task, "scope", None),
                canonical_payload_digest(payload),
            )
            actual = (
                plan.task_id, plan.request_id, plan.role_id,
                plan.input_contract, plan.scope, plan.payload_sha256,
            )
            if actual != expected:
                raise TaskPayloadProvenanceError("Intake plan does not match the exact task, scope or payload")
            now = self._clock()
            if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
                raise TaskPayloadProvenanceError("attestor clock must be timezone-aware")
            now = now.astimezone(timezone.utc)
            issued = plan.issued_at.astimezone(timezone.utc)
            expires = plan.expires_at.astimezone(timezone.utc)
            if (
                not issued <= now < expires
                or expires - issued > self._maximum_manifest_lifetime
            ):
                raise TaskPayloadProvenanceError("Intake provenance plan is stale or exceeds the manifest lifetime")
            required_paths = set(payload_leaf_paths(payload))
            planned_paths = tuple(item.payload_path for item in plan.field_plans)
            if len(set(planned_paths)) != len(planned_paths) or set(planned_paths) != required_paths:
                raise TaskPayloadProvenanceError("Intake plan must cover every payload leaf exactly once")
            context = self._contexts.context_for_task(
                task, execution_context=execution_context,
            )
            if context is None:
                raise TaskPayloadProvenanceError("trusted D03 actor context is unavailable")

            try:
                field_bindings = []
                task_correlation = getattr(task, "correlation_id", None)
                if not isinstance(task_correlation, str) or not task_correlation.strip():
                    raise TaskPayloadProvenanceError("exact task correlation ID is required")
                for index, field_plan in enumerate(plan.field_plans):
                    requests = tuple(
                        D03EvidenceReadBackRequest(
                            evidence_id=item.evidence_id,
                            evidence_version=item.evidence_version,
                            project_id=field_plan.project_id,
                            source_id=field_plan.source_id,
                            source_version=field_plan.source_version,
                            document_ref=item.document_ref,
                            content_hash=item.content_hash,
                        )
                        for item in field_plan.evidence
                    )
                    receipts = self._readback.read_and_verify_evidence_objects(
                        requests,
                        scope=plan.scope,
                        context=context,
                        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                        correlation_id=f"{task_correlation}:provenance:{plan.plan_ref}:{index}",
                    )
                    if len(receipts) != len(field_plan.evidence) or not receipts:
                        raise TaskPayloadProvenanceError("D03 did not return a complete evidence receipt set")
                    if any(not isinstance(item, D03EvidenceIntegrityReceipt) for item in receipts):
                        raise TaskPayloadProvenanceError("D03 returned an untyped evidence integrity receipt")
                    policy_refs = {item.policy_verification_ref for item in receipts}
                    transfer_refs = {item.transfer_authorization_ref for item in receipts}
                    if len(policy_refs) != 1 or len(transfer_refs) != 1:
                        raise TaskPayloadProvenanceError("D03 evidence set lacks one shared policy and transfer decision")
                    first_receipt = receipts[0]
                    evidence_bindings = tuple(
                        TaskPayloadEvidenceBinding(
                            research_evidence_id=planned.evidence_id,
                            document_ref=planned.document_ref,
                            content_hash=planned.content_hash,
                            project_id=field_plan.project_id,
                            source_id=field_plan.source_id,
                            source_version=field_plan.source_version,
                            evidence_version=planned.evidence_version,
                            integrity_receipt=receipt,
                        )
                        for planned, receipt in zip(field_plan.evidence, receipts)
                    )
                    field_bindings.append(TaskPayloadFieldBinding(
                        payload_path=field_plan.payload_path,
                        source_id=field_plan.source_id,
                        source_version=field_plan.source_version,
                        project_id=field_plan.project_id,
                        evidence=evidence_bindings,
                        policy_verification_ref=first_receipt.policy_verification_ref,
                        permitted_use=MODEL_PROCESSING_PURPOSE,
                        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                        transfer_authorization_ref=first_receipt.transfer_authorization_ref,
                        transfer_allowed=True,
                        classification=field_plan.classification,
                    ))
                manifest = TaskPayloadProvenanceManifest(
                    manifest_ref=plan.plan_ref,
                    attestor_id=self._attestor_id,
                    task_id=plan.task_id,
                    request_id=plan.request_id,
                    role_id=plan.role_id,
                    input_contract=plan.input_contract,
                    scope=plan.scope,
                    payload_sha256=plan.payload_sha256,
                    issued_at=plan.issued_at,
                    expires_at=plan.expires_at,
                    field_bindings=tuple(field_bindings),
                )
                validate_task_payload_provenance(task, manifest, now=now)
                return manifest
            finally:
                self._contexts.close_context(context)
        except TaskPayloadProvenanceError:
            raise
        except Exception as exc:
            raise TaskPayloadProvenanceError(
                "trusted Intake/D03 provenance attestation could not be established"
            ) from exc


def build_d03_task_payload_classification_resolver(
    *,
    plan_provider: TaskPayloadProvenancePlanProvider,
    context_provider: TaskTrustedContextProvider,
    research_application_service: object,
    attestor_id: str,
    clock: Callable[[], datetime] | None = None,
    maximum_manifest_lifetime: timedelta = timedelta(minutes=5),
) -> ManifestTaskClassificationResolver:
    """Compose the provider-neutral D03/Intake resolver for RoutedLLMRoleExecutor.

    The host must supply trusted Intake plan and Foundation context providers.
    The D03 application service must itself be configured with an approved
    byte-level storage reader. Missing dependencies fail at construction or
    fail closed during task resolution.
    """
    readback = D03ResearchEvidenceReadBackAdapter(research_application_service)
    attestor = D03TaskPayloadProvenanceAttestor(
        plan_provider,
        readback,
        context_provider,
        attestor_id=attestor_id,
        clock=clock,
        maximum_manifest_lifetime=maximum_manifest_lifetime,
    )
    return ManifestTaskClassificationResolver(attestor, clock=clock)
