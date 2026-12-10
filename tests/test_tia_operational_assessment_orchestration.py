"""Integrated acceptance tests for persistent, incremental operational orchestration."""
import sqlite3
import unittest

from group_foundation.models import Scope
from tia.analysis.operational import OperationalAnalysisStatus, OperationalInput
from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
from tia.analysis.operational_service import OperationalAssessmentService
from tia.requests import (
    BuyerMode, OperationalModule, ProductRequirements, TradeRequest, TradeType,
)
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository, TradeRequestNotFound


def make_request():
    return TradeRequest(
        request_id="REQ-OPS-HISTORY-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        title="Operational orchestration",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements("Crude Fish Oil"),
        target_countries=(),
        created_by="EMP-001",
        created_at="2026-12-10T10:00:00Z",
        trade_type=TradeType.CROSS_TRADE,
        selected_operational_modules=(
            OperationalModule.SHIPPING_FEASIBILITY,
            OperationalModule.LANDED_COST,
        ),
    )


def input_set(cargo_quantity="500", offer_price="100"):
    return (
        OperationalInput("origin_port", "Callao"),
        OperationalInput("destination_port", "Shenzhen"),
        OperationalInput("cargo_description", "Crude fish oil"),
        OperationalInput("cargo_quantity", cargo_quantity, "SRC-QTY", "2026-12-10"),
        OperationalInput("ready_date", "2027-01-15"),
        OperationalInput("transport_mode", "ocean"),
        OperationalInput("offer_price", offer_price, "SRC-OFFER", "2026-12-10"),
        OperationalInput("offer_currency", "USD"),
        OperationalInput("offer_fx_rate", "1"),
        OperationalInput("required_cost_components", "freight,insurance,duty"),
    )


class OperationalAssessmentOrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.requests.create(make_request())
        self.repository = SQLiteOperationalAssessmentRepository(self.connection)
        self.service = OperationalAssessmentService(
            requests=self.requests, assessments=self.repository,
        )

    def tearDown(self):
        self.connection.close()

    def test_persists_version_and_reuses_unchanged_inputs(self):
        first = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=input_set(), assessed_at="2026-12-10T11:00:00Z",
        )
        self.assertFalse(first.reused)
        self.assertEqual(first.record.version, 1)
        self.assertEqual(len(self.repository.list_for_request(
            "REQ-OPS-HISTORY-001", business_id="BUS-TIA",
        )), 1)

        repeated = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=input_set(), assessed_at="2026-12-10T12:00:00Z",
        )
        self.assertTrue(repeated.reused)
        self.assertEqual(repeated.record.assessment_id, first.record.assessment_id)
        self.assertEqual(repeated.changed_modules, ())

    def test_only_module_with_changed_inputs_is_reassessed(self):
        first = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=input_set(), assessed_at="2026-12-10T11:00:00Z",
        )
        second = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=input_set(cargo_quantity="750"), assessed_at="2026-12-10T12:00:00Z",
        )
        self.assertFalse(second.reused)
        self.assertEqual(second.record.version, 2)
        self.assertEqual(second.changed_modules, (OperationalModule.SHIPPING_FEASIBILITY,))
        old = {item.module: item for item in first.record.results}
        new = {item.module: item for item in second.record.results}
        self.assertEqual(
            old[OperationalModule.LANDED_COST],
            new[OperationalModule.LANDED_COST],
        )
        self.assertEqual(
            new[OperationalModule.SHIPPING_FEASIBILITY].status,
            OperationalAnalysisStatus.READY_FOR_ANALYST,
        )

    def test_history_round_trip_and_business_boundary(self):
        run = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=input_set(), assessed_at="2026-12-10T11:00:00Z",
        )
        loaded = self.repository.latest_for_request(
            "REQ-OPS-HISTORY-001", business_id="BUS-TIA",
        )
        self.assertEqual(loaded, run.record)
        self.assertIsNone(self.repository.latest_for_request(
            "REQ-OPS-HISTORY-001", business_id="BUS-OTHER",
        ))
        with self.assertRaises(TradeRequestNotFound):
            self.service.assess(
                request_id="REQ-OPS-HISTORY-001", business_id="BUS-OTHER",
                inputs=input_set(), assessed_at="2026-12-10T12:00:00Z",
            )


if __name__ == "__main__":
    unittest.main()
