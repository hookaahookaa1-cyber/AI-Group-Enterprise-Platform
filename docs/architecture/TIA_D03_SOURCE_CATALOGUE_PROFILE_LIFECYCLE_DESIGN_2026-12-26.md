# TIA / D03 Source Catalogue Profile Lifecycle Design — 2026-12-26

## Status

Architecture design for the next implementation increment. This document records the repository facts and the required boundary; it does not create source profiles, reviewer authority, source grants, retrieval permissions, or production activation.

## 1. Current verified repository state

- `src/group_operating_systems/research/source_catalogue.py` defines `ResearchSourceCatalogueProfile` as a descriptive projection bound to one exact D03 `ResearchSource` ID, version, Foundation scope, and canonical HTTPS domain.
- The profile contains jurisdictions, languages, commodity categories, source categories, source owner, coverage tags, metadata evidence references, profile version, reviewer identity/time, and review expiry.
- The module explicitly states that the projection is intentionally non-persistent until an authorized D03 lifecycle is designed.
- The profile tests currently exercise the value object and exact source binding; they do not demonstrate persistence, application-service creation/review, or an operational catalogue read.
- D03 already exposes approved source reads and approved `ResearchCoverageAssertion` reads. Those are separate contracts. A coverage assertion's geography/product/industry/evidence-category dimensions do not establish the profile's language, source-category, commodity taxonomy, source owner, or metadata-review fields.
- TIA's `D03BackedTIAResearchDeskInputsProvider` currently returns empty `catalogue_profiles` and `catalogue_sources`. It does not falsely promote coverage assertions into catalogue profiles.
- PR #2202 intentionally decoupled query discovery from catalogue coverage. A missing profile or source target must not suppress the declared country/role/language/source-category query frontier or hide search-result leads.

## 2. Ownership and data model

D03 / Group Research remains the system of record for:
- canonical `ResearchSource` identity and version;
- source-catalogue profile lifecycle and profile versions;
- metadata evidence references and review provenance;
- approved source-coverage assertions.

TIA consumes immutable, exact-scope read DTOs and owns:
- trade request interpretation and country-role frontier;
- product/request-specific relevance and query construction;
- discovery lead and commercial evaluation projections.

A profile is descriptive source metadata only. It must never imply:
- permission to retrieve the source website;
- permission to process source content with an external model;
- supplier identity, legal status, manufacturing capability, stock, or current offers;
- a production or commercial approval.

The profile must bind to the exact current D03 source version, exact Foundation scope and canonical source domain. A source-version change invalidates the old binding until a new profile version is reviewed.

## 3. Required D03 lifecycle before runtime population

The implementation must introduce an explicit D03-owned lifecycle rather than placing profile data in TIA or reading D03 repositories directly.

1. **Draft/proposed profile** — bounded metadata with exact source ID/version/scope/domain; no matching authority in TIA.
2. **Evidence binding** — every metadata evidence reference resolves to an exact D03 evidence record in the same scope and source lineage. The profile must retain evidence ID/version, not merely an opaque label, in the persisted contract.
3. **Review** — independent review of the metadata claims and their evidence, with actor, time, profile version, decision, and reason. A synthetic test identity is never real review.
4. **Approved-for-catalogue-use state** — permits descriptive matching in TIA only. It does not alter source policy, source status, retrieval grants, model-transfer authorization, or communication permissions.
5. **Expiry / supersession / rejection** — expired or superseded profiles remain inspectable but are excluded from eligible matching; they do not erase search leads or other country/source cells.

The lifecycle must be implemented through the D03 application service with exact trusted context, permission, Foundation scope, purpose, correlation ID, audit and bounded pagination. It must not expose repository or SQL access to TIA.

## 4. Read contract and TIA projection

The future D03 read operation should return a typed immutable profile DTO with:
- source ID and exact source version;
- profile ID/version and lifecycle status;
- exact Foundation scope and canonical domain;
- normalized jurisdiction, language, commodity-category and source-category identifiers;
- source owner and coverage tags;
- exact metadata evidence ID/version references;
- reviewer identity, reviewed timestamp and review-due timestamp;
- pinned query fingerprint, snapshot reference, ordering, pagination cursor and explicit COMPLETE / INCOMPLETE / DENIED / NOT_FOUND outcome.

The TIA adapter must reject:
- wrong source ID/version, scope or canonical domain;
- duplicate profile identities/versions;
- missing or mismatched evidence bindings;
- non-reviewed, rejected, expired or superseded profiles;
- records that escape the pinned read snapshot.

Partial pages should remain visible with explicit incompleteness; one source/profile failure must not suppress other sources or query cells.

## 5. Taxonomy and normalization requirements

The current profile object validates normalized tokens syntactically but does not itself establish that a jurisdiction, language, commodity category or source category is a valid canonical taxonomy member.

Before operational profile authoring, Group must provide versioned canonical identifiers for:
- country/jurisdiction (ISO 3166-1 alpha-2);
- language (BCP 47 or a documented canonical subset);
- commodity/product categories;
- source categories and coverage tags.

Profile records must bind taxonomy ID/version where applicable. Unknown taxonomy values remain unresolved metadata and must not be silently normalized into a different country, language, commodity or source category.

TIA's trusted request reference-data provider is a separate unresolved implementation seam. This catalogue lifecycle does not replace it.

## 6. Non-blocking discovery and operation-specific gates

- Search-provider authorization remains provider-level and separate from target-domain policy.
- Search results and company/source leads remain visible as lead-only even when no profile exists or a profile is unknown, expired, rejected, or incomplete.
- Profile eligibility may enrich source targeting and coverage reporting only. It must not gate the search query frontier.
- Automated target-site retrieval still requires the exact D03 source policy decision and retrieval grant for that source/version/scope/operation.
- External model processing still requires its separate D03 model-processing authorization.
- Supplier communications still require the separate AD-058 boundary.
- Keep planned, attempted, successful, partial, failed, completed-empty, and not-started query coverage visible, together with catalogue-profile coverage and reasons for gaps.

## 7. Implementation sequence

1. Define/persist the D03 profile record and exact metadata-evidence binding contract.
2. Add D03 application-service draft/read/review/approve/supersede operations with real authorization and audit semantics.
3. Add PostgreSQL and repository conformance, immutable versioning, scope isolation, pagination, expiry, and adversarial tests.
4. Add TIA read DTO/adapter and compose it into `D03BackedTIAResearchDeskInputsProvider`.
5. Add canonical versioned country/language/commodity/source taxonomies and the separate trusted TIA reference-data provider.
6. Run grouped D03 + TIA + PostgreSQL + adaptive-country + enterprise-batch checks.
7. Only then populate catalogue profiles through a properly authorized D03 lifecycle. Do not fabricate profiles from coverage assertions or test fixtures.

## 8. Acceptance criteria

- A valid current reviewed profile maps only to its exact D03 source version and scope.
- A changed source version makes the prior profile ineligible.
- Evidence references are exact, versioned, same-scope, and independently verifiable.
- Review and approval provenance is auditable and cannot be self-review.
- Expired/rejected/missing profiles reduce catalogue coverage but do not reduce query discovery or hide leads.
- Source retrieval, model processing, and supplier communication remain separate permissions.
- Partial D03 reads preserve available records and explicit incompleteness.
- No synthetic reviewer, test-only profile, or catalogue metadata is represented as production approval.
