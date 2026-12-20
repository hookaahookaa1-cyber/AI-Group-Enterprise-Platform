"""Focused tests for the non-persistent WP-1 Product/Service domain slice."""

import unittest

from group_foundation.models import Scope
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.intake.models import IntakeOriginKind, IntakeSignalKind, TIAIntakeSignal
from tia.companies import CounterpartyProfile, CounterpartyRole, CounterpartyStatus
from tia.evidence.models import ClaimAssessment, EvidenceClassification, EvidenceItem, EvidencePolarity
from tia.verification.models import VerificationCheck, VerificationOutcome
from tia.discovery.models import CandidateSeed, DiscoveryCandidate, DiscoveryCandidateStatus
from tia.capabilities import (
    CapabilityAssessmentState,
    CapabilityFamily,
    CounterpartyCapabilityAssertion,
)
from tia.products import (
    IntakeProductCapabilityPacket,
    build_intake_product_capability_packets,
    ProductServiceAlias,
    ProductServiceAliasMatchState,
    ProductServiceClassification,
    ProductServiceClassificationState,
    ProductServiceIdentity,
    ProductServiceKind,
    ProductServiceLifecycleState,
    ProductServiceMatchBasis,
    ProductServiceReferenceError,
    SpecificationAttribute,
    SpecificationRevision,
    SpecificationValueState,
    validate_product_service_references,
    find_exact_product_service_candidates,
    find_capabilities_for_product_service,
    discover_product_capability_candidates,
    discover_trade_request_capabilities,
    build_counterparty_review_packets,
    build_trade_request_review_packets,
    build_product_discovery_lead_packets,
    build_product_discovery_counterparty_review_packets,
)


SCOPE = Scope("GRP-001", business_id="BUS-TIA")


def identity(**overrides):
    values = dict(
        product_service_id="PS-001",
        scope=SCOPE,
        kind=ProductServiceKind.COMMODITY,
        canonical_name="Thermal Coal",
        source_refs=("owner-supplied:pilot-brief",),
        created_by="EMP-001",
        created_at="2026-12-20T10:00:00Z",
    )
    values.update(overrides)
    return ProductServiceIdentity(**values)


def alias(**overrides):
    values = dict(
        alias_id="PSA-001",
        product_service_id="PS-001",
        scope=SCOPE,
        observed_text="steam coal",
        source_ref="research-note:RN-001",
        evidence_refs=("EV-001",),
        observed_at="2026-12-20T10:05:00Z",
    )
    values.update(overrides)
    return ProductServiceAlias(**values)


def classification(**overrides):
    values = dict(
        assertion_id="PSC-001",
        product_service_id="PS-001",
        scope=SCOPE,
        state=ProductServiceClassificationState.ACCEPTED,
        taxonomy_id="taxonomy:example",
        taxonomy_version="v1",
        code="TC-001",
        label="Thermal coal",
        source_ref="source:classification-record",
        evidence_refs=("EV-002",),
        assessed_by="EMP-001",
        assessed_at="2026-12-20T10:10:00Z",
    )
    values.update(overrides)
    return ProductServiceClassification(**values)


def specification(**overrides):
    values = dict(
        specification_id="SPEC-001",
        revision=1,
        product_service_id="PS-001",
        scope=SCOPE,
        grade="UNKNOWN",
        form=None,
        intended_use=None,
        attributes=(
            SpecificationAttribute(
                key="total_moisture",
                value_state=SpecificationValueState.UNKNOWN,
            ),
        ),
        source_refs=("owner-supplied:pilot-brief",),
        recorded_at="2026-12-20T10:15:00Z",
    )
    values.update(overrides)
    return SpecificationRevision(**values)


class ProductServiceIdentityTests(unittest.TestCase):
    def test_identity_has_exact_scope_and_internal_kind(self):
        item = identity()
        self.assertEqual(item.scope, SCOPE)
        self.assertEqual(item.kind, ProductServiceKind.COMMODITY)
        self.assertEqual(item.canonical_name, "Thermal Coal")

    def test_identity_rejects_missing_business_scope(self):
        with self.assertRaises(ValueError):
            identity(scope=Scope("GRP-001"))

    def test_identity_requires_source_and_offset_timestamp(self):
        with self.assertRaises(ValueError):
            identity(source_refs=())
        with self.assertRaises(ValueError):
            identity(created_at="2026-12-20T10:00:00")

    def test_replaced_identity_requires_explicit_different_replacement(self):
        with self.assertRaises(ValueError):
            identity(lifecycle_state=ProductServiceLifecycleState.REPLACED)
        with self.assertRaises(ValueError):
            identity(
                lifecycle_state=ProductServiceLifecycleState.REPLACED,
                replacement_product_service_id="PS-001",
            )
        self.assertEqual(
            identity(
                lifecycle_state=ProductServiceLifecycleState.REPLACED,
                replacement_product_service_id="PS-002",
            ).replacement_product_service_id,
            "PS-002",
        )

    def test_same_name_in_different_businesses_remains_separate_by_scope(self):
        left = identity()
        right = identity(
            product_service_id="PS-OTHER",
            scope=Scope("GRP-001", business_id="BUS-OTHER"),
        )
        self.assertNotEqual(left.scope, right.scope)
        self.assertNotEqual(left.product_service_id, right.product_service_id)


