# D04-W1-EC02-004 — denial-gap operational record minimization

**Date:** 2026-12-13  
**Status:** APPROVE-WITH-BOUNDS — logical record fields only; no retention or production-store approval  
**Authority:** Temporary D04 records/provenance decision-surrogate under DEC-AUTH-001/002 and DEC-W1-001  
**Related:** D01-W1-EC02-004; D05-W1-EC02-002; D02-W1-EC02-006; ARCHSEC-W1-EC02-006

## 1. Approved minimized record

The Operations incident record may contain only:

| Field | Constraint |
|---|---|
| `incident_id` | Opaque Operations-generated ID, 1–128 UTF-8 bytes. |
| `source_event_id` | Exact original EC-02 event ID, 1–128 UTF-8 bytes; unique idempotency key. |
| `source_fingerprint` | Exact D02 canonical immutable-event SHA-256, 64 lowercase hexadecimal characters. |
| `source_family` | Closed enum: `FND_003_011`, `FND_028_029`. |
| `scope_kind` | Closed enum: `GROUP`, `COMPANY`, `BUSINESS`, `SYSTEM_UNRESOLVED_TARGET`. |
| `group_id` / `company_id` / `business_id` | Optional bounded opaque IDs, each 1–128 UTF-8 bytes; presence must match the exact scope rules below. |
| `failure_code` | Closed enum: `append_rejected`, `ack_unknown`, `receipt_mismatch`, `content_conflict`, `adapter_unavailable`, `invalid_event_envelope`. |
| `observed_at` | Aware UTC timestamp. |
| `correlation_id` | Opaque reference, 1–128 UTF-8 bytes. |
| `state` | Closed enum: `OPEN`, `RECONCILED`, `CONFLICT`, `UNRESOLVED`. |

## 2. Exact scope tuple

- GROUP: `group_id` required; company/business absent.
- COMPANY: `group_id` and `company_id` required; business absent.
- BUSINESS: all three IDs required.
- SYSTEM_UNRESOLVED_TARGET: business ID must be absent. Group/company IDs may be present only when directly proven by the original trusted request context; otherwise absent.

Never create a placeholder Business, empty Business ID, inferred parent Group or parsed scope string.

## 3. Explicit exclusions

Do not store raw actor IDs, permission strings, request/business payloads, raw denial payloads, exception messages, tracebacks, credentials, tokens, provider responses, commercial documents, evidence bytes, full AuditEvent copies or arbitrary free text. Do not store an actor identity by impersonating the denied actor. A closed source-family label is sufficient for the initial record.

State changes must be evidence-backed through the existing Operations incident boundary. This decision does not define retention, deletion, legal hold, export, external notification or a new authoritative audit history.
