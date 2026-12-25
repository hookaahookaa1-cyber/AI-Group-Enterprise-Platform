"""Pure WP-5 evidence-lineage and identity-link value objects.

These immutable records reference existing TIA evidence/source records. They do
not create a second evidence store, perform repository reads, authorize access,
or mutate Offer/Analysis/Discovery/Report records.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from group_foundation.models import Scope


def _text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")


def _optional_text(value: str | None, name: str) -> None:
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise ValueError(f"{name} must be non-empty text when provided")


def _scope(value: Scope) -> None:
    if (
        not isinstance(value, Scope)
        or not isinstance(value.group_id, str)
        or not value.group_id.strip()
        or not isinstance(value.business_id, str)
        or not value.business_id.strip()
    ):
        raise ValueError("An exact Group and Business scope is required")


def _refs(values: tuple[str, ...], name: str, *, required: bool = False) -> None:
    if not isinstance(values, tuple):
        raise ValueError(f"{name} must be a tuple")
    if required and not values:
        raise ValueError(f"{name} must not be empty")
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{name} must contain non-empty references")
    if len(set(values)) != len(values):
        raise ValueError(f"{name} references must be unique")


def _timestamp(value: str, name: str) -> None:
    _text(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include an explicit UTC offset")


class OfferFactKey(StrEnum):
    PRICE = "price"
    CURRENCY = "currency"
    QUANTITY_MIN = "quantity_min"
    QUANTITY_MAX = "quantity_max"
    INCOTERM = "incoterm"
    DELIVERY_PORT = "delivery_port"
    QUALITY_SPEC = "quality_spec"
    QUOTED_AT = "quoted_at"
    VALID_UNTIL = "valid_until"
    PAYMENT_TERMS = "payment_terms"
    LEAD_TIME = "lead_time"
    OTHER = "other"


class FieldMappingState(StrEnum):
    UNASSESSED = "unassessed"
    MAPPING_REVIEWED = "mapping_reviewed"
    CONFLICTING = "conflicting"
    OUTDATED = "outdated"
    REJECTED = "rejected"
    UNKNOWN = "unknown"


class AnalysisInputKind(StrEnum):
    COST_COMPONENT = "cost_component"
    FX_RATE = "fx_rate"
    FREIGHT = "freight"
    INSURANCE = "insurance"
    PORT_CHARGES = "port_charges"
    CUSTOMS_DUTY = "customs_duty"
    TAX = "tax"
    INLAND_TRANSPORT = "inland_transport"
    HANDLING = "handling"
    OTHER = "other"


class AnalysisInputValueState(StrEnum):
    SOURCE_STATED = "source_stated"
    ASSUMPTION = "assumption"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class DiscoveryMatchMethod(StrEnum):
    OFFICIAL_REGISTRY_IDENTIFIER = "official_registry_identifier"
    SOURCE_IDENTIFIER = "source_identifier"
    MANUAL_EVIDENCE_REVIEW = "manual_evidence_review"
    NORMALIZED_NAME_COUNTRY_HINT = "normalized_name_country_hint"
    OTHER = "other"


class DiscoveryIdentityLinkState(StrEnum):
    PROPOSED = "proposed"
    REVIEWED_MATCH = "reviewed_match"
    REJECTED = "rejected"
    AMBIGUOUS = "ambiguous"
    CONFLICTING = "conflicting"


class ReportSourceRecordKind(StrEnum):
    TRADE_REQUEST = "trade_request"
    DISCOVERY_CANDIDATE = "discovery_candidate"
    COUNTERPARTY = "counterparty"
    OFFER = "offer"
    VERIFICATION_CHECK = "verification_check"
    ANALYSIS = "analysis"
    RISK_REVIEW = "risk_review"
    OPERATIONAL_ASSESSMENT = "operational_assessment"
    IDENTITY_LINK = "identity_link"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class OfferFactEvidenceLink:
    """Maps one material Offer field to one exact source evidence item."""

    link_id: str
    scope: Scope
    offer_id: str
    offer_version: int
    fact_key: OfferFactKey
    fact_value_snapshot: str
    evidence_id: str
    source_locator: str
    extraction_method: str
    linked_by: str
    linked_at: str
    fact_subkey: str | None = None
    state: FieldMappingState = FieldMappingState.UNASSESSED
    mapping_reviewed_by: str | None = None
    mapping_reviewed_at: str | None = None
    claim_assessment_ref: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "link_id", "offer_id", "fact_value_snapshot", "evidence_id", "source_locator",
            "extraction_method", "linked_by",
        ):
            _text(getattr(self, name), name)
        _scope(self.scope)
        if isinstance(self.offer_version, bool) or not isinstance(self.offer_version, int) or self.offer_version < 1:
            raise ValueError("offer_version must be a positive integer")
        if not isinstance(self.fact_key, OfferFactKey):
            raise ValueError("fact_key must be an OfferFactKey")
        _optional_text(self.fact_subkey, "fact_subkey")
        if self.fact_key in {OfferFactKey.QUALITY_SPEC, OfferFactKey.OTHER} and self.fact_subkey is None:
            raise ValueError("quality/other field mapping requires fact_subkey")
        if self.fact_key not in {OfferFactKey.QUALITY_SPEC, OfferFactKey.OTHER} and self.fact_subkey is not None:
            raise ValueError("fact_subkey is valid only for QUALITY_SPEC or OTHER")
        if not isinstance(self.state, FieldMappingState):
            raise ValueError("state must be a FieldMappingState")
        _timestamp(self.linked_at, "linked_at")
        _optional_text(self.mapping_reviewed_by, "mapping_reviewed_by")
        _optional_text(self.mapping_reviewed_at, "mapping_reviewed_at")
        _optional_text(self.claim_assessment_ref, "claim_assessment_ref")
        if self.state != FieldMappingState.UNASSESSED:
            if self.mapping_reviewed_by is None or self.mapping_reviewed_at is None:
                raise ValueError("a reviewed mapping state requires reviewer and review time")
            _timestamp(self.mapping_reviewed_at, "mapping_reviewed_at")


@dataclass(frozen=True, slots=True)
class AnalysisInputProvenance:
    """Source or assumption lineage for one landed-cost/FX input; no calculation."""

    provenance_id: str
    scope: Scope
    analysis_id: str
    offer_id: str
    input_key: str
    input_kind: AnalysisInputKind
    value_state: AnalysisInputValueState
    value_text: str | None
    recorded_by: str
    recorded_at: str
    unit: str | None = None
    currency: str | None = None
    base_currency: str | None = None
    source_reference: str | None = None
    source_evidence_ids: tuple[str, ...] = ()
    source_observed_at: str | None = None
    collected_at: str | None = None
    valid_until: str | None = None
    provider: str | None = None
    assumption_rationale: str | None = None
    source_mapping_refs: tuple[str, ...] = ()
    d03_receipt_binding_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("provenance_id", "analysis_id", "offer_id", "input_key", "recorded_by"):
            _text(getattr(self, name), name)
        _scope(self.scope)
        if not isinstance(self.input_kind, AnalysisInputKind):
            raise ValueError("input_kind must be an AnalysisInputKind")
        if not isinstance(self.value_state, AnalysisInputValueState):
            raise ValueError("value_state must be an AnalysisInputValueState")
        _timestamp(self.recorded_at, "recorded_at")
        for name in ("value_text", "unit", "currency", "base_currency", "source_reference", "provider", "assumption_rationale"):
            _optional_text(getattr(self, name), name)
        _refs(self.source_evidence_ids, "source_evidence_ids")
        _refs(self.source_mapping_refs, "source_mapping_refs")
        _refs(self.d03_receipt_binding_refs, "d03_receipt_binding_refs")
        for name in ("source_observed_at", "collected_at", "valid_until"):
            value = getattr(self, name)
            if value is not None:
                _timestamp(value, name)

        if self.value_state == AnalysisInputValueState.SOURCE_STATED:
            if self.value_text is None or self.source_reference is None or not self.source_evidence_ids:
                raise ValueError("source-stated input requires value, source reference and evidence IDs")
            if self.source_observed_at is None or self.collected_at is None:
                raise ValueError("source-stated input requires observed and collected timestamps")
        elif self.value_state == AnalysisInputValueState.ASSUMPTION:
            if self.value_text is None or self.assumption_rationale is None:
                raise ValueError("assumption input requires value and explicit rationale")
            if self.source_mapping_refs:
                raise ValueError("assumptions cannot claim source evidence mapping references")
            if self.d03_receipt_binding_refs:
                raise ValueError("assumptions cannot claim D03 byte-read receipt bindings")
        elif self.value_text is not None:
            raise ValueError("UNKNOWN/NOT_APPLICABLE input must not carry a numeric/text value")
        elif self.source_mapping_refs:
            raise ValueError("UNKNOWN/NOT_APPLICABLE inputs cannot claim source evidence mapping references")
        elif self.d03_receipt_binding_refs:
            raise ValueError("UNKNOWN/NOT_APPLICABLE inputs cannot claim D03 byte-read receipt bindings")

        if self.d03_receipt_binding_refs and not self.source_evidence_ids:
            raise ValueError("D03 byte-read receipt bindings require exact TIA source evidence IDs")
        if self.d03_receipt_binding_refs and not self.source_mapping_refs:
            raise ValueError("D03 byte-read receipt bindings require reviewed calculation-input mapping references")

        if self.input_kind == AnalysisInputKind.FX_RATE and self.value_state in {
            AnalysisInputValueState.SOURCE_STATED,
            AnalysisInputValueState.ASSUMPTION,
        }:
            if self.currency is None or self.base_currency is None:
                raise ValueError("FX input requires explicit source and base currencies")


@dataclass(frozen=True, slots=True)
class AnalysisInputEvidenceLink:
    """Maps one exact calculation input snapshot to one source EvidenceItem."""

    link_id: str
    scope: Scope
    offer_id: str
    offer_version: int
    input_key: str
    input_kind: AnalysisInputKind
    input_value_snapshot: str
    evidence_id: str
    source_locator: str
    extraction_method: str
    linked_by: str
    linked_at: str
    unit: str | None = None
    currency: str | None = None
    base_currency: str | None = None
    state: FieldMappingState = FieldMappingState.UNASSESSED
    mapping_reviewed_by: str | None = None
    mapping_reviewed_at: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "link_id", "offer_id", "input_key", "input_value_snapshot",
            "evidence_id", "source_locator", "extraction_method", "linked_by",
        ):
            _text(getattr(self, name), name)
        _scope(self.scope)
        if isinstance(self.offer_version, bool) or not isinstance(self.offer_version, int) or self.offer_version < 1:
            raise ValueError("offer_version must be a positive integer")
        if not isinstance(self.input_kind, AnalysisInputKind):
            raise ValueError("input_kind must be an AnalysisInputKind")
        for name in ("unit", "currency", "base_currency", "mapping_reviewed_by", "mapping_reviewed_at"):
            _optional_text(getattr(self, name), name)
        _timestamp(self.linked_at, "linked_at")
        if self.currency is not None and (
            len(self.currency) != 3 or not self.currency.isalpha()
            or self.currency != self.currency.upper()
        ):
            raise ValueError("currency must be a three-letter uppercase code")
        if self.base_currency is not None and (
            len(self.base_currency) != 3 or not self.base_currency.isalpha()
            or self.base_currency != self.base_currency.upper()
        ):
            raise ValueError("base_currency must be a three-letter uppercase code")
        if self.input_kind is AnalysisInputKind.FX_RATE and (
            self.currency is None or self.base_currency is None
        ):
            raise ValueError("FX evidence mapping requires explicit source and base currencies")
        if self.input_kind in {
            AnalysisInputKind.COST_COMPONENT, AnalysisInputKind.FREIGHT,
            AnalysisInputKind.INSURANCE, AnalysisInputKind.PORT_CHARGES,
            AnalysisInputKind.CUSTOMS_DUTY, AnalysisInputKind.TAX,
            AnalysisInputKind.INLAND_TRANSPORT, AnalysisInputKind.HANDLING,
        } and any(value is None for value in (self.unit, self.currency, self.base_currency)):
            raise ValueError("cost evidence mapping requires explicit unit and currencies")
        if not isinstance(self.state, FieldMappingState):
            raise ValueError("state must be a FieldMappingState")
        if self.state is not FieldMappingState.UNASSESSED:
            if self.mapping_reviewed_by is None or self.mapping_reviewed_at is None:
                raise ValueError("a reviewed mapping state requires reviewer and review time")
            _timestamp(self.mapping_reviewed_at, "mapping_reviewed_at")


@dataclass(frozen=True, slots=True)
class DiscoveryIdentityLink:
    """Explicit candidate/profile identity decision; never auto-merges records."""

    link_id: str
    scope: Scope
    candidate_id: str
    counterparty_id: str
    match_method: DiscoveryMatchMethod
    state: DiscoveryIdentityLinkState
    rationale: str
    created_by: str
    created_at: str
    evidence_ids: tuple[str, ...] = ()
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    supersedes_link_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("link_id", "candidate_id", "counterparty_id", "rationale", "created_by"):
            _text(getattr(self, name), name)
        _scope(self.scope)
        if self.candidate_id == self.counterparty_id:
            raise ValueError("candidate and counterparty IDs must remain distinct")
        if not isinstance(self.match_method, DiscoveryMatchMethod):
            raise ValueError("match_method must be a DiscoveryMatchMethod")
        if not isinstance(self.state, DiscoveryIdentityLinkState):
            raise ValueError("state must be a DiscoveryIdentityLinkState")
        _timestamp(self.created_at, "created_at")
        _refs(self.evidence_ids, "evidence_ids")
        _optional_text(self.reviewed_by, "reviewed_by")
        _optional_text(self.reviewed_at, "reviewed_at")
        _optional_text(self.supersedes_link_id, "supersedes_link_id")
        if self.state != DiscoveryIdentityLinkState.PROPOSED:
            if self.reviewed_by is None or self.reviewed_at is None:
                raise ValueError("a decided identity link requires reviewer and review time")
            _timestamp(self.reviewed_at, "reviewed_at")
        if self.state == DiscoveryIdentityLinkState.REVIEWED_MATCH:
            if not self.evidence_ids:
                raise ValueError("a reviewed identity match requires supporting evidence")
            if self.match_method == DiscoveryMatchMethod.NORMALIZED_NAME_COUNTRY_HINT:
                raise ValueError("normalized name/country is only a candidate hint, not identity proof")


@dataclass(frozen=True, slots=True)
class ReportLineageLink:
    """Links a report section to a source record/version and its evidence snapshot."""

    lineage_id: str
    scope: Scope
    report_id: str
    section_key: str
    source_record_kind: ReportSourceRecordKind
    source_record_id: str
    generated_at: str
    evidence_ids: tuple[str, ...] = ()
    source_record_version: int | None = None
    source_observed_at: str | None = None
    lineage_gap_note: str | None = None

    def __post_init__(self) -> None:
        for name in ("lineage_id", "report_id", "section_key", "source_record_id"):
            _text(getattr(self, name), name)
        _scope(self.scope)
        if not isinstance(self.source_record_kind, ReportSourceRecordKind):
            raise ValueError("source_record_kind must be a ReportSourceRecordKind")
        _timestamp(self.generated_at, "generated_at")
        _refs(self.evidence_ids, "evidence_ids")
        if self.source_record_version is not None and (
            isinstance(self.source_record_version, bool)
            or not isinstance(self.source_record_version, int)
            or self.source_record_version < 1
        ):
            raise ValueError("source_record_version must be a positive integer")
        if self.source_observed_at is not None:
            _timestamp(self.source_observed_at, "source_observed_at")
        _optional_text(self.lineage_gap_note, "lineage_gap_note")
        if (
            not self.evidence_ids
            or self.source_record_version is None
            or self.source_observed_at is None
        ) and self.lineage_gap_note is None:
            raise ValueError("missing evidence/version/observation must explicitly record the lineage gap")
