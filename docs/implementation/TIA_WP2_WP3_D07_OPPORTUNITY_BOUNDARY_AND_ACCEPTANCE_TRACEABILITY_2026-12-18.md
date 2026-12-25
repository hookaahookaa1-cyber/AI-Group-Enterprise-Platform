# TIA WP-2 / WP-3 / D07 Opportunity Boundary and Acceptance Traceability

> **Current-state correction (2026-12-25):** This bounded 18 December source snapshot predates merged WP-2/WP-3 pure-domain implementation in PR #1696 and the conceptual many-to-many D07 association decision `DEC-TIA-D07-LINKAGE-001`. Capability assertions, TIAIntakeSignal and lifecycle now exist as non-persistent domain types; D07 link cardinality/meaning is conceptually decided. Persistence, APIs, authorization, D07 association runtime and integrated acceptance remain open. Retain this document for source/test history; use the current audit and lifecycle matrix for present status.


**Date:** 2026-12-18  
**Work items:** WP-2 Counterparty Capability Network; WP-3 Capability-Led Intake & Opportunity Discovery; D07 Strategy & Business Development  
**Status:** HISTORICAL SOURCE RECONCILIATION (2026-12-18) — SUPERSEDED IN PART BY 19 DECEMBER DOMAIN/LINKAGE DECISIONS; NOT A RUNTIME CONTRACT  
**Reviewed baseline:** `36c72f04ecc13e15b2d22696cc8cd2566838da3b`  
**Related:** `TIA_WP2_CAP_001_024_SOURCE_TO_TEST_TRACEABILITY_2026-12-18.md`; `TIA_WP1_WP2_PRODUCT_SERVICE_CAPABILITY_INTEGRATION_BOUNDARY_2026-12-18.md`; `TIA_D07_OPPORTUNITY_LINKAGE_CONTRACT_PROPOSAL_2026-12-09.md`; `TIA_COMMERCIAL_DOMAIN_IMPLEMENTATION_PACKAGE_MAP_2026-12-09.md`; `TIA_WP4_OPPORTUNITY_COMMERCIAL_STRUCTURE_SOURCE_RECONCILIATION_2026-12-16.md`.

## 1. Purpose and disposition

This note reconciles the boundary from a WP-2 counterparty capability claim, through the proposed WP-3 capability-led intake/discovery, to the existing D07 Group opportunity lifecycle.

**Disposition:** WP-2 capability is a sourced claim about a specific counterparty; WP-3 is the proposed TIA-side intake/research workflow for a commercial signal; D07 owns the canonical Group opportunity identity and evidence-backed lifecycle. These are related records with different meanings and owners. They must not be collapsed into one record or promoted automatically.

A capability statement may justify creating or updating an intake/research item only under a separately approved WP-3 contract. It does not, by itself, establish buyer demand, customer problem, qualified opportunity, forecast, offer, stock, availability, authority or a commercial commitment.

This is documentation-only. It does not approve runtime classes, fields, schema, repository, migration, API, permission, event, matcher, ranking, provider, external transfer, outreach, RFQ, procurement, production behavior or a new system of record. W1/#521 remains OPEN / BLOCKING WP-2.

## 2. Bounded repository findings

### 2.1 WP-2 counterparty capability foundation

The inspected TIA source contains:
- `CounterpartyProfile` as the current scoped counterparty identity/role record.
- `EvidenceItem`, `ClaimAssessment` and `VerificationCheck` as existing evidence and review primitives.
- No typed/versioned `CounterpartyCapability` runtime assertion model in the inspected TIA source.

Existing counterparty roles are participation labels, not proof of a particular service, product, route, facility, fleet, capacity, current availability, stock, ownership, custody, licensing or legal authority. Evidence that a company website makes a statement proves what was observed from that source; it does not prove live operations or performance.

Existing test foundation includes `tests/test_tia_counterparties.py` (source/role requirements, exact Business scope, duplicate handling, no status promotion from discovery), and `tests/test_tia_evidence.py` (provenance, assessment rationale, cross-Business isolation and no automatic classification change). These tests do not implement or accept capability assertions.

