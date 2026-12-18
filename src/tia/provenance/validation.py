"""Pure in-memory validators for WP-5 provenance references.

The functions accept already-authorized objects supplied by the caller. They do
not query repositories, create links, mutate source records or authorize access.
"""

from __future__ import annotations

from tia.analysis.records import CommercialAnalysisRecord
from tia.companies.models import CounterpartyProfile
from tia.discovery.models import DiscoveryCandidate
from tia.evidence.models import EvidenceItem
from tia.offers.models import Offer
from tia.reporting.models import TIAReport

from .models import (
    AnalysisInputKind,
    AnalysisInputProvenance,
    AnalysisInputValueState,
    DiscoveryIdentityLink,
    DiscoveryIdentityLinkState,
    OfferFactEvidenceLink,
    OfferFactKey,
    ReportLineageLink,
    ReportSourceRecordKind,
)


class ProvenanceReferenceError(ValueError):
    """Raised when supplied source/record references do not match exactly."""


def _index_evidence(evidence_items: tuple[EvidenceItem, ...]) -> dict[str, EvidenceItem]:
    if not isinstance(evidence_items, tuple) or any(
        not isinstance(item, EvidenceItem) for item in evidence_items
    ):
        raise TypeError("evidence_items must be a tuple of EvidenceItem values")
    result: dict[str, EvidenceItem] = {}
    for item in evidence_items:
        if item.evidence_id in result:
            raise ProvenanceReferenceError("duplicate EvidenceItem reference supplied")
        result[item.evidence_id] = item
    return result


def _offer_fact_value(offer: Offer, link: OfferFactEvidenceLink) -> str | None:
    if link.fact_key == OfferFactKey.PRICE:
        return str(offer.price_per_tonne)
    if link.fact_key == OfferFactKey.CURRENCY:
        return offer.currency
    if link.fact_key == OfferFactKey.QUANTITY_MIN:
        return str(offer.quantity_min_tonnes)
    if link.fact_key == OfferFactKey.QUANTITY_MAX:
        return str(offer.quantity_max_tonnes)
    if link.fact_key == OfferFactKey.INCOTERM:
        return f"{offer.incoterm_code} {offer.incoterm_version}"
    if link.fact_key == OfferFactKey.DELIVERY_PORT:
        return offer.delivery_port
    if link.fact_key == OfferFactKey.QUALITY_SPEC:
        spec = next((item for item in offer.quality_specs if item.key == link.fact_subkey), None)
        return None if spec is None else f"{spec.value} {spec.unit}"
    if link.fact_key == OfferFactKey.QUOTED_AT:
        return offer.quoted_at
    if link.fact_key == OfferFactKey.VALID_UNTIL:
        return offer.valid_until
    if link.fact_key == OfferFactKey.PAYMENT_TERMS:
        return offer.payment_terms or None
    if link.fact_key == OfferFactKey.LEAD_TIME:
        return None if offer.lead_time_days is None else str(offer.lead_time_days)
    raise ProvenanceReferenceError("OTHER does not map to a stable Offer field")


def validate_offer_fact_evidence_link(
    link: OfferFactEvidenceLink,
    offer: Offer,
    evidence_item: EvidenceItem,
) -> None:
    """Validate one field mapping against the exact supplied Offer and EvidenceItem."""
    if not isinstance(link, OfferFactEvidenceLink):
        raise TypeError("link must be an OfferFactEvidenceLink")
    if not isinstance(offer, Offer):
        raise TypeError("offer must be an Offer")
    if not isinstance(evidence_item, EvidenceItem):
        raise TypeError("evidence_item must be an EvidenceItem")

    if link.scope != offer.scope or link.scope != evidence_item.scope:
        raise ProvenanceReferenceError("Offer, evidence and field mapping scopes must match exactly")
    if link.offer_id != offer.offer_id or link.offer_version != offer.version:
        raise ProvenanceReferenceError("field mapping must reference the exact Offer ID and version")
    if link.evidence_id != evidence_item.evidence_id:
        raise ProvenanceReferenceError("field mapping evidence ID does not match supplied EvidenceItem")
    if link.evidence_id not in offer.source_evidence_ids:
        raise ProvenanceReferenceError("field mapping evidence is not referenced by the Offer")
    if evidence_item.subject_type != "counterparty" or evidence_item.subject_id != offer.counterparty_id:
        raise ProvenanceReferenceError("Offer evidence must belong to the Offer's counterparty")
    expected = _offer_fact_value(offer, link)
    if expected is None:
        raise ProvenanceReferenceError("the mapped Offer field has no source value")
    if link.fact_value_snapshot != expected:
        raise ProvenanceReferenceError("field value snapshot does not match the exact Offer version")


