# D04-W1-EC02-003 — authorization audit envelope minimization and field bounds

**Date:** 2026-12-13  
**Status:** APPROVE-WITH-BOUNDS — EC-02 synchronous authorization event envelope only  
**Authority:** Temporary D04 records/provenance decision-surrogate under DEC-AUTH-001/002 and DEC-W1-001  
**Related:** D04-W1-EC02-002; D02-W1-EC02-003/004; D05-W1 EC-02 rows FND-003–011/FND-028–029

## 1. Decision

Approve the following exact immutable field contract for the synchronous EC-02 authorization events emitted by `AccessController.require` and `ScopedAccessMixin.require_scope`. The contract is source-specific and does not change the generic Foundation AuditEvent contract for other event families.

| Field | Accepted value and bound |
|---|---|
| `event_id` | One of the fixed EC-02 branch prefixes followed by exactly 32 lowercase hexadecimal UUID characters; at most 128 UTF-8 bytes. No actor, permission, resource or caller value is embedded. |
| `actor_id` | Exact internal employee/principal identifier; non-empty, 1–128 UTF-8 bytes; no control characters or leading/trailing whitespace. |
| `action` | Exact permission ID under D04-W1-EC02-002; 1–128 UTF-8 bytes; no normalization/truncation. |
| `resource_type` | Exact enum `business`, `company` or `group`. |
| `resource_id` | Exact registry identifier for the selected resource; non-empty, 1–128 UTF-8 bytes; no control characters or leading/trailing whitespace. |
| `scope_key` | Derived exact value `{resource_type}:{resource_id}`; no parsing or caller-supplied alternate scope; maximum 137 UTF-8 bytes. |
| `outcome` | Exact enum `allowed` or `denied`. |
| `reason` | Empty for allowed events. Denied events use only the closed EC-02 reason set recorded in the source validator; identity-status suffixes are restricted to the non-ACTIVE `IdentityStatus` enum values. Maximum 128 UTF-8 bytes. No free-form exception or caller text. |
| `occurred_at` | ISO-8601 timestamp with explicit UTC offset zero; maximum 64 UTF-8 bytes. |
| `correlation_id` | Opaque non-empty correlation reference; 1–128 UTF-8 bytes; no control characters or leading/trailing whitespace. |

The canonical SHA-256 fingerprint remains computed over all ten immutable fields using the existing Foundation helper. The digest is an integrity/equality reference, not encryption, confidentiality or external attestation.

## 2. Allowed reason vocabulary

The validator accepts only these fixed reason values:

- `Target business does not exist`
- `Permission is missing from or inactive in the permission catalogue`
- `Actor is not a registered employee`
- `No active role assignment covers this business scope`
- `No active Owner-approved role-permission mapping covers this action`
- `No active permission grant`
- `Explicit Owner approval is missing`
- `Requested Group/Company/Business scope does not exist or is inconsistent`
- `No active role assignment covers the requested scope`
- `No Owner-approved role-permission mapping covers this action and scope`
- `No active subject permission grant covers this scope`
- `Workforce identity is not Active`
- `Identity status is planned`
- `Identity status is provisioned`
- `Identity status is suspended`
- `Identity status is revoked`

No raw exception, arbitrary diagnostic, request payload, assessment/evidence content, credential, provider token, email, personal name or commercial document content may be copied into these events.

## 3. Enforcement boundary

- Enforce this contract in the EC-02 authorization source path before calling any adapter's `append_audit_once`.
- Invalid event metadata is not sent to SQLite, PostgreSQL, in-memory or any injected adapter.
- An invalid allowed-event envelope is unconfirmed and therefore fails closed with the existing fixed `AuditAppendNotConfirmedError`.
- An invalid denied-event envelope must not replace the original AccessDeniedError / RecordNotFoundError; the existing payload-free diagnostic remains best-effort.
- Do not add a generic validator to every AuditEvent producer. Other event families require their own D04 decisions.
- No database DDL, global ID grammar, retention/export rule, sensitivity tier, new permission, witness mapping or provider is selected.

## 4. Non-claims

This decision does not prove complete callers, production composition, a live permission catalogue, D02 R1/R2/R8 global closure, exact event recovery after process restart, durable denied-event visibility, independent witness durability, or W1 acceptance.

**Disposition:** APPROVE-WITH-BOUNDS for the EC-02 authorization event envelope only.
