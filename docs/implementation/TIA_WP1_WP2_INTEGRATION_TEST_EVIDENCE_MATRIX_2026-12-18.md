# TIA WP-1 / WP-2 Integration Test Evidence Matrix

**Date:** 2026-12-18  
**Work items:** WP-1 Product/Service Reference; WP-2 Counterparty Capability Network  
**Status:** SOURCE-TO-TEST INVENTORY — EXISTING FOUNDATION ONLY; NO INTEGRATION CASE PASSED  
**Reviewed baseline:** `36c72f04ecc13e15b2d22696cc8cd2566838da3b`  
**Related design:** `TIA_WP1_WP2_PRODUCT_SERVICE_CAPABILITY_INTEGRATION_BOUNDARY_2026-12-18.md`

## 1. Purpose and rule for interpreting evidence

This matrix identifies which parts of the proposed WP-1/WP-2 integration are already supported by existing tests and which require new acceptance tests after the relevant domain and technical decisions are approved.

**No test suite was executed for this inventory.** The existing tests listed below are inspected source evidence only. They are not evidence that a test passed in this work increment, and they do not implement or accept ProductServiceIdentity, SpecificationRevision or CounterpartyCapability.

Use these status meanings:
- **FOUNDATION PRESENT:** an existing test covers an adjacent invariant in the current model.
- **PARTIAL FOUNDATION:** a related behavior exists, but not for the proposed WP-1/WP-2 relationship.
- **NEW ACCEPTANCE REQUIRED:** the proposed cross-domain behavior is not represented in the inspected runtime source/tests.
- **NOT IMPLEMENTED:** the referenced proposed runtime concept was not found in the inspected TIA source.

## 2. Inspected current runtime/test foundation

### 2.1 Request and product requirement

Source:
- `src/tia/requests/models.py` — immutable `ProductRequirements` nested in `TradeRequest`; product name and grade/intended-use are request-local values, with Decimal thresholds.
- `src/tia/requests/sqlite_repository.py` and `postgres_repository.py` — request persistence implementations.
- `tests/test_tia_trade_requests.py`
- `tests/test_tia_trade_request_conformance.py`

Specific existing test evidence:
- `test_req_0001_reference_profile_preserves_approved_specification`: request product and pilot thresholds are preserved.
- `test_open_questions_are_preserved_not_invented_or_silently_resolved`: open questions remain visible.
- `test_invalid_numeric_values_are_rejected`: invalid product/request numeric values fail validation.
- `test_business_scope_is_mandatory`: request exact Business scope is required.
- `test_round_trip_and_optimistic_update` and `test_trade_archetypes_geography_and_optional_modules_round_trip`: request values and selected geographic/operational fields round-trip.
- Conformance cases `test_round_trip_preserves_all_domain_fields_and_decimal_values`, `test_exact_business_reads_and_deterministic_limited_listing`, `test_scope_and_creator_are_immutable`, `test_stale_version_is_rejected`, and `test_repository_does_not_commit_caller_owned_transaction`: request repository behavior.

What this proves: the existing request snapshot is immutable at the value-object level, retains request-local product wording/attributes and has repository scope/concurrency foundations.

What it does not prove: a canonical ProductServiceIdentity, alias resolution, reusable SpecificationRevision, optional product reference, identity merge governance or any capability-to-product link.

### 2.2 Offer and offer quality snapshot

Source:
- `src/tia/offers/models.py` — immutable `OfferQualitySpec(key, value, unit)` and `Offer`.
- `src/tia/offers/intake.py`, `sqlite_repository.py`, `postgres_repository.py`.
- `tests/test_tia_offer_intake.py`
- `tests/test_tia_offer_conformance.py`

Specific existing test evidence:
- `test_receives_structured_offer_with_traceable_source`: offer, source evidence IDs, price/currency and open questions are retained.
- `test_offer_must_match_exact_request_scope`: offer scope must match request scope.
- `test_offer_evidence_must_belong_to_the_counterparty`: evidence must belong to the named counterparty.
- `test_offer_source_reference_duplicate_is_rejected`: duplicate source reference is rejected.
- `test_price_and_quantity_are_strict_decimal_values`: strict numeric and currency validation.
- `test_offer_listing_is_business_scoped`: listing is scoped.
- Conformance cases include `test_cross_business_read_and_listing_are_isolated`, `test_listing_is_deterministic_and_bounded`, `test_save_uses_optimistic_version_and_preserves_immutable_identity`, `test_save_rejects_mutation_of_immutable_source_or_scope`, and `test_repository_never_commits_caller_owned_transaction`.

What this proves: offer-specific quote and quality values, evidence references, source identity, scope and repository lifecycle have existing foundations.

What it does not prove: optional ProductServiceIdentity/SpecificationRevision references, historical behavior across specification changes, capability/offer separation at an integrated service boundary, or that an offer quantity cannot be misused by a future capability consumer.

### 2.3 Counterparty, evidence and verification

Source:
- `src/tia/companies/models.py`
- `src/tia/evidence/models.py`
- `src/tia/verification/models.py`
- `tests/test_tia_counterparties.py`
- `tests/test_tia_evidence.py`
- `tests/test_tia_verification.py`

The existing test inventory records exact Business separation, source/evidence linkage, conflicting/supporting/contradicting evidence, review outcomes and no automatic promotion of the counterparty profile. The inspected models contain no typed/versioned capability assertion and no capability-to-product/service reference contract.

What this proves: existing party identity and evidence/verification primitives can be reused where the claim subject and semantics fit.

