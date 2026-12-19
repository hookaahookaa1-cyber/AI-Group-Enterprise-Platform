# TIA WP-5 Field Traceability Crosswalk — Current-Main Decision Support

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-5  
**Status:** DOCUMENTATION / SOURCE-TO-FIELD CROSSWALK — NOT A FIELD CATALOGUE, POLICY APPROVAL OR RUNTIME ACCEPTANCE  
**Reviewed baseline:** `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Companion records:** `TIA_WP5_COMMERCIAL_DOMAIN_TRACEABILITY_AND_GOVERNANCE_RECONCILIATION_2026-12-16.md`; `TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md`; `TIA_DATA_DOMAIN_OWNERSHIP_REGISTER.md`; `TRACEABILITY_MATRIX.md`; WP-1–WP-4 reconciliations and decision options.

## 1. Purpose and limits

This crosswalk converts the existing WP-5 record-family reconciliation into a more actionable source-to-field-family and transition inventory. It identifies what the inspected repository models currently represent, the requirements they support, the accountable business/stewardship roles, the canonical boundary, and the acceptance evidence still needed.

It is deliberately **not** a complete field catalogue. The inspected evidence is model-level and bounded; it does not establish that every field is persisted in every adapter, exposed through every API, authorized, audited at every boundary, or deployed in production. A true field catalogue must be generated and reconciled by D02 against model declarations, repositories, migrations, service/API surfaces, authorization, audit, tests and any approved external source contracts.

No field-level classification, audience, permitted purpose, retention period, legal-hold trigger, transfer permission, permission ID, audit event name, migration behavior or runtime schema is selected here. All TIA field classifications remain **UNASSESSED**. An absent decision is not a default.

## 2. Authority and interpretation

| Responsibility | Current accountable authority | What this crosswalk does not imply |
|---|---|---|
| TIA commercial meaning and domain accountability | EMP-001, temporary TIA commercial Data Owner under DEC-TIA-DATA-002 | No transfer of Owner-reserved authority; no permission or production assignment |
| Workflow completeness and lifecycle | D01 | No authority to change commercial meaning or authorize external actions |
| Source appraisal, corroboration and provenance quality | D03 | No ownership of source-originated facts or permission to bypass D03 contracts |
| Classification, privacy, retention and legal interpretation | D05 | No legal conclusion or approved classification is created here |
| Financial interpretation and Finance records | D06 | No fee entitlement, accounting/tax conclusion or Finance posting |
| Canonical Group opportunity identity/lifecycle | D07 | No second TIA opportunity master or implicit access to linked D07 evidence |
| Technical schema, storage, access, audit and recovery | D02 under accepted W1 contracts | No runtime permission, schema or W1 acceptance is created here |

DEC-TIA-DATA-002 is an approved temporary accountability assignment. The TIA Data Classification Working Matrix remains a working draft with every TIA classification cell UNASSESSED. W1 remains OPEN / BLOCKING W2; the crosswalk does not change that gate.

## 3. Current model-family crosswalk

The rows below record inspected model families and meaningful field groups, not an exhaustive enumeration of every dataclass attribute or persisted column. Requirement references use the repository's internal TR-BASE keys; those keys are traceability keys, not original source requirement IDs.

| Crosswalk ID (draft) | Current source / observed field groups | Requirement mapping | Data Owner / Steward | SoR and boundary | Evidence / transition trace needed |
|---|---|---|---|---|---|
| TIA-WP5-F01 | `TradeRequest`, `ProductRequirements`: exact Group/Business scope; buyer mode; title; product name, grade/intended use and quality thresholds; target countries, quantities, destination ports, open questions; status/version/creator/timestamps | TR-BASE-033, 034, 046, 047; TR-BASE-012 | EMP-001 / D01 workflow; D03 source appraisal | TIA request record; preserve buyer-origin wording and historical request snapshot. No canonical Product/Service master is evidenced. | Source submission/correction and lifecycle transitions; source reference, collected time, actor, scope, version, evidence; PS compatibility scenarios |
| TIA-WP5-F02 | `CounterpartyProfile`, `CounterpartyRole`: Group/Business scope, legal name, country, roles, source refs, website URL, status, normalized name | TR-BASE-022, 036, 039, 044 | EMP-001 / D03; D05 for legal applicability | Existing TIA counterparty identity record; no second identity master. Role is not capability, legal authority or agency. | Create/update/review/supersede transitions; source claim vs reviewed assertion; exact Business isolation; identity/capability negative tests |
| TIA-WP5-F03 | `EvidenceItem`, `ClaimAssessment`: scope, subject, claim key, source URL/name, collection/observation time, polarity, publication context; evidence IDs, classification, rationale, assessor/time | TR-BASE-012, 036, 044 | Originating Data Owner / D03 source appraisal; D05/D06 specialist interpretation | Existing TIA evidence registry; external source remains authoritative for its own statement. No duplicate evidence store. | Evidence registration, assessment, conflict and supersession; source terms/rights, raw bytes and field handling are not proven by these declarations |
| TIA-WP5-F04 | `VerificationCheck`: scope, counterparty, criterion, outcome, evidence IDs, rationale, reviewer/time | TR-BASE-036, 044, 047 | D05 for legal/regulatory applicability; EMP-001 for commercial eligibility / D05 and D03 | TIA verification record linked to official evidence; not a legal eligibility engine. | Criterion-specific review/reopen/supersede; reviewer attribution and evidence lineage; legal conclusion remains human/D05-governed |
| TIA-WP5-F05 | `Offer`, `OfferQualitySpec`: request/counterparty/scope, source reference, quote time, price/currency, quantity range, Incoterm/version, delivery port, quality key/value/unit, evidence IDs, original price text, validity, payment terms, lead time, questions, version/status | TR-BASE-014, 038, 043, 046 | EMP-001 / D06 financial interpretation | TIA supplier quotation snapshot; supplier is originator of quoted terms. Not a contract, stock record, guaranteed capacity or payable amount. | Quote intake/revision/validity/review; preserve original quote and source evidence; no inferred FX, freight, tax or legal effect |
| TIA-WP5-F06 | `CommercialAnalysisRecord`, `AnalysisScenarioSnapshot`, `LandedCostScenario`: offer snapshots, price/currency/FX inputs, cost components, assumptions/exclusions, results, completeness/ranking, analyst/time and exact scope | TR-BASE-012, 014, 038, 025 | D06 / D06 | TIA analysis output; Finance SoR remains authoritative for actuals. Explicit inputs only; incomplete values remain incomplete. | Scenario creation/recalculation/version and review; immutable input snapshot; distinguish estimate from actual/commitment; tests for missing cost/FX inputs |
| TIA-WP5-F07 | `DiscoveryCandidate` / `CandidateSeed`: request ID, exact scope inherited from request, counterparty seed identity/roles, source URL/name, discovery time and optional website | TR-BASE-033–036 | EMP-001 / D01; D03 source appraisal | Request-bound discovery result; do not turn it into a general capability-led signal or synthetic TradeRequest. | Candidate creation/review/link transitions; request provenance, idempotency and duplicate handling; preserve current discovery guard |
| TIA-WP5-F08 | `RFQDraft`: request/counterparty/scope, subject/body, requested quantity/terms, destination, requested documents/questions, creator/time, reply-by, version/status and approval reference | TR-BASE-014, 037 | EMP-001 / D01; D05 compliance review | Draft communication record only. Draft existence does not mean approved or sent. | Draft/revise/submit-for-approval/approve/dispatch/receipt transitions require separate action evidence; dispatch remains blocked without required approval |
| TIA-WP5-F09 | D07 `OpportunityRecord`, `MarketSizingAssessment`, `BusinessCase`, `OpportunityRevenueEvidence`: canonical opportunity scope/identity, problem/buyer/solution, source/evidence, forecast, review/approval and revenue-stage evidence | TR-BASE-023, 025, 033, 040–043 | D07 / D07; D03/D05/D06 specialist reviews | D07 is canonical Group opportunity identity/lifecycle. TIA links only through an approved contract; no duplicate opportunity master. | Stage/review/Owner approval and revenue-stage transitions; source version, reviewer, approval and exact scope; a link grants no access |
| TIA-WP5-F10 | D05 `LegalEntityRecord` / `ContractRecord` and D06 Finance invoice/settlement/tax/journal records | TR-BASE-014, 026, 042, 044, 045 | D05 / D05; D06 / D06 | D05 remains legal-entity/contract/right SoR; D06 remains Finance actuals SoR. TIA may use approved references only. | Legal review/approval/execution and Finance posting/settlement transitions are department-owned; TIA does not infer enforceability, entitlement, tax or actuals |

### 3.1 Explicit conceptual families — not current runtime records

The following WP-1–WP-4 concepts are **not** treated as implemented fields or record families by this crosswalk:

- WP-1 ProductServiceIdentity, taxonomy assertions, aliases and SpecificationRevision.
- WP-2 typed/versioned CounterpartyCapability assertions and category-specific dimensions.
- WP-3 capability-led intake signal aggregate and DEMAND_LED / CAPABILITY_LED / HYBRID origin lifecycle.
- WP-4 TransactionType, RelationshipType, TIARole, ContractualRight reference and RemunerationScenario.

Their semantic decision options remain proposals pending the named authorities. Any future catalogue entry must link to the accepted decision and actual implementation commit; do not pre-create database columns or claim test coverage for conceptual fields.

## 4. State-transition crosswalk

The transition inventory is intentionally expressed at business-operation level. D02 must map each approved operation to the actual service/API/repository boundary and exact permission/action before runtime acceptance.

| Transition ID (draft) | Business transition | Minimum trace/evidence required | Acceptance oracle |
|---|---|---|---|
| TIA-WP5-T01 | TradeRequest create, amend, progress, close | Request source, actor, exact scope, previous/new version, changed requirement snapshot, evidence and reason | Legacy request snapshots remain readable; stale version rejected; no cross-Business access |
| TIA-WP5-T02 | Counterparty profile create/update/review | Source identity, exact scope, claimant/collector, normalized identity decision, evidence and reviewer | Role alone never promotes capability/verification; duplicate identity behavior is deterministic |
| TIA-WP5-T03 | Evidence register, assess, conflict, supersede | Source locator, source/collection time, claim key, polarity, evidence IDs, assessor, rationale and version lineage | Original source evidence is not overwritten; conflicting evidence remains visible; denial/audit failure follows accepted W1 contract |
| TIA-WP5-T04 | Verification check assess/review/reopen | Criterion, subject, evidence, outcome, reviewer, time, rationale and superseded check reference | Verification remains criterion-specific; no automatic legal/eligibility conclusion |
| TIA-WP5-T05 | Offer capture, revise, expire/withdraw | Original supplier quote/source, quote time, terms snapshot, evidence, version and reviewer | Offer quantity is not capability/stock; offer terms are not contract; original quote snapshot is preserved |
| TIA-WP5-T06 | Commercial analysis calculate/recalculate/review | Exact input offer versions, explicit cost/FX inputs, assumptions/exclusions, analyst/time and completeness | Missing inputs remain incomplete; no inferred cost/FX/tax; analysis does not mutate source Offer or Finance actuals |
| TIA-WP5-T07 | Discovery candidate create/review/link | Parent request ID/version, exact scope, source seed, collection time and deduplication outcome | Candidate cannot exist through this path without the required TradeRequest; no synthetic demand |
| TIA-WP5-T08 | RFQ draft/revise/approve/dispatch/receipt | Draft version, recipients, payload reference, approval decision, actor, provider receipt and correlation | Draft ≠ sent; unauthorized dispatch blocked before side effect; retry cannot duplicate send |
| TIA-WP5-T09 | D07 opportunity stage/review/approval/revenue-stage | D07 identity/version, exact scope, source/evidence, reviewers, Owner decision and Finance source reference | TIA cannot mutate D07 lifecycle via a read/link; forecast/contracted/invoiced/collected remain distinct |
| TIA-WP5-T10 | D05 legal review/contract execution and D06 Finance posting | Department-owned source record/version, reviewer/approver, signatory/posting evidence and jurisdiction | TIA cannot create legal rights, sign, post invoice/ledger or infer legal/tax outcome |

## 5. Proposed catalogue row contract and decision ownership

A complete future field/transition catalogue row should include the following columns. The column contract is a recommendation for D02 and Data Owners to accept or revise; it is not an approved schema.

1. Stable dataset ID, field/transition ID, catalogue version and supersession link.
2. Exact model path, field name, storage column, API/read projection and source version.
3. Business definition, data type, units, allowed values, null/UNKNOWN semantics and validation.
4. Source requirement (TR key and source location), architecture/decision mapping (AD/DEC) and rationale.
5. Data Owner, Data Steward, Data Custodian and escalation authority.
6. SoR, source-originator, projection/reference semantics and authoritative version.
7. Exact Group/Company/Business scope and permitted cross-scope purpose, if any.
8. Classification decision, policy version, rationale, data-subject/source sensitivity and prohibited uses.
9. Audience, action/purpose, recipient class, transfer jurisdiction, provider/subprocessor and onward-disclosure basis.
10. Evidence/provenance requirement, source terms, collected/as-of/reviewed timestamps, verification and conflict state.
11. Freshness/recheck rule, retention trigger/period, archival, legal hold, supersession and destruction authority.
12. Exact permission/action/resource/scope, denial behavior, audit event contract and append/readback/failure behavior.
13. Persistence owner, transaction boundary, uniqueness, concurrency, idempotency, migration/backfill and rollback/recovery.
14. Positive/negative acceptance test IDs, exact test commit/run IDs, result, skips, defects and gate disposition.

### 5.1 Decision owners for unresolved catalogue dimensions

| Decision | Accountable authority | Current disposition |
|---|---|---|
| Business meaning, allowed values and use | Relevant Data Owner; EMP-001 for TIA commercial meaning | Temporary ownership assignment exists; WP-1–WP-4 semantic options still OPEN |
| Source appraisal and evidence quality | D03 and originating source owner | Existing evidence primitives; D03 contract boundaries remain controlling |
| Classification, privacy, retention and legal hold | D05 with relevant Data Owner | UNASSESSED / OPEN |
| Financial semantics and Finance actuals | D06 | Specialist boundary established; WP-4 remuneration conventions OPEN |
| Canonical opportunity identity and lifecycle | D07 | Existing canonical SoR; capability-led representation/link decision OPEN |
| Exact schema, storage, permissions, audit and recovery | D02 under accepted W1 contracts | BLOCKED / W1 OPEN |
| Dataset IDs, catalogue versioning and change control | D02 with each Data Owner | No approved catalogue ID/version contract evidenced; decision OPEN |

## 6. Acceptance ledger — required tests, not claimed passes

The following IDs are proposed acceptance references for the future integrated WP-1–WP-5 batch. They are not existing test names and no result is claimed by this document.

| Proposed test ID | Required oracle | Existing test foundation / dependency |
|---|---|---|
| WP5-ACC-001 | Every actual persisted field and state transition maps to an approved catalogue row; no orphan field or stale mapping | D02 generated inventory; W1 exact source-of-truth inventory |
| WP5-ACC-002 | Every catalogue row has TR/AD/decision source, accountable owner, SoR, exact scope and approved classification disposition | Requirements matrix; DEC-TIA-DATA-002; D05 policy decision |
| WP5-ACC-003 | Every read/write/projection/export/dispatch action has an exact permission and positive/negative exact-scope tests | W1 accepted identity/authorization contract; no inferred permissions |
| WP5-ACC-004 | Every governed mutation has durable attributable audit append/ack/readback; failure never reports unaudited success | W1 accepted audit/outbox/recovery contract |
| WP5-ACC-005 | Every source-derived claim retains source locator, collection/as-of time, claim identity, reviewer/assessment and supersession lineage | TIA evidence/verification suites; D03 source contract |
| WP5-ACC-006 | Classification, purpose, audience, transfer, retention and legal hold are enforced only from approved field-level decisions | D05 + Data Owner decisions; W1 enforcement |
| WP5-ACC-007 | Migrations preserve legacy request/offer/evidence snapshots and have backup, restore, rollback and UNKNOWN reconciliation evidence | D02 migration/recovery contract; WP-1–WP-4 approved schema |
| WP5-ACC-008 | Offer, capability, capacity, stock, legal right, remuneration scenario and Finance actual remain distinct | WP-1–WP-4 accepted semantic contracts; TIA/D07/D05/D06 regression suites |
| WP5-ACC-009 | D07 link/projection is source-versioned, non-authoritative and separately authorized; it does not mutate or disclose D07 source data | D07 link decision; W1 exact-scope access |
| WP5-ACC-010 | External communication, RFQ, offer dispatch, signature, purchase, spend and payment remain blocked absent their specific approvals | TR-BASE-014, 037; Owner/D05/D06 controls |
| WP5-ACC-011 | Exact final integrated batch records commit SHA, workflow IDs, pass/fail/skip counts, defects and gate disposition | TR-BASE-016; CI is evidence only, not W1/W7/production acceptance |

## 7. Unresolved decisions and blockers

1. **D02 inventory:** export and reconcile actual model fields, repository/storage columns, migrations, service/API projections, permissions, audit events and tests to stable dataset/field IDs. This is not completed by the model-family inventory above.
2. **D05 policy:** approve or explicitly defer TIA classification taxonomy, field-level handling, privacy, permitted purpose, audience, transfer, retention, legal hold, archival and destruction.
3. **Data Owner decisions:** approve business meaning, permitted use, quality/freshness and domain lifecycle for each actual field family; EMP-001 remains temporary TIA commercial Data Owner unless the Owner changes it.
4. **WP-1–WP-4 contracts:** close taxonomy/identity, capability vocabulary/dimensions, capability-led intake/D07 link, commercial vocabularies, D05 rights references and D06 remuneration conventions.
5. **W1/D02:** accept dedicated identity, exact-purpose/scope authorization, source/evidence retrieval, durable audit/readback/failure handling, transaction/idempotency, migration and recovery contracts.
6. **Acceptance:** identify exact test modules/cases against the approved catalogue, execute one integrated batch on its exact final PR head and record skipped tests as not passed.

Until these decisions are accepted, conceptual fields remain proposals and existing field classifications remain UNASSESSED. No data transfer, provider use, outreach, schema migration, permission expansion, production activation or phase advancement is authorized by this crosswalk.

## 8. Source basis and inspection limitations

- `docs/requirements/TRACEABILITY_MATRIX.md` — TR-BASE-012, 014, 016, 022–026, 033–047.
- `docs/governance/TIA_DATA_DOMAIN_OWNERSHIP_REGISTER.md` — DEC-TIA-DATA-002 temporary accountability and stewardship boundaries.
- `docs/governance/TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md` — no approved TIA classifications; bounded model-family inventory and explicit limitations.
- `docs/implementation/TIA_WP5_COMMERCIAL_DOMAIN_TRACEABILITY_AND_GOVERNANCE_RECONCILIATION_2026-12-16.md` — record-family baseline, field-level contract, W1 dependency and integrated batch acceptance.
- `docs/implementation/TIA_WP1_WP5_INTEGRATED_ACCEPTANCE_READINESS_2026-12-16.md` — future integrated acceptance groups and non-claims.
- WP-1–WP-4 source-to-contract reconciliations and decision-option packets.

This review is a bounded repository-document and source-index inspection at the stated main SHA. It is not a complete line-by-line audit of every model, repository, migration, API, authorization rule, audit path, deployment or external system. Any field or behavior not evidenced in the inspected sources remains UNKNOWN / NOT EVIDENCED rather than assumed absent or approved.