class ProductServiceAliasTests(unittest.TestCase):
    def test_alias_preserves_exact_observed_text_and_defaults_unreviewed(self):
        item = alias(observed_text=" Steam-Coal ")
        self.assertEqual(item.observed_text, " Steam-Coal ")
        self.assertEqual(item.match_state, ProductServiceAliasMatchState.UNREVIEWED)

    def test_confirmed_alias_requires_reviewer_and_time(self):
        with self.assertRaises(ValueError):
            alias(match_state=ProductServiceAliasMatchState.CONFIRMED)
        item = alias(
            match_state=ProductServiceAliasMatchState.CONFIRMED,
            reviewed_by="EMP-001",
            reviewed_at="2026-12-20T10:20:00Z",
        )
        self.assertEqual(item.match_state, ProductServiceAliasMatchState.CONFIRMED)

    def test_ambiguous_alias_is_not_auto_confirmed(self):
        item = alias(
            match_state=ProductServiceAliasMatchState.AMBIGUOUS,
            reviewed_by="EMP-001",
            reviewed_at="2026-12-20T10:20:00Z",
        )
        self.assertEqual(item.match_state, ProductServiceAliasMatchState.AMBIGUOUS)

    def test_alias_requires_source_evidence(self):
        with self.assertRaises(ValueError):
            alias(evidence_refs=())


class ProductServiceClassificationTests(unittest.TestCase):
    def test_unknown_classification_carries_no_guessed_code(self):
        item = classification(
            state=ProductServiceClassificationState.UNKNOWN,
            taxonomy_id=None,
            taxonomy_version=None,
            code=None,
            label=None,
            source_ref=None,
            evidence_refs=(),
            assessed_by=None,
            assessed_at=None,
        )
        self.assertIsNone(item.code)
        with self.assertRaises(ValueError):
            classification(
                state=ProductServiceClassificationState.UNKNOWN,
                code="guessed-code",
            )

    def test_accepted_classification_requires_source_evidence_and_assessor(self):
        with self.assertRaises(ValueError):
            classification(evidence_refs=())
        with self.assertRaises(ValueError):
            classification(assessed_by=None)
        item = classification()
        self.assertEqual(item.state, ProductServiceClassificationState.ACCEPTED)

    def test_unassessed_classification_does_not_assert_code(self):
        with self.assertRaises(ValueError):
            classification(
                state=ProductServiceClassificationState.UNASSESSED,
                code="unreviewed-code",
            )


class SpecificationRevisionTests(unittest.TestCase):
    def test_unknown_attribute_is_not_filled_with_zero_or_inferred_unit(self):
        item = specification()
        attribute = item.attributes[0]
        self.assertEqual(attribute.value_state, SpecificationValueState.UNKNOWN)
        self.assertIsNone(attribute.source_value)
        self.assertIsNone(attribute.unit)

    def test_source_stated_attribute_requires_evidence(self):
        with self.assertRaises(ValueError):
            SpecificationAttribute(
                key="ffa",
                value_state=SpecificationValueState.SOURCE_STATED,
                source_value="5",
                unit="percent",
            )
        item = SpecificationAttribute(
            key="ffa",
            value_state=SpecificationValueState.SOURCE_STATED,
            source_value="5",
            unit="percent",
            method="supplier specification",
            evidence_refs=("EV-003",),
        )
        self.assertEqual(item.source_value, "5")

    def test_non_source_stated_attribute_cannot_carry_inferred_values(self):
        with self.assertRaises(ValueError):
            SpecificationAttribute(
                key="ffa",
                value_state=SpecificationValueState.NOT_PROVIDED,
                source_value="5",
            )

    def test_attribute_keys_are_unique_and_revision_is_versioned(self):
        attribute = SpecificationAttribute(
            key="ffa",
            value_state=SpecificationValueState.UNKNOWN,
        )
        with self.assertRaises(ValueError):
            specification(attributes=(attribute, attribute))
        with self.assertRaises(ValueError):
            specification(revision=2, supersedes_revision=2)
        self.assertEqual(specification(revision=2, supersedes_revision=1).revision, 2)


