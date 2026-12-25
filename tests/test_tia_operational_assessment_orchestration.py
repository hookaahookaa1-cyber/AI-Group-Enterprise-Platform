"""Integrated acceptance tests for persistent, incremental operational orchestration."""
import sqlite3
import unittest
from dataclasses import replace
from types import SimpleNamespace

from group_foundation.models import Scope
from tia.analysis.operational import (
    OperationalAnalysisStatus, OperationalInput, OperationalInputOrigin,
    OperationalInputVerificationState, CalculationFreshnessStatus,
)
from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
from tia.analysis.operational_service import OperationalAssessmentService
from tia.analysis.operational_codec import dump_operational_assessment, load_operational_assessment
from tia.analysis.operational_repository_port import OperationalAssessmentAlreadyExists
from tia.analysis.landed_cost import LandedCostStatus, ProfitabilityStatus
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

    def test_time_crossing_valid_until_reassesses_only_affected_module(self):
        expiring = tuple(
            replace(item, valid_until="2026-12-10T11:30:00Z")
            if item.key == "cargo_quantity" else item
            for item in input_set()
        )
        first = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=expiring, assessed_at="2026-12-10T11:00:00Z",
        )
        before_expiry = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=expiring, assessed_at="2026-12-10T11:20:00Z",
        )
        self.assertTrue(before_expiry.reused)
        self.assertEqual(before_expiry.record.version, 1)

        after_expiry = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=expiring, assessed_at="2026-12-10T11:30:00Z",
        )
        self.assertFalse(after_expiry.reused)
        self.assertEqual(after_expiry.record.version, 2)
        self.assertEqual(
            after_expiry.changed_modules,
            (OperationalModule.SHIPPING_FEASIBILITY,),
        )
        results = {item.module: item for item in after_expiry.record.results}
        self.assertEqual(
            results[OperationalModule.SHIPPING_FEASIBILITY].status,
            OperationalAnalysisStatus.STALE_INPUTS,
        )
        self.assertEqual(
            results[OperationalModule.SHIPPING_FEASIBILITY].stale_inputs,
            ("cargo_quantity",),
        )
        self.assertEqual(
            results[OperationalModule.LANDED_COST],
            next(item for item in first.record.results if item.module is OperationalModule.LANDED_COST),
        )

        repeated_after_expiry = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=expiring, assessed_at="2026-12-10T12:00:00Z",
        )
        self.assertTrue(repeated_after_expiry.reused)
        self.assertEqual(repeated_after_expiry.record.version, 2)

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



    def test_profitability_reference_must_resolve_to_complete_exact_scope_calculation(self):
        request = replace(
            make_request(),
            request_id="REQ-OPS-PROFITABILITY-001",
            selected_operational_modules=(
                OperationalModule.SHIPPING_FEASIBILITY,
                OperationalModule.LANDED_COST,
                OperationalModule.PROFITABILITY,
            ),
        )
        self.requests.create(request)
        analysis = SimpleNamespace(
            analysis_id="ANL-EXACT-001",
            request_id=request.request_id,
            scope=request.scope,
            result_contract_version=1,
            landed_cost_calculator_id="tia.landed_cost",
            landed_cost_calculator_version="1.0.0",
            landed_cost_input_fingerprint="a" * 64,
            profitability_calculator_id="tia.profitability",
            profitability_calculator_version="1.0.0",
            profitability_input_fingerprint="b" * 64,
            profitability_results=(SimpleNamespace(
                status=ProfitabilityStatus.COMPLETE,
                gross_margin_per_tonne=__import__("decimal").Decimal("180"),
                gross_margin_percent=__import__("decimal").Decimal("11.25"),
                landed_cost_input_fingerprint="a" * 64,
            ),),
            input_provenance=(),
            ranking_complete=True,
            base_currency="USD",
            results=(SimpleNamespace(
                status=LandedCostStatus.COMPLETE,
                total_landed_cost_per_tonne=__import__("decimal").Decimal("1420"),
                gross_margin_per_tonne=__import__("decimal").Decimal("180"),
                gross_margin_percent=__import__("decimal").Decimal("11.25"),
                base_currency="USD",
            ),),
            scenario_snapshots=(SimpleNamespace(
                offer_id="OFFER-EXACT-001",
                offer_valid_until="2026-12-10T11:01:00Z",
                required_component_keys=(),
                cost_components=(),
                selling_price_per_tonne="1600",
                selling_price_currency="USD",
                selling_price_fx_rate_to_base="1",
            ),),
        )

        class AnalysisLookup:
            def get_for_business(inner_self, analysis_id, *, business_id):
                if analysis_id != analysis.analysis_id or business_id != request.scope.business_id:
                    from tia.analysis.repository_port import CommercialAnalysisNotFound
                    raise CommercialAnalysisNotFound(analysis_id)
                return analysis

        service = OperationalAssessmentService(
            requests=self.requests,
            assessments=self.repository,
            commercial_analyses=AnalysisLookup(),
        )
        inputs = input_set() + (
            OperationalInput("landed_cost_analysis_ref", analysis.analysis_id),
            OperationalInput("selling_price", "1600"),
            OperationalInput("selling_currency", "USD"),
            OperationalInput("selling_fx_rate", "1"),
            OperationalInput("saleable_quantity", "500"),
        )
        result = service.assess(
            request_id=request.request_id, business_id=request.scope.business_id,
            inputs=inputs, assessed_at="2026-12-10T11:00:00Z",
        )
        profitability = next(
            item for item in result.record.results
            if item.module is OperationalModule.PROFITABILITY
        )
        self.assertEqual(profitability.status, OperationalAnalysisStatus.READY_FOR_ANALYST)
        self.assertEqual("complete", profitability.calculation_status.value)
        self.assertEqual(analysis.analysis_id, profitability.calculation_ref)
        self.assertEqual(("LANDED_COST:ANL-EXACT-001",), profitability.dependency_calculation_refs)
        self.assertEqual("unknown", profitability.calculation_freshness_status.value)

        expired_assessment = service.assess(
            request_id=request.request_id, business_id=request.scope.business_id,
            inputs=inputs, assessed_at="2026-12-10T11:01:00Z",
        )
        expired_profitability = next(
            item for item in expired_assessment.record.results
            if item.module is OperationalModule.PROFITABILITY
        )
        self.assertEqual(2, expired_assessment.record.version)
        self.assertEqual("stale_inputs", expired_profitability.calculation_freshness_status.value)
        self.assertIn(
            "OFFER-EXACT-001:offer.valid_until",
            expired_profitability.calculation_stale_inputs,
        )

        import json
        legacy_data = json.loads(dump_operational_assessment(expired_assessment.record))
        for value in legacy_data["results"]:
            for key in (
                "calculation_freshness_status", "freshness_checked_at",
                "calculation_stale_inputs", "calculation_unknown_inputs",
            ):
                value.pop(key, None)
        legacy_record = load_operational_assessment(json.dumps(legacy_data))
        legacy_profitability = next(
            item for item in legacy_record.results
            if item.module is OperationalModule.PROFITABILITY
        )
        self.assertEqual("unknown", legacy_profitability.calculation_freshness_status.value)
        self.assertEqual(
            ("freshness_metadata_not_recorded",),
            legacy_profitability.calculation_unknown_inputs,
        )

    def test_calculation_freshness_uses_explicit_offer_and_source_expiry_boundaries(self):
        from types import SimpleNamespace

        def source_input(key, valid_until):
            return SimpleNamespace(
                offer_id="OFFER-FRESHNESS-001",
                input_key=key,
                value_state=SimpleNamespace(value="source_stated"),
                valid_until=valid_until,
            )

        checked_at = "2026-12-25T10:00:00Z"
        future = "2026-12-25T10:00:01Z"
        analysis = SimpleNamespace(
            scenario_snapshots=(SimpleNamespace(
                offer_id="OFFER-FRESHNESS-001",
                offer_valid_until=future,
                offer_source_reference="quote://source-001",
                offer_source_evidence_ids=("EVIDENCE-FRESHNESS-001",),
                required_component_keys=(),
                cost_components=(),
            ),),
            input_provenance=(
                source_input("offer_price_per_tonne", future),
                source_input("offer_fx_rate_to_base", future),
            ),
        )
        status, stale, unknown, calculation_fingerprint = OperationalAssessmentService._calculation_freshness(
            analysis, module=OperationalModule.LANDED_COST, checked_at=checked_at,
        )
        self.assertEqual(CalculationFreshnessStatus.FRESH, status)
        self.assertEqual((), stale)
        self.assertEqual((), unknown)
        self.assertIsNone(calculation_fingerprint)

        expired_source = SimpleNamespace(
            **{
                "scenario_snapshots": analysis.scenario_snapshots,
                "input_provenance": (
                    source_input("offer_price_per_tonne", future),
                    source_input("offer_fx_rate_to_base", checked_at),
                ),
            }
        )
        status, stale, _, _fingerprint = OperationalAssessmentService._calculation_freshness(
            expired_source, module=OperationalModule.LANDED_COST, checked_at=checked_at,
        )
        self.assertEqual(CalculationFreshnessStatus.STALE_INPUTS, status)
        self.assertIn("OFFER-FRESHNESS-001:offer_fx_rate_to_base", stale)

        expired_offer = SimpleNamespace(
            scenario_snapshots=(SimpleNamespace(
                offer_id="OFFER-FRESHNESS-001",
                offer_valid_until=checked_at,
                offer_source_reference="quote://source-001",
                offer_source_evidence_ids=("EVIDENCE-FRESHNESS-001",),
                required_component_keys=(),
                cost_components=(),
            ),),
            input_provenance=analysis.input_provenance,
        )
        status, stale, _ = OperationalAssessmentService._calculation_freshness(
            expired_offer, module=OperationalModule.LANDED_COST, checked_at=checked_at,
        )
        self.assertEqual(CalculationFreshnessStatus.STALE_INPUTS, status)
        self.assertIn("OFFER-FRESHNESS-001:offer.valid_until", stale)

    def test_profitability_rejects_selling_terms_that_differ_from_persisted_analysis(self):
        request = replace(
            make_request(),
            request_id="REQ-OPS-PROFITABILITY-MISMATCH-001",
            selected_operational_modules=(
                OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY,
            ),
        )
        self.requests.create(request)
        analysis = SimpleNamespace(
            analysis_id="ANL-EXACT-MISMATCH-001",
            request_id=request.request_id,
            scope=request.scope,
            result_contract_version=1,
            landed_cost_calculator_id="tia.landed_cost",
            landed_cost_calculator_version="1.0.0",
            landed_cost_input_fingerprint="c" * 64,
            profitability_calculator_id="tia.profitability",
            profitability_calculator_version="1.0.0",
            profitability_input_fingerprint="d" * 64,
            profitability_results=(SimpleNamespace(
                status=ProfitabilityStatus.COMPLETE,
                gross_margin_per_tonne=__import__("decimal").Decimal("180"),
                gross_margin_percent=__import__("decimal").Decimal("11.25"),
                landed_cost_input_fingerprint="c" * 64,
            ),),
            input_provenance=(),
            ranking_complete=True,
            base_currency="USD",
            results=(SimpleNamespace(
                status=LandedCostStatus.COMPLETE,
                total_landed_cost_per_tonne=__import__("decimal").Decimal("1420"),
                gross_margin_per_tonne=__import__("decimal").Decimal("180"),
                gross_margin_percent=__import__("decimal").Decimal("11.25"),
                base_currency="USD",
            ),),
            scenario_snapshots=(SimpleNamespace(
                offer_id="OFFER-EXACT-MISMATCH-001",
                offer_valid_until=None,
                required_component_keys=(),
                cost_components=(),
                selling_price_per_tonne="1600",
                selling_price_currency="USD",
                selling_price_fx_rate_to_base="1",
            ),),
        )

        class AnalysisLookup:
            def get_for_business(inner_self, analysis_id, *, business_id):
                return analysis

        service = OperationalAssessmentService(
            requests=self.requests, assessments=self.repository,
            commercial_analyses=AnalysisLookup(),
        )
        inputs = input_set() + (
            OperationalInput("landed_cost_analysis_ref", analysis.analysis_id),
            OperationalInput("selling_price", "1650"),
            OperationalInput("selling_currency", "USD"),
            OperationalInput("selling_fx_rate", "1"),
            OperationalInput("saleable_quantity", "500"),
        )
        with self.assertRaisesRegex(ValueError, "exactly match"):
            service.assess(
                request_id=request.request_id, business_id=request.scope.business_id,
                inputs=inputs, assessed_at="2026-12-10T11:00:00Z",
            )

    def test_profitability_rejects_unknown_landed_cost_reference(self):
        request = replace(
            make_request(),
            request_id="REQ-OPS-PROFITABILITY-UNKNOWN-001",
            selected_operational_modules=(
                OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY,
            ),
        )
        self.requests.create(request)

        class MissingAnalysisLookup:
            def get_for_business(inner_self, analysis_id, *, business_id):
                from tia.analysis.repository_port import CommercialAnalysisNotFound
                raise CommercialAnalysisNotFound(analysis_id)

        service = OperationalAssessmentService(
            requests=self.requests, assessments=self.repository,
            commercial_analyses=MissingAnalysisLookup(),
        )
        inputs = input_set() + (
            OperationalInput("landed_cost_analysis_ref", "ANL-DOES-NOT-EXIST"),
            OperationalInput("selling_price", "1600"),
            OperationalInput("selling_currency", "USD"),
            OperationalInput("selling_fx_rate", "1"),
            OperationalInput("saleable_quantity", "500"),
        )
        with self.assertRaisesRegex(ValueError, "existing Business-scoped"):
            service.assess(
                request_id=request.request_id, business_id=request.scope.business_id,
                inputs=inputs, assessed_at="2026-12-10T11:00:00Z",
            )

    def test_upstream_landed_cost_change_invalidates_profitability_but_not_shipping(self):
        request = replace(
            make_request(),
            request_id="REQ-OPS-DEPENDENCY-001",
            selected_operational_modules=(
                OperationalModule.SHIPPING_FEASIBILITY,
                OperationalModule.LANDED_COST,
                OperationalModule.PROFITABILITY,
            ),
        )
        self.requests.create(request)
        inputs = input_set() + (
            OperationalInput("landed_cost_analysis_ref", "LC-ANALYSIS-001"),
            OperationalInput("selling_price", "1800"),
            OperationalInput("selling_currency", "USD"),
            OperationalInput("selling_fx_rate", "1"),
            OperationalInput("saleable_quantity", "500"),
        )
        first = self.service.assess(
            request_id=request.request_id, business_id="BUS-TIA",
            inputs=inputs, assessed_at="2026-12-10T11:00:00Z",
        )

        changed_offer = tuple(
            replace(item, value="125") if item.key == "offer_price" else item
            for item in inputs
        )
        second = self.service.assess(
            request_id=request.request_id, business_id="BUS-TIA",
            inputs=changed_offer, assessed_at="2026-12-10T12:00:00Z",
        )
        self.assertEqual(
            second.changed_modules,
            (OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY),
        )
        first_results = {item.module: item for item in first.record.results}
        second_results = {item.module: item for item in second.record.results}
        self.assertEqual(
            second_results[OperationalModule.SHIPPING_FEASIBILITY],
            first_results[OperationalModule.SHIPPING_FEASIBILITY],
        )

        changed_selling_price = tuple(
            replace(item, value="1900") if item.key == "selling_price" else item
            for item in changed_offer
        )
        third = self.service.assess(
            request_id=request.request_id, business_id="BUS-TIA",
            inputs=changed_selling_price, assessed_at="2026-12-10T13:00:00Z",
        )
        self.assertEqual(third.changed_modules, (OperationalModule.PROFITABILITY,))
        self.assertEqual(third.record.version, 3)

    def test_concurrent_identical_assessment_reuses_the_winning_version(self):
        racing = RacingAssessmentRepository(self.repository)
        service = OperationalAssessmentService(requests=self.requests, assessments=racing)

        result = service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=input_set(), assessed_at="2026-12-10T11:00:00Z",
        )

        self.assertTrue(result.reused)
        self.assertEqual(result.record.assessment_id, "OPS-CONCURRENT-WINNER")
        self.assertEqual(result.record.version, 1)
        self.assertEqual(result.changed_modules, ())
        self.assertEqual(len(self.repository.list_for_request(
            "REQ-OPS-HISTORY-001", business_id="BUS-TIA",
        )), 1)

    def test_concurrent_different_assessment_advances_from_winning_version(self):
        racing = RacingAssessmentRepository(
            self.repository, winner_has_different_inputs=True,
        )
        service = OperationalAssessmentService(requests=self.requests, assessments=racing)

        result = service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=input_set(), assessed_at="2026-12-10T12:00:00Z",
        )

        self.assertFalse(result.reused)
        self.assertEqual(result.record.version, 2)
        self.assertEqual(result.changed_modules, (OperationalModule.SHIPPING_FEASIBILITY,))
        history = self.repository.list_for_request(
            "REQ-OPS-HISTORY-001", business_id="BUS-TIA",
        )
        self.assertEqual(tuple(item.version for item in history), (2, 1))

    def test_source_appraisal_metadata_is_persisted_and_resumes_only_affected_module(self):
        sourced = tuple(
            replace(
                item,
                origin=OperationalInputOrigin.SOURCE_STATED,
                verification_state=OperationalInputVerificationState.VERIFIED,
                source_evidence_ids=("EVD-CARGO-001",),
                source_published_at="2026-12-09T08:00:00+00:00",
                collected_at="2026-12-10T09:00:00+00:00",
                confidence_note="Issuer record directly states the cargo quantity.",
            ) if item.key == "cargo_quantity" else item
            for item in input_set()
        )
        first = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=sourced, assessed_at="2026-12-10T11:00:00Z",
        )
        stored = self.repository.latest_for_request(
            "REQ-OPS-HISTORY-001", business_id="BUS-TIA",
        )
        cargo = next(item for item in stored.inputs if item.key == "cargo_quantity")
        self.assertEqual(cargo.origin, OperationalInputOrigin.SOURCE_STATED)
        self.assertEqual(cargo.verification_state, OperationalInputVerificationState.VERIFIED)
        self.assertEqual(cargo.source_evidence_ids, ("EVD-CARGO-001",))
        self.assertEqual(cargo.source_published_at, "2026-12-09T08:00:00+00:00")
        self.assertEqual(cargo.collected_at, "2026-12-10T09:00:00+00:00")
        self.assertEqual(cargo.confidence_note, "Issuer record directly states the cargo quantity.")

        changed_provenance = tuple(
            replace(item, confidence_note="The same issuer record was re-appraised.")
            if item.key == "cargo_quantity" else item
            for item in sourced
        )
        second = self.service.assess(
            request_id="REQ-OPS-HISTORY-001", business_id="BUS-TIA",
            inputs=changed_provenance, assessed_at="2026-12-10T12:00:00Z",
        )
        self.assertEqual(second.record.version, 2)
        self.assertEqual(second.changed_modules, (OperationalModule.SHIPPING_FEASIBILITY,))
        self.assertEqual(first.record.results[1], second.record.results[1])

    def test_analyst_assumption_requires_explicit_rationale(self):
        with self.assertRaises(ValueError):
            OperationalInput(
                "offer_price", "100", origin=OperationalInputOrigin.ANALYST_ASSUMPTION,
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



class RacingAssessmentRepository:
    """Injects one concurrent winner before the caller's first insert."""

    def __init__(self, repository, *, winner_has_different_inputs=False):
        self.repository = repository
        self.winner_has_different_inputs = winner_has_different_inputs
        self.injected = False

    def add(self, item):
        if not self.injected:
            self.injected = True
            winner = replace(item, assessment_id="OPS-CONCURRENT-WINNER")
            if self.winner_has_different_inputs:
                fingerprints = tuple(
                    (key, "concurrent-shipping-fingerprint" if key == OperationalModule.SHIPPING_FEASIBILITY.value else value)
                    for key, value in item.module_fingerprints
                )
                winner_inputs = tuple(
                    replace(value, value="900") if value.key == "cargo_quantity" else value
                    for value in item.inputs
                )
                winner = replace(
                    winner,
                    inputs=winner_inputs,
                    module_fingerprints=fingerprints,
                    input_fingerprint="concurrent-winner-fingerprint",
                )
            self.repository.add(winner)
            raise OperationalAssessmentAlreadyExists(item.assessment_id)
        return self.repository.add(item)

    def latest_for_request(self, request_id, *, business_id):
        return self.repository.latest_for_request(request_id, business_id=business_id)

    def list_for_request(self, request_id, *, business_id, limit=100):
        return self.repository.list_for_request(request_id, business_id=business_id, limit=limit)


if __name__ == "__main__":
    unittest.main()
