# TIA WP-4 Commercial Semantics Decision

**Decision ID:** DEC-TIA-WP4-SEMANTICS-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL SEMANTICS ONLY  
**Work:** Issue #1053; WP-4 Opportunity Commercial Structure  
**Perspective:** EMP-001 temporary TIA commercial Data Owner and D07 opportunity-boundary review  
**Authority basis:** DEC-AUTH-004; DEC-TIA-DATA-002; DEC-GROUP-004; TIA-DEC-2026-12-10-01.

## 1. Decision authority

The assistant records the routine TIA commercial-semantics and D07-boundary decision as the interim decision surrogate for unstaffed roles. This is not a separate D07 Agent/human approval, permanent taxonomy appointment or independent assurance.

## 2. System-of-record boundary

- D07 OpportunityRecord remains the canonical Group opportunity identity and lifecycle.
- TIA owns only its own scoped commercial work context and related TIA records.
- TIA context references the canonical D07 opportunity through the separately decided TIA–D07 association contract; no duplicate opportunity master or mutable copy of D07 stage/approval/forecast is created.
- A TIA commercial context may exist before a D07 opportunity is accepted; it must not fabricate D07 required fields.
- TIA Offer and CommercialAnalysis retain their current supplier quote and request/offer economics meanings. They are not agreements, rights, remuneration entitlements or actual revenue.

## 3. TransactionType — two independent axes

Approve the conceptual two-axis representation:

**A. Transaction structure** — what economic/operational activity is contemplated:
- GOODS_PURCHASE_OR_RESALE
- SOURCING_SERVICE
- LOGISTICS_SERVICE
- WAREHOUSING_OR_HANDLING_SERVICE
- INSPECTION_OR_TESTING_SERVICE
- INTRODUCTION_OR_REFERRAL_SERVICE
- OTHER
- UNKNOWN

**B. Supply/commitment pattern** — the stated supply or commitment cadence:
- SPOT
- RECURRING
- TERM_CONTRACT
- FRAMEWORK_OR_CALL_OFF
- OTHER
- UNKNOWN

The axes are independent. "Spot", "recurring" and "annual" are not economic transaction structures; "partnership" is not a transaction structure and must not be used to infer legal partnership. Candidate values remain versioned vocabulary candidates, with UNKNOWN/OTHER explicit. This is a conceptual taxonomy decision, not a deployed vocabulary registry.

TransactionType does not establish a right, agency, authority, approval, payment entitlement, contract or execution.

## 4. RelationshipType — directional and context-specific

Approve a directional relationship assertion between two identified participants in a specific TIA commercial/D07 context. The candidate relationship meanings are:
- SELLS_TO
- BUYS_FROM
- PROVIDES_SERVICE_TO
- INTRODUCES_TO
- SUBCONTRACTS_FOR
- FULFILLS_FOR
- OTHER
- UNKNOWN

Each assertion must preserve source and target participant IDs, exact scopes, context reference, activity/subject, source/evidence, observed/effective time and review state.

Do not encode AGENT_OF, REPRESENTS, EXCLUSIVE_DISTRIBUTOR, AUTHORIZED_SIGNATORY or similar legal/authority meanings as ordinary relationship labels. Those require a separate D05-controlled right/approval reference. Directional commercial relationships do not imply agency, ownership, control, exclusivity, joint liability or authority to bind.

## 5. TIARole — operational activity, not legal authority

Approve TIARole as an explicit, scoped statement of the activity TIA is permitted to perform for a named party, or an explicit statement that no representation is claimed.

Safe initial operational vocabulary candidates:
- NO_REPRESENTATION_CLAIMED
- INFORMATION_PROVIDER
- INTRODUCTION_COORDINATOR
- SOURCING_COORDINATOR
- LOGISTICS_COORDINATOR
- INSPECTION_COORDINATOR
- OTHER
- UNKNOWN

A role assertion must identify the party served/represented (or state none), permitted activity, participants, product/service reference, geography/territory, opportunity/context, term, source and approval reference, restrictions and review state.

No TIARole value grants authority to negotiate, accept an offer, bind a party, sign, collect money, hold inventory, take title, act as seller of record or provide a regulated service. A label is not an authorization. Agency, brokerage, intermediation and legal representation remain separately gated under D05 and Owner authority.

## 6. Non-authorization and implementation boundary

This decision selects conceptual semantics only. It does not create a WP-4 runtime class/schema, taxonomy registry, repository, API, permission, workflow, integration or production behavior. It does not authorize external communication, offer dispatch, negotiation, contracting, signature, purchase, sale, spend or commitment.

D05 legal-right interpretation, D06 remuneration conventions, conflict review and W1 technical controls remain separate decisions/gates. No principal-trading path is enabled; TIA Day-One remains trade-facilitation/commercial-intelligence only.

## 7. Decision

**DEC-TIA-WP4-SEMANTICS-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL SEMANTICS ONLY.**

The Owner may override this internal decision under DEC-AUTH-004. No Owner response is required for routine continuation within the stated scope.
