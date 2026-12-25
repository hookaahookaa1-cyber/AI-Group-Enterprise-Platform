# TIA–D07 Opportunity Linkage Contract — Design Proposal

> **Superseded for conceptual cardinality and link semantics:** `DEC-TIA-D07-LINKAGE-001` (2026-12-19) selected an explicit many-to-many `CONTRIBUTES_EVIDENCE_TO` association between TIAIntakeSignal and canonical D07 OpportunityRecord. The decision preserves independent lifecycles, forbids automatic promotion/synchronization and requires exact-scope authorization, evidence, idempotency and immutable link history. This 9 December proposal remains historical design lineage only; it is not the current source of conceptual linkage decisions. Runtime association, schema, API, permission and production behavior remain unapproved/gated by W1/#521, DB2-L/#1358 and TIA Production/#455.


**Date:** 2026-12-09  
**Related work:** Issue #1053; source-to-code review merged in PR #1194  
**Status:** HISTORICAL DESIGN PROPOSAL — CONCEPTUAL LINKAGE DECISION SUPERSEDED; NO RUNTIME CONTRACT OR IMPLEMENTATION  
**Baseline:** `main` at `f94256128c94750ae6bdb8110bc51679ce93eb31`

## 1. Purpose

Define the boundary between TIA-owned commercial workflow records and the Group's canonical opportunity identity/lifecycle in D07. This proposal is intended to make the next design decision explicit before any schema or runtime implementation.

It does not create a second opportunity master, change an existing System of Record, authorize cross-company access, or accept any W0–W7 gate.

## 2. Source-backed authority

The following are treated as existing source decisions/findings, not new proposals:

1. DEC-TIA-DATA-002 assigns the temporary TIA commercial Data Owner role to EMP-001, with D01 workflow stewardship and D02 technical custody. Its declared TIA boundary includes TIA request/opportunity/commercial pipeline records.
2. Appendix B identifies D07 as the canonical Group opportunity register/lifecycle and directs capability-led opportunity intake toward D07.
3. The merged TIA source-to-code review (PR #1194) reconciles these scopes: D07 owns the canonical Group opportunity identity and lifecycle; TIA owns its commercial request/deal workflow records and links them to D07 where the Group opportunity process applies.
4. Current TIA `TradeRequest` and `DiscoveryCandidate` are request-bound. D07 `OpportunityRecord` currently requires buyer/problem-shaped fields and evidence-backed stage transitions.

The exact TIA-to-D07 cardinality and projection/synchronization contract remain unresolved. This document does not silently settle them.

## 3. Record boundary

| Record concept | Proposed authority/boundary | Must not be treated as |
|---|---|---|
| Group Opportunity identity and lifecycle | D07 canonical Group record | A TIA request or offer |
| TIA Trade Request | TIA commercial request record; preserves buyer-originated need and requirements | A Group Opportunity identity |
| TIA Commercial Case / deal workflow | TIA commercial workflow record(s), subject to the approved TIA ownership register | A second Group Opportunity master |
| TIA discovery candidate | TIA source-linked candidate scoped to a request under the current demand-led flow | A qualified supplier, confirmed demand or D07 opportunity by itself |
| Capability/market-gap signal | Proposed TIA intake record for a sourced capability/resource/market signal; not yet implemented | A fabricated TradeRequest or proven buyer demand |
| D07 projection in TIA | Read-only, purpose-bound reference/snapshot only if separately authorized | A new authoritative copy of D07 lifecycle state |

### Boundary rule

A TIA record may exist without a D07 link while it is a request, research item or unqualified commercial lead. When a signal is promoted into the Group opportunity process, it must reference the existing/new D07 canonical identity. Promotion must not create a duplicate identity when a matching D07 opportunity already exists.

## 4. Link cardinality — decision required

The source material does not settle whether the linkage is one-to-one, one-to-many or many-to-many. The following options require an Owner/Business Data Owner decision before implementation:

- **Option A — one TIA commercial case to one D07 opportunity:** simplest, but may not represent one Group opportunity served by multiple TIA requests or commercial cases.
- **Option B — many TIA commercial cases to one D07 opportunity:** supports multiple buyer requests, supplier workstreams or TIA deal records contributing to one Group opportunity; requires explicit rules for scope, aggregation and separation.
- **Option C — many-to-many association:** most flexible, but materially increases lifecycle, authorization, reporting, deduplication and attribution complexity.

No option is approved by this proposal. A future decision must define:
- whether a TIA request may relate to more than one D07 opportunity;
- whether multiple TIA requests/cases may relate to one D07 opportunity;
- whether links are direct or mediated by a TIA commercial-case record;
- how cross-Business/Company scope is represented and authorized;
- how splits, merges, duplicate resolution, unlinking and historical links are audited.

**Safe interim behavior:** do not infer cardinality in code; do not create an automatic link; retain source references and permit no cross-scope projection until the relevant authorization contract is accepted.

## 5. Proposed minimum link envelope

If and when approved, a link should carry at least the following semantic fields. These are design fields, not a schema or permission grant:

| Field | Meaning |
|---|---|
| `tia_record_type` / `tia_record_id` | Exact TIA record being linked |
| `d07_opportunity_id` | Canonical D07 identity |
| `scope` | Source and target Company/Business scope; never inferred from a user interface |
| `link_type` | Explicit relationship meaning (for example originated-by, contributes-to, fulfills, or derived-from); controlled vocabulary remains to be approved |
| `link_status` | Proposed lifecycle for the association, distinct from either record's own status |
| `source_refs` / `evidence_refs` | Evidence supporting the association and promotion |
| `created_by` / `created_at` | Attributable creation metadata |
| `reviewed_by` / `reviewed_at` | Required only where the approved promotion policy requires review |
| `version` | Optimistic concurrency/version control |
| `supersedes` / `superseded_by` | Optional audited correction/replacement chain |

Do not store a mutable copy of D07 stage, Owner approval or Group forecast as authoritative TIA fields. If a read projection is later approved, it must identify its source version and observation time and remain explicitly non-authoritative.

## 6. Origin mode and capability-led intake

The design must distinguish at least these origins:

- **Demand-led:** grounded in an actual buyer request or buyer-originated requirement.
- **Capability-led:** grounded in a sourced capability, resource, service, geography or market-gap signal; buyer/need fields may remain unknown or hypotheses.
- **Hybrid:** both a sourced capability signal and actual demand evidence exist, with each claim retaining its own provenance.

Origin mode is descriptive metadata, not proof of qualification.

A capability-led signal must not be inserted into the current request-bound discovery path by fabricating a buyer, customer problem, quantity, forecast or TradeRequest. D07's current required fields must not be populated with guesses to force acceptance. Until D07 has an approved way to represent this origin honestly, the signal remains in a TIA-side intake/research state and is not promoted.

When actual buyer-need evidence is later obtained, record it as new evidence and use the common demand-led processing path; preserve the earlier capability-led origin and history.

## 7. Lifecycle and synchronization principles

1. TIA and D07 retain separate lifecycles. A status change in one system does not silently advance the other.
2. Promotion to D07 is an explicit command/decision with actor, time, scope, reason and evidence.
3. D07 stage transitions continue to obey D07's existing evidence and Owner-approval rules.
4. TIA request, candidate, offer, verification and analysis states continue to obey their own domain rules.
5. Link creation/update must be idempotent and concurrency-safe; retries must not create duplicate associations.
6. Unlink, split, merge and duplicate resolution must be explicit audited actions; never hard-delete history needed to explain prior attribution.
7. Conflicts are surfaced for review. Neither side silently overwrites the other's authoritative fields.
8. No event-driven synchronization is implemented or authorized by this proposal.

## 8. Evidence, ownership and authorization

- TIA owns the provenance of its own commercial request, research, candidate, offer and analysis records under DEC-TIA-DATA-002.
- D07 remains authoritative for the Group opportunity identity, Group opportunity stage, Group-level review and Owner approval evidence.
- The external source/issuer remains authoritative for the statement it originated; TIA stores its observation and assessment.
- D01 stewardship applies to workflow completeness and hand-offs; EMP-001 remains the temporary TIA commercial Data Owner; D02 is technical custodian.
- Legal rights and agreements remain D05-owned records. Financial interpretation and finance records remain D06-owned.
- This proposal grants no Group Intelligence cross-company read, Company/Business access, API permission or production role. W1 authorization/audit contracts remain prerequisites.
- Any future projection or handoff must use exact-scope authorization and attributable audit. No access is inferred from a link's existence.

## 9. Acceptance scenarios for a future implementation

These are test requirements to be refined after the decisions in §4; they are not claims of current implementation.

1. Demand-led TIA request links to an existing D07 opportunity without creating a duplicate.
2. Multiple TIA requests/cases are handled according to the approved cardinality rule.
3. A capability-only signal with no buyer need remains representable without fabricated demand.
4. A capability signal can be promoted only when the D07 representation and promotion criteria are approved and required evidence is present.
5. D07 stage/approval changes do not mutate TIA request or offer state.
6. TIA offer/verification changes do not mutate D07 stage or Owner approval.
7. Duplicate link submission and retry are idempotent.
8. Concurrent link edits detect version conflicts.
9. Split, merge, unlink and duplicate resolution preserve audit history and attribution.
10. Cross-Company/Business access is denied unless the exact W1-approved purpose/scope authorization exists.
11. Missing or conflicting evidence blocks promotion where required and produces an actionable review item.
12. Legacy TIA requests and D07 opportunities remain readable after any future additive migration.

## 10. Decisions required before implementation

| Decision | Accountable authority / contributors | Status |
|---|---|---|
| Confirm TIA commercial record vs D07 Group opportunity boundary | EMP-001 temporary TIA Data Owner; Group Owner authority as applicable | Boundary documented; formal linkage contract pending |
| Choose link cardinality and mediation record | EMP-001 / Owner decision | OPEN |
| Approve link-type vocabulary and promotion criteria | TIA commercial Data Owner with D01/D03; D07 owner/steward | OPEN |
| Define D07 support for capability-led origin without fabricated demand | D07 owner/steward; Group Owner authority | OPEN |
| Define exact-scope access, audit and projection contract | D02 under W1; relevant data owners | BLOCKED by W1 acceptance |
| Confirm classification, retention and field-level freshness | Data Owner with D05/D02 as applicable | OPEN |
| Define legal-right and remuneration references | D05 (legal) and D06 (financial) with TIA Data Owner | OPEN |

## 11. Explicit non-goals and phase controls

- No code, schema, API, database migration, event, permission, provider, credential, deployment or production change.
- No new master, Agent, department, architecture ID or phase.
- No standalone Contract & Entity Intelligence Agent.
- No automatic HS/customs classification, certification, licensing, market-access or capacity conclusion.
- No principal trading, stock ownership, commission, agency, brokerage, fee entitlement or binding commitment inference.
- No external provider activation, external data transfer, outreach, RFQ dispatch, paid usage or procurement.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted. TIA commercial runtime integration remains sequenced after W7.

## 12. Disposition

This is a decision-ready design proposal for the TIA–D07 boundary, not an approved implementation contract. The next implementation work should not begin until the cardinality, promotion/origin semantics and authorization dependencies are resolved by their accountable authorities.
