# TIA Commercial Capability Contracts — Source Review & Design Draft

**Date:** 9 December 2026  
**Related issue:** #1053  
**Status:** Design draft for domain-owner / Architecture / D02 / D05 review. Not an approved schema, ADR, permission grant, classification decision, phase-gate change or production design.  
**Base:** main at `f94256128c94750ae6bdb8110bc51679ce93eb31`

## 1. Purpose and boundary

This note converts the source-to-code review into bounded candidate contracts for the first three #1053 work packages:

1. Product/Service reference capability.
2. Counterparty capability and service coverage.
3. Capability-led intake and the handoff to the existing D07 opportunity capability.

It deliberately does not implement runtime models, migrations, APIs, providers, permissions, external transfer, outreach or production wiring. #1053 and the current-main Appendix B place TIA commercial implementation after W7; design and source reconciliation may proceed without changing that sequence.

The existing TIA counterparty, request, offer, evidence and verification records remain the current reference implementations. No second company, counterparty, product, contract or Group opportunity master is proposed.

## 2. Current-main source evidence

### 2.1 TIA product and service data

- `src/tia/requests/models.py` defines `ProductRequirements` nested in `TradeRequest`: product name, grade/intended use, selected numeric quality limits and free-text other requirements.
- `src/tia/offers/models.py` defines `OfferQualitySpec(key, value, unit)` inside a request-bound `Offer`.
- The inspected TIA paths do not expose a standalone canonical Product/Service identity, versioned taxonomy, alias registry or specification-revision master.
- Therefore, request requirements and offer quality observations must remain transaction-specific snapshots; they must not silently become the canonical product record.

### 2.2 Counterparty capability data

- `src/tia/companies/models.py` defines `CounterpartyProfile` with exact Group/Business scope, legal name, country, role tuple, source references, optional website URL, status and normalized name.
- `CounterpartyRole` includes buyer, supplier, manufacturer, exporter, importer, distributor and logistics provider.
- The inspected model does not encode typed goods/services, operating coverage, site/port/equipment, capacity, operating limits, claim-level evidence or field-specific freshness.
- A role is a classification of the counterparty's commercial relationship; it is not proof of an operational capability, availability, legal eligibility or capacity.

### 2.3 Discovery and D07

- `src/tia/discovery/ingestion.py` requires a `TradeRequest` whose status is `IN_DISCOVERY`; its docstring says the service ingests sourced candidates and does not search the web by itself.
- `src/group_operating_systems/strategy/models.py` contains a typed `OpportunityRecord` with required market, geography, customer problem, target buyer segment, proposed solution, source/evidence references and forecast fields.
- `src/group_operating_systems/strategy/service.py` requires trusted context, scoped authorization and verified discovery evidence to create an opportunity; stage advancement is evidence-gated and Owner approval remains required for the reserved stages.
- Current-main Appendix B §4 calls the D07 OpportunityRecord/service/repository the canonical Group opportunity pipeline and says capability-led intake is not implemented.
- The D07 Department Operating Specification §6 still says the Group strategic opportunity register needs specification, while §8 describes the typed OpportunityRecord lifecycle as implemented at reference level. This internal wording/status inconsistency must be reconciled by D07/Architecture; this draft does not infer a new SoR or override either source.

## 3. Candidate Product/Service reference contract

The following is a design candidate only. Field names are illustrative, not approved schema names.

| Concept | Candidate content | Boundary / required treatment |
|---|---|---|
| Product/Service identity | Stable immutable reference; kind = product or service; canonical display name; lifecycle state; owner reference once assigned | One reusable identity, not one record per request or offer. Accountable master-data owner and System of Record remain OPEN pending AD-023/AD-024 and ownership-register confirmation. |
| Taxonomy assignment | Versioned taxonomy reference and effective version; category path | Do not invent taxonomy values, owner, approval workflow or version policy. Alias is not a new identity. |
| Alias | Alias text, language/locale where supplied, source/evidence reference, validity/review state | Alias resolution must preserve ambiguity and never merge distinct products solely by name similarity. |
| Specification revision | Stable product/service reference, revision identifier, effective interval when known, structured attributes, units, grade/form/intended-use, source/evidence references | Preserve the original request and offer snapshots. A revision must not rewrite historical commercial evidence. |
| Attribute assertion | Attribute key, typed value, unit, assertion source, observed/collected time, evidence reference, verification state | Separate supplier assertion, buyer requirement, measured result and verified claim. No inferred conformity. |
| Classification reference | External code/value, issuing scheme/jurisdiction, source and review state | HS/customs, licensing, regulatory and market-access classifications remain evidence-backed and explicitly reviewed; never auto-guess or imply official validity. |

