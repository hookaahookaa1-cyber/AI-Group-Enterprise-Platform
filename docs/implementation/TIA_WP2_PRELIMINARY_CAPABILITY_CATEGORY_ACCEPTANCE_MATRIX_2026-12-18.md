# TIA WP-2 — Preliminary Capability Category and Acceptance Matrix

**Date:** 2026-12-18  
**Work item:** Issue #1053 / WP-2  
**Status:** DESIGN WORKING DRAFT — OWNER-APPROVED PRELIMINARY DOMAIN REFERENCE; NOT A FINAL TAXONOMY OR RUNTIME CONTRACT  
**Decision basis:** Owner Choice 1 record, 2026-12-18  
**Source basis:** WP-2 capability proposal (2026-12-09), source-to-code audit (2026-12-16), decision options (2026-12-18), WP-1 Product/Service source-to-contract reconciliation (2026-12-16), TIA Data Domain Ownership Register (DEC-TIA-DATA-002), TIA Data Classification Working Matrix.

## 1. Purpose and limits

This matrix translates the preliminary domain direction into a reviewable category-by-category requirements and acceptance aid. The category families and dimensions below are candidates already identified in the WP-2 decision-options note and proposal. They are **not** an exhaustive approved taxonomy, field list, validation schema, or permission to implement.

The matrix deliberately separates:
- source-originated claim from TIA assessment;
- counterparty role from capability activity;
- product/service identity from a counterparty's operational capability;
- nominal/stated capacity from availability, stock and Offer quantity;
- relationship evidence from ownership, control, agency or authority;
- conceptual acceptance requirements from tests already executed.

No WP-2 runtime capability model was found in the bounded source audit. Existing `CounterpartyProfile`, `EvidenceItem`, `ClaimAssessment` and `VerificationCheck` are the current source primitives. Reuse them where claim/subject semantics fit; do not create a second counterparty master or evidence store.

## 2. Candidate category review matrix

