"""Pure, non-persistent WP-4 commercial-context domain types.

These records describe commercial context and sourced assertions only. They do
not create legal rights, authorize activity, calculate remuneration or post
Finance actuals.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
import re

from group_foundation.models import Scope


class TransactionStructure(StrEnum):
    GOODS_PURCHASE_OR_RESALE = "goods_purchase_or_resale"
    SOURCING_SERVICE = "sourcing_service"
    LOGISTICS_SERVICE = "logistics_service"
    WAREHOUSING_OR_HANDLING_SERVICE = "warehousing_or_handling_service"
    INSPECTION_OR_TESTING_SERVICE = "inspection_or_testing_service"
    INTRODUCTION_OR_REFERRAL_SERVICE = "introduction_or_referral_service"
    OTHER = "other"
    UNKNOWN = "unknown"


class SupplyCommitmentPattern(StrEnum):
    SPOT = "spot"
    RECURRING = "recurring"
    TERM_CONTRACT = "term_contract"
    FRAMEWORK_OR_CALL_OFF = "framework_or_call_off"
    OTHER = "other"
    UNKNOWN = "unknown"


class RelationshipType(StrEnum):
    SELLS_TO = "sells_to"
    BUYS_FROM = "buys_from"
    PROVIDES_SERVICE_TO = "provides_service_to"
    INTRODUCES_TO = "introduces_to"
    SUBCONTRACTS_FOR = "subcontracts_for"
    FULFILLS_FOR = "fulfills_for"
    OTHER = "other"
    UNKNOWN = "unknown"


class ParticipantFunction(StrEnum):
    BUYER = "buyer"
    SELLER = "seller"
    SUPPLIER = "supplier"
    SERVICE_PROVIDER = "service_provider"
    INTRODUCER = "introducer"
    SUBCONTRACTOR = "subcontractor"
    CARRIER = "carrier"
    WAREHOUSE = "warehouse"
    INSPECTOR = "inspector"
    OTHER = "other"
    UNKNOWN = "unknown"


class TIARoleActivity(StrEnum):
    NO_REPRESENTATION_CLAIMED = "no_representation_claimed"
    INFORMATION_PROVIDER = "information_provider"
    INTRODUCTION_COORDINATOR = "introduction_coordinator"
    SOURCING_COORDINATOR = "sourcing_coordinator"
    LOGISTICS_COORDINATOR = "logistics_coordinator"
    INSPECTION_COORDINATOR = "inspection_coordinator"
    OTHER = "other"
    UNKNOWN = "unknown"


class RemunerationScenarioType(StrEnum):
    FIXED_SERVICE_FEE = "fixed_service_fee"
    VARIABLE_SERVICE_FEE = "variable_service_fee"
    SUCCESS_FEE = "success_fee"
    REFERRAL_FEE = "referral_fee"
    BROKERAGE_FEE = "brokerage_fee"
    RETAINER = "retainer"
    REVENUE_SHARE = "revenue_share"
    PROFIT_SHARE = "profit_share"
    OTHER = "other"
    UNKNOWN = "unknown"


class RemunerationCalculationBase(StrEnum):
    PER_UNIT = "per_unit"
    PER_MILESTONE = "per_milestone"
    PER_HOUR = "per_hour"
    GROSS_REVENUE = "gross_revenue"
    NET_REVENUE = "net_revenue"
    COLLECTED_REVENUE = "collected_revenue"
    FIXED_AMOUNT = "fixed_amount"
    OTHER = "other"
    UNKNOWN = "unknown"


def _required_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")


def _optional_text(value: str | None, name: str) -> None:
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise ValueError(f"{name} must be non-empty text when provided")


def _validate_scope(scope: Scope) -> None:
    if (
        not isinstance(scope, Scope)
        or not isinstance(scope.group_id, str)
        or not scope.group_id.strip()
        or not isinstance(scope.business_id, str)
        or not scope.business_id.strip()
    ):
        raise ValueError("An exact Group and Business scope is required")


def _validate_text_tuple(values: tuple[str, ...], name: str, *, required: bool = False) -> None:
    if not isinstance(values, tuple):
        raise ValueError(f"{name} must be a tuple")
    if required and not values:
        raise ValueError(f"{name} must not be empty")
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{name} must contain non-empty text values")
    if len(set(values)) != len(values):
        raise ValueError(f"{name} values must be unique")


def _validate_offset_timestamp(value: str, name: str) -> None:
    _required_text(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include an explicit UTC offset")


@dataclass(frozen=True, slots=True)
class CommercialParticipant:
    """Reference to an existing party/record; not a new identity master."""

    participant_ref: str
    scope: Scope
    function: ParticipantFunction
    source_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _required_text(self.participant_ref, "participant_ref")
        _validate_scope(self.scope)
        if not isinstance(self.function, ParticipantFunction):
            raise ValueError("function must be a ParticipantFunction")
        _validate_text_tuple(self.source_refs, "source_refs")
        if self.function not in {ParticipantFunction.UNKNOWN, ParticipantFunction.OTHER} and not self.source_refs:
            raise ValueError("a sourced participant function requires source_refs")


@dataclass(frozen=True, slots=True)
class CommercialRelationshipAssertion:
    """Directional, sourced commercial relationship; no legal authority is implied."""

    relationship_id: str
    scope: Scope
    from_participant_ref: str
    to_participant_ref: str
    relationship_type: RelationshipType
    source_wording: str
    evidence_refs: tuple[str, ...]
    observed_at: str
    valid_from: str | None = None
    valid_to: str | None = None

    def __post_init__(self) -> None:
        for name in ("relationship_id", "from_participant_ref", "to_participant_ref", "source_wording"):
            _required_text(getattr(self, name), name)
        if self.from_participant_ref == self.to_participant_ref:
            raise ValueError("relationship endpoints must be different participants")
        _validate_scope(self.scope)
        if not isinstance(self.relationship_type, RelationshipType):
            raise ValueError("relationship_type must be a RelationshipType")
        _validate_text_tuple(self.evidence_refs, "evidence_refs", required=True)
        _validate_offset_timestamp(self.observed_at, "observed_at")
        _optional_text(self.valid_from, "valid_from")
        _optional_text(self.valid_to, "valid_to")


@dataclass(frozen=True, slots=True)
class TIARoleAssertion:
    """Descriptive operational activity assertion; never an authorization grant."""

    role_assertion_id: str
    scope: Scope
    activity: TIARoleActivity
    served_party_ref: str | None = None
    product_service_ref: str | None = None
    context_ref: str | None = None
    geography: str | None = None
    term_start: str | None = None
    term_end: str | None = None
    source_ref: str | None = None
    supporting_authority_reference: str | None = None
    restrictions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _required_text(self.role_assertion_id, "role_assertion_id")
        _validate_scope(self.scope)
        if not isinstance(self.activity, TIARoleActivity):
            raise ValueError("activity must be a TIARoleActivity")
        _optional_text(self.served_party_ref, "served_party_ref")
        _optional_text(self.product_service_ref, "product_service_ref")
        _optional_text(self.context_ref, "context_ref")
        _optional_text(self.geography, "geography")
        _optional_text(self.term_start, "term_start")
        _optional_text(self.term_end, "term_end")
        _optional_text(self.source_ref, "source_ref")
        _optional_text(self.supporting_authority_reference, "supporting_authority_reference")
        _validate_text_tuple(self.restrictions, "restrictions")
        if self.activity == TIARoleActivity.NO_REPRESENTATION_CLAIMED:
            if self.served_party_ref is not None:
                raise ValueError("no-representation assertion must not name a served party")
        elif self.activity != TIARoleActivity.UNKNOWN:
            if self.served_party_ref is None:
                raise ValueError("an operational TIA role must identify the party served")
            if self.source_ref is None:
                raise ValueError("an operational TIA role requires a source reference")


@dataclass(frozen=True, slots=True)
class D05ContractReference:
    """Opaque reference to D05's authoritative contract/clause records."""

    reference_id: str
    scope: Scope
    d05_contract_record_ref: str
    d05_contract_version: int
    clause_evidence_refs: tuple[str, ...]
    holder_party_ref: str
    grantor_party_ref: str
    activity: str
    territory: str | None = None
    term: str | None = None
    restrictions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in (
            "reference_id", "d05_contract_record_ref", "holder_party_ref",
            "grantor_party_ref", "activity",
        ):
            _required_text(getattr(self, name), name)
        _validate_scope(self.scope)
        if (
            isinstance(self.d05_contract_version, bool)
            or not isinstance(self.d05_contract_version, int)
            or self.d05_contract_version < 1
        ):
            raise ValueError("d05_contract_version must be a positive integer")
        _validate_text_tuple(self.clause_evidence_refs, "clause_evidence_refs", required=True)
        _optional_text(self.territory, "territory")
        _optional_text(self.term, "term")
        _validate_text_tuple(self.restrictions, "restrictions")
        if self.holder_party_ref == self.grantor_party_ref:
            raise ValueError("holder and grantor must be different parties")


