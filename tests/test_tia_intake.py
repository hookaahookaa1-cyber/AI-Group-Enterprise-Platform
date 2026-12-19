"""Focused tests for the non-persistent WP-3 intake domain slice."""

import unittest
from dataclasses import replace

from group_foundation.models import Scope
from tia.capabilities import GeographyPrecision
from tia.intake import (
    HypothesisKind,
    IntakeGeography,
    IntakeOriginKind,
    IntakeSignalKind,
    IntakeSignalStatus,
    IntakeTransitionError,
    IntakeTransitionIntent,
    SignalHypothesis,
    TIAIntakeSignal,
    transition_signal,
    IntakeReferenceError,
    validate_intake_signal_references,
)
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.capabilities import CapabilityFamily, CounterpartyCapabilityAssertion


def signal(**overrides):
    values = dict(
        signal_id="SIG-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://example.org/terminal-services",
        title="Potential port handling capability",
        statement="A public source states that the operator provides bulk cargo handling.",
        captured_by="interim-tia-operator",
        captured_at="2026-12-19T08:00:00Z",
        source_evidence_ids=("EV-001",),
        counterparty_ids=("CP-001",),
        geography=IntakeGeography("Peru", GeographyPrecision.COUNTRY),
        hypotheses=(
            SignalHypothesis(
                "HYP-001",
                HypothesisKind.BUYER_SEGMENT,
                "Potential demand may exist among regional importers; unverified hypothesis.",
            ),
        ),
    )
    values.update(overrides)
    return TIAIntakeSignal(**values)


class IntakeSignalModelTests(unittest.TestCase):
    def test_signal_is_a_research_lead_with_explicit_hypothesis(self):
        item = signal()
        self.assertEqual(item.status, IntakeSignalStatus.RECEIVED)
        self.assertEqual(item.hypotheses[0].kind, HypothesisKind.BUYER_SEGMENT)
        self.assertEqual(item.source_evidence_ids, ("EV-001",))
        self.assertFalse(hasattr(item, "buyer_id"))
        self.assertFalse(hasattr(item, "d07_opportunity_id"))

    def test_external_source_requires_evidence_reference(self):
        with self.assertRaises(ValueError):
            signal(source_evidence_ids=())

    def test_direct_counterparty_origin_requires_counterparty_identity(self):
        with self.assertRaises(ValueError):
            signal(origin_kind=IntakeOriginKind.DIRECT_COUNTERPARTY, counterparty_ids=())

    def test_hypothesis_evidence_must_be_in_signal_source_evidence(self):
        hypothesis = SignalHypothesis(
            "HYP-DETACHED", HypothesisKind.DEMAND,
            "Unverified demand hypothesis.", evidence_ids=("EV-OTHER",),
        )
        with self.assertRaises(ValueError):
            signal(hypotheses=(hypothesis,))

    def test_internal_research_may_be_recorded_without_external_source_evidence(self):
        item = signal(
            origin_kind=IntakeOriginKind.INTERNAL_RESEARCH,
            origin_reference="research-note:RN-001",
            source_evidence_ids=(),
        )
        self.assertEqual(item.source_evidence_ids, ())

    def test_exact_business_scope_is_required(self):
        with self.assertRaises(ValueError):
            signal(scope=Scope("GRP-001"))

    def test_duplicate_hypothesis_ids_are_rejected(self):
        hypothesis = SignalHypothesis("HYP-1", HypothesisKind.DEMAND, "Possible demand.")
        with self.assertRaises(ValueError):
            signal(hypotheses=(hypothesis, hypothesis))

    def test_unknown_geography_does_not_invent_a_value(self):
        item = signal(geography=IntakeGeography(None, GeographyPrecision.UNKNOWN))
        self.assertIsNone(item.geography.value)

    def test_capture_time_requires_timezone_offset(self):
        with self.assertRaises(ValueError):
            signal(captured_at="2026-12-19T08:00:00")


