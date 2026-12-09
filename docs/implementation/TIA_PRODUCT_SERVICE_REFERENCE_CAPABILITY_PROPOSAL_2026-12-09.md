# TIA Product & Service Reference Capability — Design Proposal

**Date:** 2026-12-09  
**Related work:** Issue #1053, package 1; PR #1194 source-to-code review; PR #1196 TIA–D07 linkage proposal  
**Status:** DESIGN PROPOSAL — NOT AN APPROVED RUNTIME CONTRACT  
**Baseline:** `main` at `846dc6e21af16486072f4a6319ce2efdab8342f1`

## 1. Purpose and boundary

Issue #1053 identifies that TIA currently stores product requirements inside `TradeRequest.product` and offer-specific quality fields in `OfferQualitySpec`, but the inspected TIA source has no canonical Product/Service reference model with stable identity and versioned taxonomy.

This proposal defines the smallest coherent TIA-owned reference capability needed to remove repeated free-text identity from future workflows while preserving original source statements and request/offer snapshots.

It does not authorize implementation, create a Group-wide product master, change AD ownership, select a taxonomy provider, decide customs/regulatory classifications, or close W0/W1/W7 gates.

## 2. Existing source and code facts

### Existing code

- `ProductRequirements` is an immutable nested value on `TradeRequest`. It currently stores `product_name`, `grade_or_intended_use`, four optional pilot quality thresholds and `other_requirements`.
- `OfferQualitySpec` is an immutable offer-level key/value/unit tuple.
- `Offer` stores the source quotation, quantity range, price/currency, Incoterm, delivery port, quality specifications, source evidence IDs and version/status.
- Neither model declares a stable Product/Service identity, taxonomy version, alias registry or reusable specification revision.
- Existing third-party inventory proposal explicitly avoids assuming a global product master and expects scope-aware product/specification references; this proposal must remain compatible with that boundary.

### Approved ownership boundary

DEC-TIA-DATA-002 assigns EMP-001 (temporary TIA Operating Business Owner / commercial Data Owner) accountability for Product identity, taxonomy and commercial specifications; D03 stewards source provenance and technical-source appraisal; D05 stewards only regulatory/legal interpretation fields; D02 is technical custodian.

The approved SoR boundary is TIA product/specification records with linked manufacturer, buyer and certificate sources. External source issuers remain authoritative for statements they originate. A digital record is not physical inspection or verification.

### Requirement traceability

Issue #1053 package 1 cites AD-023/024/056/057. Its acceptance asks for multi-product, specification revision, alias, UOM, grade/intended-use, source-lineage and migration tests. TR-BASE-046 requires classifications and matching rules to distinguish materially different grades, forms and intended uses.

## 3. Proposed record model (conceptual)

This section defines semantic responsibilities, not Python class names or a committed schema.

### 3.1 ProductServiceIdentity

A stable, scope-aware identity for a commercial product, commodity, service or service category that TIA needs to reference.

Minimum semantics:
- immutable identifier;
- exact Group/Company/Business scope;
- kind: PRODUCT, COMMODITY or SERVICE (controlled values require approval);
- canonical display name and preserved original/source names;
- optional parent/category reference where the taxonomy permits it;
- lifecycle state (for example active, deprecated, merged) with audited history;
- creator/source provenance and timestamps.

Identity does not imply that two similarly named goods/services are equivalent. Do not merge identities from text similarity alone.

### 3.2 ProductServiceClassification

A versioned, scope-aware classification assertion, separate from identity:
- taxonomy identifier and version;
- classification code/path and label;
- effective period and supersession;
- classification source and evidence reference;
- assessment state (unassessed, proposed, corroborated, accepted, rejected, conflicting, stale);
- assessor/reviewer and assessment time where applicable.

No taxonomy authority or global classification vocabulary is selected here. Unknown classification remains UNKNOWN; original source wording is retained. A model-generated guess is not an accepted classification.

### 3.3 ProductServiceAlias

A source-linked alternate name/code:
- alias text exactly as observed;
- alias type/source system where known;
- language/locale where evidenced;
- linked ProductServiceIdentity;
- source/evidence and observed/valid time;
- match state and reviewer.

Aliases aid retrieval; they do not establish equivalence without an accepted identity-resolution rule. Preserve ambiguous and conflicting aliases.

