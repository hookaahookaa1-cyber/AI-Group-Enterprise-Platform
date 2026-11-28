"""Lifecycle rules for knowledge metadata without storing document content."""

from __future__ import annotations

from dataclasses import replace

from .models import KnowledgeRecord, KnowledgeStatus, KnowledgeTransitionRecord


class KnowledgeTransitionError(ValueError):
    pass


class KnowledgeLifecyclePolicy:
    @staticmethod
    def review(
        record: KnowledgeRecord, *, reviewer_id: str, occurred_at: str,
        evidence_refs: tuple[str, ...] | None = None,
    ) -> KnowledgeRecord:
        if record.status != KnowledgeStatus.DRAFT:
            raise KnowledgeTransitionError("Only draft knowledge records can be reviewed")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip():
            raise KnowledgeTransitionError("A reviewer identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise KnowledgeTransitionError("A review timestamp is required")
        refs = record.evidence_refs if evidence_refs is None else evidence_refs
        if not isinstance(refs, tuple) or not refs or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise KnowledgeTransitionError("At least one evidence reference is required for review")
        if len(set(refs)) != len(refs):
            raise KnowledgeTransitionError("Evidence references must be unique")
        entry = KnowledgeTransitionRecord(
            record_id=record.record_id,
            from_status=record.status,
            to_status=KnowledgeStatus.REVIEWED,
            actor_id=reviewer_id,
            occurred_at=occurred_at,
            evidence_refs=refs,
        )
        return replace(
            record, status=KnowledgeStatus.REVIEWED, evidence_refs=refs,
            reviewed_by=reviewer_id, reviewed_at=occurred_at,
            version=record.version + 1, history=record.history + (entry,),
        )

    @staticmethod
    def supersede(
        record: KnowledgeRecord, *, actor_id: str, occurred_at: str,
        replacement_record_id: str, reason: str,
    ) -> KnowledgeRecord:
        if record.status not in {KnowledgeStatus.REVIEWED, KnowledgeStatus.PUBLISHED}:
            raise KnowledgeTransitionError("Only reviewed or published records can be superseded")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise KnowledgeTransitionError("An actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise KnowledgeTransitionError("A transition timestamp is required")
        if not isinstance(replacement_record_id, str) or not replacement_record_id.strip():
            raise KnowledgeTransitionError("A replacement record reference is required")
        if replacement_record_id == record.record_id:
            raise KnowledgeTransitionError("A record cannot supersede itself")
        if not isinstance(reason, str) or not reason.strip():
            raise KnowledgeTransitionError("A supersession reason is required")
        entry = KnowledgeTransitionRecord(
            record_id=record.record_id,
            from_status=record.status,
            to_status=KnowledgeStatus.SUPERSEDED,
            actor_id=actor_id,
            occurred_at=occurred_at,
            reason=reason.strip(),
        )
        return replace(
            record, status=KnowledgeStatus.SUPERSEDED,
            replacement_record_id=replacement_record_id,
            version=record.version + 1, history=record.history + (entry,),
        )

    @staticmethod
    def archive(
        record: KnowledgeRecord, *, actor_id: str, occurred_at: str, reason: str,
    ) -> KnowledgeRecord:
        if record.status == KnowledgeStatus.ARCHIVED:
            raise KnowledgeTransitionError("Knowledge record is already archived")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise KnowledgeTransitionError("An actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise KnowledgeTransitionError("A transition timestamp is required")
        if not isinstance(reason, str) or not reason.strip():
            raise KnowledgeTransitionError("An archive reason is required")
        entry = KnowledgeTransitionRecord(
            record_id=record.record_id,
            from_status=record.status,
            to_status=KnowledgeStatus.ARCHIVED,
            actor_id=actor_id,
            occurred_at=occurred_at,
            reason=reason.strip(),
        )
        return replace(
            record, status=KnowledgeStatus.ARCHIVED,
            version=record.version + 1, history=record.history + (entry,),
        )

    @staticmethod
    def publish(
        record: KnowledgeRecord, *, actor_id: str, occurred_at: str, approval_ref: str,
    ) -> KnowledgeRecord:
        if record.status != KnowledgeStatus.REVIEWED:
            raise KnowledgeTransitionError("Only independently reviewed knowledge can be published")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise KnowledgeTransitionError("An actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise KnowledgeTransitionError("A publication timestamp is required")
        if not isinstance(approval_ref, str) or not approval_ref.strip():
            raise KnowledgeTransitionError("Owner approval evidence is required")
        entry = KnowledgeTransitionRecord(
            record_id=record.record_id,
            from_status=record.status,
            to_status=KnowledgeStatus.PUBLISHED,
            actor_id=actor_id,
            occurred_at=occurred_at,
            evidence_refs=(approval_ref,),
        )
        return replace(
            record, status=KnowledgeStatus.PUBLISHED, approval_ref=approval_ref,
            published_at=occurred_at, version=record.version + 1,
            history=record.history + (entry,),
        )
