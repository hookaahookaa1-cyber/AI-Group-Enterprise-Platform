# D05-W1-EC02-002 — system capability for denied-authorization audit gaps

**Date:** 2026-12-13  
**Status:** APPROVE-WITH-BOUNDS — logical capability classification only; no runtime identity or storage activation  
**Authority:** Temporary D05 Governance/Action decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01  
**Related:** D05-W1-EC02-001; D01-W1-EC02-004; D04-W1-EC02-004; D02-W1-EC02-006; Issue #521

## 1. Exact system action classification

| Field | Approved value |
|---|---|
| Event class | EC-02 — Access, Permission & Authority Changes; supplemental operational record for an unconfirmed EC-02 source event |
| System capability | `foundation.authorization.denial_gap.record` |
| Operation/action | `authorization.denial_gap.record` |
| Resource type | `authorization_denial_gap` |
| Actor | Dedicated authenticated system principal for the denial-gap recorder; never the denied employee, raw compatibility actor, TIA agent or virtual agent |
| Permission | System capability only; no human/user permission or general Operations-admin permission is created |
| Scope | Exact typed GROUP / COMPANY / BUSINESS, or the narrowly defined `SYSTEM_UNRESOLVED_TARGET` case for FND-003 |
| Outcomes | `created`, `existing_same`, `conflict`, `rejected`, `unknown`, `unverified_failure_domain` |
| Witness | FOUNDATION_ONLY — no separate witness event is required for this internal pointer record |

## 2. Purpose and boundaries

The operation creates a minimized Operations incident record pointing to an original EC-02 AuditEvent whose append result was rejected, unknown, conflicting, malformed or unavailable. It is not a replacement AuditEvent, new authorization decision, witness event, business mutation, new queue or second authoritative audit history.

The record must use the original source event ID and exact D02 immutable-content fingerprint. Same ID + same fingerprint/scope is idempotent; same ID + different fingerprint or scope is CONFLICT and must not overwrite.

## 3. Scope rules

- FND-028/029 and resolvable FND-003–011 cases preserve the exact typed Scope; no opaque-string parsing or scope broadening.
- FND-003 may use `SYSTEM_UNRESOLVED_TARGET` only when the requested Business does not exist. Business ID must be absent. Group/Company references may be stored only when independently verified from the original trusted context; never infer them from a missing Business.
- The system principal is a distinct authenticated workload identity. This decision does not issue credentials or prove its runtime binding.
- Raw compatibility actor IDs are not trusted principals and must never be impersonated.

## 4. Restrictions

No automatic retry of the authorization evaluation, replacement event ID, permission grant, external notification, provider, witness bridge, retention rule, physical storage choice, schema, API, production identity issuance or runtime activation is approved. The gap record is durably accepted only when a separately approved failure domain is proven under D02 and Owner topology approval.

**Disposition:** the logical system capability and EC-02 classification are approved with bounds. D01 runtime remains blocked.
