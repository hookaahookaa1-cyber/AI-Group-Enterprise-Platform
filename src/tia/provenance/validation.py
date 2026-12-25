"""Pure in-memory validators for WP-5 provenance references.

The functions accept already-authorized objects supplied by the caller. They do
not query repositories, create links, mutate source records or authorize access.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from tia.analysis.records import CommercialAnalysisRecord
from tia.companies.models import CounterpartyProfile
from tia.discovery.models import DiscoveryCandidate
from tia.evidence.models import EvidenceItem
from tia.offers.models import Offer
from tia.reporting.models import TIAReport

if TYPE_CHECKING:
    from .d03_receipt_binding import TIAEvidenceD03ReceiptBinding

from .models import (
    AnalysisInputEvidenceLink,
    AnalysisInputKind,
    AnalysisInputProvenance,
    AnalysisInputValueState,
    DiscoveryIdentityLink,
    DiscoveryIdentityLinkState,
    FieldMappingState,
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
    if link.source_locator.startswith(("https://", "http://")) and (
        link.source_locator != evidence_item.source_url
        and not link.source_locator.startswith(evidence_item.source_url + "#")
    ):
        raise ProvenanceReferenceError("absolute field mapping locator must be the exact EvidenceItem URL or a fragment within it")
    if link.evidence_id not in offer.source_evidence_ids:
        raise ProvenanceReferenceError("field mapping evidence is not referenced by the Offer")
    if evidence_item.subject_type != "counterparty" or evidence_item.subject_id != offer.counterparty_id:
        raise ProvenanceReferenceError("Offer evidence must belong to the Offer's counterparty")
    expected = _offer_fact_value(offer, link)
    if expected is None:
        raise ProvenanceReferenceError("the mapped Offer field has no source value")
    if link.fact_value_snapshot != expected:
        raise ProvenanceReferenceError("field value snapshot does not match the exact Offer version")


def validate_analysis_input_evidence_link(
    link: AnalysisInputEvidenceLink,
    offer: Offer,
    evidence_item: EvidenceItem,
) -> None:
    """Validate one calculation-input mapping against exact Offer and EvidenceItem scope."""
    if not isinstance(link, AnalysisInputEvidenceLink):
        raise TypeError("link must be an AnalysisInputEvidenceLink")
    if not isinstance(offer, Offer):
        raise TypeError("offer must be an Offer")
    if not isinstance(evidence_item, EvidenceItem):
        raise TypeError("evidence_item must be an EvidenceItem")
    if link.scope != offer.scope or link.scope != evidence_item.scope:
        raise ProvenanceReferenceError("Offer, evidence and analysis-input mapping scopes must match exactly")
    if link.offer_id != offer.offer_id or link.offer_version != offer.version:
        raise ProvenanceReferenceError("analysis-input mapping must reference the exact Offer ID and version")
    if link.evidence_id != evidence_item.evidence_id:
        raise ProvenanceReferenceError("analysis-input mapping evidence ID does not match supplied EvidenceItem")
    if link.source_locator.startswith(("https://", "http://")) and (
        link.source_locator != evidence_item.source_url
        and not link.source_locator.startswith(evidence_item.source_url + "#")
    ):
        raise ProvenanceReferenceError("absolute analysis-input locator must be the exact EvidenceItem URL or a fragment within it")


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

    expected_component_kinds = {
        "freight": AnalysisInputKind.FREIGHT,
        "insurance": AnalysisInputKind.INSURANCE,
        "port_charges": AnalysisInputKind.PORT_CHARGES,
        "customs_duty": AnalysisInputKind.CUSTOMS_DUTY,
        "tax": AnalysisInputKind.TAX,
        "inland_transport": AnalysisInputKind.INLAND_TRANSPORT,
        "handling": AnalysisInputKind.HANDLING,
    }
    expected_component_kinds.update({
        "offer_price_per_tonne": AnalysisInputKind.OTHER,
        "offer_currency": AnalysisInputKind.OTHER,
        "offer_quoted_at": AnalysisInputKind.OTHER,
        "offer_valid_until": AnalysisInputKind.OTHER,
        "selling_price_per_tonne": AnalysisInputKind.OTHER,
        "selling_currency": AnalysisInputKind.OTHER,
    })
    expected_kind = expected_component_kinds.get(provenance.input_key)
    if expected_kind is not None and provenance.input_kind != expected_kind:
        raise ProvenanceReferenceError(
            f"analysis input {provenance.input_key} must use kind {expected_kind.value}"
        )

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

    scalar_snapshots = {
        "offer_price_per_tonne": snapshot.offer_price_per_tonne,
        "offer_currency": snapshot.offer_currency,
        "offer_quoted_at": snapshot.offer_quoted_at,
        "offer_valid_until": snapshot.offer_valid_until,
        "selling_price_per_tonne": snapshot.selling_price_per_tonne,
        "selling_currency": snapshot.selling_price_currency,
    }
    if provenance.input_key in scalar_snapshots:
        expected_value = scalar_snapshots[provenance.input_key]
        if provenance.value_state in {AnalysisInputValueState.SOURCE_STATED, AnalysisInputValueState.ASSUMPTION}:
            if expected_value is None or provenance.value_text != str(expected_value):
                raise ProvenanceReferenceError("scalar provenance value does not match the exact analysis snapshot")
            if provenance.input_key in {"offer_price_per_tonne", "selling_price_per_tonne"}:
                expected_currency = (
                    snapshot.offer_currency if provenance.input_key == "offer_price_per_tonne"
                    else snapshot.selling_price_currency
                )
                if (
                    provenance.unit != "per_tonne"
                    or provenance.currency != expected_currency
                    or provenance.base_currency != analysis_record.base_currency
                ):
                    raise ProvenanceReferenceError("per-tonne scalar provenance unit/currency does not match the analysis snapshot")
        elif expected_value is not None:
            raise ProvenanceReferenceError("scalar input cannot be UNKNOWN/NOT_APPLICABLE when the snapshot has a value")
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


def validate_analysis_input_evidence_bindings(
    analysis_record: CommercialAnalysisRecord,
    offers: tuple[Offer, ...],
    offer_fact_links: tuple[OfferFactEvidenceLink, ...],
    input_evidence_links: tuple[AnalysisInputEvidenceLink, ...],
    evidence_items: tuple[EvidenceItem, ...],
    d03_receipt_bindings: tuple[TIAEvidenceD03ReceiptBinding, ...] = (),
) -> None:
    """Require exact reviewed evidence mappings for every SOURCE_STATED analysis input."""
    if not isinstance(analysis_record, CommercialAnalysisRecord):
        raise TypeError("analysis_record must be a CommercialAnalysisRecord")
    if not isinstance(offers, tuple) or any(not isinstance(item, Offer) for item in offers):
        raise TypeError("offers must be a tuple of Offer values")
    if not isinstance(offer_fact_links, tuple) or any(
        not isinstance(item, OfferFactEvidenceLink) for item in offer_fact_links
    ):
        raise TypeError("offer_fact_links must be a tuple of OfferFactEvidenceLink values")
    if not isinstance(input_evidence_links, tuple) or any(
        not isinstance(item, AnalysisInputEvidenceLink) for item in input_evidence_links
    ):
        raise TypeError("input_evidence_links must be a tuple of AnalysisInputEvidenceLink values")
    evidence_by_id = _index_evidence(evidence_items)
    from .d03_receipt_binding import TIAEvidenceD03ReceiptBinding
    if not isinstance(d03_receipt_bindings, tuple) or any(
        not isinstance(item, TIAEvidenceD03ReceiptBinding)
        for item in d03_receipt_bindings
    ):
        raise TypeError("d03_receipt_bindings must be a tuple of typed TIAEvidenceD03ReceiptBinding values")
    if len({item.binding_id for item in d03_receipt_bindings}) != len(d03_receipt_bindings):
        raise ProvenanceReferenceError("duplicate D03 receipt binding identity supplied")
    bindings_by_id = {item.binding_id: item for item in d03_receipt_bindings}
    offers_by_id = {item.offer_id: item for item in offers}
    if len(offers_by_id) != len(offers):
        raise ProvenanceReferenceError("duplicate Offer supplied for analysis evidence validation")

    offer_fact_keys = {
        "offer_price_per_tonne": OfferFactKey.PRICE,
        "offer_currency": OfferFactKey.CURRENCY,
        "offer_quoted_at": OfferFactKey.QUOTED_AT,
        "offer_valid_until": OfferFactKey.VALID_UNTIL,
    }
    for provenance in analysis_record.input_provenance:
        validate_analysis_input_provenance(provenance, analysis_record, evidence_items)
        if provenance.value_state is not AnalysisInputValueState.SOURCE_STATED:
            continue
        offer = offers_by_id.get(provenance.offer_id)
        if offer is None or offer.scope != analysis_record.scope:
            raise ProvenanceReferenceError("SOURCE_STATED provenance requires the exact analyzed Offer")
        if provenance.scope != offer.scope:
            raise ProvenanceReferenceError("SOURCE_STATED provenance scope does not match the exact Offer")
        if offer.version != next(
            snapshot.offer_version for snapshot in analysis_record.scenario_snapshots
            if snapshot.offer_id == provenance.offer_id
        ):
            raise ProvenanceReferenceError("SOURCE_STATED provenance Offer version differs from the analysis snapshot")

        resolved_mapping_refs = []
        for evidence_id in provenance.source_evidence_ids:
            evidence_item = evidence_by_id.get(evidence_id)
            if evidence_item is None or evidence_item.scope != provenance.scope:
                raise ProvenanceReferenceError(f"SOURCE_STATED evidence {evidence_id} is missing or outside exact scope")
            if provenance.source_reference.startswith(("https://", "http://")) and (
                provenance.source_reference != evidence_item.source_url
                and not provenance.source_reference.startswith(evidence_item.source_url + "#")
            ):
                raise ProvenanceReferenceError(
                    f"SOURCE_STATED source reference for {evidence_id} does not match the exact EvidenceItem URL"
                )

            expected_fact = offer_fact_keys.get(provenance.input_key)
            if expected_fact is not None:
                matches = tuple(
                    item for item in offer_fact_links
                    if item.offer_id == offer.offer_id
                    and item.offer_version == offer.version
                    and item.scope == offer.scope
                    and item.fact_key is expected_fact
                    and item.fact_subkey is None
                    and item.evidence_id == evidence_id
                    and item.fact_value_snapshot == provenance.value_text
                    and item.state is FieldMappingState.MAPPING_REVIEWED
                )
                if len(matches) != 1:
                    raise ProvenanceReferenceError(
                        f"SOURCE_STATED Offer input {provenance.input_key} requires one exact reviewed Offer fact mapping per evidence ID"
                    )
                validate_offer_fact_evidence_link(matches[0], offer, evidence_item)
            else:
                matches = tuple(
                    item for item in input_evidence_links
                    if item.offer_id == offer.offer_id
                    and item.offer_version == offer.version
                    and item.scope == offer.scope
                    and item.input_key == provenance.input_key
                    and item.input_kind is provenance.input_kind
                    and item.input_value_snapshot == provenance.value_text
                    and item.unit == provenance.unit
                    and item.currency == provenance.currency
                    and item.base_currency == provenance.base_currency
                    and item.evidence_id == evidence_id
                    and item.state is FieldMappingState.MAPPING_REVIEWED
                )
                if len(matches) != 1:
                    raise ProvenanceReferenceError(
                        f"SOURCE_STATED input {provenance.input_key} requires one exact reviewed calculation-input mapping per evidence ID"
                    )
                validate_analysis_input_evidence_link(matches[0], offer, evidence_item)
            resolved_mapping_refs.append(matches[0].link_id)
        if tuple(resolved_mapping_refs) != provenance.source_mapping_refs:
            raise ProvenanceReferenceError(
                "SOURCE_STATED provenance must persist the exact reviewed evidence mapping identities"
            )
        if provenance.d03_receipt_binding_refs:
            resolved_binding_refs = []
            for binding_ref in provenance.d03_receipt_binding_refs:
                binding = bindings_by_id.get(binding_ref)
                if binding is None:
                    raise ProvenanceReferenceError(
                        f"D03 receipt binding {binding_ref} is not present in the exact Business-scoped repository read"
                    )
                if binding.tia_evidence_id not in provenance.source_evidence_ids:
                    raise ProvenanceReferenceError(
                        f"D03 receipt binding {binding_ref} does not map to one of the exact source evidence IDs"
                    )
                evidence_item = evidence_by_id[binding.tia_evidence_id]
                if (
                    binding.scope != provenance.scope
                    or binding.source_url != evidence_item.source_url
                    or binding.d03_project_version is None
                    or binding.d03_evidence_status.value == "rejected"
                ):
                    raise ProvenanceReferenceError(
                        f"D03 receipt binding {binding_ref} does not match the exact TIA evidence and active D03 project snapshot"
                    )
            for evidence_id in provenance.source_evidence_ids:
                resolved_binding_refs.extend(
                    item.binding_id for item in d03_receipt_bindings
                    if item.binding_id in provenance.d03_receipt_binding_refs
                    and item.tia_evidence_id == evidence_id
                )
            if tuple(resolved_binding_refs) != provenance.d03_receipt_binding_refs:
                raise ProvenanceReferenceError(
                    "SOURCE_STATED provenance must preserve ordered exact D03 receipt binding identities"
                )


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
        # The current TIAReport snapshot has no typed register for operational
        # assessments, identity links or arbitrary source kinds. Evidence IDs
        # alone cannot prove that source_record_id belongs to this report.
        known = link.lineage_gap_note is not None
    if not known:
        raise ProvenanceReferenceError("source record is not present in the report snapshot")
    if link.lineage_gap_note is not None and link.lineage_gap_note not in report.limitations and link.lineage_gap_note not in report.open_items:
        raise ProvenanceReferenceError("lineage gap note must be surfaced in report limitations or open items")


def validate_offer_evidence_coverage(
    offer: Offer,
    links: tuple[OfferFactEvidenceLink, ...],
    evidence_items: tuple[EvidenceItem, ...],
) -> None:
    """Require a reviewed field mapping for every material non-empty Offer fact."""
    if not isinstance(offer, Offer):
        raise TypeError("offer must be an Offer")
    if not isinstance(links, tuple) or any(not isinstance(item, OfferFactEvidenceLink) for item in links):
        raise TypeError("links must be a tuple of OfferFactEvidenceLink values")
    evidence_by_id = _index_evidence(evidence_items)
    mapped: set[tuple[OfferFactKey, str | None]] = set()
    link_ids: set[str] = set()
    for link in links:
        if link.link_id in link_ids:
            raise ProvenanceReferenceError("duplicate Offer field evidence link ID")
        link_ids.add(link.link_id)
        evidence = evidence_by_id.get(link.evidence_id)
        if evidence is None:
            raise ProvenanceReferenceError(f"Offer evidence {link.evidence_id} was not supplied")
        validate_offer_fact_evidence_link(link, offer, evidence)
        if link.state != FieldMappingState.MAPPING_REVIEWED:
            raise ProvenanceReferenceError("Offer field coverage requires a reviewed mapping")
        mapped.add((link.fact_key, link.fact_subkey))

    required: set[tuple[OfferFactKey, str | None]] = {
        (OfferFactKey.PRICE, None),
        (OfferFactKey.CURRENCY, None),
        (OfferFactKey.QUANTITY_MIN, None),
        (OfferFactKey.QUANTITY_MAX, None),
        (OfferFactKey.INCOTERM, None),
        (OfferFactKey.DELIVERY_PORT, None),
        (OfferFactKey.QUOTED_AT, None),
    }
    if offer.valid_until is not None:
        required.add((OfferFactKey.VALID_UNTIL, None))
    if offer.payment_terms:
        required.add((OfferFactKey.PAYMENT_TERMS, None))
    if offer.lead_time_days is not None:
        required.add((OfferFactKey.LEAD_TIME, None))
    for spec in offer.quality_specs:
        required.add((OfferFactKey.QUALITY_SPEC, spec.key))
    missing = required - mapped
    if missing:
        raise ProvenanceReferenceError(f"Offer material facts lack reviewed evidence mappings: {sorted((key.value, subkey) for key, subkey in missing)}")


def validate_analysis_provenance_coverage(
    analysis_record: CommercialAnalysisRecord,
    provenance_records: tuple[AnalysisInputProvenance, ...],
    evidence_items: tuple[EvidenceItem, ...],
) -> None:
    """Require a provenance state for each required cost input and used FX basis."""
    if not isinstance(analysis_record, CommercialAnalysisRecord):
        raise TypeError("analysis_record must be a CommercialAnalysisRecord")
    if not isinstance(provenance_records, tuple) or any(
        not isinstance(item, AnalysisInputProvenance) for item in provenance_records
    ):
        raise TypeError("provenance_records must be a tuple of AnalysisInputProvenance values")
    keys: set[tuple[str, str]] = set()
    provenance_ids: set[str] = set()
    for item in provenance_records:
        if item.provenance_id in provenance_ids:
            raise ProvenanceReferenceError("duplicate analysis input provenance ID")
        provenance_ids.add(item.provenance_id)
        key = (item.offer_id, item.input_key)
        if key in keys:
            raise ProvenanceReferenceError("duplicate provenance record for the same offer/input key")
        keys.add(key)
        validate_analysis_input_provenance(item, analysis_record, evidence_items)

    for snapshot in analysis_record.scenario_snapshots:
        required_keys = set(snapshot.required_component_keys)
        present_components = {component.key: component for component in snapshot.cost_components}
        for component_key in present_components:
            required_keys.add(component_key)
        for input_key in required_keys:
            if (snapshot.offer_id, input_key) not in keys:
                raise ProvenanceReferenceError(f"missing provenance state for required input {input_key}")
        if snapshot.offer_fx_rate_to_base is not None and (snapshot.offer_id, "offer_fx_rate_to_base") not in keys:
            raise ProvenanceReferenceError("missing provenance for offer FX rate")
        for component in snapshot.cost_components:
            fx_key = f"component_fx_rate_to_base:{component.key}"
            if component.fx_rate_to_base is not None and (snapshot.offer_id, fx_key) not in keys:
                raise ProvenanceReferenceError(f"missing provenance for component FX rate {component.key}")
        if (
            snapshot.selling_price_fx_rate_to_base is not None
            and (snapshot.offer_id, "selling_price_fx_rate_to_base") not in keys
        ):
            raise ProvenanceReferenceError("missing provenance for selling-price FX rate")


def validate_report_lineage_coverage(
    report: TIAReport,
    lineage_links: tuple[ReportLineageLink, ...],
) -> None:
    """Require each report section to have source lineage or an explicit surfaced gap."""
    if not isinstance(report, TIAReport):
        raise TypeError("report must be a TIAReport")
    if not isinstance(lineage_links, tuple) or any(
        not isinstance(item, ReportLineageLink) for item in lineage_links
    ):
        raise TypeError("lineage_links must be a tuple of ReportLineageLink values")
    link_ids: set[str] = set()
    sections_covered: set[str] = set()
    evidence_by_section: dict[str, set[str]] = {}
    gap_sections: set[str] = set()
    for link in lineage_links:
        if link.lineage_id in link_ids:
            raise ProvenanceReferenceError("duplicate report lineage link ID")
        link_ids.add(link.lineage_id)
        validate_report_lineage_link(link, report)
        sections_covered.add(link.section_key)
        evidence_by_section.setdefault(link.section_key, set()).update(link.evidence_ids)
        if link.lineage_gap_note is not None:
            gap_sections.add(link.section_key)
    missing = {section.heading for section in report.sections} - sections_covered
    if missing:
        raise ProvenanceReferenceError(f"report sections lack lineage or explicit gap records: {sorted(missing)}")
    for section in report.sections:
        missing_evidence = set(section.evidence_ids) - evidence_by_section.get(section.heading, set())
        if missing_evidence:
            raise ProvenanceReferenceError(
                f"report section {section.heading} has evidence without field lineage: {sorted(missing_evidence)}"
            )
        if not section.evidence_ids and section.heading not in gap_sections:
            raise ProvenanceReferenceError(
                f"report section {section.heading} without evidence requires an explicit lineage gap"
            )
