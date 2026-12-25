"""Pure-domain tests for non-binding TIA negotiation proposals and events."""

import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from tia.offers import (
    NegotiationEvent,
    NegotiationEventType,
    NegotiationPartyRole,
    NegotiationProposal,
    NegotiationProposalState,
    NegotiationTerm,
    NegotiationTimeline,
    Offer,
    OfferQualitySpec,
    OfferRevision,
    OfferRevisionKind,
    OfferStatus,
)


def scope(business_id="BUS-TIA"):
    return Scope("GRP-001", "CO-001", business_id)


def revision():
    snapshot = Offer(
        offer_id="OFF-001", request_id="REQ-001", counterparty_id="CP-001",
        scope=scope(), source_reference="EMAIL-001", quoted_at="2026-12-20T10:00:00Z",
        price_per_tonne=Decimal("1250"), currency="USD",
        quantity_min_tonnes=Decimal("500"), quantity_max_tonnes=Decimal("1000"),
        incoterm_code="CIF", delivery_port="Alexandria",
        quality_specs=(OfferQualitySpec("grade", "premium", "commercial_grade"),),
        source_evidence_ids=("EV-001",), created_by="ACTOR-SUPPLIER",
        created_at="2026-12-20T10:01:00Z", version=4, status=OfferStatus.RECEIVED,
    )
    return OfferRevision(
        revision_id="REV-001", offer_id="OFF-001", revision_number=1,
        kind=OfferRevisionKind.INITIAL, scope=scope(), request_id="REQ-001",
        counterparty_id="CP-001", snapshot=snapshot, recorded_by="ACTOR-TIA",
        recorded_at="2026-12-20T10:05:00Z",
    )


def proposal(proposal_id="PROP-001", *, role=NegotiationPartyRole.BUYER,
             responds_to=None, offer_revision_id="REV-001", business_id="BUS-TIA"):
    return NegotiationProposal(
        proposal_id=proposal_id, offer_id="OFF-001",
        offer_revision_id=offer_revision_id, request_id="REQ-001",
        counterparty_id="CP-001", scope=scope(business_id), proposer_role=role,
        actor_id="ACTOR-001", created_at="2026-12-25T10:00:00Z",
        terms=(NegotiationTerm("price_per_tonne", "1200", "USD"),),
        source_reference="MANUAL-ENTRY", source_evidence_ids=("EV-002",),
        responds_to_proposal_id=responds_to,
    )


def event(event_id, number, proposal_id, event_type, *, previous=None,
          related_proposal=None, related_event=None, at=None):
    return NegotiationEvent(
        event_id=event_id, event_number=number, proposal_id=proposal_id,
        offer_revision_id="REV-001", event_type=event_type, actor_id="ACTOR-001",
        occurred_at=at or f"2026-12-25T10:{number:02d}:00Z",
        previous_event_id=previous, related_proposal_id=related_proposal,
        related_event_id=related_event,
    )


