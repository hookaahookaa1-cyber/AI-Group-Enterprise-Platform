"""Read-only, evidence-led review packets for product/counterparty discovery."""

from __future__ import annotations

from dataclasses import dataclass

from tia.capabilities.models import CapabilityAssessmentState, CounterpartyCapabilityAssertion
from tia.companies.models import CounterpartyProfile, CounterpartyRole, CounterpartyStatus
from tia.evidence.models import (
    ClaimAssessment,
    EvidenceClassification,
    EvidenceItem,
    EvidencePolarity,
)
from tia.verification.models import VerificationCheck, VerificationOutcome
from tia.requests.models import TradeRequest

from .models import ProductServiceAlias, ProductServiceCapabilityCandidate, ProductServiceIdentity, ProductServiceReferenceError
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
