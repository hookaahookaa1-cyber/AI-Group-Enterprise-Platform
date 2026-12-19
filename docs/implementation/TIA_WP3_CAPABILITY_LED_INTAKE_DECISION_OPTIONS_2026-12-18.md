# TIA WP-3 Capability-Led Intake — Decision Options and Recommended Defaults

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-3  
**Status:** DECISION SUPPORT — RECOMMENDATIONS ONLY; NOT AN APPROVED RUNTIME CONTRACT  
**Baseline:** `main` at branch creation  
**Inputs:** `TIA_CAPABILITY_LED_OPPORTUNITY_INTAKE_SOURCE_RECONCILIATION_2026-12-16.md`; `TIA_CAPABILITY_LED_INTAKE_AND_COMMERCIAL_STRUCTURE_PROPOSAL_2026-12-09.md`; `TIA_D07_OPPORTUNITY_LINKAGE_CONTRACT_PROPOSAL_2026-12-09.md`; `TIA_D07_REGISTER_STATUS_RECONCILIATION_2026-12-09.md`; WP-1/WP-2 source reviews and decision-options packets; DEC-TIA-DATA-002; W1/#521 and W7 phase controls.

## 1. Purpose and limits

WP-3 addresses a specific business gap: TIA must be able to capture and research a source-backed capability, resource, service, geography or market-gap signal even when no buyer request is known.

The current TIA discovery path is demand-bound: `DiscoveryIngestionService.run` requires a `TradeRequest` in `IN_DISCOVERY`; `DiscoveryCandidate` is created from that request and retains its request ID and exact scope. The current D07 `OpportunityRecord` requires buyer/problem-shaped fields, source/evidence references and a forecast, with existing evidence and stage/Owner approval controls. The current D07 Strategy implementation is a reference-level lifecycle, not proof of a complete/accepted Group strategic intake and intelligence feed.

This note turns the unresolved WP-3 decisions into bounded options and recommended defaults. It does **not** approve a signal aggregate, lifecycle, D07 representation, link cardinality, data classification, retention, access, provider or runtime implementation. All recommendations remain OPEN until attributable decisions by the named authorities.

## 2. Non-negotiable invariants

1. Do not weaken the current request-led `TradeRequest` / `DiscoveryIngestionService` path.
2. Do not fabricate a buyer, customer problem, purchase intent, quantity, price, forecast, demand or TradeRequest to represent a capability-only signal.
3. Do not create a second Group opportunity master. D07 remains the canonical Group opportunity identity/lifecycle when the Group opportunity process applies.
4. Do not assume that the current D07 `OpportunityRecord` can represent capability-only origin; its present required fields do not support that honestly.
5. Keep TIA intake/research lifecycle separate from D07 opportunity stages, TIA request/candidate/offer states and Owner approvals.
6. Reuse existing TIA evidence/claim/verification primitives where semantics fit; do not create a parallel evidence store.
7. Reuse the existing CounterpartyProfile identity and WP-2 capability assertions when resolved; do not create a second counterparty master.
8. Preserve original source wording, exact scope, uncertainty, conflicts and temporal context. Facts, source claims, inferences, hypotheses and unknowns are not interchangeable.
9. A capability signal, research hypothesis, proposed match or readiness state is not a qualified opportunity, Offer, commitment or authority to contact.
10. W1/#521 exact-scope authorization, durable audit, persistence, idempotency and recovery acceptance remain prerequisites for runtime write paths. W7 and production gates remain unchanged.

## 3. Recommended decision options

### OD-04.1 — Signal record ownership and system of record

**Options**

- A. Create a new Group-wide opportunity/signal master in TIA.
- B. Create a TIA-owned pre-opportunity intake record, with D07 retaining canonical Group opportunity identity/lifecycle after approved promotion.
- C. Extend `TradeRequest` and `DiscoveryCandidate` to accept capability-only origins.

**Recommended default: B.**

A capability-only signal exists before buyer demand is known and has different semantics from a TradeRequest or request-bound DiscoveryCandidate. A TIA-side intake record can preserve its provenance and research lifecycle without fabricating demand. D07 remains canonical for Group opportunity identity and lifecycle when the D07 process applies. This is a proposed TIA SoR boundary, subject to EMP-001 confirmation and W1 custody controls; it is not an approved table or aggregate.

