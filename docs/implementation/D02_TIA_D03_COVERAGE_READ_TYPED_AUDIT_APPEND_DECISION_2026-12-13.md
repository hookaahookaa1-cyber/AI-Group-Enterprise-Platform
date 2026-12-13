# D02-TIA-D03-C-001 — typed audit append contract for coverage reads

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — D03 source-coverage read only  
**Authority:** Temporary D02 technical decision-surrogate under DEC-AUTH-001/002 and TIA-DEC-2026-12-10-01  
**Related:** D05-W1-EC05-002; D04-TIA-D03-C-001; TIA D03 Batch-C design

## 1. Exact event envelope

For one call to `list_approved_source_coverage`, construct one immutable Foundation AuditEvent:

| Field | Contract |
|---|---|
| `event_id` | `research-coverage-read:` + one UUID4 lowercase hex; generated once per read call. |
| `actor_id` | Verified TrustedRequestContext employee ID, 1–128 UTF-8 bytes. |
| `action` | `research.source.coverage.read`. |
| `resource_type` | `research_source_coverage_collection`. |
| `resource_id` | Exact D03 query fingerprint over the sorted source ID/version set, typed Scope, approved-status filter and page size; 64 lowercase hexadecimal characters. |
| `scope_key` | Canonical `business:{business_id}` key derived only after the service validates the full typed Group/Company/Business Scope; Group/Company IDs are not copied into the event. |
| `outcome` | `complete`, `incomplete`, `denied`, `not_found`, `unknown`. |
| `reason` | Empty string; no free text or purpose. |
| `occurred_at` | Aware UTC ISO-8601 timestamp. |
| `correlation_id` | Opaque 1–128 UTF-8-byte correlation reference. |

The existing canonical `audit_event_content_sha256` helper defines the exact immutable preimage.

## 2. Typed append and identity semantics

- Use a dedicated `ResearchCoverageAuditSink` adapter over Foundation `append_audit_once`; do not rely on the current untyped `record_research_event` protocol for this new path.
- Validate the event envelope before adapter invocation.
- Require a typed receipt with status COMMITTED, exact same event ID and exact same immutable-content fingerprint. STAGED is not accepted; the sink owns its append transaction and uses `allow_staged=False`.
- One event ID is created per read evaluation. No automatic retry, replay, replacement ID or read-result replay. A later call is a new read and receives a new event ID.
- The read page is assembled first; the audit sink then commits in its own transaction. The page is returned as COMPLETE with items only after exact COMMITTED receipt confirmation.
- If a COMPLETE read cannot be audit-confirmed, return UNKNOWN with no items. For DENIED, NOT_FOUND or INCOMPLETE, preserve that original outcome and return no usable items; audit failure is diagnostic only.
- No STAGED receipt, transaction inference or SQLite-to-PostgreSQL generalization is allowed.

## 3. Scope

This contract applies only to the new D03 coverage-read action. Existing D03 source/project/evidence write actions and their untyped audit sink remain outside this decision. No generic audit sink or global AuditEvent contract is accepted.

## 4. Non-claims

No production composition, PostgreSQL adapter, durable cross-restart recovery, assertion lifecycle write, TIA source-selection behavior, external provider or W1/W7 acceptance is claimed.
