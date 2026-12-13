# TIA / D03 — Batch-C source-coverage reference implementation design

**Date:** 2026-12-13  
**Parent:** Issue #1313; Batch-B contract PR #1449  
**Status:** IMPLEMENTATION DESIGN ONLY — no code/schema/runtime change authorized  
**Baseline:** main `563e16d728883e01bbc7fef68411342f20f464be`  
**Related:** `TIA_D03_SOURCE_COVERAGE_CONTRACT_PROPOSAL_2026-12-13.md`; `ARCHSEC_TIA_D03_COVERAGE_CONTRACT_CHALLENGE_2026-12-13.md`

## 1. Current implementation facts that constrain Batch C

1. D03's canonical model is `src/group_operating_systems/research/models.py`. `ResearchSource` is an immutable dataclass with an integer `version`; status transitions increment that version.
2. D03 persistence is currently `SQLiteResearchRepository` in `src/group_operating_systems/research/repository.py`. It stores typed records as JSON in the generic `group_research_records` table, keyed by `record_type + record_id`. Its model registry, key map, enum map, tuple map and immutable-field map are explicit allowlists.
3. No dedicated D03 PostgreSQL repository, D03-specific migration runner or research migration directory was found in the current repository search. Do not claim production persistence or invent a migration path.
4. `ResearchIntelligenceApplicationService` has an exact permission-ref key set for the existing source/project/evidence/finding/report operations. It already provides trusted-context verification, exact-scope authorization, reviewer qualification, Owner approval verification, transaction context and audit-sink calls.
5. The existing D03 read page provides explicit completeness, query fingerprint, pinned snapshot, deterministic ordering, terminal-page and cursor semantics. The authorized source-list method currently returns approved source metadata but has no coverage query.
6. TIA's `D03ResearchApplicationServiceAdapter` maps approved sources with `coverage={}`; the in-memory TIA planner keeps all coverage UNKNOWN and selects no source IDs.

These facts mean Batch C can be an additive SQLite/reference record extension, but it cannot be treated as production persistence or a live source-selection capability.

## 2. Proposed D03 record

Add one immutable value model, `ResearchCoverageAssertion`, to the existing D03 model module. The record is a child of one exact ResearchSource version and uses the existing Foundation Scope.

Minimum proposed fields:

- `assertion_id`, `source_id`, `source_version`, `assertion_version`;
- `scope`;
- `dimension`: GEOGRAPHY / INDUSTRY / PRODUCT / EVIDENCE_CATEGORY;
- `claim_label`: exact human-readable claim, preserving source/reviewer wording;
- optional `canonical_ref`, `taxonomy_id`, `taxonomy_version` (all absent unless an already-approved reference taxonomy exists);
- `evidence_refs`: immutable tuple of exact D03 evidence IDs;
- optional explicit coverage-period start/end;
- `freshness_state`: UNKNOWN / FRESH / STALE / INACCESSIBLE / CONFLICTING;
- `limitations`, `created_by`, `created_at`, `reviewed_by`, `reviewed_at`;
- lifecycle `DRAFT / REVIEWED / APPROVED / REJECTED` and positive record version.

Validation must require non-empty stable IDs/claim, positive versions, exact Scope, unique evidence refs, valid dimension/freshness/status enums, and reviewer distinct from creator for REVIEWED/APPROVED. Evidence references must resolve to records in the same exact scope. The referenced source must be APPROVED at the exact `source_version`. No assertion is machine-matchable if the canonical reference/taxonomy is absent or unresolved.

The assertion's descriptive text is not a legal conclusion. Evidence references support the claim; they do not automatically verify the truth or legal effect of the claim.

## 3. Repository extension

Extend the existing generic `SQLiteResearchRepository` allowlists with `coverage_assertion`:
- `_MODELS`, `_KEYS`, `_ENUMS`, `_TUPLES`, `_IMMUTABLE`;
- add exact parent/source-version validation in `create` and `save`;
- add `list_coverage_for_source(source_id, source_version, scope, limit)` with stable assertion-ID ordering;
- ensure scope/source mismatch and source-version mismatch fail closed;
- do not create a parallel table, source registry, evidence master or TIA-owned copy.

The generic `group_research_records` JSON table requires no new physical columns for this reference slice. This does not remove the need for a separately reviewed D03 migration/versioning strategy before any future PostgreSQL adapter or production persistence.

## 4. D03 application-service extension

