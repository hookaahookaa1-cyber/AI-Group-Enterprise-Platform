"""Read-only review composition for capability-led intake signals.

Only explicit signal references are followed. This module creates no durable
association and does not infer qualification, demand, capacity or authority.
"""
from __future__ import annotations

from dataclasses import dataclass

from tia.capabilities.models import (
    CapabilityAssessmentState,
    CounterpartyCapabilityAssertion,
)
from tia.companies.models import CounterpartyProfile
from tia.evidence.models import (
    ClaimAssessment,
    EvidenceClassification,
    EvidenceItem,
)
from tia.intake.models import TIAIntakeSignal
from tia.verification.models import VerificationCheck, VerificationOutcome


class IntakeReviewError(ValueError):
    """Raised when supplied intake review references are invalid."""


@dataclass(frozen=True, slots=True)
class IntakeCapabilityReviewPacket:
    """One explicit signal-to-capability claim review packet."""

    signal_id: str
    capability: CounterpartyCapabilityAssertion
    counterparty: CounterpartyProfile | None
    evidence: tuple[EvidenceItem, ...]
    claim_assessments: tuple[ClaimAssessment, ...]
    verification_checks: tuple[VerificationCheck, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def assembled(self) -> bool:
        """Reference completeness only; never supplier qualification."""
        return not self.gaps


def build_intake_capability_review_packets(
    signal: TIAIntakeSignal,
    *,
    capabilities: tuple[CounterpartyCapabilityAssertion, ...],
    counterparties: tuple[CounterpartyProfile, ...],
    evidence_items: tuple[EvidenceItem, ...],
    claim_assessments: tuple[ClaimAssessment, ...] = (),
    verification_checks: tuple[VerificationCheck, ...] = (),
) -> tuple[IntakeCapabilityReviewPacket, ...]:
    """Compose only explicitly referenced signal capabilities and existing reviews."""
    if not isinstance(signal, TIAIntakeSignal):
        raise IntakeReviewError("signal must be a TIAIntakeSignal")
    inputs = (
        (capabilities, CounterpartyCapabilityAssertion, "capabilities"),
        (counterparties, CounterpartyProfile, "counterparties"),
        (evidence_items, EvidenceItem, "evidence_items"),
        (claim_assessments, ClaimAssessment, "claim_assessments"),
        (verification_checks, VerificationCheck, "verification_checks"),
    )
    indexes = {}
    id_fields = {
        "capabilities": "assertion_id",
        "counterparties": "counterparty_id",
        "evidence_items": "evidence_id",
        "claim_assessments": "assessment_id",
        "verification_checks": "check_id",
    }
    for values, expected_type, label in inputs:
        if not isinstance(values, tuple) or any(not isinstance(item, expected_type) for item in values):
            raise IntakeReviewError(f"{label} must be a tuple of {expected_type.__name__} values")
        index = {}
        for item in values:
            key = getattr(item, id_fields[label])
            if key in index:
                raise IntakeReviewError(f"duplicate {label} reference supplied")
            index[key] = item
        indexes[label] = index

    packets = []
    for assertion_id in signal.capability_assertion_ids:
        assertion = indexes["capabilities"].get(assertion_id)
        if assertion is None:
            raise IntakeReviewError(f"capability assertion {assertion_id} was not supplied")
        if assertion.scope != signal.scope:
            raise IntakeReviewError(f"capability assertion {assertion_id} is outside the signal scope")
        if assertion.counterparty_id not in signal.counterparty_ids:
            raise IntakeReviewError(
                f"capability assertion {assertion_id} is not explicitly attached to a signal counterparty"
            )
        if not set(assertion.evidence_ids).issubset(set(signal.source_evidence_ids)):
            raise IntakeReviewError(
                f"capability assertion {assertion_id} cites evidence outside the signal source references"
            )

        gaps = []
        warnings = []
        profile = indexes["counterparties"].get(assertion.counterparty_id)
        if profile is None:
            gaps.append("counterparty_profile_missing")
        elif profile.scope != signal.scope:
            raise IntakeReviewError("counterparty profile is outside the signal scope")

        linked_evidence = []
        for evidence_id in assertion.evidence_ids:
            item = indexes["evidence_items"].get(evidence_id)
            if item is None:
                gaps.append(f"capability_evidence_missing:{evidence_id}")
                continue
            if (
                item.scope != signal.scope
                or item.subject_type != "counterparty"
                or item.subject_id != assertion.counterparty_id
                or item.claim_key != assertion.claim_key
            ):
                raise IntakeReviewError(
                    f"evidence {evidence_id} does not match the exact capability claim"
                )
            linked_evidence.append(item)
        if not linked_evidence:
            gaps.append("capability_evidence_unavailable")

        linked_assessments = []
        for assessment in indexes["claim_assessments"].values():
            if (
                assessment.scope == signal.scope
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

        linked_checks = []
        for check in indexes["verification_checks"].values():
            if (
                check.scope == signal.scope
                and check.counterparty_id == assertion.counterparty_id
                and check.criterion_key == assertion.claim_key
            ):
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

        packets.append(IntakeCapabilityReviewPacket(
            signal_id=signal.signal_id,
            capability=assertion,
            counterparty=profile,
            evidence=tuple(sorted(linked_evidence, key=lambda item: item.evidence_id)),
            claim_assessments=tuple(sorted(linked_assessments, key=lambda item: item.assessment_id)),
            verification_checks=tuple(sorted(linked_checks, key=lambda item: item.check_id)),
            gaps=tuple(sorted(set(gaps))),
            warnings=tuple(sorted(set(warnings))),
        ))

    return tuple(sorted(
        packets,
        key=lambda item: (item.capability.counterparty_id, item.capability.assertion_id),
    ))
