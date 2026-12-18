# TIA WP-3 Intake Governance, Classification, Retention and Decision Contract

**Date:** 2026-12-18  
**Work item:** Issue #1053 — WP-3 Capability-Led Opportunity Intake  
**Status:** DECISION-READINESS / GOVERNANCE TRACEABILITY — NOT AN APPROVED POLICY OR RUNTIME CONTRACT  
**Reviewed source baseline:** `36c72f04ecc13e15b2d22696cc8cd2566838da3b`  
**Related:** `TIA_CAPABILITY_LED_OPPORTUNITY_INTAKE_SOURCE_RECONCILIATION_2026-12-16.md`; `TIA_COMMERCIAL_DOMAIN_OWNER_DECISION_PACKET_2026-12-16.md`; `TIA_WP5_COMMERCIAL_DOMAIN_TRACEABILITY_AND_GOVERNANCE_RECONCILIATION_2026-12-16.md`; `TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_WORKING_MATRIX.md`; `TIA_WP2_WP3_D07_OPPORTUNITY_BOUNDARY_AND_ACCEPTANCE_TRACEABILITY_2026-12-18.md`.

## 1. Purpose and decision

This note converts the open WP-3 governance questions into a decision-ready contract outline. It separates:
- business ownership and permitted purpose;
- workflow stewardship and lifecycle;
- source/evidence appraisal;
- classification, privacy, retention and legal handling;
- technical custody, access, audit and recovery;
- D07 opportunity ownership and promotion.

**No policy value is selected here.** In particular, this note does not assign a classification label, retention duration, legal basis, permitted external source, freshness threshold, audience, deletion trigger, or cross-scope permission. It does not authorize a new persistent aggregate, API, provider, external transfer or production workflow.

## 2. Repository-grounded governance baseline

The inspected governance materials establish the following responsibility boundaries:
- EMP-001 is the temporary TIA commercial Data Owner under DEC-TIA-DATA-002.
- D01 stewards workflow completeness, hand-offs and lifecycle.
- D03 appraises source quality, methodology, provenance and evidence coverage; its source/evidence records remain under D03's own custody/contract.
- D05 owns classification/privacy/retention policy, legal interpretation, legal-entity/contract/right records and legal review.
- D06 owns financial interpretation, remuneration conventions and Finance records/actuals; it is not the WP-3 signal retention owner.
- D07 owns canonical Group opportunity identity and lifecycle.
- D02 is technical Data Custodian and implements approved schema/storage/access/audit/recovery controls under accepted W1 contracts.
- D04 stewards published knowledge derivatives only; its knowledge taxonomy is not a universal TIA classification scheme.

These accountability assignments do not themselves grant access, approve a new purpose, or authorize implementation.

The existing source-freshness working matrix deliberately assigns no universal TTL or age threshold. It distinguishes source publication, observation/as-of, collection, assessment/review, quote validity and analysis timestamps. Missing or incomparable timestamps remain UNKNOWN. Freshness must be decided by field, source and intended decision.

The WP-3 source reconciliation explicitly states that a TIA-side signal may be retained only within an approved workflow after ownership, classification, retention and W1 contracts are decided. D07 promotion additionally requires D07 acceptance of a truthful capability-led representation and an approved TIA–D07 link contract.

## 3. Candidate record boundary — still undecided

The conceptual `TIAOpportunitySignal` is not an inspected runtime class/table. Two ownership/SoR options remain open:

| Option | Description | Benefit | Risk / decision needed |
|---|---|---|---|
| A — new bounded TIA intake aggregate | Dedicated signal record distinct from TradeRequest, DiscoveryCandidate, Offer and D07 OpportunityRecord. | Expresses capability-led signals without fabricated buyer demand; preserves signal lifecycle. | Adds a new SoR and lifecycle; requires owner, classification, retention, identity, deduplication, audit and W1 acceptance. |
| B — extension of an existing TIA-owned record | Extend an existing record only if its business semantics genuinely include capability-led intake. | May reduce new persistence surface. | Current TradeRequest and DiscoveryCandidate are demand/request-bound; Offer is a supplier quotation snapshot. Stretching them would corrupt semantics and risk fabricated demand. |

**Source-based constraint:** the inspected current records do not provide a semantically safe host for a capability-only signal. Option B is not justified by simply adding fields to TradeRequest, DiscoveryCandidate, CounterpartyProfile or Offer. The accountable Data Owner must explicitly select the aggregate boundary and SoR; this note does not decide Option A by default.

## 4. Field families and decision ownership

The following is a candidate decision inventory, not a schema. The final field catalogue must be approved before D02 implements storage or enforcement.

