# TIA Third-Party Inventory — Domain Contract & Acceptance Matrix (Proposal)

**Document status:** W0 design proposal; not an approved runtime contract  
**Date:** 6 December 2026  
**Baseline:** `main` after PR #1010, commit `29043bfadbec74eaac9804b93f95a00dc6475643`  
**Scope:** TIA records describing stock owned by external parties and held by an external custodian/provider  
**Existing homes:** TIA commercial workflow; AD-024, AD-025 and AD-027 responsibilities  
**Decision boundary:** This proposal does not authorize production schema/API changes, external provider connections, stock reservations, allocation, sale, spending, outreach or production activation.

## 1. Purpose and non-goals

TIA needs to distinguish a supplier's commercial quotation from a separately observed claim about stock physically held by an external party. A quoted minimum/maximum quantity is an offer term; it is not a stock balance, proof of present availability, proof of title, or authority to allocate or sell the goods.

The proposed domain records evidence-backed, time-bounded third-party stock observations and any separately evidenced authority/commitment facts. It is provider-neutral and reuses existing TIA counterparty, offer, request and evidence records.

This is not:
- a Group-owned inventory ledger or Group warehouse system;
- a live feed, provider integration, reservation engine or order-management system;
- a product master replacing existing request/offer product descriptions;
- a permission grant, seller-of-record determination, contract or commercial commitment;
- a reason to create duplicate counterparty or evidence repositories.

## 2. Reuse and source-of-record boundaries

| Existing record | Reuse | Must not be interpreted as |
|---|---|---|
| `CounterpartyProfile` | Identify external legal/commercial parties and their known roles | Stock ownership, physical custody, warehouse identity or stock authority |
| `Offer` | Link a quote, offered quantity range, price, Incoterm, delivery terms and source evidence | Physical stock balance or verified availability |
| `TradeRequest` | Link buyer-side product/specification and demand requirements | Supplier inventory |
| `EvidenceItem` / `ClaimAssessment` | Reuse source identity, collection/publication time, observation, claim classification and evidence references | A typed inventory observation, freshness policy or permission to act |

The new domain must reference existing `counterparty_id` and `evidence_id` values within the same exact Group/Company/Business scope. It must not copy their source-of-record fields into a competing master.

## 3. Proposed record families

### 3.1 ThirdPartyStockObservation

One immutable, versioned observation of a particular external stock position at a particular location and time.

Required identity and relationship fields:
- observation ID and version;
- exact Group/Company/Business scope;
- product description/specification reference (initially Business-local; no global product master is assumed);
- stock owner counterparty reference;
- physical custodian/provider counterparty reference, which may differ from the owner;
- location reference and human-readable location context;
- source/evidence references;
- observed-at/as-of timestamp and recorded-at timestamp;
- observation method/source type and recorder/actor provenance.

Quantity and unit fields:
- unit of measure (UOM);
- observed quantity, when the source actually states it;
- source-reported available quantity, when explicitly stated;
- source-reported reserved quantity, when explicitly stated;
- source-reported committed quantity, when explicitly stated;
- quantity basis and any source wording/qualification needed to interpret the numbers.

Every quantity is optional when not supplied. Missing is UNKNOWN, not zero. A source-reported quantity must never be silently calculated from another quantity. Derived availability is out of scope until an authoritative, internally consistent movement/reservation ledger exists.

### 3.2 StockLocationReference

A reference to an external party's stated stock location. It is not a Group warehouse/location record and confers no access right.

Preserve, when known:
- country, region, city and site/facility name;
- external warehouse/site identifier;
- zone/section/rack/bin or other precision supplied by the source;
- whether the location is exact, approximate, undisclosed or unknown;
- source/evidence and effective/as-of time.

Do not invent coordinates, addresses, warehouse identifiers or location precision. A logistics-provider counterparty alone does not establish that provider's warehouse or capacity.

### 3.3 StockAuthorityAssessment

