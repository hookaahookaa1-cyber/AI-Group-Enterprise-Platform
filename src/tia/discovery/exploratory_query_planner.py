"""Bounded exploratory query planning that preserves unresolved raw trade inputs.

This planner is deliberately separate from the strict canonical CountryRole
planner. It can create search intents from user wording without inventing ISO
codes, language packs, translations, country roles or verified facts.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import re

from tia.discovery.query_planner import DEFAULT_SOURCE_CATEGORIES
from tia.requests.models import TradeRequest


EXPLORATORY_PLAN_VERSION = "tia-exploratory-country-desk-plan-v1"
_ALLOWED_ROLES = {
    "origin", "production", "processing", "export_market", "supplier_market",
    "buyer_market", "destination", "transit", "logistics_hub",
}
_ALLOWED_STATES = {"USER_PROVIDED", "AI_INFERRED", "UNKNOWN"}
_LANGUAGE_TAG = re.compile(r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
_COUNTRY_CODE_HINT = re.compile(r"^[A-Z]{2}$")


def _text(value: str, field: str, *, maximum: int = 512) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field} must be non-empty trimmed text")
    if len(value.encode("utf-8")) > maximum or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError(f"{field} exceeds its bound or contains control characters")
    return value


def _state(value: str, field: str) -> None:
    if value not in _ALLOWED_STATES:
        raise ValueError(f"{field} must be USER_PROVIDED, AI_INFERRED or UNKNOWN")


def _refs(values: tuple[str, ...], field: str) -> None:
    if not isinstance(values, tuple) or len(values) > 12:
        raise ValueError(f"{field} must be an immutable tuple of at most 12 references")
    for value in values:
        _text(value, field, maximum=512)
    if len(set(values)) != len(values):
        raise ValueError(f"{field} must not contain duplicates")


def _confidence(value: float | None, field: str) -> None:
    if value is not None and (
        isinstance(value, bool) or not isinstance(value, (int, float))
        or not math.isfinite(value) or not 0.0 <= value <= 1.0
    ):
        raise ValueError(f"{field} must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class ExploratoryCountryHint:
    """Raw country wording plus optional non-authoritative hints.

    country_code_hint is never treated as a canonical ISO resolution by this
    planner. Canonical country identity belongs to the strict reference path.
    """

    original_text: str
    role_hint: str | None = None
    country_code_hint: str | None = None
    evidence_state: str = "USER_PROVIDED"
    producer: str = "user"
    confidence: float | None = None
    source_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _text(self.original_text, "original country text")
        if self.role_hint is not None and self.role_hint not in _ALLOWED_ROLES:
            raise ValueError("role_hint is unsupported")
        if self.country_code_hint is not None and not _COUNTRY_CODE_HINT.fullmatch(self.country_code_hint):
            raise ValueError("country_code_hint must be an uppercase alpha-2 candidate")
        _state(self.evidence_state, "country evidence_state")
        _text(self.producer, "country producer", maximum=128)
        _confidence(self.confidence, "country confidence")
        _refs(self.source_refs, "country source_refs")


@dataclass(frozen=True, slots=True)
class ExploratoryLocalizedTerms:
    """A bounded terminology proposal; empty fields are valid and visible."""

    language: str | None = None
    product_terms: tuple[str, ...] = ()
    supplier_terms: tuple[str, ...] = ()
    source_category_terms: tuple[tuple[str, tuple[str, ...]], ...] = ()
    evidence_state: str = "UNKNOWN"
    producer: str = "planner-fallback"
    confidence: float | None = None
    source_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.language is not None and not _LANGUAGE_TAG.fullmatch(self.language):
            raise ValueError("language must be a normalized language tag or None")
        for field in ("product_terms", "supplier_terms"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or len(values) > 8:
                raise ValueError(f"{field} must be an immutable tuple of at most 8 terms")
            for value in values:
                _text(value, field)
        if not isinstance(self.source_category_terms, tuple) or len(self.source_category_terms) > 12:
            raise ValueError("source_category_terms must be an immutable tuple of at most 12 categories")
        keys = []
        for category, terms in self.source_category_terms:
            _text(category, "source category")
            if not isinstance(terms, tuple) or len(terms) > 6:
                raise ValueError("each source category term set must contain at most 6 terms")
            for term in terms:
                _text(term, "source category term")
            keys.append(category)
        if len(keys) != len(set(keys)):
            raise ValueError("source_category_terms must not contain duplicate categories")
        _state(self.evidence_state, "terms evidence_state")
        _text(self.producer, "terms producer", maximum=128)
        _confidence(self.confidence, "terms confidence")
        _refs(self.source_refs, "terms source_refs")


@dataclass(frozen=True, slots=True)
class ExploratoryCountryDeskIntent:
    request_id: str
    request_version: int
    product_text: str
    country_hints: tuple[ExploratoryCountryHint, ...]
    source_categories: tuple[str, ...]
    localized_terms: tuple[ExploratoryLocalizedTerms, ...] = ()
    specification_terms: tuple[str, ...] = ()
    max_queries: int = 40

    def __post_init__(self) -> None:
        _text(self.request_id, "request_id", maximum=128)
        _text(self.product_text, "product_text")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")
        if not isinstance(self.country_hints, tuple) or len(self.country_hints) > 40:
            raise ValueError("country_hints must be an immutable tuple of at most 40 hints")
        if any(not isinstance(item, ExploratoryCountryHint) for item in self.country_hints):
            raise ValueError("country_hints must contain ExploratoryCountryHint entries")
        if not isinstance(self.localized_terms, tuple) or len(self.localized_terms) > 12:
            raise ValueError("localized_terms must be an immutable tuple of at most 12 term packs")
        if any(not isinstance(item, ExploratoryLocalizedTerms) for item in self.localized_terms):
            raise ValueError("localized_terms must contain ExploratoryLocalizedTerms entries")
        languages = [item.language for item in self.localized_terms]
        if len(languages) != len(set(languages)):
            raise ValueError("localized term languages must be unique, including None")
        if not isinstance(self.source_categories, tuple) or not 1 <= len(self.source_categories) <= 12:
            raise ValueError("source_categories must contain 1 to 12 categories")
        for category in self.source_categories:
            _text(category, "source category")
        if len(set(self.source_categories)) != len(self.source_categories):
            raise ValueError("source_categories must be unique")
        if not isinstance(self.specification_terms, tuple) or len(self.specification_terms) > 24:
            raise ValueError("specification_terms must be an immutable tuple of at most 24 terms")
        for term in self.specification_terms:
            _text(term, "specification term")
        if isinstance(self.max_queries, bool) or not isinstance(self.max_queries, int) or not 1 <= self.max_queries <= 100:
            raise ValueError("max_queries must be between 1 and 100")


@dataclass(frozen=True, slots=True)
class ExploratoryCountryDeskQuery:
    query_id: str
    language: str | None
    country_text: str
    country_code_hint: str | None
    country_role_hint: str | None
    source_category: str
    product_terms: tuple[str, ...]
    specification_terms: tuple[str, ...]
    supplier_terms: tuple[str, ...]
    source_terms: tuple[str, ...]
    query_text: str
    country_evidence_state: str
    terms_evidence_state: str
    country_producer: str
    terms_producer: str
    country_confidence: float | None
    terms_confidence: float | None
    country_source_refs: tuple[str, ...]
    terms_source_refs: tuple[str, ...]
    exploratory_disposition: str
    reason_codes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ExploratoryCountryDeskPlan:
    plan_version: str
    request_id: str
    request_version: int
    queries: tuple[ExploratoryCountryDeskQuery, ...]
    uncovered_reasons: tuple[str, ...]
    content_digest: str


def build_exploratory_country_desk_plan(
    intent: ExploratoryCountryDeskIntent,
) -> ExploratoryCountryDeskPlan:
    """Build bounded text-first queries without canonicalizing unresolved inputs."""
    if not isinstance(intent, ExploratoryCountryDeskIntent):
        raise TypeError("intent must be an ExploratoryCountryDeskIntent")
    terms_sets = intent.localized_terms or (ExploratoryLocalizedTerms(),)
    uncovered: list[str] = []
    if not intent.country_hints:
        uncovered.append("COUNTRY_FRONTIER_EMPTY")
    queries: list[ExploratoryCountryDeskQuery] = []

    for country in intent.country_hints:
        for terms in terms_sets:
            category_terms = dict(terms.source_category_terms)
            for category in intent.source_categories:
                supplied_source_terms = category_terms.get(category, ())
                source_terms = supplied_source_terms or (category.replace("_", " "),)
                reason_codes = []
                if country.country_code_hint is None:
                    reason_codes.append("COUNTRY_IDENTITY_UNRESOLVED")
                if country.role_hint is None:
                    reason_codes.append("ROLE_AMBIGUOUS")
                if terms.language is None:
                    reason_codes.append("LANGUAGE_UNRESOLVED")
                if not supplied_source_terms:
                    reason_codes.append("SOURCE_TERM_GENERIC_FALLBACK")
                if terms.evidence_state == "AI_INFERRED":
                    reason_codes.append("TERMS_AI_INFERRED")
                if country.evidence_state == "AI_INFERRED":
                    reason_codes.append("COUNTRY_AI_INFERRED")

                parts = (
                    intent.product_text,
                    *terms.product_terms,
                    *intent.specification_terms,
                    *terms.supplier_terms,
                    country.original_text,
                    *source_terms,
                )
                query_text = " ".join(dict.fromkeys(part for part in parts if part))
                if "AI_INFERRED" in {country.evidence_state, terms.evidence_state}:
                    disposition = "AI_INFERRED_EXPLORATORY"
                elif country.evidence_state == terms.evidence_state == "USER_PROVIDED":
                    disposition = "USER_SUPPLIED_EXPLORATORY"
                else:
                    disposition = "UNKNOWN_EXPLORATORY"
                identity = {
                    "version": EXPLORATORY_PLAN_VERSION,
                    "request_id": intent.request_id,
                    "request_version": intent.request_version,
                    "product_text": intent.product_text,
                    "language": terms.language,
                    "country_text": country.original_text,
                    "country_code_hint": country.country_code_hint,
                    "country_role_hint": country.role_hint,
                    "source_category": category,
                    "query_text": query_text,
                    "country_state": country.evidence_state,
                    "terms_state": terms.evidence_state,
                    "country_producer": country.producer,
                    "terms_producer": terms.producer,
                    "country_confidence": country.confidence,
                    "terms_confidence": terms.confidence,
                    "country_source_refs": country.source_refs,
                    "terms_source_refs": terms.source_refs,
                }
                canonical = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                query_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
                queries.append(ExploratoryCountryDeskQuery(
                    query_id=query_id,
                    language=terms.language,
                    country_text=country.original_text,
                    country_code_hint=country.country_code_hint,
                    country_role_hint=country.role_hint,
                    source_category=category,
                    product_terms=(intent.product_text, *terms.product_terms),
                    specification_terms=intent.specification_terms,
                    supplier_terms=terms.supplier_terms,
                    source_terms=tuple(supplied_source_terms),
                    query_text=query_text,
                    country_evidence_state=country.evidence_state,
                    terms_evidence_state=terms.evidence_state,
                    country_producer=country.producer,
                    terms_producer=terms.producer,
                    country_confidence=country.confidence,
                    terms_confidence=terms.confidence,
                    country_source_refs=country.source_refs,
                    terms_source_refs=terms.source_refs,
                    exploratory_disposition=disposition,
                    reason_codes=tuple(reason_codes),
                ))
                if len(queries) > intent.max_queries:
                    raise ValueError("exploratory country-desk plan exceeds max_queries")
    payload = [
        {
            "query_id": item.query_id,
            "language": item.language,
            "country_text": item.country_text,
            "country_code_hint": item.country_code_hint,
            "country_role_hint": item.country_role_hint,
            "source_category": item.source_category,
            "query_text": item.query_text,
            "disposition": item.exploratory_disposition,
            "reason_codes": item.reason_codes,
            "country_evidence_state": item.country_evidence_state,
            "terms_evidence_state": item.terms_evidence_state,
            "country_producer": item.country_producer,
            "terms_producer": item.terms_producer,
            "country_confidence": item.country_confidence,
            "terms_confidence": item.terms_confidence,
            "country_source_refs": item.country_source_refs,
            "terms_source_refs": item.terms_source_refs,
        }
        for item in queries
    ]
    encoded = json.dumps({
        "version": EXPLORATORY_PLAN_VERSION,
        "request_id": intent.request_id,
        "request_version": intent.request_version,
        "queries": payload,
        "uncovered_reasons": tuple(uncovered),
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    return ExploratoryCountryDeskPlan(
        plan_version=EXPLORATORY_PLAN_VERSION,
        request_id=intent.request_id,
        request_version=intent.request_version,
        queries=tuple(queries),
        uncovered_reasons=tuple(uncovered),
        content_digest=f"{EXPLORATORY_PLAN_VERSION}:sha256:{digest}",
    )

def exploratory_intent_from_trade_request(
    request: TradeRequest,
    *,
    localized_terms: tuple[ExploratoryLocalizedTerms, ...] = (),
    source_categories: tuple[str, ...] = DEFAULT_SOURCE_CATEGORIES,
    max_queries: int = 40,
) -> ExploratoryCountryDeskIntent:
    """Preserve the exact TradeRequest wording as exploratory inputs.

    Typed country fields retain their declared trade roles. Generic
    target_countries are kept as role-ambiguous hints and are never silently
    mapped to origin or destination. No country code, translation or product
    taxonomy is inferred here.
    """
    if not isinstance(request, TradeRequest):
        raise TypeError("a canonical TradeRequest is required")
    country_hints = []
    seen = set()

    def add(value: str | None, role: str | None) -> None:
        if value is None:
            return
        key = (value, role)
        if key in seen:
            return
        seen.add(key)
        country_hints.append(ExploratoryCountryHint(
            original_text=value,
            role_hint=role,
            evidence_state="USER_PROVIDED",
            producer="TradeRequest",
        ))

    for value in request.origin_countries:
        add(value, "origin")
    for value in request.supplier_countries:
        add(value, "supplier_market")
    add(request.buyer_country, "buyer_market")
    add(request.destination_country, "destination")
    for value in request.transit_countries:
        add(value, "transit")
    for value in request.target_countries:
        add(value, None)

    product = request.product
    specification_terms = []
    if product.grade_or_intended_use:
        specification_terms.append(f"grade or intended use: {product.grade_or_intended_use}")
    for field, label in (
        ("epa_dha_min_pct", "EPA/DHA minimum"),
        ("ffa_max_pct", "FFA maximum"),
        ("volatile_moisture_max_pct", "volatile moisture maximum"),
        ("insoluble_impurities_max_pct", "insoluble impurities maximum"),
    ):
        value = getattr(product, field)
        if value is not None:
            specification_terms.append(f"{label}: {value}%")
    specification_terms.extend(product.other_requirements)

    return ExploratoryCountryDeskIntent(
        request_id=request.request_id,
        request_version=request.version,
        product_text=product.product_name,
        country_hints=tuple(country_hints),
        source_categories=source_categories,
        localized_terms=localized_terms,
        specification_terms=tuple(specification_terms),
        max_queries=max_queries,
    )

