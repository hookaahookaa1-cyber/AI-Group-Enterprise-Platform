# TIA Product/Service Reference — Source-to-Contract Reconciliation

> **Current-state correction (2026-12-25):** This source review predates `DEC-TIA-WP1-PRODUCT-REFERENCE-001` and the merged pure Product/Service reference model in `src/tia/products/models.py`. ProductServiceIdentity, alias, classification and specification records now exist as non-persistent types. Taxonomy authority, shared-vs-TIA namespace, persistence, API, authorization and production use remain unresolved/gated. Keep this document as historical source evidence, not as a current claim that no pure model exists.


**Date:** 2026-12-16  
**Work item:** Issue #1053, WP-1  
**Status:** HISTORICAL DESIGN RECONCILIATION (2026-12-16) — SUPERSEDED IN PART BY WP-1 PURE-DOMAIN DECISION; NOT A RUNTIME CONTRACT  
**Reviewed baseline:** `main` at `c4c258bdf61c09d95e6fc7391fafd5ebd99d325a`  
**Inputs:** Product/Service proposal (2026-12-09); Commercial Domain Source-to-Code Review (2026-12-09); Commercial Domain Implementation Package Map (2026-12-09); DEC-TIA-DATA-002 ownership register; TIA Data Classification Working Matrix; current TIA request, offer, evidence and verification models.

## 1. Purpose and disposition

This note reconciles WP-1's proposed Product/Service reference semantics with the current repository models and approved ownership boundaries. It is a documentation-only design increment. It does not approve a schema, Python API, migration, permission, classification, taxonomy authority, runtime service or production use.

**Disposition:** the conceptual model is internally compatible with the existing TIA request, offer and evidence records if implemented additively and with optional references. Implementation remains blocked on the explicit decisions in §8 and the existing W0/W1/W7 gates. No code change is proposed in this increment.

## 2. Current-main source facts

The following are facts observed in the current source files, not assumptions about a deployed production database:

| Existing source | Current semantics | Gap relevant to WP-1 |
|---|---|---|
| `src/tia/requests/models.py` — `ProductRequirements` | Immutable nested request value: `product_name`, optional `grade_or_intended_use`, four optional Decimal pilot thresholds (`epa_dha_min_pct`, `ffa_max_pct`, `volatile_moisture_max_pct`, `insoluble_impurities_max_pct`) and `other_requirements`. | No stable product/service identity, taxonomy assertion/version, alias, reusable specification revision or per-attribute evidence reference. |
| `TradeRequest` | Exact Foundation scope, request version/status, product requirements, target countries and trade/geography/quantity fields. | Product requirements remain request-local snapshots; no canonical Product/Service reference is present. |
| `src/tia/offers/models.py` — `OfferQualitySpec` | Immutable offer-level `key`, `value`, `unit` strings. | No link to a reusable product/specification definition, method/basis, taxonomy or attribute-level evidence. |
| `Offer` | Request/counterparty/scope, source quotation, quote time, price/currency, quantity range, Incoterm, delivery port, quality specs, source evidence IDs, version/status and other terms. | Supplier quotation and its quality terms are already distinct from a reusable product reference; later master changes must not rewrite the offer snapshot. |
| `src/tia/evidence/models.py` — `EvidenceItem` / `ClaimAssessment` | Scoped source URL/name, collection time, observation, polarity, optional publication time/context; claim assessment with evidence IDs, classification, rationale, assessor and time. | Reusable evidence/assessment primitives exist; WP-1 must reference them, not create another evidence repository. |
| `src/tia/verification/models.py` — `VerificationCheck` | Scoped counterparty criterion/outcome with evidence and reviewer details; model explicitly disclaims automatic legal/eligibility conclusions. | It is not a product certificate, physical inspection, laboratory result or product-conformity master. |

The current models establish exact Group/Business scope at the relevant request/offer/evidence records. The existence of these reference models alone does not prove complete production persistence, end-to-end authorization, or accepted operational data governance.

