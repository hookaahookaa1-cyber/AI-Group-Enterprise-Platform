"""Read-only, evidence-led review packets for product/counterparty discovery."""

from __future__ import annotations

from dataclasses import dataclass

from tia.capabilities.models import CapabilityAssessmentState, CounterpartyCapabilityAssertion
from tia.discovery.models import DiscoveryCandidate, DiscoveryCandidateStatus
from tia.companies.models import CounterpartyProfile, CounterpartyRole, CounterpartyStatus
from tia.evidence.models import (
    ClaimAssessment,
    EvidenceClassification,
    EvidenceItem,
    EvidencePolarity,
)
from tia.verification.models import VerificationCheck, VerificationOutcome
from tia.requests.models import TradeRequest

from .models import (
    ProductServiceAlias, ProductServiceCapabilityCandidate, ProductServiceIdentity,
    ProductServiceMatchCandidate, ProductServiceReferenceError,
    find_exact_product_service_candidates,
)
from .discovery import discover_trade_request_capabilities


@dataclass(frozen=True, slots=True)
class CounterpartyReviewPacket:
    """A review-ready bundle of existing records; never a supplier qualification."""

    candidate: ProductServiceCapabilityCandidate
    counterparty: CounterpartyProfile | None
    evidence: tuple[EvidenceItem, ...]
    claim_assessments: tuple[ClaimAssessment, ...]
    verification_checks: tuple[VerificationCheck, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def assembled(self) -> bool:
        """True only when required references are present, not when claims are true."""
        return not self.gaps


def build_counterparty_review_packets(
    candidates: tuple[ProductServiceCapabilityCandidate, ...],
    *,
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
    claim_assessments: tuple[ClaimAssessment, ...] = (),
    verification_checks: tuple[VerificationCheck, ...] = (),
) -> tuple[CounterpartyReviewPacket, ...]:
    """Join discovery candidates to existing exact-scope profiles and review evidence.

    No repository reads/writes occur. The caller supplies already-authorized
    records. Missing references become visible gaps; contradictory or negative
    source/review states remain visible warnings. Nothing is promoted to VERIFIED.
    """
    collections = (
        (candidates, ProductServiceCapabilityCandidate, "candidates"),
        (counterparties, CounterpartyProfile, "counterparties"),
        (evidence_items, EvidenceItem, "evidence_items"),
        (claim_assessments, ClaimAssessment, "claim_assessments"),
        (verification_checks, VerificationCheck, "verification_checks"),
    )
    for values, expected, label in collections:
        if not isinstance(values, tuple) or any(not isinstance(item, expected) for item in values):
            raise ProductServiceReferenceError(f"{label} must be a tuple of {expected.__name__} values")

    def unique_index(values, key, label):
        result = {}
        for item in values:
            identifier = getattr(item, key)
            if identifier in result:
                raise ProductServiceReferenceError(f"duplicate {label} ID: {identifier}")
            result[identifier] = item
        return result

    party_by_id = unique_index(counterparties, "counterparty_id", "counterparty")
    evidence_by_id = unique_index(evidence_items, "evidence_id", "evidence")
    assessment_by_id = unique_index(claim_assessments, "assessment_id", "claim assessment")
    check_by_id = unique_index(verification_checks, "check_id", "verification check")

    packets: list[CounterpartyReviewPacket] = []
    seen_candidate_keys: set[tuple[str, str]] = set()
    relevant_roles = {
        CounterpartyRole.SUPPLIER,
        CounterpartyRole.MANUFACTURER,
        CounterpartyRole.EXPORTER,
        CounterpartyRole.DISTRIBUTOR,
    }

    for candidate in candidates:
        assertion = candidate.capability
        key = (candidate.identity.product_service_id, assertion.assertion_id)
        if key in seen_candidate_keys:
            raise ProductServiceReferenceError("duplicate product/capability candidate supplied")
        seen_candidate_keys.add(key)

        profile = party_by_id.get(assertion.counterparty_id)
        gaps: list[str] = []
        warnings: list[str] = []
        if profile is None:
            gaps.append("counterparty_profile_missing")
        elif profile.scope != assertion.scope:
            raise ProductServiceReferenceError(
                f"counterparty {profile.counterparty_id} is outside the capability's exact scope"
            )
        elif not relevant_roles.intersection(profile.roles):
            gaps.append("supplier_or_producer_role_not_recorded")
        if profile is not None and profile.status in {
            CounterpartyStatus.REJECTED, CounterpartyStatus.ARCHIVED,
        }:
            warnings.append(f"counterparty_status:{profile.status.value}")
        if profile is not None and profile.status == CounterpartyStatus.VERIFIED:
            warnings.append("counterparty_profile_verified_status_is_not_claim_specific_verification")

        linked_evidence: list[EvidenceItem] = []
        for evidence_id in assertion.evidence_ids:
            item = evidence_by_id.get(evidence_id)
            if item is None:
                gaps.append(f"evidence_missing:{evidence_id}")
                continue
            if (
                item.scope != assertion.scope
                or item.subject_type != "counterparty"
                or item.subject_id != assertion.counterparty_id
                or item.claim_key != assertion.claim_key
            ):
                raise ProductServiceReferenceError(
                    f"evidence {evidence_id} does not match the exact counterparty claim"
                )
            linked_evidence.append(item)
            if item.polarity == EvidencePolarity.CONTRADICTS:
                warnings.append(f"evidence_contradicts_claim:{evidence_id}")

        linked_assessments: list[ClaimAssessment] = []
        for assessment in claim_assessments:
            if (
                assessment.scope == assertion.scope
                and assessment.subject_type == "counterparty"
                and assessment.subject_id == assertion.counterparty_id
                and assessment.claim_key == assertion.claim_key
            ):
                if not set(assessment.evidence_ids).issubset(set(assertion.evidence_ids)):
                    warnings.append(f"claim_assessment_has_out_of_assertion_evidence:{assessment.assessment_id}")
                    continue
                linked_assessments.append(assessment)
                if assessment.classification in {
                    EvidenceClassification.UNVERIFIED,
                    EvidenceClassification.CONFLICTING,
                    EvidenceClassification.OUTDATED,
                    EvidenceClassification.REJECTED,
                }:
                    warnings.append(
                        f"claim_assessment:{assessment.assessment_id}:{assessment.classification.value}"
                    )
        if not linked_assessments:
            gaps.append("claim_assessment_missing")

        linked_checks: list[VerificationCheck] = []
        for check in verification_checks:
            if check.scope == assertion.scope and check.counterparty_id == assertion.counterparty_id:
                if check.criterion_key == assertion.claim_key:
                    if not set(check.evidence_ids).issubset(set(assertion.evidence_ids)):
                        warnings.append(f"verification_has_out_of_assertion_evidence:{check.check_id}")
                        continue
                    linked_checks.append(check)
                    if check.outcome != VerificationOutcome.CONFIRMED:
                        warnings.append(f"verification:{check.check_id}:{check.outcome.value}")
        if not linked_checks:
            gaps.append("criterion_level_verification_missing")

        if assertion.assessment_state != CapabilityAssessmentState.UNASSESSED:
            warnings.append(f"capability_assessment_state:{assertion.assessment_state.value}")
        else:
            warnings.append("capability_claim_unassessed")

        packets.append(CounterpartyReviewPacket(
            candidate=candidate,
            counterparty=profile,
            evidence=tuple(linked_evidence),
            claim_assessments=tuple(sorted(linked_assessments, key=lambda item: item.assessment_id)),
            verification_checks=tuple(sorted(linked_checks, key=lambda item: item.check_id)),
            gaps=tuple(sorted(set(gaps))),
            warnings=tuple(sorted(set(warnings))),
        ))

    return tuple(sorted(
        packets,
        key=lambda item: (
            item.candidate.identity.product_service_id,
            item.candidate.capability.counterparty_id,
            item.candidate.capability.assertion_id,
        ),
    ))



def build_trade_request_review_packets(
    request: TradeRequest,
    *,
    identities: tuple[ProductServiceIdentity, ...],
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
    aliases: tuple[ProductServiceAlias, ...] = (),
    claim_assessments: tuple[ClaimAssessment, ...] = (),
    verification_checks: tuple[VerificationCheck, ...] = (),
) -> tuple[CounterpartyReviewPacket, ...]:
    """Run progressive request discovery and assemble its existing-record review packets."""
    candidates = discover_trade_request_capabilities(
        request,
        identities=identities,
        aliases=aliases,
        capabilities=capabilities,
    )
    return build_counterparty_review_packets(
        candidates,
        counterparties=counterparties,
        evidence_items=evidence_items,
        claim_assessments=claim_assessments,
        verification_checks=verification_checks,
    )



@dataclass(frozen=True, slots=True)
class ProductDiscoveryLeadPacket:
    """A request-scoped discovered company lead, not a supplier capability match."""

    request_id: str
    identity: ProductServiceIdentity
    product_match: ProductServiceMatchCandidate
    discovery_candidate: DiscoveryCandidate
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]