| Field / information family | Business owner / steward | Required specialist input | Questions to decide |
|---|---|---|---|
| Signal identity, title, source wording, origin mode, lifecycle, accountable owner | EMP-001 / D01 | D02 for technical custody | What record owns it? Which fields are immutable? Who may create, triage, qualify, reject or archive? |
| Product/service and capability references | EMP-001 | D03 source appraisal; D05 for regulated/legal meaning; WP-1/WP-2 decisions | Which governed IDs can be referenced? How are unresolved identities represented? No source wording rewrite. |
| Counterparty reference and role | EMP-001 | D03; D05 where legal applicability is implicated | Resolve to existing CounterpartyProfile only where evidence supports identity; role is not capability or legal authority. |
| Evidence/source references, source owner, publication/observation/collection times, claim and assessment | Originating domain owner; D03 owns source/evidence methodology and coverage | D05 for source rights/privacy; D02 for accepted technical interface | Which evidence may be reused? Who appraises it? How are source restrictions, conflict and recheck handled? |
| Facts, source claims, inference, hypotheses, unknowns, conflicts | EMP-001 | D03; D01 | Which categories are mandatory? Who may promote a hypothesis to an assessed claim? Preserve original source text and provenance. |
| Geography, operating context and cross-border indicators | EMP-001 | D03 for evidence; D05 for legal/jurisdiction implications | What precision is supported? When is jurisdiction UNKNOWN and what decisions must stop? |
| Research task, assignment, qualification decision and hand-off | EMP-001 / D01 | D03; D02 for identity/audit | Who can assign and close tasks? What evidence is needed for each transition? |
| Classification, purpose, audience, onward disclosure and transfer constraints | Relevant Data Owner approves purpose and use; D05 owns policy | D02 implements; D03/source owners identify source restrictions | Approved label, permitted use, users, provider/subprocessor, jurisdictions and onward sharing? All currently OPEN. |
| Retention, legal hold, archive, deletion/destruction | Relevant Data Owner proposes business need; D05 owns policy/legal determination | D02 implements and proves; D03/D04 where evidence/derivative records are involved | Trigger, period, legal hold, source licence expiry, archival, deletion authority, downstream copies and proof? All currently OPEN. |
| Freshness and revalidation | EMP-001 decides commercial reliance; D03 defines evidence appraisal methodology | D05 for legal/regulated source validity; D02 for enforcement | Which source/field/decision rule applies? No universal TTL or automatic refresh. |
| D07 reference and promotion metadata | D07 owns target opportunity; EMP-001 owns TIA source record | D02 for link/access/audit contract | Link cardinality/type, deduplication, promotion evidence, scope, owner acceptance, retries and projection? OPEN. |

## 5. Mandatory semantic and lifecycle constraints

Any future approved design must preserve these constraints:

1. **Immutable origin:** DEMAND_LED, CAPABILITY_LED or HYBRID describes historical provenance. New evidence is appended; original origin is not rewritten.
2. **Claim categories do not collapse:** source statement, corroborated fact, inference, hypothesis, unknown and conflict remain distinguishable.
3. **No synthetic demand:** a capability-led signal can exist without buyer, problem, volume, price, purchase intent or forecast. Missing values stay unknown.
4. **No false counterparty resolution:** a possible buyer/customer/partner hypothesis is not a CounterpartyProfile or a confirmed relationship.
5. **No role-to-capability inference:** profile role, website statement, verification status and capability assertion remain distinct.
6. **No freshness shortcut:** collection or assessment time does not refresh the underlying source. Missing policy or incomparable dates yield UNKNOWN.
7. **No source-right inference:** public accessibility does not itself establish permission for collection, retention, onward disclosure, provider transfer or reuse.
8. **No lifecycle leakage:** proposed TIA intake states are separate from TradeRequest, DiscoveryCandidate, Offer and D07 opportunity stages.
9. **No automatic D07 creation:** READY_FOR_D07_REVIEW is a hand-off state, not an opportunity. Promotion requires the accepted D07 representation and link contract.
10. **No commercial authority:** triage, research, qualification or D07 linkage does not authorize outreach, RFQ, negotiation, offer acceptance, procurement, contract, payment or representation.
11. **Exact scope:** every read, write, evidence traversal, task assignment, export and link must respect approved Group/Company/Business scope and purpose. Scope alone is not authorization.
12. **History and correction:** source correction, conflict resolution, merge/split, rejection, archive, retention action and revalidation preserve attributable history under the accepted audit contract.

## 6. Classification and permitted-purpose decision packet

