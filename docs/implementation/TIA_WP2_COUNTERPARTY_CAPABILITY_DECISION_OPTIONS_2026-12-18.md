# TIA WP-2 Counterparty Capability — Decision Options and Recommended Defaults

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-2  
**Status:** DECISION SUPPORT — RECOMMENDATIONS ONLY; NOT AN APPROVED CONTRACT  
**Baseline:** `main` at the commit used to create this branch  
**Inputs:** `TIA_COUNTERPARTY_CAPABILITY_SOURCE_AUDIT_2026-12-16.md`; `TIA_COUNTERPARTY_CAPABILITY_NETWORK_PROPOSAL_2026-12-09.md`; `TIA_PRODUCT_SERVICE_SOURCE_TO_CONTRACT_RECONCILIATION_2026-12-16.md`; DEC-TIA-DATA-002; DEC-GROUP-004; TIA Data Classification Working Matrix; current TIA company/evidence/verification/website-inspection source.

## 1. Purpose and limits

The current TIA source has a scoped `CounterpartyProfile`, role labels, source-linked `EvidenceItem`, `ClaimAssessment`, criterion-level `VerificationCheck` and bounded website inspection. The bounded source audit found no typed/versioned capability assertion runtime model.

This note converts the open WP-2 questions into decision options and recommended defaults for EMP-001 and the relevant stewards/specialists. It is decision support only. It does not approve a capability vocabulary, source hierarchy, freshness rule, relationship meaning, runtime schema, API, permission, migration, matching/ranking or production operation.

A recommendation is not an approval. Every item remains OPEN until the accountable authority records an attributable decision.

## 2. Current source facts and invariant boundaries

- `CounterpartyProfile` remains the existing TIA party identity parent. Do not create a second counterparty master.
- `CounterpartyRole` currently describes participation labels (buyer, supplier, manufacturer, exporter, importer, distributor, logistics provider). A role is not proof of a specific activity, route, site, equipment, capacity, availability or legal authority.
- `EvidenceItem`, `ClaimAssessment` and `VerificationCheck` are reusable provenance/review primitives where their subject and claim semantics fit. Do not create a parallel evidence repository.
- `WebsiteInspectionService` captures website observations as evidence. A website statement remains a source claim; crawling does not prove live operations or current capacity.
- Offer quantity/price/terms remain Offer facts; they do not prove capacity, stock, allocation or guarantee.
- Stock owner, custodian, location, observed quantity and availability belong to the separate inventory boundary, not a capability assertion.
- A verified counterparty identity does not verify every capability. Review must be claim-, dimension-, scope- and time-specific.
- Exact Group/Company/Business scope remains mandatory. Existing repositories are not authorization boundaries; W1 contracts govern service access, audit and persistence.

## 3. Recommended decision options

### OD-03.1 — Capability assertion ownership and SoR

**Options**

- A. Create a new global partner/capability master.
- B. Attach scoped capability assertions to the existing TIA `CounterpartyProfile`.
- C. Store capabilities only as free-text notes on the profile.

**Recommended default: B.**

This preserves one party identity, supports multiple/conflicting/conditional claims, and avoids turning a profile into a single mutable company-wide capability statement. Candidate capability SoR is the TIA capability-assertion layer attached to the existing profile; this SoR designation remains subject to EMP-001 approval and W1 technical custody.

**Authority:** EMP-001 as temporary TIA commercial Data Owner; D03 for source/evidence stewardship; D02 for custody only after W1 acceptance.

### OD-03.2 — Capability category and activity vocabulary

**Options**

- A. Reuse `CounterpartyRole` as the capability vocabulary.
- B. Define a separate controlled capability-category/activity vocabulary, aligned to WP-1 Product/Service categories where applicable.
- C. Allow unrestricted free-text categories as canonical values.

**Recommended default: B.**

Keep party participation role separate from what the party claims it can supply or perform. Candidate top-level families for decision review (not an approved exhaustive list): goods supply/manufacture; export/import/distribution; transport modes and freight services; port/terminal operations; warehousing/handling; inspection/testing/certification services; insurance/brokerage services; and other specialist services. Each category must be approved with a steward and explicit scope before becoming controlled data.

Unresolved source wording must remain preserved and unclassified rather than forced into a guessed category.

**Authority:** EMP-001 for commercial semantics; D03 for source appraisal; D05 for legal/regulatory meanings where applicable.

