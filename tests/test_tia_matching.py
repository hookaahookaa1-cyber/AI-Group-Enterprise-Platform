"""Tests for the non-persistent, evidence-led buyer/seller match assessment."""

import unittest

from group_foundation.models import Scope
from tia.capabilities.models import (
    CapabilityAssessmentState,
    CapabilityFamily,
    CounterpartyCapabilityAssertion,
)
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.intake.models import (
    HypothesisKind,
    IntakeOriginKind,
    IntakeSignalKind,
    IntakeSignalStatus,
    SignalHypothesis,
    TIAIntakeSignal,
)
from tia.matching import (
    TradeMatchError,
    TradeMatchSide,
    TradeMatchState,
    build_trade_match_packets,
)
from tia.products.models import (
    ProductServiceIdentity,
    ProductServiceKind,
)
from tia.requests.models import (
    BuyerMode,
    ProductRequirements,
    TradeRequest,
    TradeType,
)


SCOPE = Scope("GRP-001", business_id="BUS-TIA")


def product_identity(**overrides):
    values = dict(
        product_service_id="PS-FISH-OIL",
        scope=SCOPE,
        kind=ProductServiceKind.COMMODITY,
        canonical_name="Crude Fish Oil",
        source_refs=("owner-supplied:pilot-brief",),
        created_by="EMP-001",
        created_at="2026-12-25T10:00:00Z",
    )
    values.update(overrides)
    return ProductServiceIdentity(**values)


def request(**overrides):
    values = dict(
        request_id="REQ-FISH-OIL",
        scope=SCOPE,
        title="Crude fish oil cross-trade",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements("Crude Fish Oil"),
        target_countries=("China",),
        trade_type=TradeType.CROSS_TRADE,
        supplier_countries=("Peru", "Morocco", "Mauritania"),
        origin_countries=(),
        buyer_country="China",
        destination_country="China",
        transit_countries=(),
        created_by="EMP-001",
        created_at="2026-12-25T10:00:00Z",
    )
    values.update(overrides)
    return TradeRequest(**values)


def supplier_profile(**overrides):
    values = dict(
        counterparty_id="CP-SUPPLIER",
        scope=SCOPE,
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.EXPORTER),
        source_refs=("https://supplier.example/company",),
    )
    values.update(overrides)
    return CounterpartyProfile(**values)


def supplier_evidence(**overrides):
    values = dict(
        evidence_id="EV-SUPPLIER",
        scope=SCOPE,
        subject_type="counterparty",
        subject_id="CP-SUPPLIER",
        claim_key="goods_supply.crude_fish_oil",
        source_url="https://supplier.example/capabilities",
        source_name="Supplier capability page",
        collected_at="2026-12-25T10:05:00Z",
        observation="The source states that the company supplies crude fish oil.",
        polarity=EvidencePolarity.SUPPORTS,
    )
    values.update(overrides)
    return EvidenceItem(**values)


def supplier_capability(**overrides):
    values = dict(
        assertion_id="CAP-SUPPLIER",
        scope=SCOPE,
        counterparty_id="CP-SUPPLIER",
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies crude fish oil",
        claim_key="goods_supply.crude_fish_oil",
        source_wording="The company states that it supplies crude fish oil.",
        evidence_ids=("EV-SUPPLIER",),
        product_service_ref="PS-FISH-OIL",
        assessment_state=CapabilityAssessmentState.UNASSESSED,
    )
    values.update(overrides)
    return CounterpartyCapabilityAssertion(**values)


def supplier_signal(**overrides):
    values = dict(
        signal_id="SIG-SUPPLIER",
        scope=SCOPE,
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://supplier.example/capabilities",
        title="Peruvian crude fish oil supply",
        statement="The source states that this company supplies crude fish oil.",
        captured_by="EMP-001",
        captured_at="2026-12-25T10:10:00Z",
        source_evidence_ids=("EV-SUPPLIER",),
        counterparty_ids=("CP-SUPPLIER",),
        capability_assertion_ids=("CAP-SUPPLIER",),
        product_service_refs=("PS-FISH-OIL",),
    )
    values.update(overrides)
    return TIAIntakeSignal(**values)


