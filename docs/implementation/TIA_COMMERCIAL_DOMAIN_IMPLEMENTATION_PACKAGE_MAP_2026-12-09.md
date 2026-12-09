# TIA Commercial Domain — Implementation Package & Ownership Map

**Date:** 2026-12-09  
**Related:** Issue #1053; PRs #1194, #1196, #1197, #1198, #1199  
**Status:** EXECUTION MAP — PROPOSED SEQUENCING; NOT IMPLEMENTATION AUTHORIZATION  
**Baseline:** `main` at `559e0013cca706a5ad4017b7c83f4fa8d0439941`

## 1. Purpose

Turn the five work packages in Issue #1053 and the merged design artifacts into an actionable, dependency-aware implementation plan. This document records current evidence, proposed ownership/stewardship, candidate systems of record (SoR), implementation boundaries, and acceptance evidence. It does not settle decisions explicitly reserved to Owner, D02, D03, D05, D06 or D07.

The five packages are related but should not be implemented as one large migration. Product/service identity and counterparty capability references are foundations; capability-led intake consumes both; opportunity commercial structure consumes the participant and opportunity identities; end-to-end traceability validates the whole chain.

## 2. Guardrails applying to every package

- TIA owns its operational commercial workflow and records within exact Group/Company/Business scope; D07 remains the canonical Group opportunity identity/lifecycle.
- Reuse existing Foundation identity, authorization, audit, ToolBroker, evidence, verification, risk and reporting services. Do not create duplicate engines or parallel product, counterparty, legal-entity, contract or opportunity masters.
- Preserve evidence lineage: source, collection/observation time, method, scope, claim, assessment and review state. A capability assertion is not a verified fact or legal eligibility.
- Do not infer customer demand, buyer, problem, quantity, forecast, capacity, stock, legal rights, agency, brokerage, commission entitlement or principal-trading authority.
- No automatic HS/customs/regulatory classification, certification, licensing or market-access conclusion.
- No external provider activation, external data transfer, outreach, RFQ, offer dispatch, procurement, payment, binding commitment, production enablement or permission expansion.
- Existing W0/W1/W7 gates remain controlling. W0 is ACTIVE / NOT CLOSED; W1 is OPEN / BLOCKING W2; W2–W7 remain unaccepted. This workstream does not establish TIA or Company Factory production readiness.

## 3. Cross-package ownership and SoR baseline

| Data / decision domain | Proposed accountable owner or authority | Steward / technical contributor | Candidate SoR | Status / boundary |
|---|---|---|---|---|
| TIA product/service commercial reference | EMP-001 temporary TIA commercial Data Owner | D03 for source/claim appraisal; D02 for accepted technical custody | TIA-scoped Product/Service reference capability, only after ownership and W1 acceptance | Proposed by PR #1197; taxonomy authority, version policy and classification rules remain open |
| Counterparty identity | Existing TIA commercial Data Owner within approved scope | D03 appraisal; D02 custody | Existing TIA CounterpartyProfile / canonical Group identity as currently governed | Reuse current profile; no second party master |
| Counterparty capability assertions | EMP-001 temporary TIA commercial Data Owner | D03 appraisal; D02 custody; D05 for legal applicability | TIA-scoped capability assertions linked to CounterpartyProfile | Proposed by PR #1198; not implemented or approved as runtime contract |
| TIA opportunity signal/intake | EMP-001 temporary TIA commercial Data Owner | D01 workflow stewardship; D03 evidence appraisal; D02 custody | TIA-side intake aggregate or approved extension (choice unresolved) | PR #1199 proposes semantics only; record ownership/classification/retention/SoR must be decided |
| Group opportunity identity and lifecycle | D07 canonical Group owner/steward | D07 operating team; TIA supplies linked commercial context | D07 OpportunityRecord | Canonical Group register; capability-led representation and TIA link contract unresolved in PR #1196 |
| Transaction/relationship/TIA role semantics | TIA commercial Data Owner for TIA usage; taxonomy authority to be confirmed | D05 for legal meaning/rights; D01 workflow | Opportunity/participant commercial context linked to D07 and TIA records | Controlled vocabularies and owners are open |
| Contractual rights and legal interpretation | D05 | Authorized legal reviewer; D02 custody | Authoritative agreement/contract workflow, linked by stable reference | TIA must not become legal SoR or assert enforceability |
| Remuneration and financial basis | D06 | Finance reviewer; D05 legal review where applicable; D02 custody | Authoritative Finance/revenue process for actuals; TIA stores non-binding scenario references | No default rates, entitlement, invoice or ledger duplication |
| Schema, storage, access, audit, recovery | D02 under accepted W1 contracts | Relevant system owners and security/audit stewards | Approved platform persistence and audit services | No schema/access/retention/production changes before required approvals |