What it does not prove: role-to-capability negative behavior for every category, capability assertion lifecycle, dimension-specific review, or a reference from a capability claim to a resolved product/service identity.

## 3. Integration case-to-test traceability

| Integration case | Existing foundation | Status | New acceptance evidence required |
|---|---|---|---|
| INT-01 — unresolved product/service identity | Request model retains source product wording; request tests preserve fields and open questions. | PARTIAL FOUNDATION | Create/read a capability claim without any ProductServiceIdentity; exact source wording and evidence survive persistence and review; unresolved identity remains explicit and does not block claim retention. |
| INT-02 — optional resolved identity reference | No identity runtime model or request/offer identity reference found. | NOT IMPLEMENTED | Resolve an identity only under approved scope/rules; attach optional reference without mutating ProductRequirements, OfferQualitySpec, CounterpartyProfile or identity semantics. |
| INT-03 — ambiguous alias | No ProductServiceAlias runtime lifecycle found. | NOT IMPLEMENTED | Ambiguous alias remains unresolved; no auto-merge, no capability reclassification and no inferred equivalence. Preserve source alias and review trail. |
| INT-04 — multiple counterparties, same product identity | Counterparty exact-scope and offer/counterparty foundations exist; no capability assertion model. | PARTIAL FOUNDATION | Two or more counterparties hold independent, possibly conflicting capability claims referencing one identity; claim scope, source and review stay distinct; no capability promoted onto product identity. |
| INT-05 — request/offer historical snapshots | Request and offer immutable value objects and repository versioning/scope tests exist. | FOUNDATION PRESENT for current snapshots; NEW for cross-reference | After a later identity/specification revision, old request and offer wording, values, source evidence and historical references remain unchanged; no silent rewrite. |
| INT-06 — specification is not conformity/certificate | Verification model disclaims automatic legal/eligibility conclusions; offer quality remains a quote snapshot. | PARTIAL FOUNDATION | A specification reference cannot set lot conformity, lab result, certificate validity or regulatory approval; specialist review/evidence remains independent. |
| INT-07 — exact Business isolation across reference | Request, offer, counterparty, evidence and verification tests cover parts of Business isolation. | PARTIAL FOUNDATION | Cross-domain tests reject foreign-Business identity resolution, capability read/write and indirect reference traversal; no implicit Group-level inheritance. |
| INT-08 — no circular creation | No identity or capability runtime model found. | NOT IMPLEMENTED | Identity may exist without any counterparty/capability; capability claim may persist unresolved without identity; neither service auto-creates or promotes the other. |
| INT-09 — independent lifecycle | Request and offer version/concurrency foundations exist; identity/capability lifecycles absent. | PARTIAL FOUNDATION | Superseding capability leaves product identity unchanged; identity replacement/merge does not erase prior capability wording/evidence; immutable history and exact reference semantics verified. |

## 4. Existing test suite execution policy

No tests were run during this documentation-only increment. The GitHub source review does not provide an execution environment for this repository, and no claim of local or CI execution is made here.

When runtime work is authorized, the initial regression set should include:
- `tests/test_tia_trade_requests.py`
- `tests/test_tia_trade_request_conformance.py`
- `tests/test_tia_offer_intake.py`
- `tests/test_tia_offer_conformance.py`
- `tests/test_tia_counterparties.py`
- `tests/test_tia_evidence.py`
- `tests/test_tia_verification.py`

The integrated package must add dedicated WP-1 identity/specification tests and WP-2 capability tests plus the INT-01–INT-09 cross-domain cases. PostgreSQL conformance must run only against a disposable, isolated test database with the documented environment configuration; a skipped PostgreSQL class is not a pass.

The final acceptance record must identify exact commit SHA, workflow/run IDs, test counts, skips, failures, unresolved defects and gate status. Unit tests or adjacent legacy tests alone cannot establish package acceptance.

## 5. Gaps and sequencing

1. **Domain decisions first:** EMP-001 must resolve product/service identity and capability commercial semantics; D03 must define source appraisal and provenance requirements; D05 must decide legal/regulatory and data-handling boundaries; D06 decides financial interpretation where relevant.
2. **Technical contract next:** D02/Foundation must accept exact-scope identity, authorization, persistence, audit, idempotency and recovery under W1.
3. **Runtime proposal only after gates:** no schema, migration, API, permission, matcher, ranking, provider or production behavior is authorized by this matrix.
4. **Integrated acceptance:** test WP-1, WP-2 and cross-domain invariants together; preserve existing request/offer snapshots and all existing exact-scope constraints.

W1/#521 remains OPEN / BLOCKING WP-2. DB2-L/#1358 and production/#455 remain separate open gates. W7 remains unchanged.

## 6. Explicit non-claims

- No ProductServiceIdentity, SpecificationRevision, ProductServiceAlias or CounterpartyCapability runtime model is asserted to exist.
- No existing test is marked as passing an INT-01–INT-09 scenario.
- No tests were executed for this document.
- This matrix does not approve runtime implementation, migration, permissions, external transfer, outreach, RFQ, procurement, legal conclusions or production release.
- WP-1/WP-2 package acceptance remains OPEN / NOT ACCEPTED.

**Conclusion:** the current codebase supplies useful foundations for immutable request/offer snapshots, scoped party identity, evidence and review. It does not yet implement the product identity or capability relationship being designed. The nine integration cases therefore remain new acceptance obligations, with only adjacent foundation coverage credited.