def build_product_discovery_lead_packets(
    request: TradeRequest,
    *,
    identities: tuple[ProductServiceIdentity, ...],
    discovery_candidates: tuple[DiscoveryCandidate, ...],
    aliases: tuple[ProductServiceAlias, ...] = (),
) -> tuple[ProductDiscoveryLeadPacket, ...]:
    """Attach request-scoped discovery leads to exact product identity matches.

    A DiscoveryCandidate is a sourced lead returned for this request; it is not
    proof of product supply. Product-specific capability evidence remains an
    explicit gap until a separately sourced WP-2 assertion exists.
    """
    if not isinstance(request, TradeRequest):
        raise ProductServiceReferenceError("request must be a TradeRequest")
    if not isinstance(discovery_candidates, tuple) or any(
        not isinstance(item, DiscoveryCandidate) for item in discovery_candidates
    ):
        raise ProductServiceReferenceError("discovery_candidates must be a tuple of DiscoveryCandidate values")

    matches = find_exact_product_service_candidates(
        request.product.product_name,
        scope=request.scope,
        identities=identities,
        aliases=aliases,
    )
    identity_by_id = {item.product_service_id: item for item in identities}
    candidate_ids: set[str] = set()
    leads: list[ProductDiscoveryLeadPacket] = []
    relevant_roles = {
        CounterpartyRole.SUPPLIER,
        CounterpartyRole.MANUFACTURER,
        CounterpartyRole.EXPORTER,
        CounterpartyRole.DISTRIBUTOR,
    }
    for candidate in discovery_candidates:
        if candidate.candidate_id in candidate_ids:
            raise ProductServiceReferenceError("discovery candidate IDs must be unique")
        candidate_ids.add(candidate.candidate_id)
        if candidate.request_id != request.request_id or candidate.scope != request.scope:
            raise ProductServiceReferenceError(
                "discovery candidate must match the exact request ID and Group/Business scope"
            )
        for match in matches:
            identity = identity_by_id[match.product_service_id]
            gaps: list[str] = []
            warnings: list[str] = []
            if not relevant_roles.intersection(candidate.roles):
                gaps.append("supplier_or_producer_role_not_recorded")
            if candidate.website_url is None:
                gaps.append("public_website_not_recorded")
            gaps.append("product_specific_capability_evidence_missing")
            if candidate.status == DiscoveryCandidateStatus.REJECTED:
                warnings.append("discovery_candidate_rejected")
            elif candidate.status == DiscoveryCandidateStatus.DUPLICATE:
                warnings.append("discovery_candidate_marked_duplicate")
            elif candidate.status == DiscoveryCandidateStatus.ACCEPTED:
                warnings.append("counterparty_profile_creation_accepted_not_supplier_verified")
            leads.append(ProductDiscoveryLeadPacket(
                request_id=request.request_id,
                identity=identity,
                product_match=match,
                discovery_candidate=candidate,
                gaps=tuple(sorted(gaps)),
                warnings=tuple(sorted(warnings)),
            ))
    return tuple(sorted(
        leads,
        key=lambda item: (
            item.identity.product_service_id,
            item.discovery_candidate.candidate_id,
        ),
    ))