def buyer_profile(**overrides):
    values = dict(
        counterparty_id="CP-BUYER",
        scope=SCOPE,
        legal_name="Shenzhen Marine Ingredients Ltd.",
        country="China",
        roles=(CounterpartyRole.BUYER, CounterpartyRole.IMPORTER),
        source_refs=("https://buyer.example/company",),
    )
    values.update(overrides)
    return CounterpartyProfile(**values)


def buyer_evidence(**overrides):
    values = dict(
        evidence_id="EV-BUYER-MARKET",
        scope=SCOPE,
        subject_type="market",
        subject_id="market:China",
        claim_key="market_demand.crude_fish_oil",
        source_url="https://market.example/demand",
        source_name="Market research source",
        collected_at="2026-12-25T10:15:00Z",
        observation="The source describes demand for crude fish oil in the Chinese market.",
        polarity=EvidencePolarity.SUPPORTS,
    )
    values.update(overrides)
    return EvidenceItem(**values)


def buyer_signal(**overrides):
    values = dict(
        signal_id="SIG-BUYER",
        scope=SCOPE,
        kind=IntakeSignalKind.MARKET_GAP,
        origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://market.example/demand",
        title="Chinese crude fish oil buyer segment",
        statement="Market research indicates a potential buyer segment.",
        captured_by="EMP-001",
        captured_at="2026-12-25T10:20:00Z",
        source_evidence_ids=("EV-BUYER-MARKET",),
        counterparty_ids=("CP-BUYER",),
        product_service_refs=("PS-FISH-OIL",),
        hypotheses=(
            SignalHypothesis(
                hypothesis_id="HYP-DEMAND",
                kind=HypothesisKind.DEMAND,
                statement="Potential demand for crude fish oil in China.",
                evidence_ids=("EV-BUYER-MARKET",),
            ),
        ),
    )
    values.update(overrides)
    return TIAIntakeSignal(**values)


