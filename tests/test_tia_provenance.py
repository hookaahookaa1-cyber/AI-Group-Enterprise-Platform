"""Tests for pure WP-5 evidence lineage and identity-link value objects."""

import unittest
from dataclasses import replace

from group_foundation.models import Scope
from tia.provenance import (
    AnalysisInputEvidenceLink,
    AnalysisInputKind,
    AnalysisInputProvenance,
    AnalysisInputValueState,
    DiscoveryIdentityLink,
    DiscoveryIdentityLinkState,
    DiscoveryMatchMethod,
    FieldMappingState,
    OfferFactEvidenceLink,
    OfferFactKey,
    ReportLineageLink,
    ReportSourceRecordKind,
    ProvenanceReferenceError,
    validate_analysis_input_provenance,
    validate_analysis_input_evidence_link,
    validate_analysis_provenance_coverage,
    validate_offer_evidence_coverage,
    validate_report_lineage_coverage,
    validate_discovery_identity_link,
    validate_offer_fact_evidence_link,
    validate_report_lineage_link,
)
from decimal import Decimal
from tia.offers.models import Offer, OfferQualitySpec
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.discovery.models import CandidateSeed, DiscoveryCandidate
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.analysis.records import AnalysisScenarioSnapshot, CommercialAnalysisRecord
from tia.analysis.landed_cost import CostComponent, LandedCostResult, LandedCostStatus
from tia.reporting.models import ReportSection, TIAReport


SCOPE = Scope("GRP-001", business_id="BUS-TIA")


class OfferFieldEvidenceLinkTests(unittest.TestCase):
    def test_field_mapping_preserves_source_locator_and_review_separately(self):
        item = OfferFactEvidenceLink(
            link_id="OFEL-001",
            scope=SCOPE,
            offer_id="OFFER-001", offer_version=1,
            fact_key=OfferFactKey.PRICE, fact_value_snapshot="1250.00",
            evidence_id="EV-001",
            source_locator="page 2, table 1, row 4, price column",
            extraction_method="manual_review",
            linked_by="interim-tia-operator",
            linked_at="2026-12-19T10:00:00Z",
            state=FieldMappingState.MAPPING_REVIEWED,
            mapping_reviewed_by="interim-d03-reviewer",
            mapping_reviewed_at="2026-12-19T10:15:00Z",
            claim_assessment_ref="CLAIM-ASSESSMENT-001",
        )
        self.assertEqual(item.fact_key, OfferFactKey.PRICE)
        self.assertEqual(item.state, FieldMappingState.MAPPING_REVIEWED)
        self.assertFalse(hasattr(item, "claim_is_confirmed"))

    def test_reviewed_mapping_requires_reviewer_and_time(self):
        with self.assertRaises(ValueError):
            OfferFactEvidenceLink(
                link_id="OFEL-002", scope=SCOPE, offer_id="OFFER-001", offer_version=1,
                fact_key=OfferFactKey.INCOTERM, fact_value_snapshot="CIF Incoterms 2020", evidence_id="EV-002",
                source_locator="page 3, terms section", extraction_method="manual",
                linked_by="operator", linked_at="2026-12-19T10:00:00Z",
                state=FieldMappingState.MAPPING_REVIEWED,
            )

    def test_field_mapping_requires_exact_source_and_offset_timestamp(self):
        with self.assertRaises(ValueError):
            OfferFactEvidenceLink(
                link_id="OFEL-003", scope=SCOPE, offer_id="OFFER-001", offer_version=1,
                fact_key=OfferFactKey.PRICE, fact_value_snapshot="1250.00", evidence_id="EV-003",
                source_locator="", extraction_method="manual",
                linked_by="operator", linked_at="2026-12-19T10:00:00Z",
            )
        with self.assertRaises(ValueError):
            OfferFactEvidenceLink(
                link_id="OFEL-004", scope=SCOPE, offer_id="OFFER-001", offer_version=1,
                fact_key=OfferFactKey.PRICE, fact_value_snapshot="1250.00", evidence_id="EV-004",
                source_locator="page 2", extraction_method="manual",
                linked_by="operator", linked_at="2026-12-19T10:00:00",
            )