D05 and the relevant Data Owner must decide each field family and source class before D02 encodes policy. At minimum the decision record must state:
- classification/handling label and policy version;
- business purpose and prohibited purposes;
- authorized audience and role/action scope;
- source collection rights and restrictions;
- permitted processing and derivative creation;
- external provider/subprocessor and onward-transfer rules;
- permitted jurisdictions and cross-border conditions;
- export/reporting and publication rules;
- legal basis/notice/consent requirements where applicable;
- review owner, effective date and supersession process.

**Stop condition:** if a source's rights, classification, purpose, audience or transfer permission is unknown, the system must not silently treat it as public/approved or route it to an external provider. Preserve only within an already approved handling path; otherwise hold the item outside persistent/runtime processing pending a decision.

This is a decision checklist, not legal advice or a determination that any source is lawful to collect.

## 7. Retention, archival and deletion decision packet

No retention period is inferred. D05 and the relevant Data Owner must specify, per record and evidence family:
- retention trigger (creation, last valid use, closure, source expiry, contract end or another approved event);
- duration or event-based rule and policy version;
- treatment of source documents versus TIA observations/claims/assessments;
- legal hold, dispute, audit and investigation exceptions;
- archive eligibility, access restrictions and restoration rules;
- deletion/destruction authority and approval;
- dependent references, derived reports, exports, caches, backups and downstream copies;
- proof of execution and treatment of failed/partial deletion;
- source licence/terms expiry and re-use prohibition;
- whether a minimal audit tombstone/reference must remain and under whose authority.

Do not delete or retain indefinitely by default. A legal hold or policy conflict must stop automated destruction until the authorized owner resolves it. D02 cannot select business retention periods; it implements only an approved rule and produces evidence of enforcement.

## 8. Freshness and evidence lifecycle — no universal thresholds

For a signal, keep separate timestamps and meanings:
- source publication/update time, if supplied by the source;
- observation/as-of time represented by the source;
- TIA collection/capture time;
- assessment/review time;
- revalidation time, if later performed;
- signal lifecycle update time.

A new assessment is not a new observation. A fresh website visit does not prove a facility, service, capacity or stock is currently available. Revalidation must append a new observation/assessment and retain the prior state.

The policy must be field/source/decision-specific and define FRESH/ACCEPTABLE, STALE, UNKNOWN, CONFLICTING and RECHECK REQUIRED behavior, plus any explicit issuer expiry. No age band, duration or automated trigger is selected here.

## 9. Future acceptance obligations

No tests were executed for this document. The following are proposed future tests after policy and W1 decisions:

| ID | Acceptance behavior | Accountable decision dependency |
|---|---|---|
| GOV-01 | No signal persistence or provider processing when ownership, permitted purpose or classification is unresolved. | EMP-001 + D05; D02 W1 |
| GOV-02 | A capability-only signal exists without fabricated buyer/request/forecast fields, but only after SoR is approved. | EMP-001 |
| GOV-03 | Original origin and source wording remain immutable; later demand evidence is appended and provenance remains separable. | EMP-001 / D01 / D03 |
| GOV-04 | Evidence source publication, observation, collection and assessment times remain distinct; missing policy yields UNKNOWN. | D03 + EMP-001; D05 as applicable |
| GOV-05 | Restricted, expired or unlicensed source cannot be transferred to an unapproved provider or onward recipient. | D05 + Data Owner; D02 |
| GOV-06 | Retention, hold, archive and destruction enforce the approved versioned policy with partial-failure reconciliation. | D05 + Data Owner; D02 W1 |
| GOV-07 | Exact-scope and purpose authorization is checked on every read/write/evidence traversal/export/link; scope mismatch denies. | D02 W1 + relevant Data Owner |
| GOV-08 | Archive/reject/merge/split/correction preserves attributable history and does not mutate source evidence. | EMP-001 / D01 / D03; D02 |
| GOV-09 | TIA intake states cannot mutate TradeRequest/Offer or D07 stage; D07 changes cannot silently mutate TIA records. | EMP-001 / D07 |
| GOV-10 | D07 promotion fails closed until target representation, link cardinality/type, deduplication and owner acceptance are approved. | D07 + EMP-001; D02 |
| GOV-11 | No outreach, RFQ, procurement, negotiation or commitment is dispatched by intake/qualification/linkage. | EMP-001 / D01; separate action approval |
| GOV-12 | Backup/restore, crash/restart, retry, idempotency, audit read-back and deletion/hold recovery meet accepted W1 controls. | D02/Foundation W1 |

These are requirements, not passing test evidence. Existing TIA and D07 tests are adjacent foundations only.