@dataclass(frozen=True, slots=True)
class ProductDiscoveryCounterpartyReviewPacket:
    """One request lead composed with its explicitly linked capability/evidence review."""

    lead: ProductDiscoveryLeadPacket
    counterparty_reviews: tuple[CounterpartyReviewPacket, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def assembled(self) -> bool:
        """Reference completeness only; never supplier qualification."""
        return not self.gaps


def build_product_discovery_counterparty_review_packets(
    request: TradeRequest,
    *,
    identities: tuple[ProductServiceIdentity, ...],
    discovery_candidates: tuple[DiscoveryCandidate, ...],
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
    aliases: tuple[ProductServiceAlias, ...] = (),
    claim_assessments: tuple[ClaimAssessment, ...] = (),
    verification_checks: tuple[VerificationCheck, ...] = (),
) -> tuple[ProductDiscoveryCounterpartyReviewPacket, ...]:
    """Compose request leads with existing capability and claim-review records.

    The only lead-to-profile bridge is the same deterministic candidate promotion
    identifier used by TIAApplication.decide_discovery_candidate_as
    (CP- + candidate ID with a leading DCR- removed). This is not name matching.
    A promoted profile must also preserve the candidate's exact legal name, scope,
    and source URL provenance. Only explicitly product-linked capability
    assertions are included. All source, assessment and verification states are
    retained; assembled packets are not supplier qualification.
    """
    leads = build_product_discovery_lead_packets(
        request,
        identities=identities,
        discovery_candidates=discovery_candidates,
        aliases=aliases,
    )
    capability_candidates = discover_trade_request_capabilities(
        request, identities=identities, aliases=aliases, capabilities=capabilities
    )
    profiles_by_id: dict[str, CounterpartyProfile] = {}
    for profile in counterparties:
        if not isinstance(profile, CounterpartyProfile):
            raise ProductServiceReferenceError("counterparties must contain CounterpartyProfile values")
        if profile.counterparty_id in profiles_by_id:
            raise ProductServiceReferenceError("counterparty IDs must be unique")
        profiles_by_id[profile.counterparty_id] = profile

    packets: list[ProductDiscoveryCounterpartyReviewPacket] = []
    for lead in leads:
        candidate = lead.discovery_candidate
        gaps = list(lead.gaps)
        warnings = list(lead.warnings)
        if candidate.status != DiscoveryCandidateStatus.ACCEPTED:
            gaps.append("discovery_candidate_not_accepted_for_counterparty_review")
            packets.append(ProductDiscoveryCounterpartyReviewPacket(
                lead=lead,
                counterparty_reviews=(),
                gaps=tuple(sorted(set(gaps))),
                warnings=tuple(sorted(set(warnings))),
            ))
            continue

        expected_counterparty_id = "CP-" + candidate.candidate_id.removeprefix("DCR-")
        profile = profiles_by_id.get(expected_counterparty_id)
        if profile is not None:
            if profile.scope != candidate.scope:
                raise ProductServiceReferenceError(
                    "promoted counterparty profile does not match discovery candidate scope"
                )
            if profile.legal_name != candidate.legal_name:
                raise ProductServiceReferenceError(
                    "promoted counterparty profile legal name does not match its discovery candidate"
                )
            if candidate.source_url not in profile.source_refs:
                gaps.append("promoted_counterparty_missing_exact_discovery_source_reference")

        linked_candidates = tuple(
            item for item in capability_candidates
            if item.identity.product_service_id == lead.identity.product_service_id
            and item.capability.counterparty_id == expected_counterparty_id
        )
        if not linked_candidates:
            gaps.append("product_specific_capability_assertion_missing")
            reviews: tuple[CounterpartyReviewPacket, ...] = ()
        else:
            reviews = build_counterparty_review_packets(
                linked_candidates,
                counterparties=counterparties,
                evidence_items=evidence_items,
                claim_assessments=claim_assessments,
                verification_checks=verification_checks,
            )
            for review_packet in reviews:
                gaps.extend(review_packet.gaps)
                warnings.extend(review_packet.warnings)

        packets.append(ProductDiscoveryCounterpartyReviewPacket(
            lead=lead,
            counterparty_reviews=reviews,
            gaps=tuple(sorted(set(gaps))),
            warnings=tuple(sorted(set(warnings))),
        ))

    return tuple(sorted(
        packets,
        key=lambda item: (
            item.lead.identity.product_service_id,
            item.lead.discovery_candidate.candidate_id,
        ),
    ))
