# D04-W1-EC02-002 — Permission identifier grammar and audit-field minimization

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — field-level identifier and minimization decision  
**Authority:** Temporary D04 records/provenance decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01.  
**Related:** D04-W1-EC01-EC04-001 §7; FND-003–011; FND-028–029; D02-W1-EC02-001; ARCHSEC-W1-EC02-001.

## 1. Decision

Adopt one bounded permission identifier grammar for the Foundation permission catalogue and the dynamic permission inputs used by `AccessController.require` and `ScopedAccessMixin.require_scope`.

- Maximum length: **128 UTF-8 bytes**.
- Character set: ASCII letters (case-preserving), digits, underscore and hyphen inside segments.
- Segment start: ASCII alphanumeric character.
- Namespace separators: dot (`.`) or colon (`:`) between segments.
- A single segment is permitted; when separators are used, every segment must be non-empty and begin with an ASCII alphanumeric character.
- No leading/trailing separator, repeated separator, whitespace, Unicode, control character, slash, backslash, or punctuation outside the permitted segment/separator set.
- No trimming, case folding, Unicode normalization, aliasing or truncation; valid uppercase characters and hyphens are preserved exactly. Invalid input is rejected as supplied.

Equivalent full-match expression:

`^[A-Za-z0-9][A-Za-z0-9_-]*(?:[.:][A-Za-z0-9][A-Za-z0-9_-]*)*$`

The provider-usage action builder must validate provider and service identifiers as individual segments before composing the colon-delimited action, preventing ambiguous separator collisions. The grammar preserves the exact in-repository identifier forms evidenced in the reviewed sources and fixtures, including `business:read`, `finance.commit`, `company.factory.post_preflight_decide`, `incident:manage`, `platform.schedule.audit.read` and the `tia.*` permission family, and the existing provider action `provider_usage:AI-01:classification`. It is a syntactic bound, not a catalogue of approved permissions.

## 2. Records and minimization purpose

Permission IDs are machine-readable references used as the exact authorization action and catalogue key. They are not free-form descriptions, user-facing explanations or a place to carry actor/business identifiers.

For FND-003–011 and FND-028–029:
- Preserve the exact validated permission ID in `AuditEvent.action`.
- Preserve the source's exact actor, resource and Group/Company/Business scope fields under their existing class contracts.
- Do not embed actor ID, permission ID or Business ID into an authorization event ID. Authorization event IDs should be opaque generated references.
- Keep fixed bounded reason codes/text; do not echo malformed caller input into reason, event ID or diagnostics.
- Do not add caller payload, request body, credential, token, session value or raw exception to the audit event.

This is a minimization and identifier-quality decision only. It does not approve sensitivity tiers, retention, deletion, legal hold, historical read, export, or production permission inventory.

## 3. Enforcement boundary

D02 should enforce the grammar before any authorization event is constructed or appended:
- `AccessController.require`;
- `ScopedAccessMixin.require_scope`;
- Owner permission-catalogue create/transition;
- Owner role-permission and individual-grant operations.

Invalid permission input raises a bounded `InvalidRecordError` and creates no authorization AuditEvent. It is not reclassified as an authorization denial, and raw invalid input is not audited.

The implementation is application/repository-boundary validation. This decision does **not** alter the existing permission catalogue DDL, rebuild the legacy table, or add a SQL CHECK/trigger: the existing exact-baseline migration/preflight deliberately adopts only a known legacy schema and no authoritative production catalogue was inspected. A future database constraint requires a separate migration/preflight decision and read-only validation of all existing stored values.

## 4. Limits and non-claims

- The nine test fixture permissions are test-only; they are not a production permission inventory.
- The bounded TIA permission values and source constants are not proof of all external callers or active catalogue membership.
- FND-003–011 and FND-028–029 remain D05 UNKNOWN / NOT_PROVABLE until caller-to-composition, exact action values, active catalogue membership, actor/scope provenance and runtime reachability are proven.
- This decision does not provide typed append acknowledgement, stable same-event retry, exact-event read-back, transaction atomicity, independent witness or production durability.
- It does not grant, activate, retire or widen any permission.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