A separate, evidence-backed assessment of what the relevant parties are contractually or legally authorized to do with the stock.

It must distinguish:
- title/ownership evidence;
- authority to market or quote;
- authority to offer the goods for sale;
- authority to allocate or reserve a stated quantity;
- authority to instruct the custodian/warehouse;
- authority to release, dispatch or deliver;
- restrictions, expiry, conditions and unresolved conflicts.

Each authority assertion must identify the principal, scope, subject stock/lot/location/quantity if bounded, source documents/evidence, effective period, assessment state and reviewer. A counterparty role, supplier quote, warehouse custody statement or stock observation does not by itself prove sale/allocation authority.

The record is an assessment, not a grant of platform permission. Any platform action still requires its own exact-scope authorization and, where applicable, Owner approval.

### 3.4 StockAllocationEvent (future, disabled by default)

If a later approved workflow needs allocation/reservation tracking, represent each request, submission, provider acknowledgement, rejection, expiry, release or cancellation as a separate attributable event. Distinguish:
- requested allocation;
- submitted external instruction;
- provider-confirmed reservation;
- provider-confirmed commitment;
- release/cancellation acknowledgement;
- uncertain outcome requiring reconciliation.

A local request or successful API submission is not proof that an external provider reserved stock. Never update a quantity balance merely because TIA drafted or sent a request. No external allocation/booking capability is authorized by this proposal.

## 4. Observation and verification lifecycle

Suggested observation states:
- **RECEIVED** — source material captured; no verification claim.
- **UNDER_REVIEW** — evidence and identity checks underway.
- **CORROBORATED** — supported by multiple or stronger sources, but not necessarily independently confirmed with the stock owner/custodian.
- **VERIFIED** — a defined verification procedure and evidence support the stated observation at its stated time.
- **CONFLICTING** — material sources disagree.
- **STALE** — the observation no longer satisfies the applicable freshness policy.
- **REJECTED** — evidence is invalid, irrelevant or unreliable for the stated claim.

State changes create a new version/history entry; do not overwrite the historical observation or erase prior evidence. A new observation supersedes a prior current view only after validation; retain both.

Verification of an observation is not a guarantee that the goods remain available after the as-of time. It is not proof of title or authority to sell/allocate. Those are separate claims and assessments.

## 5. Freshness and temporal semantics

- Preserve source publication time, observed/as-of time, collected/recorded time and assessment time as distinct timestamps.
- Freshness is evaluated against a policy appropriate to the source, product, market and operational decision; do not hard-code a universal time-to-live in this proposal.
- If the applicable freshness policy is absent or cannot be evaluated, freshness is UNKNOWN.
- If the observation exceeds an approved freshness threshold, mark it STALE for current decision use while retaining it historically.
- A later source publication time does not automatically prove a later physical observation.
- A stale, conflicting or unknown observation must not be displayed as currently available.
- Expiry of an offer is not the same as staleness of a stock observation; retain separate validity fields.

## 6. Quantity and availability invariants

1. Quote quantity, requested quantity, observed quantity, source-reported available quantity, reserved quantity and committed quantity are different facts.
2. Every quantity has a UOM and a source/basis. Conversion is allowed only through an explicit, tested conversion rule; never assume tonne/metric-tonne equivalence from an unqualified string.
3. Missing quantity is UNKNOWN, not zero.
4. Zero is valid only when the source explicitly reports zero for that field and time.
5. Do not compute available = observed - reserved - committed unless a future authoritative ledger defines the semantics, ordering, ownership, unit conversions and atomicity of those movements.
6. Do not sum quantities across different owners, custodians, locations, lots, products, specifications, UOMs or observation times as though they were one fungible balance.
7. A stock observation does not reserve stock, establish a sale, transfer title or create a delivery obligation.

## 7. Scope, authorization, audit and data handling

