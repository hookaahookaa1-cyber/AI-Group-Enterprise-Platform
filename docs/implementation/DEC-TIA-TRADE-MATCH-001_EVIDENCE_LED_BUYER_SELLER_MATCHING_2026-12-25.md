# DEC-TIA-TRADE-MATCH-001 — Evidence-Led Buyer/Seller Matching (Initial Pilot)

**Decision date:** 2026-12-25  
**Authority:** Owner's explicit direction in the TIA project conversation to implement buyer/seller matching and cross-trade deal facilitation; bounded design decisions by the assistant as Owner-delegated interim decision surrogate under DEC-AUTH-004.  
**Status:** APPROVED FOR PURE, NON-PERSISTENT, NON-BINDING MATCH-ASSESSMENT IMPLEMENTATION ONLY  
**Related:** DEC-TIA-WP2-CAPABILITY-001; DEC-TIA-WP2-EVIDENCE-001; DEC-TIA-WP3-INTAKE-001; W1/#521; DB2-L/#1358; TIA Production/#455.

## 1. Purpose

TIA must be able to identify potential commercial fit between a buyer-side trade request and a seller-side capability lead, and in the reverse direction identify potential buyer leads for a seller-side request. This includes import, export and cross-trade scenarios.

This decision authorizes the first bounded matching increment. It supersedes the earlier WP-2 "no matcher/ranking" non-authorization only to the following limited extent: a read-only, in-memory, non-binding potential-fit assessment may be produced from exact existing records and evidence references.

## 2. Direction of matching

- \`BUYER_FIRST\`: match the request to supplier-side \`CAPABILITY\` signals.
- \`SELLER_FIRST\`: match the request to buyer-side \`MARKET_GAP\` signals that explicitly reference a buyer/importer/distributor counterparty and contain demand or buyer-segment hypotheses.
- \`BALANCED\`: evaluate both sides independently; never combine a buyer lead and seller lead into a single verified pair without a separately recorded two-sided assessment.

The request's \`trade_type\` (import/export/cross_trade) does not override \`buyer_mode\`. They are distinct dimensions.

## 3. Permitted match inputs

- Exact-scope \`TradeRequest\`.
- Active \`ProductServiceIdentity\` and only canonical-name or explicitly CONFIRMED alias match.
- Exact-scope \`TIAIntakeSignal\` with explicit product-service reference.
- Existing \`CounterpartyProfile\` and role assertions.
- For supplier-side matching, explicit \`CounterpartyCapabilityAssertion\` linked to the product identity and referenced by the signal.
- Existing \`EvidenceItem\`, \`ClaimAssessment\` and \`VerificationCheck\` records when supplied; preserve their exact claim, scope and state.
- Existing signal hypotheses and source evidence references for buyer-side demand leads.

No web/provider retrieval, fuzzy semantic product matching, inferred alias, guessed counterparty, inferred geography or caller-supplied unsupported reference is allowed.

## 4. Output semantics

The first increment returns an immutable \`TradeMatchPacket\` for each potential counterparty-side fit:

- \`POTENTIAL_MATCH\`: exact product identity plus the appropriate party role and the required explicit supplier capability claim or buyer demand/segment lead are present.
- \`INSUFFICIENT_EVIDENCE\`: product identity is linked but the required role, capability, buyer-demand evidence or review inputs are missing.
- \`REJECTED\`: the relevant signal, counterparty or capability claim is explicitly rejected/closed.

Each packet carries:
- side (\`SUPPLIER\` or \`BUYER\`);
- request, signal, product identity and counterparty references;
- exact match basis (canonical name or confirmed alias);
- linked capability/evidence references;
- human-readable rationale, warnings and unresolved gaps.

**No numeric score, confidence percentage, ranking, automatic qualification, automatic acceptance, availability, stock, capacity commitment, legal eligibility or transaction recommendation is created in this increment.** A company profile marked VERIFIED does not make its capability or purchase intent verified.

## 5. Mandatory unresolved dimensions

Every packet must keep unresolved, unless separately supported by the exact input evidence:
- product grade/specification conformity;
- source-stated geography, goods origin, buyer location, destination, transit and route compatibility;
- capacity, current availability and quantity;
- price, currency, Incoterm, freight, insurance, tax, customs and other commercial terms;
- legal, licensing, regulatory, sanctions and market-access status;
- authority to negotiate, bind, accept or transact.

For cross trade, supplier country, goods origin, buyer country, destination and transit countries remain separate. No Egypt transit leg is inferred for a Peru/Morocco/Mauritania-to-China transaction.

## 6. Non-authorizations and technical boundary

This decision authorizes only pure in-memory domain logic and tests. It does not authorize:
- persistence, schema/migration, repository, API, UI write action or permission changes;
- W2 execution runtime, Group task activation or production composition;
- source selection, live D03 retrieval, model/provider transfer or paid provider use;
- outbound RFQ/email/message dispatch, automatic inbound mailbox/attachment ingestion or supplier contact;
- D07 opportunity creation/linking, offer acceptance, contract, purchase order, payment, shipment or other binding commitment;
- production deployment, cutover or release.

W1/#521 remains OPEN / BLOCKING W2. DB2-L/#1358 and TIA Production/#455 remain separate open gates.

## 7. Acceptance scenarios

1. **Polish apples import:** a buyer-first Egypt import request can produce potential supplier fits only from exact product identity and explicitly linked capability signals. Variety, grade, caliber, packing, origin and port remain unresolved unless evidenced.
2. **Egyptian coal export:** a seller-first export request can produce buyer leads only from a market-gap signal, explicit buyer-side counterparty role and evidence-backed demand/buyer-segment hypothesis. Market interest is not a purchase order.
3. **Crude fish oil cross trade:** a buyer-first request for a China buyer with supplier search countries Peru, Morocco and Mauritania can assess supplier leads without inferring Egypt transit; supplier/origin/buyer/destination/transit roles remain distinct.
4. **Balanced:** supplier and buyer signals are returned as separate packets and are not auto-paired.
5. **Safety:** cross-scope records, rejected signals, unconfirmed aliases, missing evidence and mismatched product identities cannot produce POTENTIAL_MATCH.
6. **Non-binding:** every result retains explicit gaps; no score/rank/verification/acceptance/deal state is emitted.

## 8. Follow-on decisions

After this pure assessment passes tests, later work may propose persistence/API integration only after W1, DB2-L, WP-2 and TIA Production gates are accepted. A separately approved D07 linkage and deal-lifecycle contract is required before a matched pair can become a Group opportunity or transaction record.

**Disposition:** Proceed with the pure, evidence-led match-assessment increment. Do not infer or activate any downstream commercial action.