class IntakeLifecycleTests(unittest.TestCase):
    def test_valid_triage_research_and_evidence_review_transitions(self):
        initial = signal()
        triaged, triage_intent = transition_signal(
            initial, IntakeSignalStatus.TRIAGE,
            changed_by="interim-tia-operator",
            occurred_at="2026-12-19T08:10:00Z",
            reason="Signal passed basic scope and source triage.",
        )
        researched, research_intent = transition_signal(
            triaged, IntakeSignalStatus.RESEARCH,
            changed_by="interim-tia-operator",
            occurred_at="2026-12-19T08:20:00Z",
            reason="A bounded research question and evidence plan are recorded.",
        )
        reviewed, review_intent = transition_signal(
            researched, IntakeSignalStatus.EVIDENCE_REVIEW,
            changed_by="interim-tia-operator",
            occurred_at="2026-12-19T08:30:00Z",
            reason="Source observations are ready for claim appraisal.",
            evidence_ids=("EV-001",),
        )
        self.assertEqual(reviewed.status, IntakeSignalStatus.EVIDENCE_REVIEW)
        self.assertEqual(reviewed.version, 4)
        self.assertEqual(triage_intent.next_version, 2)
        self.assertEqual(research_intent.prior_version, 2)
        self.assertEqual(review_intent.evidence_ids, ("EV-001",))
        self.assertEqual(initial.status, IntakeSignalStatus.RECEIVED)
        self.assertEqual(initial.version, 1)

    def test_evidence_review_cannot_start_without_evidence(self):
        with self.assertRaises(IntakeTransitionError):
            transition_signal(
                signal(status=IntakeSignalStatus.RESEARCH),
                IntakeSignalStatus.EVIDENCE_REVIEW,
                changed_by="operator",
                occurred_at="2026-12-19T08:30:00Z",
                reason="Review requested.",
            )

    def test_d07_handoff_requires_evidence_and_prepared_reference(self):
        current = signal(status=IntakeSignalStatus.EVIDENCE_REVIEW)
        with self.assertRaises(IntakeTransitionError):
            transition_signal(
                current,
                IntakeSignalStatus.READY_FOR_D07_REVIEW,
                changed_by="operator",
                occurred_at="2026-12-19T08:40:00Z",
                reason="Prepare D07 hand-off.",
                evidence_ids=("EV-001",),
            )
        updated, intent = transition_signal(
            current,
            IntakeSignalStatus.READY_FOR_D07_REVIEW,
            changed_by="operator",
            occurred_at="2026-12-19T08:40:00Z",
            reason="Prepare D07 hand-off for review; no opportunity is created.",
            evidence_ids=("EV-001",),
            handoff_reference="handoff-package:HP-001",
        )
        self.assertEqual(updated.status, IntakeSignalStatus.READY_FOR_D07_REVIEW)
        self.assertEqual(intent.handoff_reference, "handoff-package:HP-001")
        self.assertFalse(hasattr(updated, "d07_opportunity_id"))

    def test_rejected_signal_cannot_be_reopened_through_ordinary_transition(self):
        rejected, _ = transition_signal(
            signal(status=IntakeSignalStatus.TRIAGE),
            IntakeSignalStatus.REJECTED,
            changed_by="operator",
            occurred_at="2026-12-19T08:50:00Z",
            reason="Out of scope for TIA research.",
        )
        with self.assertRaises(IntakeTransitionError):
            transition_signal(
                rejected,
                IntakeSignalStatus.TRIAGE,
                changed_by="operator",
                occurred_at="2026-12-19T09:00:00Z",
                reason="Try again.",
            )

    def test_transition_requires_reason_actor_and_offset_timestamp(self):
        with self.assertRaises(IntakeTransitionError):
            transition_signal(
                signal(),
                IntakeSignalStatus.TRIAGE,
                changed_by="",
                occurred_at="2026-12-19T08:10:00Z",
                reason="Reason.",
            )
        with self.assertRaises(IntakeTransitionError):
            transition_signal(
                signal(),
                IntakeSignalStatus.TRIAGE,
                changed_by="operator",
                occurred_at="2026-12-19T08:10:00",
                reason="Reason.",
            )

    def test_transition_intent_cannot_bypass_lifecycle_or_handoff_guards(self):
        with self.assertRaises(ValueError):
            IntakeTransitionIntent(
                signal_id="SIG-001", prior_version=1, next_version=2,
                from_status=IntakeSignalStatus.REJECTED,
                to_status=IntakeSignalStatus.TRIAGE,
                changed_by="operator", occurred_at="2026-12-19T09:00:00Z",
                reason="Attempt invalid reopen.",
            )
        with self.assertRaises(ValueError):
            IntakeTransitionIntent(
                signal_id="SIG-001", prior_version=1, next_version=2,
                from_status=IntakeSignalStatus.EVIDENCE_REVIEW,
                to_status=IntakeSignalStatus.READY_FOR_D07_REVIEW,
                changed_by="operator", occurred_at="2026-12-19T09:00:00Z",
                reason="Attempt handoff without evidence.",
            )

    def test_transition_intent_is_not_a_durable_audit_receipt(self):
        _, intent = transition_signal(
            signal(),
            IntakeSignalStatus.TRIAGE,
            changed_by="operator",
            occurred_at="2026-12-19T08:10:00Z",
            reason="Triage.",
        )
        self.assertEqual(intent.signal_id, "SIG-001")
        self.assertFalse(hasattr(intent, "audit_receipt"))
        self.assertFalse(hasattr(intent, "committed_at"))