class ProductServiceReferenceValidationTests(unittest.TestCase):
    def test_matching_alias_classification_and_specification_are_accepted(self):
        validate_product_service_references(
            identity(),
            aliases=(alias(),),
            classifications=(classification(),),
            specifications=(specification(),),
        )

    def test_cross_business_reference_is_rejected(self):
        with self.assertRaises(ProductServiceReferenceError):
            validate_product_service_references(
                identity(),
                aliases=(alias(scope=Scope("GRP-001", business_id="BUS-OTHER")),),
            )

    def test_wrong_identity_reference_is_rejected(self):
        with self.assertRaises(ProductServiceReferenceError):
            validate_product_service_references(
                identity(),
                specifications=(specification(product_service_id="PS-OTHER"),),
            )

    def test_duplicate_alias_identifiers_are_rejected(self):
        with self.assertRaises(ProductServiceReferenceError):
            validate_product_service_references(
                identity(),
                aliases=(alias(), alias()),
            )


class ProductServiceCandidateMatchingTests(unittest.TestCase):
    def test_exact_canonical_match_is_case_and_whitespace_insensitive(self):
        candidates = find_exact_product_service_candidates(
            "  THERMAL   COAL ",
            scope=SCOPE,
            identities=(identity(),),
        )
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].basis, ProductServiceMatchBasis.CANONICAL_NAME)
        self.assertEqual(candidates[0].product_service_id, "PS-001")

    def test_only_confirmed_alias_is_a_candidate(self):
        unreviewed = alias()
        confirmed = alias(
            alias_id="PSA-002",
            match_state=ProductServiceAliasMatchState.CONFIRMED,
            reviewed_by="EMP-001",
            reviewed_at="2026-12-20T10:20:00Z",
        )
        self.assertEqual(
            find_exact_product_service_candidates(
                "steam coal", scope=SCOPE, identities=(identity(),), aliases=(unreviewed,)
            ),
            (),
        )
        result = find_exact_product_service_candidates(
            "steam coal", scope=SCOPE, identities=(identity(),), aliases=(confirmed,)
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].basis, ProductServiceMatchBasis.CONFIRMED_ALIAS)

    def test_ambiguous_alias_never_becomes_candidate(self):
        ambiguous = alias(
            match_state=ProductServiceAliasMatchState.AMBIGUOUS,
            reviewed_by="EMP-001",
            reviewed_at="2026-12-20T10:20:00Z",
        )
        self.assertEqual(
            find_exact_product_service_candidates(
                "steam coal", scope=SCOPE, identities=(identity(),), aliases=(ambiguous,)
            ),
            (),
        )

    def test_punctuation_and_fuzzy_variants_are_not_matched(self):
        self.assertEqual(
            find_exact_product_service_candidates(
                "steam-coal", scope=SCOPE, identities=(identity(canonical_name="steam coal"),)
            ),
            (),
        )
        self.assertEqual(
            find_exact_product_service_candidates(
                "therm coal", scope=SCOPE, identities=(identity(),)
            ),
            (),
        )

    def test_deprecated_or_replaced_identity_is_not_candidate(self):
        deprecated = identity(lifecycle_state=ProductServiceLifecycleState.DEPRECATED)
        self.assertEqual(
            find_exact_product_service_candidates("Thermal Coal", scope=SCOPE, identities=(deprecated,)),
            (),
        )

    def test_cross_scope_candidates_are_rejected(self):
        other_scope_identity = identity(scope=Scope("GRP-001", business_id="BUS-OTHER"))
        with self.assertRaises(ProductServiceReferenceError):
            find_exact_product_service_candidates(
                "Thermal Coal", scope=SCOPE, identities=(other_scope_identity,)
            )

    def test_duplicate_identity_ids_are_rejected(self):
        with self.assertRaises(ProductServiceReferenceError):
            find_exact_product_service_candidates(
                "Thermal Coal", scope=SCOPE, identities=(identity(), identity())
            )


def capability_assertion(**overrides):
    values = dict(
        assertion_id="CAPA-001",
        scope=SCOPE,
        counterparty_id="CP-001",
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies thermal coal",
        claim_key="goods_supply.thermal_coal",
        source_wording="The company states it supplies thermal coal.",
        evidence_ids=("EV-001",),
        product_service_ref="PS-001",
        assessment_state=CapabilityAssessmentState.UNASSESSED,
    )
    values.update(overrides)
    return CounterpartyCapabilityAssertion(**values)


