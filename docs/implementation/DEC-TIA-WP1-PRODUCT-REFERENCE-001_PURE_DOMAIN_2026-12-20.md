# TIA WP-1 Product/Service Reference — Bounded Domain Decision

**Decision ID:** DEC-TIA-WP1-PRODUCT-REFERENCE-001  
**Date:** 2026-12-20  
**Status:** APPROVED UNDER DELEGATED TIA COMMERCIAL DATA-OWNER AUTHORITY — PURE DOMAIN ONLY  
**Authority:** DEC-AUTH-002 / DEC-AUTH-004, within the existing TIA-scoped commercial mandate  
**Related:** Issue #1053; WP-1 decision options dated 2026-12-18; Product/Service source-to-contract reconciliation dated 2026-12-16.

## Decision

Proceed with a minimal, TIA-scoped, non-persistent Product/Service reference domain using these boundaries:

1. **Identity:** one opaque internal identity namespace with a mandatory kind discriminator: PRODUCT, COMMODITY or SERVICE. Every identity requires exact Group and Business scope. Similar names do not establish equivalence; no cross-Business identity reuse is implied.
2. **Classification:** keep taxonomy assertions separate from identity. Store taxonomy ID/version, code/label, source/evidence and assessment state only when source-backed. UNKNOWN and UNASSESSED remain explicit. No universal taxonomy, external taxonomy provider, HS/customs code or regulatory classification is selected.
3. **Aliases:** preserve exact observed wording and source/evidence separately from canonical name. Matching is UNREVIEWED by default. CONFIRMED, AMBIGUOUS or REJECTED requires reviewer identity and time. No automatic merge or equivalence.
4. **Specifications:** preserve immutable revisions. Keep grade, form and intended use separate. Attribute values distinguish SOURCE_STATED, UNKNOWN, NOT_PROVIDED and NOT_APPLICABLE. A source-stated value requires evidence; units, methods and basis remain source-preserving. No conversion or comparability inference.
5. **Compatibility and WP-2 linkage:** existing TradeRequest/ProductRequirements and Offer/OfferQualitySpec snapshots remain unchanged. The existing optional WP-2 `CounterpartyCapabilityAssertion.product_service_ref` is consumed as an explicit in-memory reference: exact-scope lookup returns linked assertions with their original assessment state and evidence references. A read-only request bridge may use the existing product text to discover these candidates even when quantity, destination or grade is incomplete. This does not create a new relation, persistence, automatic qualification, verification, availability or commitment. Unresolved text remains valid and preserved.
6. **Discovery-lead bridge:** request-scoped existing `DiscoveryCandidate` records can be paired with an exact ProductServiceIdentity match. The output retains the original discovery source URL/name, country, roles and status. It always reports missing product-specific capability evidence; a directory/search result is a lead, not proof the company supplies the requested product. Request ID and exact Group/Business scope must match.
7. **Existing-record review bridge:** a read-only review-packet builder joins discovery candidates to supplied CounterpartyProfile, EvidenceItem, ClaimAssessment and VerificationCheck records. It checks exact Business scope and claim/evidence linkage, surfaces missing profiles/evidence/assessments/checks as gaps, and preserves contradictory, outdated, rejected, inconclusive and unassessed states as warnings. A company-level VERIFIED profile status is explicitly not treated as claim-specific verification. A single request-level function composes progressive product discovery with this packet assembly. This is an assembled evidence packet for human review only.
8. **Ownership:** the internal reference remains TIA-scoped. D03 remains the source/evidence appraisal steward; D05 retains legal/regulatory interpretation; D02 remains technical custodian subject to W1.

## Implementation boundary

This decision authorizes immutable Python domain objects, pure in-memory reference validation, exact candidate discovery, a read-only bridge from progressive TradeRequest product text to explicitly linked WP-2 capability assertions, and focused tests. It also authorizes a pure in-memory request-scoped discovery-lead packet and review packet over already-supplied counterparty, evidence, claim-assessment and verification records, including request-level composition functions; no repository reads/writes or provider calls are added. It does not authorize or implement:
- persistence, repository, codec, schema, migration or backfill;
- API, Agent tool, permissions, cross-Business/shared catalogue access or durable audit;
- taxonomy provider, external data transfer, paid usage or source activation;
- field-level classification policy, purpose/audience, retention, legal hold, deletion, freshness thresholds or UOM conversion rules;
- automatic supplier qualification, automatic claim verification, company-wide verification promotion, availability/capacity confirmation or commercial commitment;
- customs, HS, licensing, certification, market-access or product-conformity conclusions;
- production composition, deployment, cutover or launch.

No existing request, offer, evidence, verification, counterparty or D07 record is changed. W0/W1/W7, DB2-L and TIA production gates remain unchanged.

## Rationale

The repository has no canonical TIA Product/Service identity implementation. The bounded design removes ambiguity in the internal domain vocabulary while preserving exact scope, source lineage and historical snapshots. It avoids a Group-wide master or external taxonomy dependency and does not turn digital identity/specification into proof of stock, capacity, quality conformity or legal eligibility.

This is an internal delegated design decision, not a human Owner-reserved approval, independent departmental review, legal opinion or production acceptance.
