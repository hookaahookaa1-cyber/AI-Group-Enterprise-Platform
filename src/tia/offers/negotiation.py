"""Non-binding TIA negotiation proposals and immutable event history.

This module models trade-domain negotiation semantics only. It deliberately does
not send messages, accept contracts, persist records, or mutate supplier quotes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from group_foundation.models import Scope

from .revisions import OfferRevision


class NegotiationPartyRole(str, Enum):
    BUYER = "buyer"
    TIA = "tia"
    SUPPLIER = "supplier"


class NegotiationEventType(str, Enum):
    PROPOSAL_CREATED = "proposal_created"
    PROPOSAL_SUBMITTED = "proposal_submitted"
    CLARIFICATION_REQUESTED = "clarification_requested"
    CLARIFICATION_RESPONDED = "clarification_responded"
    PROPOSAL_COUNTERED = "proposal_countered"
    PROPOSAL_ACCEPTED_FOR_NEXT_STEP = "proposal_accepted_for_next_step"
    PROPOSAL_REJECTED = "proposal_rejected"
    PROPOSAL_WITHDRAWN = "proposal_withdrawn"


class NegotiationProposalState(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    AWAITING_CLARIFICATION = "awaiting_clarification"
    COUNTERED = "countered"
    ACCEPTED_FOR_NEXT_STEP = "accepted_for_next_step"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


@dataclass(frozen=True, slots=True)
class NegotiationTerm:
    """One proposed commercial term; interpretation remains with its authority."""

    key: str
    value: str
    unit: str = ""

    def __post_init__(self) -> None:
        for name in ("key", "value"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.unit, str):
            raise ValueError("unit must be a string")


@dataclass(frozen=True, slots=True)
class NegotiationProposal:
    """A non-binding counterproposal linked to one exact supplier quote revision."""

    proposal_id: str
    offer_id: str
    offer_revision_id: str
    request_id: str
    counterparty_id: str
    scope: Scope
    proposer_role: NegotiationPartyRole
    actor_id: str
    created_at: str
    terms: tuple[NegotiationTerm, ...]
    source_reference: str | None = None
    source_evidence_ids: tuple[str, ...] = ()
    responds_to_proposal_id: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "proposal_id", "offer_id", "offer_revision_id", "request_id",
            "counterparty_id", "actor_id", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        _require_timezone(self.created_at, "created_at")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id.strip():
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.proposer_role, NegotiationPartyRole):
            raise ValueError("proposer_role must be a NegotiationPartyRole")
        if not isinstance(self.terms, tuple) or not self.terms:
            raise ValueError("terms must be a non-empty immutable tuple")
        if any(not isinstance(item, NegotiationTerm) for item in self.terms):
            raise ValueError("terms must contain NegotiationTerm records")
        keys = [item.key.casefold() for item in self.terms]
        if len(keys) != len(set(keys)):
            raise ValueError("proposal term keys must be unique")
        if not isinstance(self.source_evidence_ids, tuple):
            raise ValueError("source_evidence_ids must be an immutable tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.source_evidence_ids):
            raise ValueError("source_evidence_ids entries must be non-empty")
        if len(set(self.source_evidence_ids)) != len(self.source_evidence_ids):
            raise ValueError("source_evidence_ids must be unique")
        if self.source_reference is not None and (
            not isinstance(self.source_reference, str) or not self.source_reference.strip()
        ):
            raise ValueError("source_reference cannot be blank")
        if self.responds_to_proposal_id is not None and (
            not isinstance(self.responds_to_proposal_id, str)
            or not self.responds_to_proposal_id.strip()
            or self.responds_to_proposal_id == self.proposal_id
        ):
            raise ValueError("responds_to_proposal_id must identify another proposal")


@dataclass(frozen=True, slots=True)
class NegotiationEvent:
    """Append-only negotiation action; event text is not a legal acceptance."""

    event_id: str
    event_number: int
    proposal_id: str
    offer_revision_id: str
    event_type: NegotiationEventType
    actor_id: str
    occurred_at: str
    previous_event_id: str | None = None
    related_proposal_id: str | None = None
    related_event_id: str | None = None
    note: str = ""
    evidence_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("event_id", "proposal_id", "offer_revision_id", "actor_id", "occurred_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        _require_timezone(self.occurred_at, "occurred_at")
        if isinstance(self.event_number, bool) or not isinstance(self.event_number, int) or self.event_number < 1:
            raise ValueError("event_number must be a positive integer")
        if not isinstance(self.event_type, NegotiationEventType):
            raise ValueError("event_type must be a NegotiationEventType")
        for name in ("previous_event_id", "related_proposal_id", "related_event_id"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} cannot be blank")
        if not isinstance(self.note, str):
            raise ValueError("note must be a string")
        if not isinstance(self.evidence_ids, tuple):
            raise ValueError("evidence_ids must be an immutable tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_ids):
            raise ValueError("evidence_ids entries must be non-empty")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")


@dataclass(frozen=True, slots=True)
class NegotiationTimeline:
    """Pure immutable aggregate for one exact OfferRevision negotiation context."""

    offer_revision: OfferRevision
    proposals: tuple[NegotiationProposal, ...] = ()
    events: tuple[NegotiationEvent, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.offer_revision, OfferRevision):
            raise ValueError("offer_revision must be an OfferRevision")
        if not isinstance(self.proposals, tuple) or not isinstance(self.events, tuple):
            raise ValueError("proposals and events must be immutable tuples")
        if any(not isinstance(item, NegotiationProposal) for item in self.proposals):
            raise ValueError("proposals must contain NegotiationProposal records")
        if any(not isinstance(item, NegotiationEvent) for item in self.events):
            raise ValueError("events must contain NegotiationEvent records")

        anchor = self.offer_revision
        proposal_by_id: dict[str, NegotiationProposal] = {}
        for proposal in self.proposals:
            if proposal.proposal_id in proposal_by_id:
                raise ValueError("proposal IDs must be unique within a timeline")
            if (
                proposal.offer_id != anchor.offer_id
                or proposal.offer_revision_id != anchor.revision_id
                or proposal.request_id != anchor.request_id
                or proposal.counterparty_id != anchor.counterparty_id
                or proposal.scope != anchor.scope
            ):
                raise ValueError("proposal must reference the exact offer revision identity and scope")
            if proposal.responds_to_proposal_id is not None and proposal.responds_to_proposal_id not in proposal_by_id:
                raise ValueError("responds_to_proposal_id must reference an earlier proposal in this timeline")
            proposal_by_id[proposal.proposal_id] = proposal

        event_ids: set[str] = set()
        state_by_proposal: dict[str, NegotiationProposalState] = {}
        pending_clarification: dict[str, str] = {}
        last_timestamp: datetime | None = None
        for expected_number, event in enumerate(self.events, start=1):
            if event.event_number != expected_number:
                raise ValueError("event numbers must be contiguous and ordered")
            if event.event_id in event_ids:
                raise ValueError("event IDs must be unique within a timeline")
            expected_previous = self.events[expected_number - 2].event_id if expected_number > 1 else None
            if event.previous_event_id != expected_previous:
                raise ValueError("each event must reference the immediately previous event")
            if event.offer_revision_id != anchor.revision_id:
                raise ValueError("event must reference the timeline's exact OfferRevision")
            proposal = proposal_by_id.get(event.proposal_id)
            if proposal is None:
                raise ValueError("event proposal_id must reference a proposal in this timeline")
            occurred = _require_timezone(event.occurred_at, "occurred_at")
            if last_timestamp is not None and occurred < last_timestamp:
                raise ValueError("event timestamps must not move backwards")
            last_timestamp = occurred

            state = state_by_proposal.get(event.proposal_id)
            if event.event_type is NegotiationEventType.PROPOSAL_CREATED:
                if state is not None:
                    raise ValueError("a proposal can be created only once")
                state_by_proposal[event.proposal_id] = NegotiationProposalState.DRAFT
            elif state is None:
                raise ValueError("proposal must have a created event before other events")
            elif event.event_type is NegotiationEventType.PROPOSAL_SUBMITTED:
                _require_state(state, {NegotiationProposalState.DRAFT}, event.event_type)
                state_by_proposal[event.proposal_id] = NegotiationProposalState.SUBMITTED
            elif event.event_type is NegotiationEventType.CLARIFICATION_REQUESTED:
                _require_state(state, {NegotiationProposalState.SUBMITTED}, event.event_type)
                if event.related_event_id is not None or event.related_proposal_id is not None:
                    raise ValueError("clarification request cannot carry a related event or proposal")
                pending_clarification[event.proposal_id] = event.event_id
                state_by_proposal[event.proposal_id] = NegotiationProposalState.AWAITING_CLARIFICATION
            elif event.event_type is NegotiationEventType.CLARIFICATION_RESPONDED:
                _require_state(state, {NegotiationProposalState.AWAITING_CLARIFICATION}, event.event_type)
                if event.related_event_id != pending_clarification.get(event.proposal_id):
                    raise ValueError("clarification response must reference the outstanding clarification event")
                pending_clarification.pop(event.proposal_id, None)
                state_by_proposal[event.proposal_id] = NegotiationProposalState.SUBMITTED
            elif event.event_type is NegotiationEventType.PROPOSAL_COUNTERED:
                _require_state(state, {NegotiationProposalState.SUBMITTED}, event.event_type)
                if event.related_proposal_id is None:
                    raise ValueError("countered event must reference a linked counterproposal")
                counter = proposal_by_id.get(event.related_proposal_id)
                if counter is None or counter.responds_to_proposal_id != event.proposal_id:
                    raise ValueError("countered event must reference a linked counterproposal")
                state_by_proposal[event.proposal_id] = NegotiationProposalState.COUNTERED
            elif event.event_type is NegotiationEventType.PROPOSAL_ACCEPTED_FOR_NEXT_STEP:
                _require_state(state, {NegotiationProposalState.SUBMITTED}, event.event_type)
                state_by_proposal[event.proposal_id] = NegotiationProposalState.ACCEPTED_FOR_NEXT_STEP
            elif event.event_type is NegotiationEventType.PROPOSAL_REJECTED:
                _require_state(state, {NegotiationProposalState.SUBMITTED, NegotiationProposalState.AWAITING_CLARIFICATION}, event.event_type)
                state_by_proposal[event.proposal_id] = NegotiationProposalState.REJECTED
                pending_clarification.pop(event.proposal_id, None)
            elif event.event_type is NegotiationEventType.PROPOSAL_WITHDRAWN:
                _require_state(state, {NegotiationProposalState.DRAFT, NegotiationProposalState.SUBMITTED, NegotiationProposalState.AWAITING_CLARIFICATION}, event.event_type)
                state_by_proposal[event.proposal_id] = NegotiationProposalState.WITHDRAWN
                pending_clarification.pop(event.proposal_id, None)
            else:
                raise ValueError("unsupported negotiation event")
            event_ids.add(event.event_id)

        for proposal in self.proposals:
            if proposal.proposal_id not in state_by_proposal:
                raise ValueError("every proposal must have a PROPOSAL_CREATED event")

    def append_proposal(
        self,
        proposal: NegotiationProposal,
        created_event: NegotiationEvent,
    ) -> NegotiationTimeline:
        """Atomically add a proposal with its mandatory first lifecycle event."""
        if not isinstance(proposal, NegotiationProposal):
            raise TypeError("proposal must be a NegotiationProposal")
        if not isinstance(created_event, NegotiationEvent):
            raise TypeError("created_event must be a NegotiationEvent")
        if created_event.event_type is not NegotiationEventType.PROPOSAL_CREATED:
            raise ValueError("created_event must be PROPOSAL_CREATED")
        if created_event.proposal_id != proposal.proposal_id:
            raise ValueError("created_event must reference the new proposal")
        if created_event.offer_revision_id != proposal.offer_revision_id:
            raise ValueError("created_event must reference the proposal's exact offer revision")
        return NegotiationTimeline(
            self.offer_revision,
            self.proposals + (proposal,),
            self.events + (created_event,),
        )

    def append_event(self, event: NegotiationEvent) -> NegotiationTimeline:
        if not isinstance(event, NegotiationEvent):
            raise TypeError("event must be a NegotiationEvent")
        return NegotiationTimeline(self.offer_revision, self.proposals, self.events + (event,))

    def state_of(self, proposal_id: str) -> NegotiationProposalState:
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            raise ValueError("proposal_id is required")
        if proposal_id not in {item.proposal_id for item in self.proposals}:
            raise KeyError(proposal_id)
        state: NegotiationProposalState | None = None
        pending = False
        for event in self.events:
            if event.proposal_id != proposal_id:
                continue
            if event.event_type is NegotiationEventType.PROPOSAL_CREATED:
                state = NegotiationProposalState.DRAFT
            elif event.event_type is NegotiationEventType.PROPOSAL_SUBMITTED:
                state = NegotiationProposalState.SUBMITTED
            elif event.event_type is NegotiationEventType.CLARIFICATION_REQUESTED:
                state = NegotiationProposalState.AWAITING_CLARIFICATION
                pending = True
            elif event.event_type is NegotiationEventType.CLARIFICATION_RESPONDED:
                state = NegotiationProposalState.SUBMITTED
                pending = False
            elif event.event_type is NegotiationEventType.PROPOSAL_COUNTERED:
                state = NegotiationProposalState.COUNTERED
            elif event.event_type is NegotiationEventType.PROPOSAL_ACCEPTED_FOR_NEXT_STEP:
                state = NegotiationProposalState.ACCEPTED_FOR_NEXT_STEP
            elif event.event_type is NegotiationEventType.PROPOSAL_REJECTED:
                state = NegotiationProposalState.REJECTED
            elif event.event_type is NegotiationEventType.PROPOSAL_WITHDRAWN:
                state = NegotiationProposalState.WITHDRAWN
        if state is None:
            raise ValueError("proposal has no lifecycle events")
        return state


def _require_timezone(value: str, name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include a timezone")
    return parsed


def _require_state(
    current: NegotiationProposalState,
    allowed: set[NegotiationProposalState],
    event_type: NegotiationEventType,
) -> None:
    if current not in allowed:
        raise ValueError(f"invalid negotiation transition to {event_type.value} from {current.value}")