**Authority:** EMP-001 temporary TIA commercial Data Owner; D01 workflow stewardship; D07 owner/steward for Group promotion boundary; D02 technical custody after W1.

### OD-04.2 — Origin model and provenance

**Options**

- A. One mutable origin field that changes from capability-led to demand-led when a buyer is found.
- B. Immutable origin history with separate, independently sourced demand and capability evidence; a derived current composition may be hybrid.
- C. Infer origin from the current presence of buyer/request fields.

**Recommended default: B.**

Candidate origin modes:
- `DEMAND_LED`: actual buyer-originated request/need supported by source and evidence.
- `CAPABILITY_LED`: sourced capability/resource/service/geography/market-gap signal; buyer and demand may remain unknown.
- `HYBRID`: both demand and capability evidence exist independently.

Origin is provenance, not qualification. If demand is later discovered, append its evidence and preserve the initial capability-led origin; do not rewrite history or merge the two evidence chains. A derived hybrid classification must follow an approved transition rule.

**Authority:** EMP-001; D01 workflow; D03 source/evidence appraisal.

### OD-04.3 — Signal kinds and category vocabulary

**Options**

- A. Use free text as the canonical kind.
- B. Approve a small controlled signal-kind vocabulary with a preserved original source phrase and optional unresolved category.
- C. Reuse D07 opportunity stages as signal kinds.

**Recommended default: B.**

Potential kinds for review (not an approved exhaustive list): capability/resource; service coverage; geographic/route presence; asset/facility; market gap; supply-side concentration; sourcing/distribution opportunity; and other source-backed commercial signal. The source phrase remains immutable and category mapping is a separate reviewed assertion. D07 lifecycle stages must not be reused as TIA signal kinds.

**Authority:** EMP-001; D01; D03; D07 steward for any category mapped to D07 intake.

### OD-04.4 — Facts, claims, inferences, hypotheses and unknowns

**Options**

- A. Store one narrative summary and a confidence score.
- B. Separate source facts/claims, TIA inferences, hypotheses, unknowns and conflicts, each with provenance and review state.
- C. Treat all extracted fields as verified once captured.

**Recommended default: B.**

Each material statement should retain its origin type, exact source wording or source reference, evidence reference, scope, collection/observation time, author/assessor and status. An inference must identify its supporting inputs and remain an inference. A hypothesis must not be presented as a buyer, demand, forecast or fact. Unknowns and contradictory statements remain visible; missing values are not filled by model guesswork.

**Authority:** EMP-001; D03 for provenance and source appraisal; D01 for workflow review.

### OD-04.5 — Source/evidence reuse and authority

**Options**

- A. Copy source documents and evidence into a WP-3-specific repository.
- B. Reference existing TIA EvidenceItem/ClaimAssessment/VerificationCheck records where their semantics fit; preserve external source authority and source ownership.
- C. Treat URL presence or website inspection as verification.

**Recommended default: B.**

The external source/issuer remains authoritative for its own statement. TIA records its observation and assessment. A company website can evidence that a statement was published, but does not independently prove operating capacity, stock, title, authority, current route coverage or legal eligibility. Reuse D03 records only through an approved D03 contract; no direct repository access, writes or new D03 source master are implied.

**Authority:** D03 for source/evidence ownership and appraisal; EMP-001 for TIA commercial use; D02 for technical integration after W1.

### OD-04.6 — Linkage to WP-1 and WP-2 records

**Options**

- A. Embed product, counterparty and capability data into each signal as mutable snapshots.
- B. Use optional references to resolved Product/Service identities, existing CounterpartyProfile and scoped capability assertions; preserve source wording and snapshots.
- C. Require every signal to resolve to a product and counterparty before capture.

**Recommended default: B.**

A signal may begin with unresolved product, counterparty or service identity. References should be optional until resolved and governed. Where a reference exists, it must not overwrite the original source phrase or historical evidence. Capability assertion status and its freshness must travel with the reference; a profile role is not capability proof. This recommendation depends on WP-1/WP-2 contracts remaining OPEN until approved.

**Authority:** EMP-001; D03; WP-1/WP-2 stewards; D02 after W1.

### OD-04.7 — Signal lifecycle and transition authority

**Options**

- A. Reuse D07 OpportunityStage for all intake and research.
- B. Approve a separate TIA signal lifecycle with explicit transition actor, evidence and audit requirements.
- C. Keep an unstructured inbox with no state.

