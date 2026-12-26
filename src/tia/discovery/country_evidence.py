"""Project governed D03 research records into TIA country-market signals.

This is a strict read-side projection. It does not fetch sources, verify D03
policy receipts, interpret free-form text, create evidence, or grant access.
The country/role/product assertion must already have been reviewed as a
structured ResearchFinding by an authorized reviewer.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from datetime import datetime, timezone

from tia.research_integration.contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchFindingReference,
    ResearchSourceReference,
)
from tia.discovery.country_map import CountryMarketSignal, COUNTRY_RESEARCH_ROLES


COUNTRY_MARKET_ROLE_CLAIM_TYPE = "country_market_role"
_SUPPORTED_EVIDENCE_STATES = {"SOURCE_VERIFIED", "SUPPLIER_CONFIRMED"}


def _utc(value: str, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must be UTC")
    return parsed


@dataclass(frozen=True, slots=True)
class CountryMarketEvidenceClaim:
    """Reviewed structured interpretation of one product/country/role fact."""

    product_key: str
    country_code: str
    country_name: str
    role: str
    evidence_state: str
    evidence_id: str
    evidence_version: int
    source_id: str
    source_version: int
    finding_id: str
    finding_version: int
    observed_at: str
    expires_at: str
    rationale: str

    def __post_init__(self) -> None:
        for field in (
            "product_key", "country_name", "evidence_id", "source_id",
            "finding_id", "observed_at", "expires_at", "rationale",
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip() or value != value.strip():
                raise ValueError(f"{field} must be non-empty trimmed text")
        if not isinstance(self.country_code, str) or len(self.country_code) != 2 or not self.country_code.isalpha() or self.country_code.upper() != self.country_code:
            raise ValueError("country_code must be a two-letter uppercase code")
        if self.role not in COUNTRY_RESEARCH_ROLES:
            raise ValueError("unsupported country research role")
        if self.evidence_state not in _SUPPORTED_EVIDENCE_STATES:
            raise ValueError("unsupported evidence state for a D03-reviewed country claim")
        for field in ("evidence_version", "source_version", "finding_version"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{field} must be a positive integer")
        observed = _utc(self.observed_at, "observed_at")
        expires = _utc(self.expires_at, "expires_at")
        if expires <= observed:
            raise ValueError("expires_at must be later than observed_at")


class _DuplicateCountryClaimKeyError(ValueError):
    pass


def _reject_duplicate_claim_keys(pairs):
    payload = {}
    for key, value in pairs:
        if key in payload:
            raise _DuplicateCountryClaimKeyError("country-market claim payload contains duplicate keys")
        payload[key] = value
    return payload


def _load_country_market_payload(finding: ResearchFindingReference) -> dict:
    if not isinstance(finding, ResearchFindingReference):
        raise TypeError("finding must be a TIA D03 ResearchFindingReference")
    if finding.status != "reviewed" or finding.claim_type != COUNTRY_MARKET_ROLE_CLAIM_TYPE:
        raise ValueError("country-market payload requires a reviewed country_market_role finding")
    try:
        payload = json.loads(finding.claim, object_pairs_hook=_reject_duplicate_claim_keys)
    except _DuplicateCountryClaimKeyError:
        raise
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("country-market finding claim must be valid versioned JSON") from exc
    expected_fields = {
        "schema", "product_key", "country_code", "country_name", "role",
        "evidence_state", "evidence_id", "observed_at", "expires_at", "rationale",
    }
    if not isinstance(payload, dict) or set(payload) != expected_fields:
        raise ValueError("country-market claim payload fields do not match tia.country-market-role.v1")
    if payload["schema"] != "tia.country-market-role.v1":
        raise ValueError("unsupported country-market claim payload schema")
    return payload


def country_market_claim_evidence_id(finding: ResearchFindingReference) -> str:
    """Read the evidence selector from a strict claim payload; not a trust decision."""
    payload = _load_country_market_payload(finding)
    evidence_id = payload["evidence_id"]
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        raise ValueError("country-market payload evidence ID is required")
    return evidence_id


def parse_country_market_claim_payload(
    finding: ResearchFindingReference,
    *,
    source: ResearchSourceReference,
    evidence: ResearchEvidenceReference,
) -> CountryMarketEvidenceClaim:
    """Parse the versioned structured payload in one reviewed D03 finding.

    Exact source/evidence/finding IDs and versions are derived from authorized
    D03 read DTOs, never trusted from caller-provided JSON.
    """
    if not isinstance(source, ResearchSourceReference):
        raise TypeError("source must be a TIA D03 ResearchSourceReference")
    if not isinstance(evidence, ResearchEvidenceReference):
        raise TypeError("evidence must be a TIA D03 ResearchEvidenceReference")
    payload = _load_country_market_payload(finding)
    if evidence.evidence_id not in finding.evidence_refs:
        raise ValueError("country-market finding does not cite the selected evidence")
    if evidence.source_id != source.source_id:
        raise ValueError("country-market evidence does not bind the selected source")
    if evidence.source_version != str(source.source_version):
        raise ValueError("country-market evidence does not bind the exact source version")
    if payload["evidence_id"] != evidence.evidence_id:
        raise ValueError("country-market payload evidence ID does not match the exact D03 evidence")
    return CountryMarketEvidenceClaim(
        product_key=payload["product_key"],
        country_code=payload["country_code"],
        country_name=payload["country_name"],
        role=payload["role"],
        evidence_state=payload["evidence_state"],
        evidence_id=evidence.evidence_id,
        evidence_version=evidence.version,
        source_id=source.source_id,
        source_version=source.source_version,
        finding_id=finding.finding_id,
        finding_version=finding.version,
        observed_at=payload["observed_at"],
        expires_at=payload["expires_at"],
        rationale=payload["rationale"],
    )


def project_country_market_claim(
    claim: CountryMarketEvidenceClaim,
    *,
    source: ResearchSourceReference,
    evidence: ResearchEvidenceReference,
    finding: ResearchFindingReference,
    now: str,
) -> CountryMarketSignal:
    """Project one exact, current, reviewed D03 evidence chain into TIA.

    D03 source policy and model-transfer authorization remain independently
    governed. This function validates record linkage and lifecycle state only.
    """
    if not isinstance(claim, CountryMarketEvidenceClaim):
        raise TypeError("claim must be a CountryMarketEvidenceClaim")
    if not isinstance(source, ResearchSourceReference) or not isinstance(evidence, ResearchEvidenceReference) or not isinstance(finding, ResearchFindingReference):
        raise TypeError("source, evidence and finding must be TIA D03 read-contract references")

    now_dt = _utc(now, "now")
    observed_dt = _utc(claim.observed_at, "observed_at")
    expires_dt = _utc(claim.expires_at, "expires_at")
    if not observed_dt <= now_dt < expires_dt:
        raise ValueError("country-market evidence is not current")

    if source.source_id != claim.source_id or source.source_version != claim.source_version:
        raise ValueError("country claim does not bind the exact current source version")
    if source.status not in {"reviewed", "approved"}:
        raise ValueError("country claim source has not passed source review")
    if source.trust_tier == "tier_4_community_or_lead":
        raise ValueError("community/lead-only sources cannot verify a country-market role")

    if evidence.evidence_id != claim.evidence_id or evidence.version != claim.evidence_version:
        raise ValueError("country claim does not bind the exact evidence version")
    if evidence.source_id != source.source_id or evidence.status != D03EvidenceStatus.VERIFIED:
        raise ValueError("country claim evidence is not verified against the bound source")
    if evidence.source_version != str(source.source_version):
        raise ValueError("evidence record does not bind the exact source record version")
    if not evidence.verified_at or _utc(evidence.verified_at, "evidence.verified_at") > now_dt:
        raise ValueError("evidence verification timestamp is missing or in the future")
    if evidence.scope != source.scope or evidence.scope != finding.scope:
        raise ValueError("source, evidence and finding Foundation scopes do not match")
    if evidence.project_id != finding.project_id:
        raise ValueError("evidence and finding do not belong to the same research project")
    if evidence.evidence_id not in finding.evidence_refs:
        raise ValueError("reviewed finding does not cite the exact evidence record")

    if finding.finding_id != claim.finding_id or finding.version != claim.finding_version:
        raise ValueError("country claim does not bind the exact reviewed finding version")
    if finding.status != "reviewed" or finding.claim_type != COUNTRY_MARKET_ROLE_CLAIM_TYPE:
        raise ValueError("country-market claim must be a reviewed structured D03 finding")

    if claim.evidence_state == "SOURCE_VERIFIED":
        if source.source_type not in {"official_registry", "regulator"}:
            raise ValueError("SOURCE_VERIFIED country claims require an official registry or regulator source")
        if source.trust_tier != "tier_1_primary":
            raise ValueError("SOURCE_VERIFIED country claims require tier-1 source trust")
        if source.status != "approved":
            raise ValueError("SOURCE_VERIFIED country claims require Owner-approved source status")
    elif claim.evidence_state == "SUPPLIER_CONFIRMED":
        if source.source_type != "company_primary":
            raise ValueError("SUPPLIER_CONFIRMED country claims require a company-primary source")
        if source.trust_tier not in {"tier_1_primary", "tier_2_reliable_secondary"}:
            raise ValueError("supplier-confirmed claims require tier-1 or tier-2 source trust")

    return CountryMarketSignal(
        product_key=claim.product_key,
        country_code=claim.country_code,
        country_name=claim.country_name,
        role=claim.role,
        evidence_state=claim.evidence_state,
        rationale=claim.rationale,
        evidence_ref=claim.evidence_id,
        source_id=source.source_id,
        source_version=source.source_version,
        observed_at=claim.observed_at,
        expires_at=claim.expires_at,
    )
