# DEC-TIA-NEG-001 — Non-Binding Negotiation Proposal and Event Semantics

**Date:** 2026-12-25  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM DECISION-SURROGATE AUTHORITY — PURE DOMAIN CONTRACT ONLY  
**Authority:** DEC-AUTH-004; DEC-TIA-OFR-003; TIA-DEC-2026-12-10-01  
**Work:** Issue #1053 / WP-5 / Offer-to-Negotiation lifecycle  
**Scope:** Immutable proposal snapshots, event history and exact supplier OfferRevision linkage. No persistence, API, external communication or commitment authority.

## 1. Decision

TIA negotiation proposals and lifecycle events are separate trade-domain records. They must reference the exact immutable supplier `OfferRevision.revision_id` they respond to. The mutable Offer row and its optimistic `Offer.version` are not sufficient negotiation anchors.

A proposal is a non-binding statement of proposed commercial terms from a BUYER, TIA or SUPPLIER actor. A supplier counterproposal remains a NegotiationProposal; it does not silently create or supersede a supplier OfferRevision. Only a supplier-issued replacement quote accepted as a new quote snapshot enters the OfferRevision chain under DEC-TIA-OFR-003.

## 2. Proposal contract

Each immutable NegotiationProposal records:
- proposal identity;
- Offer identity and exact OfferRevision ID;
- exact Group/Company/Business scope, TradeRequest and counterparty;
- proposer role and recording actor;
- timezone-aware creation time;
- a non-empty immutable set of uniquely keyed commercial terms;
- optional source reference and evidence IDs;
- optional reference to the earlier proposal being countered.

Proposal terms are values for comparison and discussion. Their presence does not establish supplier confirmation, legal interpretation, feasibility, approval or a binding commitment. D05 remains authoritative for legal/contractual interpretation and D06 for financial conventions.

## 3. Event lifecycle

NegotiationEvent is append-only and carries event identity, contiguous sequence number, proposal ID, exact OfferRevision ID, actor, timezone-aware occurrence time, previous-event link, optional related proposal/event, note and evidence references.

Supported events:
- PROPOSAL_CREATED
- PROPOSAL_SUBMITTED
- CLARIFICATION_REQUESTED
- CLARIFICATION_RESPONDED
- PROPOSAL_COUNTERED
- PROPOSAL_ACCEPTED_FOR_NEXT_STEP
- PROPOSAL_REJECTED
- PROPOSAL_WITHDRAWN

The timeline validates a single ordered event chain, exact revision/scope identity, proposal linkage and allowed state transitions. A clarification response must refer to the outstanding clarification event. A countered event must point to a distinct proposal whose `responds_to_proposal_id` points back to the countered proposal.

`PROPOSAL_ACCEPTED_FOR_NEXT_STEP` is a workflow disposition only. It is **not** legal acceptance, contract formation, an order, a purchase/sale commitment, payment authority, shipment authorization or permission to communicate externally.

Expiry remains a separate read-time assessment. No event automatically expires, deletes, withdraws or rejects a proposal or supplier quote.

## 4. Explicit non-goals and gates

This pure-domain increment does not authorize or implement:
- database tables, migrations, repositories, durable append, same-transaction writes or recovery;
- authenticated API, UI/workspace composition, permissions, D05 audit producer or production activation;
- supplier/customer messaging, RFQ dispatch, mailbox ingestion or external provider activation;
- legal acceptance, contract, award, purchase/sale commitment, payment, booking or shipment;
- automatic expiry or inference of sender authenticity.

Persistence, API/write composition and production behavior remain gated by W1/#521, DB2-L/#1358 and TIA Production/#455. External communication remains under the Group AD-058 boundary and requires separate Owner authorization.

## 5. Acceptance criteria

1. Every proposal references one exact OfferRevision and preserves exact Group/Company/Business, request and counterparty identity.
2. Buyer, TIA and supplier counterproposals are distinct immutable proposal snapshots; no proposal mutates the supplier revision chain.
3. Terms and evidence references are immutable and uniquely keyed.
4. Every proposal begins with one PROPOSAL_CREATED event.
5. Event sequence is contiguous, linear, timezone-aware and non-decreasing in time.
6. Submission, clarification, response, counter, accept-for-next-step, reject and withdraw transitions are validated.
7. Counterproposal and clarification response links are exact and referentially valid.
8. Terminal proposal states cannot be reopened by appending an invalid transition.
9. No persistence, API, external communication or production behavior is introduced.

**Decision:** NEG-001 is resolved for pure non-binding domain semantics only. All runtime and production integrations remain gated.
