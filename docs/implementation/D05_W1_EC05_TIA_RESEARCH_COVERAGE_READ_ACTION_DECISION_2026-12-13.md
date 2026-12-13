# D05-W1-EC05-002 — TIA D03 approved source-coverage read action

**Date:** 2026-12-13  
**Status:** APPROVE-WITH-BOUNDS — read-only coverage assertion access only  
**Authority:** Temporary D05 Governance/Action decision-surrogate under DEC-AUTH-001/002 and TIA-DEC-2026-12-10-01  
**Related:** D05-W1-EC05-001; TIA D03 Batch-C design; D02-TIA-D03-C-001; D04-TIA-D03-C-001

## 1. Exact classification

| Field | Approved value |
|---|---|
| Event class | EC-05 — Evidence, Records & Audit-History Access |
| Audit action | `research.source.coverage.read` |
| Resource type | `research_source_coverage_collection` |
| Resource ID | Exact 64-character lowercase SHA-256 query fingerprint over the sorted source ID/version set, typed Scope, approved-status filter and page size. |
| Permission | Existing `research.read`; no new permission ID. |
| Actor | Employee ID from a verified `TrustedRequestContext`; never a role name, raw caller string or virtual-agent label. |
| Scope | Exact typed Group + Company + Business Scope is validated by the service. The AuditEvent stores only the canonical most-specific Business key `business:{business_id}`; Group/Company IDs are not copied into the event. |
| Outcomes | `complete`, `incomplete`, `denied`, `not_found`, `unknown`. |
| Witness | FOUNDATION_ONLY — no separate witness event for this read-only metadata access. |

## 2. Boundary

This action records access to approved, source-version-bound ResearchCoverageAssertion metadata. It does not record evidence bytes, download/export, external transfer, source approval, assertion creation/review/approval, or any change to research state.

The purpose string is an API precondition only; it is not persisted in the audit event. The event must not include claim text, evidence references, raw source IDs/versions, URLs, taxonomy labels, payloads or exception messages.

## 3. Conditions

- Source status must be APPROVED and the requested source version must match exactly.
- Assertion status must be APPROVED; each assertion must match exact source ID/version and typed Scope.
- Evidence references must resolve to the same source and Scope.
- `NO_MATCH` is permitted only for an explicit reviewed `EXPLICITLY_EXCLUDED` assertion with an approved taxonomy reference, acceptable freshness, evidence and a complete read. No inference from absence.
- `MATCH` requires an approved `SUPPORTED` assertion, approved taxonomy reference/version, acceptable freshness, same-source evidence and a complete read.
- Without approved taxonomy/freshness or with incomplete/stale/conflicting data, return UNKNOWN/PARTIAL; do not manufacture a match.
- No assertion lifecycle write action is approved by this decision.

## 4. Non-claims

No new permission, assertion create/review/approve action, taxonomy authority, freshness profile, witness provider, external research provider, TIA source-selection acceptance, production persistence or W1/W7 acceptance is granted.

**Disposition:** APPROVE-WITH-BOUNDS for `research.source.coverage.read` only.
