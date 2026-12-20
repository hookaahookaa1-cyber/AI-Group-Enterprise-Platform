"""Pure, non-persistent TIA Product/Service reference domain types.

These immutable records establish scoped identity and preserve source assertions.
They do not provide persistence, taxonomy authority, classification decisions,
unit conversion, product conformity, stock/capacity verification or authorization.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from group_foundation.models import Scope
from tia.capabilities.models import CounterpartyCapabilityAssertion


class ProductServiceKind(StrEnum):
    PRODUCT = "product"
    COMMODITY = "commodity"
    SERVICE = "service"


class ProductServiceLifecycleState(StrEnum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    REPLACED = "replaced"


class ProductServiceClassificationState(StrEnum):
    UNASSESSED = "unassessed"
    CORROBORATED = "corroborated"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CONFLICTING = "conflicting"
    STALE = "stale"
    UNKNOWN = "unknown"


class ProductServiceAliasMatchState(StrEnum):
    UNREVIEWED = "unreviewed"
    CONFIRMED = "confirmed"
    AMBIGUOUS = "ambiguous"
    REJECTED = "rejected"


class SpecificationValueState(StrEnum):
    SOURCE_STATED = "source_stated"
    UNKNOWN = "unknown"
    NOT_PROVIDED = "not_provided"
    NOT_APPLICABLE = "not_applicable"


def _required_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")


def _optional_text(value: str | None, name: str) -> None:
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise ValueError(f"{name} must be non-empty text when provided")


def _text_tuple(values: tuple[str, ...], name: str, *, required: bool = False) -> None:
    if not isinstance(values, tuple):
        raise ValueError(f"{name} must be a tuple")
    if required and not values:
        raise ValueError(f"{name} must not be empty")
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{name} must contain non-empty text values")
    if len(set(values)) != len(values):
        raise ValueError(f"{name} values must be unique")


def _validate_scope(scope: Scope) -> None:
    if (
        not isinstance(scope, Scope)
        or not isinstance(scope.group_id, str)
        or not scope.group_id.strip()
        or not isinstance(scope.business_id, str)
        or not scope.business_id.strip()
    ):
        raise ValueError("An exact Group and Business scope is required")


def _validate_offset_timestamp(value: str, name: str) -> None:
    _required_text(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include an explicit UTC offset")


@dataclass(frozen=True, slots=True)
class ProductServiceIdentity:
    """Stable internal identity; it is not an external code or equivalence claim."""

    product_service_id: str
    scope: Scope
    kind: ProductServiceKind
    canonical_name: str
    source_refs: tuple[str, ...]
    created_by: str
    created_at: str
    lifecycle_state: ProductServiceLifecycleState = ProductServiceLifecycleState.ACTIVE
    replacement_product_service_id: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        for name in ("product_service_id", "canonical_name", "created_by"):
            _required_text(getattr(self, name), name)
        _validate_scope(self.scope)
        _validate_offset_timestamp(self.created_at, "created_at")
        if not isinstance(self.kind, ProductServiceKind):
            raise ValueError("kind must be a ProductServiceKind")
        if not isinstance(self.lifecycle_state, ProductServiceLifecycleState):
            raise ValueError("lifecycle_state must be a ProductServiceLifecycleState")
        _text_tuple(self.source_refs, "source_refs", required=True)
        _optional_text(self.replacement_product_service_id, "replacement_product_service_id")
        if self.lifecycle_state == ProductServiceLifecycleState.REPLACED:
            if self.replacement_product_service_id is None:
                raise ValueError("a replaced identity requires an explicit replacement reference")
            if self.replacement_product_service_id == self.product_service_id:
                raise ValueError("an identity cannot replace itself")
        elif self.replacement_product_service_id is not None:
            raise ValueError("replacement reference is valid only for REPLACED identities")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")


@dataclass(frozen=True, slots=True)
class ProductServiceAlias:
    """Exact observed alternate wording; confirmation is separate from observation."""

    alias_id: str
    product_service_id: str
    scope: Scope
    observed_text: str
    source_ref: str
    evidence_refs: tuple[str, ...]
    observed_at: str
    match_state: ProductServiceAliasMatchState = ProductServiceAliasMatchState.UNREVIEWED
    language: str | None = None
    reviewed_by: str | None = None
    reviewed_at: str | None = None

    def __post_init__(self) -> None:
        for name in ("alias_id", "product_service_id", "observed_text", "source_ref"):
            _required_text(getattr(self, name), name)
        _validate_scope(self.scope)
        _text_tuple(self.evidence_refs, "evidence_refs", required=True)
        _validate_offset_timestamp(self.observed_at, "observed_at")
        if not isinstance(self.match_state, ProductServiceAliasMatchState):
            raise ValueError("match_state must be a ProductServiceAliasMatchState")
        _optional_text(self.language, "language")
        _optional_text(self.reviewed_by, "reviewed_by")
        if self.reviewed_at is not None:
            _validate_offset_timestamp(self.reviewed_at, "reviewed_at")
        if self.match_state != ProductServiceAliasMatchState.UNREVIEWED:
            if self.reviewed_by is None or self.reviewed_at is None:
                raise ValueError("a reviewed alias state requires reviewer identity and time")
        elif self.reviewed_by is not None or self.reviewed_at is not None:
            raise ValueError("unreviewed aliases must not carry review metadata")


@dataclass(frozen=True, slots=True)
class ProductServiceClassification:
    """Source-backed taxonomy assertion, separate from the identity itself."""

    assertion_id: str
    product_service_id: str
    scope: Scope
    state: ProductServiceClassificationState
    taxonomy_id: str | None = None
    taxonomy_version: str | None = None
    code: str | None = None
    label: str | None = None
    source_ref: str | None = None
    evidence_refs: tuple[str, ...] = ()
    jurisdiction: str | None = None
    assessed_by: str | None = None
    assessed_at: str | None = None

    def __post_init__(self) -> None:
        _required_text(self.assertion_id, "assertion_id")
        _required_text(self.product_service_id, "product_service_id")
        _validate_scope(self.scope)
        if not isinstance(self.state, ProductServiceClassificationState):
            raise ValueError("state must be a ProductServiceClassificationState")
        for name in (
            "taxonomy_id", "taxonomy_version", "code", "label", "source_ref",
            "jurisdiction", "assessed_by",
        ):
            _optional_text(getattr(self, name), name)
        _text_tuple(self.evidence_refs, "evidence_refs")
        if self.assessed_at is not None:
            _validate_offset_timestamp(self.assessed_at, "assessed_at")
        if self.state == ProductServiceClassificationState.UNKNOWN:
            if any(getattr(self, name) is not None for name in (
                "taxonomy_id", "taxonomy_version", "code", "label", "source_ref",
            )) or self.evidence_refs:
                raise ValueError("UNKNOWN classification must not carry an inferred code or source assertion")
        elif self.state == ProductServiceClassificationState.UNASSESSED:
            if self.code is not None or self.label is not None:
                raise ValueError("UNASSESSED classification must not assert a code or label")
        else:
            for name in ("taxonomy_id", "taxonomy_version", "code", "label", "source_ref"):
                _required_text(getattr(self, name), name)
            _text_tuple(self.evidence_refs, "evidence_refs", required=True)
        if self.state == ProductServiceClassificationState.ACCEPTED:
            if self.assessed_by is None or self.assessed_at is None:
                raise ValueError("ACCEPTED classification requires assessor identity and time")


@dataclass(frozen=True, slots=True)
class SpecificationAttribute:
    """One attribute with explicit value-state and source unit/method/basis."""

    key: str
    value_state: SpecificationValueState
    source_value: str | None = None
    unit: str | None = None
    method: str | None = None
    basis: str | None = None
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _required_text(self.key, "key")
        if not isinstance(self.value_state, SpecificationValueState):
            raise ValueError("value_state must be a SpecificationValueState")
        for name in ("source_value", "unit", "method", "basis"):
            _optional_text(getattr(self, name), name)
        _text_tuple(self.evidence_refs, "evidence_refs")
        if self.value_state == SpecificationValueState.SOURCE_STATED:
            _required_text(self.source_value, "source_value")
            _text_tuple(self.evidence_refs, "evidence_refs", required=True)
        elif any(getattr(self, name) is not None for name in ("source_value", "unit", "method", "basis")):
            raise ValueError("non-source-stated values must not carry inferred value or measurement details")
        elif self.evidence_refs:
            raise ValueError("non-source-stated values must not claim supporting value evidence")


@dataclass(frozen=True, slots=True)
class SpecificationRevision:
    """Immutable specification snapshot; never rewrites request or offer terms."""

    specification_id: str
    revision: int
    product_service_id: str
    scope: Scope
    recorded_at: str
    grade: str | None = None
    form: str | None = None
    intended_use: str | None = None
    attributes: tuple[SpecificationAttribute, ...] = ()
    source_refs: tuple[str, ...] = ()
    supersedes_revision: int | None = None

    def __post_init__(self) -> None:
        for name in ("specification_id", "product_service_id"):
            _required_text(getattr(self, name), name)
        _validate_scope(self.scope)
        for name in ("grade", "form", "intended_use"):
            _optional_text(getattr(self, name), name)
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("revision must be a positive integer")
        if self.supersedes_revision is not None:
            if (
                isinstance(self.supersedes_revision, bool)
                or not isinstance(self.supersedes_revision, int)
                or self.supersedes_revision < 1
                or self.supersedes_revision >= self.revision
            ):
                raise ValueError("supersedes_revision must be a positive earlier revision")
        if not isinstance(self.attributes, tuple) or any(
            not isinstance(item, SpecificationAttribute) for item in self.attributes
        ):
            raise ValueError("attributes must be a tuple of SpecificationAttribute values")
        if len({item.key for item in self.attributes}) != len(self.attributes):
            raise ValueError("specification attribute keys must be unique")
        _text_tuple(self.source_refs, "source_refs")
        _validate_offset_timestamp(self.recorded_at, "recorded_at")


class ProductServiceReferenceError(ValueError):
    """Raised when supplied product/service records do not share exact identity/scope."""


def validate_product_service_references(
    identity: ProductServiceIdentity,
    *,
    aliases: tuple[ProductServiceAlias, ...] = (),
    classifications: tuple[ProductServiceClassification, ...] = (),
    specifications: tuple[SpecificationRevision, ...] = (),
) -> None:
    """Validate supplied in-memory references; no repository lookup or authorization."""
    if not isinstance(identity, ProductServiceIdentity):
        raise TypeError("identity must be a ProductServiceIdentity")
    collections = (
        ("aliases", aliases, ProductServiceAlias, "alias_id"),
        ("classifications", classifications, ProductServiceClassification, "assertion_id"),
        ("specifications", specifications, SpecificationRevision, "specification_id"),
    )
    for name, values, expected_type, id_field in collections:
        if not isinstance(values, tuple) or any(not isinstance(item, expected_type) for item in values):
            raise ProductServiceReferenceError(f"{name} must contain {expected_type.__name__} values")
        if len({getattr(item, id_field) for item in values}) != len(values):
            raise ProductServiceReferenceError(f"{name} identifiers must be unique")
        for item in values:
            if item.product_service_id != identity.product_service_id:
                raise ProductServiceReferenceError(f"{name} identity reference does not match")
            if item.scope != identity.scope:
                raise ProductServiceReferenceError(f"{name} exact scope does not match")



class ProductServiceMatchBasis(StrEnum):
    CANONICAL_NAME = "canonical_name"
    CONFIRMED_ALIAS = "confirmed_alias"


@dataclass(frozen=True, slots=True)
class ProductServiceMatchCandidate:
    """An exact textual candidate, not an identity merge or equivalence decision."""

    product_service_id: str
    basis: ProductServiceMatchBasis
    matched_text: str

    def __post_init__(self) -> None:
        _required_text(self.product_service_id, "product_service_id")
        _required_text(self.matched_text, "matched_text")
        if not isinstance(self.basis, ProductServiceMatchBasis):
            raise ValueError("basis must be a ProductServiceMatchBasis")


def find_exact_product_service_candidates(
    query: str,
    *,
    scope: Scope,
    identities: tuple[ProductServiceIdentity, ...],
    aliases: tuple[ProductServiceAlias, ...] = (),
) -> tuple[ProductServiceMatchCandidate, ...]:
    """Return same-scope ACTIVE identities matching exact normalized text only.

    Matching is case-insensitive and collapses repeated whitespace. It does not
    remove punctuation, perform fuzzy/semantic matching, infer equivalence, or
    automatically accept an alias. Only explicitly CONFIRMED aliases participate.
    """
    _required_text(query, "query")
    _validate_scope(scope)
    if not isinstance(identities, tuple) or any(
        not isinstance(item, ProductServiceIdentity) for item in identities
    ):
        raise ProductServiceReferenceError("identities must be a tuple of ProductServiceIdentity values")
    if not isinstance(aliases, tuple) or any(
        not isinstance(item, ProductServiceAlias) for item in aliases
    ):
        raise ProductServiceReferenceError("aliases must be a tuple of ProductServiceAlias values")

    def normalize(value: str) -> str:
        return " ".join(value.split()).casefold()

    normalized_query = normalize(query)
    identity_by_id: dict[str, ProductServiceIdentity] = {}
    for item in identities:
        if item.scope != scope:
            raise ProductServiceReferenceError("candidate identity is outside the requested exact scope")
        if item.product_service_id in identity_by_id:
            raise ProductServiceReferenceError("product_service_id values must be unique within exact scope")
        identity_by_id[item.product_service_id] = item

    for item in aliases:
        if item.scope != scope:
            raise ProductServiceReferenceError("candidate alias is outside the requested exact scope")
        identity = identity_by_id.get(item.product_service_id)
        if identity is None:
            raise ProductServiceReferenceError("candidate alias references an identity outside the supplied set")

    candidates: dict[tuple[str, ProductServiceMatchBasis], ProductServiceMatchCandidate] = {}
    for item in identities:
        if (
            item.lifecycle_state == ProductServiceLifecycleState.ACTIVE
            and normalize(item.canonical_name) == normalized_query
        ):
            candidate = ProductServiceMatchCandidate(
                product_service_id=item.product_service_id,
                basis=ProductServiceMatchBasis.CANONICAL_NAME,
                matched_text=item.canonical_name,
            )
            candidates[(candidate.product_service_id, candidate.basis)] = candidate

    for item in aliases:
        identity = identity_by_id[item.product_service_id]
        if (
            identity.lifecycle_state == ProductServiceLifecycleState.ACTIVE
            and item.match_state == ProductServiceAliasMatchState.CONFIRMED
            and normalize(item.observed_text) == normalized_query
        ):
            candidate = ProductServiceMatchCandidate(
                product_service_id=identity.product_service_id,
                basis=ProductServiceMatchBasis.CONFIRMED_ALIAS,
                matched_text=item.observed_text,
            )
            candidates[(candidate.product_service_id, candidate.basis)] = candidate

    return tuple(
        candidates[key]
        for key in sorted(candidates, key=lambda value: (value[0], value[1].value))
    )



def find_capabilities_for_product_service(
    identity: ProductServiceIdentity,
    *,
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
) -> tuple[CounterpartyCapabilityAssertion, ...]:
    """Return capability assertions explicitly linked to one exact product identity.

    This is a scoped reference lookup, not supplier qualification. Assessment
    states and source evidence remain unchanged; no capability is promoted to
    verified, current, available, or commercially committed by this function.
    """
    if not isinstance(identity, ProductServiceIdentity):
        raise ProductServiceReferenceError("identity must be a ProductServiceIdentity")
    if not isinstance(capabilities, tuple) or any(
        not isinstance(item, CounterpartyCapabilityAssertion) for item in capabilities
    ):
        raise ProductServiceReferenceError(
            "capabilities must be a tuple of CounterpartyCapabilityAssertion values"
        )

    assertion_ids: set[str] = set()
    matched: list[CounterpartyCapabilityAssertion] = []
    for assertion in capabilities:
        if assertion.scope != identity.scope:
            raise ProductServiceReferenceError(
                "capability assertion is outside the product identity's exact scope"
            )
        if assertion.assertion_id in assertion_ids:
            raise ProductServiceReferenceError("capability assertion IDs must be unique")
        assertion_ids.add(assertion.assertion_id)
        if assertion.product_service_ref == identity.product_service_id:
            matched.append(assertion)

    return tuple(sorted(matched, key=lambda item: item.assertion_id))



@dataclass(frozen=True, slots=True)
class ProductServiceCapabilityCandidate:
    """One exact product-name match joined to an explicitly linked capability claim."""

    identity: ProductServiceIdentity
    product_match: ProductServiceMatchCandidate
    capability: CounterpartyCapabilityAssertion

    def __post_init__(self) -> None:
        if not isinstance(self.identity, ProductServiceIdentity):
            raise ProductServiceReferenceError("identity must be a ProductServiceIdentity")
        if not isinstance(self.product_match, ProductServiceMatchCandidate):
            raise ProductServiceReferenceError("product_match must be a ProductServiceMatchCandidate")
        if not isinstance(self.capability, CounterpartyCapabilityAssertion):
            raise ProductServiceReferenceError("capability must be a CounterpartyCapabilityAssertion")
        if self.product_match.product_service_id != self.identity.product_service_id:
            raise ProductServiceReferenceError("product match does not reference the supplied identity")
        if self.capability.product_service_ref != self.identity.product_service_id:
            raise ProductServiceReferenceError("capability is not explicitly linked to the supplied identity")
        if self.capability.scope != self.identity.scope:
            raise ProductServiceReferenceError("capability and product identity exact scopes do not match")


def discover_product_capability_candidates(
    query: str,
    *,
    scope: Scope,
    identities: tuple[ProductServiceIdentity, ...],
    aliases: tuple[ProductServiceAlias, ...] = (),
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
) -> tuple[ProductServiceCapabilityCandidate, ...]:
    """Join exact product-name discovery to explicit same-scope capability links.

    Results are discovery candidates only. The capability's original assessment
    state, evidence references, geography and wording remain intact. No fuzzy
    matching, supplier qualification, verification, availability or commitment
    is inferred.
    """
    matches = find_exact_product_service_candidates(
        query, scope=scope, identities=identities, aliases=aliases
    )
    identity_by_id = {item.product_service_id: item for item in identities}
    results: list[ProductServiceCapabilityCandidate] = []
    for match in matches:
        identity = identity_by_id[match.product_service_id]
        linked = find_capabilities_for_product_service(identity, capabilities=capabilities)
        results.extend(
            ProductServiceCapabilityCandidate(
                identity=identity,
                product_match=match,
                capability=capability,
            )
            for capability in linked
        )
    return tuple(
        sorted(
            results,
            key=lambda item: (
                item.identity.product_service_id,
                item.capability.assertion_id,
            ),
        )
    )