@dataclass(frozen=True, slots=True)
class RemunerationScenario:
    """Non-binding scenario inputs; no entitlement, calculation or Finance posting."""

    scenario_id: str
    scope: Scope
    scenario_type: RemunerationScenarioType
    calculation_base: RemunerationCalculationBase
    payer_party_ref: str | None = None
    payee_party_ref: str | None = None
    proposed_rate_text: str | None = None
    proposed_amount: Decimal | None = None
    currency: str | None = None
    formula_description: str | None = None
    trigger_description: str | None = None
    earning_condition: str | None = None
    due_timing: str | None = None
    expenses: tuple[str, ...] = ()
    exclusions: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    conflict_disclosure_ref: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        _required_text(self.scenario_id, "scenario_id")
        _validate_scope(self.scope)
        if not isinstance(self.scenario_type, RemunerationScenarioType):
            raise ValueError("scenario_type must be a RemunerationScenarioType")
        if not isinstance(self.calculation_base, RemunerationCalculationBase):
            raise ValueError("calculation_base must be a RemunerationCalculationBase")
        for name in (
            "payer_party_ref", "payee_party_ref", "proposed_rate_text", "currency",
            "formula_description", "trigger_description", "earning_condition", "due_timing",
            "conflict_disclosure_ref",
        ):
            _optional_text(getattr(self, name), name)
        if self.proposed_amount is not None:
            if not isinstance(self.proposed_amount, Decimal) or not self.proposed_amount.is_finite():
                raise ValueError("proposed_amount must be a finite Decimal when provided")
            if self.currency is None:
                raise ValueError("currency is required when proposed_amount is provided")
            if self.calculation_base == RemunerationCalculationBase.UNKNOWN:
                raise ValueError("a proposed amount requires an explicit calculation base")
        if self.currency is not None and not re.fullmatch(r"[A-Z]{3}", self.currency):
            raise ValueError("currency must be a three-letter uppercase code")
        if self.proposed_rate_text is not None and self.calculation_base == RemunerationCalculationBase.UNKNOWN:
            raise ValueError("a proposed rate requires an explicit calculation base")
        for name in ("expenses", "exclusions", "assumptions", "evidence_refs"):
            _validate_text_tuple(getattr(self, name), name)
        if not self.assumptions and not self.evidence_refs:
            raise ValueError("a scenario must preserve at least one assumption or evidence reference")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")