def _find_analysis_snapshot(record: CommercialAnalysisRecord, offer_id: str):
    matches = tuple(item for item in record.scenario_snapshots if item.offer_id == offer_id)
    if len(matches) != 1:
        raise ProvenanceReferenceError("provenance must reference exactly one analysis offer snapshot")
    return matches[0]


def validate_analysis_input_provenance(
    provenance: AnalysisInputProvenance,
    analysis_record: CommercialAnalysisRecord,
    evidence_items: tuple[EvidenceItem, ...],
) -> None:
    """Validate a provenance input against an immutable commercial-analysis snapshot."""
    if not isinstance(provenance, AnalysisInputProvenance):
        raise TypeError("provenance must be an AnalysisInputProvenance")
    if not isinstance(analysis_record, CommercialAnalysisRecord):
        raise TypeError("analysis_record must be a CommercialAnalysisRecord")
    if provenance.analysis_id != analysis_record.analysis_id or provenance.scope != analysis_record.scope:
        raise ProvenanceReferenceError("analysis ID and exact scope must match")
    snapshot = _find_analysis_snapshot(analysis_record, provenance.offer_id)
    evidence_by_id = _index_evidence(evidence_items)
    for evidence_id in provenance.source_evidence_ids:
        item = evidence_by_id.get(evidence_id)
        if item is None:
            raise ProvenanceReferenceError(f"source EvidenceItem {evidence_id} was not supplied")
        if item.scope != provenance.scope:
            raise ProvenanceReferenceError(f"source EvidenceItem {evidence_id} is outside the analysis scope")

    is_fx = provenance.input_kind == AnalysisInputKind.FX_RATE
    if is_fx:
        if provenance.input_key == "offer_fx_rate_to_base":
            expected_value = snapshot.offer_fx_rate_to_base
            expected_currency = snapshot.offer_currency
        elif provenance.input_key == "selling_price_fx_rate_to_base":
            expected_value = snapshot.selling_price_fx_rate_to_base
            expected_currency = snapshot.selling_price_currency
        elif provenance.input_key.startswith("component_fx_rate_to_base:"):
            component_key = provenance.input_key.split(":", 1)[1]
            component = next((item for item in snapshot.cost_components if item.key == component_key), None)
            expected_value = None if component is None else str(component.fx_rate_to_base)
            expected_currency = None if component is None else component.currency
        else:
            raise ProvenanceReferenceError("unknown FX input_key")
        if provenance.value_state in {AnalysisInputValueState.SOURCE_STATED, AnalysisInputValueState.ASSUMPTION}:
            if expected_value is None or provenance.value_text != str(expected_value):
                raise ProvenanceReferenceError("FX provenance value does not match the analysis snapshot")
            if provenance.currency != expected_currency or provenance.base_currency != analysis_record.base_currency:
                raise ProvenanceReferenceError("FX provenance currency pair does not match the analysis snapshot")
        elif expected_value is not None:
            raise ProvenanceReferenceError("FX input cannot be UNKNOWN when the analysis snapshot has a value")
        return

    component = next((item for item in snapshot.cost_components if item.key == provenance.input_key), None)
    if provenance.value_state in {AnalysisInputValueState.SOURCE_STATED, AnalysisInputValueState.ASSUMPTION}:
        if component is None:
            raise ProvenanceReferenceError("analysis snapshot does not contain the stated cost component")
        if provenance.value_text != str(component.amount_per_tonne):
            raise ProvenanceReferenceError("cost provenance value does not match the analysis snapshot")
        if provenance.currency != component.currency:
            raise ProvenanceReferenceError("cost provenance currency does not match the analysis snapshot")
        if provenance.base_currency != analysis_record.base_currency:
            raise ProvenanceReferenceError("cost provenance base currency does not match the analysis")
        if provenance.unit != "per_tonne":
            raise ProvenanceReferenceError("cost component unit must be explicitly per_tonne")
    elif component is not None:
        raise ProvenanceReferenceError("cost input cannot be UNKNOWN/NOT_APPLICABLE when snapshot contains it")
    elif provenance.value_state == AnalysisInputValueState.UNKNOWN and provenance.input_key not in snapshot.required_component_keys:
        raise ProvenanceReferenceError("UNKNOWN input is not a required component in the analysis snapshot")
    elif provenance.value_state == AnalysisInputValueState.NOT_APPLICABLE and provenance.input_key in snapshot.required_component_keys:
        raise ProvenanceReferenceError("a required component cannot be marked NOT_APPLICABLE")


