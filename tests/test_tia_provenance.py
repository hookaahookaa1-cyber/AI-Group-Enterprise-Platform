"""Tests for pure WP-5 evidence lineage and identity-link value objects."""

import unittest

from group_foundation.models import Scope
from tia.provenance import (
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
)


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
                link_id="OFEL-003", scope=SCOPE, offer_id="OFFER-001",
                fact_key=OfferFactKey.PRICE, evidence_id="EV-003",
                source_locator="", extraction_method="manual",
                linked_by="operator", linked_at="2026-12-19T10:00:00Z",
            )
        with self.assertRaises(ValueError):
            OfferFactEvidenceLink(
                link_id="OFEL-004", scope=SCOPE, offer_id="OFFER-001",
                fact_key=OfferFactKey.PRICE, evidence_id="EV-004",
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


if __name__ == "__main__":
    unittest.main()