class ProductCapabilityLinkageTests(unittest.TestCase):
    def test_returns_only_explicitly_linked_capability_assertions(self):
        linked = capability_assertion()
        unrelated = capability_assertion(
            assertion_id="CAPA-002",
            product_service_ref="PS-OTHER",
        )
        result = find_capabilities_for_product_service(
            identity(), capabilities=(unrelated, linked)
        )
        self.assertEqual(result, (linked,))

    def test_linkage_preserves_unassessed_state_and_evidence(self):
        item = capability_assertion()
        result = find_capabilities_for_product_service(identity(), capabilities=(item,))
        self.assertEqual(result[0].assessment_state, CapabilityAssessmentState.UNASSESSED)
        self.assertEqual(result[0].evidence_ids, ("EV-001",))
        self.assertEqual(result[0].counterparty_id, "CP-001")

    def test_no_product_reference_is_not_an_implicit_match(self):
        item = capability_assertion(product_service_ref=None)
        self.assertEqual(
            find_capabilities_for_product_service(identity(), capabilities=(item,)),
            (),
        )

    def test_cross_business_capability_input_is_rejected(self):
        item = capability_assertion(scope=Scope("GRP-001", business_id="BUS-OTHER"))
        with self.assertRaises(ProductServiceReferenceError):
            find_capabilities_for_product_service(identity(), capabilities=(item,))

    def test_duplicate_capability_assertion_ids_are_rejected(self):
        item = capability_assertion()
        with self.assertRaises(ProductServiceReferenceError):
            find_capabilities_for_product_service(identity(), capabilities=(item, item))

    def test_linkage_does_not_filter_or_promote_assessment_state(self):
        rejected = capability_assertion(
            assessment_state=CapabilityAssessmentState.REJECTED,
        )
        result = find_capabilities_for_product_service(identity(), capabilities=(rejected,))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].assessment_state, CapabilityAssessmentState.REJECTED)


class ProductCapabilityDiscoveryAcceptanceTests(unittest.TestCase):
    def test_three_pilot_products_resolve_only_to_explicitly_linked_capabilities(self):
        products = (
            identity(
                product_service_id="PS-COAL",
                canonical_name="Egyptian Thermal Coal",
                kind=ProductServiceKind.COMMODITY,
            ),
            identity(
                product_service_id="PS-APPLES",
                canonical_name="Polish Apples",
                kind=ProductServiceKind.PRODUCT,
            ),
            identity(
                product_service_id="PS-FISH-OIL",
                canonical_name="Crude Fish Oil",
                kind=ProductServiceKind.COMMODITY,
            ),
        )
        capabilities = (
            capability_assertion(
                assertion_id="CAPA-COAL",
                counterparty_id="CP-COAL",
                product_service_ref="PS-COAL",
                activity="supplies Egyptian thermal coal",
            ),
            capability_assertion(
                assertion_id="CAPA-APPLES",
                counterparty_id="CP-APPLES",
                product_service_ref="PS-APPLES",
                activity="supplies Polish apples",
            ),
            capability_assertion(
                assertion_id="CAPA-FISH-OIL",
                counterparty_id="CP-FISH-OIL",
                product_service_ref="PS-FISH-OIL",
                activity="supplies crude fish oil",
            ),
        )
        expected = (
            ("Egyptian Thermal Coal", "PS-COAL", "CP-COAL"),
            ("Polish Apples", "PS-APPLES", "CP-APPLES"),
            ("Crude Fish Oil", "PS-FISH-OIL", "CP-FISH-OIL"),
        )
        for query, product_id, counterparty_id in expected:
            with self.subTest(query=query):
                results = discover_product_capability_candidates(
                    query,
                    scope=SCOPE,
                    identities=products,
                    capabilities=capabilities,
                )
                self.assertEqual(len(results), 1)
                self.assertEqual(results[0].identity.product_service_id, product_id)
                self.assertEqual(results[0].capability.counterparty_id, counterparty_id)
                self.assertEqual(
                    results[0].capability.assessment_state,
                    CapabilityAssessmentState.UNASSESSED,
                )

    def test_unknown_product_text_does_not_return_near_matches(self):
        result = discover_product_capability_candidates(
            "thermal coals",
            scope=SCOPE,
            identities=(identity(canonical_name="Thermal Coal"),),
            capabilities=(capability_assertion(),),
        )
        self.assertEqual(result, ())

    def test_product_match_without_explicit_capability_link_returns_no_supplier(self):
        result = discover_product_capability_candidates(
            "Thermal Coal",
            scope=SCOPE,
            identities=(identity(),),
            capabilities=(capability_assertion(product_service_ref=None),),
        )
        self.assertEqual(result, ())


