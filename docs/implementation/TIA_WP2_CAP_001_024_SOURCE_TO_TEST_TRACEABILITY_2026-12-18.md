# TIA WP-2 — CAP-001–CAP-024 Source-to-Test Traceability and Acceptance Gap Register

**Date:** 2026-12-18  
**Work item:** Issue #1053 / WP-2 Counterparty Capability Network  
**Status:** TRACEABILITY ANALYSIS — NO CAP SCENARIO PASSED; NO RUNTIME CONTRACT APPROVED  
**Reviewed source:** `main` TIA counterparty, evidence and verification models/tests; WP-2 proposal (2026-12-09); source audit (2026-12-16); preliminary category matrix and specialist decision packet (2026-12-18).

## 1. Purpose and interpretation

This register expands the proposal's 24 CAP scenarios into explicit source-to-test traceability. It distinguishes:

- **Existing foundation:** what the inspected current TIA source and tests already demonstrate.
- **WP-2 gap:** the capability-specific behavior not yet represented by those sources.
- **Acceptance evidence:** the future test/evidence needed if the relevant semantics and gates are approved.

A test listed as existing foundation is not a passed CAP scenario. This document did not execute tests. No capability model, API, repository, migration, permission, provider, matcher, ranking or production behavior is implemented or authorized by this register.

## 2. Current code baseline — bounded findings

Inspected current-main files:

- `src/tia/companies/models.py`: `CounterpartyProfile` has exact Group/Business scope, counterparty identity, country, roles, source references, optional website and profile status. `CounterpartyRole` contains BUYER, SUPPLIER, MANUFACTURER, EXPORTER, IMPORTER, DISTRIBUTOR and LOGISTICS_PROVIDER.
- `src/tia/evidence/models.py`: `EvidenceItem` carries exact scope, subject/claim key, source URL/name, collection time, observation, polarity and optional source publication time/context. `ClaimAssessment` records scoped classification, evidence IDs, rationale, assessor and assessment time.
- `src/tia/verification/models.py`: `VerificationCheck` records a counterparty criterion, outcome, evidence IDs, rationale, reviewer and review time. Its module explicitly disclaims automatic legal/eligibility conclusions.
- `tests/test_tia_counterparties.py`: profile validation, exact Business separation, same-name separation across Businesses, cross-Business read denial and no automatic status promotion on discovery.
- `tests/test_tia_verification.py`: evidence linkage to same counterparty/criterion/Business, supporting and contradicting evidence requirements, UNVERIFIED behavior and no automatic profile status promotion.

**Bounded gap:** the inspected source contains no typed/versioned capability assertion, capability dimension collection, capability-specific version/supersession lifecycle, category-specific unit/time/location validation, or capability-specific authorization contract. Existing repositories are not an Agent permission boundary. W1 remains the controlling identity/audit/persistence gate.

## 3. Scenario-by-scenario traceability