- Every record and repository operation is bound to exact Group, Company and Business scope; cross-Business access fails closed.
- TIA application services are the authorization boundary. Raw repositories are persistence adapters, not permission boundaries.
- Agent access must be mediated by the existing trusted execution/tool-broker path with per-call Foundation authorization and attributable audit. Do not construct trusted contexts from task payloads or let agents call raw repositories directly.
- Read, search, list, evidence-link, state-transition and any future external-action capabilities are distinct permissions.
- External allocation, reservation, sale, dispatch, release or supplier/custodian instruction requires a separately defined capability, exact action/scope/payload binding, required approval and destination acknowledgement/reconciliation. This proposal grants none of them.
- Preserve actor, source, evidence, timestamps, prior version, change reason, assessment and audit correlation. Avoid payloads containing secrets or unnecessary sensitive commercial content.
- Ordinary updates create a new version; permanent deletion is not part of the normal lifecycle.

## 8. Acceptance matrix (required before implementation acceptance)

| ID | Scenario | Required result |
|---|---|---|
| INV-001 | Create an observation with exact Group/Company/Business scope | Accept only a complete exact scope; reject missing or malformed scope |
| INV-002 | Read/list an observation from another Business | Not found/denied; no cross-Business leakage |
| INV-003 | Link owner and custodian as different counterparties | Preserve both roles independently; do not infer equality |
| INV-004 | Owner and custodian are the same party | Permit explicit same-party relationship without collapsing the two semantic fields |
| INV-005 | Supplier offer contains min/max quoted quantity | Keep it on Offer; do not create a stock observation or availability value |
| INV-006 | Stock source provides only an observed quantity | Preserve observed quantity; available/reserved/committed remain UNKNOWN |
| INV-007 | Source explicitly reports zero available | Preserve numeric zero with source, UOM and as-of time |
| INV-008 | Source omits availability | Preserve UNKNOWN; never coerce to zero or available |
| INV-009 | Quantity has missing or incompatible UOM | Reject or mark unusable/UNKNOWN; never silently convert |
| INV-010 | Sources disagree on quantity/location/owner | Mark CONFLICTING; retain all evidence and versions |
| INV-011 | Observation passes verification | Mark the observation verified only for its stated subject and as-of time; do not grant sale/allocation authority |
| INV-012 | Observation ages beyond approved freshness policy | Mark STALE for current decisions; preserve history |
| INV-013 | No freshness policy is configured | Freshness remains UNKNOWN; fail closed for current-availability claims |
| INV-014 | New observation replaces a prior observation | Preserve immutable history and explicit supersession/version link |
| INV-015 | Location is approximate or undisclosed | Preserve precision classification; do not invent exact address/bin |
| INV-016 | Warehouse operator is known but stock owner is not | Keep owner UNKNOWN; do not infer ownership from custody |
| INV-017 | Stock owner is known but custodian is not | Keep custodian UNKNOWN; do not infer physical custody |
| INV-018 | Supplier quote exists without authority evidence | No sale/allocation authorization conclusion |
| INV-019 | Authority evidence permits marketing but not allocation | Preserve the narrower authority; reject allocation attempt |
| INV-020 | Attempt to allocate/reserve through read-only permission | Deny before external side effect and audit the denial |
| INV-021 | Future external instruction is approved for another scope/payload | Reject mismatched approval; no side effect |
| INV-022 | External provider response is ambiguous/lost | Mark outcome uncertain and require reconciliation; do not report confirmed reservation |
| INV-023 | Duplicate observation/event submission | Enforce idempotency and reject conflicting reuse of an idempotency key |
| INV-024 | Audit append fails | Apply the governing fail-closed behavior; do not claim an unaudited operation succeeded |
| INV-025 | Repository is called directly without trusted service | Treat as an internal persistence operation only; it must not be exposed as an authorized application path |
| INV-026 | Same product exists in two Businesses | Keep Business-local records isolated unless an explicitly authorized cross-company intelligence service is later approved |
| INV-027 | Quantity is reported for multiple lots/locations/times | Preserve separate dimensions; no unsupported aggregation |
| INV-028 | Observation is rejected or superseded | Retain evidence and history; prevent it from appearing as current available stock |