### 2.2 WP-3 intake/discovery foundation

The inspected TIA discovery implementation is demand/request-led:
- `DiscoveryIngestionService.run` requires a `TradeRequest` whose status is `IN_DISCOVERY`.
- `DiscoveryCandidate` is created from a `CandidateSeed` and retains the request ID, exact scope, source URL/name, observation time, counterparty name/country and proposed roles.
- The provider path additionally requires a Foundation-authorized task, exact request/scope match, public classification and approved external-transfer constraints.
- The discovery service ingests provider results; it does not independently search the web.
- Candidate deduplication is deliberately conservative: country case/spacing normalization does not infer country aliases.

No capability-only intake aggregate was identified in the inspected TIA runtime. Current discovery cannot honestly represent a capability signal that has no TradeRequest without fabricating or attaching an unrelated buyer request.

The existing test foundation is `tests/test_tia_discovery.py`: request-state prerequisite, sourced candidates, duplicate suppression, exact Business listing, malformed source rejection, timestamp validation and no guessed country aliases. It does not test capability-led intake or promotion to D07.

### 2.3 D07 opportunity and venture-intake foundation

The inspected Group Strategy source contains:
- `OpportunityRecord` and `OpportunityStage` in `src/group_operating_systems/strategy/models.py`.
- `StrategyApplicationService.create_opportunity` requires authenticated preparation, exact-scope authorization, non-empty source/evidence references and successful discovery-evidence verification.
- `advance_opportunity` requires evidence for each stage transition, enforces a defined transition graph, and requires reviewed market sizing/business case and Owner approval for the relevant later stages. Cross-border progression also requires a determined jurisdiction context.
- `OpportunityRecord` requires non-empty market, geography, customer problem, target buyer segment and proposed solution. A capability-only signal with those fields unknown cannot be forced into this record without inventing facts.
- `OpportunityRevenueEvidence` separates pipeline, contracted, invoiced and collected stages; it is not a forecast-to-cash shortcut.

D07 also has `VentureIntakeBrief`, a separate versioned founder-idea intake record. Its problem, target-customer, solution, geography and revenue fields are explicitly hypotheses; `READY_FOR_DISCOVERY` requires all five hypotheses. It is not a TIA counterparty capability record, does not prove demand, and the inspected D07 documentation states that conversion/linkage to `OpportunityRecord` and cross-department evaluation orchestration are not yet implemented.

Relevant existing tests:
- `tests/test_strategy_business_development_workflows.py`: verified discovery evidence, stage evidence, scope/authorization, reviewed market sizing, distinct Finance/Legal/Operations reviewers, Owner approval and revenue-stage separation.
- `tests/test_strategy_venture_evaluation.py`: required/conditional department selection, independent review, rejection of non-ready briefs and explicit non-authorization of dispatch/commitments.

These are existing reference-level foundations, not WP-2/WP-3 integration acceptance.

### 2.4 TIA–D07 linkage remains unresolved

The existing TIA–D07 linkage proposal and commercial package map state:
- D07 is the canonical Group opportunity identity/lifecycle.
- TIA owns its commercial request/deal workflow records and should link them to D07 where the Group opportunity process applies.
- The TIA-to-D07 link cardinality, mediation record, link vocabulary, capability-led promotion criteria, lifecycle synchronization and projection contract remain unresolved.
- No typed TIA-to-D07 opportunity/counterparty/evidence adapter was established in the inspected code.

No second Group opportunity master may be created. No cardinality or automatic promotion rule is selected by this note.

## 3. Record ownership and semantic boundary