@dataclass(frozen=True, slots=True)
class ConflictDisclosure:
    """Factual disclosure record; it does not determine legal clearance."""

    disclosure_id: str
    scope: Scope
    context_ref: str
    participant_refs: tuple[str, ...]
    parties_served_refs: tuple[str, ...]
    description: str
    disclosed_by: str
    disclosed_at: str
    source_refs: tuple[str, ...] = ()
    review_reference: str | None = None
    restrictions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("disclosure_id", "context_ref", "description", "disclosed_by"):
            _required_text(getattr(self, name), name)
        _validate_scope(self.scope)
        _validate_text_tuple(self.participant_refs, "participant_refs", required=True)
        _validate_text_tuple(self.parties_served_refs, "parties_served_refs")
        _validate_offset_timestamp(self.disclosed_at, "disclosed_at")
        _validate_text_tuple(self.source_refs, "source_refs")
        _optional_text(self.review_reference, "review_reference")
        _validate_text_tuple(self.restrictions, "restrictions")


@dataclass(frozen=True, slots=True)
class ParticipantAllocation:
    """Participant-level source values; no arithmetic or automatic aggregation."""

    allocation_id: str
    scope: Scope
    participant_ref: str
    product_service_ref: str | None = None
    quantity_source_value: str | None = None
    unit: str | None = None
    period: str | None = None
    product_grade: str | None = None
    site_or_route: str | None = None
    currency: str | None = None
    price_source_value: str | None = None
    price_basis: str | None = None
    delivery_basis: str | None = None
    allocated_quantity_source_value: str | None = None
    unallocated_quantity_source_value: str | None = None
    shortfall_quantity_source_value: str | None = None
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _required_text(self.allocation_id, "allocation_id")
        _required_text(self.participant_ref, "participant_ref")
        _validate_scope(self.scope)
        for name in (
            "product_service_ref", "quantity_source_value", "unit", "period", "product_grade", "site_or_route",
            "currency", "price_source_value", "price_basis", "delivery_basis",
            "allocated_quantity_source_value", "unallocated_quantity_source_value",
            "shortfall_quantity_source_value",
        ):
            _optional_text(getattr(self, name), name)
        if self.currency is not None and not re.fullmatch(r"[A-Z]{3}", self.currency):
            raise ValueError("currency must be a three-letter uppercase code")
        _validate_text_tuple(self.evidence_refs, "evidence_refs")
        sourced_values = (
            self.quantity_source_value, self.price_source_value,
            self.allocated_quantity_source_value, self.unallocated_quantity_source_value,
            self.shortfall_quantity_source_value,
        )
        if any(value is not None for value in sourced_values) and not self.evidence_refs:
            raise ValueError("source quantity/price values require evidence_refs")