A targeted current-main code search found the proposed terms `ProductServiceIdentity` and `SpecificationRevision` in design documentation, but did not surface a TIA runtime model implementation. This is bounded repository evidence, not a claim about systems outside the inspected repository.

## 3. Semantic contract reconciliation

The design proposal's four principal record responsibilities should remain distinct. The names below are conceptual names from the proposal, not approved Python classes or table names.

### 3.1 ProductServiceIdentity — identity only

One stable identity for a TIA-referenced product, commodity, service or service category, with:
- immutable internal identifier;
- exact Group/Company/Business scope;
- canonical display name while retaining observed/source wording;
- typed kind, with the proposed PRODUCT / COMMODITY / SERVICE values subject to the vocabulary decision;
- optional parent/category reference only where an approved taxonomy supports it;
- explicit lifecycle state and audited replacement/merge/split history;
- creator/source provenance and timestamps.

Identity does not assert equivalence, quality, classification, certification, legal status, stock or capability. Same or similar names do not justify identity merge. Internal IDs are not manufacturer part numbers, GTINs, CAS numbers, HS codes or other external identifiers.

### 3.2 ProductServiceClassification — an assertion about identity

Keep classification separate from identity. A classification assertion needs the taxonomy identifier and version, code/path/label, source/evidence, applicable/effective period, assessment state and assessor/review metadata where available.

The taxonomy authority, accepted vocabularies and code namespaces are unresolved. Until an approved taxonomy/source and assessment process exist, classification remains UNKNOWN and source wording is preserved. Model-generated or text-matched codes are not accepted classifications.

### 3.3 ProductServiceAlias — observed alternate wording

An alias is a source-linked observation, not a synonym guarantee. Preserve exact alias text, source/system and locale only when known, linked identity, evidence and observed/valid times, and the match/review state.

Ambiguous alias matches remain ambiguous. An alias that matches more than one identity must not silently resolve or merge those identities.

### 3.4 SpecificationRevision — versioned attributes

A specification revision belongs to one ProductServiceIdentity and has a stable specification identity/revision, distinct grade/form/intended-use semantics, and relevant attributes with typed values, units, method/basis where known, source/evidence per material attribute, effective/superseded times and review state.

The model must preserve the difference between UNKNOWN, NOT_PROVIDED and NOT_APPLICABLE where the governing domain semantics require it. Do not invent required/optional rules, attribute vocabulary, measurement methods, UOM conversions or comparability thresholds.

A specification revision is not a lot certificate, laboratory result, physical inspection, regulatory approval or verified product conformity. Those remain separate source/evidence/verification records.

### 3.5 Service identity versus operational capability

A service identity may describe a service category. It must not become a container for a counterparty's routes, sites, fleet, capacity, availability, operating limits or partner relationships. Those belong to WP-2 capability assertions attached to the existing `CounterpartyProfile`, optionally referencing the service identity where resolved.

Do not introduce a second service-provider/counterparty master or a duplicate operational capability store under WP-1.

## 4. Compatibility contract with current TIA records

The first runtime slice, if later authorized, should attach optional references and preserve all existing snapshots.

| Existing record | Candidate additive relationship | Required compatibility behavior |
|---|---|---|
| `TradeRequest / ProductRequirements` | Optional ProductServiceIdentity reference and optional SpecificationRevision reference when resolved. | Keep exact original `product_name`, grade/intended-use and request attributes. Legacy and unresolved requests remain valid without a reference. Do not replace request wording with a canonical label. |
| `Offer / OfferQualitySpec` | Optional ProductServiceIdentity / SpecificationRevision reference where the supplier quote can be mapped. | Preserve original key/value/unit and source evidence. A later reference/specification revision must not rewrite the quote snapshot or turn the quote into proof of capability, stock or conformity. |
| `EvidenceItem / ClaimAssessment` | References from identity, alias, classification and specification claims to existing evidence/assessment IDs. | Keep source provenance in the existing TIA evidence registry / approved D03 source contracts. Do not duplicate source or evidence records. |
| Product/service claims from manufacturer or buyer | Separate evidence-backed assertions, potentially conflicting. | Preserve both source statements and their assessment/conflict state; do not silently choose one or overwrite the request/offer snapshot. |
| D07 opportunity | Reference only through the separately governed D07/TIA link and exact-scope contract. | No new opportunity record or duplicated product master in D07. |

