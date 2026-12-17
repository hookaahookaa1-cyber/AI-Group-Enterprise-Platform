# D01-W1-EC02-005 — logical acceptance of the denial-gap record and receipt contract

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-CONDITIONS — logical design accepted; runtime NOT AUTHORIZED  
**Authority:** Temporary D01 Operations decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01  
**Related:** D01-W1-EC02-004; D05-W1-EC02-002; D04-W1-EC02-004; D02-W1-EC02-006; ARCHSEC-W1-EC02-006; Issue #521

## 1. Decision

Accept the provider-neutral denial-gap record and typed receipt contract in the four linked departmental decisions. The selected logical destination remains the existing trusted Operations Incident Registry/application boundary. The record is a minimized pointer to an unconfirmed EC-02 source event, not a replacement AuditEvent, new queue, witness event or business mutation.

## 2. Accepted behavior

- Preserve the original DENIED/NOT_FOUND result without modification.
- Create the gap record only after an unconfirmed Foundation append, using a dedicated authenticated system principal and the D05 system capability.
- Deduplicate by the exact original source event ID; compare the exact D02 immutable fingerprint and scope. Same tuple is idempotent; different fingerprint/scope is CONFLICT.
- Use exact typed Group/Company/Business scope. FND-003 uses SYSTEM_UNRESOLVED_TARGET with no Business ID; only directly proven Group/Company IDs may be included.
- Persist only D04's minimized field allowlist.
- Reconciliation is read-only, exact-ID/fingerprint/scope bound, and cannot retry the authorization decision, grant permission, create a replacement event ID or replay a protected operation.
- Durable success requires D02's exact typed receipt and separately verified Owner-approved failure domain.

## 3. Remaining blockers — no runtime authorization

1. **Owner topology:** physical failure domain, independent administration, backup/restore and durability evidence are Owner-reserved and remain unselected.
2. **Trusted system identity:** D05 capability is classified, but no workload identity or production credential is issued or bound.
3. **D02 R8:** six injected AccessController callers and 38 injected require_scope bindings remain unproven; the 11 D05 rows remain UNKNOWN / NOT_PROVABLE.
4. **Implementation evidence:** no trusted Operations create API, typed gap adapter, read-back/reconciliation service or failure-injection/restart proof exists.
5. **D04 lifecycle:** field minimization is accepted; retention/deletion/legal-hold/export rules remain separately gated.

## 4. Implementation boundary

No runtime implementation, schema migration, production store, provider, notification, credential, witness bridge, deployment or production activation is authorized by this decision. A provider-neutral contract and deterministic test plan may be prepared, but the runtime remains blocked until the Owner approves the physical topology and the remaining W1 evidence is complete.

**Gate:** W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED.


## 5. D02 R8 caller inventory correction — 17 December 2026

The prior blocker wording “six injected AccessController callers” is stale after PR #1514. Current main has three direct FoundationApplication-owned `AccessController.require` expressions and six `AuthorizedPlatformCommandService` calls through the trusted `FoundationApplication.check_business_access_as` facade. The service requires a concrete FoundationApplication and a request-guard-bound trusted context; bounded constructor searches found only test callers, so production reachability remains UNKNOWN / OWNER-GATED.

The 38 injected `require_scope` bindings remain a separate open population. D02 R8, the 11 D05 row proofs, Owner topology and trusted system identity remain open; this correction does not authorize denial-gap runtime.
