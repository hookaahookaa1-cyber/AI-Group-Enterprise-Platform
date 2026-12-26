"""Trusted Intake-to-agent-task provenance plan construction.

This module does not infer field provenance from task text. A trusted Intake
boundary must provide explicit payload-path -> hypothesis -> TIA evidence ->
D03 evidence mappings, plus current approved D03 source metadata.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from group_foundation.models import Scope
from tia.intake.models import IntakeSignalStatus, TIAIntakeSignal
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    D03SourcePolicyVerificationReceipt,
    ResearchSourceMetadata,
)
from tia.research_integration.intake_evidence import IntakeSignalProvenancePacket

from .contracts import AgentTaskEnvelope
from .model_routing import DataClassification
from .task_payload_classification import canonical_payload_digest, payload_leaf_paths
from .task_payload_provenance_attestor import (
    TaskPayloadEvidencePlan,
    TaskPayloadFieldPlan,
    TaskPayloadProvenancePlan,
)

TIA_INTAKE_MAPPING_POLICY_PURPOSE = TIA_INTAKE_MAPPING_POLICY_PURPOSE
TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID = TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID
TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION = "1"

class IntakeTaskPayloadPlanError(ValueError):
    """Trusted Intake records cannot establish a complete exact-task D03 plan."""


@dataclass(frozen=True, slots=True)
class IntakeTaskPayloadFieldMapping:
    """Explicit trusted Intake mapping for one task payload leaf."""

    payload_path: str
    hypothesis_id: str
    tia_evidence_ids: tuple[str, ...]
    d03_evidence_ids: tuple[str, ...]
    classification: DataClassification

    def __post_init__(self) -> None:
        for name in ("payload_path", "hypothesis_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("tia_evidence_ids", "d03_evidence_ids"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or not values:
                raise ValueError(f"{name} must be a non-empty tuple")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} must contain non-empty references")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must contain unique references")
        if not isinstance(self.classification, DataClassification):
            raise ValueError("classification must be a trusted DataClassification value")


@dataclass(frozen=True, slots=True)
class IntakePayloadFieldMappingProposal:
    """Caller proposal contains provenance selectors only; classification is never caller supplied."""

    payload_path: str
    hypothesis_id: str
    tia_evidence_ids: tuple[str, ...]
    d03_evidence_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("payload_path", "hypothesis_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("tia_evidence_ids", "d03_evidence_ids"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or not values:
                raise ValueError(f"{name} must be a non-empty tuple")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} must contain non-empty references")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must contain unique references")


@dataclass(frozen=True, slots=True)
class IntakePayloadMappingSetMetadata:
    mapping_set_id: str
    mapping_set_version: int
    signal_id: str
    request_id: str
    scope: Scope
    parent_signal_version: int
    parent_request_version: int
    payload_sha256: str
    mapping_set_digest: str
    classification_policy_id: str
    classification_policy_version: str
    source_policy_receipt_refs: tuple[str, ...]
    source_policy_receipts_digest: str
    audit_delivery_state: str
    created_by: str
    principal_id: str
    created_at: datetime
    idempotency_key_digest: str
    predecessor_mapping_set_id: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "mapping_set_id", "signal_id", "request_id", "classification_policy_id",
            "classification_policy_version", "created_by", "principal_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("mapping_set_version", "parent_signal_version", "parent_request_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Group/Company/Business scope is required")
        for name in ("payload_sha256", "mapping_set_digest", "source_policy_receipts_digest", "idempotency_key_digest"):
            value = getattr(self, name)
            if (
                not isinstance(value, str) or len(value) != 64
                or any(char not in "0123456789abcdef" for char in value)
            ):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if not isinstance(self.source_policy_receipt_refs, tuple) or not self.source_policy_receipt_refs:
            raise ValueError("source policy receipt references are required")
        if any(not isinstance(item, str) or not item.strip() for item in self.source_policy_receipt_refs):
            raise ValueError("source policy receipt references must be non-empty")
        if len(set(self.source_policy_receipt_refs)) != len(self.source_policy_receipt_refs):
            raise ValueError("source policy receipt references must be unique")
        if self.audit_delivery_state not in {"PENDING", "DELIVERED", "UNKNOWN", "QUARANTINED"}:
            raise ValueError("unsupported audit delivery state")
        if not isinstance(self.created_at, datetime) or self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")
        if self.predecessor_mapping_set_id is not None and (
            not isinstance(self.predecessor_mapping_set_id, str) or not self.predecessor_mapping_set_id.strip()
        ):
            raise ValueError("predecessor mapping set ID must be non-empty when supplied")


@dataclass(frozen=True, slots=True)
class VerifiedIntakePayloadMappingSet:
    metadata: IntakePayloadMappingSetMetadata
    field_mappings: tuple[IntakeTaskPayloadFieldMapping, ...]
    source_policy_receipts: tuple[D03SourcePolicyVerificationReceipt, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.metadata, IntakePayloadMappingSetMetadata):
            raise ValueError("typed mapping-set metadata is required")
        if self.metadata.audit_delivery_state != "DELIVERED":
            raise ValueError("only DELIVERED mapping sets may be consumed by an Intake task host")
        if not isinstance(self.field_mappings, tuple) or not self.field_mappings or any(
            not isinstance(item, IntakeTaskPayloadFieldMapping) for item in self.field_mappings
        ):
            raise ValueError("typed immutable field mappings are required")
        if not isinstance(self.source_policy_receipts, tuple) or not self.source_policy_receipts or any(
            not isinstance(item, D03SourcePolicyVerificationReceipt) for item in self.source_policy_receipts
        ):
            raise ValueError("trusted D03 source-policy receipts are required")
        receipt_refs = tuple(sorted(item.verification_ref for item in self.source_policy_receipts))
        if receipt_refs != tuple(sorted(self.metadata.source_policy_receipt_refs)):
            raise ValueError("source-policy receipts do not match the immutable mapping-set references")
        if source_policy_receipts_digest(self.source_policy_receipts) != self.metadata.source_policy_receipts_digest:
            raise ValueError("source-policy receipt digest does not match immutable receipt content")
        if any(item.classification is not DataClassification.BUSINESS_CONFIDENTIAL for item in self.field_mappings):
            raise ValueError("WP-3 Intake mapping fields must remain BUSINESS_CONFIDENTIAL")
        if intake_payload_mapping_set_digest(
            metadata=self.metadata,
            field_mappings=self.field_mappings,
            source_policy_receipts=self.source_policy_receipts,
        ) != self.metadata.mapping_set_digest:
            raise ValueError("mapping-set digest does not match its immutable records")


def source_policy_receipts_digest(
    receipts: tuple[D03SourcePolicyVerificationReceipt, ...],
) -> str:
    if not isinstance(receipts, tuple) or not receipts or any(
        not isinstance(item, D03SourcePolicyVerificationReceipt) for item in receipts
    ):
        raise ValueError("typed D03 source-policy receipts are required")
    canonical = json.dumps(
        [item.to_dict() for item in sorted(receipts, key=lambda value: value.verification_ref)],
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return sha256(canonical.encode("utf-8")).hexdigest()


def intake_payload_mapping_set_digest(
    *,
    metadata: IntakePayloadMappingSetMetadata,
    field_mappings: tuple[IntakeTaskPayloadFieldMapping, ...],
    source_policy_receipts: tuple[D03SourcePolicyVerificationReceipt, ...],
) -> str:
    fields = [{
        "payload_path": item.payload_path,
        "hypothesis_id": item.hypothesis_id,
        "tia_evidence_ids": list(item.tia_evidence_ids),
        "d03_evidence_ids": sorted(item.d03_evidence_ids),
        "classification": item.classification.value,
    } for item in sorted(field_mappings, key=lambda value: value.payload_path)]
    material = {
        "schema": "tia.intake.payload_mapping_set.v1",
        "mapping_set_id": metadata.mapping_set_id,
        "mapping_set_version": metadata.mapping_set_version,
        "predecessor_mapping_set_id": metadata.predecessor_mapping_set_id,
        "signal_id": metadata.signal_id,
        "request_id": metadata.request_id,
        "scope": {
            "group_id": metadata.scope.group_id,
            "company_id": metadata.scope.company_id,
            "business_id": metadata.scope.business_id,
        },
        "parent_signal_version": metadata.parent_signal_version,
        "parent_request_version": metadata.parent_request_version,
        "payload_sha256": metadata.payload_sha256,
        "classification_policy_id": metadata.classification_policy_id,
        "classification_policy_version": metadata.classification_policy_version,
        "source_policy_receipts_digest": source_policy_receipts_digest(source_policy_receipts),
        "created_by": metadata.created_by,
        "principal_id": metadata.principal_id,
        "idempotency_key_digest": metadata.idempotency_key_digest,
        "fields": fields,
    }
    canonical = json.dumps(material, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def build_intake_task_payload_provenance_plan(
    *,
    task: AgentTaskEnvelope,
    signal: TIAIntakeSignal,
    provenance_packet: IntakeSignalProvenancePacket,
    mapping_set: VerifiedIntakePayloadMappingSet,
    approved_sources: tuple[ResearchSourceMetadata, ...],
    issued_at: datetime | None = None,
    maximum_lifetime: timedelta = timedelta(minutes=5),
) -> TaskPayloadProvenancePlan:
    """Build a bounded plan from exact trusted Intake and D03 records.

    The caller must obtain the signal, provenance packet, and approved source
    metadata through authenticated application services. This function is a
    validator/mapper only; it does not make caller-supplied records trusted.
    """
    if not isinstance(task, AgentTaskEnvelope):
        raise IntakeTaskPayloadPlanError("exact TIA AgentTaskEnvelope is required")
    if not isinstance(signal, TIAIntakeSignal):
        raise IntakeTaskPayloadPlanError("trusted TIAIntakeSignal is required")
    if not isinstance(provenance_packet, IntakeSignalProvenancePacket):
        raise IntakeTaskPayloadPlanError("complete D03 intake provenance packet is required")
    if signal.status not in {IntakeSignalStatus.RESEARCH, IntakeSignalStatus.EVIDENCE_REVIEW}:
        raise IntakeTaskPayloadPlanError("Intake signal must be in RESEARCH or EVIDENCE_REVIEW")
    if signal.scope != task.scope or provenance_packet.signal_id != signal.signal_id:
        raise IntakeTaskPayloadPlanError("task, Intake signal and D03 packet identities/scopes must match")
    if not provenance_packet.project_id or not provenance_packet.project_id.strip():
        raise IntakeTaskPayloadPlanError("exact D03 project identity is required")
    policy = task.execution_policy
    if (
        policy is None
        or task.role_id not in policy.allowed_role_ids
        or not policy.primary_worker_id.strip()
    ):
        raise IntakeTaskPayloadPlanError("task requires an explicit worker-bound execution policy")
    if not isinstance(mapping_set, VerifiedIntakePayloadMappingSet):
        raise IntakeTaskPayloadPlanError("an exact DELIVERED immutable Intake mapping set is required")
    metadata = mapping_set.metadata
    field_mappings = mapping_set.field_mappings
    if (
        metadata.signal_id != signal.signal_id
        or metadata.request_id != task.request_id
        or metadata.scope != signal.scope
        or metadata.scope != task.scope
        or metadata.parent_signal_version != signal.version
        or metadata.payload_sha256 != canonical_payload_digest(task.input_payload)
        or metadata.classification_policy_id != "DEC-TIA-WP2-WP3-CLASSIFICATION-001"
        or metadata.classification_policy_version != "1"
    ):
        raise IntakeTaskPayloadPlanError("mapping set is stale or does not bind the exact task, request, signal, scope and policy")
    if any(item.classification is not DataClassification.BUSINESS_CONFIDENTIAL for item in field_mappings):
        raise IntakeTaskPayloadPlanError("WP-3 Intake mapping fields must remain BUSINESS_CONFIDENTIAL")
    if source_policy_receipts_digest(mapping_set.source_policy_receipts) != metadata.source_policy_receipts_digest:
        raise IntakeTaskPayloadPlanError("D03 source-policy receipt digest does not match the immutable mapping set")
    if not isinstance(approved_sources, tuple) or any(
        not isinstance(item, ResearchSourceMetadata) for item in approved_sources
    ):
        raise IntakeTaskPayloadPlanError("D03 approved source metadata tuple is required")
    if (
        not isinstance(maximum_lifetime, timedelta)
        or maximum_lifetime <= timedelta(0)
        or maximum_lifetime > timedelta(minutes=5)
    ):
        raise IntakeTaskPayloadPlanError("plan lifetime must be positive and no longer than five minutes")

    now = issued_at or datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise IntakeTaskPayloadPlanError("plan issuance timestamp must be timezone-aware")

    leaves = set(payload_leaf_paths(task.input_payload))
    mapped_paths = tuple(item.payload_path for item in field_mappings)
    if len(set(mapped_paths)) != len(mapped_paths) or set(mapped_paths) != leaves:
        raise IntakeTaskPayloadPlanError("Intake mappings must cover every payload leaf exactly once")

    hypotheses = {item.hypothesis_id: item for item in signal.hypotheses}
    links = {item.tia_evidence_id: item for item in provenance_packet.source_links}
    sources = {item.source_id: item for item in approved_sources}
    if len(sources) != len(approved_sources):
        raise IntakeTaskPayloadPlanError("D03 approved source metadata contains duplicate source IDs")
    receipt_by_source = {item.source_id: item for item in mapping_set.source_policy_receipts}
    if len(receipt_by_source) != len(mapping_set.source_policy_receipts) or set(receipt_by_source) != set(sources):
        raise IntakeTaskPayloadPlanError("trusted D03 source-policy receipts must exactly cover approved evidence sources")
    for source_id, source in sources.items():
        receipt = receipt_by_source[source_id]
        if not receipt.matches(
            source=source, purpose="tia.intake.payload_mapping.write", now=now,
        ):
            raise IntakeTaskPayloadPlanError("D03 source-policy receipt is stale or not bound to the exact approved source")

    field_plans: list[TaskPayloadFieldPlan] = []
    identity_material: list[dict[str, object]] = []
    for mapping in sorted(field_mappings, key=lambda item: item.payload_path):
        hypothesis = hypotheses.get(mapping.hypothesis_id)
        if hypothesis is None:
            raise IntakeTaskPayloadPlanError("payload mapping references an unknown Intake hypothesis")
        if not set(mapping.tia_evidence_ids).issubset(set(hypothesis.evidence_ids)):
            raise IntakeTaskPayloadPlanError("mapped TIA evidence is not attached to the exact hypothesis")
        if not set(mapping.tia_evidence_ids).issubset(set(signal.source_evidence_ids)):
            raise IntakeTaskPayloadPlanError("mapped TIA evidence is outside the exact Intake signal")
        selected_d03 = []
        for tia_evidence_id in mapping.tia_evidence_ids:
            link = links.get(tia_evidence_id)
            if link is None:
                raise IntakeTaskPayloadPlanError("mapped TIA evidence has no exact D03 source link")
            linked_by_id = {item.evidence_id: item for item in link.d03_evidence}
            for d03_id in mapping.d03_evidence_ids:
                evidence = linked_by_id.get(d03_id)
                if evidence is not None and evidence not in selected_d03:
                    selected_d03.append(evidence)
        if {item.evidence_id for item in selected_d03} != set(mapping.d03_evidence_ids):
            raise IntakeTaskPayloadPlanError("selected D03 evidence is not linked to the mapped TIA evidence")
        if any(
            item.status is not D03EvidenceStatus.VERIFIED
            or item.scope != task.scope
            or item.project_id != provenance_packet.project_id
            for item in selected_d03
        ):
            raise IntakeTaskPayloadPlanError("only VERIFIED D03 evidence in the exact project/scope may be planned")
        source_ids = {item.source_id for item in selected_d03}
        if len(source_ids) != 1:
            raise IntakeTaskPayloadPlanError("one payload leaf must bind to one exact D03 source")
        source_id = next(iter(source_ids))
        source = sources.get(source_id)
        if (
            source is None
            or source.status != "approved"
            or source.scope != task.scope
        ):
            raise IntakeTaskPayloadPlanError("exact current approved D03 source metadata is required")
        if any(item.source_id != source_id for item in selected_d03):
            raise IntakeTaskPayloadPlanError("D03 evidence source identity mismatch")
        evidence_plans = tuple(sorted((
            TaskPayloadEvidencePlan(
                evidence_id=item.evidence_id,
                evidence_version=item.version,
                document_ref=item.document_ref,
                content_hash=item.content_hash,
            )
            for item in selected_d03
        ), key=lambda item: item.evidence_id))
        field_plans.append(TaskPayloadFieldPlan(
            payload_path=mapping.payload_path,
            source_id=source_id,
            source_version=source.source_version,
            project_id=provenance_packet.project_id,
            evidence=evidence_plans,
            classification=mapping.classification,
        ))
        identity_material.append({
            "payload_path": mapping.payload_path,
            "hypothesis_id": mapping.hypothesis_id,
            "tia_evidence_ids": list(mapping.tia_evidence_ids),
            "d03_evidence_ids": sorted(mapping.d03_evidence_ids),
            "source_id": source_id,
            "source_version": source.source_version,
            "evidence": [
                {
                    "evidence_id": item.evidence_id,
                    "evidence_version": item.version,
                    "document_ref": item.document_ref,
                    "content_hash": item.content_hash,
                }
                for item in sorted(selected_d03, key=lambda value: value.evidence_id)
            ],
            "classification": mapping.classification.value,
        })

    payload_digest = canonical_payload_digest(task.input_payload)
    plan_material = {
        "task_id": task.task_id,
        "request_id": task.request_id,
        "role_id": task.role_id,
        "input_contract": task.input_contract,
        "scope": {
            "group_id": task.scope.group_id,
            "company_id": task.scope.company_id,
            "business_id": task.scope.business_id,
        },
        "payload_sha256": payload_digest,
        "signal_id": signal.signal_id,
        "signal_version": signal.version,
        "project_id": provenance_packet.project_id,
        "mapping_set": {
            "mapping_set_id": metadata.mapping_set_id,
            "mapping_set_version": metadata.mapping_set_version,
            "mapping_set_digest": metadata.mapping_set_digest,
            "parent_signal_version": metadata.parent_signal_version,
            "parent_request_version": metadata.parent_request_version,
            "classification_policy_id": metadata.classification_policy_id,
            "classification_policy_version": metadata.classification_policy_version,
            "source_policy_receipts_digest": metadata.source_policy_receipts_digest,
        },
        "fields": identity_material,
    }
    canonical = json.dumps(plan_material, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    plan_ref = "tia-intake-plan:" + sha256(canonical.encode("utf-8")).hexdigest()
    return TaskPayloadProvenancePlan(
        plan_ref=plan_ref,
        planner_id="tia-trusted-intake-plan-builder-v2",
        task_id=task.task_id,
        request_id=task.request_id,
        role_id=task.role_id,
        input_contract=task.input_contract,
        scope=task.scope,
        payload_sha256=payload_digest,
        issued_at=now,
        expires_at=now + maximum_lifetime,
        field_plans=tuple(field_plans),
        mapping_set_id=metadata.mapping_set_id,
        mapping_set_version=metadata.mapping_set_version,
        mapping_set_digest=metadata.mapping_set_digest,
        parent_signal_version=metadata.parent_signal_version,
        parent_request_version=metadata.parent_request_version,
        classification_policy_id=metadata.classification_policy_id,
        classification_policy_version=metadata.classification_policy_version,
        source_policy_receipts_digest=metadata.source_policy_receipts_digest,
    )
