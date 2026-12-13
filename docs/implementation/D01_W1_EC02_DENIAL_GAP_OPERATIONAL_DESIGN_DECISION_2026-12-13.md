# D01-W1-EC02-004 — denied authorization audit-gap operational design

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-CONDITIONS — operational design direction only; no runtime activation  
**Authority:** Temporary D01 Operations decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01  
**Related:** D01-W1-EC02-001/002/003; D02-W1-EC02-005; D04-W1-EC02-003; D05 FND-003–011/FND-028–029; Issue #521

## 1. Decision

Select **Option A — extend the existing trusted incident/application boundaries** as the preferred operational design direction, but extend it to represent exact Group/Company/Business scope **and a system-level unresolved-target case**. Do not implement the current Business-only low-level primitives as a shortcut. Preserve the current fail-closed denial behavior until all cross-domain and Owner-reserved prerequisites are accepted.

This is a design decision, not approval of a schema/API, permission, workload identity, physical storage topology, notification provider or production workflow.

## 2. Why the existing path is not yet a durable channel

Current-main source review establishes:

- `PlatformRuntime.with_foundation` composes the incident registry/outbox and Foundation on the same SQLite connection. The incident/outbox write therefore does not establish an independent failure domain from the Foundation audit append.
- `EventEnvelope` / `SQLiteEventOutbox` require a Business ID and use the same platform connection in the reference runtime. They do not represent FND-003's missing Business or a system-level unresolved target.
- `SQLiteIncidentRegistry.open_or_get` and `SQLiteInternalNotificationInbox.create_incident_notification` are low-level persistence primitives. They are not trusted application authorization boundaries.
- `IncidentApplicationService` has trusted read/list/transition operations but no trusted incident-create operation.
- `InternalNotificationService` has trusted read/transition operations but no trusted notification-create operation.
- `SLABreachIncidentEventHandler` is a source-specific SLA consumer with an exact SLA schema. It must not be reused by fabricating an SLA breach for an audit append failure.
- The current Business-only scope model cannot safely represent FND-003 when the requested Business does not exist. A raw actor string from the compatibility path is not a TrustedRequestContext and must never become a trusted incident actor.

Therefore the current low-level incident/outbox/inbox code is not an accepted durable denial-gap path.

## 3. Selected operational record model

Use the existing Operations Incident Registry as the operational system of record, extended through its trusted application boundary and scope model. Do not create a parallel exception queue or a second authoritative audit history.

A future gap record is a **pointer to an unconfirmed source audit event**, not a replacement AuditEvent, witness event or business mutation. The exact source event ID and immutable fingerprint from D02 are the deduplication/reconciliation identity. Do not generate a replacement event ID or retry the authorization decision.

Candidate record fields, subject to D04 approval:

| Field | Purpose / constraint |
|---|---|
| `source_event_id` | Exact original EC-02 event ID; unique idempotency key. |
| `source_fingerprint` | Exact D02 canonical immutable-event fingerprint; detects same-ID/different-content conflict. |
| `source_family` | Closed producer family: FND-003–011 or FND-028–029. |
| `scope_kind` | Exact typed `GROUP`, `COMPANY`, `BUSINESS` or `SYSTEM_UNRESOLVED_TARGET`. |
| `scope_ref` | Exact scope reference only where it is proven and D04-approved; otherwise absent. Never invent a Business or derive a Group from a missing Business. |
| `failure_code` | Closed technical code: append rejected, acknowledgement unknown, receipt mismatch, content conflict, adapter unavailable or invalid event envelope. No raw exception text. |
| `observed_at` | UTC observation time. |
| `state` | `OPEN`, `RECONCILED`, `CONFLICT` or `UNRESOLVED`; state transitions are append/evidence-backed. |

The candidate record does not copy raw actor IDs, permission payloads, request/business payloads, exception strings, tracebacks, credentials, tokens, provider responses or commercial documents. Actor provenance may be represented only as a closed source-kind label (trusted employee, raw compatibility actor, virtual agent, worker, or unknown) until D04 approves any narrower reference.

## 4. Scope and actor rules

- FND-028/029 and other resolvable scoped events must carry the original typed Group/Company/Business Scope. Do not parse opaque scope strings or broaden scope.
- FND-003 must use `SYSTEM_UNRESOLVED_TARGET`; it has no valid Business object. Do not create a placeholder Business, use an empty/fake Business ID, or infer a parent Group.
- Raw compatibility actor IDs are not trusted principals. The gap record is created by an authenticated system/source identity, never by impersonating the denied actor.
- A system-level D01 Operations queue or role must be proven to exist and authorized for `SYSTEM_UNRESOLVED_TARGET`. No such membership is inferred from a Business-scoped role queue.

## 5. State and reconciliation behavior

1. The authorization source returns the original DENIED / NOT_FOUND result unchanged.
2. If the Foundation append is REJECTED, UNKNOWN, mismatched or unavailable, the source may attempt the accepted trusted gap-record handoff using the original event ID and fingerprint.
3. Gap-record creation is idempotent by `source_event_id`. Same identity + same immutable content returns the existing record; same identity + different fingerprint/scope is CONFLICT and must not overwrite.
4. A read-only reconciler queries the exact original event ID and compares the exact fingerprint. Exact match permits `RECONCILED`; proven absence may remain OPEN for an explicitly approved operational follow-up; partial/stale/unavailable lookup remains UNKNOWN/UNRESOLVED.
5. No blind retry, new audit event ID, authorization replay, protected-operation retry, permission grant, or automatic repair is permitted.
6. Incident creation, local inbox creation and external delivery are distinct outcomes. A local notification row is not an external alert or human acknowledgement.
7. If the gap channel itself is unavailable, preserve the original denial and retain UNKNOWN/degraded status. Do not claim a durable record was created.