| CAP | Required behavior from proposal | Existing source/test foundation | WP-2 gap / future acceptance evidence | Dependencies |
|---|---|---|---|---|
| CAP-001 | Attach capability to existing profile by exact scope and counterparty ID; no duplicate party identity. | `CounterpartyProfile` and counterparty repository tests cover scoped identity and profile uniqueness. | Capability-to-profile reference integrity; reject wrong Group/Business or unknown profile; prove no second identity master. | EMP-001 semantics; D02/W1 persistence and authorization. |
| CAP-002 | LOGISTICS_PROVIDER role alone must not imply route, fleet, port coverage or capacity. | Role enum defines participation label only; no route/capacity fields exist in inspected profile. | Negative tests proving no capability is synthesized from role/profile status or name. | EMP-001 category semantics; D03 source appraisal. |
| CAP-003 | Website capability claim retains source wording, URL, collection time and unverified status. | Website inspection stores observations as `EvidenceItem`; evidence model preserves URL, name, collection time and observation. | Capability claim-to-evidence lineage and explicit unverified claim state; no promotion from crawl. | D03 provenance; D05 handling/transfer policy; W1. |
| CAP-004 | Conflicting capacity sources are both retained and conflict is visible. | Evidence polarity supports SUPPORTS/CONTRADICTS; verification supports CONFLICTING outcomes. | Claim/dimension-specific capacity conflict set, immutable retention and no last-write-wins overwrite. | EMP-001 capacity meaning; D03 corroboration; W1 audit. |
| CAP-005 | Missing capacity unit or time basis remains unknown/unquantified and is unusable for matching. | No capacity dimension exists in inspected source. | Validation and decision-use tests that reject numeric comparison when unit, period, location or basis is absent. | EMP-001 required dimensions; D03 source precision; D06 if financial use. |
| CAP-006 | Site/port-specific capacity must not generalize to all locations/company-wide. | Exact Business scope exists; no capability geography model exists. | Site/port precision and non-generalization tests; exact geography semantics and identifier authority. | EMP-001 geography; D03 provenance; D05 jurisdictional review where applicable. |
| CAP-007 | Subcontractor fleet/equipment is not attributed as counterparty-owned/controlled. | Evidence can retain source observation; no resource/relationship attribution model exists. | Tests preserving claimant, resource holder, relationship wording and evidence; reject inferred ownership/control. | EMP-001 relationship vocabulary; D03 evidence; D05 legal-effect review. |
| CAP-008 | Verified counterparty identity does not verify capability. | Profile status and criterion verification are separate; existing test verifies no automatic profile promotion. | Explicit invariant that profile VERIFIED status cannot set any capability claim/dimension to verified. | EMP-001 assessment semantics; D03 evidence rules. |
| CAP-009 | Review is limited to stated claim, scope, dimensions and time. | `ClaimAssessment` and `VerificationCheck` are scoped and evidence-linked. | Bind review to exact capability assertion/version/dimension; prove no broad company-wide or timeless verification. | EMP-001 assessment meaning; D03 review evidence; D02/W1 audit. |
| CAP-010 | Stale capability history is retained and excluded from current decision use under approved policy. | Evidence has collection/publication time; assessments/checks have review time. | Supersession/history plus stale-for-use evaluation; no universal TTL. Need policy-driven tests once EMP-001/D03/D05 rules exist. | EMP-001 recheck triggers; D03 source recheck; D05 legal validity periods. |
| CAP-011 | Published service price remains a source claim with currency/basis/validity; not a binding offer. | Evidence model can preserve source text; existing Offer is a distinct domain per source audit. | Separate published-price assertion semantics from Offer; test no quote/commitment inference and preserve missing price basis. | EMP-001 commercial meaning; D06 financial treatment; D05 contractual review. |
| CAP-012 | Offer quantity remains separate from capability/capacity and stock. | Existing Offer domain is separate from counterparty profile/evidence. | Cross-domain invariant tests: Offer quantity cannot populate capability capacity or stock; no automatic joins as proof. | EMP-001; D06 where cost calculations; W1. |
| CAP-013 | Third-party stock observation links to separate stock domain, not capability quantity. | Source proposal/audit explicitly place stock in separate inventory observation boundary. | Integration/reference tests preserving separate record types and no capability-derived stock quantity. | EMP-001; D01 observation workflow; D03 source; W1. |
| CAP-014 | Stock owner and custodian remain distinct. | Capability source has no stock ownership/custody model; separate inventory proposal is the designated boundary. | Cross-domain tests retain separate owner and custodian identities; reject conflation. | EMP-001; D01 workflow; D05 legal interpretation if rights asserted. |
| CAP-015 | Agent/subcontractor relationship evidence does not infer legal authority or representation rights. | Evidence and verification can record scoped claims; no controlled relationship vocabulary exists in inspected source. | Relationship claim tests plus explicit no-agency/no-authority-to-bind invariant; legal terms routed to D05. | EMP-001 relationship meaning; D03 evidence; D05 legal review. |
| CAP-016 | Multi-Business capability scope is enforced; no cross-Business reuse absent approved authorization. | Counterparty profile/evidence/verification exact-scope checks and cross-Business tests exist. | Capability repository/service read/write/export denial tests, including no implicit inheritance or Group-wide visibility. | D02/Foundation W1; D05 classification/transfer; relevant Data Owner. |
| CAP-017 | Superseded capability versions preserve history, evidence and effective periods. | Existing profile is immutable; evidence/assessment records preserve observations, but capability versioning is absent. | Version/supersession lifecycle tests, historical reads, immutable prior evidence and explicit effective periods. | EMP-001 lifecycle semantics; D03 temporal provenance; D02/W1 persistence. |
| CAP-018 | Capability-only signal must not fabricate buyer/problem/quantity in D07. | Existing D07/TIA linkage is governed separately; current WP-2 source audit flags no synthetic demand. | Contract tests for approved capability-led intake representation, provenance and cardinality; no invented demand fields. | EMP-001; D01 workflow; D07 owner/Group authority; W1. |
| CAP-019 | Missing, rejected or contradictory evidence remains unresolved/unverified/conflicting. | Evidence classifications include UNVERIFIED, CONFLICTING, OUTDATED and REJECTED; verification outcomes include matching states. | Capability-specific state derivation and review-work policy; no silent resolution or positive inference from absence. | D03 evidence standard; EMP-001 decision-use policy; D05 for legal claims. |
| CAP-020 | Raw repository access is not an authorized Agent operation. | Existing audit/source docs state application services are authorization boundary; repositories are not permission boundary. | Service-boundary and negative tool/API tests; prove no Agent tool exposes raw repository operations. | D02/Foundation W1 exact-scope identity/authorization. |
| CAP-021 | Audit append failure prevents reporting an unaudited successful state transition. | No WP-2 capability transition/audit path exists in inspected source. | Inject audit append/ack/readback failures; prove fail-closed or governed UNKNOWN reconciliation with no false success. | W1/#521; D02/Foundation durable audit/outbox contract. |
| CAP-022 | Duplicate assertion retry is idempotent; conflicting identifier reuse is rejected. | Existing profile repository has duplicate identity behavior; no capability assertion idempotency contract exists. | Retry/replay tests for stable assertion IDs, same-payload idempotency and conflicting-payload rejection. | EMP-001 identity/lifecycle semantics; D02/W1 transaction/idempotency. |
| CAP-023 | Capacity from different sites/periods is not improperly aggregated. | No capacity model or approved UOM/period aggregation authority exists in inspected source. | Negative aggregation tests for incompatible sites, periods, units, methods and overlapping claims; preserve source values. | EMP-001 capacity use; D03 source basis; D06 financial comparisons; approved UOM authority. |
| CAP-024 | License/certificate claims retain evidence; D05 governs applicability and validity. | Verification model explicitly disclaims automatic legal/eligibility conclusions; evidence and reviewer fields exist. | Legal-review trigger and human decision tests; distinguish issuer claim from legal conclusion, jurisdiction, scope and validity period. | D05 legal/regulatory authority; D03 source appraisal; EMP-001 commercial use. |