class ProgressiveTradeRequestDiscoveryTests(unittest.TestCase):
    def test_discovery_runs_from_incomplete_request_without_quantity_or_destination(self):
        request = TradeRequest(
            request_id="REQ-COAL-001",
            scope=SCOPE,
            title="Egyptian coal export discovery",
            buyer_mode=BuyerMode.BALANCED,
            product=ProductRequirements(product_name="Egyptian Thermal Coal"),
            target_countries=(),
            created_by="EMP-001",
            created_at="2026-12-20T12:00:00Z",
        )
        product = identity(
            product_service_id="PS-COAL",
            canonical_name="Egyptian Thermal Coal",
        )
        capability = capability_assertion(
            assertion_id="CAPA-COAL",
            counterparty_id="CP-COAL",
            product_service_ref="PS-COAL",
        )
        result = discover_trade_request_capabilities(
            request,
            identities=(product,),
            capabilities=(capability,),
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].capability.counterparty_id, "CP-COAL")
        self.assertIsNone(request.annual_quantity_tonnes)
        self.assertEqual(request.target_countries, ())

    def test_trade_request_scope_is_used_for_candidate_discovery(self):
        request = TradeRequest(
            request_id="REQ-APPLES-001",
            scope=SCOPE,
            title="Polish apples import discovery",
            buyer_mode=BuyerMode.BALANCED,
            product=ProductRequirements(product_name="Polish Apples"),
            target_countries=(),
            created_by="EMP-001",
            created_at="2026-12-20T12:00:00Z",
        )
        wrong_scope_identity = identity(
            product_service_id="PS-APPLES",
            canonical_name="Polish Apples",
            scope=Scope("GRP-001", business_id="BUS-OTHER"),
        )
        with self.assertRaises(ProductServiceReferenceError):
            discover_trade_request_capabilities(
                request,
                identities=(wrong_scope_identity,),
                capabilities=(),
            )

def review_profile(**overrides):
    values = dict(counterparty_id="CP-001", scope=SCOPE, legal_name="Example Coal Trading Ltd",
        country="Egypt", roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.EXPORTER),
        source_refs=("EVD-CP-001",), website_url="https://example.test", status=CounterpartyStatus.DISCOVERED)
    values.update(overrides)
    return CounterpartyProfile(**values)

def review_evidence(**overrides):
    values = dict(evidence_id="EV-001", scope=SCOPE, subject_type="counterparty", subject_id="CP-001",
        claim_key="goods_supply.thermal_coal", source_url="https://example.test/products/coal",
        source_name="Example product page", collected_at="2026-12-20T10:00:00Z",
        observation="The company website states that it supplies thermal coal.", polarity=EvidencePolarity.SUPPORTS)
    values.update(overrides)
    return EvidenceItem(**values)

def review_assessment(**overrides):
    values = dict(assessment_id="ASSESS-001", scope=SCOPE, subject_type="counterparty", subject_id="CP-001",
        claim_key="goods_supply.thermal_coal", classification=EvidenceClassification.UNVERIFIED,
        evidence_ids=("EV-001",), rationale="Source statement recorded; not independently corroborated.",
        assessed_by="EMP-001", assessed_at="2026-12-20T11:00:00Z")
    values.update(overrides)
    return ClaimAssessment(**values)

def review_check(**overrides):
    values = dict(check_id="CHECK-001", scope=SCOPE, counterparty_id="CP-001",
        criterion_key="goods_supply.thermal_coal", outcome=VerificationOutcome.INCONCLUSIVE,
        evidence_ids=("EV-001",), rationale="Requires independent confirmation.",
        reviewed_by="EMP-001", reviewed_at="2026-12-20T11:30:00Z")
    values.update(overrides)
    return VerificationCheck(**values)

