"""Evidence-backed, non-destructive entity resolution for TIA discovery.

Search leads are not entity identities. This module accepts structured identity
assertions only after an upstream evidence workflow has bound them to D03
evidence. It proposes reviewable links; it never merges or qualifies companies.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import re
import unicodedata
from urllib.parse import urlsplit


class IdentityEvidenceStatus(str, Enum):
    SOURCE_VERIFIED = "SOURCE_VERIFIED"
    SUPPLIER_CONFIRMED = "SUPPLIER_CONFIRMED"
    AI_INFERRED = "AI_INFERRED"
    UNKNOWN = "UNKNOWN"


class EntityMatchBasis(str, Enum):
    EXACT_REGISTRATION_ID = "EXACT_REGISTRATION_ID"
    EXACT_LEGAL_NAME_COUNTRY = "EXACT_LEGAL_NAME_COUNTRY"


@dataclass(frozen=True, slots=True)
class EntityIdentityAssertion:
    assertion_id: str
    source_id: str
    source_version: int
    evidence_ref: str
    country_code: str
    legal_name: str
    evidence_status: IdentityEvidenceStatus
    registration_id: str | None = None
    website_url: str | None = None

    def __post_init__(self) -> None:
        for field in ("assertion_id", "source_id", "evidence_ref", "legal_name"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(f"{field} must be non-empty trimmed text")
            if any(ord(char) < 32 or ord(char) == 127 for char in value):
                raise ValueError(f"{field} contains control characters")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.country_code, str) or not re.fullmatch(r"[A-Z]{2}", self.country_code):
            raise ValueError("country_code must be an uppercase ISO alpha-2 code")
        if not isinstance(self.evidence_status, IdentityEvidenceStatus):
            raise ValueError("evidence_status must be an IdentityEvidenceStatus")
        if self.registration_id is not None and (
            not isinstance(self.registration_id, str)
            or not self.registration_id.strip()
            or self.registration_id != self.registration_id.strip()
        ):
            raise ValueError("registration_id must be null or non-empty trimmed text")
        if self.website_url is not None:
            parsed = urlsplit(self.website_url)
            if (
                parsed.scheme != "https" or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or parsed.port not in (None, 443)
            ):
                raise ValueError("website_url must be an absolute HTTPS URL without credentials or non-standard ports")


@dataclass(frozen=True, slots=True)
class EntityLinkProposal:
    left_assertion_id: str
    right_assertion_id: str
    basis: EntityMatchBasis
    confidence_class: str
    corroborating_domain_match: bool
    review_required: bool = True
    auto_merge_permitted: bool = False


@dataclass(frozen=True, slots=True)
class EntityResolutionPlan:
    plan_version: str
    proposals: tuple[EntityLinkProposal, ...]
    unresolved_assertion_ids: tuple[str, ...]
    ineligible_assertion_ids: tuple[str, ...]
    content_digest: str


def normalize_entity_name(value: str) -> str:
    """Conservative Unicode/case/whitespace normalization; no alias inference."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("entity name is required")
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(normalized.split())


def _normalized_registration_id(value: str) -> str:
    # Preserve punctuation: national registration identifiers are jurisdiction-specific.
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _domain(value: str | None) -> str | None:
    if value is None:
        return None
    parsed = urlsplit(value)
    host = parsed.hostname.encode("idna").decode("ascii").lower() if parsed.hostname else None
    # www is a conventional presentation alias; corroboration only, never an identity key.
    return host[4:] if host and host.startswith("www.") else host


def build_entity_resolution_plan(
    assertions: tuple[EntityIdentityAssertion, ...],
) -> EntityResolutionPlan:
    """Propose identity links without mutating canonical company records.

    Exact registration ID within the same country is the strongest available
    key. Exact normalized legal name plus country is only a review candidate.
    Website/domain similarity is corroboration only and never a merge key.
    AI_INFERRED and UNKNOWN assertions are kept out of matching.
    """
    if not isinstance(assertions, tuple) or any(
        not isinstance(item, EntityIdentityAssertion) for item in assertions
    ):
        raise TypeError("assertions must be an immutable tuple of EntityIdentityAssertion")
    ids = [item.assertion_id for item in assertions]
    if len(ids) != len(set(ids)):
        raise ValueError("assertion IDs must be unique")

    eligible = [
        item for item in assertions
        if item.evidence_status in {
            IdentityEvidenceStatus.SOURCE_VERIFIED,
            IdentityEvidenceStatus.SUPPLIER_CONFIRMED,
        }
    ]
    ineligible = tuple(sorted(
        item.assertion_id for item in assertions if item not in eligible
    ))
    proposals: list[EntityLinkProposal] = []
    matched: set[str] = set()

    ordered = sorted(eligible, key=lambda item: item.assertion_id)
    for index, left in enumerate(ordered):
        for right in ordered[index + 1:]:
            if left.country_code != right.country_code:
                continue
            left_reg = _normalized_registration_id(left.registration_id) if left.registration_id else None
            right_reg = _normalized_registration_id(right.registration_id) if right.registration_id else None
            if left_reg and right_reg and left_reg == right_reg:
                basis = EntityMatchBasis.EXACT_REGISTRATION_ID
                confidence = "STRONG_IDENTIFIER_MATCH_REQUIRES_REVIEW"
            elif (
                normalize_entity_name(left.legal_name) == normalize_entity_name(right.legal_name)
                and not (left_reg and right_reg and left_reg != right_reg)
            ):
                basis = EntityMatchBasis.EXACT_LEGAL_NAME_COUNTRY
                confidence = "POSSIBLE_DUPLICATE_REQUIRES_REVIEW"
            else:
                continue
            proposals.append(EntityLinkProposal(
                left_assertion_id=left.assertion_id,
                right_assertion_id=right.assertion_id,
                basis=basis,
                confidence_class=confidence,
                corroborating_domain_match=(
                    _domain(left.website_url) is not None
                    and _domain(left.website_url) == _domain(right.website_url)
                ),
            ))
            matched.update((left.assertion_id, right.assertion_id))

    unresolved = tuple(sorted(item.assertion_id for item in eligible if item.assertion_id not in matched))
    proposals.sort(key=lambda item: (item.left_assertion_id, item.right_assertion_id, item.basis.value))
    canonical = {
        "plan_version": "tia-entity-resolution-v1",
        "proposals": [
            {
                "left": item.left_assertion_id,
                "right": item.right_assertion_id,
                "basis": item.basis.value,
                "domain_match": item.corroborating_domain_match,
            }
            for item in proposals
        ],
        "unresolved": unresolved,
        "ineligible": ineligible,
    }
    digest = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return EntityResolutionPlan(
        plan_version="tia-entity-resolution-v1",
        proposals=tuple(proposals),
        unresolved_assertion_ids=unresolved,
        ineligible_assertion_ids=ineligible,
        content_digest=f"tia-entity-resolution-v1:sha256:{digest}",
    )