### 3.4 SpecificationRevision

A versioned set of technical/commercial attributes attached to one ProductServiceIdentity:
- stable specification ID and revision;
- grade, form, intended use and relevant attributes as distinct concepts;
- typed attribute key/value/unit and applicable method/basis where known;
- required/optional status only when a governing source defines it;
- source/evidence per material attribute;
- effective/superseded timestamps and review state;
- explicit unknown, not-applicable and not-provided distinctions where the domain requires them.

A specification revision is not a lot certificate, laboratory result, regulatory approval or physical inspection. Those remain separate evidence/verification records.

### 3.5 ServiceProfile (specialization)

Where the identity is a service, its profile may describe service category, geography, operating constraints, service terms or operational capability references. Do not overload ProductSpecification with logistics, inspection, insurance or other service operational capability. Those capabilities belong to the separate counterparty capability work package and should reference this service identity.

## 4. Relationships to existing TIA records

| Existing record | Proposed relationship | Compatibility rule |
|---|---|---|
| `TradeRequest` / `ProductRequirements` | Optional reference to ProductServiceIdentity and, when known, SpecificationRevision | Keep the original request wording and requirements snapshot; do not require a reference for legacy records or unresolved identity |
| `Offer` / `OfferQualitySpec` | Optional product/specification reference plus original offer-specific quality terms | Supplier quote remains the source of offer terms; do not overwrite offer snapshot with later master changes |
| `EvidenceItem` / `ClaimAssessment` | Evidence and assessment references for identity, classification, alias and specification claims | Source provenance stays in the evidence registry; no duplicate evidence store |
| Third-party stock observation proposal | Reference to ProductServiceIdentity/SpecificationRevision where resolved | Remains compatible with Business-local references; no global product/SKU assumption |
| D07 opportunity | Reference only where a governed D07/TIA link and exact-scope contract is approved | No new opportunity master and no product data duplication in D07 |

Reference attachment must be additive and optional initially. A later migration may backfill only deterministic, reviewed matches; unresolved rows remain unlinked with original text intact.

## 5. Identity, matching and versioning rules

1. Stable IDs are internal references, not external product codes.
2. Scope is exact and enforced; no cross-Business identity reuse is inferred.
3. Canonical name normalization may support search/deduplication but cannot by itself merge product identities.
4. Manufacturer part numbers, CAS numbers, HS codes, GTINs, registry codes or industry codes are typed identifiers only when source, namespace, jurisdiction and evidence are recorded. None is assumed universally available or authoritative for all categories.
5. A classification change creates a new assertion/version; it does not rewrite historical request or offer meaning.
6. A specification change creates a new revision. Existing requests/offers continue to point to the revision/snapshot used at their creation or review time.
7. Alias correction, identity merge/split, deprecation and replacement must be explicit audited actions with reversible history; no destructive rewrite.
8. If equivalence is uncertain, retain separate identities and create a review item rather than auto-merging.
9. UOM and conversion rules require an approved unit catalogue and conversion authority. Preserve source unit and value; do not convert on guessed equivalence.
10. Attribute comparability requires compatible key, unit, method, basis, grade/form and intended use. A same-name key is not enough.

## 6. Evidence and assessment semantics

For every material identity/classification/specification assertion, preserve:
- originating source/issuer and source reference;
- evidence item reference(s), where available;
- observed/published/collected times as distinct values when known;
- original source wording;
- assessment state, rationale, assessor and assessment time;
- conflicts, missing evidence and recheck trigger.

D03 stewards source appraisal and corroboration. EMP-001 remains accountable for TIA commercial meaning and use. D05 owns regulatory/legal interpretation fields and must not be replaced by an AI-derived conclusion. Physical attributes, capacity, certification validity and actual product conformity require their own evidence and verification process.

No universal confidence score, freshness TTL, acceptable-source hierarchy or classification threshold is set by this proposal.

## 7. Data ownership, classification and access