## 10. Decision register and stop conditions

| Decision | Authority | Current status | Stop condition |
|---|---|---|---|
| WP-3 aggregate vs extension and TIA SoR | EMP-001; D01 workflow | OPEN | No runtime model/table/API |
| Field-level classification, privacy, purpose and audience | D05 + relevant Data Owner | OPEN | No unapproved persistence/processing/disclosure |
| Retention, legal hold, archive and deletion | D05 + relevant Data Owner | OPEN | No retention TTL or automated deletion |
| Source/evidence appraisal, provenance and coverage | D03 under its approved contract | OPEN for WP-3 integration | No direct D03 repository access or new source master |
| Freshness/recheck policy | D03 methodology; EMP-001 commercial reliance; D05 legal fields | OPEN | No universal TTL or inferred currentness |
| Workflow state machine and hand-offs | EMP-001 / D01 | OPEN | No state transition API |
| Capability assertion contract | EMP-001; D03; D02; D05 where legal meaning applies | OPEN | No capability runtime schema |
| D07 representation and TIA–D07 link contract | D07 owner/steward + EMP-001 | OPEN | No promotion, projection or synchronization |
| Durable identity, authorization, audit, transaction and recovery | D02/Foundation under W1 | BLOCKED by W1/#521 | No production/runtime activation |
| TIA production sequence | Existing W7/TIA-after-W7 controls | BLOCKED | No production release |

## 11. Required decision outputs before implementation

A decision is not complete merely because a PR merges or CI passes. The decision packet must contain:
1. named accountable approver and authority basis;
2. explicit selected option and rejected alternatives;
3. field/record scope and exact purpose;
4. classification/retention/transfer/freshness decisions or explicit exclusions;
5. system-of-record and stewardship assignments;
6. access and prohibited-action matrix;
7. lifecycle/transition authority;
8. source/evidence requirements and uncertainty behavior;
9. D07 linkage/promotion contract where relevant;
10. testable acceptance criteria and required evidence;
11. effective date, version, review date and supersession process.

## 12. Non-claims and next sequence

- This note does not approve an intake aggregate, classification, retention period, freshness threshold, provider, data transfer or D07 promotion.
- No schema, migration, API, permission, repository, workflow, UI or runtime code was changed.
- No tests were run; GOV-01–GOV-12 are NOT PASSED.
- W1/#521 remains OPEN / BLOCKING; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain NOT ACCEPTED.
- The 8-file documentation PR remains draft and unmerged; its CI/mergeability state does not satisfy these decisions.

**Recommended sequence:** obtain EMP-001's explicit WP-3 record/SoR and lifecycle decision; obtain D05's field-level classification/retention/purpose decisions with source-owner input; obtain D03's evidence/freshness methodology; obtain D07's capability-led representation and link decision; then let D02 map only the accepted contract to W1 technical controls and integrated acceptance tests. No one approval substitutes for the others.


---

## 13. Delegated decision update — 2026-12-19

**Superseding decision:** `DEC-TIA-WP3-INTAKE-001` records the conceptual/domain decision under the Owner-approved interim role-substitution authority (DEC-AUTH-004), with the assistant acting transparently as the unstaffed EMP-001/D01/D07 decision surrogate for routine internal matters.

The following earlier open statements are superseded only to the extent stated:
- Section 3's aggregate/SoR choice is no longer undecided: select a separate bounded conceptual `TIAIntakeSignal` as the TIA intake-signal SoR. This is not a runtime class/table or persistence authorization.
- Section 10's WP-3 aggregate-vs-extension decision is APPROVED UNDER DELEGATION — conceptual/domain scope only.
- The D07 boundary is confirmed: D07 OpportunityRecord remains the canonical Group opportunity identity/lifecycle; no automatic TIA-to-D07 creation, promotion, merge, synchronization or stage transition.

The following remain OPEN or BLOCKED:
- D05 field-level classification, privacy/legal basis, legal interpretation, retention, legal hold, archive/deletion and professional legal determinations.
- Source-specific collection/retention/transfer rights and any external provider or cross-border transfer.
- Numeric freshness thresholds or universal TTLs; unknown/incomparable timestamps remain UNKNOWN.
- Detailed D07 representation/link cardinality and promotion contract beyond the no-automatic-promotion boundary.
- D02 runtime schema, persistence, access, audit, recovery and enforcement pending W1/#521 and applicable DB2-L controls.
- WP-2/WP-3 integrated acceptance evidence; GOV-01–GOV-12 remain NOT PASSED.