class NegotiationProposalTests(unittest.TestCase):
    def test_proposal_requires_exact_quote_revision_reference(self):
        self.assertEqual(proposal().offer_revision_id, "REV-001")

    def test_terms_are_required_and_unique(self):
        with self.assertRaisesRegex(ValueError, "non-empty"):
            replace(proposal(), terms=())
        with self.assertRaisesRegex(ValueError, "unique"):
            replace(proposal(), terms=(
                NegotiationTerm("Price", "1200"),
                NegotiationTerm("price", "1190"),
            ))

    def test_proposal_timestamp_requires_timezone(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            replace(proposal(), created_at="2026-12-25T10:00:00")

    def test_proposal_evidence_is_immutable_and_unique(self):
        with self.assertRaisesRegex(ValueError, "immutable tuple"):
            replace(proposal(), source_evidence_ids=["EV-002"])
        with self.assertRaisesRegex(ValueError, "unique"):
            replace(proposal(), source_evidence_ids=("EV-002", "EV-002"))

    def test_proposal_cannot_respond_to_itself(self):
        with self.assertRaisesRegex(ValueError, "another proposal"):
            replace(proposal(), responds_to_proposal_id="PROP-001")


class NegotiationTimelineTests(unittest.TestCase):
    def test_submit_clarify_respond_accept_for_next_step(self):
        first = proposal()
        timeline = NegotiationTimeline(revision()).append_proposal(
            first, event("EVT-1", 1, first.proposal_id, NegotiationEventType.PROPOSAL_CREATED)
        )
        timeline = timeline.append_event(event("EVT-2", 2, first.proposal_id, NegotiationEventType.PROPOSAL_SUBMITTED, previous="EVT-1"))
        timeline = timeline.append_event(event("EVT-3", 3, first.proposal_id, NegotiationEventType.CLARIFICATION_REQUESTED, previous="EVT-2"))
        timeline = timeline.append_event(event("EVT-4", 4, first.proposal_id, NegotiationEventType.CLARIFICATION_RESPONDED, previous="EVT-3", related_event="EVT-3"))
        timeline = timeline.append_event(event("EVT-5", 5, first.proposal_id, NegotiationEventType.PROPOSAL_ACCEPTED_FOR_NEXT_STEP, previous="EVT-4"))
        self.assertEqual(timeline.state_of(first.proposal_id), NegotiationProposalState.ACCEPTED_FOR_NEXT_STEP)
        self.assertEqual(len(timeline.events), 5)

    def test_counterproposal_is_separate_and_does_not_change_supplier_revision(self):
        first = proposal()
        counter = proposal("PROP-002", role=NegotiationPartyRole.SUPPLIER, responds_to="PROP-001")
        timeline = NegotiationTimeline(revision()).append_proposal(
            first, event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED)
        )
        timeline = timeline.append_event(event("EVT-2", 2, "PROP-001", NegotiationEventType.PROPOSAL_SUBMITTED, previous="EVT-1"))
        timeline = timeline.append_proposal(
            counter, event("EVT-3", 3, "PROP-002", NegotiationEventType.PROPOSAL_CREATED, previous="EVT-2")
        )
        timeline = timeline.append_event(event("EVT-4", 4, "PROP-001", NegotiationEventType.PROPOSAL_COUNTERED, previous="EVT-3", related_proposal="PROP-002"))
        self.assertEqual(timeline.state_of("PROP-001"), NegotiationProposalState.COUNTERED)
        self.assertEqual(timeline.state_of("PROP-002"), NegotiationProposalState.DRAFT)
        self.assertEqual(timeline.offer_revision.revision_id, "REV-001")

    def test_rejects_proposal_without_created_event(self):
        with self.assertRaisesRegex(ValueError, "created event"):
            NegotiationTimeline(
                revision(),
                (proposal(),),
                (event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_SUBMITTED),),
            )

    def test_rejects_duplicate_proposal_ids(self):
        first = proposal()
        timeline = NegotiationTimeline(revision()).append_proposal(
            first, event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED)
        )
        with self.assertRaisesRegex(ValueError, "unique"):
            timeline.append_proposal(
                proposal(), event("EVT-2", 2, "PROP-001", NegotiationEventType.PROPOSAL_CREATED, previous="EVT-1")
            )

    def test_rejects_cross_revision_or_scope_reference(self):
        timeline = NegotiationTimeline(revision())
        with self.assertRaisesRegex(ValueError, "exact offer revision"):
            timeline.append_proposal(proposal(offer_revision_id="REV-OTHER"), event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED))
        with self.assertRaisesRegex(ValueError, "exact offer revision"):
            timeline.append_proposal(proposal(business_id="BUS-OTHER"), event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED))

    def test_countered_event_requires_linked_counterproposal(self):
        timeline = NegotiationTimeline(revision()).append_proposal(
            proposal(), event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED)
        )
        timeline = timeline.append_event(event("EVT-2", 2, "PROP-001", NegotiationEventType.PROPOSAL_SUBMITTED, previous="EVT-1"))
        with self.assertRaisesRegex(ValueError, "linked counterproposal"):
            timeline.append_event(event("EVT-3", 3, "PROP-001", NegotiationEventType.PROPOSAL_COUNTERED, previous="EVT-2"))

    def test_clarification_response_must_reference_open_question_event(self):
        timeline = NegotiationTimeline(revision()).append_proposal(
            proposal(), event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED)
        )
        timeline = timeline.append_event(event("EVT-2", 2, "PROP-001", NegotiationEventType.PROPOSAL_SUBMITTED, previous="EVT-1"))
        timeline = timeline.append_event(event("EVT-3", 3, "PROP-001", NegotiationEventType.CLARIFICATION_REQUESTED, previous="EVT-2"))
        with self.assertRaisesRegex(ValueError, "outstanding clarification"):
            timeline.append_event(event("EVT-4", 4, "PROP-001", NegotiationEventType.CLARIFICATION_RESPONDED, previous="EVT-3", related_event="EVT-WRONG"))

    def test_rejects_terminal_state_transition(self):
        timeline = NegotiationTimeline(revision()).append_proposal(
            proposal(), event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED)
        )
        timeline = timeline.append_event(event("EVT-2", 2, "PROP-001", NegotiationEventType.PROPOSAL_WITHDRAWN, previous="EVT-1"))
        with self.assertRaisesRegex(ValueError, "invalid negotiation transition"):
            timeline.append_event(event("EVT-3", 3, "PROP-001", NegotiationEventType.PROPOSAL_SUBMITTED, previous="EVT-2"))

    def test_rejects_non_monotonic_event_time(self):
        timeline = NegotiationTimeline(revision()).append_proposal(
            proposal(), event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED, at="2026-12-25T10:02:00Z")
        )
        with self.assertRaisesRegex(ValueError, "timestamps must not move backwards"):
            timeline.append_event(event("EVT-2", 2, "PROP-001", NegotiationEventType.PROPOSAL_SUBMITTED, previous="EVT-1", at="2026-12-25T10:01:00Z"))

    def test_rejects_event_chain_gap_or_wrong_predecessor(self):
        timeline = NegotiationTimeline(revision()).append_proposal(
            proposal(), event("EVT-1", 1, "PROP-001", NegotiationEventType.PROPOSAL_CREATED)
        )
        with self.assertRaisesRegex(ValueError, "contiguous"):
            timeline.append_event(event("EVT-3", 3, "PROP-001", NegotiationEventType.PROPOSAL_SUBMITTED, previous="EVT-1"))

    def test_every_proposal_requires_created_event(self):
        with self.assertRaisesRegex(ValueError, "PROPOSAL_CREATED"):
            NegotiationTimeline(revision(), (proposal(),), ())


if __name__ == "__main__":
    unittest.main()