**Recommended default: B.**

Illustrative states for decision review only: CAPTURED, TRIAGED, RESEARCHING, EVIDENCE_REVIEW, QUALIFICATION_REVIEW, READY_FOR_D07_REVIEW, LINKED_TO_D07, REJECTED and ARCHIVED. State names, transition guards, roles, required evidence, re-open/correction behavior and terminal semantics remain unapproved. `READY_FOR_D07_REVIEW` means submitted for D07 review only; it does not create or qualify a D07 opportunity. `LINKED_TO_D07` may be used only after a confirmed, authorized canonical link exists.

**Authority:** EMP-001 and D01 for TIA workflow; D07 owner/steward for D07 handoff; D02 for audit/state enforcement after W1.

### OD-04.8 — Deduplication, identity and conflict handling

**Options**

- A. Auto-merge signals based on normalized names, URLs or model similarity.
- B. Deterministic same-scope duplicate candidates with human-reviewed merge/split and immutable lineage.
- C. Never detect duplicates.

**Recommended default: B.**

Duplicate detection may propose a match using source identity, subject, time and exact scope, but must not auto-merge ambiguous signals. Preserve original origins, evidence and versions through merge/split. A signal duplicate is not automatically a duplicate D07 opportunity; D07 canonical identity resolution belongs to D07's approved process. Cross-Business deduplication must not disclose or combine records without exact-purpose authority.

**Authority:** EMP-001; D03 for source identity; D07 steward for D07 duplicate decisions; D02 after W1.

### OD-04.9 — D07 promotion representation and eligibility

**Options**

- A. Insert a capability-only signal into current `OpportunityRecord` with placeholder buyer/problem/forecast values.
- B. Keep the signal TIA-side until D07 owner/steward approves a truthful capability-led representation and promotion criteria.
- C. Create a parallel TIA Group opportunity record and synchronize it with D07 later.

**Recommended default: B.**

The present D07 `OpportunityRecord` requires buyer/problem/solution/forecast fields and evidence-backed stage transitions. Do not invent values or bypass D07 controls. Do not create a parallel Group opportunity master. D07 must decide whether to extend its canonical representation or provide another approved pre-opportunity intake construct, and what evidence and approvals are required for promotion.

**Authority:** D07 owner/steward and Group Owner authority; EMP-001 for TIA source record and handoff; D02 for approved integration.

### OD-04.10 — TIA–D07 link cardinality and link types

**Options**

- A. One TIA intake record to one D07 opportunity.
- B. Many TIA records to one D07 opportunity.
- C. Many-to-many associations.

**Recommended default: no selection until an attributable owner decision.**

The existing linkage proposal explicitly leaves cardinality unresolved. Each option has material implications for multi-Business scope, multiple signals contributing to one opportunity, one signal supporting multiple opportunities, deduplication, reporting, attribution, split/merge, authorization and lifecycle. The next valid step is a decision by EMP-001 and D07/Group authority, not an implementation assumption.

The approved contract must also choose link types (e.g. originated-by, contributes-to, fulfills, derived-from), mediation record if any, cross-scope policy, unlink/split/merge semantics, source/target versions and idempotency. A link is not permission to read either record.

**Authority:** EMP-001; D07 owner/steward; Group Owner for Group-level authority; D02 under W1.

### OD-04.11 — Projection, synchronization and lifecycle independence

**Options**

- A. Mirror D07 fields/stages into mutable TIA fields and synchronize automatically.
- B. Keep lifecycles independent; allow only an explicitly approved, read-only, purpose-bound projection with source version and observed time.
- C. Do not expose any D07 projection.

**Recommended default: B as a future option, but no projection until separately authorized.**

D07 remains authoritative for Group opportunity identity, stage, Group-level review and Owner approval. TIA remains authoritative for its intake, request, offer and analysis records. A projection, if approved, is non-authoritative, versioned and observed-at; it must never silently advance either lifecycle. No event-driven synchronization is authorized by this packet.

**Authority:** D07 owner/steward; EMP-001; D02 under W1; Group Owner as applicable.

### OD-04.12 — Classification, purpose, retention and external transfer

**Options**