Candidate field names such as `product_service_id` and `specification_revision_id` are illustrative only. No field names or API payloads are approved by this note.

### Migration and backfill boundary

- Additive optional references are the compatibility target; no destructive conversion of `ProductRequirements` or `OfferQualitySpec`.
- Existing rows with unresolved or ambiguous text remain unlinked with original text intact.
- Backfill only deterministic, reviewed mappings with a recorded evidence/reconciliation trail.
- A migration proposal must include backup/restore, rollback, idempotent retry, reference integrity, historical snapshot tests and a report of unresolved rows before any schema change.
- Do not create a migration in this work item: taxonomy, identity resolution and classification decisions remain open, and W1 technical contracts remain controlling.

## 5. Ownership, SoR and evidence boundaries

The approved DEC-TIA-DATA-002 register establishes the following department-role assignments:

| Responsibility | Approved assignment | Boundary |
|---|---|---|
| Product identity, taxonomy and commercial specifications — Data Owner | EMP-001, temporary TIA Operating Business Owner / commercial Data Owner | Accountable for TIA commercial meaning and use within the Owner's reserved-authority boundary. |
| Source provenance and technical-source appraisal — Data Steward | D03 | Appraises sources and evidence; does not own the underlying commercial decision or legal interpretation. |
| Regulatory/legal interpretation fields — specialist steward | D05 | Owns legal/regulatory interpretation within its mandate; not replaced by AI-derived conclusions. |
| Technical Data Custodian | D02 | Schema, storage, access enforcement, integrity and technical lifecycle only under accepted W1 contracts. |
| Internal product/specification SoR boundary | TIA product/specification records, as named by DEC-TIA-DATA-002 | External source issuer remains authoritative for the statement it originates; a TIA digital record does not prove physical inspection. |

The TIA Data Classification Working Matrix remains a working draft: product identity, taxonomy and commercial specification fields are UNASSESSED; no TIA-wide class, audience, transfer permission or retention period may be inferred. D04's knowledge taxonomy is not a universal TIA classification scheme.

This ownership baseline does not create runtime permission, API access, cross-Business reuse, provider access or external transfer authority.

## 6. Acceptance contract retained from the proposal

The following proposal scenarios remain the acceptance baseline; this reconciliation does not mark them as passed:

| Scenario | Required assertion |
|---|---|
| PS-001 / PS-002 | Stable identity in exact scope; same name in separate Businesses does not imply shared identity. |
| PS-003 / PS-004 | Alias retains source/evidence; ambiguous matches remain unresolved for review. |
| PS-005 / PS-006 | Classification is separately versioned/evidenced; unsupported or absent classification remains UNKNOWN. |
| PS-007 | New specification revision does not mutate historical request/offer snapshots. |
| PS-008 | Comparison is rejected or withheld when grade/form/use/method/UOM are not demonstrably compatible. |
| PS-009 / PS-010 | Legacy request and offer snapshots remain valid without resolved identity; original offer quality terms remain intact. |
| PS-011 | Conflicting buyer/manufacturer claims remain separately attributable and reviewable. |
| PS-012 | No conversion without an approved UOM catalogue and conversion rule. |
| PS-013 | No inferred HS/customs, licensing, certification or market-access conclusion. |
| PS-014 | Deprecation/merge/replacement preserves historical references and explicit lineage. |
| PS-015 | Cross-Business access is denied unless a separate exact-purpose/scope contract is accepted. |
| PS-016 | Evidence invalidation/staleness retains history and follows an approved review policy; no universal TTL is invented. |
| PS-017 | Ambiguous legacy migration rows remain unlinked and are reported for reconciliation. |
| PS-018 | Duplicate create/retry is idempotent; conflicting identifier reuse is rejected. |

