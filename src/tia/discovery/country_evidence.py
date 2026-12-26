"""Project governed D03 research records into TIA country-market signals.

This is a strict read-side projection. It does not fetch sources, verify D03
policy receipts, interpret free-form text, create evidence, or grant access.
The country/role/product assertion must already have been reviewed as a
structured ResearchFinding by an authorized reviewer.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import json
from datetime import datetime, timezone

from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchFindingReference,
    ResearchSourceMetadata,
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


@dataclass(frozen=True, slots=True)
class CountryMarketRoleClaimDraft:
    """TIA-owned structured country claim payload before D03 assigns a finding ID."""

    product_key: str
    country_code: str
    country_name: str
    role: str
    evidence_state: str
    evidence_id: str
    evidence_version: int
    source_id: str
    source_version: int
    observed_at: str
    expires_at: str
    rationale: str

    def __post_init__(self) -> None:
        CountryMarketEvidenceClaim(
            product_key=self.product_key,
            country_code=self.country_code,
            country_name=self.country_name,
            role=self.role,
            evidence_state=self.evidence_state,
            evidence_id=self.evidence_id,
            evidence_version=self.evidence_version,
            source_id=self.source_id,
            source_version=self.source_version,
            finding_id="pending-d03-finding",
            finding_version=1,
            observed_at=self.observed_at,
            expires_at=self.expires_at,
            rationale=self.rationale,
        )


_COUNTRY_CLAIM_SCHEMA = "tia.country_market_role_claim.v1"
_COUNTRY_CLAIM_PAYLOAD_KEYS = {
    "schema", "product_key", "country_code", "country_name", "role",
    "evidence_state", "evidence_id", "evidence_version", "source_id",
    "source_version", "observed_at", "expires_at", "rationale",
}


def serialize_country_market_role_claim(payload: CountryMarketRoleClaimDraft) -> str:
    if not isinstance(payload, CountryMarketRoleClaimDraft):
        raise TypeError("payload must be a CountryMarketRoleClaimDraft")
    value = {
        "schema": _COUNTRY_CLAIM_SCHEMA,
        "product_key": payload.product_key,
        "country_code": payload.country_code,
        "country_name": payload.country_name,
        "role": payload.role,
        "evidence_state": payload.evidence_state,
        "evidence_id": payload.evidence_id,
        "evidence_version": payload.evidence_version,
        "source_id": payload.source_id,
        "source_version": payload.source_version,
        "observed_at": payload.observed_at,
        "expires_at": payload.expires_at,
        "rationale": payload.rationale,
    }
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _reject_duplicate_json_keys(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("country-market finding claim contains duplicate JSON keys")
        value[key] = item
    return value


def _reject_json_constant(value):
    raise ValueError(f"unsupported JSON constant: {value}")


def parse_country_market_role_finding(
    finding: ResearchFindingReference,
) -> CountryMarketEvidenceClaim:
    """Parse only the versioned TIA claim schema from an exact D03-reviewed finding."""
    if not isinstance(finding, ResearchFindingReference):
        raise TypeError("finding must be a ResearchFindingReference from the D03 read adapter")
    if finding.status != "reviewed" or finding.claim_type != COUNTRY_MARKET_ROLE_CLAIM_TYPE:
        raise ValueError("finding is not a reviewed TIA country-market role claim")
    if len(finding.claim) > 16_384:
        raise ValueError("country-market finding claim exceeds the bounded payload size")
    try:
        payload = json.loads(
            finding.claim,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("country-market finding claim is not valid canonical JSON") from exc
    if not isinstance(payload, dict) or set(payload) != _COUNTRY_CLAIM_PAYLOAD_KEYS:
        raise ValueError("country-market finding claim does not match the exact v1 schema")
    if payload.get("schema") != _COUNTRY_CLAIM_SCHEMA:
        raise ValueError("unsupported country-market finding claim schema")
    payload.pop("schema")
    draft = CountryMarketRoleClaimDraft(**payload)
    if serialize_country_market_role_claim(draft) != finding.claim:
        raise ValueError("country-market finding claim JSON is not in canonical form")
    if draft.evidence_id not in finding.evidence_refs:
        raise ValueError("country-market finding does not cite the exact claim evidence")
    return CountryMarketEvidenceClaim(
        product_key=draft.product_key,
        country_code=draft.country_code,
        country_name=draft.country_name,
        role=draft.role,
        evidence_state=draft.evidence_state,
        evidence_id=draft.evidence_id,
        evidence_version=draft.evidence_version,
        source_id=draft.source_id,
        source_version=draft.source_version,
        finding_id=finding.finding_id,
        finding_version=finding.version,
        observed_at=draft.observed_at,
        expires_at=draft.expires_at,
        rationale=draft.rationale,
    )


def build_d03_country_market_role_finding_draft(
    payload: CountryMarketRoleClaimDraft,
    *,
    confidence: Decimal,
    confidence_rationale: str,
    limitations: str,
    prepared_by: str,
    created_at: str,
):
    """Build a generic D03 finding draft carrying TIA's versioned structured claim."""
    from tia.discovery.d03_trade_claim_finding import TradeClaimDraft
    return TradeClaimDraft(
        claim=serialize_country_market_role_claim(payload),
        claim_type=COUNTRY_MARKET_ROLE_CLAIM_TYPE,
        evidence_refs=(payload.evidence_id,),
        confidence=confidence,
        confidence_rationale=confidence_rationale,
        limitations=limitations,
        prepared_by=prepared_by,
        created_at=created_at,
    )


def project_country_market_claim(
    claim: CountryMarketEvidenceClaim,
    *,
    source: ResearchSourceMetadata,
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
    if (
        not isinstance(source, ResearchSourceMetadata)
        or not isinstance(evidence, ResearchEvidenceReference)
        or not isinstance(finding, ResearchFindingReference)
    ):
        raise TypeError("source, evidence and finding must be typed TIA references from the D03 read adapter")
    if parse_country_market_role_finding(finding) != claim:
        raise ValueError("country-market claim does not match the exact structured D03 finding payload")

    now_dt = _utc(now, "now")
    observed_dt = _utc(claim.observed_at, "observed_at")
    expires_dt = _utc(claim.expires_at, "expires_at")
    if not observed_dt <= now_dt < expires_dt:
        raise ValueError("country-market evidence is not current")

    if source.source_id != claim.source_id or source.source_version != claim.source_version:
        raise ValueError("country claim does not bind the exact current source version")
    if source.status != "approved":
        raise ValueError("country claim source has not passed source review")
    if not source.source_type or not source.source_locator:
        raise ValueError("country claim source is missing canonical type or locator metadata")
    if not source.reviewed_by or not source.reviewed_at:
        raise ValueError("country claim source review provenance is missing")
    if source.status == "approved" and not source.owner_approval_ref:
        raise ValueError("country claim source lacks the exact Owner approval reference")
    if source.trust_tier == "tier_4_community_or_lead":
        raise ValueError("community/lead-only sources cannot verify a country-market role")

    if evidence.evidence_id != claim.evidence_id or evidence.version != claim.evidence_version:
        raise ValueError("country claim does not bind the exact evidence version")
    if evidence.source_id != source.source_id or evidence.status != D03EvidenceStatus.VERIFIED:
        raise ValueError("country claim evidence is not verified against the bound source")
    if evidence.source_version != str(source.source_version):
        raise ValueError("evidence record does not bind the exact source record version")
    if (
        not evidence.verified_by or not evidence.verified_at
        or _utc(evidence.verified_at, "evidence.verified_at") > now_dt
    ):
        raise ValueError("evidence verification provenance is missing or in the future")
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