def allocations_comparable(left: ParticipantAllocation, right: ParticipantAllocation) -> bool:
    """Return whether source dimensions align; this function never aggregates values."""
    if not isinstance(left, ParticipantAllocation) or not isinstance(right, ParticipantAllocation):
        raise TypeError("both values must be ParticipantAllocation instances")
    dimensions = (
        "product_service_ref", "unit", "period", "product_grade", "site_or_route",
        "currency", "price_basis", "delivery_basis",
    )
    if left.scope != right.scope:
        return False
    for name in dimensions:
        left_value = getattr(left, name)
        right_value = getattr(right, name)
        if left_value is None or right_value is None or left_value != right_value:
            return False
    return True


@dataclass(frozen=True, slots=True)
class TIACommercialContext:
    """TIA-side commercial context; D07 identity remains external and canonical."""

    context_id: str
    scope: Scope
    title: str
    transaction_structure: TransactionStructure = TransactionStructure.UNKNOWN
    supply_commitment_pattern: SupplyCommitmentPattern = SupplyCommitmentPattern.UNKNOWN
    d07_link_reference: str | None = None
    transaction_structure_evidence_refs: tuple[str, ...] = ()
    supply_commitment_evidence_refs: tuple[str, ...] = ()
    participants: tuple[CommercialParticipant, ...] = ()
    relationships: tuple[CommercialRelationshipAssertion, ...] = ()
    tia_roles: tuple[TIARoleAssertion, ...] = ()
    contractual_right_references: tuple[D05ContractReference, ...] = ()
    remuneration_scenarios: tuple[RemunerationScenario, ...] = ()
    conflict_disclosures: tuple[ConflictDisclosure, ...] = ()
    allocations: tuple[ParticipantAllocation, ...] = ()
    version: int = 1

    def __post_init__(self) -> None:
        _required_text(self.context_id, "context_id")
        _required_text(self.title, "title")
        _validate_scope(self.scope)
        if not isinstance(self.transaction_structure, TransactionStructure):
            raise ValueError("transaction_structure must be a TransactionStructure")
        if not isinstance(self.supply_commitment_pattern, SupplyCommitmentPattern):
            raise ValueError("supply_commitment_pattern must be a SupplyCommitmentPattern")
        _optional_text(self.d07_link_reference, "d07_link_reference")
        _validate_text_tuple(self.transaction_structure_evidence_refs, "transaction_structure_evidence_refs")
        _validate_text_tuple(self.supply_commitment_evidence_refs, "supply_commitment_evidence_refs")
        if self.transaction_structure != TransactionStructure.UNKNOWN and not self.transaction_structure_evidence_refs:
            raise ValueError("a known transaction structure requires evidence references")
        if self.supply_commitment_pattern != SupplyCommitmentPattern.UNKNOWN and not self.supply_commitment_evidence_refs:
            raise ValueError("a known supply/commitment pattern requires evidence references")
        collections = (
            ("participants", self.participants, CommercialParticipant, "participant_ref"),
            ("relationships", self.relationships, CommercialRelationshipAssertion, "relationship_id"),
            ("tia_roles", self.tia_roles, TIARoleAssertion, "role_assertion_id"),
            ("contractual_right_references", self.contractual_right_references, D05ContractReference, "reference_id"),
            ("remuneration_scenarios", self.remuneration_scenarios, RemunerationScenario, "scenario_id"),
            ("conflict_disclosures", self.conflict_disclosures, ConflictDisclosure, "disclosure_id"),
            ("allocations", self.allocations, ParticipantAllocation, "allocation_id"),
        )
        for name, values, expected_type, id_field in collections:
            if not isinstance(values, tuple) or any(not isinstance(item, expected_type) for item in values):
                raise ValueError(f"{name} must be a tuple of {expected_type.__name__} values")
            if len({getattr(item, id_field) for item in values}) != len(values):
                raise ValueError(f"{name} identifiers must be unique")
            if any(item.scope != self.scope for item in values):
                raise ValueError(f"all {name} must match the commercial context scope")

        participant_refs = {item.participant_ref for item in self.participants}
        for relationship in self.relationships:
            if relationship.from_participant_ref not in participant_refs or relationship.to_participant_ref not in participant_refs:
                raise ValueError("relationship endpoints must be participants in the context")
        for role in self.tia_roles:
            if role.served_party_ref is not None and role.served_party_ref not in participant_refs:
                raise ValueError("TIARole served party must be a participant in the context")
        for right in self.contractual_right_references:
            if right.holder_party_ref not in participant_refs or right.grantor_party_ref not in participant_refs:
                raise ValueError("D05 contract reference parties must be participants in the context")
        for scenario in self.remuneration_scenarios:
            if scenario.payer_party_ref is not None and scenario.payer_party_ref not in participant_refs:
                raise ValueError("remuneration payer must be a participant in the context")
            if scenario.payee_party_ref is not None and scenario.payee_party_ref not in participant_refs:
                raise ValueError("remuneration payee must be a participant in the context")
        for disclosure in self.conflict_disclosures:
            if not set(disclosure.participant_refs).issubset(participant_refs):
                raise ValueError("conflict disclosure participants must belong to the context")
            if not set(disclosure.parties_served_refs).issubset(participant_refs):
                raise ValueError("conflict disclosure served parties must belong to the context")
        for allocation in self.allocations:
            if allocation.participant_ref not in participant_refs:
                raise ValueError("allocation participant must belong to the context")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