This is an interim assistant decision-surrogate record, not an independent departmental review or legal/professional sign-off. It creates no identity, permission, runtime activation, provider, external communication, spend or production authorization.


## 14. D01 workflow decision update — 2026-12-19

`DEC-TIA-WP3-WORKFLOW-001` selects the conceptual TIAIntakeSignal workflow states: RECEIVED, TRIAGE, RESEARCH, EVIDENCE_REVIEW, PARKED, READY_FOR_D07_REVIEW, REJECTED and CLOSED_NO_ACTION.

The workflow state is separate from claim assessment, counterparty verification, source freshness and legal review. READY_FOR_D07_REVIEW is only a hand-off state. No VERIFIED, QUALIFIED_OPPORTUNITY, D07_CREATED, PROMOTED, CONTRACTED or AVAILABLE state is part of the intake lifecycle.

D01 task/workflow design is now approved under interim role substitution at the conceptual level. No task API, workflow API, permission, persistence, audit producer, retention rule or runtime transition is authorized. W1/#521 and D05 policy boundaries remain in force.


## 15. D07 linkage decision update — 2026-12-19

`DEC-TIA-D07-LINKAGE-001` selects a conceptual many-to-many association between TIAIntakeSignal and D07 OpportunityRecord, mediated by an explicit, versioned, evidence-backed link. The initial relationship meaning is CONTRIBUTES_EVIDENCE_TO and is non-authorizing.

No association record/table/API/permission, cross-scope access, synchronization or automatic promotion is implemented or authorized. A D07 OpportunityRecord must already satisfy D07's own entry/evidence requirements independently of the capability signal. TIA and D07 lifecycles remain independent. W1/#521 remains blocking.


## 16. Bounded classification application — 2026-12-19

`DEC-TIA-WP2-WP3-CLASSIFICATION-001` applies the existing Owner-approved DEC-TIA-MVP-OPERATING-001 source-based classification rules:
- qualifying public source material may be PUBLIC only where source terms permit the intended use;
- paid/licensed/private counterparty and commercial material remains BUSINESS_CONFIDENTIAL;
- WP-2 internal capability assessments and WP-3 TIAIntakeSignal aggregates default to BUSINESS_CONFIDENTIAL because they include internal research, hypotheses, appraisal and commercial prioritization;
- mixed/unknown/source-rights-uncertain material fails closed as BUSINESS_CONFIDENTIAL.

This is a bounded operational application, not a new universal TIA taxonomy or legal opinion. No runtime access or external transfer is granted. Retention, legal hold, deletion, legal basis and source-right determinations remain open.


## 17. WP-3 pure domain implementation update — 2026-12-19

`DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001` authorizes and records the pure non-persistent implementation:
- `TIAIntakeSignal` represents a sourced capability/market/service research lead, distinct from TradeRequest, Offer and D07 OpportunityRecord.
- Buyer segment, customer problem, demand, quantity, price and solution are only typed hypotheses, not canonical facts.
- The eight-state lifecycle is implemented as a pure transition function with attributable transition-intent data. This object is not durable history or audit.
- External-source signals require evidence references; internal research may retain an internal origin reference without pretending to have external evidence.

The successful TIA Operational Acceptance run 50401037348 covers the new model/lifecycle tests. It does not establish persistence, access control, classification enforcement, retention, legal hold, deletion, source rights, external transfer or D07 linkage. Those remain governed by the existing open policy/W1 gates.


## 18. In-memory scope/reference validation and test evidence — 2026-12-19

WP-3 now has a pure validator for supplied counterparty, capability assertion and source-evidence references. It rejects missing references, cross-scope records and a capability assertion whose counterparty is not explicitly listed on the signal. It performs no I/O and does not replace application authorization, persisted foreign-key integrity or durable audit.

TIA Operational Acceptance run 50401410265 completed SUCCESS with 99 passed and 1 warning at code head `90af637a35f2529086b57b2ebabc6bbdfd08946e`. This does not change D05 classification/retention/source-right gates or W1 persistence and activation gates.


## 19. Integrated WP-2/WP-3 domain test evidence — 2026-12-19

A focused integrated test now verifies the capability-to-intake research path using already supplied, exact-scope CounterpartyProfile and EvidenceItem records. The signal is explicitly parked when independent D07 buyer/problem evidence is missing; no buyer, TradeRequest or D07 OpportunityRecord is synthesized. A cross-Business combination fails validation.

TIA Operational Acceptance run 50401699352 completed SUCCESS (101 passed, 1 warning). The test proves only pure in-memory domain behavior. It does not authorize or establish persistence, access control, retention/deletion, classification enforcement, provider transfer, D07 linking or production activation.
