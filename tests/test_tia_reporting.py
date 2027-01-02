"""Tests for complete, traceable TIA request-to-report generation."""

import sqlite3
import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from tia.analysis import (
    CommercialAnalysisService, CostComponent, LandedCostScenario,
    RiskDisposition, RiskFlag, RiskReviewService, RiskSeverity,
    SQLiteCommercialAnalysisRepository, SQLiteRiskReviewRepository,
)
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository
from tia.discovery import (
    CandidateSeed, DiscoveryCandidate, SQLiteDiscoveryRepository,
)
from tia.evidence import EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.offers import Offer, SQLiteOfferRepository
from tia.outreach import RFQDraft, SQLiteRFQRepository
from tia.reporting import TIAReportService, SQLiteTIAReportRepository
from tia.requests.sqlite_repository import TradeRequestNotFound
from tia.requests import (
    BuyerMode, OperationalModule, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest,
)
from tia.verification import CounterpartyVerificationService, SQLiteVerificationRepository, VerificationOutcome


class TIAReportServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.scope = Scope("GRP-001", "CO-001", "BUS-TIA")
        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.discovery = SQLiteDiscoveryRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.verifications = SQLiteVerificationRepository(self.connection)
        self.offers = SQLiteOfferRepository(self.connection)
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.risk_records = SQLiteRiskReviewRepository(self.connection)
        self.rfqs = SQLiteRFQRepository(self.connection)
        self.reports = SQLiteTIAReportRepository(self.connection)

        self.request = TradeRequest(
            request_id="REQ-REPORT-001",
            scope=self.scope,
            title="Crude Fish Oil — Food-Grade Raw Material",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
            target_countries=("Peru", "Morocco"),
            annual_quantity_tonnes=Decimal("30000"),
            trial_lot_min_tonnes=Decimal("500"),
            trial_lot_max_tonnes=Decimal("1000"),
            open_questions=("Confirm TOTOX requirement with buyer.",),
            created_by="EMP-001",
            created_at="2026-11-27T14:00:00Z",
        )
        self.requests.create(self.request)
        seed = CandidateSeed(
            legal_name="Pacific Marine Oils S.A.",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
            source_url="https://directory.example.org/pacific",
            source_name="Public supplier directory",
            discovered_at="2026-11-27T14:05:00Z",
            website_url="https://supplier.example",
        )
        self.discovery.add(DiscoveryCandidate.from_seed(
            candidate_id="DCR-001", request=self.request, seed=seed,
        ))
        self.counterparty = CounterpartyProfile(
            counterparty_id="CP-REPORT-001",
            scope=self.scope,
            legal_name=seed.legal_name,
            country=seed.country,
            roles=seed.roles,
            source_refs=(seed.source_url,),
            website_url=seed.website_url,
        )
        self.counterparties.create(self.counterparty)
        self.source = EvidenceItem(
            evidence_id="EV-REPORT-001",
            scope=self.scope,
            subject_type="counterparty",
            subject_id=self.counterparty.counterparty_id,
            claim_key="export_activity",
            source_url="https://supplier.example/exports",
            source_name="Supplier export page",
            collected_at="2026-11-27T14:10:00Z",
            observation="Supplier website lists export activity.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.evidence.add_evidence(self.source)
        self.verification_service = CounterpartyVerificationService(
            self.evidence, self.verifications,
        )
        self.verification_service.record(
            business_id="BUS-TIA",
            group_id="GRP-001",
            counterparty_id=self.counterparty.counterparty_id,
            criterion_key="export_activity",
            outcome=VerificationOutcome.CONFIRMED,
            evidence_ids=("EV-REPORT-001",),
            rationale="Website statement reviewed; independent corroboration remains a separate item.",
            reviewed_by="EMP-001",
            reviewed_at="2026-11-27T14:15:00Z",
        )
        self.rfqs.create(RFQDraft(
            rfq_id="RFQ-REPORT-001",
            request_id=self.request.request_id,
            counterparty_id=self.counterparty.counterparty_id,
            scope=self.scope,
            subject="Request for Quotation",
            body="Please provide formal quote and documents.",
            requested_quantity_tonnes=Decimal("1000"),
            requested_delivery_terms="CIF",
            destination_port="Shanghai",
            requested_documents=("COA",),
            open_questions=("Confirm offer validity.",),
            created_by="EMP-001",
            created_at="2026-11-27T14:20:00Z",
        ))
        self.offer = Offer(
            offer_id="OFF-REPORT-001",
            request_id=self.request.request_id,
            counterparty_id=self.counterparty.counterparty_id,
            scope=self.scope,
            source_reference="EMAIL-REPORT-001",
            quoted_at="2026-11-27T14:25:00Z",
            price_per_tonne=Decimal("1250"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Shanghai",
            quality_specs=(),
            source_evidence_ids=("EV-REPORT-001",),
            created_by="EMP-001",
            created_at="2026-11-27T14:26:00Z",
            open_questions=("Confirm payment terms.",),
        )
        self.offers.create(self.offer)
        self.analysis_service = CommercialAnalysisService(
            offers=self.offers, analyses=self.analyses,
        )
        self.analysis_service.analyze(
            (LandedCostScenario(
                offer=self.offer,
                base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="EMP-001",
                analyzed_at="2026-11-27T14:30:00Z",
            ),),
            analyst_id="EMP-001",
            analyzed_at="2026-11-27T14:30:00Z",
        )
        self.risk_service = RiskReviewService(
            offers=self.offers, evidence=self.evidence, reviews=self.risk_records,
        )
        self.risk_service.record(
            offer_id=self.offer.offer_id,
            business_id="BUS-TIA",
            reviewer_id="EMP-001",
            reviewed_at="2026-11-27T14:35:00Z",
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Independent export corroboration is still required.",
            flags=(RiskFlag(
                risk_key="export_activity",
                severity=RiskSeverity.MEDIUM,
                rationale="Website evidence is not independent corroboration.",
                evidence_ids=("EV-REPORT-001",),
                mitigation="Obtain independent registry or shipment evidence.",
            ),),
        )
        self.service = TIAReportService(
            requests=self.requests,
            discovery=self.discovery,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risk_records,
            rfqs=self.rfqs,
            reports=self.reports,
        )

    def tearDown(self):
        self.connection.close()

    def test_report_aggregates_all_modules_and_preserves_traceability(self):
        report = self.service.generate(
            request_id=self.request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-11-27T14:40:00Z",
        )
        self.assertEqual(report.discovery_candidate_ids, ("DCR-001",))
        self.assertEqual(report.counterparty_ids, ("CP-REPORT-001",))
        self.assertEqual(report.rfq_ids, ("RFQ-REPORT-001",))
        self.assertEqual(report.offer_ids, ("OFF-REPORT-001",))
        self.assertEqual(report.evidence_ids, ("EV-REPORT-001",))
        self.assertIn("Confirm TOTOX requirement with buyer.", report.open_items)
        self.assertIn("Confirm offer validity.", report.open_items)
        self.assertIn("Confirm payment terms.", report.open_items)
        self.assertIn("EV-REPORT-001", report.markdown)
        self.assertIn("HOLD_FOR_CLARIFICATION", report.markdown.upper())
        self.assertIn("not a legal or regulatory certification", report.markdown)

    def test_progressive_product_requirements_are_reported_for_all_pilot_families(self):
        from dataclasses import replace

        cases = (
            ("REQ-REPORT-FISH", "Crude Fish Oil", "crude_fish_oil",
             ("epa_dha_min_pct", "ffa_max_pct", "totox_max"), "origin_countries"),
            ("REQ-REPORT-COAL", "Thermal Coal", "coal",
             ("gross_calorific_value", "sulfur_max_pct", "ash_max_pct", "moisture_max_pct"),
             "destination_country"),
            ("REQ-REPORT-APPLES", "Polish Apples", "apples",
             ("variety", "grade_or_intended_use", "packaging", "harvest_season"),
             "destination_country"),
        )

        for request_id, product_name, family, matching_fields, qualification_field in cases:
            with self.subTest(product_family=family):
                request = replace(
                    self.request,
                    request_id=request_id,
                    title=f"{product_name} pilot request",
                    product=ProductRequirements(product_name),
                )
                self.requests.create(request)
                report = self.service.generate(
                    request_id=request_id,
                    business_id="BUS-TIA",
                    generated_by="EMP-001",
                    generated_at="2026-12-15T21:00:00Z",
                )
                section = next(
                    item for item in report.sections
                    if item.heading == "1A. Progressive Product Requirements"
                )
                self.assertIn(f"Product family: {family}", section.body)
                self.assertIn("product_matching: INCOMPLETE", section.body)
                self.assertIn("commercial_qualification: INCOMPLETE", section.body)
                for field in matching_fields:
                    self.assertIn(field, section.body)
                self.assertIn(qualification_field, section.body)
                self.assertTrue(any(
                    question in report.open_items
                    for question in (
                        "What minimum EPA+DHA percentage is required?",
                        "What gross calorific value is required, and on which basis?",
                        "Which apple variety or acceptable varieties are required?",
                    )
                ))
                if family != "crude_fish_oil":
                    self.assertNotIn("totox_max", section.body)
                if family == "crude_fish_oil":
                    self.assertNotIn("gross_calorific_value", section.body)
                elif family == "coal":
                    self.assertNotIn("harvest_season", section.body)
                else:
                    self.assertNotIn("sulfur_max_pct", section.body)

    def test_unverified_criteria_are_explicit_open_items_without_evidence(self):
        check = self.verification_service.record(
            business_id="BUS-TIA",
            group_id="GRP-001",
            counterparty_id=self.counterparty.counterparty_id,
            criterion_key="production_capacity",
            outcome=VerificationOutcome.UNVERIFIED,
            evidence_ids=(),
            rationale="No current production records have been received.",
            reviewed_by="EMP-001",
            reviewed_at="2026-11-27T14:16:00Z",
            scope=self.scope,
        )
        report = self.service.generate(
            request_id=self.request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-11-27T14:40:00Z",
        )
        self.assertEqual(check.evidence_ids, ())
        self.assertIn("production_capacity: unverified", report.markdown)
        self.assertIn(
            "CP-REPORT-001: criterion production_capacity is unverified; collect and review source evidence.",
            report.open_items,
        )
        verification_section = next(section for section in report.sections if section.heading == "4. Verification Checks")
        self.assertIn("production_capacity: unverified", verification_section.body)

    def test_report_exposes_only_the_persisted_linked_profitability_outputs(self):
        from tia.analysis.operational import OperationalInput
        from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
        from tia.analysis.operational_service import OperationalAssessmentService
        from tia.requests import OperationalModule

        request = replace(
            self.request,
            request_id="REQ-REPORT-PROFITABILITY",
            selected_operational_modules=(
                OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY,
            ),
        )
        self.requests.create(request)
        offer = replace(
            self.offer,
            offer_id="OFF-REPORT-PROFITABILITY",
            request_id=request.request_id,
        )
        self.offers.create(offer)
        analysis = self.analysis_service.analyze(
            (LandedCostScenario(
                offer=offer,
                base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="EMP-001",
                analyzed_at="2026-12-24T10:00:00Z",
                selling_price_per_tonne=Decimal("1600"),
                selling_price_currency="USD",
                selling_price_fx_rate_to_base=Decimal("1"),
            ),),
            analyst_id="EMP-001",
            analyzed_at="2026-12-24T10:00:00Z",
        )
        inputs = (
            OperationalInput("offer_price", "1250"),
            OperationalInput("offer_currency", "USD"),
            OperationalInput("offer_fx_rate", "1"),
            OperationalInput("required_cost_components", "freight,insurance"),
            OperationalInput("landed_cost_analysis_ref", analysis.analysis_id),
            OperationalInput("selling_price", "1600"),
            OperationalInput("selling_currency", "USD"),
            OperationalInput("selling_fx_rate", "1"),
            OperationalInput("saleable_quantity", "500"),
        )
        operational_repository = SQLiteOperationalAssessmentRepository(self.connection)
        assessment_service = OperationalAssessmentService(
            requests=self.requests,
            assessments=operational_repository,
            commercial_analyses=self.analyses,
        )
        assessment_service.assess(
            request_id=request.request_id,
            business_id="BUS-TIA",
            inputs=inputs,
            assessed_at="2026-12-24T10:05:00Z",
        )
        service = TIAReportService(
            requests=self.requests,
            discovery=self.discovery,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risk_records,
            rfqs=self.rfqs,
            reports=self.reports,
            operational_assessments=operational_repository,
        )
        report = service.generate(
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-12-24T10:10:00Z",
        )
        section = next(
            item for item in report.sections
            if item.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        )
        self.assertIn(analysis.analysis_id, section.body)
        self.assertIn("1370 USD/tonne", section.body)
        self.assertIn("230 USD/tonne", section.body)
        self.assertIn("14.375", section.body)
        self.assertIn("No total-deal profit is projected", section.body)

    def test_latest_operational_report_surfaces_expired_input_as_open_item(self):
        from dataclasses import replace
        from tia.analysis.operational import OperationalAnalysisEngine, OperationalInput
        from tia.analysis.operational_records import OperationalAssessmentRecord
        from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
        from tia.requests import OperationalModule

        request = replace(
            self.request,
            request_id="REQ-REPORT-STALE",
            selected_operational_modules=(OperationalModule.SHIPPING_FEASIBILITY,),
        )
        self.requests.create(request)
        inputs = (
            OperationalInput("origin_port", "Callao"),
            OperationalInput("destination_port", "Shenzhen"),
            OperationalInput("cargo_description", "Crude fish oil"),
            OperationalInput("cargo_quantity", "500 MT", valid_until="2026-12-23T23:59:59Z"),
            OperationalInput("ready_date", "2027-01-15"),
            OperationalInput("transport_mode", "ocean"),
        )
        assessed_at = "2026-12-24T00:00:00Z"
        assessment = OperationalAnalysisEngine.assess(
            request, inputs, assessed_at=assessed_at,
        )
        operational_repository = SQLiteOperationalAssessmentRepository(self.connection)
        operational_repository.add(OperationalAssessmentRecord(
            assessment_id="OPS-REPORT-STALE",
            request_id=request.request_id,
            scope=request.scope,
            version=1,
            assessed_at=assessed_at,
            inputs=inputs,
            results=assessment.results,
            module_fingerprints=tuple((module.value, "fp-" + module.value) for module in OperationalModule),
            input_fingerprint="fp-stale-report",
        ))
        service = TIAReportService(
            requests=self.requests,
            discovery=self.discovery,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risk_records,
            rfqs=self.rfqs,
            reports=self.reports,
            operational_assessments=operational_repository,
        )
        report = service.generate(
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-12-24T00:05:00Z",
        )
        self.assertIn(
            "Operational module shipping_feasibility has stale inputs; refresh: cargo_quantity",
            report.open_items,
        )
        self.assertIn("stale inputs: cargo_quantity", report.markdown)

    def test_stale_input_refresh_clears_latest_stale_item_and_preserves_history(self):
        from tia.analysis.operational import OperationalInput
        from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
        from tia.analysis.operational_service import OperationalAssessmentService
        from tia.requests import OperationalModule

        request = replace(
            self.request,
            request_id="REQ-REPORT-STALE-REFRESH",
            selected_operational_modules=(OperationalModule.SHIPPING_FEASIBILITY,),
        )
        self.requests.create(request)
        operational_repository = SQLiteOperationalAssessmentRepository(self.connection)
        assessment_service = OperationalAssessmentService(
            requests=self.requests,
            assessments=operational_repository,
        )
        base_inputs = (
            OperationalInput("origin_port", "Callao"),
            OperationalInput("destination_port", "Shanghai"),
            OperationalInput("cargo_description", "Crude fish oil"),
            OperationalInput("ready_date", "2027-01-15"),
            OperationalInput("transport_mode", "ocean"),
        )
        stale_inputs = base_inputs + (
            OperationalInput(
                "cargo_quantity", "500 MT",
                valid_until="2026-12-23T23:59:59Z",
            ),
        )
        stale_run = assessment_service.assess(
            request_id=request.request_id,
            business_id="BUS-TIA",
            inputs=stale_inputs,
            assessed_at="2026-12-24T00:00:00Z",
        )
        self.assertEqual(stale_run.record.version, 1)
        self.assertEqual(stale_run.record.results[0].status.value, "stale_inputs")

        service = TIAReportService(
            requests=self.requests,
            discovery=self.discovery,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risk_records,
            rfqs=self.rfqs,
            reports=self.reports,
            operational_assessments=operational_repository,
        )
        stale_report = service.generate(
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-12-24T00:05:00Z",
        )
        stale_item = (
            "Operational module shipping_feasibility has stale inputs; refresh: cargo_quantity"
        )
        self.assertIn(stale_item, stale_report.open_items)

        refreshed_inputs = base_inputs + (
            OperationalInput(
                "cargo_quantity", "520 MT",
                valid_until="2026-12-31T23:59:59Z",
            ),
        )
        refreshed_run = assessment_service.assess(
            request_id=request.request_id,
            business_id="BUS-TIA",
            inputs=refreshed_inputs,
            assessed_at="2026-12-24T01:00:00Z",
        )
        self.assertEqual(refreshed_run.record.version, 2)
        self.assertEqual(refreshed_run.changed_modules, (OperationalModule.SHIPPING_FEASIBILITY,))
        self.assertEqual(refreshed_run.record.results[0].status.value, "ready_for_analyst")

        refreshed_report = service.generate(
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-12-24T01:05:00Z",
        )
        self.assertNotIn(stale_item, refreshed_report.open_items)
        self.assertIn(stale_item, stale_report.open_items)
        self.assertEqual(stale_report.generated_at, "2026-12-24T00:05:00Z")
        self.assertEqual(refreshed_report.generated_at, "2026-12-24T01:05:00Z")
        history = operational_repository.list_for_request(
            request.request_id, business_id="BUS-TIA",
        )
        self.assertEqual(tuple(item.version for item in history), (2, 1))
        stale_quantity = next(item for item in history[1].inputs if item.key == "cargo_quantity")
        refreshed_quantity = next(item for item in history[0].inputs if item.key == "cargo_quantity")
        self.assertEqual(stale_quantity.valid_until, "2026-12-23T23:59:59Z")
        self.assertEqual(refreshed_quantity.valid_until, "2026-12-31T23:59:59Z")

    def test_latest_open_items_refresh_without_rewriting_historical_report(self):
        from tia.analysis.operational import OperationalInput
        from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
        from tia.analysis.operational_service import OperationalAssessmentService
        from tia.requests import OperationalModule

        request = replace(
            self.request,
            request_id="REQ-REPORT-OPEN-ITEM-HISTORY",
            selected_operational_modules=(OperationalModule.SHIPPING_FEASIBILITY,),
        )
        self.requests.create(request)
        operational_repository = SQLiteOperationalAssessmentRepository(self.connection)
        assessment_service = OperationalAssessmentService(
            requests=self.requests,
            assessments=operational_repository,
        )
        initial_inputs = (
            OperationalInput("origin_port", "Callao"),
            OperationalInput("destination_port", "Shanghai"),
            OperationalInput("cargo_description", "Crude fish oil"),
            OperationalInput("ready_date", "2027-01-15"),
            OperationalInput("transport_mode", "ocean"),
        )
        first_run = assessment_service.assess(
            request_id=request.request_id,
            business_id="BUS-TIA",
            inputs=initial_inputs,
            assessed_at="2026-12-24T10:00:00Z",
        )
        self.assertEqual(first_run.record.version, 1)
        self.assertEqual(first_run.record.results[0].status.value, "incomplete")

        service = TIAReportService(
            requests=self.requests,
            discovery=self.discovery,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risk_records,
            rfqs=self.rfqs,
            reports=self.reports,
            operational_assessments=operational_repository,
        )
        first_report = service.generate(
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-12-24T10:05:00Z",
        )
        stale_open_item = (
            "Operational module shipping_feasibility is incomplete; missing: cargo_quantity"
        )
        self.assertIn(stale_open_item, first_report.open_items)

        completed_inputs = initial_inputs + (
            OperationalInput("cargo_quantity", "500 MT"),
        )
        second_run = assessment_service.assess(
            request_id=request.request_id,
            business_id="BUS-TIA",
            inputs=completed_inputs,
            assessed_at="2026-12-24T11:00:00Z",
        )
        self.assertEqual(second_run.record.version, 2)
        self.assertEqual(second_run.changed_modules, (OperationalModule.SHIPPING_FEASIBILITY,))
        self.assertEqual(second_run.record.results[0].status.value, "ready_for_analyst")

        second_report = service.generate(
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-12-24T11:05:00Z",
        )
        self.assertNotIn(stale_open_item, second_report.open_items)
        self.assertIn(stale_open_item, first_report.open_items)
        self.assertEqual(first_report.generated_at, "2026-12-24T10:05:00Z")
        self.assertEqual(second_report.generated_at, "2026-12-24T11:05:00Z")
        latest = operational_repository.list_for_request(
            request.request_id, business_id="BUS-TIA",
        )
        self.assertEqual(tuple(item.version for item in latest), (2, 1))

    def test_latest_operational_summary_exposes_module_provenance_and_dependency(self):
        from tia.analysis.operational import OperationalAnalysisEngine, OperationalInput
        from tia.analysis.operational_records import OperationalAssessmentRecord
        from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
        from tia.requests import OperationalModule

        request = replace(
            self.request,
            request_id="REQ-REPORT-DEPENDENCY",
            selected_operational_modules=(
                OperationalModule.SHIPPING_FEASIBILITY,
                OperationalModule.LANDED_COST,
                OperationalModule.PROFITABILITY,
            ),
        )
        self.requests.create(request)
        inputs = tuple(
            OperationalInput(key, value, source_reference="OWNER-INPUT-001")
            for key, value in (
                ("origin_port", "Callao"),
                ("destination_port", "Shanghai"),
                ("cargo_description", "Crude fish oil"),
                ("cargo_quantity", "500 MT"),
                ("ready_date", "2027-01-15"),
                ("transport_mode", "ocean"),
                ("offer_price", "1250"),
                ("offer_currency", "USD"),
                ("offer_fx_rate", "1"),
                ("required_cost_components", "freight,duty,insurance"),
                ("landed_cost_analysis_ref", "LC-001"),
                ("selling_price", "1800"),
                ("selling_currency", "USD"),
                ("selling_fx_rate", "1"),
                ("saleable_quantity", "500"),
            )
        )
        assessed_at = "2026-12-24T12:00:00Z"
        assessment = OperationalAnalysisEngine.assess(
            request, inputs, assessed_at=assessed_at,
        )
        operational_repository = SQLiteOperationalAssessmentRepository(self.connection)
        operational_repository.add(OperationalAssessmentRecord(
            assessment_id="OPS-REPORT-DEPENDENCY",
            request_id=request.request_id,
            scope=request.scope,
            version=1,
            assessed_at=assessed_at,
            inputs=inputs,
            results=assessment.results,
            module_fingerprints=tuple((module.value, "fp-" + module.value) for module in OperationalModule),
            input_fingerprint="fp-report-dependency",
        ))
        service = TIAReportService(
            requests=self.requests,
            discovery=self.discovery,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risk_records,
            rfqs=self.rfqs,
            reports=self.reports,
            operational_assessments=operational_repository,
        )
        report = service.generate(
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-12-24T12:05:00Z",
        )
        summary = next(
            section for section in report.sections
            if section.heading == "7B. Latest Operational State & Dependency Impact"
        )
        self.assertIn("shipping_feasibility: ready_for_analyst", summary.body)
        self.assertIn("landed_cost: ready_for_analyst", summary.body)
        self.assertIn("profitability: ready_for_analyst", summary.body)
        self.assertIn("Declared dependency: PROFITABILITY depends on LANDED_COST", summary.body)
        self.assertIn("offer_price: origin=unclassified", summary.body)
        self.assertIn("source=OWNER-INPUT-001", summary.body)
        self.assertIn("numeric recalculation", summary.body)

    def test_report_round_trip_and_business_scope(self):
        report = self.service.generate(
            request_id=self.request.request_id,
            business_id="BUS-TIA",
            generated_by="EMP-001",
            generated_at="2026-11-27T14:40:00Z",
        )
        self.assertEqual(
            self.reports.get_for_business(report.report_id, business_id="BUS-TIA"),
            report,
        )
        from tia.reporting import TIAReportNotFound
        with self.assertRaises(TIAReportNotFound):
            self.reports.get_for_business(report.report_id, business_id="BUS-OTHER")

    def test_report_rejects_same_business_verification_with_wrong_group_scope(self):
        original = self.verifications.list_for_counterparty(
            self.counterparty.counterparty_id, business_id="BUS-TIA",
        )
        wrong_scope = Scope("GRP-OTHER", "CO-001", "BUS-TIA")

        class WrongScopeVerificationRepository:
            def list_for_counterparty(_self, counterparty_id, *, business_id):
                return tuple(replace(item, scope=wrong_scope) for item in original)

        self.service.verifications = WrongScopeVerificationRepository()
        with self.assertRaisesRegex(ValueError, "Verification and risk-review records"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_risk_review_with_wrong_company_scope(self):
        original = self.risk_records.list_for_offer(
            self.offer.offer_id, business_id="BUS-TIA",
        )
        wrong_scope = Scope("GRP-001", "CO-OTHER", "BUS-TIA")

        class WrongScopeRiskRepository:
            def list_for_offer(_self, offer_id, *, business_id):
                return tuple(replace(item, scope=wrong_scope) for item in original)

        self.service.risk_reviews = WrongScopeRiskRepository()
        with self.assertRaisesRegex(ValueError, "Verification and risk-review records"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_candidate_with_wrong_company_scope(self):
        original = self.discovery.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )
        wrong_scope = Scope("GRP-001", "CO-OTHER", "BUS-TIA")

        class WrongScopeDiscoveryRepository:
            def list_for_request(_self, request_id, *, business_id):
                return tuple(replace(item, scope=wrong_scope) for item in original)

        self.service.discovery = WrongScopeDiscoveryRepository()
        with self.assertRaisesRegex(ValueError, "Report inputs must belong to the exact request scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_offer_with_wrong_group_scope(self):
        original = self.offers.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )
        wrong_scope = Scope("GRP-OTHER", "CO-001", "BUS-TIA")

        class WrongScopeOfferRepository:
            def list_for_request(_self, request_id, *, business_id):
                return tuple(replace(item, scope=wrong_scope) for item in original)

        self.service.offers = WrongScopeOfferRepository()
        with self.assertRaisesRegex(ValueError, "Report inputs must belong to the exact request scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_analysis_with_wrong_company_scope(self):
        original = self.analyses.list_for_request(
            self.request.request_id, business_id="BUS-TIA", limit=500,
        )
        wrong_scope = Scope("GRP-001", "CO-OTHER", "BUS-TIA")

        class WrongScopeAnalysisRepository:
            def list_for_request(_self, request_id, *, business_id, limit=None):
                return tuple(replace(item, scope=wrong_scope) for item in original)

        self.service.analyses = WrongScopeAnalysisRepository()
        with self.assertRaisesRegex(ValueError, "Report inputs must belong to the exact request scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_rfq_with_wrong_group_scope(self):
        original = self.rfqs.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )
        wrong_scope = Scope("GRP-OTHER", "CO-001", "BUS-TIA")

        class WrongScopeRFQRepository:
            def list_for_request(_self, request_id, *, business_id):
                return tuple(replace(item, scope=wrong_scope) for item in original)

        self.service.rfqs = WrongScopeRFQRepository()
        with self.assertRaisesRegex(ValueError, "Report inputs must belong to the exact request scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_counterparty_with_wrong_company_scope(self):
        original = self.counterparties.list_for_business("BUS-TIA")
        wrong_scope = Scope("GRP-001", "CO-OTHER", "BUS-TIA")

        class WrongScopeCounterpartyRepository:
            def list_for_business(_self, business_id):
                return tuple(replace(item, scope=wrong_scope) for item in original)

        self.service.counterparties = WrongScopeCounterpartyRepository()
        with self.assertRaisesRegex(ValueError, "Report inputs must belong to the exact request scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_evidence_with_wrong_group_scope(self):
        original = self.evidence.get_evidence(
            "EV-REPORT-001", business_id="BUS-TIA",
        )
        wrong_scope = Scope("GRP-OTHER", "CO-001", "BUS-TIA")

        class WrongScopeEvidenceRepository:
            def get_evidence(_self, evidence_id, *, business_id):
                return replace(original, scope=wrong_scope)

        self.service.evidence = WrongScopeEvidenceRepository()
        with self.assertRaisesRegex(ValueError, "Report evidence must belong to the exact request scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_operational_assessment_with_wrong_company_scope(self):
        from tia.analysis.operational import OperationalAnalysisEngine
        from tia.analysis.operational_records import OperationalAssessmentRecord

        assessed_at = "2026-11-27T14:39:00Z"
        assessment = OperationalAnalysisEngine.assess(
            self.request, (), assessed_at=assessed_at,
        )
        original = OperationalAssessmentRecord(
            assessment_id="OPS-REPORT-SCOPE-001",
            request_id=self.request.request_id,
            scope=self.scope,
            version=1,
            assessed_at=assessed_at,
            inputs=(),
            results=assessment.results,
            module_fingerprints=tuple(
                (module.value, "fp-" + module.value)
                for module in OperationalModule
            ),
            input_fingerprint="fp-report-scope",
        )
        wrong_scope = Scope("GRP-001", "CO-OTHER", "BUS-TIA")

        class WrongScopeOperationalRepository:
            def list_for_request(_self, request_id, *, business_id):
                return (replace(original, scope=wrong_scope),)

        self.service.operational_assessments = WrongScopeOperationalRepository()
        with self.assertRaisesRegex(ValueError, "Operational assessments must belong to the exact request scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_same_business_d03_receipt_binding_with_wrong_group_scope(self):
        from types import SimpleNamespace
        from tia.provenance.models import (
            AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState,
        )

        original = self.analyses.list_for_request(
            self.request.request_id, business_id="BUS-TIA", limit=500,
        )[0]
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-REPORT-D03-001",
            scope=self.scope,
            analysis_id=original.analysis_id,
            offer_id=self.offer.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED,
            value_text="100",
            recorded_by="EMP-001",
            recorded_at="2026-11-27T14:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            source_reference=self.source.source_url,
            source_evidence_ids=(self.source.evidence_id,),
            source_observed_at="2026-11-27T14:10:00Z",
            collected_at="2026-11-27T14:11:00Z",
            source_mapping_refs=("MAP-REPORT-D03-001",),
            d03_receipt_binding_refs=("BIND-REPORT-D03-001",),
        )

        class AnalysisWithD03ReferenceRepository:
            def list_for_request(_self, request_id, *, business_id, limit=None):
                return (replace(original, input_provenance=(provenance,)),)

        wrong_scope = Scope("GRP-OTHER", "CO-001", "BUS-TIA")

        class WrongScopeD03BindingRepository:
            def list_for_business(_self, *, business_id, limit):
                return (SimpleNamespace(
                    binding_id="BIND-REPORT-D03-001", scope=wrong_scope,
                ),)

        self.service.analyses = AnalysisWithD03ReferenceRepository()
        self.service.d03_receipt_bindings = WrongScopeD03BindingRepository()
        with self.assertRaisesRegex(ValueError, "D03 receipt bindings must belong to the exact report Business scope"):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-TIA",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_candidate_with_wrong_request_identity(self):
        original = self.discovery.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )

        class WrongRequestDiscoveryRepository:
            def list_for_request(_self, request_id, *, business_id):
                return tuple(replace(item, request_id="REQ-OTHER") for item in original)

        self.service.discovery = WrongRequestDiscoveryRepository()
        with self.assertRaisesRegex(ValueError, "exact report request"):
            self.service.generate(
                request_id=self.request.request_id, business_id="BUS-TIA",
                generated_by="EMP-001", generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_offer_with_wrong_request_identity(self):
        original = self.offers.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )

        class WrongRequestOfferRepository:
            def list_for_request(_self, request_id, *, business_id):
                return tuple(replace(item, request_id="REQ-OTHER") for item in original)

        self.service.offers = WrongRequestOfferRepository()
        with self.assertRaisesRegex(ValueError, "exact report request"):
            self.service.generate(
                request_id=self.request.request_id, business_id="BUS-TIA",
                generated_by="EMP-001", generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_analysis_with_wrong_request_identity(self):
        original = self.analyses.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )

        class WrongRequestAnalysisRepository:
            def list_for_request(_self, request_id, *, business_id):
                return tuple(replace(item, request_id="REQ-OTHER") for item in original)

        self.service.analyses = WrongRequestAnalysisRepository()
        with self.assertRaisesRegex(ValueError, "exact report request"):
            self.service.generate(
                request_id=self.request.request_id, business_id="BUS-TIA",
                generated_by="EMP-001", generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_rfq_with_wrong_request_identity(self):
        original = self.rfqs.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )

        class WrongRequestRFQRepository:
            def list_for_request(_self, request_id, *, business_id):
                return tuple(replace(item, request_id="REQ-OTHER") for item in original)

        self.service.rfqs = WrongRequestRFQRepository()
        with self.assertRaisesRegex(ValueError, "exact report request"):
            self.service.generate(
                request_id=self.request.request_id, business_id="BUS-TIA",
                generated_by="EMP-001", generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_operational_assessment_with_wrong_request_identity(self):
        from types import SimpleNamespace

        class WrongRequestOperationalRepository:
            def list_for_request(_self, request_id, *, business_id):
                return (SimpleNamespace(
                    request_id="REQ-OTHER", scope=self.scope,
                ),)

        self.service.operational_assessments = WrongRequestOperationalRepository()
        with self.assertRaisesRegex(ValueError, "exact report request"):
            self.service.generate(
                request_id=self.request.request_id, business_id="BUS-TIA",
                generated_by="EMP-001", generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_rejects_d03_binding_with_wrong_request_identity(self):
        from types import SimpleNamespace
        from tia.provenance.models import (
            AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState,
        )

        original = self.analyses.list_for_request(
            self.request.request_id, business_id="BUS-TIA", limit=500,
        )[0]
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-REPORT-D03-REQUEST-001",
            scope=self.scope,
            analysis_id=original.analysis_id,
            offer_id=self.offer.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED,
            value_text="100",
            recorded_by="EMP-001",
            recorded_at="2026-11-27T14:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            source_reference=self.source.source_url,
            source_evidence_ids=(self.source.evidence_id,),
            source_observed_at="2026-11-27T14:10:00Z",
            collected_at="2026-11-27T14:11:00Z",
            source_mapping_refs=("MAP-REPORT-D03-REQUEST-001",),
            d03_receipt_binding_refs=("BIND-REPORT-D03-REQUEST-001",),
        )

        class AnalysisWithD03ReferenceRepository:
            def list_for_request(_self, request_id, *, business_id, limit=None):
                return (replace(original, input_provenance=(provenance,)),)

        class WrongRequestD03BindingRepository:
            def list_for_business(_self, *, business_id, limit):
                return (SimpleNamespace(
                    binding_id="BIND-REPORT-D03-REQUEST-001",
                    scope=self.scope, tia_request_id="REQ-OTHER",
                ),)

        self.service.analyses = AnalysisWithD03ReferenceRepository()
        self.service.d03_receipt_bindings = WrongRequestD03BindingRepository()
        with self.assertRaisesRegex(ValueError, "exact report Business scope and request"):
            self.service.generate(
                request_id=self.request.request_id, business_id="BUS-TIA",
                generated_by="EMP-001", generated_at="2026-11-27T14:40:00Z",
            )

    def test_report_service_does_not_mix_other_business_data(self):
        with self.assertRaises(TradeRequestNotFound):
            self.service.generate(
                request_id=self.request.request_id,
                business_id="BUS-OTHER",
                generated_by="EMP-001",
                generated_at="2026-11-27T14:40:00Z",
            )


class TIAServiceRepositoryPortTests(unittest.TestCase):
    def test_postgresql_adapters_satisfy_driver_neutral_repository_ports(self):
        from tia.analysis.operational_postgres_repository import PostgreSQLOperationalAssessmentRepository
        from tia.analysis.operational_repository_port import OperationalAssessmentRepository
        from tia.analysis.postgres_repository import (
            PostgreSQLCommercialAnalysisRepository,
            PostgreSQLRiskReviewRepository,
        )
        from tia.analysis.repository_port import CommercialAnalysisRepository
        from tia.analysis.risk_repository_port import RiskReviewRepository
        from tia.companies.postgres_repository import PostgreSQLCounterpartyRepository
        from tia.companies.repository import CounterpartyRepository
        from tia.discovery.postgres_repository import PostgreSQLDiscoveryRepository
        from tia.discovery.repository import DiscoveryRepository
        from tia.evidence.postgres_repository import PostgreSQLTIAEvidenceRepository
        from tia.evidence.repository import TIAEvidenceRepository
        from tia.offers.postgres_repository import PostgreSQLOfferRepository
        from tia.offers.repository import OfferRepository
        from tia.outreach.postgres_repository import PostgreSQLRFQRepository
        from tia.outreach.repository import RFQRepository
        from tia.reporting.postgres_repository import PostgreSQLTIAReportRepository
        from tia.reporting.repository import TIAReportRepository
        from tia.requests.postgres_repository import PostgreSQLTradeRequestRepository
        from tia.requests.repository import TradeRequestRepository
        from tia.verification.postgres_repository import PostgreSQLVerificationRepository
        from tia.verification.repository import VerificationRepository

        pairs = (
            (PostgreSQLTradeRequestRepository, TradeRequestRepository),
            (PostgreSQLCounterpartyRepository, CounterpartyRepository),
            (PostgreSQLDiscoveryRepository, DiscoveryRepository),
            (PostgreSQLTIAEvidenceRepository, TIAEvidenceRepository),
            (PostgreSQLVerificationRepository, VerificationRepository),
            (PostgreSQLOfferRepository, OfferRepository),
            (PostgreSQLRFQRepository, RFQRepository),
            (PostgreSQLCommercialAnalysisRepository, CommercialAnalysisRepository),
            (PostgreSQLRiskReviewRepository, RiskReviewRepository),
            (PostgreSQLOperationalAssessmentRepository, OperationalAssessmentRepository),
            (PostgreSQLTIAReportRepository, TIAReportRepository),
        )
        for adapter_type, port_type in pairs:
            with self.subTest(adapter=adapter_type.__name__, port=port_type.__name__):
                self.assertIsInstance(object.__new__(adapter_type), port_type)


if __name__ == "__main__":
    unittest.main()
