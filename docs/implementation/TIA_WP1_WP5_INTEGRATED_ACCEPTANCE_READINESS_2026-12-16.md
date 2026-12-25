# TIA WP-1–WP-5 Integrated Acceptance Readiness

> **Current-state correction (2026-12-25):** The “not yet evidenced as implemented” findings below describe the 16 December baseline. Subsequent bounded pure-domain work added ProductServiceIdentity/alias/classification/specification records (WP-1), CounterpartyCapabilityAssertion and TIAIntakeSignal/lifecycle (WP-2/WP-3), commercial-context records (WP-4), provenance value objects (WP-5), and the buyer/seller potential-fit matcher (PR #2154). These are immutable, non-persistent/reference domains. They do not establish persistent package acceptance, authenticated APIs, D07 association runtime, production permissions, external retrieval/communications or W0/W1/W7/DB2-L/TIA Production acceptance. Use the 25 December Cross-Repository Conflict & MVP Readiness Audit and Operative Trade Lifecycle Matrix for current status.


**Date:** 2026-12-16  
**Status:** HISTORICAL TEST-READINESS BASELINE (2026-12-16) — PARTIALLY SUPERSEDED BY LATER PURE-DOMAIN MERGES; NOT RUNTIME APPROVAL OR GATE ACCEPTANCE  
**Reviewed baseline:** `main` at `2c380e074f0856d72c15ad5c9b74daa9f1f95e17`  
**Related work:** Issue #1053; WP-1–WP-5 source-to-contract reconciliations; consolidated Owner & Department Decision Packet dated 2026-12-16.

## 1. Purpose and disposition

This document maps the proposed integrated WP-1–WP-5 acceptance groups to the current source and existing tests. It is intended to reduce repeated discovery and fragmented test cycles when the required domain decisions and phase gates permit implementation.

This is a source/test inventory only. No application tests were executed for this audit, no new runtime contract is approved, and no W0–W7 or production gate is changed.

**Disposition:** the repository has useful foundations for request, discovery, counterparty identity, evidence, claim verification, commercial offer analysis and the canonical D07 opportunity lifecycle. The proposed WP-1–WP-5 runtime capabilities are not yet implemented as a unified model. The future batch must therefore test both preservation of existing behavior and the newly approved semantics; existing adjacent tests must not be presented as acceptance of the proposed records.

## 2. Existing test foundations

The following test modules and named cases were inspected on the reviewed baseline.

| Area | Existing test module(s) | Existing coverage evidenced by test names/source |
|---|---|---|
| Request and product requirements | `tests/test_tia_trade_requests.py`; `tests/test_tia_trade_request_conformance.py` | Progressive request completeness; initial discovery without known market/volume; preservation of open questions; trade archetype and distinct geography fields; Decimal round-trip; exact Business scope; optimistic concurrency; caller-owned transaction behavior. |
| Counterparty identity and roles | `tests/test_tia_counterparties.py` | Source provenance and roles required; exact Business scope; normalized duplicate identity; same-name records isolated across Businesses; discovery does not promote profile status. |
| Evidence and claim assessment | `tests/test_tia_evidence.py` | Source provenance and HTTP URL; assessment rationale/evidence references; exact Business read scope; cross-Business evidence rejection; source addition does not automatically change classification. |
| Counterparty verification | `tests/test_tia_verification.py` | Supporting/contradicting evidence requirements; evidence must match counterparty, criterion and Business; UNVERIFIED behavior; verification does not automatically promote counterparty status. |
| Demand-led discovery | `tests/test_tia_discovery.py`; `tests/test_tia_discovery_conformance.py` | Request-bound discovery; sourced candidate validation; deterministic duplicate suppression; conservative country normalization without alias guessing; Unicode name normalization; exact request/Business reads; deterministic bounded listing; CAS status update; caller-owned transaction behavior. |
| Commercial offer analysis | `tests/test_tia_commercial_analysis_records.py` | Immutable input snapshots; missing cost keeps analysis incomplete/unranked; scenarios require persisted offer snapshots and exact request/Business scope. |
| D07 opportunity lifecycle | `tests/test_strategy_business_development_workflows.py` | Evidence-backed opportunity workflow; reviewed market sizing and distinct Finance/Legal/Operations business-case reviews; Owner approval; forecast versus collected revenue distinction; jurisdiction/context safeguards; exact Business scope. |
| Layered research planning | `tests/test_tia_layered_research_plan.py` | Six-layer DAG dependencies; deterministic IDs bound to request version and exact scope; distinct geographic roles; no source selection or execution enablement; three pilot scenarios preserve unknowns and avoid inferred transit/origin/markets. |

The module inventory above is evidence of existing tests, not evidence that those tests were executed during this audit or that they prove production readiness.

## 3. Acceptance-group readiness matrix

### Group A — Product / request compatibility (WP-1)

**Existing foundation:** request/product requirement records and request conformance tests preserve source wording, optional/incomplete inputs, geographic distinctions, Decimal values and exact Business scope.

**Not yet evidenced as implemented:** ProductServiceIdentity, authoritative classification assertion, ProductServiceAlias lifecycle, SpecificationRevision, taxonomy authority, identifier namespace governance, typed attribute/method vocabulary or UOM conversion authority.

**Future integrated acceptance when approved:**
- Legacy requests/offers without product references remain readable and valid.
- Optional references attach only when resolved under the approved taxonomy and scope.
- Source product wording and original offer quality key/value/unit snapshots remain unchanged.
- Alias collisions remain ambiguous; no silent identity merge/split.
- Specification revision changes preserve history and do not rewrite historical request/offer snapshots.
- Classification remains UNKNOWN when taxonomy authority or evidence is absent; no HS/legal classification is inferred.

### Group B — Counterparty / capability evidence (WP-2)

**Existing foundation:** CounterpartyProfile, CounterpartyRole, EvidenceItem, ClaimAssessment, VerificationCheck and WebsiteInspectionService are present, with identity/evidence/verification tests.

**Not yet evidenced as implemented:** typed/versioned CounterpartyCapability assertions, capability-specific dimensions, capability-to-product/service references, per-dimension freshness and supersession, capacity basis/period semantics, or capability matching.

**Future integrated acceptance when approved:**
- Capability assertions attach to the existing CounterpartyProfile; no second counterparty or evidence master.
- Role is never treated as capability; identity verification is never treated as capability verification.
- Each material dimension retains its own scope, source/evidence, time, unit/basis and review state.
- Capacity, availability, stock, offered quantity and committed quantity remain distinct.
- Conflicting, stale, withdrawn and superseded claims remain attributable and reviewable.
- Agent/subcontractor/custodian/carrier relationships do not infer legal agency, authority, exclusivity or control.

### Group C — Capability-led intake / D07 handoff (WP-3)

**Existing foundation:** DiscoveryIngestionService is explicitly request-bound and accepts a TradeRequest in IN_DISCOVERY. D07 OpportunityRecord is the canonical Group opportunity identity/lifecycle and currently requires customer problem, target buyer segment, proposed solution, evidence/source references and forecast/currency.

**Not yet evidenced as implemented:** a capability-led intake aggregate and lifecycle, immutable origin provenance, approved D07 representation for capability-only origin, TIA–D07 link cardinality/link vocabulary, or authorized promotion contract.

**Future integrated acceptance when approved:**
- DEMAND_LED, CAPABILITY_LED and HYBRID preserve independent provenance; original origin is not rewritten when new evidence arrives.
- Capability-only signals can exist without fabricated TradeRequest, buyer, customer problem, volume, price or forecast.
- A capability-only signal is not represented as validated demand or a qualified opportunity.
- D07 promotion is denied until its representation, deduplication, link and authorization contracts are accepted.
- No second D07 opportunity identity is created; existing D07 stage and Owner approval controls remain authoritative.
- TIA and D07 lifecycle states are not conflated.

### Group D — Commercial context / legal / finance (WP-4)

**Existing foundation:** TIA Offer and CommercialAnalysis snapshots; D07 BusinessCase and OpportunityRevenueEvidence; Group Legal ContractRecord and execution workflow; Group Finance invoice, settlement and journal records.

**Not yet evidenced as implemented:** approved TransactionType, RelationshipType and TIARole vocabularies; opportunity/participant-level commercial context; structured contractual-right references from TIA; non-binding RemunerationScenario semantics; approved participant allocation rules.

**Future integrated acceptance when approved:**
- Transaction type, party relationship, TIA activity/role and contractual right remain independent dimensions.
- Draft/extracted contract text never establishes enforceability or signing authority.
- Remuneration scenarios remain hypothetical/proposed/under review until their separate approval conditions are met.
- No fee entitlement, payer/payee, commission rate, tax treatment, invoice, settlement or ledger posting is inferred.
- Forecast, contracted, invoiced and collected revenue remain distinct.
- Existing Offer and CommercialAnalysis snapshots remain immutable and are not overloaded as contracts or remuneration records.

### Group E — Multi-party aggregation

**Existing foundation:** current request, offer, counterparty and commercial-analysis records provide some exact-scope and source-snapshot primitives.

**Not yet evidenced as implemented:** approved participant allocation aggregate and semantics for multi-buyer/multi-supplier quantities, periods, units, prices, terms, roles, approvals and unallocated balances.

**Future integrated acceptance when approved:**
- Every participant contribution remains attributable to its exact party and scope.
- Incompatible units, grades, periods, sites, Incoterms and quantity bases are never summed.
- Demand, offer, capability capacity, observed stock and committed quantity remain distinct.
- Unallocated balance and shortfall are explicit.
- Shared opportunity linkage does not imply joint liability, agency, consortium, exclusivity or authority.

### Group F — Security / governance / persistence

**Existing foundation:** request, discovery, counterparty, evidence and D07 tests cover selected Business-scope, optimistic concurrency and caller-owned transaction behaviors. Separate Foundation/W1 and DB2-L work contains its own bounded evidence.

**Not yet accepted:** TIA field-level classification/retention/transfer policy, W1 exact-scope production access and audit acceptance, complete TIA Agent/Runtime persistence inventory, cross-store transaction semantics, production workload identity, independent audit anchoring and backup/restore/recovery acceptance.

**Future integrated acceptance when approved:**
- Exact Group/Company/Business scope is enforced for every read, write, projection and state transition.
- Denials occur before side effects; no permission is inferred from role or record ownership.
- Audit append/acknowledgement/read-back and UNKNOWN recovery behavior are tested at actual transaction boundaries.
- Idempotency, concurrency, rollback, migration, backup/restore and cross-store failure paths are covered.
- Retention, legal hold, export and transfer controls use approved field-level decisions.
- No CI result is treated as W1, W7 or production gate acceptance.

### Group G — End-to-end pilot acceptance

Use the three approved pilot scenarios already specified by TIA-DEC-2026-12-10-01:

1. **Crude Fish Oil — Cross Trade:** China buyer/target market; Peru, Morocco and Mauritania as sourced supplier/origin candidates according to request evidence; Shenzhen/Shanghai destination ports. Do not infer transit through Egypt.
2. **Egyptian Coal — Export:** Egyptian supplier; target markets and destination remain unknown until evidenced; incomplete product specifications remain visible and do not block independent research that can safely proceed.
3. **Polish Apples — Import:** Egyptian importer and Polish supplier geography; variety, grade, packaging, season and quantity remain progressively completable.

Each pilot must demonstrate provenance, unknown handling, exact geographic role separation, evidence/review status, no fabricated buyer/demand or commercial terms, safe failure/recovery, and the approved operational handoffs.

## 4. Batch execution and test policy

When the required Owner, D05, D06, D02/W1, D07 and W7 decisions are recorded and sequencing permits runtime work:

1. Implement the approved WP-1–WP-5 changes as one integrated package, reusing existing records and services.
2. Keep fast developer feedback during implementation, but do not create a separate acceptance/PR cycle for every field or small code change.
3. Run the existing relevant regression modules together with the new package tests on the exact final PR head.
4. Run cross-package acceptance for Groups A–G, plus applicable security, persistence, migration, recovery and pilot scenarios.
5. Fix defects within the same batch where dependency and scope permit; rerun the affected integrated acceptance set and the required final batch workflows.
6. Record exact commit SHA, workflow/run IDs, test counts, skips/failures, unresolved defects and gate disposition.
7. Merge only after required reviews and checks; merge does not authorize production activation.

Unit tests remain appropriate during development for rapid feedback. The delivery/acceptance unit is the integrated package and its operational outcome, not each minor edit.

## 5. Explicit non-claims and dependencies

- This audit did not execute any application test suite.
- No WP-1–WP-5 runtime model, migration, API, permission or provider integration is approved by this document.
- The current D07 opportunity model is buyer/problem-shaped; no capability-only promotion workaround is accepted.
- The Owner & Department Decision Packet remains decision preparation, not approval.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; TIA production remains gated.
- This document does not close Issue #1053 or any departmental/phase gate.

## 6. Source references

- `docs/implementation/TIA_PRODUCT_SERVICE_SOURCE_TO_CONTRACT_RECONCILIATION_2026-12-16.md`
- `docs/implementation/TIA_COUNTERPARTY_CAPABILITY_SOURCE_AUDIT_2026-12-16.md`
- `docs/implementation/TIA_CAPABILITY_LED_OPPORTUNITY_INTAKE_SOURCE_RECONCILIATION_2026-12-16.md`
- `docs/implementation/TIA_WP4_OPPORTUNITY_COMMERCIAL_STRUCTURE_SOURCE_RECONCILIATION_2026-12-16.md`
- `docs/implementation/TIA_WP5_COMMERCIAL_DOMAIN_TRACEABILITY_AND_GOVERNANCE_RECONCILIATION_2026-12-16.md`
- `docs/implementation/TIA_COMMERCIAL_DOMAIN_OWNER_DECISION_PACKET_2026-12-16.md`
- `docs/implementation/TIA-DEC-2026-12-10-01_Integrated_Execution_and_Programming_Delegation.md`