### OD-03.3 — Required dimensions by capability category

**Options**

- A. One universal capability form with every field required.
- B. Category-specific dimension profiles with a small common assertion envelope.
- C. Free-text-only capability statements.

**Recommended default: B.**

The common envelope should identify the counterparty, exact scope, category/activity, source wording, source/evidence references, observed/collected/review times, assessment and version/supersession relationship. Category profiles should define only relevant dimensions, such as:

- **Goods supply/manufacture:** product/service reference where resolved, grade/form/specification, site, process/resource claim, stated output basis and limitations.
- **Transport/logistics:** mode, route/port/site coverage, cargo restrictions, equipment/resource attribution, service leg, schedule/lead time and capacity basis.
- **Warehousing/handling:** named site, facility/service type, handling constraints, cargo compatibility and stated capacity basis.
- **Inspection/testing:** service scope, method/standard as stated, facility/location and evidence of accreditation where applicable; no legal conclusion from a badge/logo.
- **Other services:** activity, service area, operating conditions, constraints and any category-specific measurable dimensions.

Do not require irrelevant fields, and do not infer a missing value. EMP-001 must approve the initial categories and their minimum dimensions before implementation.

**Authority:** EMP-001; D03 for source/evidence requirements; D05 for legally regulated service claims.

### OD-03.4 — Assertion identity, version and lifecycle

**Options**

- A. Mutate one current capability row in place.
- B. Preserve each assertion and material revision with stable identity/version and explicit supersession history.
- C. Append raw evidence only and derive capability state informally.

**Recommended default: B.**

A material change in category, site, route, capacity basis, operating condition, partner attribution or validity must not erase the earlier assertion. Keep source publication, observation, collection, effective and assessment/review times distinct. A new version does not automatically become more trustworthy or current.

Candidate states for decision review: UNASSESSED, UNDER_REVIEW, CORROBORATED, VERIFIED_FOR_SCOPE, CONFLICTING, STALE, REJECTED and SUPERSEDED. These are conceptual labels only. Their transition rules, meaning, who may assign them and whether they map to existing assessment/verification outcomes require explicit approval. Do not add a company-wide VERIFIED promotion.

**Authority:** EMP-001 for commercial state meaning; D03 for evidence appraisal; D02 for audit/version enforcement after W1.

### OD-03.5 — Source hierarchy and independent verification

**Options**

- A. Treat company websites and self-declarations as verified.
- B. Define claim-type-specific source suitability and independent corroboration rules.
- C. Apply one universal source ranking to every claim.

**Recommended default: B.**

Source authority is claim-specific. A company website may be suitable evidence that the company publicly advertises a service, but not independent proof of equipment ownership, current capacity, licensing, route operations or contractual authority. An issuer/registry is authoritative only for the statement and period it actually issues. Preserve source identity, exact wording, retrieval/observation time, scope and evidence lineage.

For each initial category, EMP-001 and D03 should decide:
- which claims can remain self-declared;
- which require independent corroboration before decision use;
- which require issuer/registry confirmation;
- which require physical inspection, direct counterparty confirmation or specialist review;
- what contradictory or inaccessible sources mean (UNKNOWN/CONFLICTING, not inferred positive).

D05 defines legal applicability; this note does not prescribe a universal legal evidence hierarchy.

**Authority:** EMP-001 and D03; D05 for legal/regulatory claims.

### OD-03.6 — Freshness and recheck policy

**Options**

- A. Apply one numeric TTL to all capability claims.
- B. Define source-, dimension- and decision-specific recheck policy; missing policy means freshness UNKNOWN.
- C. Treat the latest collected claim as current indefinitely.

**Recommended default: B.**

Volatility differs by fact: legal registration, facility location, operating route, fleet/equipment, nominal capacity, available capacity, service price and schedule cannot share one universal TTL. Preserve explicit source expiry/effective periods when supplied. Where a recheck policy is not approved, do not invent a TTL or infer current validity from a recent crawl. Retain historical evidence but do not present it as current for a decision when freshness is UNKNOWN or policy says STALE.

No numeric TTL, confidence threshold or automatic stale evaluator is authorized by this recommendation.

**Authority:** EMP-001 for decision-use policy; D03 for source recheck; D05 for legal validity periods; D02 for later technical enforcement.

### OD-03.7 — Geography and location precision

**Options**