| Record / concept | Owner or boundary | Meaning | Must not be interpreted as |
|---|---|---|---|
| CounterpartyProfile | Existing TIA counterparty domain | Scoped identity and recorded participation roles | A specific capability, buyer demand, stock or legal eligibility |
| Capability assertion (WP-2 proposal) | TIA commercial domain; proposed, not implemented | Sourced, conditional, scoped and time-bounded statement about what a named counterparty says it can provide or perform | Verified live capacity, current availability, stock, offer, quote, ownership or authority |
| Capability-led signal / intake (WP-3 proposal) | TIA commercial domain; exact SoR and contract pending | A researchable signal derived from a capability/resource/service/geography/market-gap claim | A buyer request, customer need, qualified opportunity or forecast |
| TradeRequest | Existing TIA request domain | A particular scoped buyer-originated requirement and its immutable request snapshot | Group opportunity identity or supplier capability |
| DiscoveryCandidate | Existing TIA demand-led discovery flow | A source-linked candidate found for a specific TradeRequest | Qualified counterparty, capability proof or standalone opportunity |
| Offer | Existing TIA offer domain | A counterparty's sourced quotation snapshot for a request | Capability assertion, stock ledger, guaranteed fulfilment or contract |
| OpportunityRecord | D07 canonical Group opportunity | Evidence-backed Group opportunity identity and governed stage lifecycle | A TIA request/offer, raw capability signal or unverified lead |
| VentureIntakeBrief | Existing D07 pre-evidence founder idea intake | Scoped idea with hypotheses, unknowns and clarification history | TIA capability network or approved/evidence-backed opportunity |
| BusinessCase / revenue evidence | Existing D07 strategy domain | Reviewed forecast/business-case and evidence of pipeline/contracted/invoiced/collected revenue stages | TIA remuneration entitlement, invoice, cash receipt or legal right |

## 4. Promotion and evidence rules

1. **Capability is not demand.** A supplier capability claim cannot fill buyer, problem, quantity, timing, price or demand fields.
2. **Signal is not qualification.** A WP-3 intake item, if later approved, must preserve its origin as capability-led, demand-led or hybrid. Origin mode is descriptive metadata, not a qualification decision.
3. **Evidence stays claim-specific.** Capability evidence supports the counterparty's stated capability; buyer evidence supports buyer need; offer evidence supports the quotation; D07 stage evidence supports the relevant opportunity transition. Evidence is not interchangeable merely because it is linked to the same commercial subject.
4. **No fabricated D07 record.** If D07's required buyer/problem fields are unknown, retain the capability signal in the approved TIA intake/research state. Do not create a D07 `OpportunityRecord` with placeholders or hypotheses represented as facts.
5. **No automatic conversion from D07 VentureIntakeBrief.** That record has its own founder-idea semantics and hypotheses. Reuse or linkage requires an explicit contract and must not relabel capability assertions as founder hypotheses.
6. **Demand evidence is a new fact.** If a real buyer-originated request or other acceptable buyer-need evidence later appears, retain its own source, observation time, scope and assessment; do not rewrite the original capability-led origin.
7. **Promotion is explicit.** Any future TIA-to-D07 promotion must be a separately authorized, attributable and idempotent operation with actor, time, exact scope, reason, evidence and concurrency handling.
8. **Lifecycle independence.** TIA capability/intake/request/offer states do not advance D07 stage. D07 stage or Owner approval does not mutate TIA source records.
9. **No authority inference.** Neither capability nor opportunity qualification authorizes external contact, RFQ, negotiation, offer acceptance, procurement, contract execution, payment or representation.
10. **Unknown remains unknown.** Missing, stale, conflicting, unquantified or unsupported values must remain unknown and block any decision that requires them.

## 5. Integration acceptance matrix

No tests were executed for this documentation increment. The rows below are proposed future acceptance obligations; adjacent existing tests are cited only as foundation coverage.

