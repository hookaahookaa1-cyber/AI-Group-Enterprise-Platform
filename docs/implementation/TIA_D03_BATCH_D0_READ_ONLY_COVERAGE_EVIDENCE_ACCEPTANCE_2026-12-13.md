# TIA D03 Batch-D0 — read-only descriptive coverage evidence projection

**Date:** 13 December 2026  
**Status:** ACCEPT-WITH-BOUNDS — non-persistent TIA-side read integration only  
**Authority:** TIA technical decision-surrogate under Owner-approved `TIA-DEC-2026-12-10-01`; this is not a D03 owner, independent Architecture/Security, legal, or production approval.  
**Related:** D03 Batch-B contract; D03 Batch-C read-only reference acceptance; `TIA_D03_RESEARCH_COVERAGE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`.

## 1. Purpose

Advance the planned Batch-D integration by allowing the existing in-memory TIA research plan to read the already-approved D03 source and coverage-assertion references through `D03ResearchApplicationServiceAdapter`. The result is a descriptive evidence projection for human review, not an automated source selector.

## 2. Accepted scope

- Read approved D03 source metadata through the D03 application-service adapter.
- Read approved coverage assertions for the exact source ID/version pairs returned by that source read.
- Preserve exact Group/Company/Business Scope, source version, assertion version, evidence references, freshness state, claim labels and limitations.
- Follow D03 pagination to a complete pinned snapshot; discard partial assertion results if any page, chunk, scope, fingerprint, snapshot or ordering check fails.
- Enforce source/assertion scope and exact source-version equality again at the TIA adapter boundary.
- Return the original plan requirements unchanged as UNKNOWN and expose descriptive D03 assertions separately for human review.
- Keep the result immutable and in memory only.

## 3. Matching boundary

The current approved records do not establish a governed country/product/industry taxonomy or an approved freshness profile. Therefore this increment MUST NOT emit MATCH, PARTIAL or NO_MATCH and MUST NOT select or recommend source IDs. Its overall outcome remains UNKNOWN, even when D03 returns approved descriptive assertions with a FRESH label. Those claims are shown with their provenance and limitations, not treated as a machine-matchable selector.

A future increment may implement the remaining Batch-D matching outcomes only after an approved taxonomy authority/version and applicable freshness policy are present and validated through an accepted contract. Absence remains UNKNOWN; NO_MATCH requires a complete authoritative read and explicit reviewed exclusion.

## 4. Security and operational behavior

- TIA calls D03 only through its authorized application-service adapter; no direct repository, database or SQL access is added.
- Existing `research.read` authorization and the D03 typed COMMITTED audit receipt remain authoritative.
- A denied, not-found, unknown, incomplete, inconsistent, exception or truncated read returns no usable coverage assertions.
- No retry/replay, new permission, D03 write, source activation, project link creation, research-run persistence, external provider, live research, outreach, paid use, PostgreSQL cutover or production deployment is added.
- This does not waive W0/W1/W7 and does not permit W2 runtime entry.

## 5. Integrated acceptance

The package must test complete and multi-page reads, deterministic snapshot/fingerprint/order continuity, source-reference chunking, exact scope/version binding, duplicate identities, denied/unknown/incomplete results, D03 exceptions, empty source/coverage sets, and the invariant that no source ID is selected and no outcome other than UNKNOWN is emitted.

**Disposition:** This bounded non-production read-only increment is authorized under the TIA programming delegation. It does not claim independent D03/Architecture/Security review or production acceptance.
