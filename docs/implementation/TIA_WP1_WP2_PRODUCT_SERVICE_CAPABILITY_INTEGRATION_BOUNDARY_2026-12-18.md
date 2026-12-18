# TIA WP-1 / WP-2 Product-Service Identity and Counterparty Capability Integration Boundary

**Date:** 2026-12-18  
**Work items:** WP-1 Product/Service Reference; WP-2 Counterparty Capability Network  
**Status:** DOCUMENTATION-ONLY INTEGRATION RECONCILIATION — PRELIMINARY DOMAIN REFERENCE; NOT AN APPROVED RUNTIME CONTRACT  
**Inputs:** `TIA_PRODUCT_SERVICE_SOURCE_TO_CONTRACT_RECONCILIATION_2026-12-16.md`; `TIA_COUNTERPARTY_CAPABILITY_SOURCE_AUDIT_2026-12-16.md`; WP-2 preliminary domain reference (2026-12-18); CAP-001–CAP-024 traceability register; current TIA company, request, offer, evidence and verification source.

## 1. Purpose and disposition

This note defines the conceptual boundary between WP-1 product/service identity and WP-2 counterparty capability. It is intended to prevent duplicate masters, circular ownership and false inference when the two work packages are later integrated.

**Disposition:** the two proposals are semantically compatible if WP-1 owns the identity of a referenced product/service and WP-2 owns sourced, scoped claims about what a particular counterparty says it can provide or perform. A WP-2 capability claim may optionally reference a resolved WP-1 identity. It must remain valid as an unresolved, source-worded claim when no such identity is resolved.

This is documentation-only. It does not approve runtime classes, fields, schema, migration, API, repository, permission, matcher, ranking, external transfer or production behavior. W1/#521 remains OPEN / BLOCKING WP-2.

## 2. Bounded repository facts

The inspected WP-1 reconciliation states that:
- `ProductServiceIdentity` is a conceptual proposal, not a current TIA runtime model found in the bounded source search.
- Current `TradeRequest / ProductRequirements` preserves request-local product wording and requirements.
- Current `Offer / OfferQualitySpec` preserves supplier quote terms and quality strings as offer snapshots.
- Product/service identity does not itself assert capability, stock, availability, classification, certification or legal status.

The inspected WP-2 source audit and current models establish:
- `CounterpartyProfile` is the existing scoped counterparty identity parent; its roles are participation labels.
- No typed/versioned capability assertion runtime model was found in the inspected TIA source.
- `EvidenceItem`, `ClaimAssessment` and `VerificationCheck` are existing provenance/review primitives with their own subject and claim semantics.
- A website statement is evidence of what the source stated, not proof of live operations, capacity, ownership or authority.

These are bounded source findings, not claims about external systems or deployed production state.

## 3. Ownership boundary

| Concept | Conceptual owner | What it means | What it must not absorb |
|---|---|---|---|
| Product/service identity | WP-1 | The referenced product, commodity, service or service category, within an approved scope and identity lifecycle. | A supplier's ability, route, site, fleet, capacity, availability, stock, quote or legal authority. |
| Request requirement snapshot | WP-1 / TradeRequest | What a buyer/request source asked for, preserving original wording and request history. | Canonical identity resolution where unresolved; supplier capability or offer facts. |
| Offer and OfferQualitySpec snapshot | Existing Offer domain | What a counterparty quoted, including original quantity, price, quality wording, terms and validity. | Proof of capacity, stock, service availability, product conformity or fulfilment guarantee. |
| Counterparty identity and role | Existing CounterpartyProfile | Which external party is represented in the TIA registry and its recorded participation roles. | Product identity or a capability assertion inferred from role/status. |
| Capability assertion and dimensions | WP-2 proposal, attached to CounterpartyProfile | A sourced, conditional, scoped and time-bounded claim about what the counterparty says it can provide or perform. | Product master, identity resolution, offer, stock ledger, availability guarantee, ownership or legal authority. |
| Evidence and assessment | Existing evidence/verification primitives, subject to fit | Provenance and review of the exact source claim and subject. | A second evidence store or automatic legal/physical verification. |