class CounterpartyReviewPacketTests(unittest.TestCase):
    def _candidate(self):
        return discover_product_capability_candidates("Thermal Coal", scope=SCOPE, identities=(identity(),),
            capabilities=(capability_assertion(),))

    def test_assembles_existing_profile_evidence_assessment_and_verification(self):
        packet, = build_counterparty_review_packets(self._candidate(), counterparties=(review_profile(),),
            evidence_items=(review_evidence(),), claim_assessments=(review_assessment(),),
            verification_checks=(review_check(),))
        self.assertTrue(packet.assembled)
        self.assertEqual(packet.counterparty.counterparty_id, "CP-001")
        self.assertEqual(tuple(item.evidence_id for item in packet.evidence), ("EV-001",))
        self.assertEqual(packet.claim_assessments[0].classification, EvidenceClassification.UNVERIFIED)
        self.assertEqual(packet.verification_checks[0].outcome, VerificationOutcome.INCONCLUSIVE)
        self.assertIn("capability_claim_unassessed", packet.warnings)
        self.assertIn("verification:CHECK-001:inconclusive", packet.warnings)

    def test_missing_profile_evidence_assessment_and_check_are_explicit_gaps(self):
        packet, = build_counterparty_review_packets(self._candidate(), counterparties=(), evidence_items=())
        self.assertFalse(packet.assembled)
        self.assertIsNone(packet.counterparty)
        self.assertEqual(packet.evidence, ())
        self.assertIn("counterparty_profile_missing", packet.gaps)
        self.assertIn("evidence_missing:EV-001", packet.gaps)
        self.assertIn("claim_assessment_missing", packet.gaps)
        self.assertIn("criterion_level_verification_missing", packet.gaps)

    def test_contradictory_source_and_rejected_company_remain_visible(self):
        packet, = build_counterparty_review_packets(self._candidate(),
            counterparties=(review_profile(status=CounterpartyStatus.REJECTED),),
            evidence_items=(review_evidence(polarity=EvidencePolarity.CONTRADICTS),),
            claim_assessments=(review_assessment(classification=EvidenceClassification.CONFLICTING),),
            verification_checks=(review_check(outcome=VerificationOutcome.REJECTED),))
        self.assertIn("counterparty_status:rejected", packet.warnings)
        self.assertIn("evidence_contradicts_claim:EV-001", packet.warnings)
        self.assertIn("claim_assessment:ASSESS-001:conflicting", packet.warnings)
        self.assertIn("verification:CHECK-001:rejected", packet.warnings)

    def test_profile_without_supplier_or_producer_role_is_not_silently_accepted(self):
        packet, = build_counterparty_review_packets(self._candidate(),
            counterparties=(review_profile(roles=(CounterpartyRole.BUYER,)),),
            evidence_items=(review_evidence(),), claim_assessments=(review_assessment(),),
            verification_checks=(review_check(),))
        self.assertIn("supplier_or_producer_role_not_recorded", packet.gaps)

    def test_mismatched_evidence_subject_or_claim_is_rejected(self):
        with self.assertRaises(ProductServiceReferenceError):
            build_counterparty_review_packets(self._candidate(), counterparties=(review_profile(),),
                evidence_items=(review_evidence(claim_key="legal_identity"),))


    def test_company_verified_status_does_not_replace_claim_specific_check(self):
        packet, = build_counterparty_review_packets(self._candidate(),
            counterparties=(review_profile(status=CounterpartyStatus.VERIFIED),),
            evidence_items=(review_evidence(),), claim_assessments=(review_assessment(),),
            verification_checks=())
        self.assertIn("counterparty_profile_verified_status_is_not_claim_specific_verification", packet.warnings)
        self.assertIn("criterion_level_verification_missing", packet.gaps)


    def test_incomplete_trade_request_produces_evidence_review_packet(self):
        request = TradeRequest(request_id="REQ-COAL-REVIEW", scope=SCOPE,
            title="Thermal coal export", buyer_mode=BuyerMode.BALANCED,
            product=ProductRequirements(product_name="Thermal Coal"), target_countries=(),
            created_by="EMP-001", created_at="2026-12-20T12:00:00Z")
        packets = build_trade_request_review_packets(request, identities=(identity(),),
            capabilities=(capability_assertion(),), counterparties=(review_profile(),),
            evidence_items=(review_evidence(),), claim_assessments=(review_assessment(),),
            verification_checks=(review_check(),))
        self.assertEqual(len(packets), 1)
        self.assertTrue(packets[0].assembled)
        self.assertEqual(packets[0].candidate.capability.counterparty_id, "CP-001")
        self.assertIsNone(request.annual_quantity_tonnes)
        self.assertEqual(request.target_countries, ())

    def test_duplicate_reference_ids_are_rejected(self):
        with self.assertRaises(ProductServiceReferenceError):
            build_counterparty_review_packets(self._candidate(),
                counterparties=(review_profile(), review_profile()), evidence_items=())

class ProductDiscoveryLeadPacketTests(unittest.TestCase):
    def _request(self):
        return TradeRequest(request_id="REQ-COAL-LEADS", scope=SCOPE, title="Thermal coal export",
            buyer_mode=BuyerMode.BALANCED, product=ProductRequirements(product_name="Thermal Coal"),
            target_countries=(), created_by="EMP-001", created_at="2026-12-20T12:00:00Z")

    def _lead(self, **overrides):
        request = self._request()
        seed = CandidateSeed(legal_name="Delta Coal Exporters Ltd", country="Egypt",
            roles=(CounterpartyRole.EXPORTER,), source_url="https://directory.example/delta",
            source_name="Public trade directory", discovered_at="2026-12-20T12:30:00Z",
            website_url="https://delta.example")
        candidate = DiscoveryCandidate.from_seed(candidate_id="DCR-001", request=request, seed=seed)
        if overrides:
            from dataclasses import replace
            candidate = replace(candidate, **overrides)
        return request, candidate

    def test_request_scoped_discovery_lead_is_linked_to_exact_product_identity(self):
        request, candidate = self._lead()
        packets = build_product_discovery_lead_packets(request, identities=(identity(),),
            discovery_candidates=(candidate,))
        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0].identity.product_service_id, "PS-001")
        self.assertEqual(packets[0].discovery_candidate.candidate_id, "DCR-001")
        self.assertIn("product_specific_capability_evidence_missing", packets[0].gaps)
        self.assertEqual(packets[0].discovery_candidate.source_url, "https://directory.example/delta")

    def test_request_and_scope_mismatch_is_rejected(self):
        request, candidate = self._lead()
        from dataclasses import replace
        with self.assertRaises(ProductServiceReferenceError):
            build_product_discovery_lead_packets(request, identities=(identity(),),
                discovery_candidates=(replace(candidate, request_id="REQ-OTHER"),))

    def test_missing_website_and_non_supplier_role_are_gaps(self):
        request, candidate = self._lead(roles=(CounterpartyRole.BUYER,), website_url=None)
        packet, = build_product_discovery_lead_packets(request, identities=(identity(),),
            discovery_candidates=(candidate,))
        self.assertIn("public_website_not_recorded", packet.gaps)
        self.assertIn("supplier_or_producer_role_not_recorded", packet.gaps)

    def test_rejected_discovery_lead_is_not_silently_promoted(self):
        request, candidate = self._lead(status=DiscoveryCandidateStatus.REJECTED)
        packet, = build_product_discovery_lead_packets(request, identities=(identity(),),
            discovery_candidates=(candidate,))
        self.assertIn("discovery_candidate_rejected", packet.warnings)


