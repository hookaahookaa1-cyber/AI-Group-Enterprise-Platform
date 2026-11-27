"""Tests for the TIA Trade Request core module."""

import sqlite3
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.requests import (
    BuyerMode,
    ProductRequirements,
    SQLiteTradeRequestRepository,
    TradeRequest,
    TradeRequestLifecycle,
    TradeRequestStatus,
    TradeRequestValidationError,
    TradeRequestConcurrencyConflict,
)


def sample_request(**overrides):
    values = dict(
        request_id="REQ-TEST-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        title="Crude Fish Oil — Food-Grade Raw Material",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements(
            product_name="Crude Fish Oil",
            grade_or_intended_use="Food-grade raw material",
            epa_dha_min_pct=Decimal("25"),
            ffa_max_pct=Decimal("10"),
            volatile_moisture_max_pct=Decimal("0.2"),
            insoluble_impurities_max_pct=Decimal("0.2"),
        ),
        target_countries=("Peru", "Morocco", "Mauritania"),
        annual_quantity_tonnes=Decimal("30000"),
        trial_lot_min_tonnes=Decimal("500"),
        trial_lot_max_tonnes=Decimal("1000"),
        destination_ports=("Shenzhen", "Shanghai"),
        open_questions=("Confirm buyer's TOTOX requirement and China import documentation.",),
        created_by="EMP-002",
        created_at="2026-11-27T08:00:00Z",
    )
    values.update(overrides)
    return TradeRequest(**values)


class TradeRequestLifecycleTests(unittest.TestCase):
    def test_req_0001_reference_profile_preserves_approved_specification(self):
        request = sample_request()
        self.assertEqual(request.buyer_mode, BuyerMode.BUYER_FIRST)
        self.assertEqual(request.target_countries, ("Peru", "Morocco", "Mauritania"))
        self.assertEqual(request.annual_quantity_tonnes, Decimal("30000"))
        self.assertEqual(request.trial_lot_min_tonnes, Decimal("500"))
        self.assertEqual(request.trial_lot_max_tonnes, Decimal("1000"))
        self.assertEqual(request.destination_ports, ("Shenzhen", "Shanghai"))
        self.assertEqual(request.product.epa_dha_min_pct, Decimal("25"))
        self.assertEqual(request.product.ffa_max_pct, Decimal("10"))
        self.assertEqual(request.product.volatile_moisture_max_pct, Decimal("0.2"))
        self.assertEqual(request.product.insoluble_impurities_max_pct, Decimal("0.2"))
        self.assertTrue(any("TOTOX" in item for item in request.open_questions))

    def test_request_may_not_enter_discovery_without_mandatory_fields(self):
        request = sample_request(target_countries=(), annual_quantity_tonnes=None)
        with self.assertRaises(TradeRequestValidationError):
            TradeRequestLifecycle.transition(
                request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
                actor_id="EMP-002", occurred_at="2026-11-27T08:10:00Z",
            )

    def test_request_enters_discovery_when_minimum_fields_exist(self):
        request = sample_request()
        ready = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-002", occurred_at="2026-11-27T08:10:00Z",
        )
        active = TradeRequestLifecycle.transition(
            ready, target=TradeRequestStatus.IN_DISCOVERY,
            actor_id="EMP-002", occurred_at="2026-11-27T08:11:00Z",
        )
        self.assertEqual(active.status, TradeRequestStatus.IN_DISCOVERY)
        self.assertEqual(active.version, 3)
        self.assertEqual(active.completeness.open_questions, request.open_questions)

    def test_open_questions_are_preserved_not_invented_or_silently_resolved(self):
        request = sample_request(open_questions=("Buyer must confirm TOTOX.",))
        result = TradeRequestLifecycle.assess(request)
        self.assertTrue(result.is_searchable)
        self.assertEqual(result.open_questions, ("Buyer must confirm TOTOX.",))

    def test_invalid_numeric_values_are_rejected(self):
        with self.assertRaises(ValueError):
            ProductRequirements(
                product_name="Test", grade_or_intended_use="Food",
                epa_dha_min_pct=Decimal("101"),
            )
        with self.assertRaises(ValueError):
            sample_request(annual_quantity_tonnes=Decimal("-1"))

    def test_business_scope_is_mandatory(self):
        with self.assertRaises(ValueError):
            sample_request(scope=Scope("GRP-001"))


class TradeRequestRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTradeRequestRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_round_trip_and_optimistic_update(self):
        request = sample_request()
        self.repository.create(request)
        loaded = self.repository.get(request.request_id)
        self.assertEqual(loaded, request)
        ready = TradeRequestLifecycle.transition(
            loaded, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-002", occurred_at="2026-11-27T08:10:00Z",
        )
        self.repository.save(ready, expected_version=1)
        self.assertEqual(self.repository.get(request.request_id), ready)

    def test_duplicate_request_id_is_rejected(self):
        request = sample_request()
        self.repository.create(request)
        from tia.requests import TradeRequestAlreadyExists
        with self.assertRaises(TradeRequestAlreadyExists):
            self.repository.create(request)

    def test_business_scoped_listing_does_not_mix_businesses(self):
        first = sample_request()
        second = sample_request(
            request_id="REQ-TEST-002",
            scope=Scope("GRP-001", business_id="BUS-OTHER"),
        )
        self.repository.create(first)
        self.repository.create(second)
        self.assertEqual(
            tuple(item.request_id for item in self.repository.list_for_business("BUS-TIA")),
            ("REQ-TEST-001",),
        )

    def test_stale_version_is_rejected(self):
        request = sample_request()
        self.repository.create(request)
        ready = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-002", occurred_at="2026-11-27T08:10:00Z",
        )
        self.repository.save(ready, expected_version=1)
        with self.assertRaises(TradeRequestConcurrencyConflict):
            self.repository.save(ready, expected_version=1)


if __name__ == "__main__":
    unittest.main()