Add an authorized read operation `list_approved_source_coverage` through the existing D03 service. It must:
- verify `TrustedRequestContext`;
- require the existing `research.read` permission reference and exact source scope;
- accept exact `source_id + source_version`, purpose and correlation ID;
- require the source to be APPROVED and current at the exact requested version;
- enumerate only APPROVED assertions bound to that exact source version and scope;
- return the existing D03 `ResearchReadPage` with pinned snapshot, query fingerprint, stable ordering and continuation semantics;
- return NOT_FOUND for wrong-scope or non-approved source records, and UNKNOWN/INCOMPLETE for unavailable, stale or incomplete state;
- audit the read through the existing D03 audit sink.

No new permission is proposed. Reuse of `research.read` for the read operation is within its current semantic purpose. Any write/lifecycle operations for assertions require a separate permission and D05 audit-action review; Batch C must not add those writes until that review is recorded.

## 5. Matching boundary

Do not place source selection in D03's source repository or bypass the D03 application service. A pure TIA-side matcher may consume the complete authorized D03 coverage response, but the D03 service remains authoritative for the assertion lifecycle and project source allowlist.

For every selector, return a per-dimension result:
- MATCH only with approved assertion, exact source version/scope, approved taxonomy reference, acceptable freshness, supporting evidence and complete read;
- PARTIAL where at least one dimension is supported but another is not;
- NO_MATCH only with a complete read and explicit reviewed exclusion;
- UNKNOWN for absent assertion, unresolved taxonomy, stale/inaccessible/conflicting evidence, version drift or incomplete read.

Current repository state contains no approved product/industry/country taxonomy or freshness profile in this bounded inspection. Therefore the initial implementation must return UNKNOWN for selectors lacking those references; it must not generate a MATCH by label similarity. A pilot source plan for Peru, Morocco and Mauritania is a coverage objective only, not proof of source availability.

## 6. Authorization, audit and transaction gates

The existing D03 service has a strict permission-ref key set and an injected transaction context/audit sink. Before any assertion create/review/approve operation is implemented, a separate decision must establish:
1. whether existing `source.create`, `source.review`, `source.approve` permissions are semantically sufficient or new permission IDs are required;
2. the exact D05 audit action/resource/outcome tuples for each assertion lifecycle transition;
3. exact source/evidence/actor/scope provenance and independent reviewer controls;
4. same-connection transaction ownership and typed append acknowledgement for the assertion write plus D03 audit event;
5. append rejection, append-then-error, ambiguous commit and restart behavior.

No new permission, audit action, D03 write method or schema change is authorized by this design. The only candidate first runtime slice after separate acceptance is the D03 read of already-governed assertion records; no assertions are created by TIA.

## 7. Required tests

- Model validation, enum allowlists, exact source/version/scope binding and immutable fields.
- Evidence existence, exact scope, immutable evidence identity and source version.
- Source version increment invalidates old assertion matching.
- Source not APPROVED or wrong version returns NOT_FOUND/UNKNOWN, never MATCH.
- Read query requires trusted context, purpose, correlation ID and `research.read`.
- Complete pinned snapshot and deterministic order; cursor binds exact source/version/scope/query and invalidates after change.
- Wrong scope is indistinguishable from not-found; no cross-Company/Business leakage.
- Unresolved taxonomy, no freshness profile, stale/inaccessible/conflicting evidence and missing coverage remain UNKNOWN.
- Explicit exclusion plus complete read is required for NO_MATCH.
- Project source allowlist remains independently enforced.
- TIA adapter maps per-dimension coverage without reading D03 repository/table directly.
- No TIA persistent write, live provider, paid usage, external transfer or supplier outreach.

## 8. Separate technical acceptance required

This design is ready for a Batch-C technical challenge, not implementation. A later implementation PR must be separately accepted after D03/D02 review, D05 audit-action disposition, Architecture/Security challenge, exact transaction/audit composition proof and test plan. W1 remains OPEN / BLOCKING W2. No W1/W7 or production gate changes.


## 8. Batch-C implementation amendment — 2026-12-13

D05-W1-EC05-002 classifies the exact read action `research.source.coverage.read` / `research_source_coverage_collection` as FOUNDATION_ONLY using existing `research.read` permission. D04-TIA-D03-C-001 approves the bounded assertion metadata and audit-event allowlist; free-text purpose and source/claim/evidence payloads are not persisted in the AuditEvent. D02-TIA-D03-C-001 requires a dedicated typed Foundation `append_audit_once` sink and exact COMMITTED receipt before a COMPLETE page can return items. The implementation adds a read-only `list_approved_source_coverage` operation over exact source/version pairs and a TIA typed reference adapter. It does not add assertion lifecycle writes, taxonomy/freshness authority, source selection, TIA persistence or external research. Without approved taxonomy/freshness, no MATCH/NO_MATCH is emitted.