def intake_signal(**overrides):
    values = dict(
        signal_id="SIG-001",
        scope=SCOPE,
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.INTERNAL_RESEARCH,
        origin_reference="research-note:RN-001",
        title="Thermal coal supply signal",
        statement="Research identified a potential thermal coal supply capability.",
        captured_by="EMP-001",
        captured_at="2026-12-20T12:00:00Z",
        product_service_refs=("PS-001",),
    )
    values.update(overrides)
    return TIAIntakeSignal(**values)


class IntakeProductCapabilityBridgeTests(unittest.TestCase):
    def test_signal_resolves_only_explicit_product_and_capability_references(self):
        capability = capability_assertion()
        packets = build_intake_product_capability_packets(
            intake_signal(),
            identities=(identity(),),
            capabilities=(capability,),
        )
        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0].signal_id, "SIG-001")
        self.assertEqual(packets[0].identity.product_service_id, "PS-001")
        self.assertEqual(packets[0].capability_assertions, (capability,))
        self.assertTrue(packets[0].has_capability_assertions)
        self.assertEqual(
            packets[0].capability_assertions[0].assessment_state,
            CapabilityAssessmentState.UNASSESSED,
        )

    def test_product_name_or_signal_statement_does_not_infer_product_reference(self):
        signal = intake_signal(product_service_refs=())
        self.assertEqual(
            build_intake_product_capability_packets(
                signal, identities=(identity(),), capabilities=(capability_assertion(),)
            ),
            (),
        )

    def test_missing_explicit_product_identity_is_a_contract_error(self):
        with self.assertRaisesRegex(ProductServiceReferenceError, "was not supplied"):
            build_intake_product_capability_packets(
                intake_signal(product_service_refs=("PS-MISSING",)),
                identities=(),
                capabilities=(),
            )

    def test_cross_scope_product_identity_is_rejected(self):
        with self.assertRaisesRegex(ProductServiceReferenceError, "exact scope"):
            build_intake_product_capability_packets(
                intake_signal(),
                identities=(identity(scope=Scope("GRP-001", business_id="BUS-OTHER")),),
                capabilities=(),
            )

    def test_missing_capability_assertion_is_an_explicit_gap(self):
        packet, = build_intake_product_capability_packets(
            intake_signal(), identities=(identity(),), capabilities=()
        )
        self.assertFalse(packet.has_capability_assertions)
        self.assertEqual(
            packet.gaps, ("product_specific_capability_assertion_missing",)
        )

    def test_rejected_capability_is_preserved_not_filtered_or_promoted(self):
        rejected = capability_assertion(
            assessment_state=CapabilityAssessmentState.REJECTED,
        )
        packet, = build_intake_product_capability_packets(
            intake_signal(), identities=(identity(),), capabilities=(rejected,)
        )
        self.assertEqual(packet.capability_assertions, (rejected,))
        self.assertEqual(
            packet.capability_assertions[0].assessment_state,
            CapabilityAssessmentState.REJECTED,
        )

    def test_three_existing_commercial_pilots_resolve_only_explicit_links(self):
        pilots = (
            ("SIG-COAL", "PS-COAL", "Egyptian Thermal Coal", "CP-COAL"),
            ("SIG-APPLES", "PS-APPLES", "Polish Apples", "CP-APPLES"),
            ("SIG-FISH-OIL", "PS-FISH-OIL", "Crude Fish Oil", "CP-FISH-OIL"),
        )
        for signal_id, product_id, product_name, counterparty_id in pilots:
            with self.subTest(product=product_name):
                product = identity(
                    product_service_id=product_id,
                    canonical_name=product_name,
                    kind=(
                        ProductServiceKind.PRODUCT
                        if product_id == "PS-APPLES"
                        else ProductServiceKind.COMMODITY
                    ),
                )
                signal = intake_signal(
                    signal_id=signal_id,
                    title=f"{product_name} capability signal",
                    statement=f"Research identified a potential {product_name} capability.",
                    product_service_refs=(product_id,),
                )
                capability = capability_assertion(
                    assertion_id=f"CAP-{product_id}",
                    counterparty_id=counterparty_id,
                    product_service_ref=product_id,
                )
                packet, = build_intake_product_capability_packets(
                    signal,
                    identities=(product,),
                    capabilities=(capability,),
                )
                self.assertEqual(packet.identity.canonical_name, product_name)
                self.assertEqual(
                    packet.capability_assertions[0].counterparty_id,
                    counterparty_id,
                )
                self.assertEqual(
                    packet.capability_assertions[0].assessment_state,
                    CapabilityAssessmentState.UNASSESSED,
                )

    def test_duplicate_product_identity_ids_are_rejected(self):
        with self.assertRaisesRegex(ProductServiceReferenceError, "unique"):
            build_intake_product_capability_packets(
                intake_signal(), identities=(identity(), identity()), capabilities=()
            )