Acceptance must include model validation, repository persistence/retrieval, migration compatibility if a schema is later proposed, application-service authorization, audit failure behavior, idempotency, and end-to-end reference tests. A passing unit test suite alone does not establish production readiness.

## 9. Decisions deliberately left open

The following require explicit design/Owner review before implementation and must not be guessed:
- canonical product/SKU identity strategy and specification matching;
- permitted UOM catalogue and conversion authority;
- lot/batch/serial requirements by product category;
- location taxonomy and required precision by use case;
- freshness thresholds by source/product/decision;
- acceptable verification methods and when independent owner/custodian confirmation is mandatory;
- legal/contract evidence required for each authority type and who assesses it;
- retention periods and any exceptional deletion/legal-hold rules;
- whether allocation tracking is needed at all in the current TIA commercial model;
- any provider protocol, credentials, integration or external action approval.

## 10. Functional responsibility and implementation sequence

- **TIA business workflow:** consumes third-party stock observations to evaluate supplier feasibility alongside requests, offers, verification and commercial analysis.
- **D03 Research:** source quality, corroboration and freshness methodology.
- **D05 Legal & Governance:** contractual/legal authority evidence and restrictions.
- **D06 Finance & Administration:** financial exposure, cost/commitment and commercial analysis when evidenced.
- **D01 Operations:** physical handling/delivery obligation and operational facts when the Company actually undertakes them.
- **D02 Technology & AI Systems:** typed models, application services, exact-scope authorization, audit, persistence and tests.
- **D07 Strategy & Business Development:** strategic opportunity implications, not ownership of stock records.

Dependency-safe sequence:
1. Review this proposal against current TIA trusted service and audit boundaries.
2. Resolve the open decisions relevant to the first bounded use case.
3. Approve a minimal reference/local data contract and acceptance tests.
4. Implement model and repository only after the contract is accepted.
5. Add application service and permission/audit tests before any agent tool exposure.
6. Evaluate provider adapters separately; no provider is selected here.

**Current status remains:** W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; TIA production integration remains after W7. This document is a proposal only and does not change those gates.


## 11. Commodity-agnostic core with specialist extensions

This contract is a reusable stock-observation and authority framework across product and commodity categories. It must not encode one commodity's commercial, quality, custody or delivery protocol as a universal rule.

### 11.1 Core product identity and profile references

Keep the core stock record generic and reference product identity/specification through versioned, scope-aware references. The product reference must support:
- a stable product/category identifier where one exists;
- a versioned product specification/profile reference;
- optional commodity/industry profile reference (for example petroleum, precious metals, base metals, agriculture or chemicals);
- the applicable specialist-pack identifier and version when a sector-specific interpretation is used;
- source/evidence references for externally supplied classifications and attributes.

Illustrative extension fields (names are conceptual, not an approved schema):
- `commodity_profile_id`;
- `commodity_profile_version`;
- `specialist_pack_id`;
- `specialist_pack_version`;
- `specification_profile_ref`.

These fields are optional when the classification is unknown or not yet validated. Do not force a product into a commodity profile based on a text match alone. Preserve original source wording and the classification's confidence/verification state. Do not assume a global product master or create one as part of this proposal.

### 11.2 Extension contract

A specialist pack may add typed attributes, validation rules, evidence requirements and workflow constraints without changing the meaning of the shared core fields. Extensions must:
- be namespaced and versioned;
- declare the product categories and jurisdictions/markets to which they apply;
- define effective dates and supersession/deprecation behavior;
- identify mandatory versus optional attributes and their units;
- preserve source, provenance and verification state for each material claim;
- declare compatibility with the core contract version;
- fail closed or retain UNKNOWN when a required profile/rule is unavailable or incompatible;
- avoid silently changing generic quantity, ownership, custody, availability or authority semantics.