## 6. Failure-domain requirement

The gap record must be durably acknowledged by a store/failure domain independent of the failing Foundation audit transaction/store. The current shared SQLite connection does not satisfy that requirement. A second connection to the same file is not, by itself, proof of independent physical durability.

The design may reuse the existing incident/outbox system only when it is configured behind a separately verified storage boundary and the trusted system-scope application contract is proven. No database, broker, provider, KMS, monitoring service, credential or physical topology is selected here. Production selection/activation remains an Owner-reserved gate.

## 7. Required cross-domain acceptance before implementation

| Function | Required decision/evidence |
|---|---|
| D02 | Exact source event identity/fingerprint, no-retry semantics, append status/read-back and same-identity reconciliation. D02-W1-EC02-005 supplies bounded source semantics only. |
| D05 | Classify the operational gap record/action; approve exact system capability/permission treatment and system-scope queue authority. No permission ID is invented here. |
| D04 | Approve gap-record field allowlist, actor/scope reference minimization, access, retention/export and legal-hold treatment. No retention value is invented here. |
| Architecture/Security | Prove trusted source identity, system/unresolved scope, independent failure domain, same-ID conflict handling, transaction coupling and recovery boundaries. |
| Owner | Select/approve any production storage/provider, workload credential, external alert, staffing/queue appointment or deployment. |

Minimum tests: original denial preservation; FND-003 system-unresolved scope; exact Group/Company/Business scope; raw actor cannot impersonate system; same-ID/same-fingerprint idempotency; same-ID/different-fingerprint conflict; independent-store outage; lost acknowledgement with exact read-back; incident/notification split outcomes; no raw payload leakage; no automatic retry.

## 8. Disposition

- **Selected:** Option A as a logical design direction, extended for System/Unresolved Target scope.
- **Rejected as a current implementation shortcut:** direct low-level incident/inbox writes, same-connection outbox as independent durability, and SLA breach handler reuse.
- **Current behavior:** log-only best-effort diagnostic; original denial remains in force.
- **Implementation:** NOT AUTHORIZED by this design decision.
- **D01 operational closure:** OPEN until the trusted application boundary and independent durable handoff are implemented and tested.
- **W0/W1/W2:** W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.

This decision records a durable design direction without claiming a durable path exists today.


## 9. Cross-domain logical contract acceptance amendment — 2026-12-13

The previously open logical prerequisites are now decided, without authorizing runtime:

- **D05-W1-EC02-002** classifies the system-only `foundation.authorization.denial_gap.record` capability / `authorization.denial_gap.record` operation on `authorization_denial_gap` as an EC-02 FOUNDATION_ONLY supplemental Operations record. It creates no user permission, no AuditEvent and no external notification.
- **D04-W1-EC02-004** approves the minimized record allowlist, exact scope tuple rules and closed source-family/failure/state vocabularies. Retention, deletion, legal hold and export remain open.
- **D02-W1-EC02-006** accepts original source-event ID + exact D02 fingerprint idempotency and a typed Operations receipt. Only an exact durable receipt from a separately verified Owner-approved failure domain can establish durable visibility. No STAGED receipt, same-file second connection or retry/replay is accepted.
- **ARCHSEC-W1-EC02-006** reviewed the logical contract with conditions; this is internal challenge, not independent assurance.
- **D01-W1-EC02-005** accepts the logical record/receipt contract but explicitly leaves runtime NOT AUTHORIZED.

The remaining blockers are the Owner-reserved physical failure-domain/backup/restore topology, issuance and production binding of a dedicated authenticated system principal, trusted Operations create/read-back implementation and failure-injection/restart evidence, D02 R8 injected caller bindings, and the 11 D05 row-level source/composition proofs. The original denial behavior is unchanged. W0/W1/W2 gates remain unchanged.


## 9. Cross-domain logical contract acceptance amendment — 2026-12-13

The previously open logical prerequisites are now decided, without authorizing runtime:

- **D05-W1-EC02-002** classifies the system-only `foundation.authorization.denial_gap.record` capability / `authorization.denial_gap.record` operation on `authorization_denial_gap` as an EC-02 FOUNDATION_ONLY supplemental Operations record. It creates no user permission, no AuditEvent and no external notification.
- **D04-W1-EC02-004** approves the minimized record allowlist, exact scope tuple rules and closed source-family/failure/state vocabularies. Retention, deletion, legal hold and export remain open.
- **D02-W1-EC02-006** accepts original source-event ID + exact D02 fingerprint idempotency and a typed Operations receipt. Only an exact durable receipt from a separately verified Owner-approved failure domain can establish durable visibility. No STAGED receipt, same-file second connection or retry/replay is accepted.
- **ARCHSEC-W1-EC02-006** reviewed the logical contract with conditions; this is internal challenge, not independent assurance.
- **D01-W1-EC02-005** accepts the logical record/receipt contract but explicitly leaves runtime NOT AUTHORIZED.

The remaining blockers are the Owner-reserved physical failure-domain/backup/restore topology, issuance and production binding of a dedicated authenticated system principal, trusted Operations create/read-back implementation and failure-injection/restart evidence, D02 R8 injected caller bindings, and the 11 D05 row-level source/composition proofs. The original denial behavior is unchanged. W0/W1/W2 gates remain unchanged.