- A. Treat publicly sourced signals as unrestricted.
- B. Keep field classification, permitted purpose, audience, retention and transfer UNASSESSED until D05 and the Data Owner decide.
- C. Reuse other department classifications as universal TIA policy.

**Recommended default: B.**

Public availability does not itself authorize storage, profiling, cross-Business reuse, provider transfer, disclosure, outreach or indefinite retention. D05 governs applicable classification/privacy/retention/transfer policy; EMP-001 approves business purpose and audience; D03/source owners govern source terms and provenance; D02 enforces accepted policy after W1.

**Authority:** D05; EMP-001; D03; D02 within mandate.

### OD-04.13 — Intake channels and external research

**Options**

- A. Enable live web crawling, mailbox ingestion and paid data providers as part of signal capture.
- B. Define a channel-neutral signal contract first; enable each source/channel only under its own authority, classification, credentials, provider and external-transfer approval.
- C. Permit manual capture only forever.

**Recommended default: B.**

The intake record should not assume a particular source channel. No new crawler, mailbox connector, paid provider, credential, external data transfer, RFQ, supplier outreach or procurement is authorized by WP-3 decision preparation. Existing provider/ToolBroker controls remain unchanged. Any future channel needs its own approval, task purpose, source policy, identity, data classification and audit contract.

**Authority:** EMP-001; D03; D05; D02; relevant Owner for spend/credentials/data transfer.

## 4. Proposed semantic boundary

If approved later, the domain responsibilities remain distinct:

1. **Signal:** a TIA-owned, source-backed pre-opportunity intake/research subject.
2. **Demand:** a buyer-originated requirement; represented through the existing TradeRequest path when actually evidenced.
3. **Capability:** a scoped assertion attached to an existing CounterpartyProfile, under WP-2.
4. **Product/Service reference:** resolved identity/specification under WP-1.
5. **Evidence/assessment:** source and claim review using existing TIA/D03 boundaries.
6. **Hypothesis:** a research proposition with supporting inputs and explicit uncertainty.
7. **D07 opportunity:** canonical Group identity/lifecycle after D07's approved representation and promotion.
8. **TIA commercial case/deal:** a distinct TIA workflow record under the ownership register; not a second D07 identity.
9. **Offer/stock/capacity/availability:** separate domains; no inferred equivalence.
10. **Commercial rights/remuneration:** WP-4/D05/D06 governed records; never inferred from a signal or link.

## 5. Acceptance scenarios required after decisions

These are future test requirements, not tests executed or passed by this document.

- WP3-001: capability-only signal is representable with buyer, problem, demand, quantity, price and forecast all unknown.
- WP3-002: existing demand-led TradeRequest and DiscoveryIngestionService path remains unchanged.
- WP3-003: no synthetic TradeRequest or DiscoveryCandidate can be created from a capability-only signal.
- WP3-004: hybrid origin preserves independent demand and capability source/evidence chains and original origin history.
- WP3-005: facts, source claims, inferences, hypotheses, unknowns and conflicts remain distinguishable and attributable.
- WP3-006: optional WP-1/WP-2 references do not overwrite source wording or historical snapshots.
- WP3-007: stale, conflicting, unverified or unknown capability claims cannot be silently promoted as current facts.
- WP3-008: ambiguous duplicate candidates are not auto-merged; merge/split preserves lineage and scope.
- WP3-009: READY_FOR_D07_REVIEW does not create or advance a D07 opportunity.
- WP3-010: promotion fails closed unless D07 representation, evidence criteria, owner acceptance, link cardinality/type and exact-scope authorization are approved.
- WP3-011: D07 stage/Owner approval and TIA signal/request/offer states remain independent.
- WP3-012: link retries are idempotent; concurrent link edits detect version conflicts; split/unlink/merge remain attributable.
- WP3-013: a D07 projection, if later authorized, is read-only, source-versioned and observed-at; no silent lifecycle sync.
- WP3-014: cross-Business access and provider transfer are denied absent exact W1 and separate source/channel approvals.
- WP3-015: audit failure, persistence failure, retry, restart, correction, archive and rollback meet the subsequently approved W1 contract.

## 6. Decision and dependency register

