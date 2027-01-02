"""Tests for TIA offer intake and normalization records."""

import sqlite3
from dataclasses import replace
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository
from tia.evidence import EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.requests import BuyerMode, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest
from tia.offers import (
    Offer, OfferAlreadyExists, OfferIntakeService, OfferQualitySpec,
    OfferValidationError, SQLiteOfferRepository,
)


def scope():
    return Scope("GRP-001", "CO-001", "BUS-TIA")


def request():
    return TradeRequest(
        request_id="REQ-001",
        scope=scope(),
        title="Crude Fish Oil Supply",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
        target_countries=("Peru",),
        annual_quantity_tonnes=Decimal("30000"),
        created_by="EMP-001",
        created_at="2026-11-27T10:00:00Z",
    )


def counterparty():
    return CounterpartyProfile(
        counterparty_id="CP-001",
        scope=scope(),
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
        source_refs=("https://supplier.example/profile",),
        website_url="https://supplier.example",
    )


def evidence(evidence_id="EV-001", **overrides):
    values = dict(
        evidence_id=evidence_id,
        scope=scope(),
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="product_range",
        source_url="https://supplier.example/products",
        source_name="Supplier product page",
        collected_at="2026-11-27T10:10:00Z",
        observation="Company page lists crude fish oil.",
        polarity=EvidencePolarity.SUPPORTS,
    )
    values.update(overrides)
    return EvidenceItem(**values)


def offer(**overrides):
    values = dict(
        offer_id="OFF-001",
        request_id="REQ-001",
        counterparty_id="CP-001",
        scope=scope(),
        source_reference="EMAIL-MSG-001",
        quoted_at="2026-11-27T10:20:00Z",
        price_per_tonne=Decimal("1250.00"),
        currency="USD",
        quantity_min_tonnes=Decimal("500"),
        quantity_max_tonnes=Decimal("1000"),
        incoterm_code="CIF",
        delivery_port="Shanghai",
        quality_specs=(
            OfferQualitySpec("EPA+DHA", "25", "%"),
            OfferQualitySpec("FFA", "10", "%"),
        ),
        source_evidence_ids=("EV-001",),
        created_by="EMP-001",
        created_at="2026-11-27T10:21:00Z",
        original_price_text="USD 1,250 per metric tonne CIF Shanghai",
        payment_terms="To be confirmed",
        open_questions=("Confirm offer validity and payment terms.",),
    )
    values.update(overrides)
    return Offer(**values)


class OfferIntakeTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.offers = SQLiteOfferRepository(self.connection)
        self.requests.create(request())
        self.counterparties.create(counterparty())
        self.evidence.add_evidence(evidence())
        self.service = OfferIntakeService(
            requests=self.requests,
            counterparties=self.counterparties,
            evidence=self.evidence,
            offers=self.offers,
        )

    def tearDown(self):
        self.connection.close()

    def test_receives_structured_offer_with_traceable_source(self):
        item = self.service.receive(offer())
        stored = self.offers.get_for_business("OFF-001", business_id="BUS-TIA")
        self.assertEqual(stored, item)
        self.assertEqual(stored.currency, "USD")
        self.assertEqual(stored.price_per_tonne, Decimal("1250.00"))
        self.assertEqual(stored.source_evidence_ids, ("EV-001",))
        self.assertEqual(stored.open_questions, ("Confirm offer validity and payment terms.",))

    def test_offer_must_match_exact_request_scope(self):
        with self.assertRaises(OfferValidationError):
            self.service.receive(offer(scope=Scope("GRP-OTHER", "CO-OTHER", "BUS-OTHER")))

    def test_counterparty_must_match_exact_group_company_business_scope(self):
        original_get = self.counterparties.get
        self.counterparties.get = lambda counterparty_id, *, business_id: replace(
            counterparty(), scope=Scope("GRP-OTHER", "CO-OTHER", business_id),
        )
        try:
            with self.assertRaisesRegex(OfferValidationError, "exact Group/Company/Business"):
                self.service.receive(offer())
        finally:
            self.counterparties.get = original_get

    def test_offer_evidence_must_belong_to_the_counterparty(self):
        with self.assertRaises(OfferValidationError):
            self.service.receive(offer(source_evidence_ids=("EV-OTHER",)))

    def test_offer_source_reference_duplicate_is_rejected(self):
        self.service.receive(offer())
        with self.assertRaises(OfferAlreadyExists):
            self.service.receive(offer(offer_id="OFF-002"))

    def test_price_and_quantity_are_strict_decimal_values(self):
        with self.assertRaises(ValueError):
            offer(price_per_tonne=Decimal("-1"))
        with self.assertRaises(ValueError):
            offer(quantity_min_tonnes=Decimal("1200"), quantity_max_tonnes=Decimal("1000"))
        with self.assertRaises(ValueError):
            offer(currency="usd")

    def test_offer_listing_is_business_scoped(self):
        self.service.receive(offer())
        self.assertEqual(
            self.offers.list_for_request("REQ-001", business_id="BUS-OTHER"),
            (),
        )


if __name__ == "__main__":
    unittest.main()