class AnalysisInputProvenanceTests(unittest.TestCase):
    def test_source_stated_fx_requires_currency_pair_and_source_timestamps(self):
        item = AnalysisInputProvenance(
            provenance_id="AIP-001", scope=SCOPE, analysis_id="AN-001", offer_id="OFF-001",
            input_key="usd_to_eur_fx", input_kind=AnalysisInputKind.FX_RATE,
            value_state=AnalysisInputValueState.SOURCE_STATED, value_text="0.92",
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            currency="USD", base_currency="EUR",
            source_reference="https://example.org/fx/2026-12-19",
            source_evidence_ids=("EV-FX-001",),
            source_observed_at="2026-12-19T09:00:00Z",
            collected_at="2026-12-19T09:05:00Z",
            valid_until="2026-12-20T09:00:00Z",
            provider="Example FX source",
        )
        self.assertEqual(item.value_text, "0.92")
        self.assertEqual(item.source_evidence_ids, ("EV-FX-001",))

    def test_source_stated_input_requires_evidence_reference(self):
        with self.assertRaises(ValueError):
            AnalysisInputProvenance(
                provenance_id="AIP-002", scope=SCOPE, analysis_id="AN-001", offer_id="OFF-001",
                input_key="freight", input_kind=AnalysisInputKind.FREIGHT,
                value_state=AnalysisInputValueState.SOURCE_STATED, value_text="1200",
                recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
                source_reference="carrier quote",
                source_observed_at="2026-12-19T09:00:00Z",
                collected_at="2026-12-19T09:05:00Z",
            )

    def test_assumption_requires_explicit_rationale(self):
        with self.assertRaises(ValueError):
            AnalysisInputProvenance(
                provenance_id="AIP-003", scope=SCOPE, analysis_id="AN-001", offer_id="OFF-001",
                input_key="insurance", input_kind=AnalysisInputKind.INSURANCE,
                value_state=AnalysisInputValueState.ASSUMPTION, value_text="0.3%",
                recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            )
        item = AnalysisInputProvenance(
            provenance_id="AIP-004", scope=SCOPE, analysis_id="AN-001", offer_id="OFF-001",
            input_key="insurance", input_kind=AnalysisInputKind.INSURANCE,
            value_state=AnalysisInputValueState.ASSUMPTION, value_text="0.3%",
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            assumption_rationale="Illustrative sensitivity assumption; not a quote.",
        )
        self.assertEqual(item.value_state, AnalysisInputValueState.ASSUMPTION)

    def test_unknown_input_has_no_synthetic_value(self):
        item = AnalysisInputProvenance(
            provenance_id="AIP-005", scope=SCOPE, analysis_id="AN-001", offer_id="OFF-001",
            input_key="port_charges", input_kind=AnalysisInputKind.PORT_CHARGES,
            value_state=AnalysisInputValueState.UNKNOWN, value_text=None,
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
        )
        self.assertIsNone(item.value_text)
        with self.assertRaises(ValueError):
            AnalysisInputProvenance(
                provenance_id="AIP-006", scope=SCOPE, analysis_id="AN-001", offer_id="OFF-001",
                input_key="port_charges", input_kind=AnalysisInputKind.PORT_CHARGES,
                value_state=AnalysisInputValueState.UNKNOWN, value_text="0",
                recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            )

    def test_fx_input_requires_both_currencies(self):
        with self.assertRaises(ValueError):
            AnalysisInputProvenance(
                provenance_id="AIP-007", scope=SCOPE, analysis_id="AN-001", offer_id="OFF-001",
                input_key="fx", input_kind=AnalysisInputKind.FX_RATE,
                value_state=AnalysisInputValueState.ASSUMPTION, value_text="0.92",
                recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
                currency="USD", assumption_rationale="Illustrative.",
            )


class DiscoveryIdentityLinkTests(unittest.TestCase):
    def test_name_country_hint_can_only_be_proposed_or_ambiguous(self):
        proposed = DiscoveryIdentityLink(
            link_id="DIL-001", scope=SCOPE, candidate_id="CAND-001",
            counterparty_id="CP-001",
            match_method=DiscoveryMatchMethod.NORMALIZED_NAME_COUNTRY_HINT,
            state=DiscoveryIdentityLinkState.PROPOSED,
            rationale="Normalized name and country suggest a possible match only.",
            created_by="operator", created_at="2026-12-19T10:00:00Z",
        )
        self.assertEqual(proposed.state, DiscoveryIdentityLinkState.PROPOSED)
        with self.assertRaises(ValueError):
            DiscoveryIdentityLink(
                link_id="DIL-002", scope=SCOPE, candidate_id="CAND-001",
                counterparty_id="CP-001",
                match_method=DiscoveryMatchMethod.NORMALIZED_NAME_COUNTRY_HINT,
                state=DiscoveryIdentityLinkState.REVIEWED_MATCH,
                rationale="Name and country match.",
                created_by="operator", created_at="2026-12-19T10:00:00Z",
                evidence_ids=("EV-1",), reviewed_by="reviewer",
                reviewed_at="2026-12-19T10:15:00Z",
            )

    def test_reviewed_identity_match_requires_evidence_and_reviewer(self):
        with self.assertRaises(ValueError):
            DiscoveryIdentityLink(
                link_id="DIL-003", scope=SCOPE, candidate_id="CAND-001",
                counterparty_id="CP-001",
                match_method=DiscoveryMatchMethod.OFFICIAL_REGISTRY_IDENTIFIER,
                state=DiscoveryIdentityLinkState.REVIEWED_MATCH,
                rationale="Registry identifier matches.",
                created_by="operator", created_at="2026-12-19T10:00:00Z",
                evidence_ids=(),
            )
        item = DiscoveryIdentityLink(
            link_id="DIL-004", scope=SCOPE, candidate_id="CAND-001",
            counterparty_id="CP-001",
            match_method=DiscoveryMatchMethod.OFFICIAL_REGISTRY_IDENTIFIER,
            state=DiscoveryIdentityLinkState.REVIEWED_MATCH,
            rationale="Exact official registry identifier and source evidence match.",
            created_by="operator", created_at="2026-12-19T10:00:00Z",
            evidence_ids=("EV-REG-001",), reviewed_by="reviewer",
            reviewed_at="2026-12-19T10:15:00Z",
        )
        self.assertEqual(item.state, DiscoveryIdentityLinkState.REVIEWED_MATCH)
        self.assertFalse(hasattr(item, "merge_records"))

    def test_decided_identity_link_requires_reviewer_and_time(self):
        with self.assertRaises(ValueError):
            DiscoveryIdentityLink(
                link_id="DIL-005", scope=SCOPE, candidate_id="CAND-001",
                counterparty_id="CP-001",
                match_method=DiscoveryMatchMethod.MANUAL_EVIDENCE_REVIEW,
                state=DiscoveryIdentityLinkState.REJECTED,
                rationale="Evidence shows a different legal entity.",
                created_by="operator", created_at="2026-12-19T10:00:00Z",
            )