**Important:** “Candidate SoR” is a planning label, not a new SoR designation. The final SoR, owner, steward, custodian, classification, retention and authorization contract must be explicitly accepted before schema or runtime work.

## 4. Package execution map

### WP-1 — Product & Service reference capability

**Purpose:** Stable identities and reusable, versioned product/service definitions, instead of request-embedded-only product requirements.

**Current evidence:** Current `TradeRequest.product` embeds `ProductRequirements`; `OfferQualitySpec` is offer-specific key/value/unit data. The reviewed source did not establish a stable Product/Service identity, versioned taxonomy, aliases or reusable specification revisions.

**Proposed ownership / SoR:** EMP-001 temporary TIA commercial Data Owner; D03 appraises evidence and source claims; D02 provides custody only under accepted W1 contracts. Candidate SoR is a TIA-scoped Product/Service reference capability; whether it is a TIA master or references a Group-owned taxonomy remains undecided.

**Dependencies:** Approved taxonomy owner and scope; stable identifier and version policy; product-vs-service boundary; alias and merge rules; spec revision model; evidence association; exact-scope access, audit and migration/recovery design.

**Bounded implementation sequence:**
1. Resolve the taxonomy authority and whether TIA owns definitions or consumes a Group reference.
2. Define stable identity, lifecycle/versioning, aliases and specification revision semantics.
3. Define how existing TradeRequest ProductRequirements and offer-specific OfferQualitySpec reference the new identity without destructive conversion.
4. Add a migration/backfill only after mapping and rollback are approved.
5. Add scoped repository/service/API surfaces only under approved permissions and audit contracts.

**Acceptance evidence:** Stable identity across multiple requests/offers; immutable or versioned specification revisions; alias collision and merge handling; multi-product requests; historical snapshot preservation; unknown/unverified attributes remain explicit; exact Business isolation; migration backup/restore and rollback; audit failure does not report unaudited success; no guessed HS/customs/regulatory classifications.

**Owner decision gate:** Taxonomy owner, source-of-truth choice, controlled vocabulary, version/alias policy, retention/classification and cross-Business reference policy.

### WP-2 — Counterparty capability network

**Purpose:** Record what a counterparty claims or demonstrates it can supply or perform, with scope, limits, geography, evidence and freshness.

**Current evidence:** `CounterpartyProfile` has exact Group/Business scope, legal name, country, roles, source references, optional website and status. `CounterpartyRole` is not proof of a specific capability, capacity, service coverage or legal eligibility.

**Proposed ownership / SoR:** Existing TIA CounterpartyProfile remains the identity record. EMP-001 temporary TIA commercial Data Owner owns commercial capability meaning; D03 appraises source/claim evidence; D02 owns technical custody under accepted contracts; D05 interprets legal applicability. Candidate SoR is a set of scoped capability assertions attached to the existing profile, not a new counterparty master.

**Dependencies:** WP-1 Product/Service identity where applicable; approved capability category/activity vocabulary; dimensions by category; geography/port/site rules; capacity units and period basis; source hierarchy; claim-specific freshness; W1 scope and audit.

**Bounded implementation sequence:**
1. Approve capability categories and minimum typed dimensions by category.
2. Define assertion identity/version, claimant, scope, effective period, source/evidence, assessment state, conflict/staleness and last-reviewed metadata.
3. Reuse EvidenceItem, ClaimAssessment and VerificationCheck; keep capability assertions separate from stock observations and commitments.
4. Implement one capability category slice first, with category-specific tests; extend only after acceptance.
5. Add read/search surfaces only within exact Business scope and existing authorization.

**Acceptance evidence:** A logistics capability does not require manufacturer fields; service coverage differs from goods capability; capacity period/site/unit remain explicit; incomparable capacities are not summed; conflicting and stale claims remain visible; certificate/license listing does not establish legal validity; retries are idempotent; cross-Business reads are denied; audit failure and migration recovery are tested.

