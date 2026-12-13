# TIA / D03 — versioned source-coverage assertion contract proposal

**Date:** 2026-12-13  
**Parent:** Issue #1313; commercial-domain workstream #1053  
**Status:** BOUNDED CONTRACT PROPOSAL — no schema or runtime change authorized  
**Authority:** DEC-PROGRAM-001 and delegated D03/D02 technical design review  
**Basis:** `TIA_D03_RESEARCH_COVERAGE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`; existing D03 ResearchSource lifecycle and authorized read service

## 1. Decision boundary

D03 remains the sole system of record for ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding and ResearchReport. Any source-coverage assertion is D03-owned descriptive metadata subordinate to one exact immutable `source_id + source_version`. TIA consumes it only through the D03 application-service read boundary.

This proposal does not authorize a schema migration, source lifecycle change, source activation, live provider, paid use, external transfer, supplier outreach, legal conclusion or production composition. It is the Batch-B contract for review before Batch-C implementation.

A coverage assertion describes the subject matter a source can inform. It does not establish that the source is legally authoritative for a particular decision, that a supplier is qualified, that a certificate is valid, or that a transaction is eligible.

## 2. Ownership and identity

Each assertion is a separately versioned D03 child record with, at minimum:

- stable `coverage_assertion_id`;
- exact `source_id` and positive `source_version`;
- positive `assertion_version` and immutable assertion identity;
- exact Foundation Group/Company/Business `Scope`, equal to the source scope;
- one controlled dimension: `GEOGRAPHY`, `INDUSTRY`, `PRODUCT`, or `EVIDENCE_CATEGORY`;
- original source/reviewer wording (`claim_label`) preserved without rewriting;
- optional canonical reference and taxonomy identifier/version, only when an approved Group reference taxonomy exists;
- coverage period or effective interval where the source makes one explicit;
- observation/review timestamps and supporting D03 evidence references;
- known limitations and a bounded freshness classification;
- lifecycle state `DRAFT`, `REVIEWED`, `APPROVED`, or `REJECTED`, with authenticated creator and independent reviewer identity/time; Owner approval requirements remain subject to the existing D03 governance policy and must not be inferred from this proposal.

The parent source version is part of the identity. An assertion for source version N never silently applies to version N+1. A source metadata version change, locator/operator change, access-policy change, trust-tier change, or source re-review requires explicit reassessment and new assertions or an explicit carry-forward decision under D03 governance.

No separate TIA SourceRegistry, source master, evidence master, prompt URL list or shadow copy is permitted.

## 3. Dimension semantics

### 3.1 Geography

Preserve the exact claim label and source wording. A canonical country/region reference may be attached only when it resolves through an already approved reference source with a recorded identifier/version. Do not normalize aliases by model inference or silently map ambiguous territory names.

Country coverage is distinct from legal activity jurisdiction and from each TIA request role. TIA keeps TARGET_MARKET, SUPPLIER, ORIGIN, BUYER, DESTINATION and TRANSIT as separate selectors. A source matching one role does not match another role by implication.

### 3.2 Industry and product

Preserve a labelled claim. A machine-matchable product/industry identifier is allowed only when an approved Group taxonomy and its version already exist and the assertion cites the exact identifier. Otherwise the assertion remains descriptive and matching is UNKNOWN for that dimension.

Never infer an HS code from a product name. An HS reference may be used only when already established by authoritative evidence and qualified review; it is not created by the planner or by fuzzy text similarity.

### 3.3 Evidence category

Use a closed vocabulary only after D03/D04 approval. The proposed category concepts are descriptive: company/factory registers, exporter/importer registers, trade statistics, permits/licences, certifications/standards, ports/logistics, contacts, and market/industry publications. These categories describe the kind of information a source may contain; they do not establish the legal or evidentiary effect of that information.

Until a controlled vocabulary is approved, preserve a labelled claim and do not use it as an automated selector.

## 4. Freshness, evidence and limitations

An assertion must identify its supporting D03 evidence references and the exact source/evidence versions. Record the source's stated publication/update cadence when known, the last reviewed/observed time, the applicable coverage period, access/completeness limitations and the rationale for its freshness classification.

Do not invent a universal freshness duration. A future D03 policy may define category-specific freshness profiles. If no approved profile exists, freshness is UNKNOWN. If evidence is inaccessible, incomplete, conflicting, stale under an approved profile, or no longer bound to the current source version, the assertion is not an approved match.

Do not copy source body, credentials, tokens, prompts, provider payload or unrestricted exception text into coverage metadata.

## 5. Query and matching contract

The D03 read operation is query-bound and exact-scope. Its request includes:
- exact `Scope`;
- exact `source_id + source_version` (or a complete authorized source enumeration followed by exact source-version matching);
- explicit country selectors kept separate by TIA geography role;
- explicit product/industry selectors;
- evidence-category selectors only where the controlled vocabulary is approved;
- purpose, correlation ID, stable ordering, pinned snapshot and continuation cursor under the existing D03 read-page contract.