| Case | Required behavior | Existing foundation | Status |
|---|---|---|---|
| WP23-01 — capability without buyer | A sourced capability claim can be retained without creating a TradeRequest or D07 OpportunityRecord; buyer/problem/quantity/forecast remain unknown. | Counterparty/evidence tests cover scoped source claims; no capability model or capability-only intake test. | NEW ACCEPTANCE REQUIRED |
| WP23-02 — role is not capability | A role such as logistics provider does not create a service/route/facility/capacity assertion or availability. | `test_status_is_not_promoted_by_discovery` is adjacent only. | NEW ACCEPTANCE REQUIRED |
| WP23-03 — capability evidence isolation | A source supporting a counterparty capability cannot automatically satisfy buyer-need or D07 stage evidence. | Evidence assessment and D07 stage-evidence foundations exist separately. | NEW ACCEPTANCE REQUIRED |
| WP23-04 — demand-led request path | Existing TradeRequest → DiscoveryCandidate flow remains request-bound and exact-Business scoped. | `tests/test_tia_discovery.py`; `tests/test_tia_trade_requests.py`. | FOUNDATION PRESENT; integrated WP-2 link untested |
| WP23-05 — capability-led intake | Approved WP-3 intake retains capability source, counterparty, scope, observation time, conditions, unknowns and review state without fabricated demand. | No corresponding TIA runtime model/test found. | NOT IMPLEMENTED |
| WP23-06 — no premature D07 promotion | Capability-only intake cannot create an OpportunityRecord while required buyer/problem/market/solution facts are absent. | D07 creation requires verified discovery evidence; OpportunityRecord has required buyer/problem fields. | PARTIAL FOUNDATION; cross-domain test required |
| WP23-07 — buyer evidence later appears | New buyer-need evidence is added with its own provenance; the original capability-led origin and history remain unchanged. | D07 evidence-backed creation and immutable request/offer snapshots are adjacent foundations. | NEW ACCEPTANCE REQUIRED |
| WP23-08 — D07 stage gate | A promoted opportunity advances only through D07's evidence, jurisdiction, review and Owner-approval controls. | `tests/test_strategy_business_development_workflows.py`. | FOUNDATION PRESENT; TIA integration untested |
| WP23-09 — D07 VentureIntake separation | VentureIntakeBrief hypotheses are not copied as verified facts or treated as a capability assertion; no automatic conversion is assumed. | `tests/test_strategy_venture_evaluation.py`. | NEW ACCEPTANCE REQUIRED |
| WP23-10 — cardinality and idempotency | Duplicate/retried promotion does not create duplicate D07 opportunities or links; cardinality follows an explicit future decision. | No typed TIA–D07 link adapter/test found. | NOT IMPLEMENTED |
| WP23-11 — lifecycle independence | TIA capability/intake/request/offer changes do not mutate D07 stage/approval; D07 changes do not rewrite TIA snapshots. | Separate TIA/D07 repositories and lifecycle tests exist. | NEW ACCEPTANCE REQUIRED |
| WP23-12 — exact-scope access | Cross-Company/Business reads, evidence traversal and promotion are denied unless separately authorized for exact source and target scopes. | TIA and D07 scope tests cover each domain separately. | PARTIAL FOUNDATION; integrated authorization test required |
| WP23-13 — offer is not capability | A supplier Offer quantity/lead time/price remains a quote snapshot and does not backfill durable capability or stock. | `tests/test_tia_offer_intake.py` and offer conformance tests. | NEW ACCEPTANCE REQUIRED |
| WP23-14 — forecast is not actual | Opportunity forecast and pipeline revenue remain distinct from contracted, invoiced and collected evidence. | D07 revenue-stage test. | FOUNDATION PRESENT; no TIA remuneration inference test |
| WP23-15 — no external action | Intake, capability review, qualification or D07 promotion does not dispatch outreach/RFQ or create binding commitments. | Venture-evaluation planning test explicitly preserves non-authorization; TIA action gates are separate. | FOUNDATION PRESENT; integrated action-denial test required |

## 6. Decisions required before runtime design

