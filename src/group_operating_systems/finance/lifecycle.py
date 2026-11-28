"""Approval-gated finance control lifecycle; no external commitment execution."""

from __future__ import annotations

from dataclasses import replace
from group_operating_systems.jurisdiction import JurisdictionContextError

from .models import (
    FinanceControlRecord, FinanceRecordType, FinanceStatus, FinanceTransitionRecord,
)


class FinanceTransitionError(ValueError):
    pass


class FinanceControlPolicy:
    @staticmethod
    def submit_for_approval(
        record: FinanceControlRecord, *, actor_id: str, occurred_at: str,
        approval_request_id: str, evidence_refs: tuple[str, ...],
    ) -> FinanceControlRecord:
        if record.record_type == FinanceRecordType.COST_RECORD:
            raise FinanceTransitionError("Historical cost records do not use commitment approval workflow")
        if record.status != FinanceStatus.DRAFT:
            raise FinanceTransitionError("Only draft finance requests can be submitted")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise FinanceTransitionError("An actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise FinanceTransitionError("A submission timestamp is required")
        if not isinstance(approval_request_id, str) or not approval_request_id.strip():
            raise FinanceTransitionError("A governed approval request reference is required")
        if not isinstance(evidence_refs, tuple) or not evidence_refs or any(
            not isinstance(ref, str) or not ref.strip() for ref in evidence_refs
        ):
            raise FinanceTransitionError("Evidence references are required")
        if len(set(evidence_refs)) != len(evidence_refs):
            raise FinanceTransitionError("Evidence references must be unique")
        entry = FinanceTransitionRecord(
            record_id=record.record_id, from_status=record.status,
            to_status=FinanceStatus.PENDING_APPROVAL, actor_id=actor_id,
            occurred_at=occurred_at, approval_request_id=approval_request_id,
        )
        return replace(
            record, status=FinanceStatus.PENDING_APPROVAL,
            approval_request_id=approval_request_id, evidence_refs=evidence_refs,
            version=record.version + 1, history=record.history + (entry,),
        )

    @staticmethod
    def record_approval(
        record: FinanceControlRecord, *, actor_id: str, occurred_at: str,
        approval_request_id: str, approval_verified: bool,
    ) -> FinanceControlRecord:
        if record.status != FinanceStatus.PENDING_APPROVAL:
            raise FinanceTransitionError("Only pending finance requests can be approved")
        if not isinstance(approval_verified, bool) or not approval_verified:
            raise FinanceTransitionError("A separately verified Foundation approval is required")
        try:
            record.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise FinanceTransitionError("Cross-border jurisdiction review must be completed before finance approval") from exc
        if approval_request_id != record.approval_request_id:
            raise FinanceTransitionError("Approval reference does not match the submitted request")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise FinanceTransitionError("An actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise FinanceTransitionError("An approval timestamp is required")
        entry = FinanceTransitionRecord(
            record_id=record.record_id, from_status=record.status,
            to_status=FinanceStatus.APPROVED, actor_id=actor_id,
            occurred_at=occurred_at, approval_request_id=approval_request_id,
        )
        return replace(
            record, status=FinanceStatus.APPROVED,
            version=record.version + 1, history=record.history + (entry,),
        )

    @staticmethod
    def reject(
        record: FinanceControlRecord, *, actor_id: str, occurred_at: str, reason: str,
    ) -> FinanceControlRecord:
        if record.status != FinanceStatus.PENDING_APPROVAL:
            raise FinanceTransitionError("Only pending finance requests can be rejected")
        if not all(isinstance(value, str) and value.strip() for value in (actor_id, occurred_at, reason)):
            raise FinanceTransitionError("Actor, timestamp and rejection reason are required")
        entry = FinanceTransitionRecord(
            record_id=record.record_id, from_status=record.status,
            to_status=FinanceStatus.REJECTED, actor_id=actor_id,
            occurred_at=occurred_at, reason=reason.strip(),
            approval_request_id=record.approval_request_id,
        )
        return replace(
            record, status=FinanceStatus.REJECTED,
            version=record.version + 1, history=record.history + (entry,),
        )

    @staticmethod
    def record_historical_cost(
        record: FinanceControlRecord, *, actor_id: str, occurred_at: str,
        evidence_refs: tuple[str, ...],
    ) -> FinanceControlRecord:
        if record.record_type != FinanceRecordType.COST_RECORD or record.status != FinanceStatus.DRAFT:
            raise FinanceTransitionError("Only draft historical cost records can be recorded")
        if not isinstance(actor_id, str) or not actor_id.strip() or not isinstance(occurred_at, str) or not occurred_at.strip():
            raise FinanceTransitionError("Actor identity and timestamp are required")
        if not isinstance(evidence_refs, tuple) or not evidence_refs or any(
            not isinstance(ref, str) or not ref.strip() for ref in evidence_refs
        ):
            raise FinanceTransitionError("Cost records require source/evidence references")
        entry = FinanceTransitionRecord(
            record_id=record.record_id, from_status=record.status,
            to_status=FinanceStatus.RECORDED, actor_id=actor_id,
            occurred_at=occurred_at,
        )
        return replace(
            record, status=FinanceStatus.RECORDED, evidence_refs=evidence_refs,
            version=record.version + 1, history=record.history + (entry,),
        )