| Candidate family (not exhaustive) | Candidate dimensions to preserve when the source states them | Source/evidence questions before decision use | Key unresolved authority decisions | Acceptance coverage |
|---|---|---|---|---|
| Goods supply / manufacture | Product or service reference where resolved; exact source wording; grade/form/specification; named site; stated process/resource claim; output value, original unit and period/basis; limitations and conditions. | Is the source attributable to this counterparty? Does it say manufacture, supply, export, or merely trade? Is the site identified? Is output self-declared, independently corroborated, historical, nominal or currently available? | EMP-001 approves commercial meaning and minimum dimensions; D03 appraises technical source and corroboration; D05 reviews legal/regulatory/certification implications; D06 reviews financial interpretation where used. ProductServiceIdentity/taxonomy references remain optional and unresolved text must be preserved. | CAP-001–003, 004–006, 008–010, 019, 023–024 |
| Export / import / distribution | Activity as stated; goods/product reference if resolved; origin/destination geography at source precision; named ports/sites/routes where explicitly stated; handling or market limitations; period and evidence. | Does the source prove the party performs the activity or only advertises it? Does a stated country mean a named port/site or broad coverage? Is a license/market-access assertion being mistaken for a commercial activity claim? | EMP-001 defines commercial activity distinctions; D03 source/geo provenance; D05 legal/jurisdiction/market eligibility; no legal eligibility inferred from company website or role. | CAP-001–003, 006, 008–010, 015–016, 019, 024 |
| Transport modes / freight services | Mode; route/port/site coverage; service leg; cargo/material restrictions; equipment/resource attribution; schedule/lead time; capacity value/unit/time basis/location; source and as-of time. | Is the carrier/forwarder the performing party or an intermediary? Is route evidence explicit? Is capacity nominal, committed, available or historical? Are resources owned, operated, leased or subcontracted? | EMP-001 commercial semantics; D03 evidence and route/source appraisal; D05 relationship/legal authority; D06 financial use where cost/capacity affects decisions; D02 only after W1 for enforcement. | CAP-002, 004–007, 009–010, 015–016, 019, 021–023 |
| Port / terminal operations | Named port/terminal/site; exact activity/service leg; cargo restrictions; facility/equipment claim and attribution; stated capacity with unit, period and method; effective/observed time. | Is the named facility actually operated by the counterparty or merely accessed? Is the claim site-specific? Does a port name imply terminal coverage? Is throughput historical or a current capacity claim? | EMP-001 scope and commercial interpretation; D03 source precision; D05 legal/regulatory applicability; no geographic generalization or control inference. | CAP-004–007, 009–010, 016, 019, 023–024 |
| Warehousing / handling | Named facility/site; service type; handling constraints; cargo compatibility; capacity basis/unit/period; operator versus owner/custodian attribution; source/effective/observed time. | Who operates the facility? Who owns or custodies the goods? Is capacity stated for storage, throughput or handling? Is a subcontractor's facility being attributed to the profile owner? | EMP-001 commercial semantics; D03 evidence and source appraisal; D05 legal rights/agency where asserted; D01 workflow role where observation/handoff is involved; stock remains a separate domain. | CAP-004–007, 009–010, 013–015, 019, 023 |
| Inspection / testing / certification services | Service scope; named method/standard exactly as stated; facility/location; service provider identity; accreditation/certificate claim and source; applicable period; evidence and review state. | Does the source show the provider offers the service, or that a specific accreditation/certificate is valid? Does the claim identify issuing body, scope and period? Is a badge/logo being treated as proof? | EMP-001 commercial service meaning; D03 source appraisal; D05 legal/regulatory/certification interpretation; no legal or accreditation conclusion from a website logo. | CAP-003, 008–010, 019, 024 |
| Insurance / brokerage / other specialist services | Activity/service description; named party and role; geography/service area; operating conditions and constraints; source wording; partner relationships; terms/prices only as source claims with basis/validity. | Is the counterparty the insurer, broker, agent or referral intermediary? What exact service does the source claim? Does any relationship imply authority or binding power? Is a published price a quote or merely marketing information? | EMP-001 commercial semantics; D03 provenance; D05 legal agency/authority and regulated activity; D06 financial interpretation; no inferred authority or binding offer. | CAP-003, 008–010, 011, 015, 019, 024 |

## 3. Common assertion envelope — conceptual requirements only

Every future capability assertion, regardless of category, must preserve the following conceptual information where applicable and supported:

| Concept | Required handling | Not permitted |
|---|---|---|
| Counterparty link | Existing `CounterpartyProfile` identity and exact Group/Company/Business scope | New parallel party master; cross-Business identity inference |
| Category/activity | Separately governed capability vocabulary; preserve exact source wording and unresolved classification | Reuse `CounterpartyRole` as proof of capability; force ambiguous text into a category |
| Subject reference | Optional ProductServiceIdentity/service/specification reference only when resolved | Replace original source/request/offer wording; imply conformity |
| Dimensions | Independent site, route, equipment, schedule, restriction, capacity or other sourced claim | Flatten incompatible sources, places, periods or partner claims |
| Provenance | Existing evidence IDs, source identity/URL/name, exact observation/wording and collection/observation/publication times where available | Treat crawl or self-declaration as independent verification |
| Temporal meaning | Preserve effective, observed, collected, published, assessed/review and explicit expiry times distinctly | Invent universal TTL or treat newest crawl as indefinitely current |
| Assessment | Claim/dimension/scope/time-specific assessment with evidence, rationale, reviewer and applicable authority | Promote whole profile to VERIFIED based on one capability |
| Versioning | Stable assertion identity, material version and explicit supersession; retain history | Destructive overwrite or silent replacement |
| Quantities | Preserve original value, unit, time basis, location, category and measurement basis | Infer missing unit/period; aggregate incomparable or overlapping claims |
| Relationships | Identify claimant, linked party, relationship wording, scope, period and evidence | Infer ownership, custody, control, agency, exclusivity or authority to bind |
| Handling policy | Keep classification, purpose, audience, retention/legal hold and transfer UNASSESSED until approved | Infer unrestricted use from public availability |