| Decision | Accountable authority / contributors | Status |
|---|---|---|
| Capability assertion dimensions, status, freshness and review semantics | EMP-001; D03 provenance/source appraisal; D05 legal applicability; D02 technical contract | OPEN / specialist packet |
| WP-3 intake record ownership, classification, retention and exact system-of-record boundary | EMP-001; D01 workflow; D03 evidence; D04 records/knowledge; D05/D02 as applicable | OPEN |
| Capability-led origin and minimum evidence for research/promotion | EMP-001 and D07 owner/steward; D03; D01 | OPEN |
| TIA-to-D07 link cardinality, mediation, link vocabulary and duplicate/split/merge behavior | EMP-001; D07 owner/steward; Owner where reserved | OPEN |
| D07 representation of capability-led opportunity without fabricated buyer need | D07 owner/steward; Group Owner authority where reserved | OPEN |
| Exact-scope access, durable audit, idempotency, transaction/recovery and any event/projection contract | D02/Foundation under W1; relevant data owners | BLOCKED by W1/#521 |
| Classification, source rights, retention and external-transfer policy | EMP-001; D03; D04; D05; D02 | OPEN |
| Legal rights, representation, contractual status and remuneration | D05 (legal) and D06 (financial), with TIA Data Owner | OPEN |

## 7. Sequencing and non-claims

1. Complete WP-2 domain/specialist decisions and W1/Foundation authorization, persistence and audit prerequisites.
2. Decide WP-3 intake ownership, semantics, classification, retention and evidence requirements before proposing runtime storage or APIs.
3. Resolve D07 capability-led representation and TIA–D07 cardinality/promotion semantics before any adapter or synchronization.
4. Only then prepare an integrated runtime design and acceptance plan spanning WP-1, WP-2, WP-3, TIA requests/offers and D07.
5. Keep W7 and production gates unchanged; no runtime activation is implied.

Explicitly:
- No TIA capability-only intake model or typed TIA–D07 adapter is claimed to exist.
- No WP23-01–WP23-15 integration case is marked passed.
- No tests were run for this document.
- No D07 opportunity, buyer, demand, quantity, forecast, capacity, stock, offer, legal right or commercial commitment is created or inferred by this note.
- No source classification, retention, legal or financial decision is made here.
- WP-2/WP-3 package acceptance remains OPEN / NOT ACCEPTED.

**Conclusion:** the repository contains useful but separate foundations: TIA counterparty/evidence and request-bound discovery, plus D07's evidence-backed Group opportunity lifecycle and pre-evidence founder VentureIntake. It does not yet contain the capability-only intake or TIA–D07 integration needed to connect them. Preserve that gap explicitly rather than manufacturing demand or creating a duplicate opportunity master.


---

## 8. Delegated decision update — 2026-12-19

Under `DEC-AUTH-004` and `DEC-TIA-WP3-INTAKE-001`, the conceptual WP-3 TIA intake SoR is now selected as a separate bounded `TIAIntakeSignal`. It is distinct from TradeRequest, DiscoveryCandidate, CounterpartyProfile, capability assertions, Offer and D07 OpportunityRecord.

D07 remains the canonical Group opportunity identity/lifecycle. The no-fabricated-demand and no-automatic-promotion rules in this document are confirmed as the operating boundary. No D07 link cardinality, synchronization or promotion API is selected.

Update to the decision table in §6:
- **WP-3 intake conceptual SoR:** APPROVED UNDER DELEGATION — separate bounded TIAIntakeSignal.
- **Signal meaning:** APPROVED UNDER DELEGATION — research lead only; no proof of demand or capability.
- **D07 canonical identity/lifecycle boundary:** CONFIRMED UNDER DELEGATION.
- **Classification, purpose/transfer policy, retention/legal hold/deletion:** OPEN pending D05 policy/professional determinations and relevant Data Owner application.
- **D03 evidence appraisal and source-specific freshness method:** not yet finalized for WP-2/WP-3 integration; no universal TTL.
- **D07 typed link/cardinality/promotion contract:** OPEN.
- **D02 runtime/persistence/access/audit/recovery:** BLOCKED by W1/#521.

