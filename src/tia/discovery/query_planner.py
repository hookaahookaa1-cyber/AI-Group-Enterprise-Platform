"""Deterministic, provider-neutral country-desk query planning for TIA.

This module plans research only. It performs no network access, does not grant
source access, and does not assert that a result is a verified supplier.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re


PLAN_VERSION = "tia-country-desk-query-plan-v1"
DEFAULT_SOURCE_CATEGORIES = (
    "official_export_portal",
    "business_registry",
    "agriculture_authority",
    "chamber_or_association",
    "producer_packer_exporter",
)
_ALLOWED_COUNTRY_ROLES = {
    "origin", "production", "processing", "export_market", "supplier_market",
    "buyer_market", "destination", "transit", "logistics_hub",
}
_CODE = re.compile(r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
_COUNTRY_CODE = re.compile(r"^[A-Z]{2}$")


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{field} must be non-empty trimmed text")
    if any(ord(ch) < 32 for ch in value):
        raise ValueError(f"{field} must not contain control characters")
    return value


@dataclass(frozen=True, slots=True)
class CountryRole:
    country_code: str
    country_name: str
    role: str
    localized_names: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.country_code, str) or not re.fullmatch(r"[A-Z]{2}", self.country_code):
            raise ValueError("country_code must be a two-letter uppercase code")
        _required_text(self.country_name, "country_name")
        if self.role not in _ALLOWED_COUNTRY_ROLES:
            raise ValueError("unsupported country role")
        languages = [language for language, _ in self.localized_names]
        if len(languages) != len(set(languages)):
            raise ValueError("localized country-name languages must be unique")
        for language, name in self.localized_names:
            if not isinstance(language, str) or not _CODE.fullmatch(language):
                raise ValueError("localized country-name language must be a normalized language tag")
            _required_text(name, "localized country name")

    def name_for(self, language: str) -> str:
        return dict(self.localized_names).get(language, self.country_name)


@dataclass(frozen=True, slots=True)
class CountryLanguageSelection:
    country_code: str
    language: str

    def __post_init__(self) -> None:
        if not isinstance(self.country_code, str) or not _COUNTRY_CODE.fullmatch(self.country_code):
            raise ValueError("country language selection requires an uppercase ISO alpha-2 code")
        if not isinstance(self.language, str) or not _CODE.fullmatch(self.language):
            raise ValueError("country language selection requires a normalized language tag")


@dataclass(frozen=True, slots=True)
class LocalizedQueryTerms:
    language: str
    product_terms: tuple[str, ...]
    supplier_terms: tuple[str, ...]
    source_category_terms: tuple[tuple[str, tuple[str, ...]], ...]
    country_code: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.language, str) or not _CODE.fullmatch(self.language):
            raise ValueError("language must be a normalized BCP-47-like language tag")
        if self.country_code is not None and (
            not isinstance(self.country_code, str) or not _COUNTRY_CODE.fullmatch(self.country_code)
        ):
            raise ValueError("country_code must be an uppercase ISO alpha-2 code when present")
        for field_name in ("product_terms", "supplier_terms"):
            values = getattr(self, field_name)
            if not values or len(values) > 8:
                raise ValueError(f"{field_name} must contain 1 to 8 terms")
            for value in values:
                _required_text(value, f"{field_name} entry")
        keys = [key for key, _ in self.source_category_terms]
        if len(keys) != len(set(keys)):
            raise ValueError("source category terms must not contain duplicate category keys")
        for key, terms in self.source_category_terms:
            _required_text(key, "source category")
            if not terms or len(terms) > 6:
                raise ValueError("each source category must contain 1 to 6 localized terms")
            for term in terms:
                _required_text(term, "source category term")


@dataclass(frozen=True, slots=True)
class CountryDeskResearchIntent:
    request_id: str
    request_version: int
    product_name: str
    country_roles: tuple[CountryRole, ...]
    localized_terms: tuple[LocalizedQueryTerms, ...]
    specification_terms: tuple[str, ...] = ()
    source_categories: tuple[str, ...] = DEFAULT_SOURCE_CATEGORIES
    max_queries: int = 40
    country_language_selections: tuple[CountryLanguageSelection, ...] = ()

    def __post_init__(self) -> None:
        _required_text(self.request_id, "request_id")
        _required_text(self.product_name, "product_name")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")
        if not self.country_roles or any(not isinstance(x, CountryRole) for x in self.country_roles):
            raise ValueError("at least one typed country role is required")
        if not self.localized_terms or any(not isinstance(x, LocalizedQueryTerms) for x in self.localized_terms):
            raise ValueError("at least one explicit localized term set is required")
        language_keys = [(x.country_code, x.language) for x in self.localized_terms]
        if len(language_keys) != len(set(language_keys)):
            raise ValueError("localized country/language entries must be unique")
        role_keys = [(x.country_code, x.role) for x in self.country_roles]
        if len(role_keys) != len(set(role_keys)):
            raise ValueError("country role entries must be unique")
        if not isinstance(self.country_language_selections, tuple):
            raise ValueError("country_language_selections must be an immutable tuple")
        if any(not isinstance(item, CountryLanguageSelection) for item in self.country_language_selections):
            raise ValueError("country_language_selections must contain typed entries")
        selection_keys = [(item.country_code, item.language) for item in self.country_language_selections]
        if len(selection_keys) != len(set(selection_keys)):
            raise ValueError("country language selections must be unique")
        if self.country_language_selections:
            country_codes = {item.country_code for item in self.country_roles}
            language_codes = {item.language for item in self.localized_terms}
            if any(item.country_code not in country_codes or item.language not in language_codes for item in self.country_language_selections):
                raise ValueError("country language selections must reference selected countries and available term languages")
            for item in self.country_language_selections:
                if not any(
                    terms.language == item.language
                    and terms.country_code in {None, item.country_code}
                    for terms in self.localized_terms
                ):
                    raise ValueError("every country language selection requires matching localized query terms")
        if not self.source_categories or len(self.source_categories) > 12:
            raise ValueError("source_categories must contain 1 to 12 categories")
        for category in self.source_categories:
            _required_text(category, "source category")
        if len(set(self.source_categories)) != len(self.source_categories):
            raise ValueError("source_categories must be unique")
        for term in self.specification_terms:
            _required_text(term, "specification term")
        if isinstance(self.max_queries, bool) or not isinstance(self.max_queries, int) or not 1 <= self.max_queries <= 100:
            raise ValueError("max_queries must be between 1 and 100")


@dataclass(frozen=True, slots=True)
class CountryDeskQuery:
    query_id: str
    language: str
    country_code: str
    country_name: str
    country_role: str
    source_category: str
    product_terms: tuple[str, ...]
    specification_terms: tuple[str, ...]
    supplier_terms: tuple[str, ...]
    source_terms: tuple[str, ...]
    query_text: str


@dataclass(frozen=True, slots=True)
class CountryDeskQueryPlan:
    plan_version: str
    request_id: str
    request_version: int
    queries: tuple[CountryDeskQuery, ...]
    content_digest: str


def build_country_desk_query_plan(
    intent: CountryDeskResearchIntent,
) -> CountryDeskQueryPlan:
    """Build stable language/country/source queries from explicitly supplied terms.

    No translations, country aliases, provider syntax, URLs, source grants or
    supplier qualifications are inferred here. Each provider adapter can map
    the normalized fields into its own request syntax.
    """
    if not isinstance(intent, CountryDeskResearchIntent):
        raise TypeError("intent must be a CountryDeskResearchIntent")
    queries: list[CountryDeskQuery] = []
    for country in intent.country_roles:
        if intent.country_language_selections:
            allowed_languages = {
                item.language for item in intent.country_language_selections
                if item.country_code == country.country_code
            }
        else:
            allowed_languages = {
                item.language for item in intent.localized_terms
                if item.country_code in {None, country.country_code}
            }
        terms_by_language: dict[str, LocalizedQueryTerms] = {}
        for item in intent.localized_terms:
            if item.language not in allowed_languages or item.country_code not in {None, country.country_code}:
                continue
            existing = terms_by_language.get(item.language)
            if existing is None or item.country_code == country.country_code:
                terms_by_language[item.language] = item
        for language_terms in (terms_by_language[key] for key in sorted(terms_by_language)):
            source_terms_by_category = dict(language_terms.source_category_terms)
            for category in intent.source_categories:
                source_terms = source_terms_by_category.get(category)
                if not source_terms:
                    continue
                terms = (
                    intent.product_name,
                    *language_terms.product_terms,
                    *intent.specification_terms,
                    *language_terms.supplier_terms,
                    country.name_for(language_terms.language),
                    *source_terms,
                )
                query_text = " ".join(dict.fromkeys(term for term in terms if term))
                identity = {
                    "version": PLAN_VERSION,
                    "request_id": intent.request_id,
                    "request_version": intent.request_version,
                    "language": language_terms.language,
                    "country_code": country.country_code,
                    "country_role": country.role,
                    "country_name": country.name_for(language_terms.language),
                    "source_category": category,
                    "query_text": query_text,
                }
                canonical = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                query_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
                queries.append(CountryDeskQuery(
                    query_id=query_id,
                    language=language_terms.language,
                    country_code=country.country_code,
                    country_name=country.name_for(language_terms.language),
                    country_role=country.role,
                    source_category=category,
                    product_terms=(intent.product_name, *language_terms.product_terms),
                    specification_terms=intent.specification_terms,
                    supplier_terms=language_terms.supplier_terms,
                    source_terms=source_terms,
                    query_text=query_text,
                ))
                if len(queries) > intent.max_queries:
                    raise ValueError("country-desk query plan exceeds max_queries")
    if not queries:
        raise ValueError("no queries could be planned: localized source-category terms are missing")
    payload = [
        {
            "query_id": q.query_id, "language": q.language,
            "country_code": q.country_code, "country_role": q.country_role,
            "source_category": q.source_category, "query_text": q.query_text,
        }
        for q in queries
    ]
    canonical_plan = json.dumps({
        "plan_version": PLAN_VERSION,
        "request_id": intent.request_id,
        "request_version": intent.request_version,
        "queries": payload,
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical_plan.encode("utf-8")).hexdigest()
    return CountryDeskQueryPlan(
        plan_version=PLAN_VERSION,
        request_id=intent.request_id,
        request_version=intent.request_version,
        queries=tuple(queries),
        content_digest=f"{PLAN_VERSION}:sha256:{digest}",
    )
