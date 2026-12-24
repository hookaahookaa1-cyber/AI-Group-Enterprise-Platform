"""Integrated acceptance tests for the seven optional TIA operational modules."""
import unittest

from group_foundation.models import Scope
from tia.requests import (
    BuyerMode, OperationalModule, ProductRequirements, TradeRequest, TradeType,
)
from tia.analysis.operational import (
    OperationalAnalysisEngine, OperationalAnalysisStatus, OperationalInput,\n    OperationalInputVerificationState,
)


def request_with(*modules):
    return TradeRequest(
        request_id="REQ-OPS-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        title="Integrated operational analysis acceptance",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements("Crude Fish Oil"),
        target_countries=(),
        created_by="EMP-001",
        created_at="2026-12-10T10:00:00Z",
        trade_type=TradeType.CROSS_TRADE,
        supplier_countries=("Peru", "Morocco", "Mauritania"),
        buyer_country="China",
        destination_country="China",
        destination_ports=("Shenzhen", "Shanghai"),
        selected_operational_modules=tuple(modules),
    )


def inputs_for(keys):
    return tuple(OperationalInput(key, f"verified:{key}", f"SRC-{key}", "2026-12-10")
                 for key in keys)


class OperationalAnalysisEngineAcceptanceTests(unittest.TestCase):
    def test_seven_modules_are_independent_and_missing_inputs_are_module_local(self):
        selected = tuple(OperationalModule)
        request = request_with(*selected)
        supplied = inputs_for((
            "origin_port", "destination_port", "cargo_description", "cargo_quantity",
            "ready_date", "transport_mode",
            "offer_price", "offer_currency", "offer_fx_rate", "required_cost_components",
            "landed_cost_analysis_ref", "selling_price", "selling_currency",
            "selling_fx_rate", "saleable_quantity",
            "product_classification", "origin_country", "destination_country", "end_use",
            "parties_screening_status", "official_rule_evidence_ref", "qualified_review_ref",
            "hs_code", "customs_regime", "customs_value", "customs_value_currency",
            "incoterm", "official_tariff_evidence_ref",
            "cargo_weight_or_volume", "cargo_value", "cargo_currency", "insurance_coverage",
            "transaction_structure", "legal_entities", "relevant_jurisdictions",
            "title_transfer", "tax_base", "tax_base_currency", "official_tax_evidence_ref",
            "qualified_tax_review_ref",
        ))
        assessment = OperationalAnalysisEngine.assess(
            request, supplied, assessed_at="2026-12-10T11:00:00Z",
        )
        self.assertEqual(len(assessment.results), 7)
        by_module = {item.module: item for item in assessment.results}
        self.assertEqual(
            by_module[OperationalModule.SHIPPING_FEASIBILITY].status,
            OperationalAnalysisStatus.READY_FOR_ANALYST,
        )
        self.assertEqual(
            by_module[OperationalModule.LANDED_COST].status,
            OperationalAnalysisStatus.READY_FOR_ANALYST,
        )
        self.assertEqual(
            by_module[OperationalModule.PROFITABILITY].status,
            OperationalAnalysisStatus.READY_FOR_ANALYST,
        )
        self.assertEqual(
            by_module[OperationalModule.LICENSING_COMPLIANCE].status,
            OperationalAnalysisStatus.REVIEW_REQUIRED,
        )
        self.assertEqual(
            by_module[OperationalModule.CUSTOMS_TRADE].status,
            OperationalAnalysisStatus.REVIEW_REQUIRED,
        )
        self.assertEqual(
            by_module[OperationalModule.FREIGHT_INSURANCE].status,
            OperationalAnalysisStatus.READY_FOR_ANALYST,
        )
        self.assertEqual(
            by_module[OperationalModule.TAX].status,
            OperationalAnalysisStatus.REVIEW_REQUIRED,
        )

    def test_missing_tax_data_does_not_block_shipping_or_landed_cost_readiness(self):
        request = request_with(
            OperationalModule.SHIPPING_FEASIBILITY,
            OperationalModule.LANDED_COST,
            OperationalModule.TAX,
        )
        supplied = inputs_for((
            "origin_port", "destination_port", "cargo_description", "cargo_quantity",
            "ready_date", "transport_mode",
            "offer_price", "offer_currency", "offer_fx_rate", "required_cost_components",
        ))
        assessment = OperationalAnalysisEngine.assess(
            request, supplied, assessed_at="2026-12-10T11:00:00Z",
        )
        by_module = {item.module: item for item in assessment.results}
        self.assertEqual(by_module[OperationalModule.SHIPPING_FEASIBILITY].status,
                         OperationalAnalysisStatus.READY_FOR_ANALYST)
        self.assertEqual(by_module[OperationalModule.LANDED_COST].status,
                         OperationalAnalysisStatus.READY_FOR_ANALYST)
        tax = by_module[OperationalModule.TAX]
        self.assertEqual(tax.status, OperationalAnalysisStatus.INCOMPLETE)
        self.assertIn("official_tax_evidence_ref", tax.missing_inputs)
        self.assertIn("tax_base", tax.missing_inputs)

    def test_unselected_modules_are_reported_without_becoming_blockers(self):
        request = request_with(OperationalModule.SHIPPING_FEASIBILITY)
        assessment = OperationalAnalysisEngine.assess(
            request, (), assessed_at="2026-12-10T11:00:00Z",
        )
        by_module = {item.module: item for item in assessment.results}
        self.assertEqual(by_module[OperationalModule.SHIPPING_FEASIBILITY].status,
                         OperationalAnalysisStatus.INCOMPLETE)
        self.assertEqual(by_module[OperationalModule.TAX].status,
                         OperationalAnalysisStatus.NOT_SELECTED)
        self.assertEqual(len(assessment.selected_results), 1)

    def test_expired_required_input_is_stale_and_blocks_ready_status(self):
        request = request_with(OperationalModule.SHIPPING_FEASIBILITY)
        supplied = (
            OperationalInput("origin_port", "Callao"),
            OperationalInput("destination_port", "Shenzhen"),
            OperationalInput("cargo_description", "Crude fish oil"),
            OperationalInput(
                "cargo_quantity", "500 MT",
                valid_until="2026-12-23T23:59:59Z",
            ),
            OperationalInput("ready_date", "2027-01-15"),
            OperationalInput("transport_mode", "ocean"),
        )
        assessment = OperationalAnalysisEngine.assess(
            request, supplied, assessed_at="2026-12-24T00:00:00Z",
        )
        shipping = next(
            item for item in assessment.results
            if item.module is OperationalModule.SHIPPING_FEASIBILITY
        )
        self.assertEqual(shipping.status, OperationalAnalysisStatus.STALE_INPUTS)
        self.assertEqual(shipping.stale_inputs, ("cargo_quantity",))
        self.assertEqual(shipping.missing_inputs, ())

    def test_explicitly_stale_input_blocks_readiness_even_without_expiry_timestamp(self):
        request = request_with(OperationalModule.SHIPPING_FEASIBILITY)
        supplied = (
            OperationalInput("origin_port", "Callao"),
            OperationalInput("destination_port", "Shenzhen"),
            OperationalInput("cargo_description", "Crude fish oil"),
            OperationalInput(
                "cargo_quantity", "500 MT",
                verification_state=OperationalInputVerificationState.STALE,
            ),
            OperationalInput("ready_date", "2027-01-15"),
            OperationalInput("transport_mode", "ocean"),
        )
        assessment = OperationalAnalysisEngine.assess(
            request, supplied, assessed_at="2026-12-24T00:00:00Z",
        )
        shipping = next(
            item for item in assessment.results
            if item.module is OperationalModule.SHIPPING_FEASIBILITY
        )
        self.assertEqual(shipping.status, OperationalAnalysisStatus.STALE_INPUTS)
        self.assertEqual(shipping.stale_inputs, ("cargo_quantity",))

    def test_duplicate_input_keys_are_rejected(self):
        request = request_with(OperationalModule.TAX)
        with self.assertRaises(ValueError):
            OperationalAnalysisEngine.assess(
                request,
                (OperationalInput("tax_base", "100"), OperationalInput("tax_base", "200")),
                assessed_at="2026-12-10T11:00:00Z",
            )

    def test_legal_and_tax_modules_always_declare_qualified_review_requirement(self):
        request = request_with(*tuple(OperationalModule))
        assessment = OperationalAnalysisEngine.assess(
            request, (), assessed_at="2026-12-10T11:00:00Z",
        )
        by_module = {item.module: item for item in assessment.results}
        for module in (
            OperationalModule.LICENSING_COMPLIANCE,
            OperationalModule.CUSTOMS_TRADE,
            OperationalModule.TAX,
        ):
            self.assertTrue(by_module[module].qualified_review_required)
            self.assertTrue(by_module[module].limitations)


if __name__ == "__main__":
    unittest.main()
