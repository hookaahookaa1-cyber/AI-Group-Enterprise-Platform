"""Integrated non-persistent WP-2 capability to WP-3 intake acceptance."""

import unittest

from group_foundation.models import Scope
from tia.capabilities import (
    CapabilityDimension,
    CapabilityFamily,
    CounterpartyCapabilityAssertion,
    validate_capability_assertion_references,
)
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.intake import (
    HypothesisKind,
    IntakeOriginKind,
    IntakeSignalKind,
    IntakeSignalStatus,
    SignalHypothesis,
    TIAIntakeSignal,
    transition_signal,
    validate_intake_signal_references,
)


class WP2WP3DomainIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", business_id="BUS-TIA")
        self.profile = CounterpartyProfile(
            counterparty_id="CP-001",
            scope=self.scope,
            legal_name="Pacific Marine Oils S.A.",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
            source_refs=("https://example.org/company",),
        )
        self.evidence = EvidenceItem(
            evidence_id="EV-001",
            scope=self.scope,
            subject_type="counterparty",
            subject_id="CP-001",
            claim_key="goods_supply.crude_fish_oil",
            source_url="https://example.org/company/capabilities",
            source_name="Company capability page",
            collected_at="2026-12-19T08:00:00Z",
            observation="The company states that it supplies crude fish oil.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.capability = CounterpartyCapabilityAssertion(
            assertion_id="CAPA-001",
            scope=self.scope,
            counterparty_id="CP-001",
            family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
            activity="supplies crude fish oil",
            claim_key="goods_supply.crude_fish_oil",
            source_wording="The company states that it supplies crude fish oil.",
            evidence_ids=("EV-001",),
            dimensions=(
                CapabilityDimension(
                    key="annual_output",
                    source_value="up to 12,000",
                    unit="tonnes",
                    period="per year",
                    basis="company-stated maximum",
                    location="Plant A",
                    resource_holder="CP-001",
                ),
            ),
        )

    def test_capability_evidence_flows_into_intake_without_synthetic_demand(self):
        validate_capability_assertion_references(
            self.capability, self.profile, (self.evidence,)
        )
        signal = TIAIntakeSignal(
            signal_id="SIG-001",
            scope=self.scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
            origin_reference="https://example.org/company/capabilities",
            title="Potential crude fish oil supply capability",
            statement="A public company page states that it supplies crude fish oil.",
            captured_by="interim-tia-operator",
            captured_at="2026-12-19T08:10:00Z",
            source_evidence_ids=("EV-001",),
            counterparty_ids=("CP-001",),
            capability_assertion_ids=("CAPA-001",),
            hypotheses=(
                SignalHypothesis(
                    "HYP-001",
                    HypothesisKind.BUYER_SEGMENT,
                    "Potential buyers may exist in target markets; this is an unverified hypothesis.",
                ),
            ),
        )
        validate_intake_signal_references(
            signal,
            counterparties=(self.profile,),
            capability_assertions=(self.capability,),
            evidence_items=(self.evidence,),
        )
        triaged, _ = transition_signal(
            signal,
            IntakeSignalStatus.TRIAGE,
            changed_by="interim-tia-operator",
            occurred_at="2026-12-19T08:20:00Z",
            reason="Exact scope and source provenance are present.",
        )
        researched, _ = transition_signal(
            triaged,
            IntakeSignalStatus.RESEARCH,
            changed_by="interim-tia-operator",
            occurred_at="2026-12-19T08:30:00Z",
            reason="Research may proceed without inventing buyer demand.",
        )
        reviewed, _ = transition_signal(
            researched,
            IntakeSignalStatus.EVIDENCE_REVIEW,
            changed_by="interim-tia-operator",
            occurred_at="2026-12-19T08:40:00Z",
            reason="The source claim is ready for evidence appraisal.",
            evidence_ids=("EV-001",),
        )
        parked, intent = transition_signal(
            reviewed,
            IntakeSignalStatus.PARKED,
            changed_by="interim-tia-operator",
            occurred_at="2026-12-19T08:50:00Z",
            reason="No independently supported buyer/problem context satisfies D07 entry requirements.",
        )

        self.assertEqual(parked.status, IntakeSignalStatus.PARKED)
        self.assertEqual(parked.version, 5)
        self.assertEqual(intent.from_status, IntakeSignalStatus.EVIDENCE_REVIEW)
        self.assertEqual(self.capability.assessment_state.value, "unassessed")
        self.assertFalse(hasattr(parked, "buyer_id"))
        self.assertFalse(hasattr(parked, "d07_opportunity_id"))

    def test_cross_business_record_cannot_be_joined_into_the_signal(self):
        other_scope = Scope("GRP-001", business_id="BUS-OTHER")
        wrong_signal = TIAIntakeSignal(
            signal_id="SIG-OTHER",
            scope=other_scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
            origin_reference="https://example.org/company/capabilities",
            title="Out-of-scope capability signal",
            statement="A source states a capability.",
            captured_by="interim-tia-operator",
            captured_at="2026-12-19T08:10:00Z",
            source_evidence_ids=("EV-001",),
            counterparty_ids=("CP-001",),
            capability_assertion_ids=("CAPA-001",),
        )
        with self.assertRaises(ValueError):
            validate_intake_signal_references(
                wrong_signal,
                counterparties=(self.profile,),
                capability_assertions=(self.capability,),
                evidence_items=(self.evidence,),
            )


if __name__ == "__main__":
    unittest.main()
