"""Tests for non-persistent WP-4 commercial-context domain contracts."""

import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.commercial_context import (
    CommercialParticipant,
    CommercialRelationshipAssertion,
    ConflictDisclosure,
    D05ContractReference,
    ParticipantAllocation,
    ParticipantFunction,
    RemunerationCalculationBase,
    RemunerationScenario,
    RemunerationScenarioType,
    RelationshipType,
    SupplyCommitmentPattern,
    TIACommercialContext,
    TIARoleActivity,
    TIARoleAssertion,
    TransactionStructure,
    allocations_comparable,
)


SCOPE = Scope("GRP-001", business_id="BUS-TIA")


def participant(ref, function):
    return CommercialParticipant(ref, SCOPE, function, source_refs=(f"party-role-source:{ref}",))


def context(**overrides):
    values = dict(
        context_id="CTX-001",
        scope=SCOPE,
        title="Crude fish oil cross-trade commercial context",
        participants=(
            participant("CP-SELLER", ParticipantFunction.SUPPLIER),
            participant("CP-BUYER", ParticipantFunction.BUYER),
            participant("CP-INTRODUCER", ParticipantFunction.INTRODUCER),
        ),
    )
    values.update(overrides)
    return TIACommercialContext(**values)


class CommercialContextTests(unittest.TestCase):
    def test_unknown_axes_are_explicit_and_d07_identity_is_not_duplicated(self):
        item = context()
        self.assertEqual(item.transaction_structure, TransactionStructure.UNKNOWN)
        self.assertEqual(item.supply_commitment_pattern, SupplyCommitmentPattern.UNKNOWN)
        self.assertIsNone(item.d07_link_reference)
        self.assertFalse(hasattr(item, "d07_opportunity_id"))
        self.assertFalse(hasattr(item, "opportunity_stage"))

    def test_transaction_structure_and_commitment_pattern_are_separate(self):
        item = context(
            transaction_structure=TransactionStructure.GOODS_PURCHASE_OR_RESALE,
            supply_commitment_pattern=SupplyCommitmentPattern.SPOT,
            transaction_structure_evidence_refs=("EV-TYPE-1",),
            supply_commitment_evidence_refs=("EV-PATTERN-1",),
        )
        self.assertEqual(item.transaction_structure, TransactionStructure.GOODS_PURCHASE_OR_RESALE)
        self.assertEqual(item.supply_commitment_pattern, SupplyCommitmentPattern.SPOT)

    def test_directional_relationship_requires_context_participants_and_evidence(self):
        relation = CommercialRelationshipAssertion(
            relationship_id="REL-001",
            scope=SCOPE,
            from_participant_ref="CP-SELLER",
            to_participant_ref="CP-BUYER",
            relationship_type=RelationshipType.SELLS_TO,
            source_wording="The supplier states that it sells to the named buyer.",
            evidence_refs=("EV-001",),
            observed_at="2026-12-19T09:00:00Z",
        )
        item = context(relationships=(relation,))
        self.assertEqual(item.relationships[0].from_participant_ref, "CP-SELLER")
        with self.assertRaises(ValueError):
            context(
                relationships=(relation,),
                participants=(participant("CP-SELLER", ParticipantFunction.SUPPLIER),),
            )

    def test_relationship_cannot_be_self_referential_or_unsourced(self):
        with self.assertRaises(ValueError):
            CommercialRelationshipAssertion(
                relationship_id="REL-1", scope=SCOPE, from_participant_ref="CP-SELLER",
                to_participant_ref="CP-SELLER", relationship_type=RelationshipType.SELLS_TO,
                source_wording="Self relation.", evidence_refs=("EV-1",),
                observed_at="2026-12-19T09:00:00Z",
            )
        with self.assertRaises(ValueError):
            CommercialRelationshipAssertion(
                relationship_id="REL-1", scope=SCOPE, from_participant_ref="CP-SELLER",
                to_participant_ref="CP-BUYER", relationship_type=RelationshipType.SELLS_TO,
                source_wording="No evidence.", evidence_refs=(),
                observed_at="2026-12-19T09:00:00Z",
            )

    def test_tia_role_is_operational_and_no_representation_is_explicit(self):
        no_rep = TIARoleAssertion(
            role_assertion_id="ROLE-001", scope=SCOPE,
            activity=TIARoleActivity.NO_REPRESENTATION_CLAIMED,
        )
        role = TIARoleAssertion(
            role_assertion_id="ROLE-002", scope=SCOPE,
            activity=TIARoleActivity.INFORMATION_PROVIDER,
            served_party_ref="CP-BUYER",
            source_ref="internal-scope-note:SN-001",
        )
        item = context(tia_roles=(no_rep, role))
        self.assertEqual(len(item.tia_roles), 2)
        self.assertFalse(hasattr(role, "can_negotiate"))
        with self.assertRaises(ValueError):
            TIARoleAssertion(
                role_assertion_id="ROLE-003", scope=SCOPE,
                activity=TIARoleActivity.NO_REPRESENTATION_CLAIMED,
                served_party_ref="CP-BUYER",
            )

    def test_d05_reference_is_not_a_tia_legal_right_master(self):
        reference = D05ContractReference(
            reference_id="D05REF-001",
            scope=SCOPE,
            d05_contract_record_ref="D05-CONTRACT-123",
            d05_contract_version=2,
            clause_evidence_refs=("D05-CLAUSE-EV-1",),
            holder_party_ref="CP-BUYER",
            grantor_party_ref="CP-SELLER",
            activity="supply under the referenced agreement",
            territory="Peru",
            term="2026-01-01 through 2026-12-31",
            restrictions=("Subject to D05 interpretation and approval.",),
        )
        item = context(contractual_right_references=(reference,))
        self.assertEqual(item.contractual_right_references[0].d05_contract_record_ref, "D05-CONTRACT-123")
        self.assertFalse(hasattr(reference, "enforceable"))
        with self.assertRaises(ValueError):
            D05ContractReference(
                reference_id="D05REF-2", scope=SCOPE,
                d05_contract_record_ref="D05-CONTRACT-123", d05_contract_version=0,
                clause_evidence_refs=("EV-1",), holder_party_ref="CP-BUYER",
                grantor_party_ref="CP-SELLER", activity="supply",
            )

    def test_remuneration_scenario_has_no_default_rate_or_actual_state(self):
        scenario = RemunerationScenario(
            scenario_id="REM-001",
            scope=SCOPE,
            scenario_type=RemunerationScenarioType.REFERRAL_FEE,
            calculation_base=RemunerationCalculationBase.PER_MILESTONE,
            payer_party_ref="CP-SELLER",
            payee_party_ref="CP-INTRODUCER",
            assumptions=("Illustrative only; subject to separate D05/D06 approvals.",),
        )
        item = context(remuneration_scenarios=(scenario,))
        self.assertIsNone(item.remuneration_scenarios[0].proposed_rate_text)
        self.assertIsNone(item.remuneration_scenarios[0].proposed_amount)
        self.assertFalse(hasattr(scenario, "payable"))
        self.assertFalse(hasattr(scenario, "invoice_id"))

    def test_amount_requires_currency_and_rate_requires_calculation_base(self):
        with self.assertRaises(ValueError):
            RemunerationScenario(
                scenario_id="REM-2", scope=SCOPE,
                scenario_type=RemunerationScenarioType.FIXED_SERVICE_FEE,
                calculation_base=RemunerationCalculationBase.FIXED_AMOUNT,
                proposed_amount=Decimal("1000"),
                assumptions=("Illustrative.",),
            )
        with self.assertRaises(ValueError):
            RemunerationScenario(
                scenario_id="REM-3", scope=SCOPE,
                scenario_type=RemunerationScenarioType.SUCCESS_FEE,
                calculation_base=RemunerationCalculationBase.UNKNOWN,
                proposed_rate_text="5%",
                assumptions=("Illustrative.",),
            )

    def test_non_finite_amount_is_rejected(self):
        with self.assertRaises(ValueError):
            RemunerationScenario(
                scenario_id="REM-4", scope=SCOPE,
                scenario_type=RemunerationScenarioType.FIXED_SERVICE_FEE,
                calculation_base=RemunerationCalculationBase.FIXED_AMOUNT,
                proposed_amount=Decimal("NaN"), currency="USD",
                assumptions=("Illustrative.",),
            )

    def test_conflict_disclosure_is_factual_and_scoped(self):
        disclosure = ConflictDisclosure(
            disclosure_id="CONFLICT-001",
            scope=SCOPE,
            context_ref="CTX-001",
            participant_refs=("CP-BUYER", "CP-SELLER"),
            parties_served_refs=("CP-BUYER",),
            description="A potential dual-interest was disclosed for review.",
            disclosed_by="interim-tia-operator",
            disclosed_at="2026-12-19T09:00:00Z",
            restrictions=("No affected external activity pending review.",),
        )
        item = context(conflict_disclosures=(disclosure,))
        self.assertEqual(item.conflict_disclosures[0].participant_refs, ("CP-BUYER", "CP-SELLER"))
        self.assertFalse(hasattr(disclosure, "legally_cleared"))

    def test_allocations_are_preserved_and_only_comparable_when_all_axes_match(self):
        left = ParticipantAllocation(
            allocation_id="ALLOC-1", scope=SCOPE, participant_ref="CP-SELLER",
            product_service_ref="product:crude-fish-oil", quantity_source_value="1,000",
            unit="tonnes", period="per shipment", product_grade="crude fish oil",
            site_or_route="Callao to Shanghai", currency="USD", price_source_value="1,200",
            price_basis="per tonne", delivery_basis="CIF Shanghai", evidence_refs=("EV-ALLOC-1",),
        )
        right = ParticipantAllocation(
            allocation_id="ALLOC-2", scope=SCOPE, participant_ref="CP-SELLER",
            product_service_ref="product:crude-fish-oil", quantity_source_value="500",
            unit="tonnes", period="per shipment", product_grade="crude fish oil",
            site_or_route="Callao to Shanghai", currency="USD", price_source_value="1,250",
            price_basis="per tonne", delivery_basis="CIF Shanghai", evidence_refs=("EV-ALLOC-2",),
        )
        different_period = ParticipantAllocation(
            allocation_id="ALLOC-3", scope=SCOPE, participant_ref="CP-SELLER",
            product_service_ref="product:crude-fish-oil", quantity_source_value="500",
            unit="tonnes", period="per year", product_grade="crude fish oil",
            site_or_route="Callao to Shanghai", currency="USD", price_source_value="1,250",
            price_basis="per tonne", delivery_basis="CIF Shanghai", evidence_refs=("EV-ALLOC-3",),
        )
        self.assertTrue(allocations_comparable(left, right))
        self.assertFalse(allocations_comparable(left, different_period))

    def test_context_rejects_cross_scope_children_and_unknown_participants(self):
        wrong_scope = Scope("GRP-001", business_id="BUS-OTHER")
        party = CommercialParticipant(
            "CP-X", wrong_scope, ParticipantFunction.SUPPLIER, source_refs=("role-source:CP-X",)
        )
        with self.assertRaises(ValueError):
            context(participants=(party,))
        relation = CommercialRelationshipAssertion(
            relationship_id="REL-2", scope=SCOPE,
            from_participant_ref="CP-UNKNOWN", to_participant_ref="CP-BUYER",
            relationship_type=RelationshipType.SELLS_TO,
            source_wording="Source statement.", evidence_refs=("EV-1",),
            observed_at="2026-12-19T09:00:00Z",
        )
        with self.assertRaises(ValueError):
            context(relationships=(relation,))


    def test_known_transaction_axes_require_evidence_references(self):
        with self.assertRaises(ValueError):
            context(transaction_structure=TransactionStructure.SOURCING_SERVICE)
        with self.assertRaises(ValueError):
            context(supply_commitment_pattern=SupplyCommitmentPattern.RECURRING)

    def test_operational_tia_role_requires_source_and_served_party(self):
        with self.assertRaises(ValueError):
            TIARoleAssertion(
                role_assertion_id="ROLE-004", scope=SCOPE,
                activity=TIARoleActivity.SOURCING_COORDINATOR,
                served_party_ref="CP-BUYER",
            )

    def test_allocation_source_values_require_evidence(self):
        with self.assertRaises(ValueError):
            ParticipantAllocation(
                allocation_id="ALLOC-4", scope=SCOPE, participant_ref="CP-SELLER",
                quantity_source_value="100", unit="tonnes",
            )

    def test_amount_requires_explicit_calculation_base(self):
        with self.assertRaises(ValueError):
            RemunerationScenario(
                scenario_id="REM-5", scope=SCOPE,
                scenario_type=RemunerationScenarioType.FIXED_SERVICE_FEE,
                calculation_base=RemunerationCalculationBase.UNKNOWN,
                proposed_amount=Decimal("1000"), currency="USD",
                assumptions=("Illustrative.",),
            )


if __name__ == "__main__":
    unittest.main()