## 4. Acceptance traceability

The following is a planning map, not test execution evidence. The CAP identifiers remain acceptance inputs from the WP-2 proposal.

| Acceptance concern | CAP IDs | Minimum evidence expected before package acceptance |
|---|---|---|
| Exact-scope identity attachment; role is not capability; website claim remains sourced/unverified | CAP-001–003, 016 | Model/service/repository tests; exact-scope allow/deny tests; provenance lineage |
| Conflicting claims, capacity units/time basis, location precision and resource attribution | CAP-004–007, 023 | Conflict retention tests; unit/time/location validation; no unsupported aggregation; party attribution tests |
| Identity status independent of capability; scoped review; stale history | CAP-008–010, 017, 019 | Claim/dimension review tests; immutable version/supersession history; policy-driven current-use tests (only after policy approved) |
| Offer, stock, service price, availability and capacity remain separate | CAP-011–014 | Cross-domain invariants and integration tests; no inference from Offer or stock |
| Relationship claims do not create agency; legal/certificate claims require D05 | CAP-015, 024 | Evidence lineage and specialist-review boundary tests; no automated legal conclusion |
| D07 boundary; repository not permission boundary; audit failure and idempotency | CAP-018–022 | D07 contract tests; trusted service authorization; fail-closed audit behavior; idempotent retry |
| Integrated operational and recovery acceptance | CAP-001–024 | Service/repository, authorization, audit, persistence, migration/rollback, backup/restore, recovery and end-to-end evidence |

## 5. Decision register for next design increment

| Decision item | Current status after owner Choice 1 | Required next input |
|---|---|---|
| High-level semantic direction across OD-03.1–OD-03.11 | OWNER-APPROVED — PRELIMINARY DOMAIN REFERENCE ONLY | Retain as the design baseline; do not restate as final specialist approval |
| Initial controlled category list and taxonomy authority | OPEN | EMP-001 decision; D03 source appraisal; D05 review for regulated categories |
| Minimum dimensions and required/optional semantics per category | OPEN | EMP-001 plus relevant commercial/technical specialists; D03 evidence requirements |
| Source suitability and corroboration by claim type | OPEN | D03/source owners; D05 for legal/regulated claims |
| Freshness/recheck triggers and stale-for-use rules | OPEN | EMP-001 commercial use policy; D03 source recheck; D05 legal periods where applicable |
| Geography hierarchy, port/site identifiers and generalization rules | OPEN | EMP-001 and D03; D05 where jurisdictional meaning is implicated |
| Capacity units, periods, measurement basis and aggregation rules | OPEN | EMP-001; D03 source basis; D06 for financial/commercial calculations |
| Relationship vocabulary and evidence required for partner/agent/subcontractor claims | OPEN | EMP-001; D03; D05 for legal effect |
| Classification, purpose, audience, retention/legal hold and transfer | UNASSESSED / OPEN | D05 policy decision and EMP-001 domain-purpose decision |
| Exact technical contract, authorization, audit, persistence and custody | OPEN / BLOCKED | D02 / Foundation under W1/#521 |
| Runtime implementation and package acceptance | NOT AUTHORIZED / NOT ACCEPTED | All applicable approvals, W1/W7 gates and CAP-001–CAP-024 evidence |

## 6. Explicit non-authorization and next step

This matrix does not approve a final taxonomy, runtime schema, API, repository, permission, migration, provider, external data transfer, outreach, RFQ, procurement, legal conclusion or production release. It does not mark any CAP scenario as passed.

**Next permitted work:** use this matrix to prepare a decision packet for EMP-001 and the relevant D03/D05/D06/D02 specialists. Record each specialist decision with its source/evidence and authority; retain unresolved items as OPEN/UNKNOWN. Runtime implementation remains blocked by W1/#521 and all applicable project gates.


