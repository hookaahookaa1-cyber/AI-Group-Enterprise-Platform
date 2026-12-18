# TIA WP-2 — Specialist Decision Request and Evidence Packet

**Date:** 2026-12-18  
**Work item:** Issue #1053 / WP-2 Counterparty Capability Network  
**Status:** DECISION REQUEST — NOT APPROVED EXCEPT FOR THE OWNER'S PRELIMINARY CHOICE 1 DOMAIN DIRECTION  
**Decision baseline:** `TIA_WP2_OWNER_DECISION_PRELIMINARY_DOMAIN_REFERENCE_2026-12-18.md`  
**Requirements baseline:** `TIA_WP2_PRELIMINARY_CAPABILITY_CATEGORY_ACCEPTANCE_MATRIX_2026-12-18.md`  
**Existing governance:** DEC-TIA-DATA-002; TIA Data Classification Working Matrix; W1/#521; W7 and production gates.

## 1. Purpose and decision discipline

This packet converts the remaining WP-2 design gaps into attributable questions for the existing authorities. It does not ask any department to approve another department's mandate. The Owner's Choice 1 approval is limited to a preliminary semantic/domain reference; all questions below remain OPEN until answered by the named authority and recorded with evidence.

A decision may select an option, reject a proposal, or explicitly defer it. Silence, PR merge, CI success, a public website, or a model-generated suggestion is not approval.

## 2. EMP-001 — commercial domain decisions

**Authority:** EMP-001 as the temporary TIA Operating Business Owner / commercial Data Owner under DEC-TIA-DATA-002. The Group Owner's reserved authority is unchanged.

| ID | Decision requested | Options / safe default for decision | Required output |
|---|---|---|---|
| WP2-EMP-01 | Confirm initial category scope for the first future capability slice. | Select a bounded subset of the candidate families in the preliminary matrix, or defer category selection. Do not treat the candidate list as an exhaustive taxonomy. | Named categories, explicit exclusions, rationale, effective version. |
| WP2-EMP-02 | Approve category-specific minimum dimensions and distinguish required, optional, conditional and not-applicable values. | Approve per-category dimension tables only where business use justifies them; otherwise preserve source wording and UNKNOWN. No universal field list. | Dimension matrix with meaning, unit/basis where applicable, allowed missing states, steward and acceptance IDs. |
| WP2-EMP-03 | Define what decision use a capability assessment may support. | Keep evidence observation, reviewed claim and independently corroborated fact distinct. State which commercial workflow decisions may consume each state; no automatic legal eligibility. | Permitted-use matrix and prohibited inferences. |
| WP2-EMP-04 | Approve business triggers for rechecking capability claims. | Define decision-specific triggers with D03 source input; defer numeric TTLs unless justified and approved. No universal TTL. | Trigger matrix by category/dimension/decision, stale-for-use handling, accountable reviewer. |
| WP2-EMP-05 | Approve commercial geography granularity and when a site/port/route may support wider service-area claims. | Preserve exact source precision by default; any generalization requires explicit rule and evidence. | Geography interpretation rules and examples; no inferred jurisdictional coverage. |
| WP2-EMP-06 | Approve which capacity measures are useful for commercial screening and what comparisons are permitted. | Keep original units, time basis, location, scope, period and method. No conversion/aggregation without approved UOM and comparability authority. | Approved measures and comparison constraints; D06 review where used in financial calculations. |
| WP2-EMP-07 | Approve commercial handling of partner, agent, subcontractor, carrier, custodian and representative claims. | Preserve relationship as source-backed claim; do not infer agency, ownership, control, exclusivity or authority to bind. | Commercial relationship vocabulary and required evidence; legal effect referred to D05. |

**Owner boundary:** these decisions cannot grant legal rights, access permissions, source transfer, provider usage, retention policy, production activation, spend, outreach or binding commercial authority.

## 3. D03 — source provenance and evidence appraisal

**Authority:** D03 Research for source appraisal, corroboration and provenance stewardship. D03 does not decide commercial eligibility or legal interpretation.