The response carries assertion IDs/versions, exact source version, approved state, dimension/value references, evidence references, freshness state, limitations and an explicit outcome. A page is complete only under the existing pinned-snapshot, deterministic-order, terminal-page and no-cursor proof. Empty or truncated results are not evidence of absence.

The matching result is one of:

| Outcome | Required meaning |
|---|---|
| `MATCH` | Every required selector dimension has an exact, approved, current-source-version assertion; taxonomy references are approved and version-compatible; supporting evidence is accessible and the read is COMPLETE. |
| `PARTIAL` | At least one required dimension is supported by an approved assertion, but another required dimension is missing, unresolved, stale, inaccessible or otherwise not proven. Expose the exact gap; do not select as a full match. |
| `NO_MATCH` | A complete, authoritative D03 read proves that an approved, current, sufficiently fresh assertion explicitly excludes the selector under a reviewed coverage rule. Mere absence of an assertion is never NO_MATCH. |
| `UNKNOWN` | Missing/unapproved assertion, unresolved taxonomy, source-version drift, stale/unknown freshness, incomplete page, denied/inaccessible read, conflicting assertions, untrusted canonical reference, or insufficient evidence. |

Only MATCH is eligible for an automated candidate set. PARTIAL and UNKNOWN remain visible research gaps. NO_MATCH may suppress a candidate only when the explicit exclusion and complete-read conditions are met. An empty D03 result, missing coverage field, source registry presence, source trust tier or source type alone never yields MATCH or NO_MATCH.

A source may match geography but not product, or evidence category but not geography. The response must retain per-dimension outcomes so that an overall PARTIAL/UNKNOWN cannot conceal the reason.

## 6. Scope, project allowlist and lifecycle

- TIA may query only approved D03 source metadata in the exact Group/Company/Business scope through the D03 application service.
- An active D03 ResearchProject's `source_ids` allowlist remains authoritative. A source outside that allowlist is not selectable for project execution even if its coverage matches.
- D03 alone creates, reviews, approves, activates and versions source/coverage/project/evidence records.
- TIA's existing immutable request-version/project-version link remains the only cross-system project reference. Link creation and persistent research-run writes remain W1-gated.
- Coverage matching does not change `ActivityJurisdictionContext`, legal jurisdiction, trade eligibility, sanctions screening, tax/customs treatment, supplier verification, certification validity, pricing or finance decisions.

## 7. Required acceptance tests before schema implementation

The Batch-C implementation proposal must include:
1. exact source-version binding; version N assertions never match version N+1;
2. source scope equality and cross-Company/Business isolation;
3. DRAFT/REVIEWED/APPROVED/REJECTED lifecycle and independent reviewer provenance;
4. no assertion without supporting D03 evidence references;
5. unknown/unapproved taxonomy stays UNKNOWN; no inferred country aliases, product taxonomy or HS code;
6. MATCH only when every required selector is exactly supported;
7. PARTIAL exposes each missing/unresolved dimension;
8. NO_MATCH requires a complete read and explicit reviewed exclusion; absence remains UNKNOWN;
9. stale, inaccessible, conflicting, source-version-drift and incomplete-page cases fail closed;
10. pinned snapshot, deterministic order, terminal-page and cursor invalidation;
11. project source allowlist is enforced independently from coverage matching;
12. TIA geography roles remain distinct, including supplier country differing from origin/destination;
13. coverage never changes legal jurisdiction or implies legal/commercial qualification;
14. D03 audit event captures assertion lifecycle and exact source/assertion versions;
15. no TIA direct repository/database access, source duplication, external provider or persistent TIA write.

## 8. Batch sequencing

| Batch | Scope | Gate |
|---|---|---|
| B — contract | This value/identity/lifecycle/matching/read contract and internal challenge | D03/D02/Architecture-Security review; no schema write |
| C — D03 reference implementation | Additive D03 child records, migration and authorized read service | Separate accepted implementation decision; reference/SQLite only |
| D — TIA planner | Consume D03 MATCH/PARTIAL/NO_MATCH/UNKNOWN per exact source version | Non-production; no external execution |
| E — link/run writes | Exact link creation and resumable run state | W1 write/audit/ack/recovery acceptance |
| F — integrated acceptance | Scope, provenance, stale/incomplete source and cross-trade tests | Exact-head CI; no production/outreach authority |

## 9. Non-authorization

No schema/runtime change, source activation, permission expansion, production database change, provider registration, live search/browser, paid use, external data transfer, supplier outreach, RFQ dispatch, commercial commitment, legal/regulatory conclusion, deployment, W1/W7 acceptance or phase transition is authorized by this contract proposal.