class ReportLineageLinkTests(unittest.TestCase):
    def test_complete_report_lineage_requires_record_version_and_source_time(self):
        item = ReportLineageLink(
            lineage_id="RLL-001", scope=SCOPE, report_id="RPT-001",
            section_key="supplier_evidence", source_record_kind=ReportSourceRecordKind.OFFER,
            source_record_id="OFFER-001", source_record_version=3,
            evidence_ids=("EV-001",),
            source_observed_at="2026-12-19T09:00:00Z",
            generated_at="2026-12-19T10:00:00Z",
        )
        self.assertEqual(item.source_record_version, 3)

    def test_missing_lineage_must_be_explicit(self):
        with self.assertRaises(ValueError):
            ReportLineageLink(
                lineage_id="RLL-002", scope=SCOPE, report_id="RPT-001",
                section_key="market_overview", source_record_kind=ReportSourceRecordKind.OTHER,
                source_record_id="SRC-001", generated_at="2026-12-19T10:00:00Z",
            )
        item = ReportLineageLink(
            lineage_id="RLL-003", scope=SCOPE, report_id="RPT-001",
            section_key="market_overview", source_record_kind=ReportSourceRecordKind.OTHER,
            source_record_id="SRC-001", generated_at="2026-12-19T10:00:00Z",
            lineage_gap_note="Source record version and supporting evidence are unavailable.",
        )
        self.assertEqual(item.lineage_gap_note, "Source record version and supporting evidence are unavailable.")

    def test_missing_source_version_requires_gap_note_even_when_evidence_exists(self):
        with self.assertRaises(ValueError):
            ReportLineageLink(
                lineage_id="RLL-004", scope=SCOPE, report_id="RPT-001",
                section_key="offer", source_record_kind=ReportSourceRecordKind.OFFER,
                source_record_id="OFFER-001", evidence_ids=("EV-001",),
                source_observed_at="2026-12-19T09:00:00Z",
                generated_at="2026-12-19T10:00:00Z",
            )


def sample_offer(**overrides):
    values = dict(
        offer_id="OFFER-001",
        request_id="REQ-001",
        counterparty_id="CP-001",
        scope=SCOPE,
        source_reference="EMAIL-001",
        quoted_at="2026-12-19T09:00:00Z",
        price_per_tonne=Decimal("1250.00"),
        currency="USD",
        quantity_min_tonnes=Decimal("500"),
        quantity_max_tonnes=Decimal("1000"),
        incoterm_code="CIF",
        delivery_port="Shanghai",
        quality_specs=(OfferQualitySpec("EPA+DHA", "25", "%"),),
        source_evidence_ids=("EV-001",),
        created_by="operator",
        created_at="2026-12-19T09:05:00Z",
    )
    values.update(overrides)
    return Offer(**values)


def sample_evidence(evidence_id="EV-001", **overrides):
    values = dict(
        evidence_id=evidence_id,
        scope=SCOPE,
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="offer_quote",
        source_url="https://supplier.example/quote",
        source_name="Supplier quotation",
        collected_at="2026-12-19T09:10:00Z",
        observation="Supplier quote contains the mapped offer facts.",
        polarity=EvidencePolarity.SUPPORTS,
    )
    values.update(overrides)
    return EvidenceItem(**values)


def sample_analysis_record():
    snapshot = AnalysisScenarioSnapshot(
        offer_id="OFFER-001",
        offer_price_per_tonne="1250.00",
        offer_currency="USD",
        offer_fx_rate_to_base="1",
        required_component_keys=("freight", "insurance"),
        cost_components=(CostComponent("freight", Decimal("100"), "USD", Decimal("1")),),
        selling_price_per_tonne=None,
        selling_price_currency=None,
        selling_price_fx_rate_to_base=None,
        assumptions=(),
        excluded_costs=(),
    )
    result = LandedCostResult(
        offer_id="OFFER-001",
        base_currency="USD",
        status=LandedCostStatus.INCOMPLETE,
        base_price_per_tonne=Decimal("1250"),
        additional_costs_per_tonne=Decimal("100"),
        total_landed_cost_per_tonne=None,
        missing_components=("insurance",),
        gross_margin_per_tonne=None,
        gross_margin_percent=None,
        assumptions=(),
        excluded_costs=(),
    )
    return CommercialAnalysisRecord(
        analysis_id="AN-001",
        request_id="REQ-001",
        scope=SCOPE,
        base_currency="USD",
        analyst_id="analyst",
        analyzed_at="2026-12-19T09:30:00Z",
        scenario_snapshots=(snapshot,),
        results=(result,),
        ranked_offer_ids=(),
        ranking_complete=False,
    )