- **Data Owner:** EMP-001 — temporary TIA Operating Business Owner / commercial Data Owner.
- **Data Steward:** D03 for source provenance/technical-source appraisal; D05 only for regulatory/legal interpretation fields.
- **Data Custodian:** D02, subject to accepted W1 identity, access, audit and persistence contracts.
- **SoR:** TIA product/specification records for the internal reference; external source issuer remains authoritative for the fact it originates.
- Exact Group/Company/Business scope is mandatory. No cross-Business access, Group-wide reuse or shared catalog read is granted.
- Classification, permitted purpose, retention/legal-hold basis, field-level freshness and external transfer policy remain unresolved where not already explicitly approved. Do not infer a classification from D04's knowledge taxonomy.
- This proposal grants no API permission, agent tool, provider, production role or external data transfer.

## 8. Acceptance scenarios required before implementation

| ID | Scenario | Expected behavior |
|---|---|---|
| PS-001 | Create product/service identity in exact scope | Stable scoped ID; reject missing/ambiguous scope |
| PS-002 | Same name appears in two Businesses | Keep separate identities unless approved sharing rule exists |
| PS-003 | Add source alias | Preserve original alias, source and evidence; no automatic equivalence |
| PS-004 | Alias matches multiple identities | Retain ambiguity and require review |
| PS-005 | Add taxonomy assertion | Store taxonomy/version/source/evidence/state separately from identity |
| PS-006 | Classification unknown or unsupported | Preserve UNKNOWN and source wording; no guessed code |
| PS-007 | Revise specification | Create new revision; old request/offer snapshots remain unchanged |
| PS-008 | Compare two specifications | Reject unsupported comparison across grade/form/use/method/UOM |
| PS-009 | Request has no resolved identity | Accept legacy/free-text snapshot without fabricated reference |
| PS-010 | Offer contains quality key/value/unit | Preserve original offer terms and evidence; do not overwrite from master |
| PS-011 | Manufacturer source conflicts with buyer description | Retain both claims and conflict; require assessment |
| PS-012 | Unit conversion requested without approved rule | Preserve source value/unit; no conversion |
| PS-013 | Regulatory/customs classification is absent | Keep unknown; do not infer HS, licensing or market eligibility |
| PS-014 | Product/service identity is deprecated or merged | Preserve historical references and explicit replacement lineage |
| PS-015 | Cross-Business read attempted | Deny unless a separately accepted exact-purpose/scope contract permits it |
| PS-016 | Evidence is stale or invalidated | Retain history; mark assertion stale/under review as policy directs |
| PS-017 | Migration encounters ambiguous legacy text | Leave unlinked; preserve original record and report reconciliation item |
| PS-018 | Duplicate create/retry | Idempotent behavior; conflicting identifier reuse rejected |

Acceptance must cover model validation, repository scope, migrations/rollback, version history, reference integrity, evidence lineage, API authorization, audit failure behavior and end-to-end compatibility. Unit tests alone do not establish production readiness.

## 9. Decisions deliberately left open

1. Approved taxonomy sources and stewardship for each product/service category.
2. Whether product and service identities share one identifier namespace or use separate typed namespaces.
3. Category tree, multi-classification and parent/child semantics.
4. Identifier namespaces (GTIN, CAS, HS, manufacturer part number, etc.) and authoritative sources by jurisdiction/category.
5. Approved UOM catalogue, conversion authority and precision/rounding rules.
6. Attribute vocabulary, test methods and comparability rules by category.
7. Field-level classification, permitted purpose, retention and freshness/review triggers.
8. Merge/split approval authority and conflict-resolution workflow.
9. API/read model and exact W1 authorization/audit integration.
10. Whether any Group-level shared catalog is needed; this proposal assumes TIA-scoped records only.

## 10. Non-goals and phase controls

- No global Product/Service master, Company master, legal-entity master or duplicate evidence repository.
- No automatic HS/customs, regulatory, licensing, certification or market-access conclusion.
- No physical quality, stock, capacity, title or availability verification from digital identity records.
- No automatic UOM conversion without an approved catalogue/rule.
- No external taxonomy/provider activation, paid usage or external data transfer.
- No runtime code, schema, migration, API, permission, deployment or production changes.
- No new architecture ID, Agent, department or phase.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; TIA commercial runtime completion remains sequenced after W7.

## 11. Disposition

This proposal is a bounded design input for Issue #1053 package 1. It should be reconciled with the existing third-party inventory proposal and approved ownership/classification registers before any implementation. The next step after review is to settle the open vocabulary/SoR decisions and acceptance contract, then implement one additive, migration-safe slice only after its phase dependencies are accepted.