## 4. Acceptance layers — all required, none inferred

Future package acceptance must provide evidence across all applicable layers:

1. **Domain/model:** category-specific semantics, independent dimensions, exact scope, unknown states, source wording, time, assessment and versioning.
2. **Repository/persistence:** exact-scope CRUD/read behavior, immutable history, idempotency, concurrency, migration/rollback, backup/restore and recovery.
3. **Application authorization:** trusted principal, purpose and exact scope; negative cross-Business and unauthorized-operation tests; raw repositories not exposed as Agent tools.
4. **Evidence/review:** source lineage, claim/dimension-specific assessment, conflict retention, stale/rejected behavior and human legal-review boundaries.
5. **Cross-domain invariants:** Offer, stock, capacity, availability, ownership/custody, relationships and D07 signals remain distinct.
6. **Audit/failure:** append/ack/readback, audit outage, failure-safe UNKNOWN/reconciliation, retries and no unaudited success.
7. **Operational integration:** scenario pilots, missing-data handling, recovery and end-to-end evidence.

Passing model/unit tests alone cannot establish package acceptance or production readiness.

## 5. Decision dependencies and implementation stop conditions

| Dependency | Authority | Stop condition |
|---|---|---|
| Initial categories, category dimensions, permitted commercial use and freshness/recheck triggers | EMP-001 | No final taxonomy or required-field contract until recorded. |
| Source suitability, corroboration, provenance and recheck evidence | D03 | Claims remain source-originated/unverified where evidence rules are unresolved. |
| Regulated/legal claim handling, relationship legal effect, classification, retention and transfer | D05 | No legal/eligibility conclusion, classification, retention period or external transfer. |
| Financial measure and published-price interpretation | D06 | No inferred cost, quote, financial commitment or actual. |
| Exact scope, service authorization, audit, transaction, persistence and recovery | D02/Foundation | W1/#521 OPEN/BLOCKING; no runtime write/API/Agent access. |
| TIA persistence composition and cross-store audit consistency | D02 / TIA runtime owners | DB2-L/#1358 OPEN; no runtime cutover. |
| Production readiness and release | Owner / programme authorities | #455 OPEN; no production activation. |
| D07 capability-led intake representation | D07 owner/steward, EMP-001, D01 and Group authority | No synthetic buyer demand or automatic D07 promotion. |

