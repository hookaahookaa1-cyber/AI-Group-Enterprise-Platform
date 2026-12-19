# TIA WP-2 Capability Acceptance Matrix — Executability and Gate Assessment

**Date:** 2026-12-17  
**Parent:** Issue #1053, WP-2  
**Baseline:** `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Status:** TEST-DESIGN / SOURCE-TO-TEST TRACEABILITY — NOT CONTRACT ACCEPTANCE  
**Inputs:** `TIA_COUNTERPARTY_CAPABILITY_SOURCE_AUDIT_2026-12-16.md`; `TIA_COUNTERPARTY_CAPABILITY_NETWORK_PROPOSAL_2026-12-09.md`; `TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_DECISION_2026-12-09.md`; existing TIA counterparty, evidence, verification, offer, inventory and D07 sources/tests.

## 1. Purpose and disposition

This matrix turns CAP-001–CAP-024 into explicit test oracles and distinguishes:
- **Existing foundation:** behavior already covered by current tests, without claiming capability acceptance.
- **Pure contract test possible after semantics are approved:** can be tested without live providers, but requires an accepted capability contract/model.
- **Blocked by domain or platform decision:** must not be implemented as a guessed runtime rule.

No capability runtime model, repository, migration, API, permission, matching/ranking, provider, outreach or production path is authorized by this document. Existing tests do not pass the capability scenarios merely because they cover adjacent primitives.

## 2. Existing reusable test foundation

| Existing module | Proven bounded behavior | Not proven |
|---|---|---|
| `tests/test_tia_counterparties.py` | Profile requires roles/source references and exact Business scope; duplicate identity is Business-scoped; discovery does not promote status. | Capability dimensions, route/service evidence, capability lifecycle. |
| `tests/test_tia_evidence.py` | Evidence provenance and exact Business scope; assessment references evidence; conflicting evidence addition does not silently rewrite an existing assessment. | Capability-specific subject/version semantics, automatic conflict evaluator, freshness. |
| `tests/test_tia_verification.py` | Criterion-specific evidence linkage; supporting/contradicting requirements; exact counterparty/criterion/Business; UNVERIFIED; no profile status promotion. | Capability assertion/dimension binding, legal eligibility, source authority, current operational facts. |
| Offer / inventory / D07 suites | Separate existing domain behavior is available for later cross-domain contract tests. | WP-2 linkage acceptance or permission to mutate those domains. |

## 3. Scenario-by-scenario acceptance matrix

| ID | Required test oracle | Existing coverage / test home | Disposition and dependency |
|---|---|---|---|
| CAP-001 | Capability references an existing CounterpartyProfile by exact Group/Company/Business scope and counterparty ID; no duplicate identity record. | Counterparty exact-scope and identity tests are partial foundations. | **Blocked:** capability assertion contract and repository do not exist. Add capability repository/service tests only after WP-2 contract and W1 boundary acceptance. |
| CAP-002 | LOGISTICS_PROVIDER role alone yields no route, fleet, port, site, cargo, capacity or availability match. | No capability matcher exists. | **Pure contract test after approval:** negative inference test; category/dimension semantics required. |
| CAP-003 | Website-derived claim preserves exact source wording, URL, collection timestamp and unverified state; collection does not promote claim. | Evidence provenance model/tests; website inspection stores sourced EvidenceItem. | **Partial foundation:** add capability linkage/status oracle after assertion contract; no claim verification from crawl. |
| CAP-004 | Conflicting capacity sources remain separately attributable and visible; neither source silently overwrites the other. | Evidence polarity and assessment primitives exist; adding evidence does not rewrite assessment. | **Blocked:** capability claim identity, conflict aggregation and resolution semantics need approval. |
| CAP-005 | Missing unit, period, basis or comparable quantity leaves capacity unquantified and excluded from capacity matching; never coerce to zero/unlimited. | No capacity model/matcher. | **Blocked:** approved capacity dimensions, units and period vocabulary required. |
| CAP-006 | A site/port-specific claim is limited to that exact location; no company-wide or route-wide extrapolation. | No capability geography model. | **Blocked:** geography hierarchy, site/port identifiers and precision required. |
| CAP-007 | Subcontractor-sourced fleet/equipment remains attributed to the named partner/source; no ownership/control implication for counterparty. | No capability relationship model. | **Blocked:** relationship vocabulary, attribution and evidence semantics required; legal control remains D05. |
| CAP-008 | CounterpartyProfile VERIFIED status cannot promote any capability claim/dimension. | Counterparty and verification tests already assert no profile status promotion. | **Existing foundation:** retain as regression; capability-level negative promotion test requires assertion model. |
| CAP-009 | Review result is bound to exact capability ID/version, dimension, scope and time; evidence must match the reviewed claim. | Verification currently binds counterparty + criterion + Business, not capability version/dimension. | **Blocked:** accepted capability claim key/version and review linkage required. |
| CAP-010 | Stale evidence remains historical; it is not treated as current for a decision; unknown policy/time remains UNKNOWN; no universal TTL. | Timestamp fields exist; freshness decision explicitly prohibits runtime evaluator/threshold until D02/domain rules accepted. | **Blocked:** source/field/decision-specific rules and canonical timestamp/boundary semantics required. |
| CAP-011 | Published service price remains a source claim with currency, basis, inclusions/exclusions and validity where known; it is not a binding Offer. | Evidence/Offer primitives are separate. | **Partial foundation:** cross-domain test after field ownership and source semantics accepted; no inferred commercial terms. |
| CAP-012 | Offer quantity never populates nominal/available/committed capability capacity or stock. | Offer and inventory domains are separate. | **Pure cross-domain negative test after linkage contract:** preserve independent records; no automatic copy or promotion. |
| CAP-013 | Third-party stock observation remains in inventory boundary; capability may reference it but cannot absorb stock quantity/availability. | Separate inventory proposal/domain. | **Blocked for integration:** inventory linkage/SoR contract required; no duplicate stock model. |
| CAP-014 | Stock owner and custodian remain distinct even when same/different parties; custody does not imply ownership or sale authority. | Inventory semantics are separate. | **Pure contract test after approved linkage:** test both same-party and different-party cases; ownership/authority interpretation remains governed. |
| CAP-015 | Agent/subcontractor relationship is a sourced relationship assertion; it does not confer legal representation, authority to bind, exclusivity or beneficial ownership. | No WP-2 capability relationship model. | **Blocked:** relationship vocabulary/evidence plus D05 legal interpretation required. |
| CAP-016 | Every capability read/write is fenced to exact authorized Group/Company/Business; cross-Business access denied absent a separately approved access path. | Existing profile/evidence/verification tests cover Business isolation only at their current boundaries. | **Blocked by W1:** capability service must use accepted Foundation authorization/audit contracts; no repository-as-permission-boundary. |
| CAP-017 | Superseding a claim preserves prior versions, evidence, assessments, effective periods and reason/provenance; current pointer cannot erase history. | Existing assessments are append-style records but no capability version/supersession lifecycle exists. | **Blocked:** version identity, supersession and retention semantics required. |
| CAP-018 | Capability-only signal carries no fabricated buyer, demand, quantity or forecast; D07 handoff uses only its approved capability-led intake representation. | D07 opportunity workflows exist; no accepted TIA capability signal-to-D07 handoff contract. | **Blocked:** D07 intake representation and W1/W2 handoff contracts required. |
| CAP-019 | Missing, rejected, contradictory or non-matching evidence leaves claim unverified/conflicting; no favorable-value selection; review work only under an approved workflow. | Evidence/verification tests cover evidence polarity and criterion matching. | **Partial foundation:** claim-specific capability assessment and review-work policy required. |
| CAP-020 | Raw repository is not exposed as an Agent tool; only an authorized application service may perform operations. | Existing architecture distinguishes repositories from application authorization boundary. | **Blocked by W1:** runtime path and exact authorization contract not accepted; test service boundary after acceptance. |
| CAP-021 | Audit append failure cannot return successful state transition; outcome follows accepted fail-closed/durable audit contract. | No capability transition exists; W1 audit gap remains open. | **Blocked by W1/#521:** no test-only fake may be treated as durable production audit proof. |
| CAP-022 | Same idempotency key + same semantic request returns stable existing result; conflicting reuse is rejected; retry creates no duplicate assertion or audit effect. | No capability creation path or idempotency contract. | **Blocked:** stable identity, idempotency scope and audit receipt contract required. |
| CAP-023 | Capacity across different sites, units, time periods, cargo types or subcontractors is not aggregated without an approved compatible basis and aggregation rule. | No capability capacity aggregation. | **Blocked:** unit/time/site compatibility and aggregation rules are open domain decisions. |
| CAP-024 | License/certificate listing is preserved as a claim; applicability, issuer, jurisdiction, site, product, status and validity are not inferred; D05 governs legal interpretation. | Evidence/verification primitives support sourced records only. | **Blocked:** D05 source/legal review rules; no TIA capability verification can confer legal eligibility. |

## 4. Required test layers after decisions

1. **Pure model tests:** required identity/scope, stable IDs/version, typed dimensions, source wording, missing-vs-zero semantics, timestamp separation and immutable history.
2. **Repository tests:** exact-scope CRUD/list, duplicate/idempotency behavior, optimistic concurrency, supersession without destructive overwrite, rollback and migration recovery.
3. **Service tests:** capability-to-profile/evidence linkage, claim/dimension-specific assessment, conflict retention, stale/unknown handling and no status promotion.
4. **Authorization/audit tests:** exact Foundation scope, cross-Business denial, purpose-bound access where applicable, durable audit acknowledgement/failure behavior and no raw repository Agent exposure.
5. **Cross-domain tests:** Offer quantity ≠ capacity; stock owner ≠ custodian; capability-only signal ≠ synthetic buyer demand; partner relationship ≠ agency; license claim ≠ legal eligibility.
6. **Operational/recovery tests:** duplicate retries, concurrent version changes, failed transaction/audit append, restart/replay and migration rollback.
7. **End-to-end tests:** one approved capability category only, with attributable source/evidence, review, exact-scope access and a non-binding D07 signal path only if its own contract is accepted.

## 5. Decision dependencies (do not guess)

| Dependency | Required decision/owner | What remains blocked |
|---|---|---|
| Capability vocabulary and minimum dimensions by category | EMP-001 Data Owner with D03 stewardship; WP-1 taxonomy alignment | Category model, required fields, category matching |
| Product/Service references | WP-1 accepted identity/taxonomy boundary | Stable optional product/service references |
| Geography/site/port precision | EMP-001 + D03; D05 where legal jurisdiction is implicated | Geographic matching and location generalization |
| Capacity units, period basis and aggregation | EMP-001 + D03; D06 for financial/commercial use | Quantification, aggregation, matching |
| Source hierarchy, independent corroboration and claim freshness | D03; D05 legal/regulatory applicability; D02 evaluator contract | Verified/current states and automated recheck |
| Relationship types and authority | EMP-001 + D05 | Agent/subcontractor/representative semantics |
| Classification, permitted purpose, retention/legal hold, transfer | D05/D04 and reserved Owner decisions as applicable | Audience, cross-Business projection, provider transfer, retention |
| Exact-scope authorization and durable audit | Foundation W1 / #521; D02 implementation | Any capability application-service write/read beyond accepted boundary |
| D07 capability-led intake representation | D07 owner and D02 contract; W1/W2/W3 dependencies | Opportunity handoff and stage mutation |

## 6. Exit criteria for WP-2 implementation readiness

WP-2 is **not implementation-ready** until all of the following are evidenced:
- accepted category/activity vocabulary and minimum dimensions for the first bounded category;
- accepted scope, source attribution, claim/version, assessment and supersession semantics;
- accepted geography and capacity representation for that category;
- source appraisal and claim-specific freshness/recheck policy, with UNKNOWN behavior;
- accepted classification, permitted purpose and retention disposition;
- accepted W1 authorization, audit and repository/application boundary;
- tests mapped to each applicable CAP scenario, with explicitly deferred scenarios justified;
- migration/rollback, idempotency, conflict and recovery design;
- no cross-domain inference of stock, offers, ownership, legal authority or buyer demand.

Until then, CAP-001–CAP-024 are **acceptance inputs, not passed tests**. Existing adjacent tests remain regression foundations only.

## 7. Phase and safety controls

This matrix does not close W0, W1 or #521; does not start W2; and does not accept W2–W7. It does not authorize schema/API/runtime work, permissions/grants, external providers, outreach, RFQ, data transfer, paid use or production activation. The separate production gate #455 remains unchanged.


## 8. Current implementation status — 2026-12-19

WP-2 now has a merged pure-domain implementation in PR #1696 (`8feccc7d0489df8dac52e3c13485a0c72b828c62`): six selected capability families, source-stated dimensions and geography precision, immutable CounterpartyCapabilityAssertion records, and exact-scope in-memory profile/evidence reference validation.

The exact merged code head `7ef9337eb4a6d94c11bc99ba2f423135c779677c` passed TIA Operational Acceptance run `50433966570`: **157 passed, 1 warning**. W1 D05 AST, TIA DB2-L AST, Final Enterprise Batch/D01-D09 and Activity Ledger all succeeded.

This does **not** mark CAP-001–CAP-024 passed. The matrix remains the acceptance test design: capability freshness/expiry, capacity and availability, source appraisal/claim support, product/service taxonomy, relationship/role semantics, D07 linkage, retention/classification enforcement, authorization, persistence, audit and recovery still require their own accepted contracts and evidence. Adjacent model tests are not capability acceptance.
