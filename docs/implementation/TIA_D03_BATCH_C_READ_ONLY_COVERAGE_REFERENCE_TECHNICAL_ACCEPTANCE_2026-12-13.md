# TIA D03 Batch-C — read-only source-coverage reference technical acceptance

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — reference implementation only; no production integration  
**Authority:** Temporary D03/D02/D04/D05/Architecture decision-surrogates under TIA-DEC-2026-12-10-01  
**Related:** D05-W1-EC05-002; D04-TIA-D03-C-001; D02-TIA-D03-C-001; ARCHSEC-TIA-D03-C-002

## 1. Accepted implementation slice

Implement only:
1. A versioned `ResearchCoverageAssertion` metadata model with exact Scope, source ID/version, dimension, explicit `SUPPORTED`/`EXPLICITLY_EXCLUDED` disposition, lifecycle, evidence refs, optional taxonomy tuple, freshness state, claim label/limitations and reviewer provenance.
2. Repository allowlist/serialization and a bounded `list_coverage_for_source` read method. No trusted assertion create/review/approve application method is added.
3. `ResearchIntelligenceApplicationService.list_approved_source_coverage` with verified TrustedRequestContext, existing `research.read` permission, exact full Scope, approved source/version equality, approved assertion filtering, same-source/same-scope evidence references and complete-page semantics.
4. A dedicated `ResearchCoverageAuditSink` that creates the exact D02 EC-05 AuditEvent and calls Foundation `append_audit_once`; it validates the event and exact COMMITTED receipt.
5. A TIA D03 read-port/adapter mapping that preserves the exact source version, Scope, query fingerprint and read outcome. It does not select a source or create an assertion.

## 2. Coverage interpretation

- `MATCH`: only an APPROVED `SUPPORTED` assertion with exact source/version/Scope, evidence refs, approved taxonomy ID/version, acceptable FRESH state and complete read.
- `NO_MATCH`: only an APPROVED `EXPLICITLY_EXCLUDED` assertion with exact source/version/Scope, evidence refs, approved taxonomy ID/version, acceptable FRESH state and complete read.
- `PARTIAL`: at least one supported/excluded dimension is proven while another required dimension is unknown or not covered, and the read is complete.
- `UNKNOWN`: no assertion, missing taxonomy, missing evidence, stale/inaccessible/conflicting data, source/version drift, incomplete read, audit append uncertainty or any unresolved reference.
- An absent assertion never means NO_MATCH. No taxonomy registry or freshness SLA is created by this package; until those are approved and supplied, the adapter must not emit MATCH/NO_MATCH.

## 3. Audit and failure behavior

Use D02-TIA-D03-C-001. A COMPLETE page is returned with items only after an exact COMMITTED receipt. If audit is unconfirmed, return UNKNOWN with no items. DENIED/NOT_FOUND/INCOMPLETE remains the original outcome with no usable items. No retries or replay.

## 4. Explicit exclusions

No assertion lifecycle writes, taxonomy approval, freshness SLA, source selection, TIA planning/selection changes, external research, outbound contact, TIA persistence, production provider, PostgreSQL adapter, deployment or production acceptance.

The implementation is a SQLite/reference read path and is permitted as bounded TIA product development in parallel with AI Group foundation work. It does not waive W0/W1/W7 or permit W2 runtime entry. Exact-head Final Enterprise Batch and Project Activity Ledger are required.


## 5. Current implementation boundary clarification

The D03 service accepts a bounded, non-empty tuple of up to 100 exact `(source_id, source_version)` pairs for one fully validated Group/Company/Business Scope. The query fingerprint includes the sorted pair set, Scope, APPROVED filter and page size. The audit event stores only `business:{business_id}` as the most-specific canonical scope key; the full Group/Company/Business Scope is validated before the read and Group/Company IDs are not copied into the event. The TIA adapter exposes a typed read page of assertion references; it does not perform source selection or infer MATCH/NO_MATCH in the absence of an approved taxonomy/freshness authority.