## 6. Status register

- CAP-001–CAP-024: **REQUIRED ACCEPTANCE INPUTS — NOT PASSED**.
- Existing counterparty/evidence/verification tests: **FOUNDATION COVERAGE ONLY — NOT CAP ACCEPTANCE**.
- Final category vocabulary and dimensions: **OPEN**.
- D03 source appraisal and freshness evidence: **OPEN**.
- D05 legal, classification, retention and transfer policy: **OPEN / UNASSESSED**.
- D06 financial interpretation: **OPEN WHERE APPLICABLE**.
- D02/Foundation W1 authorization/audit/persistence: **BLOCKED BY W1/#521**.
- DB2-L/#1358 and production/#455: **OPEN**.
- WP-2 runtime contract and package acceptance: **NOT AUTHORIZED / NOT ACCEPTED**.

## 7. Explicit non-authorization

This register does not approve or implement a capability model, table, repository, API, Agent tool, migration, permission, matcher, ranking, score, provider, external data transfer, outreach, RFQ, procurement, legal conclusion or production release. It does not close W0/W1/W7 or accept WP-2.

**Next step:** record attributable EMP-001/D03/D05/D06 decisions against the named CAP dependencies, then reconcile accepted semantics with D02/Foundation W1 contracts before any runtime proposal.


---

## 8. Delegated decision updates — 2026-12-19

The conceptual WP-2 design baselines are now recorded:
- `DEC-TIA-WP2-CAPABILITY-001`: six initial category families and category-specific conceptual minimum dimensions approved under interim role substitution.
- `DEC-TIA-WP2-EVIDENCE-001`: proposition-specific source appraisal, source-class limits, temporal semantics and conflict/unknown handling approved as an internal D03-perspective design baseline.

These decisions resolve preliminary design dependencies only. They do not implement or accept the capability model. CAP-001–CAP-024 remain **NOT PASSED**. Exact-scope authorization, audit, persistence, idempotency, recovery, D05 policy and DB2-L/W1 dependencies remain open or blocked as stated above.


## 9. D06 financial-use decision update — 2026-12-19

`DEC-TIA-WP2-FINANCE-001` establishes the internal scenario boundary for capability quantities and published rates. CAP-005, CAP-011, CAP-012, CAP-013, CAP-014 and CAP-023 must test that missing/incomparable units, periods, sites, methods and attribution remain UNKNOWN; capacity, availability, stock, Offer and financial actuals remain distinct; and no unsupported aggregation or financial inference occurs.

The decision is a design baseline only. No CAP test is passed; D06 independent assurance is not claimed; no accounting, payment, fee or financial commitment is authorized.


---

## 10. Non-persistent WP-2/WP-3 domain implementation evidence — 2026-12-19

Decision: `DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001`.

### Implemented pure domain slice
- `src/tia/capabilities/models.py`: immutable `CounterpartyCapabilityAssertion`, six bounded `CapabilityFamily` values, source-worded dimensions, raw source values, optional original unit/period/basis/location/resource-holder/conditions, source-precision geography, evidence IDs, assessment states that contain no VERIFIED value, and version/supersession metadata.
- `src/tia/intake/models.py`: immutable `TIAIntakeSignal`, origin/provenance references, exact Group/Business scope, evidence and existing-record references, source-precision geography, and separately typed hypotheses for buyer segment/problem/demand/quantity/price/solution.
- `src/tia/intake/lifecycle.py`: pure transition function for the eight approved lifecycle states. It requires actor/reason/time; evidence is required for evidence review and D07 hand-off; a prepared hand-off reference is required for READY_FOR_D07_REVIEW. The returned transition-intent is in-memory only, not a durable audit event or commit receipt.
- `tests/test_tia_capabilities.py` and `tests/test_tia_intake.py`: focused positive/negative model and lifecycle tests.