| ID | Decision requested | Required output |
|---|---|---|
| WP2-D03-01 | Define source suitability by claim type (e.g. existence of service, named site, equipment, route, capacity, certification statement, partner relationship). | Claim-type/source-type appraisal matrix; distinguish self-declaration, official registry, issuer document, independent inspection, transaction evidence and other sources only where their scope is actually supported. |
| WP2-D03-02 | Define corroboration expectations and conflict handling for each claim type. | What counts as independent corroboration; how conflicting, withdrawn, corrected or superseded statements remain attributable and visible. |
| WP2-D03-03 | Define provenance minimums and temporal semantics. | Source identity/reference, exact observation, collection time, publication/effective time if supplied, reviewer/assessment time and limitations; do not collapse timestamps. |
| WP2-D03-04 | Define source recheck evidence and triggers to support EMP-001's business freshness decisions. | Recheck mechanisms and evidence quality; numeric TTL remains unapproved unless separately decided by the proper authority. |
| WP2-D03-05 | Define how source wording, geographic precision, quantity units and relationship statements are retained without normalization loss. | Source-preserving extraction/review rules and examples; ambiguous or incomparable statements remain unresolved. |

D03 output must not claim a website inspection proves live operations, capacity, ownership, custody, certification validity, legal authority or availability unless the source/evidence actually establishes that precise proposition.

## 4. D05 — legal, regulatory and information-governance decisions

**Authority:** D05 Legal & Governance for legal/regulatory interpretation and classification/privacy/retention policy within its mandate. EMP-001 remains the commercial Data Owner. D05 review does not replace a regulator, issuer or legal adviser where required.

| ID | Decision requested | Required output |
|---|---|---|
| WP2-D05-01 | Identify capability categories/attributes that may encode regulated activity, licensing, certification, legal agency, customs, market-access or jurisdictional meaning. | Legal-review trigger list and explicit boundary between factual source claim and legal conclusion. |
| WP2-D05-02 | Define evidence and human-review requirements before any legal/regulatory statement is used as a conclusion. | Required issuing authority, jurisdiction, scope, effective period and review record; no AI-inferred legal eligibility. |
| WP2-D05-03 | Review relationship terms with legal effect (agent, representative, carrier, custodian, subcontractor, exclusive partner, authorized signatory). | Terms requiring D05 review and what evidence is necessary; no authority-to-bind inference. |
| WP2-D05-04 | Decide field/record classification and handling policy for WP-2 capability records and linked source material. | Classification, permitted purpose, audience, disclosure, transfer and onward-transfer policy. Until approved, fields remain UNASSESSED and no transfer is authorized. |
| WP2-D05-05 | Decide retention, review, legal hold, archival and destruction requirements for capability assertions and source evidence. | Approved lifecycle schedule and legal-hold authority. No period may be inferred from another domain's policy. |

D05's decisions must be recorded in the authoritative governance register/matrix, not only in a WP-2 proposal.

## 5. D06 — financial and commercial measurement review

**Authority:** D06 Finance & Administration for financial interpretation and finance records. D06 does not determine source truth, legal eligibility or commercial Data Owner scope.

| ID | Decision requested | Required output |
|---|---|---|
| WP2-D06-01 | Review capacity/throughput/volume measures that may feed financial or landed-cost calculations. | Required unit, period, location, conversion source, precision and comparability rules; unknown basis blocks calculation. |
| WP2-D06-02 | Define treatment of financial capacity claims, tariffs, service pricing and published rates used in commercial analysis. | Distinguish marketing rate, indicative price, quote, contract rate and actual cost; required currency, validity, tax/exclusion and evidence fields. |
| WP2-D06-03 | Define when a capability claim may be consumed as an assumption in a financial scenario. | Assumption label, source lineage, reviewer, sensitivity and explicit non-actual/non-committed status. |

No capability assertion creates a quote, payable amount, committed capacity, cost, revenue or accounting record.

## 6. D02 / Foundation — technical custody and W1 dependency

**Authority:** D02 Technology & AI Systems as technical Data Custodian, with Foundation and relevant Data Owners. This section is a dependency request, not permission to implement around W1.