**Owner decision gate:** Category vocabulary, minimum dimensions, geography hierarchy, capacity conventions, source/verification hierarchy, freshness policy, performance metrics and classification/retention.

### WP-3 — Capability-driven opportunity intake

**Purpose:** Capture capability/resource/market-gap signals without fabricating a buyer request or forcing them into the current demand-bound discovery service.

**Current evidence:** `DiscoveryIngestionService.run` requires a `TradeRequest` in `IN_DISCOVERY`; provider execution additionally requires Foundation-authorized exact task scope, role, public classification, external-transfer constraints and ToolBroker invocation. D07 `OpportunityRecord` has required buyer/problem fields and cannot currently represent a capability-only signal without a backward-compatible approved contract.

**Proposed ownership / SoR:** EMP-001 temporary TIA commercial Data Owner for TIA signal semantics; D01 workflow stewardship; D03 evidence appraisal; D02 technical custody. Candidate SoR is a separate TIA intake aggregate or an approved extension of an existing TIA-owned record; this choice remains unresolved. D07 remains the canonical Group opportunity identity/lifecycle after an explicit promotion contract.

**Dependencies:** WP-1 Product/Service references; WP-2 capability assertions; PR #1196 TIA–D07 link cardinality and capability-led D07 representation; deterministic deduplication; exact-scope authorization, audit and task contracts.

**Bounded implementation sequence:**
1. Resolve signal aggregate ownership, origin immutability, classification, retention and SoR.
2. Define DEMAND_LED / CAPABILITY_LED / HYBRID provenance and facts-vs-hypotheses-vs-unknowns.
3. Define deterministic deduplication and merge/split rules.
4. Implement manual/seed intake first, with no external provider activation; preserve current demand-led path unchanged.
5. Add qualification/review states distinct from D07 opportunity stages.
6. Implement D07 promotion only after D07 representation, link cardinality/type, owner acceptance and authorization are approved.

**Acceptance evidence:** Capability-only signal can exist without buyer/problem/volume/forecast; existing TradeRequest discovery behavior is unchanged; hybrid preserves independent source chains; later demand evidence does not rewrite origin; duplicate handling is deterministic; conflicts create review work; no provider call without existing Foundation/ToolBroker guards; no D07 promotion through placeholder buyer fields; signal rejection/archive retains audit and evidence.

**Owner decision gate:** Aggregate-vs-extension, origin and deduplication semantics, signal SoR/classification/retention, D07 capability-led representation, TIA–D07 link cardinality/type/projection and promotion authority.

### WP-4 — Opportunity commercial structure

**Purpose:** Model independent commercial dimensions without inferring rights or financial entitlements.

**Required dimensions:** TransactionType, RelationshipType, TIARole, ContractualRight and non-binding RemunerationScenario. Each must be attributable to the relevant opportunity, participants and agreement context. Multi-party quantities, terms, roles and approvals remain participant-specific.

**Proposed ownership / SoR:** TIA commercial Data Owner governs TIA workflow meaning; D05 owns legal interpretation and contractual-right workflow; D06 owns remuneration/financial conventions and actual finance records; D02 provides technical custody. D07 remains canonical Group opportunity identity. TIA stores scenario/references, not authoritative contracts or ledger actuals.

**Dependencies:** WP-3 opportunity identity and D07 link contract; WP-1/2 product and participant capability references; D05 legal evidence/approval path; D06 financial conventions; multi-party allocation rules; W1 access/audit.

**Bounded implementation sequence:**
1. Approve separate controlled vocabularies and their owners.
2. Define participant-specific relationship and TIA role records, including represented/served party and permitted scope.
3. Define contractual-right references to authoritative agreement records; TIA must not establish enforceability.
4. Define non-binding remuneration scenarios with payer/payee, basis, formula, trigger, timing, assumptions, expenses and conflict review.
5. Define multi-party allocation and aggregation rules; retain incompatible units/periods/grades/terms separately.
6. Implement analysis/read-only capture before any binding workflow; actual revenue remains in Finance SoR.

**Acceptance evidence:** Supplier-buyer relation does not imply TIA agency or commission; hypothetical commission is not payable/earned; right is limited to parties/activity/territory/term and expires correctly; multiple participants retain separate quantities/terms/approvals; unlike units cannot be aggregated; conflict triggers review; actual revenue links to Finance record; no external message/signature/purchase/spend/commitment without specific approval.