- A. Promote any stated country to coverage of all ports/sites in that country.
- B. Preserve source-stated geographic level and precision; generalize only under an approved hierarchy and evidence rule.
- C. Store only free-text location.

**Recommended default: B.**

Distinguish country, region, named port, terminal, route, facility/site and service radius. Preserve the exact source location phrase and any resolved identifier separately. A capability evidenced at one site or port must not be generalized to a country, network or all company locations. Ambiguous location remains unresolved.

**Authority:** EMP-001 for commercial interpretation; D03 for source/location provenance; D05 where location implies jurisdictional applicability.

### OD-03.8 — Capacity, availability and aggregation

**Options**

- A. Store one company-wide capacity number and sum available figures.
- B. Preserve independent measures with unit, time basis, location, category, source and status; aggregate only under an approved method.
- C. Treat missing units or periods as implicit standard units.

**Recommended default: B.**

Keep nominal, maximum stated, available, committed and historical throughput distinct. Each quantitative claim must preserve:
- value and original unit;
- period/time basis and measurement method if known;
- product/service/cargo category;
- site/route/geography;
- source and evidence;
- effective/observed/as-of time;
- whether it is self-declared, corroborated or otherwise assessed.

Missing unit, period, site or basis means unquantified/UNKNOWN—not zero, unlimited or comparable. Do not sum across incompatible units, periods, sites, cargo categories, overlapping capacity, or subcontractors. Capacity is not stock, availability or Offer quantity.

**Authority:** EMP-001; D03 for source basis; D06 if a capacity measure feeds commercial/financial calculation; D02 only after accepted contract.

### OD-03.9 — Partner, agent and subcontractor relationships

**Options**

- A. Infer control/authority from a relationship label.
- B. Store sourced relationship claims with distinct parties, role, scope, period, evidence and assessment; reserve legal effect to D05.
- C. Omit relationship evidence and attribute all resources to the named counterparty.

**Recommended default: B.**

A carrier/forwarder, principal/subcontractor, warehouse operator/custodian, agent/representative, inspection provider/laboratory or insurer/broker link must identify which party makes the claim and which party performs/owns/custodies the resource or service. A link does not establish agency, authority to bind, beneficial ownership, exclusivity, control, title or right to subcontract. Where attribution is unclear, retain UNKNOWN and do not attribute the resource to the counterparty.

**Authority:** EMP-001 for commercial relationship meaning; D03 for evidence; D05 for legal rights/agency/representation; D06 for financial implications where applicable.

### OD-03.10 — Capability assessment and profile status

**Options**

- A. Promote `CounterpartyProfile.status=VERIFIED` when any capability is verified.
- B. Keep profile identity status and claim/dimension assessment independent.
- C. Use one overall capability score.

**Recommended default: B.**

A review outcome must identify the exact assertion, dimension, scope, evidence, reviewer and applicable period. A verified identity does not verify any capability; a verified capability does not verify unrelated services or dimensions. No overall company capability score or ranking is recommended without a separately approved methodology and use policy.

**Authority:** EMP-001 and D03; D05 for specialist conclusions.

### OD-03.11 — Classification, purpose, retention and transfer

**Options**

- A. Treat public website data and derived capability records as unrestricted.
- B. Keep fields UNASSESSED until D05 and the relevant Data Owner approve classification, purpose, audience, retention and transfer.
- C. Reuse another department's knowledge labels as universal TIA policy.

**Recommended default: B.**

Public availability does not by itself authorize storage, profiling, onward disclosure, provider transfer or cross-Business reuse. The current TIA Data Classification Working Matrix does not establish a universal TIA class or retention period. D05 must approve handling policy; EMP-001 must approve purpose/audience; D03 and source owners define provenance/terms; D02 maps approved policy to W1 controls.

**Authority:** D05, EMP-001, D03 and D02 within their mandates.

## 4. Recommended semantic contract

If the accountable authorities accept the recommendations, keep these concepts separate:

1. **Counterparty identity:** who the external party is in the existing TIA registry.
2. **Role:** how that party participates in a transaction or workflow.
3. **Capability assertion:** what that party claims it can provide or perform, under stated conditions.
4. **Capability dimension:** the independently sourced site, route, equipment, capacity, schedule, restriction or other attribute.
5. **Evidence and assessment:** why a specific claim/dimension is supported, contradicted or unresolved.
6. **Availability:** time-specific operational ability to accept work; not implied by nominal capacity.
7. **Stock:** separately governed observation of goods, owner, custodian, location and quantity.
8. **Offer:** a commercial quote with its own quantity, price, terms and validity.
9. **Relationship/authority:** a sourced link between parties; legal authority remains D05-reviewed.