def sample_candidate():
    request = TradeRequest(
        request_id="REQ-001",
        scope=SCOPE,
        title="Crude Fish Oil",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements("Crude Fish Oil"),
        target_countries=("Peru",),
        created_by="operator",
        created_at="2026-12-19T08:00:00Z",
    )
    seed = CandidateSeed(
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER,),
        source_url="https://directory.example/profile",
        source_name="Public supplier directory",
        discovered_at="2026-12-19T08:10:00Z",
    )
    return DiscoveryCandidate.from_seed(candidate_id="CAND-001", request=request, seed=seed)


def sample_counterparty(**overrides):
    values = dict(
        counterparty_id="CP-001",
        scope=SCOPE,
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER,),
        source_refs=("https://directory.example/profile",),
    )
    values.update(overrides)
    return CounterpartyProfile(**values)


class InMemoryProvenanceReferenceValidationTests(unittest.TestCase):
    def test_offer_price_scalar_provenance_matches_immutable_analysis_snapshot(self):
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-OFFER-PRICE",
            scope=SCOPE,
            analysis_id="AN-001",
            offer_id="OFFER-001",
            input_key="offer_price_per_tonne",
            input_kind=AnalysisInputKind.OTHER,
            value_state=AnalysisInputValueState.SOURCE_STATED,
            value_text="1250.00",
            recorded_by="analyst",
            recorded_at="2026-12-19T10:00:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            source_reference="supplier quote",
            source_evidence_ids=("EV-001",),
            source_observed_at="2026-12-19T09:00:00Z",
            collected_at="2026-12-19T09:10:00Z",
        )
        record = sample_analysis_record()
        validate_analysis_input_provenance(provenance, record, (sample_evidence(),))
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_input_provenance(
                replace(provenance, value_text="1300.00"), record, (sample_evidence(),),
            )

    def test_calculation_input_evidence_link_matches_exact_offer_and_evidence(self):
        item = AnalysisInputEvidenceLink(
            link_id="AIEL-VALID",
            scope=SCOPE,
            offer_id="OFFER-001",
            offer_version=1,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            input_value_snapshot="100",
            evidence_id="EV-001",
            source_locator="https://supplier.example/quote#freight",
            extraction_method="manual_quote_review",
            linked_by="reviewer",
            linked_at="2026-12-19T10:00:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            state=FieldMappingState.MAPPING_REVIEWED,
            mapping_reviewed_by="reviewer",
            mapping_reviewed_at="2026-12-19T10:15:00Z",
        )
        validate_analysis_input_evidence_link(item, sample_offer(), sample_evidence())
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_input_evidence_link(
                replace(item, input_value_snapshot="120"),
                sample_offer(), sample_evidence(),
            )

    def test_offer_fact_link_matches_exact_offer_version_value_and_evidence(self):
        offer = sample_offer()
        evidence = sample_evidence()
        link = OfferFactEvidenceLink(
            link_id="OFEL-VALID", scope=SCOPE, offer_id="OFFER-001",
            offer_version=1, fact_key=OfferFactKey.PRICE,
            fact_value_snapshot="1250.00", evidence_id="EV-001",
            source_locator="page 2, price row", extraction_method="manual",
            linked_by="reviewer", linked_at="2026-12-19T10:00:00Z",
        )
        validate_offer_fact_evidence_link(link, offer, evidence)

    def test_offer_fact_link_rejects_stale_version_value_or_unlinked_evidence(self):
        offer = sample_offer()
        evidence = sample_evidence()
        base = dict(
            link_id="OFEL-INVALID", scope=SCOPE, offer_id="OFFER-001",
            offer_version=1, fact_key=OfferFactKey.PRICE,
            fact_value_snapshot="1250.00", evidence_id="EV-001",
            source_locator="page 2, price row", extraction_method="manual",
            linked_by="reviewer", linked_at="2026-12-19T10:00:00Z",
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_offer_fact_evidence_link(
                OfferFactEvidenceLink(**{**base, "offer_version": 2}), offer, evidence
            )
        with self.assertRaises(ProvenanceReferenceError):
            validate_offer_fact_evidence_link(
                OfferFactEvidenceLink(**{**base, "fact_value_snapshot": "1300.00"}), offer, evidence
            )
        with self.assertRaises(ProvenanceReferenceError):
            validate_offer_fact_evidence_link(
                OfferFactEvidenceLink(**{**base, "evidence_id": "EV-OTHER"}), offer, evidence
            )

    def test_quality_spec_link_requires_exact_subkey_and_value(self):
        offer = sample_offer()
        link = OfferFactEvidenceLink(
            link_id="OFEL-Q", scope=SCOPE, offer_id="OFFER-001",
            offer_version=1, fact_key=OfferFactKey.QUALITY_SPEC,
            fact_subkey="EPA+DHA", fact_value_snapshot="25 %",
            evidence_id="EV-001", source_locator="page 2, quality table",
            extraction_method="manual", linked_by="reviewer",
            linked_at="2026-12-19T10:00:00Z",
        )
        validate_offer_fact_evidence_link(link, offer, sample_evidence())

    def test_analysis_cost_input_matches_snapshot_and_evidence_scope(self):
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-COST", scope=SCOPE, analysis_id="AN-001",
            offer_id="OFFER-001", input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED, value_text="100",
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            unit="per_tonne", currency="USD", base_currency="USD",
            source_reference="carrier quote Q-001",
            source_evidence_ids=("EV-COST",),
            source_observed_at="2026-12-19T09:30:00Z",
            collected_at="2026-12-19T09:40:00Z",
        )
        validate_analysis_input_provenance(
            provenance, sample_analysis_record(),
            (sample_evidence("EV-COST"),),
        )

    def test_analysis_cost_input_rejects_value_mismatch_and_unknown_present_component(self):
        analysis = sample_analysis_record()
        evidence = (sample_evidence("EV-COST"),)
        base = dict(
            provenance_id="AIP-COST-X", scope=SCOPE, analysis_id="AN-001",
            offer_id="OFFER-001", input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED, value_text="101",
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            unit="per_tonne", currency="USD", base_currency="USD",
            source_reference="carrier quote Q-001",
            source_evidence_ids=("EV-COST",),
            source_observed_at="2026-12-19T09:30:00Z",
            collected_at="2026-12-19T09:40:00Z",
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_input_provenance(AnalysisInputProvenance(**base), analysis, evidence)
        unknown_present = AnalysisInputProvenance(
            provenance_id="AIP-UNKNOWN", scope=SCOPE, analysis_id="AN-001",
            offer_id="OFFER-001", input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.UNKNOWN, value_text=None,
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_input_provenance(unknown_present, analysis, ())

    def test_unknown_required_cost_component_remains_unknown_not_zero(self):
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-UNKNOWN-INS", scope=SCOPE, analysis_id="AN-001",
            offer_id="OFFER-001", input_key="insurance",
            input_kind=AnalysisInputKind.INSURANCE,
            value_state=AnalysisInputValueState.UNKNOWN, value_text=None,
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
        )
        validate_analysis_input_provenance(provenance, sample_analysis_record(), ())

    def test_offer_fx_provenance_matches_snapshot_currency_pair(self):
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-FX", scope=SCOPE, analysis_id="AN-001",
            offer_id="OFFER-001", input_key="offer_fx_rate_to_base",
            input_kind=AnalysisInputKind.FX_RATE,
            value_state=AnalysisInputValueState.SOURCE_STATED, value_text="1",
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            currency="USD", base_currency="USD",
            source_reference="fx source",
            source_evidence_ids=("EV-FX",),
            source_observed_at="2026-12-19T09:00:00Z",
            collected_at="2026-12-19T09:05:00Z",
        )
        validate_analysis_input_provenance(
            provenance, sample_analysis_record(), (sample_evidence("EV-FX"),)
        )

    def test_discovery_identity_link_requires_exact_candidate_profile_and_evidence_scope(self):
        candidate = sample_candidate()
        profile = sample_counterparty()
        evidence = sample_evidence("EV-IDENTITY")
        link = DiscoveryIdentityLink(
            link_id="DIL-VALID", scope=SCOPE, candidate_id="CAND-001",
            counterparty_id="CP-001",
            match_method=DiscoveryMatchMethod.MANUAL_EVIDENCE_REVIEW,
            state=DiscoveryIdentityLinkState.REVIEWED_MATCH,
            rationale="Independent registry identifier and source evidence were reviewed.",
            created_by="operator", created_at="2026-12-19T10:00:00Z",
            evidence_ids=("EV-IDENTITY",), reviewed_by="reviewer",
            reviewed_at="2026-12-19T10:15:00Z",
        )
        validate_discovery_identity_link(link, candidate, profile, (evidence,))
        with self.assertRaises(ProvenanceReferenceError):
            validate_discovery_identity_link(
                link, candidate, sample_counterparty(scope=Scope("GRP-001", business_id="BUS-OTHER")),
                (evidence,),
            )

    def test_report_lineage_link_matches_snapshot_section_and_evidence(self):
        report = TIAReport(
            report_id="RPT-001", request_id="REQ-001", scope=SCOPE,
            generated_by="reporter", generated_at="2026-12-19T12:00:00Z",
            title="Commercial report",
            sections=(ReportSection("Offer Details", "Price and delivery terms.", ("EV-001",)),),
            counterparty_ids=("CP-001",), discovery_candidate_ids=("CAND-001",),
            rfq_ids=(), offer_ids=("OFFER-001",), verification_check_ids=(),
            analysis_ids=("AN-001",), risk_review_ids=(), evidence_ids=("EV-001",),
            open_items=(), limitations=(), markdown="# Commercial report",
        )
        link = ReportLineageLink(
            lineage_id="RLL-VALID", scope=SCOPE, report_id="RPT-001",
            section_key="Offer Details", source_record_kind=ReportSourceRecordKind.OFFER,
            source_record_id="OFFER-001", generated_at=report.generated_at,
            evidence_ids=("EV-001",), source_record_version=1,
            source_observed_at="2026-12-19T11:00:00Z",
        )
        validate_report_lineage_link(link, report)
        with self.assertRaises(ProvenanceReferenceError):
            validate_report_lineage_link(
                ReportLineageLink(
                    lineage_id="RLL-BAD", scope=SCOPE, report_id="RPT-001",
                    section_key="Offer Details", source_record_kind=ReportSourceRecordKind.OFFER,
                    source_record_id="OFFER-001", generated_at=report.generated_at,
                    evidence_ids=("EV-OTHER",), source_record_version=1,
                    source_observed_at="2026-12-19T11:00:00Z",
                ),
                report,
            )


    def test_unregistered_source_kinds_require_a_surfaced_lineage_gap(self):
        report = TIAReport(
            report_id="RPT-UNREGISTERED", request_id="REQ-001", scope=SCOPE,
            generated_by="reporter", generated_at="2026-12-19T12:00:00Z",
            title="Unregistered source kinds",
            sections=(ReportSection("Context", "Evidence is attached but source record is not registered.", ("EV-001",)),),
            counterparty_ids=(), discovery_candidate_ids=(), rfq_ids=(),
            offer_ids=(), verification_check_ids=(), analysis_ids=(),
            risk_review_ids=(), evidence_ids=("EV-001",),
            open_items=(), limitations=(), markdown="# Report",
        )
        for kind in (
            ReportSourceRecordKind.OPERATIONAL_ASSESSMENT,
            ReportSourceRecordKind.IDENTITY_LINK,
            ReportSourceRecordKind.OTHER,
        ):
            with self.subTest(kind=kind):
                link = ReportLineageLink(
                    lineage_id=f"RLL-{kind.value}", scope=SCOPE,
                    report_id=report.report_id, section_key="Context",
                    source_record_kind=kind, source_record_id="UNREGISTERED-SOURCE",
                    generated_at=report.generated_at, evidence_ids=("EV-001",),
                    source_record_version=1,
                    source_observed_at="2026-12-19T11:00:00Z",
                )
                with self.assertRaises(ProvenanceReferenceError):
                    validate_report_lineage_link(link, report)

    def test_cost_input_requires_explicit_per_tonne_unit(self):
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-COST-UNIT", scope=SCOPE, analysis_id="AN-001",
            offer_id="OFFER-001", input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED, value_text="100",
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
            currency="USD", base_currency="USD",
            source_reference="carrier quote Q-001",
            source_evidence_ids=("EV-COST",),
            source_observed_at="2026-12-19T09:30:00Z",
            collected_at="2026-12-19T09:40:00Z",
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_input_provenance(
                provenance, sample_analysis_record(), (sample_evidence("EV-COST"),)
            )

    def test_required_component_cannot_be_marked_not_applicable(self):
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-NA-INS", scope=SCOPE, analysis_id="AN-001",
            offer_id="OFFER-001", input_key="insurance",
            input_kind=AnalysisInputKind.INSURANCE,
            value_state=AnalysisInputValueState.NOT_APPLICABLE, value_text=None,
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_input_provenance(provenance, sample_analysis_record(), ())

    def test_discovery_identity_link_rejects_evidence_for_unrelated_subject(self):
        candidate = sample_candidate()
        profile = sample_counterparty()
        link = DiscoveryIdentityLink(
            link_id="DIL-UNRELATED", scope=SCOPE, candidate_id="CAND-001",
            counterparty_id="CP-001",
            match_method=DiscoveryMatchMethod.MANUAL_EVIDENCE_REVIEW,
            state=DiscoveryIdentityLinkState.REVIEWED_MATCH,
            rationale="Evidence must attach to one of the two exact records.",
            created_by="operator", created_at="2026-12-19T10:00:00Z",
            evidence_ids=("EV-OTHER",), reviewed_by="reviewer",
            reviewed_at="2026-12-19T10:15:00Z",
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_discovery_identity_link(
                link, candidate, profile,
                (sample_evidence("EV-OTHER", subject_id="CP-OTHER"),),
            )

    def test_report_lineage_gap_must_be_visible_in_report(self):
        note = "No source evidence or source version was available."
        report = TIAReport(
            report_id="RPT-GAP", request_id="REQ-001", scope=SCOPE,
            generated_by="reporter", generated_at="2026-12-19T12:00:00Z",
            title="Report with explicit lineage gap",
            sections=(ReportSection("Market Overview", "Research gap.", ()),),
            counterparty_ids=(), discovery_candidate_ids=(), rfq_ids=(),
            offer_ids=(), verification_check_ids=(), analysis_ids=(),
            risk_review_ids=(), evidence_ids=(), open_items=(), limitations=(note,),
            markdown="# Report",
        )
        link = ReportLineageLink(
            lineage_id="RLL-GAP", scope=SCOPE, report_id="RPT-GAP",
            section_key="Market Overview", source_record_kind=ReportSourceRecordKind.OTHER,
            source_record_id="SOURCE-UNKNOWN", generated_at=report.generated_at,
            lineage_gap_note=note,
        )
        validate_report_lineage_link(link, report)
        report_without_note = TIAReport(
            report_id="RPT-GAP-2", request_id="REQ-001", scope=SCOPE,
            generated_by="reporter", generated_at="2026-12-19T12:00:00Z",
            title="Report without surfaced gap",
            sections=(ReportSection("Market Overview", "Research gap.", ()),),
            counterparty_ids=(), discovery_candidate_ids=(), rfq_ids=(),
            offer_ids=(), verification_check_ids=(), analysis_ids=(),
            risk_review_ids=(), evidence_ids=(), open_items=(), limitations=(),
            markdown="# Report",
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_report_lineage_link(
                ReportLineageLink(
                    lineage_id="RLL-GAP-2", scope=SCOPE, report_id="RPT-GAP-2",
                    section_key="Market Overview", source_record_kind=ReportSourceRecordKind.OTHER,
                    source_record_id="SOURCE-UNKNOWN", generated_at=report_without_note.generated_at,
                    lineage_gap_note=note,
                ),
                report_without_note,
            )


class ProvenanceCoverageTests(unittest.TestCase):
    def _reviewed_offer_links(self, offer):
        specs = [
            (OfferFactKey.PRICE, None, "1250.00"),
            (OfferFactKey.CURRENCY, None, "USD"),
            (OfferFactKey.QUANTITY_MIN, None, "500"),
            (OfferFactKey.QUANTITY_MAX, None, "1000"),
            (OfferFactKey.INCOTERM, None, "CIF Incoterms 2020"),
            (OfferFactKey.DELIVERY_PORT, None, "Shanghai"),
            (OfferFactKey.QUOTED_AT, None, "2026-12-19T09:00:00Z"),
            (OfferFactKey.QUALITY_SPEC, "EPA+DHA", "25 %"),
        ]
        return tuple(
            OfferFactEvidenceLink(
                link_id=f"OFEL-COVERAGE-{index}", scope=SCOPE,
                offer_id=offer.offer_id, offer_version=offer.version,
                fact_key=fact_key, fact_subkey=subkey,
                fact_value_snapshot=value, evidence_id="EV-001",
                source_locator=f"page 2, field {index}", extraction_method="manual",
                linked_by="operator", linked_at="2026-12-19T10:00:00Z",
                state=FieldMappingState.MAPPING_REVIEWED,
                mapping_reviewed_by="reviewer", mapping_reviewed_at="2026-12-19T10:15:00Z",
            )
            for index, (fact_key, subkey, value) in enumerate(specs, start=1)
        )

    def test_offer_coverage_requires_reviewed_mapping_for_every_material_fact(self):
        offer = sample_offer()
        validate_offer_evidence_coverage(
            offer, self._reviewed_offer_links(offer), (sample_evidence(),)
        )

    def test_offer_coverage_rejects_missing_or_unreviewed_field_mapping(self):
        offer = sample_offer()
        links = self._reviewed_offer_links(offer)
        with self.assertRaises(ProvenanceReferenceError):
            validate_offer_evidence_coverage(offer, links[:-1], (sample_evidence(),))
        unreviewed = tuple(
            OfferFactEvidenceLink(
                link_id=link.link_id, scope=link.scope, offer_id=link.offer_id,
                offer_version=link.offer_version, fact_key=link.fact_key,
                fact_subkey=link.fact_subkey, fact_value_snapshot=link.fact_value_snapshot,
                evidence_id=link.evidence_id, source_locator=link.source_locator,
                extraction_method=link.extraction_method, linked_by=link.linked_by,
                linked_at=link.linked_at,
            ) if link.fact_key == OfferFactKey.PRICE else link
            for link in links
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_offer_evidence_coverage(offer, unreviewed, (sample_evidence(),))

    def _analysis_provenance_records(self):
        common = dict(
            scope=SCOPE, analysis_id="AN-001", offer_id="OFFER-001",
            recorded_by="analyst", recorded_at="2026-12-19T10:00:00Z",
        )
        return (
            AnalysisInputProvenance(
                provenance_id="AIP-COVER-FREIGHT", input_key="freight",
                input_kind=AnalysisInputKind.FREIGHT,
                value_state=AnalysisInputValueState.SOURCE_STATED, value_text="100",
                unit="per_tonne", currency="USD", base_currency="USD",
                source_reference="carrier quote",
                source_evidence_ids=("EV-COST",),
                source_observed_at="2026-12-19T09:30:00Z",
                collected_at="2026-12-19T09:40:00Z", **common,
            ),
            AnalysisInputProvenance(
                provenance_id="AIP-COVER-INSURANCE", input_key="insurance",
                input_kind=AnalysisInputKind.INSURANCE,
                value_state=AnalysisInputValueState.UNKNOWN, value_text=None,
                **common,
            ),
            AnalysisInputProvenance(
                provenance_id="AIP-COVER-OFFER-FX", input_key="offer_fx_rate_to_base",
                input_kind=AnalysisInputKind.FX_RATE,
                value_state=AnalysisInputValueState.SOURCE_STATED, value_text="1",
                currency="USD", base_currency="USD", source_reference="FX source",
                source_evidence_ids=("EV-FX",),
                source_observed_at="2026-12-19T09:00:00Z",
                collected_at="2026-12-19T09:05:00Z", **common,
            ),
            AnalysisInputProvenance(
                provenance_id="AIP-COVER-COMP-FX", input_key="component_fx_rate_to_base:freight",
                input_kind=AnalysisInputKind.FX_RATE,
                value_state=AnalysisInputValueState.SOURCE_STATED, value_text="1",
                currency="USD", base_currency="USD", source_reference="FX source",
                source_evidence_ids=("EV-COMP-FX",),
                source_observed_at="2026-12-19T09:00:00Z",
                collected_at="2026-12-19T09:05:00Z", **common,
            ),
        )

    def test_analysis_provenance_coverage_requires_each_cost_and_used_fx_input(self):
        evidence = (
            sample_evidence("EV-COST"),
            sample_evidence("EV-FX"),
            sample_evidence("EV-COMP-FX"),
        )
        validate_analysis_provenance_coverage(
            sample_analysis_record(), self._analysis_provenance_records(), evidence
        )

    def test_analysis_provenance_coverage_rejects_missing_required_or_fx_record(self):
        evidence = (
            sample_evidence("EV-COST"),
            sample_evidence("EV-FX"),
            sample_evidence("EV-COMP-FX"),
        )
        records = self._analysis_provenance_records()
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_provenance_coverage(
                sample_analysis_record(), tuple(item for item in records if item.input_key != "insurance"), evidence
            )
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_provenance_coverage(
                sample_analysis_record(),
                tuple(item for item in records if item.input_key != "component_fx_rate_to_base:freight"),
                evidence,
            )

    def test_analysis_provenance_rejects_mismatched_named_component_kind(self):
        evidence = (
            sample_evidence("EV-COST"),
            sample_evidence("EV-FX"),
            sample_evidence("EV-COMP-FX"),
        )
        records = self._analysis_provenance_records()
        mismatched = (
            replace(records[0], input_kind=AnalysisInputKind.INSURANCE),
            *records[1:],
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_provenance_coverage(
                sample_analysis_record(), mismatched, evidence
            )

    def test_analysis_provenance_coverage_rejects_reused_record_id(self):
        evidence = (
            sample_evidence("EV-COST"),
            sample_evidence("EV-FX"),
            sample_evidence("EV-COMP-FX"),
        )
        records = self._analysis_provenance_records()
        duplicated_id = (
            records[0],
            replace(records[1], provenance_id=records[0].provenance_id),
            *records[2:],
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_analysis_provenance_coverage(
                sample_analysis_record(), duplicated_id, evidence
            )

    def test_report_lineage_coverage_requires_each_section_or_visible_gap(self):
        note = "No evidence was available for the market overview."
        report = TIAReport(
            report_id="RPT-COVER", request_id="REQ-001", scope=SCOPE,
            generated_by="reporter", generated_at="2026-12-19T12:00:00Z",
            title="Coverage report",
            sections=(
                ReportSection("Offer Details", "Offer facts.", ("EV-001",)),
                ReportSection("Market Overview", "No source found.", ()),
            ),
            counterparty_ids=("CP-001",), discovery_candidate_ids=(), rfq_ids=(),
            offer_ids=("OFFER-001",), verification_check_ids=(), analysis_ids=(),
            risk_review_ids=(), evidence_ids=("EV-001",), open_items=(), limitations=(note,),
            markdown="# Coverage report",
        )
        links = (
            ReportLineageLink(
                lineage_id="RLL-COVER-OFFER", scope=SCOPE, report_id="RPT-COVER",
                section_key="Offer Details", source_record_kind=ReportSourceRecordKind.OFFER,
                source_record_id="OFFER-001", generated_at=report.generated_at,
                evidence_ids=("EV-001",), source_record_version=1,
                source_observed_at="2026-12-19T11:00:00Z",
            ),
            ReportLineageLink(
                lineage_id="RLL-COVER-GAP", scope=SCOPE, report_id="RPT-COVER",
                section_key="Market Overview", source_record_kind=ReportSourceRecordKind.OTHER,
                source_record_id="MARKET-SOURCE-UNKNOWN", generated_at=report.generated_at,
                lineage_gap_note=note,
            ),
        )
        validate_report_lineage_coverage(report, links)
        with self.assertRaises(ProvenanceReferenceError):
            validate_report_lineage_coverage(report, links[:1])


    def test_report_lineage_coverage_rejects_unlinked_section_evidence(self):
        note = "No evidence was available for the market overview."
        report = TIAReport(
            report_id="RPT-ORPHAN", request_id="REQ-001", scope=SCOPE,
            generated_by="reporter", generated_at="2026-12-19T12:00:00Z",
            title="Report with unlinked evidence",
            sections=(
                ReportSection("Offer Details", "Offer facts.", ("EV-001", "EV-002")),
                ReportSection("Market Overview", "No source found.", ()),
            ),
            counterparty_ids=("CP-001",), discovery_candidate_ids=(), rfq_ids=(),
            offer_ids=("OFFER-001",), verification_check_ids=(), analysis_ids=(),
            risk_review_ids=(), evidence_ids=("EV-001", "EV-002"), open_items=(),
            limitations=(note,), markdown="# Report",
        )
        links = (
            ReportLineageLink(
                lineage_id="RLL-ORPHAN-OFFER", scope=SCOPE, report_id="RPT-ORPHAN",
                section_key="Offer Details", source_record_kind=ReportSourceRecordKind.OFFER,
                source_record_id="OFFER-001", generated_at=report.generated_at,
                evidence_ids=("EV-001",), source_record_version=1,
                source_observed_at="2026-12-19T11:00:00Z",
            ),
            ReportLineageLink(
                lineage_id="RLL-ORPHAN-GAP", scope=SCOPE, report_id="RPT-ORPHAN",
                section_key="Market Overview", source_record_kind=ReportSourceRecordKind.OTHER,
                source_record_id="MARKET-SOURCE-UNKNOWN", generated_at=report.generated_at,
                lineage_gap_note=note,
            ),
        )
        with self.assertRaises(ProvenanceReferenceError):
            validate_report_lineage_coverage(report, links)


if __name__ == "__main__":
    unittest.main()
