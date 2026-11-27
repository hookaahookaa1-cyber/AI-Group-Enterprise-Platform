"""Deterministic meeting lifecycle policy without transport or persistence."""

from __future__ import annotations

from dataclasses import replace

from .models import MeetingRecord, MeetingStatus, MeetingTransitionRecord


class MeetingTransitionError(ValueError):
    pass


class MeetingLifecyclePolicy:
    @staticmethod
    def _validate_actor(actor_id: str, occurred_at: str) -> None:
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise MeetingTransitionError("A trusted actor identity is required")
        if not isinstance(occurred_at, str) or not occurred_at.strip():
            raise MeetingTransitionError("A transition timestamp is required")

    @classmethod
    def start(cls, meeting: MeetingRecord, *, actor_id: str, occurred_at: str) -> MeetingRecord:
        cls._validate_actor(actor_id, occurred_at)
        if meeting.status != MeetingStatus.SCHEDULED:
            raise MeetingTransitionError("Only scheduled meetings can start")
        return cls._apply(meeting, MeetingStatus.IN_PROGRESS, actor_id, occurred_at, started_at=occurred_at)

    @classmethod
    def complete(
        cls, meeting: MeetingRecord, *, actor_id: str, occurred_at: str,
        minutes: str, task_refs: tuple[str, ...] = (), decision_refs: tuple[str, ...] = (),
    ) -> MeetingRecord:
        cls._validate_actor(actor_id, occurred_at)
        if meeting.status != MeetingStatus.IN_PROGRESS:
            raise MeetingTransitionError("Only in-progress meetings can be completed")
        if not isinstance(minutes, str) or not minutes.strip():
            raise MeetingTransitionError("Meeting minutes are required to complete a meeting")
        for name, refs in (("task_refs", task_refs), ("decision_refs", decision_refs)):
            if not isinstance(refs, tuple) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
                raise MeetingTransitionError(f"{name} must contain non-empty references")
            if len(set(refs)) != len(refs):
                raise MeetingTransitionError(f"{name} must not contain duplicate references")
        return cls._apply(
            meeting, MeetingStatus.COMPLETED, actor_id, occurred_at,
            completed_at=occurred_at, minutes=minutes.strip(),
            task_refs=task_refs, decision_refs=decision_refs,
        )

    @classmethod
    def cancel(cls, meeting: MeetingRecord, *, actor_id: str, occurred_at: str, reason: str) -> MeetingRecord:
        cls._validate_actor(actor_id, occurred_at)
        if meeting.status not in {MeetingStatus.SCHEDULED, MeetingStatus.IN_PROGRESS}:
            raise MeetingTransitionError("Only open meetings can be cancelled")
        if not isinstance(reason, str) or not reason.strip():
            raise MeetingTransitionError("A cancellation reason is required")
        return cls._apply(meeting, MeetingStatus.CANCELLED, actor_id, occurred_at, reason=reason.strip())

    @staticmethod
    def _apply(meeting, target, actor_id, occurred_at, reason="", **changes):
        entry = MeetingTransitionRecord(
            meeting_id=meeting.meeting_id,
            from_status=meeting.status,
            to_status=target,
            actor_id=actor_id,
            occurred_at=occurred_at,
            reason=reason,
        )
        return replace(
            meeting, status=target, version=meeting.version + 1,
            history=meeting.history + (entry,), **changes,
        )