Before production acceptance, tests must cover model validation, repository scope, migration and rollback, reference integrity, version history, evidence lineage, API authorization, audit failure behavior and end-to-end compatibility. Unit tests alone are insufficient.

## 7. Implementation sequence if and when dependencies are accepted

1. Resolve the decision items in §8 and record the relevant Owner / specialist decisions in their authoritative registers.
2. Confirm exact field-level ownership, SoR, classification, permitted purpose, retention and W1 access/audit contracts with the responsible owners.
3. Approve the semantic contract and API/repository boundary; keep identity, classification, alias and specification revision responsibilities separate.
4. Add a model-only or contract-only increment with validation tests, without migrating legacy records or enabling external data.
5. Add additive optional references to requests/offers with historical snapshot tests.
6. Prepare and review migration/backfill/rollback as a separate gated increment; unresolved legacy text remains unlinked.
7. Only after applicable W0/W1/W7 and authorization dependencies are accepted, consider scoped service/API integration. This issue does not move TIA runtime ahead of W7.

## 8. Decisions still OPEN — do not infer

| Decision | Authority / contributor indicated by current sources | Why implementation must wait |
|---|---|---|
| Taxonomy authority and approved sources by product/service category | Owner / EMP-001 with D03 source appraisal; D05 for legal/regulatory fields as applicable | No source or steward for a global or category taxonomy has been selected. |
| Shared versus separate product/service identifier namespaces | Owner / EMP-001 | The proposal explicitly leaves the namespace decision open. |
| Product/commodity/service kind vocabulary and category/parent semantics | Owner / EMP-001; D03 contributes source semantics | Candidate values are proposed, not approved controlled vocabulary. |
| External identifier namespaces and authority by category/jurisdiction | Owner / EMP-001 with D03; D05 for legal/regulatory interpretation | Manufacturer IDs, GTIN, CAS, HS and other codes are not interchangeable or universally authoritative. |
| Attribute vocabulary, test methods, basis and comparability rules | EMP-001 with D03 technical-source appraisal; relevant specialist input | Same key/name does not establish comparable technical meaning. |
| UOM catalogue, conversion authority, precision and rounding | Owner / EMP-001 with D06 where commercial/financial units intersect; D02 technical implementation after approval | No approved catalogue or conversion rule is established. |
| Identity merge/split, alias conflict and review authority | Owner / EMP-001; D03 evidence appraisal | Must not auto-merge based on name similarity. |
| Field-level classification, permitted purpose, audience, retention/legal hold and transfer | D05 policy owner with EMP-001 domain owner; D02 enforcement | Working matrix is UNASSESSED and creates no permission. |
| Exact API, repository, audit and W1 authorization contract | D02 under accepted W1 contracts | W1 remains OPEN / BLOCKING W2; no API permission is granted here. |
| Group-level shared catalogue versus TIA-scoped references | Owner / relevant Group domain authority | Current proposal assumes TIA-scoped records; no Group-wide read/reuse is granted. |

## 9. Explicit exclusions and phase status

This note does not:
- implement WP-1 runtime models, repositories, migrations, APIs or UI;
- implement WP-2 counterparty capabilities, WP-3 capability-led intake, WP-4 commercial rights/remuneration or WP-5 full traceability;
- select a taxonomy, provider, classification or UOM authority;
- infer HS/customs codes, licensing, certification, market access, physical conformity, stock, capacity or availability;
- create a parallel product, counterparty, evidence, legal-entity, contract or opportunity master;
- change permissions, retention, external transfer, provider usage, outreach, procurement, commercial authority or production behavior.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; TIA commercial runtime remains sequenced after accepted W7. No phase gate is closed by this documentation increment.

## 10. Conclusion

WP-1 has a coherent additive conceptual path: stable scoped identity, separate classification assertions and aliases, versioned specifications, and optional links from existing request/offer snapshots to those references. Existing TIA evidence records remain the provenance/assessment backbone. The main blockers are governance decisions—not a reason to invent a taxonomy or rush a schema.

The next implementation-ready artifact should be the Owner/D03/D05/D02 decision record for the open items above. Until then, this package remains design-only.