This addendum is a decision-surrogate action, not independent D07 or departmental assurance. WP23-01–WP23-15 remain future acceptance obligations; none is passed by this conceptual decision.


## 9. D01 workflow decision update — 2026-12-19

`DEC-TIA-WP3-WORKFLOW-001` defines the conceptual lifecycle for TIAIntakeSignal: RECEIVED → TRIAGE → RESEARCH → EVIDENCE_REVIEW, with PARKED, READY_FOR_D07_REVIEW, REJECTED and CLOSED_NO_ACTION branches under explicit reason/evidence controls.

This workflow is independent of TradeRequest, Offer and D07 stage lifecycle. READY_FOR_D07_REVIEW is a hand-off only, not an opportunity or promotion. No workflow runtime, task API, permission, persistence or audit implementation is authorized; W1/#521 and D05 policy gates remain open.


## 10. D07 linkage decision — 2026-12-19

`DEC-TIA-D07-LINKAGE-001` resolves the conceptual TIA–D07 cardinality: many-to-many through an explicit, versioned, evidence-backed association. The initial link type is CONTRIBUTES_EVIDENCE_TO, meaning only that a TIA signal's evidence may inform a specific existing D07 opportunity. It does not qualify the counterparty or prove demand, availability, commitment or contract.

A capability-only signal remains TIA-only until a D07 OpportunityRecord independently satisfies D07's own required fields and evidence rules. No automatic promotion, merge, synchronization or lifecycle mutation occurs. This does not authorize runtime link implementation or cross-scope access; W1/#521 remains blocking.


## 11. Pure WP-2/WP-3 domain implementation evidence — 2026-12-19

The non-persistent domain slice is implemented under `DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001`:
- WP-2 capability assertions attach by counterparty ID and exact Group/Business scope and retain evidence IDs, source wording, original dimensions and explicit assessment state.
- WP-3 TIAIntakeSignal retains origin, source/evidence references, related existing record IDs, source-precision geography and typed hypotheses; it has no buyer_id or D07 opportunity ID.
- Pure lifecycle transitions preserve version increments and return an in-memory transition-intent with actor, reason, timestamp and evidence references.
- READY_FOR_D07_REVIEW requires a prepared hand-off reference but creates no D07 record or association.

TIA Operational Acceptance run 50401037348 passed at head `f82d6771e40bc4095afcbd97d0cc8be6cf132467`, including the two new focused test modules. This is not integrated WP23 acceptance. No persistence, API, permissions, durable audit, D07 association or synchronization was implemented. W1/#521 remains blocking for those controls.


## 12. In-memory link validation and latest test evidence — 2026-12-19

The pure domain slice adds WP-2 and WP-3 reference validators. They verify exact Group/Business scope across supplied capability assertions, existing counterparty profiles and EvidenceItems, plus claim/subject consistency for capability evidence. No repository, authorization, D07 association or persistence is involved.

TIA Operational Acceptance run **50401410265** completed **SUCCESS** at code head `90af637a35f2529086b57b2ebabc6bbdfd08946e`: **99 passed, 1 warning**. The warning is a Starlette/httpx deprecation notice. The final Enterprise Batch workflow was skipped. D07 linkage remains conceptual only; no opportunity or association record is created.


## 13. Integrated WP-2/WP-3 research-lead scenario evidence — 2026-12-19

The integrated domain test demonstrates that sourced capability evidence can be carried from an existing CounterpartyProfile into a capability assertion and a TIAIntakeSignal without inventing buyer demand. The signal is parked when D07's independent buyer/problem entry evidence is absent; no D07 opportunity or link is created. Cross-Business record combinations are rejected by the pure reference validator.

TIA Operational Acceptance run 50401699352 completed SUCCESS with 101 passed and 1 warning at head `bbec8d743bc653ae6b5464bed0ec42a71afe883d`. W1 D05 AST Census 50401699354 and TIA DB2-L AST Census 50401699368 also succeeded. This does not accept D07 linkage runtime, W1, DB2-L, or the full WP-2/WP-3 packages.