| ID | Decision/evidence required | Required output |
|---|---|---|
| WP2-D02-01 | Identify the exact-scope subject/parent linkage and access boundary for any future capability assertion. | Accepted schema/record ownership and Group/Company/Business scope contract. |
| WP2-D02-02 | Define trusted service authorization for create/read/update/review/supersede/export and deny behavior. | Permission/action matrix, principal/purpose/scope binding and negative tests under W1. |
| WP2-D02-03 | Define durable audit append, acknowledgement, readback and failure-safe behavior for capability changes and reads. | Accepted audit contract and failure/reconciliation tests; no write/read path before W1 acceptance. |
| WP2-D02-04 | Define transaction, concurrency, idempotency, version and supersession boundaries. | Exact connection/UoW, conflict and retry contract; preserve immutable history. |
| WP2-D02-05 | Define persistence, migration, backup/restore, rollback and recovery acceptance. | Approved migration/recovery plan and evidence, under DB2-L/#1358 and W1 requirements. |

**Hard dependency:** W1/#521 remains OPEN / BLOCKING WP-2. DB2-L/#1358 and production/#455 remain separate open gates. This packet does not authorize schema, API, permission, runtime, provider or production changes.

## 7. Cross-authority resolution order

1. EMP-001 confirms the bounded initial business categories and intended decisions.
2. D03 defines evidence appraisal and provenance constraints for those categories.
3. D05 identifies regulated/legal interpretation boundaries and separately decides classification, transfer and lifecycle policy.
4. D06 reviews only measures/prices used in financial interpretation.
5. EMP-001 resolves commercial semantics within the approved specialist constraints; unresolved conflicts remain OPEN and escalate to the proper authority.
6. D02/Foundation may design the technical contract only after business semantics and W1 identity/audit/persistence requirements are accepted.
7. CAP-001–CAP-024 are mapped to future tests; no scenario is passed by this decision packet.

## 8. Required decision record fields

Every response must include:
- decision ID(s), exact category/field/scope and version;
- decision-maker and specialist reviewers;
- SELECT / REJECT / DEFER, with chosen option;
- rationale and source/evidence references;
- effective date, review trigger and supersession rule;
- affected vocabulary, SoR, field catalogue, classification, access, audit and test IDs;
- explicit limitations and non-authorizations.

If no decision is made, record OPEN with the accountable owner and next evidence/action. Do not infer approval from silence.

## 9. Current disposition

- Owner Choice 1: **APPROVED — PRELIMINARY DOMAIN REFERENCE ONLY**.
- Category taxonomy and category-specific required dimensions: **OPEN**.
- D03 source appraisal/corroboration/freshness evidence rules: **OPEN**.
- D05 legal/regulatory and classification/retention/transfer policy: **OPEN / UNASSESSED**.
- D06 financial measurement/use rules: **OPEN where applicable**.
- D02/Foundation technical contract: **BLOCKED by W1/#521**.
- CAP-001–CAP-024: **ACCEPTANCE INPUTS — NOT PASSED**.
- WP-2 runtime contract and package acceptance: **NOT ACCEPTED**.

**Next action:** obtain attributable decisions from the named authorities and reconcile them into the authoritative registers before preparing any runtime implementation proposal.


---

## 10. Interim role-substitution operating instruction — 2026-12-19

This packet must be interpreted with `DEC-AUTH-004`. The current assistant is the Owner-delegated interim decision surrogate across D01–D09 while the roles remain unstaffed. Therefore, routine internal decisions listed for EMP-001, D03, D06, D01 and other departments are to be analyzed, decided, documented and progressed by the assistant from the relevant functional perspective; they are not a queue awaiting nonexistent departmental Agents or employees.

The assistant must:
- make the bounded commercial/domain decisions within the temporary EMP-001 Data Owner assignment;
- make routine workflow decisions from the D01 perspective;
- make ordinary source-appraisal and provenance design choices from the D03 perspective, preserving unknown/conflicting evidence and not claiming independent verification;
- make ordinary financial-modeling/measurement design choices from the D06 perspective without creating financial commitments or accounting actuals;
- make technical custody/design decisions from the D02 perspective only within accepted architecture and W1 gates;
- document the actual authority basis as **assistant interim decision surrogate**, never as a separate human/production-Agent approval.

The following remain hard boundaries:
- D05 legal/regulatory conclusions, qualified legal opinions, and any genuinely professional sign-off are not fabricated; where required, hold only the affected conclusion/action.
- Classification/retention/legal-hold/deletion/source-right/transfer policy remains subject to D05 policy authority and any Owner-reserved determination.
- D07 lifecycle representation/link decisions must preserve the canonical Group opportunity model; the assistant may make routine internal D07-perspective decisions under role substitution but must not claim independent D07 review.
- D02 runtime persistence/access/audit/recovery implementation remains blocked by W1/#521 and related accepted contracts.
- No spending, paid provider activation, credentials, external transfer, outreach, RFQ, binding commitment or production action is authorized by this operating instruction.