### Required invariants

1. A TradeRequest and an Offer may refer to a Product/Service identity and a specific revision, but retain their own immutable-at-the-time commercial snapshots.
2. A missing master reference must remain unresolved; ingestion must not create a duplicate master as a side effect.
3. Product identity, specification revision, grade/form/intended use and regulatory/customs classification are separate concepts.
4. Unit conversion requires an explicit unit basis and tested conversion contract; no silent conversion.
5. Conflicting sources and superseded revisions remain visible with provenance; do not overwrite the historical claim.
6. Multi-product requests and multi-line offers require multiple references, not a single product-name field overloaded with a list.

## 4. Candidate Counterparty Capability contract

A capability is a separately evidenced assertion about what a counterparty says it can provide or what has been independently established. It is not a role, offer, stock observation, legal status or guarantee of availability.

| Concept | Candidate content | Boundary / required treatment |
|---|---|---|
| Capability identity | Stable capability reference and counterparty reference | Many capabilities may belong to one counterparty; exact Group/Business scope must match the counterparty. |
| Capability type | Typed goods capability or service capability, category and description | Vocabulary and steward are OPEN. Do not treat broad `CounterpartyRole` as a capability type. |
| Product/service link | Product/Service identity and optional specification revision | Link by reference; do not duplicate product/service master attributes. |
| Geographic coverage | Country/region/market and, where evidenced, named facility/port/site | Coverage is a claim with source and scope, not permission to trade or proof of current serviceability. |
| Operating resource | Site, port, facility, equipment or fleet references only where relevant | Do not require irrelevant asset fields for every capability; do not infer ownership or control. |
| Capacity and limits | Quantity, unit, period/basis, min/max, constraints and applicability interval when known | Capacity is a sourced assertion, not available-to-promise inventory. No availability or allocation inference. |
| Evidence per claim | Source/evidence reference, source identity, collection/observation time, claim key, assessor/reviewer where present | Evidence must support the exact claim and counterparty scope. A profile-level source list is not enough to prove every capability field. |
| Assessment state | Explicit asserted / under-review / verified / contradicted / unresolved state as a proposal | State semantics and authorized assessors require D05/domain-owner review. “Verified” must identify exactly what was verified and when. |
| Freshness | Claim-specific observation time and review state | No universal TTL, expiry threshold or confidence score is assigned here. Staleness policy is OPEN and must be field/source/decision-specific. |

### Required invariants

1. Multiple capability records can coexist for one counterparty and may have different evidence and review states.
2. Counterparty role and capability remain separate; neither implies the other.
3. A verified website or company identity does not verify every capability claim.
4. Capacity, service coverage and operational limits must not imply present availability, inventory ownership, title, allocation rights or contractual commitment.
5. Contradictory, stale or incomplete claims remain visible; absence of evidence is not a negative capability finding.
6. Exact scope, evidence links and audit requirements must be enforced by the eventual service boundary, not merely by caller-supplied fields.

## 5. Capability-led intake and D07 handoff

### 5.1 Candidate signal intake (not a second opportunity master)

A capability-led signal is a pre-opportunity intake record used to capture a sourced resource, capability, market gap or partner hypothesis when no verified buyer request exists. It is not itself a D07 opportunity and must not fabricate buyer demand.

Candidate minimum content:

- stable intake/signal reference and exact Group/Business scope;
- origin mode proposal: `demand`, `capability` or `hybrid`;
- signal kind and concise description;
- geography/market and collection time;
- Product/Service and Counterparty Capability references where known;
- source/evidence references and evidence/verification state;
- explicitly labeled hypotheses for possible demand, buyer, partner or route to market;
- open questions, contradictions and next validation action;
- deduplication key/reference and accountable actor.

A demand-led signal may originate from an existing TradeRequest. A capability-led signal may originate from an evidenced capability or market observation without a TradeRequest. A hybrid signal may link both. The common evidence, deduplication, verification, task, audit and reporting services should be reused; do not create a parallel search or opportunity engine.

### 5.2 D07 handoff contract — unresolved design boundary

The current D07 OpportunityRecord requires `customer_problem` and `target_buyer_segment`, while the capability-led requirement explicitly prohibits a fabricated buyer request. Before implementation, D07 and Architecture must decide one backward-compatible approach:

- define evidence-backed problem/buyer-segment hypotheses as hypotheses, not validated facts, with explicit provenance and qualification semantics; or
- introduce a governed pre-opportunity intake boundary that converts to OpportunityRecord only when required evidence exists; or
- approve another existing D07-compatible representation.

This note selects none of these alternatives.

The eventual handoff must:
- create or reference one D07 Group opportunity identity, never a second TIA Group-opportunity master;
- preserve TIA request/deal identifiers as domain references and not collapse them into the Group opportunity ID;
- support multiple TIA requests, counterparties, capabilities and product/service lines associated with one opportunity where the business relationship requires it;
- preserve origin mode, source/evidence references, exact scope and actor/time;
- be idempotent and duplicate-safe;
- preserve D07 evidence gates, stage transitions, jurisdiction controls, department reviews and Owner approval;
- keep demand forecast, pipeline, contracted, invoiced and collected values distinct.

### 5.3 Required D07 source reconciliation

D07/Architecture must reconcile the D07 DOS §6 statement that the Group strategic opportunity register needs specification with its §8 reference implementation description and Appendix B §4/§5.2 designation of the D07 OpportunityRecord pipeline as canonical. Until reconciled, the safe design boundary is: reuse the existing D07 OpportunityRecord/service/repository; do not create a parallel opportunity master; do not claim the complete Group intake/register workflow is accepted.

## 6. Ownership, classification and authority — deliberately unresolved

| Domain | Current evidence | Decision still required |
|---|---|---|
| Product/Service identity and taxonomy | AD-023/024/056/057 are cited by #1053 and Appendix B | Named Data Owner, Steward, Custodian, SoR, taxonomy authority, lifecycle and version policy |
| Counterparty capability claims | TIA CounterpartyProfile and Evidence/Verification reference models exist | Field-level owner/steward, capability vocabulary, evidence acceptance, assessor authority and freshness policy |
| Capability-led intake | TIA discovery and D07 opportunity components exist separately | Intake-record owner/SoR, D07 handoff contract, origin-mode semantics and lifecycle |
| Classification/access | TIA data-classification working matrix explicitly leaves classifications unassessed | D05 classification decisions and D02 enforcement; no access grant follows from this draft |
| Commercial role/rights/remuneration | #1053 package 4; D05 legal and D06 finance boundaries | Keep transaction type, relationship type, TIA role, contractual rights and remuneration as separate evidence-backed records; no inferred commission, agency, principal trading or fee entitlement |

No owner, classification, retention period, TTL, confidence threshold, permission ID, legal right, commission, customs code or production behavior is assigned by this document.

## 7. Acceptance plan for a later approved implementation

### Product/Service
- stable identity and taxonomy version round-trip;
- alias ambiguity and duplicate prevention;
- multiple products per request and offer;
- specification revision preserves historic request/offer snapshots;
- grade/form/intended-use and unit semantics;
- evidence lineage and contradictory-source behavior;
- regulatory/customs classifications remain unverified until explicit authoritative review.

### Counterparty capability
- one counterparty with multiple goods and service capabilities;
- role does not imply capability and capability does not imply role;
- exact-scope isolation and cross-scope denial;
- claim-level evidence, contradictory sources and independent verification;
- stale/unknown capacity does not imply current availability;
- sites/ports/equipment optional by capability type;
- no inventory, ownership, title or allocation inference.

### Capability-led intake / D07
- capability-only intake with no TradeRequest and no fabricated buyer;
- demand, capability and hybrid origins;
- duplicate and idempotent handoff;
- multiple TIA records linked to one D07 opportunity;
- missing/conflicting evidence blocks qualification;
- D07 stage, jurisdiction, reviewer and Owner gates remain enforced;
- forecast never reported as contracted/invoiced/collected revenue;
- wrong-scope handoff and unauthorized cross-business reads are denied.

## 8. Sequencing and next decisions

1. D07/Architecture reconcile the opportunity-register wording and approve the capability-led intake-to-D07 handoff representation.
2. AD-023/AD-024 domain owners identify the Product/Service master owner, steward, custodian and SoR; D05/D02 resolve classification and enforcement inputs.
3. TIA commercial owner and D05 identify the counterparty-capability claim/evidence stewardship and claim-specific freshness policy.
4. Only after those decisions and the applicable W7 gate may a bounded implementation slice be proposed with migration/recovery, exact-scope authorization, audit and current-head CI.

**Disposition:** design draft only; no code or phase-gate acceptance. #1053 remains open.
