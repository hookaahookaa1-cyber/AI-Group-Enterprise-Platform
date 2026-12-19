# TIA WP-1 Product/Service Reference — Decision Options and Recommended Defaults

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-1  
**Status:** DECISION SUPPORT — RECOMMENDATIONS ONLY; NOT AN APPROVED CONTRACT  
**Baseline:** `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Inputs:** `TIA_PRODUCT_SERVICE_SOURCE_TO_CONTRACT_RECONCILIATION_2026-12-16.md`; `TIA_PRODUCT_SERVICE_REFERENCE_CAPABILITY_PROPOSAL_2026-12-09.md`; `TIA_DATA_DOMAIN_OWNERSHIP_REGISTER.md`; `TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md`; current request, offer, company and evidence models.

## 1. Purpose and limits

The WP-1 source-to-contract reconciliation established that an additive Product/Service reference capability can coexist with current TIA request and offer snapshots. Its remaining blockers are decisions about taxonomy authority, identifiers, category semantics, specification vocabularies, units, classification and field governance.

This note turns those open questions into bounded options and recommended defaults for the accountable decision-makers. It does **not** make those decisions, appoint a taxonomy authority, approve a controlled vocabulary, select an external taxonomy/provider, authorize runtime models or migrations, or change W0/W1/W7 sequencing.

The recommendations below are design proposals for review by EMP-001 and the relevant stewards. A recommendation is not an approval and must not be implemented as if it were one.

## 2. Current source baseline

The inspected current-main source establishes:

- `ProductRequirements` is a frozen nested value on `TradeRequest`; it contains product name, optional grade/intended use, four optional pilot quality thresholds and free-text other requirements.
- `OfferQualitySpec` is a frozen offer-level key/value/unit tuple. `Offer` preserves supplier quote terms, source evidence references, quantity range, Incoterm, delivery port, quality values and version/status.
- No TIA runtime Product/Service identity, taxonomy assertion, alias registry or reusable specification-revision model was found in the bounded source review.
- Existing `EvidenceItem` and `ClaimAssessment` records provide source/evidence and assessment primitives; WP-1 should reference them rather than create a duplicate evidence store.
- Existing request/offer/evidence records carry exact Business scope. That does not prove production persistence, cross-Business access authority or accepted W1 controls.

These are repository source facts, not claims about an external or deployed system.

## 3. Recommended decision options

### OD-02.1 — Product/Service reference ownership and SoR

**Options**

- A. Create a Group-wide shared product catalogue immediately.
- B. Create a TIA-scoped Product/Service reference capability, while preserving the option for a future governed Group reference authority.
- C. Continue with request/offer free text only.

**Recommended default: B — TIA-scoped reference capability.**

Reasoning: the current proposal and DEC-TIA-DATA-002 establish TIA commercial ownership and a TIA product/specification SoR boundary. No Group-wide shared catalogue read/reuse contract or Group taxonomy authority has been evidenced. A TIA-scoped reference removes repeated free-text identity without creating cross-company reuse or a second Group master.

**Decision authority:** EMP-001 as temporary TIA commercial Data Owner; Group Owner if the choice changes Group-wide ownership or shared-data boundaries.

### OD-02.2 — Internal identity namespace and kind

**Options**

- A. One opaque internal identifier namespace with an explicit typed kind.
- B. Separate internal identifier namespaces for product, commodity and service.
- C. Use external manufacturer, registry or industry codes as primary internal IDs.

**Recommended default: A — one opaque internal ID namespace with a mandatory kind discriminator, if EMP-001 accepts the proposed PRODUCT / COMMODITY / SERVICE vocabulary.**

The internal identifier is only a stable TIA reference. It is not an equivalence rule, external product code or classification. The kind vocabulary and parent/category semantics still require explicit approval. Option C is not recommended: external identifiers have different issuers, namespaces, jurisdictions and meanings and cannot be treated as interchangeable primary keys.

**Decision authority:** EMP-001. D03 supplies source-semantic advice; D05 reviews legal/regulatory code interpretation where applicable.

### OD-02.3 — Taxonomy and classification

**Options**

- A. Select one universal taxonomy for all products and services.
- B. Permit multiple named, versioned taxonomy/classification assertions appropriate to the category and jurisdiction.
- C. Infer a category/code from model output or name similarity.

**Recommended default: B — multiple versioned assertions, with no universal taxonomy assumed.**

Each assertion should identify taxonomy/issuer, version, code/path, source/evidence, jurisdiction or applicability where relevant, effective time and assessment state. Unsupported or absent classifications remain UNKNOWN. Preserve original source wording. A model-generated suggestion may be stored only as an unaccepted proposal if a later approved workflow permits it; it is not an accepted classification.

**Decision authority:** EMP-001 for TIA commercial use and category choices; D03 for source appraisal; D05 for legal/regulatory interpretation. No customs, HS, licensing, certification or market-access conclusion is made here.

### OD-02.4 — External identifiers

**Options**

- A. Treat familiar external codes as globally authoritative.
- B. Store identifiers as namespace-qualified, source-attributed claims.
- C. Omit external identifiers entirely.

**Recommended default: B.**

An external identifier should retain its namespace, issuer/source, jurisdiction or category applicability when known, observed value, evidence reference and relevant time. GTIN, CAS, manufacturer part numbers, HS codes and registry identifiers are not interchangeable. Unknown issuer or jurisdiction remains unknown; no identifier should be promoted to an internal identity without a reviewed resolution rule.

**Decision authority:** EMP-001 with D03; D05 for legal/regulatory interpretation.

### OD-02.5 — Alias, duplicate and identity resolution

**Options**

- A. Auto-merge on normalized-name or text similarity.
- B. Preserve source-linked aliases; keep collisions ambiguous; require reviewed merge/split decisions.
- C. Reject all aliases.

**Recommended default: B.**

Store observed alias text and source provenance separately from canonical display name. A match can support search but cannot alone establish equivalence. Conflicting aliases and one-to-many matches remain unresolved until an authorized reviewer records the resolution and its evidence. Merge/split must preserve reversible historical lineage.

**Decision authority:** EMP-001 for commercial identity resolution; D03 for source/evidence appraisal.

### OD-02.6 — Specification attributes and revisions

**Options**

- A. Mutate a single current specification in place.
- B. Create immutable revisions and preserve the request/offer snapshot used at each decision point.
- C. Keep only request-local and offer-local values indefinitely.

**Recommended default: B, with additive optional references.**

A specification revision should keep grade, form and intended use distinct; represent typed attributes with source unit and method/basis where known; and link material attributes to existing evidence/assessment records. Distinguish UNKNOWN, NOT_PROVIDED and NOT_APPLICABLE where the approved category semantics require it. New revisions must not rewrite historical request or supplier-offer snapshots.

This recommendation does not approve field names, requiredness, category vocabularies or a migration.

**Decision authority:** EMP-001 for commercial meaning; D03 for technical-source appraisal; relevant specialists for category-specific measurement methods.

### OD-02.7 — Units and conversion

**Options**

- A. Convert automatically using generic or model-inferred equivalence.
- B. Preserve source value/unit and permit conversion only through an approved unit catalogue and explicit conversion rule.
- C. Disallow all future conversions.

**Recommended default: B.**

Until an approved catalogue, authority, precision and rounding rules exist, preserve the original value and unit and do not compare or aggregate incompatible measures. D06 should review units that affect commercial or financial calculations; EMP-001 owns the commercial interpretation; D02 implements only an accepted rule.

**Decision authority:** EMP-001 with D06 where commercial/financial units intersect; D02 technical implementation after approval.

### OD-02.8 — Classification, audience, transfer and retention

**Options**

- A. Reuse D04's knowledge classification labels as universal TIA classes.
- B. Keep all Product/Service fields UNASSESSED until D05 approves TIA handling policy and the Data Owner decides purpose/audience.
- C. Treat public source material as unrestricted for every derived record.

**Recommended default: B.**

The current TIA Data Classification Working Matrix explicitly approves no TIA-wide class or field-level assignment. D04's taxonomy is scoped to its knowledge capability. Public availability of a source does not by itself approve storage, annotation, onward transfer or external disclosure. Retention, legal hold, destruction and transfer remain OPEN until the relevant authorities decide them.

**Decision authority:** D05 for classification/privacy/retention policy; EMP-001 for business purpose and audience; D03 for source terms/provenance; D02 for later technical enforcement.

## 4. Recommended semantic boundary

If the decisions above are accepted, keep these responsibilities separate:

1. **Identity:** what TIA is referring to; stable internal ID and exact Business scope.
2. **Alias:** what a source called it; exact source wording and provenance.
3. **Classification:** how a named taxonomy classifies it; taxonomy/version and evidence.
4. **Specification revision:** which technical/commercial attributes were in force for a particular request/offer/review.
5. **Evidence and assessment:** why a claim is supported, contradicted, stale or unresolved, using the existing evidence registry.
6. **Counterparty capability:** what a particular counterparty claims or demonstrates it can do; handled by WP-2, not embedded in the product specification.
7. **Legal/regulatory interpretation:** specialist D05 work; never inferred from identity or a digital specification record.

A product identity does not prove physical conformity, stock, title, availability, capacity, certification validity or market eligibility. A service identity does not prove that a particular counterparty can deliver that service.

## 5. Required acceptance evidence after decisions

Before a runtime implementation is considered, the accepted contract should require:

- exact-scope identity creation and cross-Business isolation;
- stable identity and explicit kind validation;
- alias provenance, ambiguity and reviewed merge/split history;
- taxonomy/version/source/evidence separation from identity;
- immutable specification revisions and historical request/offer snapshot preservation;
- no comparison or conversion across incompatible units, methods, grades, forms or intended uses;
- unknown classification remains UNKNOWN; no guessed HS/customs or regulatory eligibility;
- evidence references use existing TIA evidence/assessment records;
- duplicate/retry idempotency and conflicting identifier reuse rejection;
- migration dry-run, unresolved-row report, rollback and backup/restore evidence before any backfill;
- exact W1 authorization, audit acknowledgement/read-back, transaction and recovery acceptance before any write path;
- W7 sequencing and relevant phase acceptance before production use.

The existing PS-001–PS-018 scenarios remain the baseline. This note adds no passed test result.

## 6. Decision and dependency register

| Item | Recommended disposition | Required authority | Current status |
|---|---|---|---|
| TIA-scoped reference SoR | Option B | EMP-001 / Group Owner if Group boundary changes | OPEN |
| Internal ID namespace | Option A | EMP-001 | OPEN |
| Taxonomy/classification model | Option B | EMP-001, D03, D05 | OPEN |
| External identifier handling | Option B | EMP-001, D03, D05 as applicable | OPEN |
| Alias and merge/split | Option B | EMP-001, D03 | OPEN |
| Specification revisions | Option B | EMP-001, D03 and relevant specialists | OPEN |
| UOM conversion | Option B | EMP-001, D06, D02 after approval | OPEN |
| Field classification/retention/transfer | Option B | D05, EMP-001, D03, D02 | OPEN |
| W1 identity/access/audit/persistence | Existing #521 gate | D02 / Foundation and Owner-reserved authorities | OPEN / BLOCKING |
| W7 and production sequence | Existing project gate | Owner / programme authorities | NOT ACCEPTED |

## 7. Explicit non-authorizations

This decision-options note does not:

- approve any of the recommended options;
- appoint a permanent TIA Data Owner or taxonomy steward;
- select an external taxonomy, code provider, data source or unit-conversion service;
- create a Product/Service model, repository, API, migration, UI or Agent tool;
- change permissions, grants, classifications, retention, legal hold or transfer rules;
- authorize cross-Business reuse, external disclosure, paid usage, supplier contact, RFQ, outreach, procurement or binding commitments;
- establish product conformity, stock, title, capacity, availability, legal eligibility or regulatory clearance;
- close W0/W1/W7, accept W2–W7 or authorize TIA production.

**Disposition:** WP-1 has a decision-ready set of bounded options. The next valid step is an attributable decision by the named authority, followed by a separately accepted semantic contract and only then a gated implementation plan. W1/#521 remains OPEN / BLOCKING W2.


## 8. Current-main reconciliation — 2026-12-19

The bounded WP-1 progressive requirements correction merged as PR #1715 (`dc712e8ba3ba6873688b44df8746c39b83079b92`). It preserves field authority:
- `origin_countries` and `destination_country` remain on the canonical TradeRequest configuration; ProductRequirements cannot shadow them.
- `grade_or_intended_use`, `epa_dha_min_pct` and `ffa_max_pct` update their canonical typed ProductRequirements fields; legacy shadow values cannot satisfy qualification.
- Percentage values are parsed as Decimal and invalid/non-finite/out-of-range values fail closed; expected_version must be a true integer.

Exact-head TIA Operational Acceptance passed 83 tests with 1 warning; PostgreSQL Persistence Conformance passed 548 tests in 26.37s. The Final Enterprise Batch was skipped by workflow conditions.

This correction does not resolve WP-1 Product/Service reference taxonomy, identity/alias governance, controlled vocabulary, units/conversion, field classification, retention, or EMP-001 stewardship decisions. The recommendations in this document remain decision support only; PS-001–PS-018 are not passed and no Product/Service registry, API, migration, permission or runtime write path is authorized.