**Owner decision gate:** Transaction/relationship vocabularies, TIA role taxonomy, agency/brokerage exclusions and approvals, contractual-right SoR/legal evidence, remuneration taxonomy/calculation conventions, conflicts and Finance approval, multi-party allocation.

### WP-5 — Traceability, governance and acceptance

**Purpose:** Make each field and transition auditable against source requirements, owner, SoR, classification, authorization, evidence and tests.

**Proposed ownership / SoR:** Each business Data Owner approves semantic fields; D02 approves technical custody, storage, access, audit and recovery; D03 owns source/claim appraisal; D05 and D06 own legal and financial interpretations; D07 owns Group opportunity identity/lifecycle. The authoritative audit and platform persistence services remain the platform SoR.

**Dependencies:** WP-1 through WP-4 field contracts; accepted W1 contracts; traceability matrix and referenced AD/TR keys; migration and recovery plan.

**Required field-level traceability columns:** field/transition ID; business meaning; source requirement (TR/AD); owning domain; Data Owner; Steward; Custodian; SoR; Group/Company/Business scope; classification/purpose; evidence requirement; verification state; retention decision; exact permission/action; audit event; migration/backfill behavior; rollback/recovery; acceptance test ID.

**Acceptance evidence:** Every persisted field and state transition has a traceability row; every role/action has exact-scope authorization tests; every migration has backup/restore and rollback tests; audit append failure follows fail-closed semantics; multi-product, multi-party, recurring and cross-Business isolation scenarios pass; CI is green on exact PR head; no production readiness claim is made from documentation or CI alone.

## 5. Dependency graph and recommended order

```text
Owner / D02 / D03 / D05 / D06 / D07 decisions
                  |
          W1 contracts accepted
                  |
        WP-1 Product / Service
                  |
        WP-2 Counterparty capability
                  |
        WP-3 Capability-led intake ------> PR #1196 D07 link/representation
                  |
        WP-4 Commercial structure <------ D05 legal + D06 finance contracts
                  |
        WP-5 End-to-end traceability and acceptance
```

WP-1 and WP-2 can have their semantic contracts prepared in parallel, but runtime implementation should wait for taxonomy/SoR and W1 acceptance. WP-3 should not create D07 records until PR #1196's unresolved link and representation decisions are accepted. WP-4 can refine its field-level semantics in parallel, but legal and financial records must remain references/scenarios until D05/D06 decisions are accepted. WP-5 is continuous, with final cross-package acceptance after the other packages stabilize.

## 6. Existing design artifacts and their disposition

- PR #1194: source-to-code ownership/gap review — baseline.
- PR #1196: TIA–D07 opportunity linkage contract proposal — unresolved cardinality, projection, synchronization and capability-led D07 representation.
- PR #1197: Product/Service reference capability proposal — design only; ownership, taxonomy and SoR decisions open.
- PR #1198: Counterparty Capability Network proposal — design only; category, dimensions and verification/freshness decisions open.
- PR #1199: Capability-led intake and commercial structure proposal — design only; signal aggregate, D07 handoff, vocabularies, rights and remuneration decisions open.

These artifacts are additive design inputs, not approved runtime contracts.

## 7. Explicit Owner decision packet

The next implementation work requiring Owner direction is not a generic approval of TIA. It is a bounded decision packet covering:

1. Confirm the accountable business Data Owner for TIA Product/Service and capability/intake semantics (or explicitly retain EMP-001 as temporary).
2. Confirm whether Product/Service taxonomy is TIA-owned or a reference to an existing Group authority; identify the authoritative steward.
3. Confirm the TIA signal aggregate ownership/SoR choice and its classification/retention authority.
4. Confirm the D07 owner can decide the capability-led OpportunityRecord representation and TIA–D07 cardinality contract (PR #1196).
5. Confirm the D05 path for contractual-right records and the D06 path for remuneration conventions; neither is inferred by TIA.
6. Confirm that no runtime/schema/API/permission/provider/production change is authorized until the relevant W1 contracts and package-specific approvals are recorded.

Until those decisions are recorded, safe work is limited to source-to-code inspection, test inventory, documentation refinement and non-production prototypes that do not alter protected boundaries. Do not treat silence as approval.

## 8. Current disposition

This map makes the next implementation sequence and decision ownership explicit. It does not close Issue #1053, resolve PR #1196, accept W1, authorize implementation, or change W0/W1/W7 status.