`DEC-TIA-WP3-INTAKE-001` resolves the conceptual WP-3 intake boundary and supersedes the Owner-facing O-1/O-2/O-3 questions. The remaining rows in this packet are a work queue for the assistant's delegated analysis and decision work, with only genuine professional, independent-assurance, Owner-reserved and Foundation gates held.


---

## 11. WP-2 initial category/dimension decision recorded — 2026-12-19

`DEC-TIA-WP2-CAPABILITY-001` resolves EMP-001 routine commercial-domain items WP2-EMP-01 and WP2-EMP-02 under the assistant's interim role-substitution authority:
- Initial pilot families selected: goods supply/manufacture; export/import/distribution; transport/freight services; port/terminal operations; warehousing/handling; inspection/testing services.
- Deferred: insurance, brokerage, agency/intermediary and other specialist services; rights-bearing and legal-status assertions are not inferred.
- Category-specific conceptual minimum dimensions are recorded in the decision. They are source-dependent and are not mandatory database columns.

This does not approve a final enterprise taxonomy or runtime vocabulary. It does not decide D05 legal interpretation, classification, source rights, privacy, retention, legal hold, deletion or transfer policy. It does not select numeric freshness TTLs or create a capability score. D03 source-appraisal methodology, D06 financial calculation rules where relevant, and D02/W1 technical controls remain distinct work items; the assistant will continue their routine internal analysis under role substitution without fabricating independent assurance.

No CAP-001–CAP-024 case is passed. W1/#521 remains OPEN/BLOCKING runtime work.


## 12. D03 source-appraisal baseline recorded — 2026-12-19

`DEC-TIA-WP2-EVIDENCE-001` resolves the routine D03-perspective design work for initial source appraisal and provenance:
- claim fitness is proposition-specific, not a universal source ranking;
- self-declaration, website publication, official registry, issuer document, independent inspection and historical transaction evidence retain distinct evidential meanings;
- no source proves more than its actual subject, scope, jurisdiction and period;
- source wording and provenance plus publication/as-of, observation, collection, assessment and expiry times remain distinct;
- no numeric TTL or universal confidence threshold is selected; unresolved evidence remains UNKNOWN/CONFLICTING as appropriate.

This is the assistant's interim D03 decision-surrogate record, not separate D03 approval or independent assurance. D05 legal/regulatory and information-governance determinations remain open. No CAP test is passed.


## 13. D06 financial-use boundary recorded — 2026-12-19

`DEC-TIA-WP2-FINANCE-001` resolves the routine D06-perspective financial-modeling boundary:
- capacity/output/throughput remain source claims with original unit, period, location, category, method and attribution;
- internal scenario use requires comparability and explicit assumption/uncertainty labels;
- nominal or historical capacity is not current availability, committed allocation, stock or Offer quantity;
- incomparable measures are not aggregated or converted;
- published rates remain non-binding source claims, not Offers, contract rates or actual costs;
- no revenue, commission, fee, payable, invoice, settlement or accounting actual is inferred.

This is an interim assistant D06 decision-surrogate record, not separate Finance approval. No financial commitment, payment, accounting mutation or external action is authorized.


## 14. Bounded D05 classification application recorded — 2026-12-19

`DEC-TIA-WP2-WP3-CLASSIFICATION-001` applies the existing Owner-approved source-based classification policy to the WP-2/WP-3 design:
- source fragments may be PUBLIC only if genuinely public and source terms permit intended collection/processing/transfer;
- paid/licensed data, private conversations, quotes and non-public commercial context remain BUSINESS_CONFIDENTIAL;
- internal WP-2 capability assessments and WP-3 TIAIntakeSignal aggregates default to BUSINESS_CONFIDENTIAL;
- mixed/unknown/source-rights-uncertain content fails closed as BUSINESS_CONFIDENTIAL.

This is a bounded interim D05-perspective policy application, not a new universal taxonomy, legal opinion or independent D05 review. No provider transfer or runtime access is authorized. Retention, legal hold, deletion, legal basis and specific source rights remain open.
