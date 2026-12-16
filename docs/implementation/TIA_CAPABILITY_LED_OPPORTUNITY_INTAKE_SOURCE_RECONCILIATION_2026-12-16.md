# TIA WP-3 Capability-Led Opportunity Intake — Current Source-to-Contract Reconciliation

**Date:** 2026-12-16  
**Work item:** Issue #1053, WP-3  
**Status:** SOURCE-TO-CODE RECONCILIATION / DECISION PREPARATION — NOT AN APPROVED RUNTIME CONTRACT  
**Reviewed baseline:** `main` at `ba3a372d569785435c62e8c16204d6b2f1fdeb39`  
**Inputs:** TIA Capability-Led Intake & Commercial Structure proposal (2026-12-09); TIA–D07 Opportunity Linkage proposal (2026-12-09); TIA Commercial Domain Implementation Package Map (2026-12-09); WP-1 Product/Service reconciliation (2026-12-16); WP-2 Counterparty Capability audit (2026-12-16); D07 status reconciliation (2026-12-09); current TIA discovery/evidence and D07 Strategy source.

## 1. Disposition

WP-3 is a distinct TIA-side intake capability for sourced capability, resource and market-gap signals. It is not a second Group opportunity engine and it must not be implemented by weakening the existing demand-led discovery workflow.

The inspected current-main source supports these conclusions:

1. TIA discovery ingestion is request-bound: it requires an existing `TradeRequest` in `IN_DISCOVERY`.
2. TIA `DiscoveryCandidate` is created from a `TradeRequest` and retains that request ID and exact scope.
3. D07 `OpportunityRecord` currently requires buyer/problem-shaped fields and verified source/evidence references. Its service verifies discovery evidence before creation and applies D07's existing stage/approval controls.
4. The D07/TIA linkage proposal leaves link cardinality, promotion semantics and capability-led D07 representation unresolved.
5. WP-1 and WP-2 now have current-main source reconciliations, but their proposed runtime reference/capability contracts remain unapproved.

**Disposition:** the safe next step is to define the TIA signal semantics and dependency contract while leaving the signal aggregate ownership/SoR, D07 promotion and W1 access/audit dependencies open. No runtime model, persistence, API, migration, provider or promotion implementation is authorized by this reconciliation.

## 2. Current-main source facts

| Source | Observed behavior | WP-3 implication |
|---|---|---|
| `src/tia/discovery/ingestion.py` — `DiscoveryIngestionService` | Ingests sourced candidate seeds; it does not perform web search itself. Its request path requires a `TradeRequest` in `IN_DISCOVERY`. Provider execution additionally uses the existing Foundation-authorized execution context, exact request/task scope, discovery role, public-data classification, external-transfer constraints, provider registration and ToolBroker boundary. | Do not route capability-only signals through this service by manufacturing a request. Do not weaken its existing guards. |
| `src/tia/discovery/models.py` — `CandidateSeed` / `DiscoveryCandidate` | Candidate seed includes legal name, country, roles, source URL/name and discovery time. `DiscoveryCandidate.from_seed` requires a `TradeRequest`, copies its request ID and scope, and retains source details. | Candidate is a request-bound discovery result, not a general opportunity signal or capability record. |
| `src/tia/requests/models.py` — `TradeRequest` | Requires a product, buyer mode, target-country tuple, title, creator and exact Group/Business scope. It contains request status and trade/geography/quantity fields. | A capability-led signal with no buyer-originated requirement must not be represented as a synthetic TradeRequest. |
| `src/tia/evidence/models.py` — `EvidenceItem` / `ClaimAssessment` | Existing scoped evidence and claim-assessment primitives preserve source and assessment context. | Reuse these evidence records and their approved integration boundary; do not create a parallel evidence store. |
| `src/tia/companies/models.py` — `CounterpartyProfile` | Existing identity/role profile with exact scope and source references. | A signal may refer to an existing counterparty profile when resolved; do not create a second counterparty identity. |
| WP-1 reconciliation | Product/service identity, classification assertion, alias and specification revision are separate conceptual responsibilities; request/offer snapshots remain intact. | WP-3 may reference Product/Service identity/specification only when resolved and governed; preserve original source wording and unknowns. |
| WP-2 reconciliation | Capability assertions are proposed as scoped claims attached to `CounterpartyProfile`, reusing evidence and claim review. Role, capability, verified capability, capacity, availability, stock and offer quantity remain distinct. | WP-3 consumes capability claims with their evidence and assessment state; it must not treat a role, profile status or unreviewed claim as verified capability or availability. |
| `src/group_operating_systems/strategy/models.py` — `OpportunityRecord` | Requires non-empty `market`, `geography`, `customer_problem`, `target_buyer_segment`, `proposed_solution`, `currency`, source/evidence tuples and a non-negative forecast. | The current model cannot honestly encode a capability-only signal with unknown buyer/problem/forecast without fabricated values. |
| `src/group_operating_systems/strategy/service.py` — `create_opportunity` | Requires the authenticated preparer, Discovered stage, non-empty source/evidence references and successful evidence verification in exact scope. Existing stage progression and Owner approval rules remain in force. | A TIA-side signal is not itself eligible for D07 creation. Do not insert placeholder buyer fields or bypass D07 evidence/stage controls. |
| `SQLiteStrategyRepository` | Persists the existing Strategy record types, including `opportunity`, with exact scope and optimistic version checks. | This is an existing D07 Strategy implementation, not permission to create a parallel TIA opportunity register or to assume the unresolved cross-system link contract. |

