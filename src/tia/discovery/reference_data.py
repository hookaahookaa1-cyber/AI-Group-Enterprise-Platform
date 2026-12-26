"""Versioned local reference snapshots for the TIA Research Desk.

The approved status and approval reference are deployment-supplied attestations;
this module does not cryptographically verify the authority behind them.
The provider performs exact alias resolution only. It does not invent country
codes, translate product names, infer ambiguous target-country roles, or access
the network. A deployment must inject a current approved snapshot.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re
import unicodedata

from tia.discovery.country_map import CountryLocalizedName, ExplicitCountryConstraint
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.discovery.research_desk import TIAResearchDeskInputIssue
from tia.discovery.research_desk_inputs import (
    TIAResearchDeskReferenceData, TIAResearchDeskReferenceDataProvider,
)
from tia.requests.models import TradeRequest


_LANGUAGE_TAG = re.compile(r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
_COUNTRY_CODE = re.compile(r"^[A-Z]{2}$")


class TIAResearchReferenceResolutionError(ValueError):
    """The exact product identity or approved reference snapshot is unavailable."""


def _text(value: object, field: str, *, maximum: int = 256) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field} must be non-empty trimmed text")
    if len(value.encode("utf-8")) > maximum or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError(f"{field} exceeds its bound or contains control characters")
    return value


def _normalized_alias(value: str) -> str:
    """Normalize presentation only; matching remains exact after normalization."""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _utc(value: str, field: str) -> datetime:
    _text(value, field, maximum=64)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp")
    return parsed


@dataclass(frozen=True, slots=True)
class TIAReferenceCountry:
    country_code: str
    canonical_name: str
    official_languages: tuple[str, ...]
    localized_names: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.country_code, str) or not _COUNTRY_CODE.fullmatch(self.country_code):
            raise ValueError("country_code must be an uppercase ISO alpha-2 code")
        _text(self.canonical_name, "canonical_name")
        if not isinstance(self.official_languages, tuple) or not self.official_languages:
            raise ValueError("official_languages must be a non-empty immutable tuple")
        if len(set(self.official_languages)) != len(self.official_languages):
            raise ValueError("official_languages must be unique")
        for language in self.official_languages:
            if not isinstance(language, str) or not _LANGUAGE_TAG.fullmatch(language):
                raise ValueError("official_languages must contain normalized language tags")
        if not isinstance(self.localized_names, tuple):
            raise ValueError("localized_names must be an immutable tuple")
        languages = []
        for entry in self.localized_names:
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise ValueError("localized_names entries must be (language, name) tuples")
            language, name = entry
            if not isinstance(language, str) or not _LANGUAGE_TAG.fullmatch(language):
                raise ValueError("localized country name language is invalid")
            _text(name, "localized country name")
            if language not in self.official_languages:
                raise ValueError("localized country name language must be listed as official")
            languages.append(language)
        if len(languages) != len(set(languages)):
            raise ValueError("localized country-name languages must be unique")


@dataclass(frozen=True, slots=True)
class TIAProductResearchReference:
    product_key: str
    exact_names: tuple[str, ...]
    commodity_categories: tuple[str, ...]
    localized_terms: tuple[LocalizedQueryTerms, ...]

    def __post_init__(self) -> None:
        _text(self.product_key, "product_key")
        if not isinstance(self.exact_names, tuple) or not self.exact_names:
            raise ValueError("exact_names must be a non-empty immutable tuple")
        normalized = [_normalized_alias(_text(item, "product exact name")) for item in self.exact_names]
        if len(normalized) != len(set(normalized)):
            raise ValueError("product exact names must be unique after normalization")
        if not isinstance(self.commodity_categories, tuple) or not self.commodity_categories:
            raise ValueError("commodity_categories must be a non-empty immutable tuple")
        for category in self.commodity_categories:
            _text(category, "commodity category")
        if len(set(self.commodity_categories)) != len(self.commodity_categories):
            raise ValueError("commodity_categories must be unique")
        if not isinstance(self.localized_terms, tuple) or not self.localized_terms:
            raise ValueError("localized_terms must be a non-empty immutable tuple")
        if any(not isinstance(item, LocalizedQueryTerms) for item in self.localized_terms):
            raise ValueError("localized_terms must contain LocalizedQueryTerms")
        languages = [item.language for item in self.localized_terms]
        if len(languages) != len(set(languages)):
            raise ValueError("localized term languages must be unique")


@dataclass(frozen=True, slots=True)
class TIAResearchReferenceSnapshot:
    snapshot_id: str
    version: int
    status: str
    countries: tuple[TIAReferenceCountry, ...]
    products: tuple[TIAProductResearchReference, ...]
    source_refs: tuple[str, ...]
    approved_by: str
    approval_ref: str
    approved_at: str
    review_due_at: str

    def __post_init__(self) -> None:
        for name in ("snapshot_id", "status", "approved_by", "approval_ref"):
            _text(getattr(self, name), name)
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("snapshot version must be a positive integer")
        if self.status != "approved":
            raise ValueError("only an approved reference snapshot can be consumed")
        if not isinstance(self.countries, tuple) or not self.countries:
            raise ValueError("countries must be a non-empty immutable tuple")
        if any(not isinstance(item, TIAReferenceCountry) for item in self.countries):
            raise ValueError("countries must contain TIAReferenceCountry entries")
        if len({item.country_code for item in self.countries}) != len(self.countries):
            raise ValueError("country codes must be unique")
        if not isinstance(self.products, tuple) or not self.products:
            raise ValueError("products must be a non-empty immutable tuple")
        if any(not isinstance(item, TIAProductResearchReference) for item in self.products):
            raise ValueError("products must contain TIAProductResearchReference entries")
        if len({item.product_key for item in self.products}) != len(self.products):
            raise ValueError("product keys must be unique")
        if not isinstance(self.source_refs, tuple) or not self.source_refs:
            raise ValueError("source_refs must be a non-empty immutable tuple")
        for ref in self.source_refs:
            _text(ref, "reference source ref", maximum=512)
        if len(set(self.source_refs)) != len(self.source_refs):
            raise ValueError("reference source refs must be unique")
        approved = _utc(self.approved_at, "approved_at")
        due = _utc(self.review_due_at, "review_due_at")
        if due <= approved:
            raise ValueError("review_due_at must follow approved_at")

        country_aliases: dict[str, str] = {}
        for country in self.countries:
            aliases = (country.country_code, country.canonical_name,
                       *(name for _, name in country.localized_names))
            for alias in aliases:
                key = _normalized_alias(alias)
                prior = country_aliases.get(key)
                if prior is not None and prior != country.country_code:
                    raise ValueError("country aliases must resolve unambiguously")
                country_aliases[key] = country.country_code

        product_aliases: dict[str, str] = {}
        for product in self.products:
            for alias in product.exact_names:
                key = _normalized_alias(alias)
                prior = product_aliases.get(key)
                if prior is not None and prior != product.product_key:
                    raise ValueError("product exact names must resolve unambiguously")
                product_aliases[key] = product.product_key


class SnapshotTIAResearchDeskReferenceDataProvider(TIAResearchDeskReferenceDataProvider):
    """Concrete exact-match provider over an injected, approved local snapshot."""

    def __init__(self, snapshot: TIAResearchReferenceSnapshot) -> None:
        if not isinstance(snapshot, TIAResearchReferenceSnapshot):
            raise TypeError("TIAResearchReferenceSnapshot is required")
        self._snapshot = snapshot
        self._products = {
            _normalized_alias(alias): product
            for product in snapshot.products for alias in product.exact_names
        }
        self._countries = {}
        for country in snapshot.countries:
            for alias in (
                country.country_code, country.canonical_name,
                *(name for _, name in country.localized_names),
            ):
                self._countries[_normalized_alias(alias)] = country

    def _country(self, value: str) -> TIAReferenceCountry | None:
        return self._countries.get(_normalized_alias(value))

    def load(self, request: TradeRequest, *, now: str) -> TIAResearchDeskReferenceData:
        if not isinstance(request, TradeRequest):
            raise TypeError("canonical TradeRequest is required")
        current = _utc(now, "now")
        if _utc(self._snapshot.review_due_at, "review_due_at") <= current:
            raise TIAResearchReferenceResolutionError("approved TIA reference snapshot has expired")

        product = self._products.get(_normalized_alias(request.product.product_name))
        if product is None:
            raise TIAResearchReferenceResolutionError(
                "product name has no exact alias in the approved TIA reference snapshot"
            )

        issues: list[TIAResearchDeskInputIssue] = []
        constraints: list[ExplicitCountryConstraint] = []

        def add_country(value: str, role: str, field_name: str) -> None:
            country = self._country(value)
            if country is None:
                issues.append(TIAResearchDeskInputIssue(
                    code="TIA_COUNTRY_REFERENCE_UNRESOLVED",
                    detail=(f"{field_name} value {value!r} could not be resolved by exact approved "
                            "country code/name matching; no country identity was inferred."),
                ))
                return
            constraints.append(ExplicitCountryConstraint(
                country_code=country.country_code,
                country_name=country.canonical_name,
                role=role,
                rationale=f"Explicit TradeRequest.{field_name} value; role is derived from the typed field.",
            ))

        for value in request.origin_countries:
            add_country(value, "origin", "origin_countries")
        for value in request.supplier_countries:
            add_country(value, "supplier_market", "supplier_countries")
        if request.buyer_country:
            add_country(request.buyer_country, "buyer_market", "buyer_country")
        if request.destination_country:
            add_country(request.destination_country, "destination", "destination_country")
        for value in request.transit_countries:
            add_country(value, "transit", "transit_countries")
        if request.target_countries:
            issues.append(TIAResearchDeskInputIssue(
                code="TIA_TARGET_COUNTRY_ROLE_AMBIGUOUS",
                detail=(
                    f"TradeRequest.target_countries values {request.target_countries!r} have no single "
                    "declared trade role; they remain visible as unresolved input and are not assigned roles."
                ),
            ))

        selected_languages = {item.language for item in product.localized_terms}
        missing_language_cells = {
            (constraint.country_code, language)
            for constraint in constraints
            for language in set(self._countries[_normalized_alias(constraint.country_code)].official_languages)
            - selected_languages
        }
        for country_code, language in sorted(missing_language_cells):
            issues.append(TIAResearchDeskInputIssue(
                code="TIA_COUNTRY_LANGUAGE_TERMS_MISSING",
                detail=(
                    f"No approved product/source-category term pack exists for language {language} "
                    f"required by country {country_code}; other available languages remain usable."
                ),
            ))

        source_categories = tuple(sorted({
            category
            for language_terms in product.localized_terms
            for category, _ in language_terms.source_category_terms
        }))
        if not source_categories:
            raise TIAResearchReferenceResolutionError(
                "approved product reference has no localized source-category terms"
            )

        country_names = tuple(
            CountryLocalizedName(country_code=country.country_code, language=language, name=name)
            for country in self._snapshot.countries
            for language, name in country.localized_names
        )
        return TIAResearchDeskReferenceData(
            product_key=product.product_key,
            explicit_constraints=tuple(constraints),
            exploratory_signals=(),
            localized_terms=product.localized_terms,
            commodity_categories=product.commodity_categories,
            source_categories=source_categories,
            localized_country_names=country_names,
            input_issues=tuple(issues),
            reference_snapshot_id=self._snapshot.snapshot_id,
            reference_snapshot_version=self._snapshot.version,
        )