def validate_discovery_identity_link(
    link: DiscoveryIdentityLink,
    candidate: DiscoveryCandidate,
    counterparty: CounterpartyProfile,
    evidence_items: tuple[EvidenceItem, ...],
) -> None:
    """Validate supplied candidate/profile/evidence references without merging records."""
    if not isinstance(link, DiscoveryIdentityLink):
        raise TypeError("link must be a DiscoveryIdentityLink")
    if not isinstance(candidate, DiscoveryCandidate):
        raise TypeError("candidate must be a DiscoveryCandidate")
    if not isinstance(counterparty, CounterpartyProfile):
        raise TypeError("counterparty must be a CounterpartyProfile")
    if link.candidate_id != candidate.candidate_id or link.counterparty_id != counterparty.counterparty_id:
        raise ProvenanceReferenceError("identity link IDs do not match supplied candidate/profile")
    if link.scope != candidate.scope or link.scope != counterparty.scope:
        raise ProvenanceReferenceError("candidate, profile and identity link scopes must match exactly")
    evidence_by_id = _index_evidence(evidence_items)
    for evidence_id in link.evidence_ids:
        item = evidence_by_id.get(evidence_id)
        if item is None:
            raise ProvenanceReferenceError(f"identity evidence {evidence_id} was not supplied")
        if item.scope != link.scope:
            raise ProvenanceReferenceError(f"identity evidence {evidence_id} is outside the link scope")
        if item.subject_id not in {candidate.candidate_id, counterparty.counterparty_id}:
            raise ProvenanceReferenceError(f"identity evidence {evidence_id} is not attached to the candidate or counterparty")
    if link.state == DiscoveryIdentityLinkState.REVIEWED_MATCH and not link.evidence_ids:
        raise ProvenanceReferenceError("reviewed identity match requires supplied evidence")


def validate_report_lineage_link(link: ReportLineageLink, report: TIAReport) -> None:
    """Validate a report section/source link against the supplied immutable report snapshot."""
    if not isinstance(link, ReportLineageLink):
        raise TypeError("link must be a ReportLineageLink")
    if not isinstance(report, TIAReport):
        raise TypeError("report must be a TIAReport")
    if link.report_id != report.report_id or link.scope != report.scope:
        raise ProvenanceReferenceError("report ID and exact scope must match")
    if link.generated_at != report.generated_at:
        raise ProvenanceReferenceError("lineage generated_at must match the report snapshot time")
    sections = tuple(item for item in report.sections if item.heading == link.section_key)
    if len(sections) != 1:
        raise ProvenanceReferenceError("lineage section_key must match exactly one report section heading")
    section = sections[0]
    if not set(link.evidence_ids).issubset(set(section.evidence_ids)):
        raise ProvenanceReferenceError("lineage evidence IDs must be present in the referenced report section")
    if not set(link.evidence_ids).issubset(set(report.evidence_ids)):
        raise ProvenanceReferenceError("lineage evidence IDs must be present in the report evidence register")

    if link.source_record_kind == ReportSourceRecordKind.TRADE_REQUEST:
        known = link.source_record_id == report.request_id
    elif link.source_record_kind == ReportSourceRecordKind.DISCOVERY_CANDIDATE:
        known = link.source_record_id in report.discovery_candidate_ids
    elif link.source_record_kind == ReportSourceRecordKind.COUNTERPARTY:
        known = link.source_record_id in report.counterparty_ids
    elif link.source_record_kind == ReportSourceRecordKind.OFFER:
        known = link.source_record_id in report.offer_ids
    elif link.source_record_kind == ReportSourceRecordKind.VERIFICATION_CHECK:
        known = link.source_record_id in report.verification_check_ids
    elif link.source_record_kind == ReportSourceRecordKind.ANALYSIS:
        known = link.source_record_id in report.analysis_ids
    elif link.source_record_kind == ReportSourceRecordKind.RISK_REVIEW:
        known = link.source_record_id in report.risk_review_ids
    else:
        known = bool(link.evidence_ids) or link.lineage_gap_note is not None
    if not known:
        raise ProvenanceReferenceError("source record is not present in the report snapshot")
    if link.lineage_gap_note is not None and link.lineage_gap_note not in report.limitations and link.lineage_gap_note not in report.open_items:
        raise ProvenanceReferenceError("lineage gap note must be surfaced in report limitations or open items")