class TradeMatchAssessmentTests(unittest.TestCase):
    def test_buyer_first_produces_supplier_potential_fit_without_claiming_verification(self):
        packets = build_trade_match_packets(
            request(),
            product_identities=(product_identity(),),
            signals=(supplier_signal(),),
            capabilities=(supplier_capability(),),
            counterparties=(supplier_profile(),),
            evidence_items=(supplier_evidence(),),
        )
        self.assertEqual(len(packets), 1)
        packet = packets[0]
        self.assertEqual(packet.side, TradeMatchSide.SUPPLIER)
        self.assertEqual(packet.state, TradeMatchState.POTENTIAL_MATCH)
        self.assertIn("capability_claim_unassessed", packet.warnings)
        self.assertIn("product_specification_fit_not_assessed", packet.gaps)
        self.assertIn(
            "cross_trade_supplier_origin_buyer_destination_and_transit_legs_require_separate_confirmation",
            packet.gaps,
        )
        self.assertFalse(hasattr(packet, "score"))
        self.assertFalse(hasattr(packet, "rank"))

    def test_seller_first_produces_buyer_lead_not_purchase_intent(self):
        packets = build_trade_match_packets(
            request(
                request_id="REQ-COAL-EXPORT",
                title="Egyptian coal export",
                buyer_mode=BuyerMode.SELLER_FIRST,
                product=ProductRequirements("Thermal Coal"),
                trade_type=TradeType.EXPORT,
                target_countries=("China",),
                supplier_countries=("Egypt",),
                origin_countries=("Egypt",),
                buyer_country=None,
                destination_country=None,
            ),
            product_identities=(product_identity(
                product_service_id="PS-COAL",
                canonical_name="Thermal Coal",
            ),),
            signals=(buyer_signal(
                signal_id="SIG-COAL-BUYER",
                product_service_refs=("PS-COAL",),
            ),),
            capabilities=(),
            counterparties=(buyer_profile(),),
            evidence_items=(buyer_evidence(claim_key="market_demand.thermal_coal"),),
        )
        self.assertEqual(len(packets), 1)
        packet = packets[0]
        self.assertEqual(packet.side, TradeMatchSide.BUYER)
        self.assertEqual(packet.state, TradeMatchState.POTENTIAL_MATCH)
        self.assertIn("market_demand_hypothesis_is_not_verified_purchase_intent", packet.warnings)
        self.assertIn("buyer_role_does_not_establish_authority_to_buy", packet.warnings)

    def test_balanced_request_keeps_buyer_and_supplier_packets_separate(self):
        packets = build_trade_match_packets(
            request(buyer_mode=BuyerMode.BALANCED),
            product_identities=(product_identity(),),
            signals=(supplier_signal(), buyer_signal()),
            capabilities=(supplier_capability(),),
            counterparties=(supplier_profile(), buyer_profile()),
            evidence_items=(supplier_evidence(), buyer_evidence()),
        )
        self.assertEqual({packet.side for packet in packets}, {
            TradeMatchSide.SUPPLIER, TradeMatchSide.BUYER,
        })
        self.assertEqual(len(packets), 2)

    def test_cross_business_signal_is_rejected(self):
        with self.assertRaises(TradeMatchError):
            build_trade_match_packets(
                request(),
                product_identities=(product_identity(),),
                signals=(supplier_signal(scope=Scope("GRP-001", business_id="BUS-OTHER")),),
                capabilities=(supplier_capability(),),
                counterparties=(supplier_profile(),),
                evidence_items=(supplier_evidence(),),
            )

    def test_rejected_capability_cannot_become_potential_match(self):
        packets = build_trade_match_packets(
            request(),
            product_identities=(product_identity(),),
            signals=(supplier_signal(),),
            capabilities=(supplier_capability(assessment_state=CapabilityAssessmentState.REJECTED),),
            counterparties=(supplier_profile(),),
            evidence_items=(supplier_evidence(),),
        )
        self.assertEqual(packets[0].state, TradeMatchState.REJECTED)

    def test_missing_buyer_demand_evidence_is_insufficient(self):
        signal = buyer_signal(
            hypotheses=(),
        )
        packets = build_trade_match_packets(
            request(
                buyer_mode=BuyerMode.SELLER_FIRST,
                product=ProductRequirements("Crude Fish Oil"),
            ),
            product_identities=(product_identity(),),
            signals=(signal,),
            capabilities=(),
            counterparties=(buyer_profile(),),
            evidence_items=(buyer_evidence(),),
        )
        self.assertEqual(packets[0].state, TradeMatchState.INSUFFICIENT_EVIDENCE)
        self.assertIn("buyer_demand_or_segment_hypothesis_missing", packets[0].gaps)

    def test_unconfirmed_alias_does_not_create_a_product_match(self):
        from tia.products.models import ProductServiceAlias

        alias = ProductServiceAlias(
            alias_id="PSA-UNREVIEWED",
            product_service_id="PS-FISH-OIL",
            scope=SCOPE,
            observed_text="Fish Oil",
            source_ref="research-note:RN-001",
            evidence_refs=("EV-ALIAS",),
            observed_at="2026-12-25T10:00:00Z",
        )
        packets = build_trade_match_packets(
            request(product=ProductRequirements("Fish Oil")),
            product_identities=(product_identity(),),
            signals=(supplier_signal(),),
            capabilities=(supplier_capability(),),
            counterparties=(supplier_profile(),),
            evidence_items=(supplier_evidence(),),
            aliases=(alias,),
        )
        self.assertEqual(packets, ())


if __name__ == "__main__":
    unittest.main()