These are source observations, not proof of deployed production composition, complete Group Intelligence feeds or accepted operational readiness.

## 3. D07 authority and representation boundary

The repository contains two complementary but non-equivalent facts that must remain explicit:

- The D07 Strategy source contains a tested `OpportunityRecord` model and evidence-gated lifecycle implementation.
- The D07 Department Operating Specification is still marked **Draft for enterprise capability audit**. The 2026-12-09 D07 status reconciliation records that the complete Group strategic opportunity register/intelligence feed is not established or accepted, and that capability-led intake without fabricated demand remains unimplemented.

Appendix B establishes the strategic direction for Group Intelligence and opportunity creation, while the D07/TIA linkage proposal records the remaining unresolved representation and link contract. This reconciliation does not elevate a reference implementation into an accepted Group-wide production register, select a competing system of record, or revise D07 authority.

**Interim rule:** TIA may retain a source-backed intake/research signal within an approved TIA-side workflow only after its ownership, classification, retention and W1 contracts are decided. Promotion to D07 remains blocked until D07's owner/steward accepts a truthful capability-led representation and the TIA–D07 link contract is approved.

## 4. Signal semantics — conceptual contract only

The 2026-12-09 proposal's conceptual `TIAOpportunitySignal` is a useful semantic starting point, not an approved class or table. If approved later, a signal should preserve:

- stable signal identity and version;
- exact Group/Company/Business scope;
- immutable original origin and source wording;
- signal kind and geography/context only to the precision actually supported;
- references to resolved Product/Service identities/specifications and CounterpartyProfile/capability assertions;
- source, evidence, collection/observation times and source owner where known;
- facts, source claims, inferences, hypotheses, unknowns and conflicts as distinct categories;
- proposed research/verification task, accountable owner and review state;
- optional D07 reference only after the approved promotion and link process.

Candidate origin modes remain:

| Mode | Required meaning | Must not infer |
|---|---|---|
| `DEMAND_LED` | Actual buyer-originated request/need with source, scope and evidence. | A supplier or capability discovery alone is not buyer demand. |
| `CAPABILITY_LED` | Sourced capability/resource/service/geography/market-gap signal. Buyer and demand may be unknown. | No invented buyer, customer problem, volume, price, forecast or purchase intent. |
| `HYBRID` | Independently sourced demand and capability claims are both present. | Do not merge their provenance or rewrite the original origin history. |

Origin is historical provenance, not a qualification status. When new demand evidence is later obtained, append it with its own source and assessment; preserve the original capability-led origin and record the transition to hybrid only under an approved state model.

A signal, hypothesis, proposed match or research task is not a qualified commercial opportunity, buyer request, offer, commitment or permission to contact a party.

## 5. Reuse and dependency contract

| Dependency | WP-3 consumption rule | Current disposition |
|---|---|---|
| WP-1 Product/Service references | Optional references only when identity/specification is resolved; preserve request/offer/source snapshots and source wording. Never infer customs or regulatory classification. | Source-to-contract reconciliation merged; taxonomy, namespaces, vocabularies, versioning, retention and W1 API/audit decisions remain open. |
| WP-2 Counterparty capability | Reference scoped capability claims attached to the existing CounterpartyProfile; carry claim-specific evidence, assessment and temporal context. | Source audit merged; capability model/vocabulary/dimensions/freshness and W1 decisions remain open. |
| TIA evidence/verification | Reuse EvidenceItem, ClaimAssessment and VerificationCheck where semantics fit; retain conflicts and review states. | Existing primitives present; no duplicate evidence or verification engine. |
| Layered research planner | Use only as a non-persistent planning aid for exact request-bound geography/product requirements currently supported by its contract. | PR #1598 is planning-only; it does not provide capability-led signal persistence or source selection. |
| D03 | Consume only through the approved D03 contract; D03 remains owner of its source/evidence records and coverage vocabulary. | No direct repository access, D03 writes, source selection or new source master. |
| D07 | Promotion/reference only through an approved capability-led representation, cardinality, link-type, projection, authorization and audit contract. | Blocked by unresolved decisions in the D07/TIA linkage proposal and W1. |

No dependency authorizes external search, provider activation, paid usage, confidential-data transfer, RFQ, supplier outreach or commercial action.

## 6. Lifecycle boundary