def linked_counterparty(scope=None, counterparty_id="CP-001"):
    return CounterpartyProfile(
        counterparty_id=counterparty_id,
        scope=scope or Scope("GRP-001", business_id="BUS-TIA"),
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER,),
        source_refs=("https://example.org/company",),
    )


def linked_evidence(scope=None):
    return EvidenceItem(
        evidence_id="EV-001",
        scope=scope or Scope("GRP-001", business_id="BUS-TIA"),
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="goods_supply.crude_fish_oil",
        source_url="https://example.org/company/capabilities",
        source_name="Company capability page",
        collected_at="2026-12-19T08:00:00Z",
        observation="The page states that the company supplies crude fish oil.",
        polarity=EvidencePolarity.SUPPORTS,
    )


def linked_capability(scope=None, counterparty_id="CP-001"):
    return CounterpartyCapabilityAssertion(
        assertion_id="CAPA-001",
        scope=scope or Scope("GRP-001", business_id="BUS-TIA"),
        counterparty_id=counterparty_id,
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies crude fish oil",
        claim_key="goods_supply.crude_fish_oil",
        source_wording="The company states that it supplies crude fish oil.",
        evidence_ids=("EV-001",),
    )


class IntakeReferenceValidationTests(unittest.TestCase):
    def test_signal_references_resolve_within_exact_business_scope(self):
        validate_intake_signal_references(
            signal(),
            counterparties=(linked_counterparty(),),
            capability_assertions=(),
            evidence_items=(linked_evidence(),),
        )

    def test_missing_or_cross_business_counterparty_is_rejected(self):
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                signal(), counterparties=(), capability_assertions=(),
                evidence_items=(linked_evidence(),),
            )
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                signal(),
                counterparties=(linked_counterparty(
                    scope=Scope("GRP-001", business_id="BUS-OTHER"),
                ),),
                capability_assertions=(),
                evidence_items=(linked_evidence(),),
            )

    def test_direct_counterparty_evidence_must_match_a_signal_counterparty(self):
        direct = signal(origin_kind=IntakeOriginKind.DIRECT_COUNTERPARTY)
        mismatched = replace(linked_evidence(), subject_id="CP-OTHER")
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                direct, counterparties=(linked_counterparty(),),
                capability_assertions=(), evidence_items=(mismatched,),
            )

    def test_cross_business_source_evidence_is_rejected(self):
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                signal(),
                counterparties=(linked_counterparty(),),
                capability_assertions=(),
                evidence_items=(linked_evidence(
                    scope=Scope("GRP-001", business_id="BUS-OTHER"),
                ),),
            )

    def test_capability_reference_must_match_scope_and_signal_counterparty(self):
        linked_signal = signal(capability_assertion_ids=("CAPA-001",))
        validate_intake_signal_references(
            linked_signal,
            counterparties=(linked_counterparty(),),
            capability_assertions=(linked_capability(),),
            evidence_items=(linked_evidence(),),
        )
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                linked_signal,
                counterparties=(linked_counterparty(),),
                capability_assertions=(linked_capability(
                    scope=Scope("GRP-001", business_id="BUS-OTHER"),
                ),),
                evidence_items=(linked_evidence(),),
            )
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                linked_signal,
                counterparties=(linked_counterparty(),),
                capability_assertions=(linked_capability(counterparty_id="CP-OTHER"),),
                evidence_items=(linked_evidence(),),
            )

    def test_capability_assertion_requires_its_exact_evidence_in_signal(self):
        linked_signal = signal(capability_assertion_ids=("CAPA-001",))
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                linked_signal,
                counterparties=(linked_counterparty(),),
                capability_assertions=(linked_capability(),),
                evidence_items=(),
            )
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                signal(capability_assertion_ids=("CAPA-001",), source_evidence_ids=("EV-OTHER",)),
                counterparties=(linked_counterparty(),),
                capability_assertions=(linked_capability(),),
                evidence_items=(linked_evidence(),),
            )

    def test_missing_capability_reference_is_rejected(self):
        with self.assertRaises(IntakeReferenceError):
            validate_intake_signal_references(
                signal(capability_assertion_ids=("CAPA-MISSING",)),
                counterparties=(linked_counterparty(),),
                capability_assertions=(),
                evidence_items=(linked_evidence(),),
            )


if __name__ == "__main__":
    unittest.main()
