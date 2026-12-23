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


def build_intake_task_payload_provenance_plan(
    *,
    task: AgentTaskEnvelope,
    signal: TIAIntakeSignal,
    provenance_packet: IntakeSignalProvenancePacket,
    field_mappings: tuple[IntakeTaskPayloadFieldMapping, ...],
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
    if not isinstance(field_mappings, tuple) or not field_mappings or any(
        not isinstance(item, IntakeTaskPayloadFieldMapping) for item in field_mappings
    ):
        raise IntakeTaskPayloadPlanError("typed trusted per-field Intake mappings are required")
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
        "fields": identity_material,
    }
    canonical = json.dumps(plan_material, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    plan_ref = "tia-intake-plan:" + sha256(canonical.encode("utf-8")).hexdigest()
    return TaskPayloadProvenancePlan(
        plan_ref=plan_ref,
        planner_id="tia-trusted-intake-plan-builder-v1",
        task_id=task.task_id,
        request_id=task.request_id,
        role_id=task.role_id,
        input_contract=task.input_contract,
        scope=task.scope,
        payload_sha256=payload_digest,
        issued_at=now,
        expires_at=now + maximum_lifetime,
        field_plans=tuple(field_plans),
    )
