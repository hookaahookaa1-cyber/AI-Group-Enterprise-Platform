"""Progressive product-specific trade requirements and clarification drafting.

Initial discovery remains permissive. Product-family requirements are evaluated
only when matching/qualification work is requested. Structured attributes use
stable key=value entries in ProductRequirements.other_requirements to preserve
the current request codec and existing persisted records.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from typing import Mapping

from .models import ProductRequirements, RequestStage, TradeRequest


@dataclass(frozen=True, slots=True)
class ProductRequirement:
    key: str
    question: str
    stages: tuple[RequestStage, ...]


@dataclass(frozen=True, slots=True)
class ProductRequirementsAssessment:
    product_family: str
    stage: RequestStage
    missing_fields: tuple[str, ...]
    clarification_questions: tuple[str, ...]

    @property
    def is_ready_for_stage(self) -> bool:
        return not self.missing_fields


_PROFILES = (
    ("crude_fish_oil", ("crude fish oil", "fish oil"), (
        ProductRequirement("grade_or_intended_use", "Confirm the required grade and intended use.", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("epa_dha_min_pct", "What minimum EPA+DHA percentage is required?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("ffa_max_pct", "What maximum FFA percentage is permitted?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("totox_max", "Please confirm the buyer's maximum TOTOX requirement, if applicable.", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("origin_countries", "Which goods-origin countries are acceptable? Keep origin distinct from supplier location.", (RequestStage.COMMERCIAL_QUALIFICATION,)),
    )),
    ("coal", ("coal", "thermal coal", "steam coal"), (
        ProductRequirement("grade_or_intended_use", "Confirm coal grade and intended use (for example, thermal or industrial).", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("gross_calorific_value", "What gross calorific value is required, and on which basis?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("sulfur_max_pct", "What is the maximum sulfur percentage and test basis?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("ash_max_pct", "What is the maximum ash percentage and test basis?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("moisture_max_pct", "What is the maximum total moisture percentage and test basis?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("destination_country", "Which destination country or market should discovery target?", (RequestStage.COMMERCIAL_QUALIFICATION,)),
    )),
    ("apples", ("apple", "apples"), (
        ProductRequirement("variety", "Which apple variety or acceptable varieties are required?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("grade_or_intended_use", "Confirm the required grade, size range and intended use.", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("packaging", "What packaging format, pack weight and labeling are required?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("harvest_season", "Which harvest and shipment window is acceptable?", (RequestStage.PRODUCT_MATCHING,)),
        ProductRequirement("destination_country", "Confirm the destination country and receiving market.", (RequestStage.COMMERCIAL_QUALIFICATION,)),
    )),
)
_PREFIX = "tia.requirement."


def identify_product_family(product_name: str) -> str:
    normalized = " ".join(product_name.casefold().replace("-", " ").split())
    for family, terms, _requirements in _PROFILES:
        if any(term in normalized for term in terms):
            return family
    return "general"


def _attributes(product: ProductRequirements) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in product.other_requirements:
        if item.startswith(_PREFIX) and "=" in item:
            key, value = item[len(_PREFIX):].split("=", 1)
            if key and value.strip():
                result[key] = value.strip()
    return result


def _has_value(request: TradeRequest, key: str, attributes: Mapping[str, str]) -> bool:
    # Canonical fields take precedence over legacy tia.requirement.* shadows.
    if key == "origin_countries":
        return bool(request.origin_countries)
    if key == "destination_country":
        return bool(request.destination_country)
    if key == "grade_or_intended_use":
        return bool(request.product.grade_or_intended_use)
    if key == "epa_dha_min_pct":
        return request.product.epa_dha_min_pct is not None
    if key == "ffa_max_pct":
        return request.product.ffa_max_pct is not None
    return key in attributes


def assess_product_requirements(
    request: TradeRequest, *, stage: RequestStage = RequestStage.INITIAL_DISCOVERY,
) -> ProductRequirementsAssessment:
    """Assess only the selected stage; unknown product families remain unblocked."""
    if not isinstance(request, TradeRequest):
        raise TypeError("request must be a TradeRequest")
    if not isinstance(stage, RequestStage):
        raise TypeError("stage must be a RequestStage")
    family = identify_product_family(request.product.product_name)
    if stage == RequestStage.INITIAL_DISCOVERY or family == "general":
        return ProductRequirementsAssessment(family, stage, (), ())
    profile = next(item[2] for item in _PROFILES if item[0] == family)
    attributes = _attributes(request.product)
    missing = tuple(item for item in profile
                    if stage in item.stages and not _has_value(request, item.key, attributes))
    return ProductRequirementsAssessment(
        family, stage, tuple(item.key for item in missing),
        tuple(item.question for item in missing),
    )


def _current_requirement_value(
    request: TradeRequest, key: str, attributes: Mapping[str, str],
) -> str | None:
    """Return the currently authoritative value without changing its source."""
    if key == "grade_or_intended_use":
        return request.product.grade_or_intended_use
    if key == "epa_dha_min_pct":
        return (
            str(request.product.epa_dha_min_pct)
            if request.product.epa_dha_min_pct is not None else None
        )
    if key == "ffa_max_pct":
        return (
            str(request.product.ffa_max_pct)
            if request.product.ffa_max_pct is not None else None
        )
    if key in attributes:
        return attributes[key]
    if key == "origin_countries" and request.origin_countries:
        return ", ".join(request.origin_countries)
    if key == "destination_country":
        return request.destination_country
    return None


def apply_requirement_updates(
    request: TradeRequest, *, expected_version: int,
    changes: Mapping[str, str], occurred_at: str,
    change_reason: str | None = None,
    evidence_reference: str | None = None,
) -> TradeRequest:
    """Create the next immutable request snapshot; caller persists and audits it.

    Changing an already populated value requires a non-empty reason or an
    evidence reference. Those provenance values are validated here but are
    deliberately not copied into product payloads or audit payloads; the future
    durable update workflow must retain them in its separately approved
    provenance record before enabling writes.

    This function never communicates externally or approves commercial terms.
    The caller must persist with expected_version and append its scoped audit
    event in the same supported transaction boundary.
    """
    if not isinstance(request, TradeRequest):
        raise TypeError("request must be a TradeRequest")
    if isinstance(expected_version, bool) or not isinstance(expected_version, int):
        raise ValueError("expected_version must be an integer")
    if expected_version != request.version:
        raise ValueError("stale trade request version")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise ValueError("occurred_at is required")
    if not isinstance(changes, Mapping) or not changes:
        raise ValueError("at least one requirement change is required")
    family = identify_product_family(request.product.product_name)
    profile = next((item[2] for item in _PROFILES if item[0] == family), ())
    # Geography remains part of TradeRequest configuration, not ProductRequirements.
    # The owner-approved requirements-update contract is product-only; accepting
    # these keys here would persist shadow values in other_requirements while the
    # authoritative request geography stayed unchanged.
    allowed = {
        item.key for item in profile
        if item.key not in {"origin_countries", "destination_country"}
    }
    normalized: dict[str, str] = {}
    for key, value in changes.items():
        if key not in allowed:
            raise ValueError(f"unsupported requirement key: {key}")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be non-empty text")
        normalized[key] = value.strip()
    existing = _attributes(request.product)
    changed_existing = tuple(
        key for key, value in normalized.items()
        if (current := _current_requirement_value(request, key, existing)) is not None
        and current != value
    )
    if change_reason is not None and (
        not isinstance(change_reason, str) or not change_reason.strip()
        or len(change_reason.strip()) > 1000
    ):
        raise ValueError("change_reason must be non-empty text of at most 1000 characters")
    if evidence_reference is not None and (
        not isinstance(evidence_reference, str) or not evidence_reference.strip()
        or len(evidence_reference.strip()) > 500
    ):
        raise ValueError("evidence_reference must be non-empty text of at most 500 characters")
    if changed_existing and change_reason is None and evidence_reference is None:
        raise ValueError(
            "changing an existing requirement value requires change_reason or evidence_reference"
        )
    typed_changes: dict[str, object] = {}
    for key in ("grade_or_intended_use",):
        if key in normalized:
            typed_changes[key] = normalized.pop(key)
    for key in ("epa_dha_min_pct", "ffa_max_pct"):
        if key in normalized:
            try:
                typed_changes[key] = Decimal(normalized.pop(key))
            except InvalidOperation as exc:
                raise ValueError(f"{key} must be a valid decimal percentage") from exc

    # Do not let legacy shadow entries override canonical typed product fields.
    for key in ("grade_or_intended_use", "epa_dha_min_pct", "ffa_max_pct"):
        existing.pop(key, None)
    existing.update(normalized)
    retained = tuple(item for item in request.product.other_requirements
                     if not item.startswith(_PREFIX))
    updated_attributes = tuple(f"{_PREFIX}{key}={value}"
                               for key, value in sorted(existing.items()))
    updated_product = replace(
        request.product,
        **typed_changes,
        other_requirements=retained + updated_attributes,
    )
    return replace(request, product=updated_product, version=request.version + 1, updated_at=occurred_at)
