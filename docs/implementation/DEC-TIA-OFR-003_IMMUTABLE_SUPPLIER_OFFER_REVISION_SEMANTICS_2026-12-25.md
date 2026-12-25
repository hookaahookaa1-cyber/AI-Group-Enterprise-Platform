# DEC-TIA-OFR-003 — Immutable Supplier Offer Revision Semantics

**Date:** 2026-12-25  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM DECISION-SURROGATE AUTHORITY — PURE DOMAIN CONTRACT ONLY  
**Authority:** DEC-AUTH-004; DEC-TIA-DATA-002; TIA-DEC-2026-12-10-01  
**Work:** Issue #1053 / WP-5 / OFR-03  
**Scope:** TIA supplier-quote identity, immutable revision lineage and non-persistent domain validation.

## 1. Decision and authority

The current assistant acts as interim decision surrogate for unstaffed TIA commercial/product-owner and specialist roles under DEC-AUTH-004. This decision settles routine internal domain semantics only. It is not an independent assurance or a separate human Product Owner approval.

Select **append-only immutable supplier-offer revision history** as the canonical history model. The existing Offer record remains the current compatibility/read projection during this bounded increment; its optimistic version is the revision number. Each accepted supplier-issued replacement quote is a new immutable OfferRevision snapshot. Earlier revisions are never overwritten or deleted.

## 2. Offer identity and revision rules

1. An Offer identity represents one supplier quote lineage for one exact Group/Company/Business scope, TradeRequest and counterparty. A separate alternative quote from the same supplier is a separate Offer identity, not another revision.
2. The initial supplier quote is revision 1 and has no predecessor or superseded revision.
3. A supplier-issued replacement quote is revision N+1, references the immediately preceding revision and explicitly supersedes that predecessor. Revision numbers are contiguous and form one linear chain; branching revisions are not permitted within one Offer identity.
4. Every revision stores a complete immutable Offer snapshot, the exact source reference/evidence IDs for that version, who recorded it and when. A revised message/document may have a different source reference and evidence set.
5. The existing Offer.version remains the optimistic concurrency version for the current Offer record. It may advance for status/normalization/workflow updates and is **not** the supplier quote revision number. OfferRevision.revision_number is an independent contiguous sequence for supplier-issued quote revisions. The Offer snapshot preserves the Offer record version observed when the revision was captured. The current Offer row is a projection, not the historical source of truth.
6. The revision chain preserves the exact scope, request and counterparty identity. A change to any of those creates a separate Offer identity or requires a separately governed correction; it is not a revision.

## 3. Supersession, expiry and negotiation boundaries

- Supersession is explicit: only a supplier-issued replacement quote can supersede the prior supplier quote. Arrival order, a later quoted_at, an analyst normalization change or a new source document does not silently supersede an offer.
- A new alternative quote is a separate Offer. A buyer/TIA counter-offer is **not** a supplier Offer revision; it belongs to a separate future NegotiationProposal/NegotiationEvent record linked to the exact OfferRevision it responds to.
- Supplier-stated valid_until is preserved verbatim with its source evidence. Expiry evaluation is a separate read-time assessment; it must not delete, overwrite, auto-withdraw or imply supplier refusal. Date/time interpretation and timezone policy remain explicit inputs; unknown validity remains UNKNOWN.
- An extraction correction or evidence-link correction is not a supplier quote revision. It must preserve the original source statement and be represented in the relevant provenance/review record.
- Sender authenticity is not implied by an OfferRevision record or a source URL. Supplier identity and the authenticity of a received communication remain separate evidence assessments.

## 4. Provenance and authority

- Each revision must preserve source reference, source evidence IDs, original supplier wording where available, quote timestamp, capture actor/time, scope and exact snapshot.
- Existing OfferFactEvidenceLink.offer_version denotes the Offer record's optimistic version; it must not be reinterpreted as supplier quote revision_number. A future persistent revision/evidence contract must bind to offer_id plus immutable revision_id (and preserve the Offer record version separately where needed). Evidence for one supplier revision must not silently support another.
- NORMALIZED does not mean supplier-confirmed, independently verified, accepted or legally binding.
- D05 remains authoritative for legal/contractual interpretation and rights. D06 remains authoritative for financial conventions, actuals and remuneration interpretation. TIA may compare commercial terms but may not infer legal acceptance, payment authority or a binding commitment.

## 5. Implementation boundary

This decision authorizes:
- the pure immutable OfferRevision and OfferRevisionChain domain contract;
- deterministic validation tests for initial revision, linear supersession, exact identity/scope, contiguous versions, duplicate/cross-chain rejection and explicit separation from counter-offers;
- documentation and a future persistence contract proposal.

This decision does **not** authorize:
- schema/migration, persistent revision repository, API/write activation, permission/grant, audit action or production runtime change;
- external mailbox/provider ingestion, supplier contact, RFQ dispatch or negotiation messages;
- automatic expiry state transitions, supplier authenticity conclusions, quote acceptance, contract, purchase/sale commitment, payment or shipment.

Persistent repository implementation, same-UoW append/current-projection update, durable audit/read-back, API composition and production use remain gated by W1/#521, DB2-L/#1358 and TIA Production/#455. No gate is closed by this decision.

## 6. Acceptance criteria for the pure domain slice

1. Revision 1 is valid only as INITIAL with no predecessor/supersession reference.
2. A supplier replacement is valid only as revision N+1 and explicitly references/supersedes revision N.
3. A chain rejects duplicate IDs/numbers, gaps, branching, wrong predecessor and mismatched offer/request/counterparty/scope. Supplier revision_number is independent of the Offer record version captured in its snapshot.
4. Every revision retains its own source reference and evidence set; changing them does not mutate earlier snapshots. Tests prove Offer.version may differ from revision_number.
5. Counter-offers cannot be represented as supplier revisions.
6. Expiry is not silently inferred from missing/ambiguous time values and does not mutate history.
7. No persistence, API, external communication or production behavior is introduced.

**Decision:** OFR-03 is resolved for the pure domain semantics only. Persistence/runtime implementation remains gated as stated above.
