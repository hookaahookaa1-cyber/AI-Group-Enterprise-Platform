"""Tests for exact-scope match-to-RFQ preparation composition."""

import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.matching.models import TradeMatchPacket, TradeMatchSide, TradeMatchState
from tia.outreach import RFQDraft, RFQStatus, build_rfq_draft_preparation_packet, RFQPreparationError
from tia.products.models import ProductServiceMatchBasis
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest, TradeType


SCOPE = Scope("GRP-001", "CO-001", "BUS-TIA")


def request(**overrides):
    values = dict(
        request_id="REQ-001", scope=SCOPE, title="Crude fish oil import",
        buyer_mode=BuyerMode.BUYER_FIRST, product=ProductRequirements("Crude Fish Oil"),
        target_countries=("China",), trade_type=TradeType.IMPORT,
        supplier_countries=("Peru",), origin_countries=(), buyer_country="China",
        destination_country="China", transit_countries=(), created_by="EMP-001",
        created_at="2026-12-25T10:00:00Z",
    )
    values.update(overrides)
    return TradeRequest(**values)


def counterparty(**overrides):
    values = dict(
        counterparty_id="CP-001", scope=SCOPE, legal_name="Pacific Oils Ltd.",
        country="Peru", roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.EXPORTER),
        source_refs=("https://supplier.example",),
    )
    values.update(overrides)
    return CounterpartyProfile(**values)


def evidence(**overrides):
    values = dict(
        evidence_id="EV-001", scope=SCOPE, subject_type="counterparty",
        subject_id="CP-001", claim_key="goods_supply.crude_fish_oil",
        source_url="https://supplier.example/capabilities", source_name="Supplier page",
        collected_at="2026-12-25T10:05:00Z",
        observation="Supplier states it supplies crude fish oil.",
        polarity=EvidencePolarity.SUPPORTS,
    )
    values.update(overrides)
    return EvidenceItem(**values)


def match(**overrides):
    values = dict(
        request_id="REQ-001", signal_id="SIG-001", scope=SCOPE,
        product_service_id="PS-FISH-OIL", side=TradeMatchSide.SUPPLIER,
        counterparty_id="CP-001", counterparty_name="Pacific Oils Ltd.",
        state=TradeMatchState.POTENTIAL_MATCH,
        product_match_basis=ProductServiceMatchBasis.CANONICAL_NAME,
        matched_product_text="Crude Fish Oil",
        capability_assertion_ids=("CAP-001",), evidence_ids=("EV-001",),
        rationale=("Exact product identity matched.",),
        gaps=("capacity_or_current_availability_not_confirmed",),
        warnings=("capability_claim_unassessed",),
    )
    values.update(overrides)
    return TradeMatchPacket(**values)


def draft(**overrides):
    values = dict(
        rfq_id="RFQ-001", request_id="REQ-001", counterparty_id="CP-001",
        scope=SCOPE, subject="Request for quotation — crude fish oil",
        body="Please quote the buyer-provided specification and confirm availability.",
        requested_quantity_tonnes=Decimal("100"),
        requested_delivery_terms="CIF", destination_port="Shanghai",
        requested_documents=("COA",), open_questions=("Confirm lead time.",),
        created_by="EMP-001", created_at="2026-12-25T10:10:00Z",
    )
    values.update(overrides)
    return RFQDraft(**values)


class RFQPreparationTests(unittest.TestCase):
    def test_packet_preserves_exact_match_and_evidence_and_is_not_persistable(self):
        packet = build_rfq_draft_preparation_packet(
            request(), match_packet=match(), counterparty=counterparty(),
            draft=draft(), evidence_items=(evidence(),),
        )
        self.assertEqual(packet.match_packet, match())
        self.assertEqual(packet.evidence_ids, ("EV-001",))
        self.assertEqual(packet.evidence, (evidence(),))
        self.assertTrue(packet.requires_human_review)
        self.assertFalse(packet.persistable)
        self.assertIn("match_provenance_is_not_yet_persisted_with_rfqdraft", packet.warnings)

    def test_non_potential_match_is_blocked(self):
        with self.assertRaises(RFQPreparationError):
            build_rfq_draft_preparation_packet(
                request(), match_packet=match(state=TradeMatchState.INSUFFICIENT_EVIDENCE),
                counterparty=counterparty(), draft=draft(), evidence_items=(evidence(),),
            )

    def test_wrong_direction_is_blocked(self):
        with self.assertRaises(RFQPreparationError):
            build_rfq_draft_preparation_packet(
                request(buyer_mode=BuyerMode.SELLER_FIRST), match_packet=match(),
                counterparty=counterparty(), draft=draft(), evidence_items=(evidence(),),
            )

    def test_cross_scope_or_wrong_counterparty_is_blocked(self):
        with self.assertRaises(RFQPreparationError):
            build_rfq_draft_preparation_packet(
                request(), match_packet=match(),
                counterparty=counterparty(counterparty_id="CP-OTHER"),
                draft=draft(), evidence_items=(evidence(),),
            )

    def test_draft_must_reference_exact_request_and_counterparty(self):
        with self.assertRaises(RFQPreparationError):
            build_rfq_draft_preparation_packet(
                request(), match_packet=match(), counterparty=counterparty(),
                draft=draft(request_id="REQ-OTHER"), evidence_items=(evidence(),),
            )

    def test_missing_or_cross_scope_evidence_is_blocked(self):
        with self.assertRaises(RFQPreparationError):
            build_rfq_draft_preparation_packet(
                request(), match_packet=match(), counterparty=counterparty(),
                draft=draft(), evidence_items=(),
            )
        with self.assertRaises(RFQPreparationError):
            build_rfq_draft_preparation_packet(
                request(), match_packet=match(), counterparty=counterparty(),
                draft=draft(), evidence_items=(evidence(scope=Scope("GRP-001", business_id="BUS-OTHER")),),
            )

    def test_only_new_unsubmitted_drafts_are_accepted(self):
        with self.assertRaises(RFQPreparationError):
            build_rfq_draft_preparation_packet(
                request(), match_packet=match(), counterparty=counterparty(),
                draft=draft(status=RFQStatus.READY_FOR_APPROVAL, approval_request_id="APR-001"),
                evidence_items=(evidence(),),
            )


if __name__ == "__main__":
    unittest.main()