No single profile status, web page, relationship edge, capacity value or offer quantity should collapse these meanings.

## 5. Acceptance evidence required after decisions

Before runtime implementation is considered, the accepted contract should require:

- exact-scope attachment to an existing CounterpartyProfile; no duplicate party master;
- role alone never creates a capability;
- category-specific dimension validation and preservation of unresolved source wording;
- stable assertion identity/version and immutable history/supersession;
- claim/dimension-specific evidence and review; no profile-wide capability promotion;
- source publication, observation, collection, effective and review times remain distinct;
- conflicting claims retained; stale/unknown claims excluded from current decision use according to approved policy;
- geography never generalized beyond source evidence;
- missing/incomparable capacity remains unquantified; incompatible measures cannot be aggregated;
- subcontractor resources are attributed to the evidenced party, not silently to the profile owner;
- Offer quantity, stock, capacity, availability and legal eligibility remain distinct;
- exact-scope authorization, denial behavior, audit acknowledgement/read-back, transaction/idempotency and recovery acceptance under W1;
- classification, permitted purpose, retention/legal hold and transfer decisions enforced before access;
- migration dry-run, unresolved-row report, rollback and backup/restore evidence before any backfill;
- CAP-001–CAP-024 covered by integrated tests, including service/repository, security/audit, operational/recovery and E2E layers.

CAP-001–CAP-024 remain acceptance inputs, not passed tests. Existing identity/evidence/verification tests are foundations, not capability acceptance.

## 6. Decision and dependency register

| Item | Recommended disposition | Required authority | Current status |
|---|---|---|---|
| Capability SoR | B — assertions attached to existing profile | EMP-001; D03; D02 after W1 | OPEN |
| Category/activity vocabulary | B — separate controlled vocabulary | EMP-001; D03; D05 as applicable | OPEN |
| Category dimensions | B — category-specific profiles | EMP-001; D03; relevant specialists | OPEN |
| Assertion version/lifecycle | B — immutable assertion history | EMP-001; D03; D02 after W1 | OPEN |
| Source hierarchy | B — claim-specific suitability | EMP-001; D03; D05 as applicable | OPEN |
| Freshness/recheck | B — source/dimension/decision-specific | EMP-001; D03; D05 as applicable | OPEN |
| Geography precision | B — preserve source granularity | EMP-001; D03 | OPEN |
| Capacity/aggregation | B — preserve independent measures | EMP-001; D03; D06 where relevant | OPEN |
| Relationship semantics | B — sourced, non-authorizing link | EMP-001; D03; D05 | OPEN |
| Profile vs capability assessment | B — independent states | EMP-001; D03 | OPEN |
| Classification/retention/transfer | B — await D05 and Data Owner | D05; EMP-001; D03; D02 | OPEN |
| W1 exact-scope/audit/persistence | Existing #521 gate | D02 / Foundation / Owner-reserved authorities | OPEN / BLOCKING |
| W7 and production sequence | Existing project gate | Owner / programme authorities | NOT ACCEPTED |

## 7. Explicit non-authorizations

This decision-options note does not:

- approve any recommended option or controlled capability vocabulary;
- appoint a permanent TIA Data Owner, D03 steward or taxonomy authority;
- create a capability model, table, repository, API, Agent tool, migration, matcher, ranking or score;
- define numeric TTLs, confidence thresholds, capacity aggregation or legal verification rules;
- infer ownership, custody, control, agency, exclusivity, authority, licensing, certification or market eligibility;
- merge capability with stock, Offer, inventory, Product/Service identity or D07 opportunity identity;
- change permissions, classification, retention, legal hold, provider use, external transfer or contact policy;
- authorize outreach, RFQ, supplier contact, procurement, paid usage, external commitment or production operation;
- close W0/W1/W7, accept W2–W7 or authorize TIA production.

**Disposition:** WP-2 now has a decision-ready option set. The next valid step is an attributable decision by EMP-001 and the named specialists, followed by an accepted semantic contract and only then a gated implementation plan. W1/#521 remains OPEN / BLOCKING W2.
