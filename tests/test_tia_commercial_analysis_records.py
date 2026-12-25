"""Tests for persisted, auditable commercial analysis records."""

import json
import sqlite3
import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from tia.offers import Offer, SQLiteOfferRepository
from tia.analysis import (
    CommercialAnalysisError, CommercialAnalysisService, CostComponent,
    LandedCostScenario, LandedCostStatus, SQLiteCommercialAnalysisRepository,
)
from tia.provenance.models import AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState
from tia.analysis.commercial_codec import dump_commercial_analysis, load_commercial_analysis


def offer(offer_id, price):
    return Offer(
        offer_id=offer_id,
        request_id="REQ-ANL-001",
        counterparty_id=f"CP-{offer_id}",
        scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
        source_reference=f"EMAIL-{offer_id}",
        quoted_at="2026-11-27T12:00:00Z",
        price_per_tonne=Decimal(price),
        currency="USD",
        quantity_min_tonnes=Decimal("500"),
        quantity_max_tonnes=Decimal("1000"),
        incoterm_code="CIF",
        delivery_port="Shanghai",
        quality_specs=(),
        source_evidence_ids=(f"EVD-{offer_id}",),
        created_by="EMP-001",
        created_at="2026-11-27T12:01:00Z",
    )


def scenario(item, components):
    return LandedCostScenario(
        offer=item,
        base_currency="USD",
        offer_fx_rate_to_base=Decimal("1"),
        required_component_keys=("freight", "insurance"),
        cost_components=tuple(components),
        analyst_id="caller-supplied",
        analyzed_at="caller-supplied",
        selling_price_per_tonne=Decimal("1600"),
        selling_price_currency="USD",
        selling_price_fx_rate_to_base=Decimal("1"),
        assumptions=("FX rate supplied by analyst.",),
        excluded_costs=("No costs beyond listed components included.",),
    )


class CommercialAnalysisServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.offers = SQLiteOfferRepository(self.connection)
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.service = CommercialAnalysisService(
            offers=self.offers, analyses=self.analyses,
        )
        self.first = offer("OFF-ANL-001", "1200")
        self.second = offer("OFF-ANL-002", "1250")
        self.offers.create(self.first)
        self.offers.create(self.second)

    def tearDown(self):
        self.connection.close()

    def test_analysis_persists_results_and_exact_input_snapshot(self):
        scenarios = (
            scenario(self.first, (
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            )),
            scenario(self.second, (
                CostComponent("freight", Decimal("90"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            )),
        )
        record = self.service.analyze(
            scenarios, analyst_id="EMP-001",
            analyzed_at="2026-11-27T12:30:00Z",
        )
        self.assertEqual(record.analyst_id, "EMP-001")
        self.assertEqual(record.ranked_offer_ids, ("OFF-ANL-001", "OFF-ANL-002"))
        self.assertTrue(record.ranking_complete)
        self.assertEqual(
            record.scenario_snapshots[0].offer_source_evidence_ids,
            ("EVD-OFF-ANL-001",),
        )
        loaded = self.analyses.get_for_business(
            record.analysis_id, business_id="BUS-TIA",
        )
        self.assertEqual(loaded, record)
        self.assertEqual(
            loaded.scenario_snapshots[0].cost_components[0].amount_per_tonne,
            Decimal("100"),
        )
        self.assertEqual(
            loaded.scenario_snapshots[0].offer_source_evidence_ids,
            ("EVD-OFF-ANL-001",),
        )

    def test_input_provenance_is_bound_to_server_analysis_identity_and_actor(self):
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-FREIGHT-001",
            scope=self.first.scope,
            analysis_id="PENDING_SERVER_ASSIGNMENT",
            offer_id=self.first.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.ASSUMPTION,
            value_text="100",
            recorded_by="UNTRUSTED_HTTP_CALLER",
            recorded_at="2026-11-27T12:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            assumption_rationale="Synthetic analyst assumption.",
        )
        record = self.service.analyze(
            (scenario(self.first, (
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            )),),
            analyst_id="EMP-001",
            analyzed_at="2026-11-27T12:30:00Z",
            input_provenance=(provenance,),
        )
        self.assertNotEqual(record.analysis_id, "PENDING_SERVER_ASSIGNMENT")
        self.assertEqual(record.input_provenance[0].analysis_id, record.analysis_id)
        self.assertEqual(record.input_provenance[0].recorded_by, "EMP-001")
        self.assertEqual(record.input_provenance[0].recorded_at, record.analyzed_at)
        loaded = self.analyses.get_for_business(record.analysis_id, business_id="BUS-TIA")
        self.assertEqual(loaded.input_provenance, record.input_provenance)

    def test_missing_required_cost_keeps_analysis_incomplete_and_unranked(self):
        scenarios = (
            scenario(self.first, (
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            )),
            scenario(self.second, (
                CostComponent("freight", Decimal("90"), "USD", Decimal("1")),
            )),
        )
        unknown_insurance = AnalysisInputProvenance(
            provenance_id="AIP-INSURANCE-UNKNOWN-001",
            scope=self.second.scope,
            analysis_id="PENDING_SERVER_ASSIGNMENT",
            offer_id=self.second.offer_id,
            input_key="insurance",
            input_kind=AnalysisInputKind.INSURANCE,
            value_state=AnalysisInputValueState.UNKNOWN,
            value_text=None,
            recorded_by="UNTRUSTED-CALLER",
            recorded_at="2026-11-27T12:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
        )
        record = self.service.analyze(
            scenarios, analyst_id="EMP-001",
            analyzed_at="2026-11-27T12:30:00Z",
            input_provenance=(unknown_insurance,),
        )
        self.assertFalse(record.ranking_complete)
        self.assertEqual(record.ranked_offer_ids, ())
        self.assertEqual(record.results[1].status, LandedCostStatus.INCOMPLETE)
        self.assertEqual(record.results[1].missing_components, ("insurance",))
        self.assertEqual(record.input_provenance[0].value_state, AnalysisInputValueState.UNKNOWN)
        self.assertIsNone(record.input_provenance[0].value_text)
        restored = self.analyses.get_for_business(record.analysis_id, business_id="BUS-TIA")
        self.assertEqual(restored.input_provenance, record.input_provenance)

    def test_per_tonne_profitability_remains_incomplete_without_explicit_selling_terms(self):
        incomplete_scenario = replace(
            scenario(self.first, (
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            )),
            selling_price_per_tonne=None,
            selling_price_currency=None,
            selling_price_fx_rate_to_base=None,
        )
        record = self.service.analyze(
            (incomplete_scenario,), analyst_id="EMP-001",
            analyzed_at="2026-11-27T12:30:00Z",
        )
        result = record.profitability_results[0]
        self.assertEqual("incomplete", result.status.value)
        self.assertEqual(("selling_price_per_tonne",), result.missing_inputs)
        self.assertIsNone(result.gross_margin_per_tonne)
        self.assertIsNone(record.results[0].gross_margin_per_tonne)
        self.assertEqual("complete", record.results[0].status.value)

    def test_scenarios_must_reference_persisted_offer_snapshots(self):
        modified = offer("OFF-ANL-001", "1300")
        with self.assertRaises(CommercialAnalysisError):
            self.service.analyze(
                (scenario(modified, ()),),
                analyst_id="EMP-001",
                analyzed_at="2026-11-27T12:30:00Z",
            )

    def test_scenarios_must_share_exact_request_and_business_scope(self):
        different_scope = offer("OFF-ANL-002", "1250")
        from dataclasses import replace
        changed = replace(
            different_scope,
            scope=Scope("GRP-OTHER", "CO-OTHER", "BUS-OTHER"),
        )
        with self.assertRaises(CommercialAnalysisError):
            self.service.analyze(
                (scenario(self.first, ()), scenario(changed, ())),
                analyst_id="EMP-001",
                analyzed_at="2026-11-27T12:30:00Z",
            )

    def test_contract_v1_analysis_remains_readable_without_quote_validity_fields(self):
        original = scenario(self.first, (
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
        ))
        record = self.service.analyze(
            (original,), analyst_id="EMP-001", analyzed_at="2026-11-27T12:30:00Z",
        )
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-LEGACY-001",
            scope=record.scope,
            analysis_id=record.analysis_id,
            offer_id=self.first.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.ASSUMPTION,
            value_text="100",
            recorded_by="EMP-001",
            recorded_at="2026-11-27T12:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            assumption_rationale="Legacy codec compatibility fixture.",
        )
        record = replace(record, input_provenance=(provenance,))
        payload = json.loads(dump_commercial_analysis(record))
        for item in payload["input_provenance"]:
            item.pop("source_mapping_refs", None)
        payload["result_contract_version"] = 1
        for snapshot in payload["scenario_snapshots"]:
            snapshot.pop("offer_source_reference", None)
            snapshot.pop("offer_quoted_at", None)
            snapshot.pop("offer_valid_until", None)
            snapshot.pop("offer_version", None)
        legacy = load_commercial_analysis(json.dumps(payload))
        self.assertEqual(1, legacy.result_contract_version)
        self.assertIsNone(legacy.scenario_snapshots[0].offer_valid_until)
        self.assertIsNone(legacy.scenario_snapshots[0].offer_source_reference)
        self.assertEqual(record.profitability_results, legacy.profitability_results)
        self.assertEqual((), legacy.input_provenance[0].source_mapping_refs)

    def test_source_mapping_identity_changes_the_landed_cost_input_fingerprint(self):
        original = scenario(self.first, (
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
        ))
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-FREIGHT-MAPPING",
            scope=self.first.scope,
            analysis_id="AN-PENDING",
            offer_id=self.first.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED,
            value_text="100",
            recorded_by="EMP-001",
            recorded_at="2026-11-27T12:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            source_reference="carrier quote",
            source_evidence_ids=("EV-FREIGHT-001",),
            source_observed_at="2026-11-27T12:00:00Z",
            collected_at="2026-11-27T12:05:00Z",
        )
        before = self.service._calculation_fingerprints((original,), (provenance,))[0]
        after = self.service._calculation_fingerprints(
            (original,), (replace(provenance, source_mapping_refs=("AIEL-001",)),),
        )[0]
        self.assertNotEqual(before, after)


    def test_d03_receipt_binding_refs_are_immutable_provenance_and_fingerprint_inputs(self):
        original = scenario(self.first, (
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
        ))
        source = AnalysisInputProvenance(
            provenance_id="AIP-FREIGHT-D03-001",
            scope=self.first.scope,
            analysis_id="PENDING_SERVER_ASSIGNMENT",
            offer_id=self.first.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED,
            value_text="100",
            recorded_by="UNTRUSTED_HTTP_CALLER",
            recorded_at="2026-11-27T12:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            source_reference="https://carrier.example/quote",
            source_evidence_ids=("TIA-EVD-FREIGHT-001",),
            source_observed_at="2026-11-27T12:00:00Z",
            collected_at="2026-11-27T12:05:00Z",
            source_mapping_refs=("AIEL-FREIGHT-001",),
        )
        without_binding = self.service._calculation_fingerprints((original,), (source,))
        with_binding = self.service._calculation_fingerprints(
            (original,),
            (replace(source, d03_receipt_binding_refs=("TIA-D03-BIND-001",)),),
        )
        self.assertNotEqual(without_binding[0], with_binding[0])
        self.assertNotEqual(without_binding[1], with_binding[1])

        record = self.service.analyze(
            (original,),
            analyst_id="EMP-001",
            analyzed_at="2026-11-27T12:30:00Z",
            input_provenance=(
                replace(source, d03_receipt_binding_refs=("TIA-D03-BIND-001",)),
            ),
        )
        self.assertEqual(
            record.input_provenance[0].d03_receipt_binding_refs,
            ("TIA-D03-BIND-001",),
        )
        restored = self.analyses.get_for_business(
            record.analysis_id, business_id="BUS-TIA",
        )
        self.assertEqual(
            restored.input_provenance[0].d03_receipt_binding_refs,
            ("TIA-D03-BIND-001",),
        )

    def test_assumptions_cannot_claim_d03_receipt_binding_refs(self):
        with self.assertRaisesRegex(ValueError, "assumptions cannot claim D03 byte-read receipt bindings"):
            AnalysisInputProvenance(
                provenance_id="AIP-ASSUMPTION-D03-001",
                scope=self.first.scope,
                analysis_id="AN-001",
                offer_id=self.first.offer_id,
                input_key="freight",
                input_kind=AnalysisInputKind.FREIGHT,
                value_state=AnalysisInputValueState.ASSUMPTION,
                value_text="100",
                recorded_by="EMP-001",
                recorded_at="2026-11-27T12:30:00Z",
                unit="per_tonne",
                currency="USD",
                base_currency="USD",
                assumption_rationale="Explicit synthetic assumption.",
                d03_receipt_binding_refs=("TIA-D03-BIND-001",),
            )


    def test_offer_validity_changes_the_landed_cost_input_fingerprint(self):
        original = scenario(self.first, (
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
        ))
        before = self.service._calculation_fingerprints((original,), ())[0]
        updated_offer = replace(
            self.first, valid_until="2026-12-31T00:00:00Z", version=self.first.version + 1,
        )
        updated_scenario = replace(original, offer=updated_offer)
        after = self.service._calculation_fingerprints((updated_scenario,), ())[0]
        self.assertNotEqual(before, after)

    def test_calculator_contract_is_versioned_and_dispatch_reuses_only_unchanged_modules(self):
        original = scenario(self.first, (
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
        ))
        first = self.service.analyze(
            (original,), analyst_id="EMP-001", analyzed_at="2026-11-27T12:30:00Z",
        )
        self.assertEqual(first.result_contract_version, 2)
        self.assertEqual(first.landed_cost_calculator_id, "tia.landed_cost")
        self.assertEqual(first.profitability_calculator_id, "tia.profitability")
        self.assertEqual(len(first.landed_cost_input_fingerprint), 64)
        self.assertEqual(len(first.profitability_input_fingerprint), 64)
        self.assertEqual(first.profitability_results[0].gross_margin_per_tonne, Decimal("280"))
        self.assertEqual(first.results[0].gross_margin_per_tonne, Decimal("280"))

        selling_changed = replace(original, selling_price_per_tonne=Decimal("1700"))
        second = self.service.analyze(
            (selling_changed,), analyst_id="EMP-001", analyzed_at="2026-11-27T12:31:00Z",
        )
        self.assertEqual(second.landed_cost_input_fingerprint, first.landed_cost_input_fingerprint)
        self.assertNotEqual(second.profitability_input_fingerprint, first.profitability_input_fingerprint)
        self.assertEqual(second.landed_cost_reused_from_analysis_id, first.analysis_id)
        self.assertIsNone(second.profitability_reused_from_analysis_id)
        self.assertEqual(second.results[0].total_landed_cost_per_tonne, first.results[0].total_landed_cost_per_tonne)
        self.assertEqual(second.profitability_results[0].gross_margin_per_tonne, Decimal("380"))

        third = self.service.analyze(
            (selling_changed,), analyst_id="EMP-001", analyzed_at="2026-11-27T12:32:00Z",
        )
        self.assertEqual(third.landed_cost_input_fingerprint, second.landed_cost_input_fingerprint)
        self.assertEqual(third.profitability_input_fingerprint, second.profitability_input_fingerprint)
        self.assertIsNotNone(third.landed_cost_reused_from_analysis_id)
        self.assertIsNotNone(third.profitability_reused_from_analysis_id)
        self.assertEqual(third.profitability_results, second.profitability_results)

        cost_changed = replace(
            selling_changed,
            cost_components=(
                CostComponent("freight", Decimal("110"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            ),
        )
        fourth = self.service.analyze(
            (cost_changed,), analyst_id="EMP-001", analyzed_at="2026-11-27T12:33:00Z",
        )
        self.assertNotEqual(fourth.landed_cost_input_fingerprint, third.landed_cost_input_fingerprint)
        self.assertIsNone(fourth.landed_cost_reused_from_analysis_id)
        self.assertIsNone(fourth.profitability_reused_from_analysis_id)
        self.assertEqual(fourth.results[0].total_landed_cost_per_tonne, Decimal("1330"))
        self.assertEqual(fourth.profitability_results[0].gross_margin_per_tonne, Decimal("370"))

        loaded = self.analyses.get_for_business(fourth.analysis_id, business_id="BUS-TIA")
        self.assertEqual(loaded, fourth)
        self.assertEqual(loaded.profitability_results, fourth.profitability_results)
        self.assertEqual(loaded.landed_cost_input_fingerprint, fourth.landed_cost_input_fingerprint)

    def test_analysis_history_is_business_scoped(self):
        record = self.service.analyze(
            (scenario(self.first, (
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            )),),
            analyst_id="EMP-001",
            analyzed_at="2026-11-27T12:30:00Z",
        )
        self.assertEqual(
            self.analyses.list_for_request(
                "REQ-ANL-001", business_id="BUS-OTHER",
            ),
            (),
        )


if __name__ == "__main__":
    unittest.main()