if __name__ == "__main__":
    unittest.main()


class ProductDiscoveryCounterpartyReviewCompositionTests(unittest.TestCase):
    def _accepted_lead(self):
        request = TradeRequest(request_id="REQ-COAL-COMPOSE", scope=SCOPE,
            title="Thermal coal export", buyer_mode=BuyerMode.BALANCED,
            product=ProductRequirements(product_name="Thermal Coal"), target_countries=(),
            created_by="EMP-001", created_at="2026-12-20T12:00:00Z")
        seed = CandidateSeed(legal_name="Delta Coal Exporters Ltd", country="Egypt",
            roles=(CounterpartyRole.EXPORTER,), source_url="https://directory.example/delta",
            source_name="Public trade directory", discovered_at="2026-12-20T12:30:00Z",
            website_url="https://delta.example")
        candidate = DiscoveryCandidate.from_seed(candidate_id="DCR-DELTA", request=request, seed=seed)
        from dataclasses import replace
        return request, replace(candidate, status=DiscoveryCandidateStatus.ACCEPTED)

    def test_composes_exact_promoted_profile_and_explicit_capability_claim(self):
        request, lead = self._accepted_lead()
        profile = review_profile(counterparty_id="CP-DELTA",
            legal_name=lead.legal_name, source_refs=(lead.source_url,),
            roles=(CounterpartyRole.EXPORTER,))
        assertion = capability_assertion(counterparty_id="CP-DELTA")
        packets = build_product_discovery_counterparty_review_packets(
            request, identities=(identity(),), discovery_candidates=(lead,),
            capabilities=(assertion,), counterparties=(profile,), evidence_items=(),
        )
        packet, = packets
        self.assertEqual(packet.lead.discovery_candidate.candidate_id, "DCR-DELTA")
        self.assertEqual(len(packet.counterparty_reviews), 1)
        self.assertEqual(packet.counterparty_reviews[0].candidate.capability.assertion_id, assertion.assertion_id)
        self.assertIn("evidence_missing:EV-001", packet.gaps)
        self.assertIn("capability_claim_unassessed", packet.warnings)
        self.assertFalse(packet.assembled)

    def test_does_not_join_by_company_name_or_unaccepted_candidate(self):
        request, lead = self._accepted_lead()
        from dataclasses import replace
        discovered = replace(lead, status=DiscoveryCandidateStatus.DISCOVERED)
        profile = review_profile(counterparty_id="CP-DELTA",
            legal_name=discovered.legal_name, source_refs=(discovered.source_url,))
        packets = build_product_discovery_counterparty_review_packets(
            request, identities=(identity(),), discovery_candidates=(discovered,),
            capabilities=(capability_assertion(counterparty_id="CP-DELTA"),),
            counterparties=(profile,), evidence_items=(),
        )
        packet, = packets
        self.assertEqual(packet.counterparty_reviews, ())
        self.assertIn("discovery_candidate_not_accepted_for_counterparty_review", packet.gaps)

    def test_rejects_promoted_profile_with_wrong_exact_source_or_name(self):
        request, lead = self._accepted_lead()
        wrong_profile = review_profile(counterparty_id="CP-DELTA",
            legal_name="Different Company", source_refs=(lead.source_url,))
        with self.assertRaisesRegex(ProductServiceReferenceError, "legal name"):
            build_product_discovery_counterparty_review_packets(
                request, identities=(identity(),), discovery_candidates=(lead,),
                capabilities=(capability_assertion(counterparty_id="CP-DELTA"),),
                counterparties=(wrong_profile,), evidence_items=(),
            )

    def test_missing_capability_is_explicit_and_not_inferred_from_lead(self):
        request, lead = self._accepted_lead()
        profile = review_profile(counterparty_id="CP-DELTA",
            legal_name=lead.legal_name, source_refs=(lead.source_url,))
        packet, = build_product_discovery_counterparty_review_packets(
            request, identities=(identity(),), discovery_candidates=(lead,),
            capabilities=(), counterparties=(profile,), evidence_items=(),
        )
        self.assertIn("product_specific_capability_assertion_missing", packet.gaps)
        self.assertEqual(packet.counterparty_reviews, ())