### Exact CI evidence
For head `f82d6771e40bc4095afcbd97d0cc8be6cf132467`:
- TIA Operational Acceptance run **50401037348 / run 126: SUCCESS**; the job executed the two new test modules together with the existing TIA request/API/operational/reporting acceptance set.
- TIA DB2-L AST Census run **50401037326: SUCCESS**.
- Project Activity Ledger PR run **50401037349: SUCCESS**.
- W1 D05 AST Audit Producer Census run **50401037301: IN PROGRESS** at the last check.
- Final Enterprise Batch Acceptance run **50401037378: SKIPPED** by workflow conditions.

### Acceptance status — unchanged
The successful TIA workflow proves the selected test command passed at this head. It does **not** mean CAP-001–CAP-024 passed. In particular, persistence, evidence-reference integrity, profile/counterparty cross-record scope, version concurrency, idempotency, durable audit, authorization, cross-Business isolation, recovery, D07 linkage and operational pilot acceptance remain unimplemented/unaccepted. Existing and new tests are domain/foundation evidence only.


## 11. In-memory cross-record validation evidence — 2026-12-19

The non-persistent domain slice now includes two deterministic validators:
- WP-2 validates that the supplied CounterpartyProfile ID and exact Scope match the capability assertion, and that every supplied EvidenceItem reference matches exact Scope, counterparty subject and claim key.
- WP-3 validates that supplied counterparty, capability-assertion and source-evidence references exist in the supplied in-memory record sets and match the signal's exact Group/Business scope; a linked capability assertion must refer to a counterparty listed on the signal.

Tests cover valid references, missing references, mismatched counterparty, claim key mismatch and cross-Business records. TIA Operational Acceptance run **50401410265** at code head `90af637a35f2529086b57b2ebabc6bbdfd08946e` completed **SUCCESS: 99 passed, 1 warning**.

These are in-memory reference checks, not repository lookups, service authorization, database constraints, persisted referential integrity or cross-Business access-control proof. CAP-001–CAP-024 remain NOT PASSED as integrated acceptance.


## 12. Integrated WP-2 → WP-3 domain scenario — 2026-12-19

The new integrated scenario verifies the path from an existing scoped CounterpartyProfile and EvidenceItem to a capability assertion and then to a capability-led TIAIntakeSignal. It validates references at both boundaries, advances the signal through the permitted research states, and parks it when buyer/problem evidence is not sufficient for D07 entry. A negative case proves a cross-Business join is rejected.

TIA Operational Acceptance run **50401699352** completed **SUCCESS — 101 passed, 1 warning** at head `bbec8d743bc653ae6b5464bed0ec42a71afe883d`. This is integrated non-persistent domain evidence only. It does not prove repository persistence, trusted authorization, durable audit, D07 integration or CAP-001–CAP-024 acceptance.


## 13. PostgreSQL denial commit-ack-loss test evidence — 2026-12-19

PR #1754 merged as `1da242668607f3bb76317f215cbe253302ea9181` from exact test head `6b3e5374181cd9e7c92655557f1d8b804bd85ae2`. This is W1/Foundation evidence, not a WP-2 CAP pass.

The new PostgreSQL test characterizes two existing workload-auth denial actions under commit-then-lost-ack:
- `identity.workload.authentication.denied` for a non-virtual principal;
- `identity.workload.assignment.denied` when no exact active role/scope assignment exists.

For each branch it asserts the caller receives `psycopg.OperationalError`, the replay marker is durable exactly once, the expected denial audit tuple is durable, no identity session is created, and the connection returns idle.

Exact-head checks: PostgreSQL Persistence Conformance **50506987806: SUCCESS**; Final Enterprise Batch **50506987875: SUCCESS**; TIA DB2-L AST Census **50506987861: SUCCESS**; Project Activity Ledger **50506987855: SUCCESS**.

**Boundary:** this test does not provide typed UNKNOWN, same-identity read-back/recovery, process-loss recovery, durable quarantine/incident handling or W1/DB2-L acceptance. CAP-001–CAP-024 remain NOT PASSED; the test does not alter capability models, persistence, authorization or runtime behavior.
