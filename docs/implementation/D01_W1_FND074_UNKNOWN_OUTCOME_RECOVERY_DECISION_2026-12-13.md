# D01-W1-FND074-001 — Company Factory commit-unknown and same-identity recovery posture

**Date:** 2026-12-13  
**Authority:** D01 delegated operational-risk/recovery decision-surrogate under DEC-AUTH-001/002 and DEC-W1-001  
**Status:** ACCEPT-WITH-BOUNDS — fail-closed operational posture; no recovery runtime  
**Related:** D02 FND-074 transaction-bound typed append design; D04-W1-FND074-001; D05-W1-FND074-001; Issue #521.

## 1. Decision

Adopt the following operational treatment for an ambiguous Company Factory transaction outcome. The governing principle is that an exception or lost acknowledgement is not proof of rollback and must never trigger a new event identity or a blind second provisioning attempt.

## 2. Source identity and recovery tuple

The existing business-intent identity remains `(blueprint_id, blueprint_version)`, with the exact `approval_request_id` as the authorization binding. D02/D04 must provide one stable, versioned event/provisioning identity derived from the approved intent key before any append attempt.

The recovery comparison binds:
- the exact Blueprint ID and version;
- the exact approval request ID;
- the exact CompanyProvisioningRecord immutable fields;
- the exact Foundation event ID and all immutable event fields;
- the exact Group/Company scope and authenticated Owner employee actor.

No correlation ID, random retry token or new approval ID may replace the stable intent/event identity.

## 3. Outcome handling

| Evidence after transaction ends | D01 treatment |
|---|---|
| Exact provisioning record and exact Foundation event both found and match | Resolve to the original committed `registered_planned` result. No new rows or event. |
| Definite rollback and authoritative complete absence of both records | Resolve the attempt as REJECTED. A same-intent retry may be considered only under the unchanged Blueprint/version and approval checks, reusing the same stable identity. |
| Either lookup unavailable/incomplete, transaction still active, or commit outcome ambiguous | UNKNOWN / NEEDS_RECONCILIATION. Do not report committed success; do not retry, mint a new ID, or create new Company/Business rows. |
| One record exists without the other, event ID conflicts, immutable content differs, or more than one candidate is returned | CONFLICT / HOLD. No automatic repair, deletion, compensation, replay or release. Escalate for Owner-authorized investigation. |

Because the registry, provisioning record and audit event are intended to share one transaction, one-sided presence is an integrity anomaly, not an invitation to synthesize the missing side.

## 4. Retry and incident boundary

- Retry is permitted only after complete same-identity evidence proves both records absent following a definite rollback, and the original exact approval remains valid.
- A prior exact match is read-only resolution, not a new provisioning action.
- UNKNOWN or CONFLICT never authorizes retry.
- The event remains WITNESS_REQUIRED under D05. A Foundation COMMITTED receipt alone does not establish witness completion.
- No durable incident queue, alert delivery, operator dashboard, reconciliation endpoint or release/replay control is claimed by this decision. Until those capabilities are separately implemented and accepted, unresolved cases remain held for Owner-led investigation; no automatic retry occurs.

## 5. Non-authorization

This decision authorizes no runtime queue, incident schema, witness bridge, production database/provider, deployment, external communication or production recovery operation. It does not close FND-074, global D01/D02, W1/#521 or any phase gate.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.


## 6. Durable intent addendum

D01-W1-FND074-002 supersedes the earlier two-record recovery tuple with all-record reconciliation. The source-owned intent, CompanyProvisioningRecord, every referenced Company/Business row according to created/reused flags, and exact Foundation event must agree. A PENDING intent plus complete absence after definite rollback permits only a same-intent retry; partial presence is CONFLICT/HOLD. See `D01_W1_FND074_DURABLE_INTENT_RECONCILIATION_DECISION_2026-12-13.md`.