---

## 7. Delegated initial category decision — 2026-12-19

`DEC-TIA-WP2-CAPABILITY-001` selects the following six initial capability families for the TIA pilot design: Goods supply/manufacture; Export/import/distribution; Transport/freight services; Port/terminal operations; Warehousing/handling; Inspection/testing services.

Insurance, brokerage, agency/intermediary and other specialist services are deferred from the initial slice. Legal representation, rights-bearing relationships, regulated status, licence, market-access and certification-validity conclusions are not capability categories to be inferred by TIA; preserve source claims and route applicable legal meaning to D05.

The category-specific minimum dimensions in DEC-TIA-WP2-CAPABILITY-001 are the approved conceptual design baseline. They are recorded only where supported by source/evidence; missing or ambiguous values remain UNKNOWN/unresolved. This is not a final taxonomy, runtime vocabulary, schema, field catalogue or permission to implement.

The matrix's §5 status is updated:
- Initial pilot category families and conceptual minimum dimensions: **APPROVED UNDER DELEGATION — PRELIMINARY DESIGN BASELINE**.
- Final taxonomy governance, regulated/legal interpretation and any source-right/retention/classification policy: **OPEN / D05 or other applicable policy gate**.
- Source appraisal and numeric freshness thresholds: **no universal threshold selected; source-specific methodology remains to be completed**.
- D02 technical contract and runtime implementation: **BLOCKED by W1/#521**.
- CAP-001–CAP-024: **NOT PASSED**.


## 8. D03 source-appraisal design decision — 2026-12-19

`DEC-TIA-WP2-EVIDENCE-001` records the initial D03-perspective evidence-method baseline under interim role substitution:
- Evidence fitness is proposition-specific; no universal source ranking.
- Search/directories are discovery leads; company websites and declarations prove only what was stated; official registries prove only their registered facts; issuer evidence is limited to its issued scope/period; inspections prove observations at the observed place/time; transaction records prove historical events, not current capacity.
- Source identity, exact wording, subject/scope, publication/as-of, observation, collection, assessment and expiry/revalidation times remain distinct.
- Conflicting, stale, inaccessible, ambiguous or incomparable evidence remains unresolved/CONFLICTING/UNKNOWN as supported.
- No numeric TTL, confidence threshold or automatic freshness promotion is selected.

This is an internal design decision, not an independent D03 review, source certification, legal determination or permission for external processing. D05 policy and W1 gates remain unchanged.


## 9. Pure domain implementation follow-through — 2026-12-19

Under `DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001`, the six selected families now have a pure immutable assertion representation in `src/tia/capabilities/models.py`. The model keeps source wording, evidence references, exact Group/Business scope, source-precision geography, original dimension values and optional unit/period/basis/location/resource attribution. New assertions default to UNASSESSED; there is no VERIFIED state and no inference from CounterpartyRole.

This implements only the domain-object layer. It does not implement category-specific persistence, reference integrity against a stored CounterpartyProfile/EvidenceItem, freshness evaluation, matching, aggregation, service authorization, audit or API behavior. The focused tests passed in TIA Operational Acceptance run 50401037348 at head `f82d6771e40bc4095afcbd97d0cc8be6cf132467`. CAP-001–CAP-024 remain NOT PASSED as integrated acceptance.


## 10. In-memory reference validation — 2026-12-19

WP-2 now validates a supplied capability assertion against an already supplied CounterpartyProfile and EvidenceItem set: exact party ID/scope, evidence scope, counterparty subject and claim key must match. WP-3 validates supplied counterparty/capability/evidence references against the signal's exact scope. These checks do not read repositories or enforce authorization.

The expanded test set passed in TIA Operational Acceptance run 50401410265: 99 passed, 1 warning. Persistence, durable integrity, concurrency, audit, service authorization and integrated CAP acceptance remain open.
