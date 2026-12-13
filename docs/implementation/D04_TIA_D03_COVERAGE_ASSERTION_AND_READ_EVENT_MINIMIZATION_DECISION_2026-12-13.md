# D04-TIA-D03-C-001 — coverage assertion and read-event minimization

**Date:** 2026-12-13  
**Status:** APPROVE-WITH-BOUNDS — D03 reference read slice only  
**Authority:** Temporary D04 data/provenance decision-surrogate under DEC-AUTH-001/002 and TIA-DEC-2026-12-10-01  
**Related:** D05-W1-EC05-002; D02-TIA-D03-C-001; TIA D03 Batch-C design

## 1. Coverage assertion record bounds

Approve the following bounded metadata contract for the read-only D03 reference slice:

- `assertion_id`, `source_id`, `created_by`, optional `reviewed_by`: non-empty opaque identifiers, 1–128 UTF-8 bytes, no control characters or leading/trailing whitespace.
- `source_version`, `assertion_version`, `version`: positive integers.
- `scope`: exact typed Group/Company/Business Scope; no parsed or inferred scope.
- `dimension`: closed enum `geography`, `industry`, `product`, `evidence_category`.
- `coverage_disposition`: closed enum `SUPPORTED`, `EXPLICITLY_EXCLUDED`.
- `status`: existing D03 lifecycle enum `DRAFT`, `REVIEWED`, `APPROVED`, `REJECTED`.
- `claim_label`: 1–512 UTF-8 bytes; no control characters. It is a short human-readable assertion label, not evidence content.
- `limitations`: 0–2,048 UTF-8 bytes; no control characters. It must not contain credentials, raw document content or arbitrary exception text.
- `canonical_ref`, `taxonomy_id`, `taxonomy_version`: optional opaque references, each at most 128 UTF-8 bytes. They must be an all-or-none tuple when present; no taxonomy is approved by this decision.
- `evidence_refs`: 1–50 unique opaque evidence IDs, each 1–128 UTF-8 bytes; every reference must resolve to the same source and Scope.
- `freshness_state`: closed enum `UNKNOWN`, `FRESH`, `STALE`, `INACCESSIBLE`, `CONFLICTING`.
- Optional coverage-period dates must be valid ISO dates with end not earlier than start.
- REVIEWED/APPROVED records require a reviewer distinct from the creator and an aware review timestamp.

No evidence bytes, source URL, customer document, raw external payload or full research report is stored in this assertion record.

## 2. Read audit event minimization

The EC-05 read event may contain only:
- fixed event ID;
- verified employee actor ID;
- exact action `research.source.coverage.read`;
- exact resource type `research_source_coverage_collection`;
- the 64-character query fingerprint as resource ID;
- canonical Business scope key derived from the fully validated typed Group/Company/Business Scope;
- one of the approved outcome values;
- UTC occurred-at time;
- opaque correlation ID.

Do not persist the free-text purpose, source ID/version, claim label, taxonomy labels, evidence IDs, URLs, payloads, query values, snapshot contents or exception messages in the AuditEvent. The query fingerprint is an equality/correlation reference, not encryption.

## 3. Explicit exclusions

This decision does not approve assertion lifecycle writes, a taxonomy registry, a freshness SLA, retention/export/legal-hold periods, external sharing, legal conclusions, or any new permission. Retention and legal-hold treatment remain separately gated.