| Decision | Recommended disposition | Required authority | Status |
|---|---|---|---|
| TIA signal SoR vs existing record extension | B — TIA-side pre-opportunity intake | EMP-001; D01; D07 | OPEN |
| Origin and hybrid history | B — immutable provenance | EMP-001; D01; D03 | OPEN |
| Signal-kind vocabulary | B — controlled kinds plus original phrase | EMP-001; D01; D03 | OPEN |
| Facts/claims/inferences/hypotheses | B — explicit separate semantics | EMP-001; D03 | OPEN |
| Evidence/source boundary | B — reuse existing records/approved D03 contract | D03; EMP-001; D02 | OPEN |
| WP-1/WP-2 references | B — optional governed references | EMP-001; relevant stewards | OPEN |
| TIA lifecycle | B — separate state machine | EMP-001; D01; D07 for handoff | OPEN |
| Deduplication | B — reviewed merge/split | EMP-001; D03; D07 | OPEN |
| D07 capability-led representation | B — await D07 decision | D07 owner/steward; Group Owner | OPEN |
| TIA–D07 cardinality/link types | No default; explicit decision required | EMP-001; D07; Group Owner | OPEN |
| Projection/synchronization | B — future read-only projection only if approved | D07; EMP-001; D02 | OPEN |
| Classification/retention/transfer | B — await D05 and Data Owner | D05; EMP-001; D03; D02 | OPEN |
| Source channels/provider use | B — separate approval per channel | Owner; D03; D05; D02 | OPEN |
| Exact-scope authorization/audit/persistence | Existing #521 gate | D02 / Foundation / Owner-reserved authorities | OPEN / BLOCKING |
| W7 and production sequencing | Existing programme gate | Owner / programme authorities | NOT ACCEPTED |

## 7. Explicit non-authorizations

This packet does not:

- approve any recommended option, state, vocabulary, record, cardinality or D07 representation;
- appoint a permanent TIA Data Owner, D07 steward or taxonomy authority;
- create a signal model, repository, table, API, UI, Agent tool, migration, event, provider or integration;
- modify `TradeRequest`, `DiscoveryCandidate`, `OpportunityRecord` or their existing guards;
- create a parallel Group opportunity master or synchronize TIA and D07 lifecycles;
- grant cross-Business/Group Intelligence access, classification, retention, legal hold, export or transfer rights;
- authorize web crawling, mailbox ingestion, paid provider use, credentials, supplier contact, RFQ, outreach, procurement or external commitments;
- infer buyer demand, forecast, price, quantity, stock, capacity, legal rights, agency, brokerage, commission or principal-trading authority;
- close W0/W1/W7, accept W2–W7 or authorize TIA production.

**Disposition:** WP-3 now has a decision-ready option set. The next valid step is an attributable decision by EMP-001, D01 and D07/Group authority on signal ownership, D07 representation and linkage semantics, with D03/D05/D02 resolving their respective evidence, governance and W1 dependencies. Only then may a separately scoped implementation contract be prepared. W1/#521 remains OPEN / BLOCKING W2.


## 8. Current decision disposition — 2026-12-19

The bounded signal-record boundary and lifecycle semantics are no longer wholly open. They were decided under the delegated WP-3 records and implemented as a pure domain slice in PR #1696 (`8feccc7d0489df8dac52e3c13485a0c72b828c62`):
- TIAIntakeSignal is a separate capability/market research lead, not a TradeRequest, Offer or D07 OpportunityRecord.
- Public-source and direct-counterparty origins preserve source evidence; direct-counterparty origin requires an explicit counterparty and evidence attached to a counterparty referenced by the signal.
- Hypotheses remain explicit and separate from source facts; hypothesis evidence must be in the signal source-evidence set.
- Lifecycle transitions are pure and guarded; evidence review and D07 hand-off require evidence references; D07 hand-off also requires a prepared hand-off reference.
- WP-2 capability assertions referenced by a signal must match the exact Business scope, signal counterparty and evidence/claim set.

Exact-head TIA Operational Acceptance passed **157 tests, 1 warning**; D05 AST, DB2-L AST and Final Enterprise Batch/D01-D09 succeeded.

The following options in this document remain open decision support: D07 association record/cardinality and lifecycle independence; exact promotion eligibility and evidence threshold; whether/when a prepared hand-off becomes an actual D07 link; deduplication and identity-conflict resolution; broader intake channels; data classification beyond the bounded interim decision; retention, legal hold, deletion and external transfer. No D07 association/write, auto-promotion, API, persistence, permission or external research provider is implemented or authorized.