The ownership split is conceptual and subject to the authorities and gates recorded in the source documents. It does not designate a new approved system of record or runtime service.

## 4. Optional reference contract

If later approved, a capability assertion may carry an optional reference to a WP-1 ProductServiceIdentity and, where relevant and resolved, a specification reference. The following rules apply:

1. **Optional means genuinely optional.** A missing, ambiguous or unresolved product/service identity must not block recording the source's capability wording and evidence.
2. **Preserve source language.** Keep the exact source phrase and its provenance. A canonical WP-1 label must not replace or rewrite the source observation.
3. **Reference is not proof.** Linking a capability claim to a ProductServiceIdentity does not prove the counterparty can supply or perform it, and does not verify the referenced product's conformity.
4. **No forced identity resolution.** Similar names, category text, aliases or model-generated matching are not sufficient to resolve identity or merge identities. Ambiguous matches remain unresolved for review under WP-1's identity/alias decisions.
5. **Specification is not a lot certificate.** A specification reference does not establish a particular lot's test result, physical inspection, certification or regulatory approval.
6. **No reverse promotion.** A WP-2 capability claim must not create, rename, classify, merge or promote a WP-1 product/service identity. WP-1 identity decisions remain with the WP-1 owner/steward process.
7. **No circular dependency.** ProductServiceIdentity must not require a counterparty capability to exist. CounterpartyProfile must not depend on a ProductServiceIdentity to exist. The optional reference is from the capability claim to the resolved product/service identity; each domain remains independently meaningful.
8. **Exact scope remains mandatory.** Any reference resolution and access must preserve the relevant Group/Company/Business boundary. A shared identity or cross-Business reference cannot be inferred from a matching name.

Candidate field names, API shapes, foreign-key direction at implementation level and persistence design are deliberately not specified or approved here.

## 5. Keep adjacent commercial meanings separate

The integrated design must preserve the following distinctions:

- **Product/service identity ≠ counterparty capability.** One identity may be referenced by multiple counterparties' separate claims; the claims do not become properties of the product identity.
- **Capability ≠ role.** BUYER, SUPPLIER, MANUFACTURER, EXPORTER, IMPORTER, DISTRIBUTOR or LOGISTICS_PROVIDER does not by itself establish a particular product, service, route, facility or capacity.
- **Capability ≠ availability.** A capability claim does not show that the counterparty can accept a specific job at a particular time.
- **Capability/capacity ≠ stock.** Stock quantity, owner, custodian, location and observation time remain in the separately governed inventory boundary.
- **Capability ≠ Offer.** A quote remains an Offer snapshot; its quantity or price must not be used as proof of capacity or stock.
- **Identity/specification ≠ classification/legal conclusion.** Taxonomy authority, HS/customs, licensing, certification, market eligibility and jurisdictional interpretation remain separately governed and specialist-reviewed.
- **Subcontractor relationship ≠ ownership/control/agency.** Resources or services of another party are not attributed to the profile owner without evidence; legal effect remains D05-reviewed.

## 6. Evidence and assessment linkage

Use the existing evidence and review primitives only when their subject and claim semantics fit. A future capability-specific assessment must identify the exact capability assertion and dimension being reviewed, and must retain the evidence references and scope needed to support that assessment.

Do not:
- repurpose a product identity assessment as proof of counterparty capability;
- treat a counterparty profile verification as verification of every capability;
- treat a capability assessment as product conformity or legal eligibility;
- collapse source publication, observation, collection, effective and review times;
- overwrite conflicting claims or silently prefer the newest/favorable source;
- invent a freshness TTL, source hierarchy, confidence threshold, UOM conversion or category mapping.

Where product/service identity is unresolved, the evidence remains attached to the source-worded capability claim and its actual subject. No unsupported product identity should be fabricated merely to satisfy a relationship.

## 7. Integration acceptance cases to add to the existing CAP/PS suites

These are integration-specific acceptance expectations, not new CAP IDs and not passed tests.