The 2026-12-09 proposal suggests TIA-side intake states such as CAPTURED, TRIAGED, RESEARCHING, EVIDENCE_REVIEW, QUALIFICATION_REVIEW, READY_FOR_D07_REVIEW, LINKED_TO_D07, REJECTED and ARCHIVED. These remain illustrative until the accountable owner approves a state machine, transition authority, audit events and persistence contract.

If approved, TIA intake states must remain distinct from D07 opportunity stages and from TIA TradeRequest/DiscoveryCandidate/Offer states. In particular:

1. `READY_FOR_D07_REVIEW` means only that the TIA signal is submitted for D07 review; it is not a D07 opportunity.
2. `LINKED_TO_D07` may be set only after an approved link has been created and confirmed against the canonical D07 identity.
3. D07 stage changes must not silently mutate TIA signal/request/offer states.
4. TIA research, capability or offer changes must not silently advance D07 stage or Owner approval.
5. Rejection, archive, duplicate resolution and correction must preserve evidence lineage and history under the approved audit contract.

No event-driven synchronization or automatic promotion is implemented or authorized.

## 7. Decisions and blockers before runtime

| Decision / dependency | Accountable authority or contributor | Status |
|---|---|---|
| Signal aggregate versus extension of an existing TIA-owned record | EMP-001 temporary TIA commercial Data Owner; D01 workflow stewardship | OPEN |
| Signal candidate SoR, classification, retention and field-level ownership | TIA Data Owner with D02/D03 and applicable governance owners | OPEN |
| Origin immutability, facts/hypotheses/unknowns and transition semantics | TIA Data Owner; D01/D03 | OPEN |
| Signal deduplication, identity resolution, merge/split and conflict handling | TIA Data Owner; D03; relevant identity owners | OPEN |
| WP-1 taxonomy/reference contracts | TIA Data Owner and named taxonomy authority | OPEN |
| WP-2 capability assertion contract and category-specific dimensions | TIA Data Owner; D03; D02; D05 where legal meaning applies | OPEN |
| D07 capability-led OpportunityRecord representation and acceptance | D07 owner/steward and Group Owner authority | OPEN |
| TIA–D07 cardinality, link vocabulary, projection/synchronization and promotion criteria | TIA Data Owner; D07 owner/steward; D02 | OPEN |
| Exact-scope access, API, audit, persistence and recovery | D02 under accepted W1 contracts and relevant Data Owners | BLOCKED by W1 |
| TIA commercial runtime sequencing | Existing W7/TIA-after-W7 gate | BLOCKED; W2–W7 not accepted |

This document does not decide these matters by inference or silence.

## 8. Acceptance scenarios for a future authorized implementation

These are requirements to be converted into tests only after the decisions above; they are not claims that implementation or tests currently exist.

1. A capability-only signal is representable with no buyer, customer problem, demand quantity, price or forecast.
2. A demand-led request follows the existing `TradeRequest` / `DiscoveryIngestionService` path unchanged.
3. A capability-only signal cannot be coerced into a synthetic `TradeRequest` or `DiscoveryCandidate`.
4. A hybrid signal preserves independent demand and capability source/evidence chains and original origin history.
5. A capability claim references the existing CounterpartyProfile and retains claim/dimension-specific evidence and review state.
6. Product/Service references are optional and do not rewrite request, offer or source snapshots.
7. UNKNOWN, unverified, conflicting, stale and unsupported dimensions remain explicit; missing capacity is not zero or unlimited.
8. Duplicate signal handling is deterministic, scope-bound and auditable; ambiguous identity matches are not auto-merged.
9. A signal marked READY_FOR_D07_REVIEW does not create or advance a D07 opportunity.
10. D07 promotion is rejected unless capability-led representation, evidence, owner acceptance, deduplication, link cardinality/type and exact-scope authorization are approved.
11. D07 stage/Owner approval and TIA signal/request/offer states remain independent.
12. Provider invocation, external transfer and outreach remain blocked without their separate approvals and existing Foundation/ToolBroker controls.
13. Cross-Business access is denied absent exact-purpose authorization.
14. Audit, persistence, retry, crash/restart, correction, archive and rollback behavior meet the subsequently approved W1 contract.

## 9. Scope and validation statement

This reconciliation is documentation-only. It adds no runtime model, repository, service, migration, API, UI, permission, provider registration, external search, D03 write, outreach, D07 promotion, event synchronization or production behavior.

The inspected D07 Strategy workflow tests and the existing TIA discovery/evidence tests are relevant future acceptance foundations. **They were not executed as a new WP-3 test run for this document.** No test pass, runtime acceptance or phase-gate closure is claimed.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; TIA commercial runtime remains sequenced after accepted W7. CI success for this documentation change, if obtained, does not change those statuses.

## 10. Recommended next step

Obtain the named business/D07/W1 decisions before designing runtime tables or APIs. In parallel, WP-4's commercial dimensions may be reconciled as a separate source-to-contract review, but no contractual right, TIA agency/brokerage role, fee, commission entitlement, principal-trading authority or actual revenue may be inferred from WP-3 signals.