The core contract must tolerate unknown extension fields safely without treating them as verified facts or executable instructions. Unknown extensions must not be silently discarded where doing so would erase decision-relevant provenance; preserve them as untrusted source material or mark the record as requiring review.

### 11.3 Protocol and rule classification

Any commodity-specific protocol or rule must be classified as one of the following, not blended into a generic “industry standard” label:
- international/national standard or technical specification;
- established industry practice or market convention;
- contractual term or transaction-specific procedure;
- legal/regulatory requirement for a defined jurisdiction and activity;
- provider/facility/operator procedure;
- internal Group policy or Company operating rule.

Each rule record must identify its issuer/source, jurisdiction/market and product scope, version/edition, publication and effective dates, evidence/source URI or document reference, verification status, and any superseding rule. Contractual terms bind only the relevant transaction parties and scope; provider procedures do not become universal market rules; regulatory rules must be jurisdiction- and activity-scoped.

### 11.4 Examples of specialist coverage (illustrative, not an exhaustive catalogue)

Specialist packs may be developed for petroleum and refined products, precious metals, base/industrial metals, agricultural commodities, chemicals and other sectors as justified. Depending on the category, a pack may define product grades/specifications, assay or inspection evidence, sampling/testing methods, units and conversions, custody/chain-of-custody evidence, market conventions, standard document sets, delivery/Incoterm considerations and jurisdictional compliance references. No specific protocol, document, provider or legal rule is approved merely by naming a sector here.

### 11.5 Acceptance additions

Add the following cases to the acceptance matrix:

| ID | Scenario | Required result |
|---|---|---|
| INV-029 | Observation references a known commodity profile and version | Preserve exact profile/version and source provenance; do not infer additional attributes |
| INV-030 | Commodity classification is unknown or ambiguous | Keep profile UNKNOWN/unassigned; preserve source wording; do not guess from product name |
| INV-031 | Specialist pack adds sector-specific fields | Store/validate them in a versioned namespace without changing core field semantics |
| INV-032 | Specialist pack version is unavailable or incompatible | Mark dependent interpretation UNKNOWN/unsupported; do not silently fall back to another version |
| INV-033 | Protocol is a contract term, provider procedure or regulation | Preserve its correct rule class, parties/provider/jurisdiction and effective scope; do not universalize it |
| INV-034 | Specialist protocol is superseded | Preserve historical version and effective dates; use the applicable version for the relevant as-of date |
| INV-035 | Core record is read without its optional specialist pack | Generic facts remain readable; sector-specific conclusions remain UNKNOWN/not assessed |
| INV-036 | Unknown extension attribute is received | Preserve provenance as untrusted/unvalidated data or route for review; do not execute it or silently treat it as canonical |

## 12. Architectural alignment and boundaries

This extension model aligns to existing architecture homes: AD-018 (knowledge/intelligence and sourced rules), AD-023 (product/service portfolio and classifications), AD-024 (procurement/sourcing/supply chain), AD-025 (inventory/warehouse/assets), AD-026 (manufacturing/production/quality), AD-027 (logistics/transport/distribution), AD-028 (international trade/customs), AD-056 (regulatory compliance/certification/market access), AD-057 (traceability/provenance/chain of custody), and AD-066 (Company Factory configuration).

The Group Core provides reusable semantics and engines; specialist packs provide versioned domain knowledge and extensions; Company Factory selects only the packs/capabilities relevant to a company's approved operating model. A pack's existence in the Group catalogue does not activate it for a Company, confer permissions, create a legal obligation, or authorize an external action.

No new department, architecture ID, implementation phase, product master, provider integration, schema/API/runtime change, production activation or external commitment is authorized by this document. Existing W0-W7 and TIA production gates remain unchanged.