| Case | Required behavior | Existing traceability |
|---|---|---|
| INT-01 — unresolved identity | Record a sourced capability claim with exact source wording when no ProductServiceIdentity is resolved; preserve UNKNOWN/unresolved state and evidence. | CAP-001, CAP-003, CAP-019; WP-1 PS-003/PS-004/PS-009 |
| INT-02 — resolved optional reference | A capability claim may reference a resolved product/service identity without changing the counterparty profile or product identity. | CAP-001, CAP-009; WP-1 PS-001/PS-002 |
| INT-03 — ambiguous alias | Ambiguous source wording does not auto-resolve or merge product identities; capability claim remains independently readable and reviewable. | CAP-019; WP-1 PS-003/PS-004/PS-017 |
| INT-04 — multi-counterparty claims | Multiple counterparties may make distinct, conflicting or differently scoped claims about the same product/service identity; no capability is promoted onto the identity itself. | CAP-004, CAP-006, CAP-008, CAP-017; WP-1 PS-011 |
| INT-05 — request/offer snapshots | Adding or changing a product/service reference does not rewrite historical TradeRequest/ProductRequirements or Offer/OfferQualitySpec wording, values or evidence. | CAP-011, CAP-012; WP-1 PS-007/PS-009/PS-010 |
| INT-06 — specification boundary | A capability reference to a specification revision does not imply lot conformity, laboratory result, certificate or regulatory approval. | CAP-024; WP-1 PS-007/PS-008/PS-013 |
| INT-07 — scope isolation | Product/service reference resolution and capability reads cannot create implicit cross-Business sharing or inherited visibility. | CAP-016; WP-1 PS-015 |
| INT-08 — no circular creation | Product/service identity can exist without capability; capability can be retained unresolved without product/service identity. Neither domain auto-creates or promotes the other. | CAP-001, CAP-019, CAP-022; WP-1 PS-018 |
| INT-09 — independent lifecycle | Superseding a capability claim does not supersede the product identity; replacing/merging a product identity does not erase historical capability claims or source wording. | CAP-017, CAP-022; WP-1 PS-014/PS-016 |

These cases must be incorporated into integrated acceptance planning only after the relevant domain decisions and technical contracts are approved. CAP-001–CAP-024 and PS-001–PS-018 remain acceptance inputs, not passed tests.

## 8. Decision ownership and unresolved dependencies

| Decision area | Authority indicated by existing source records | Stop condition |
|---|---|---|
| Product/service identity, vocabulary, alias/merge and specification semantics | EMP-001; D03 for source appraisal | No forced mapping, taxonomy or identity merge. |
| Capability categories, minimum dimensions and commercial meaning | EMP-001; D03 for source evidence; D05 for regulated/legal semantics | No final capability vocabulary or required-field contract. |
| Source suitability, corroboration and freshness/recheck | D03 with EMP-001; D05 for legal validity periods | Claims remain sourced/unverified or UNKNOWN where rules are open. |
| Classification, purpose, audience, retention, legal hold and transfer | D05 and accountable Data Owner | No classification or transfer permission inferred. |
| Financial interpretation of price/capacity comparisons | D06 where applicable, with EMP-001 | No financial conversion, cost or commercial conclusion inferred. |
| Technical schema, reference integrity, exact-scope authorization, audit and persistence | D02/Foundation under accepted W1 contracts | W1/#521 OPEN/BLOCKING; no runtime write/API/Agent access. |
| Persistence composition and cross-store consistency | D02 / TIA runtime owners | DB2-L/#1358 remains OPEN. |
| Production release | Owner / programme authorities | #455 and W7 gates remain unchanged. |

## 9. Explicit exclusions and status

This note does not:
- implement ProductServiceIdentity or CounterpartyCapability runtime models;
- define database tables, migrations, APIs, repository methods, permission names or Agent tools;
- create product, counterparty, evidence, stock, offer, legal-entity or opportunity masters;
- approve taxonomy, source hierarchy, classification, retention, freshness, UOM conversion or external transfer;
- authorize matching, ranking, outreach, RFQ, procurement, provider use, commercial commitment or production release.

**Status:** integration semantics documented for review only. Owner Choice 1 remains a preliminary WP-2 semantic reference, not runtime authorization. W1/#521 remains OPEN / BLOCKING WP-2. CAP-001–CAP-024 and PS-001–PS-018 remain NOT PASSED / NOT ACCEPTED. No tests were executed for this documentation-only increment.
