"""Evidence-led adaptive country research mapping for TIA.

This module selects a bounded research frontier from explicitly supplied
country-market signals. It does not discover facts, infer legal origin, fetch
sources, or assert supplier qualification.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from tia.discovery.query_planner import CountryRole


COUNTRY_MAP_VERSION = "tia-adaptive-country-map-v1"
COUNTRY_RESEARCH_ROLES = frozenset({
    "origin", "production", "processing", "export_market", "supplier_market",
    "buyer_market", "destination", "transit", "logistics_hub",
})
EVIDENCE_STATES = frozenset({
    "USER_PROVIDED", "SOURCE_VERIFIED", "SUPPLIER_CONFIRMED",
    "AI_INFERRED", "UNKNOWN",
})
_SELECTION_PRIORITY = {
    "SUPPLIER_CONFIRMED": 0,
    "SOURCE_VERIFIED": 1,
    "USER_PROVIDED": 0,
    "AI_INFERRED": 2,
    "UNKNOWN": 3,
}


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{field} must be non-empty trimmed text")
    if any(ord(char) < 32 for char in value):
        raise ValueError(f"{field} must not contain control characters")
    return value


@dataclass(frozen=True, slots=True)
class CountryMarketSignal:
    """One product-specific country/role signal with its provenance."""

    product_key: str
    country_code: str
    country_name: str
    role: str
    evidence_state: str
    rationale: str
    evidence_ref: str | None = None
    source_id: str | None = None
    source_version: int | None = None
    observed_at: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        _text(self.product_key, "product_key")
        if not isinstance(self.country_code, str) or len(self.country_code) != 2 or not self.country_code.isalpha() or self.country_code.upper() != self.country_code:
            raise ValueError("country_code must be a two-letter uppercase code")
        _text(self.country_name, "country_name")
        if self.role not in COUNTRY_RESEARCH_ROLES:
            raise ValueError("unsupported country research role")
        if self.evidence_state not in EVIDENCE_STATES:
            raise ValueError("unsupported country evidence state")
        _text(self.rationale, "rationale")
        for field in ("evidence_ref", "source_id", "observed_at", "expires_at"):
            value = getattr(self, field)
            if value is not None:
                _text(value, field)
        if self.source_version is not None and (
            isinstance(self.source_version, bool)
            or not isinstance(self.source_version, int)
            or self.source_version < 1
        ):
            raise ValueError("source_version must be a positive integer")
        if self.evidence_state in {"SOURCE_VERIFIED", "SUPPLIER_CONFIRMED"}:
            if not self.evidence_ref or not self.source_id or self.source_version is None or not self.observed_at:
                raise ValueError("verified country signals require exact evidence/source/version and observation time")
        if self.evidence_state == "USER_PROVIDED" and not self.rationale:
            raise ValueError("user-provided country signal requires its constraint rationale")


@dataclass(frozen=True, slots=True)
class ExplicitCountryConstraint:
    country_code: str
    country_name: str
    role: str
    rationale: str

    def __post_init__(self) -> None:
        if not isinstance(self.country_code, str) or len(self.country_code) != 2 or not self.country_code.isalpha() or self.country_code.upper() != self.country_code:
            raise ValueError("country_code must be a two-letter uppercase code")
        _text(self.country_name, "country_name")
        if self.role not in COUNTRY_RESEARCH_ROLES:
            raise ValueError("unsupported country research role")
        _text(self.rationale, "rationale")


@dataclass(frozen=True, slots=True)
class AdaptiveCountryMapIntent:
    request_id: str
    request_version: int
    product_key: str
    signals: tuple[CountryMarketSignal, ...]
    explicit_constraints: tuple[ExplicitCountryConstraint, ...] = ()
    max_candidates_per_role: int = 8
    max_total_selected: int = 30

    def __post_init__(self) -> None:
        _text(self.request_id, "request_id")
        _text(self.product_key, "product_key")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")
        if not isinstance(self.signals, tuple) or len(self.signals) > 500:
            raise ValueError("signals must be a tuple bounded to 500 entries")
        if any(not isinstance(item, CountryMarketSignal) for item in self.signals):
            raise ValueError("signals must contain CountryMarketSignal entries")
        if not isinstance(self.explicit_constraints, tuple) or len(self.explicit_constraints) > 100:
            raise ValueError("explicit_constraints must be a tuple bounded to 100 entries")
        if any(not isinstance(item, ExplicitCountryConstraint) for item in self.explicit_constraints):
            raise ValueError("explicit_constraints must contain typed entries")
        for name, value, upper in (
            ("max_candidates_per_role", self.max_candidates_per_role, 50),
            ("max_total_selected", self.max_total_selected, 100),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= upper:
                raise ValueError(f"{name} must be between 1 and {upper}")


@dataclass(frozen=True, slots=True)
class CountryResearchCandidate:
    country_code: str
    country_name: str
    role: str
    evidence_states: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    source_bindings: tuple[tuple[str, int], ...]
    observed_times: tuple[str, ...]
    expiry_times: tuple[str, ...]
    explicit_constraint: bool
    disposition: str
    disposition_reason: str


@dataclass(frozen=True, slots=True)
class AdaptiveCountryResearchMap:
    map_version: str
    request_id: str
    request_version: int
    product_key: str
    candidates: tuple[CountryResearchCandidate, ...]
    selected_count: int
    exploratory_count: int
    deferred_count: int
    content_digest: str


def build_adaptive_country_research_map(
    intent: AdaptiveCountryMapIntent,
) -> AdaptiveCountryResearchMap:
    """Build a deterministic, explainable, bounded country-role frontier.

    Explicit constraints and SOURCE_VERIFIED/SUPPLIER_CONFIRMED signals may
    enter the selected frontier. AI_INFERRED signals remain exploratory;
    UNKNOWN signals remain deferred. This function trusts the supplied
    evidence-state decision and does not verify source policy itself.
    """
    if not isinstance(intent, AdaptiveCountryMapIntent):
        raise TypeError("intent must be an AdaptiveCountryMapIntent")

    grouped: dict[tuple[str, str], dict] = {}

    def ensure(code: str, name: str, role: str) -> dict:
        key = (code, role)
        item = grouped.get(key)
        if item is None:
            item = {
                "country_name": name, "states": set(), "refs": set(),
                "bindings": set(), "observed": set(), "expiry": set(),
                "explicit": False, "rationales": [],
            }
            grouped[key] = item
        elif item["country_name"] != name:
            raise ValueError("conflicting country names for the same country code and role")
        return item

    for constraint in intent.explicit_constraints:
        item = ensure(constraint.country_code, constraint.country_name, constraint.role)
        item["states"].add("USER_PROVIDED")
        item["explicit"] = True
        item["rationales"].append(constraint.rationale)

    for signal in intent.signals:
        if signal.product_key != intent.product_key:
            continue
        item = ensure(signal.country_code, signal.country_name, signal.role)
        item["states"].add(signal.evidence_state)
        item["rationales"].append(signal.rationale)
        if signal.evidence_ref:
            item["refs"].add(signal.evidence_ref)
        if signal.source_id and signal.source_version is not None:
            item["bindings"].add((signal.source_id, signal.source_version))
        if signal.observed_at:
            item["observed"].add(signal.observed_at)
        if signal.expires_at:
            item["expiry"].add(signal.expires_at)

    explicit_keys = {key for key, item in grouped.items() if item["explicit"]}
    if len(explicit_keys) > intent.max_total_selected:
        raise ValueError("explicit country constraints exceed max_total_selected")

    ranked: list[tuple[tuple[str, str], int]] = []
    for key, item in grouped.items():
        states = item["states"]
        priority = min((_SELECTION_PRIORITY[state] for state in states), default=3)
        ranked.append((key, priority))
    ranked.sort(key=lambda pair: (pair[1], pair[0][1], pair[0][0]))

    selected_keys = set(explicit_keys)
    per_role_counts: dict[str, int] = {}
    for key in explicit_keys:
        per_role_counts[key[1]] = per_role_counts.get(key[1], 0) + 1
    if any(count > intent.max_candidates_per_role for count in per_role_counts.values()):
        raise ValueError("explicit country constraints exceed max_candidates_per_role")

    for key, priority in ranked:
        if key in selected_keys or priority > 1:
            continue
        role = key[1]
        if per_role_counts.get(role, 0) >= intent.max_candidates_per_role:
            continue
        if len(selected_keys) >= intent.max_total_selected:
            continue
        selected_keys.add(key)
        per_role_counts[role] = per_role_counts.get(role, 0) + 1

    candidates: list[CountryResearchCandidate] = []
    for key, _ in ranked:
        item = grouped[key]
        states = tuple(sorted(item["states"], key=lambda state: (_SELECTION_PRIORITY[state], state)))
        if key in selected_keys:
            disposition = "selected"
            if item["explicit"]:
                reason = "explicit user constraint"
            elif "USER_PROVIDED" in states:
                reason = "user-provided country/role input"
            else:
                reason = "current source-verified or supplier-confirmed product/role evidence"
        elif any(state in {"SOURCE_VERIFIED", "SUPPLIER_CONFIRMED"} for state in states):
            disposition = "deferred"
            reason = "eligible evidence-backed candidate deferred by the declared research budget"
        elif "AI_INFERRED" in states:
            disposition = "exploratory"
            reason = "AI-inferred lead only; requires independent evidence before selection"
        else:
            disposition = "deferred"
            reason = "unknown or unsupported country-role evidence"
        candidates.append(CountryResearchCandidate(
            country_code=key[0], country_name=item["country_name"], role=key[1],
            evidence_states=states,
            evidence_refs=tuple(sorted(item["refs"])),
            source_bindings=tuple(sorted(item["bindings"])),
            observed_times=tuple(sorted(item["observed"])),
            expiry_times=tuple(sorted(item["expiry"])),
            explicit_constraint=item["explicit"],
            disposition=disposition,
            disposition_reason=reason,
        ))

    canonical = {
        "map_version": COUNTRY_MAP_VERSION,
        "request_id": intent.request_id,
        "request_version": intent.request_version,
        "product_key": intent.product_key,
        "candidates": [
            {
                "country_code": item.country_code, "country_name": item.country_name,
                "role": item.role, "evidence_states": item.evidence_states,
                "evidence_refs": item.evidence_refs, "source_bindings": item.source_bindings,
                "observed_times": item.observed_times, "expiry_times": item.expiry_times,
                "explicit_constraint": item.explicit_constraint,
                "disposition": item.disposition, "disposition_reason": item.disposition_reason,
            }
            for item in candidates
        ],
    }
    encoded = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    selected_count = sum(item.disposition == "selected" for item in candidates)
    exploratory_count = sum(item.disposition == "exploratory" for item in candidates)
    deferred_count = sum(item.disposition == "deferred" for item in candidates)
    return AdaptiveCountryResearchMap(
        map_version=COUNTRY_MAP_VERSION,
        request_id=intent.request_id,
        request_version=intent.request_version,
        product_key=intent.product_key,
        candidates=tuple(candidates),
        selected_count=selected_count,
        exploratory_count=exploratory_count,
        deferred_count=deferred_count,
        content_digest=f"{COUNTRY_MAP_VERSION}:sha256:{digest}",
    )


@dataclass(frozen=True, slots=True)
class CountryLocalizedName:
    country_code: str
    language: str
    name: str

    def __post_init__(self) -> None:
        if not isinstance(self.country_code, str) or len(self.country_code) != 2 or not self.country_code.isalpha() or self.country_code.upper() != self.country_code:
            raise ValueError("country_code must be a two-letter uppercase code")
        _text(self.language, "language")
        _text(self.name, "localized country name")


def build_country_desk_roles(
    country_map: AdaptiveCountryResearchMap,
    *,
    localized_names: tuple[CountryLocalizedName, ...] = (),
) -> tuple[CountryRole, ...]:
    """Project selected map entries into the query planner's country-role input.

    Only selected entries are planned. Localized names are explicit supplied
    data; missing translations fall back to the canonical country name rather
    than being generated or guessed here.
    """
    if not isinstance(country_map, AdaptiveCountryResearchMap):
        raise TypeError("country_map must be an AdaptiveCountryResearchMap")
    if not isinstance(localized_names, tuple) or any(not isinstance(item, CountryLocalizedName) for item in localized_names):
        raise ValueError("localized_names must be a tuple of CountryLocalizedName entries")
    localized: dict[str, dict[str, str]] = {}
    for item in localized_names:
        by_language = localized.setdefault(item.country_code, {})
        if item.language in by_language:
            raise ValueError("localized country names must be unique per country and language")
        by_language[item.language] = item.name

    roles: list[CountryRole] = []
    for candidate in country_map.candidates:
        if candidate.disposition != "selected":
            continue
        names = tuple(sorted(localized.get(candidate.country_code, {}).items()))
        roles.append(CountryRole(
            country_code=candidate.country_code,
            country_name=candidate.country_name,
            role=candidate.role,
            localized_names=names,
        ))
    return tuple(roles)
