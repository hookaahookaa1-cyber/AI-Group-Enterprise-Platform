# W1 D01 — EC-02 Denial-Audit Append Failure Operational Channel Gap (2026-12-10)

**Evidence baseline:** `main` at `33e36e84f87bdb8899fcc36a0fb399ce9f9eae94`  
**Policy reference:** D05-W1-EC02-001 — authorization allow/deny/target-not-found evidence and separate operational exception handling  
**Operational reference:** `D01_W1_AUDIT_ACKNOWLEDGEMENT_QUARANTINE_INCIDENT_STATE_MODEL_DRAFT.md` (DRAFT / NOT OPERATIONALLY ACCEPTED)  
**Status:** D01 OPERATIONAL DESIGN GAP REVIEW — PROPOSAL ONLY; NO NEW CHANNEL OR API AUTHORIZED  
**Purpose:** determine whether the current incident/notification application boundaries can receive an EC-02 denial-audit append failure signal without direct low-level persistence writes or a parallel exception queue.

## 1. Current condition

Current `ScopedAccessMixin._append_denial_audit` is deliberately best-effort:
- it attempts the denial AuditEvent append;
- catches the append exception;
- emits only a fixed failure code and exception type through the logger;
- suppresses a logger-handler exception;
- preserves the original `AccessDeniedError` or `RecordNotFoundError`.

This preserves the authorization decision, but it does not establish that the denial event was persisted or that an operator was notified. The operational fact is:

| Dimension | Result after denial append failure |
|---|---|
| Authorization/business result | DENIED / NOT FOUND — known and preserved |
| Foundation denial event | UNKNOWN / NOT PROVEN |
| Diagnostic log | Best-effort attempt only; delivery/retention not proven |
| Incident record | NOT CREATED by the current denial helper |
| Internal notification | NOT CREATED by the current denial helper |
| External notification | NOT ATTEMPTED / NOT AUTHORIZED |

A failed denial append must never turn a denial into an allow, and the absence of a durable denial event must not be represented as proof that no denial occurred.

## 2. Current-main application-boundary evidence

| Source | Blob SHA | Current capability |
|---|---|---|
| `src/group_foundation/scoped_access.py` | `1e7d4f7e26d07f1a93a80c2fcdec26aa67b4d748` | Best-effort denial append and safe diagnostic; no incident/notification call |
| `src/group_foundation/access_control.py` | `33c03729b86a7256a9b84586ca99ec4678a035a3` | Business-scoped allow/deny decision; no operational exception handoff |
| `src/ai_group_platform/incidents.py` | `921bec7b94b28685a8214bb1c7b9d99edb81f959` | Low-level `SQLiteIncidentRegistry.open_or_get`, get/list/transition |
| `src/ai_group_platform/incident_workflow.py` | `759af8bc0da41b3bc2821beb1833e542cea15db9` | Trusted exact-Business get/list/transition only |
| `src/ai_group_platform/internal_notifications.py` | `0de0f95ef98f796dbd9d5a9f4208fcc7915f3cfe` | Low-level inbox create; trusted service list/acknowledge/resolve only |
| `src/group_operating_systems/tasks/sla_incident_linkage.py` | `2fa527946421aec7aee7bfb6c61a6ec8548b2314` | Dedicated confirmed-SLA-breach event handler |
| `src/group_operating_systems/tasks/sla_incident_worker.py` | `01ba48dc2a00be59ed266a2c34a1d8624a9619e4` | Dedicated SLA outbox worker |

## 3. Existing incident service is not a trusted creation boundary

`SQLiteIncidentRegistry.open_or_get` is a low-level persistence operation:
- it accepts Business, service, fingerprint, severity, reason code and optional incident ID;
- it deduplicates active incidents by `(business_id, service_id, fingerprint)`;
- its default incident ID and opened event ID are random;
- it accepts `commit=False` for a caller-owned transaction;
- it has no TrustedRequestContext, actor authorization, exact typed Scope, source-event receipt or source-specific policy validation.

The trusted `IncidentApplicationService` currently exposes only:
- `get` under `operations.incident.read`;
- `list_active` under `operations.incident.read`;
- `transition` under status-specific acknowledge/mitigate/resolve/close permissions.

It has no trusted `open`, `create` or `open_or_get` method. There is no approved create permission identifier or source-event idempotency contract in this service. Calling `SQLiteIncidentRegistry.open_or_get` directly from the Foundation denial helper would bypass the trusted application boundary and is prohibited by the D01 draft.

## 4. Existing notification service is not a trusted creation boundary

`SQLiteInternalNotificationInbox.create_incident_notification` is a low-level write:
- derives `notification_id` as `NTF- + source_event_id`;
- uses `INSERT OR IGNORE` and a unique key on `(source_event_id, recipient_kind, recipient_ref)`;
- reads the matching row and returns it;
- does not compare the existing row's Business, Group, Company, incident ID or notification type with the new request before returning it.

Therefore, an idempotency-key collision with different immutable notification content is not proven to fail closed at this low-level boundary.

The trusted `InternalNotificationService` currently exposes only:
- `list_inbox` under `operations.notification.read`;
- `transition` under `operations.notification.acknowledge` or `operations.notification.resolve`;
- exact Business-scope checks and role-queue membership checks.

It has no trusted create method. Directly calling the inbox's low-level creation method from `_append_denial_audit` would bypass trusted context, exact-scope authorization and role-queue policy, and is prohibited by the D01 draft.

## 5. SLA breach linkage is not a generic exception channel

The existing `SLABreachIncidentEventHandler`:
- accepts only `operations.sla.breach.confirmed` schema version 1;
- validates an exact payload key set, Business envelope match, Group/Company/Business fields, evidence references and SLA version;
- opens/deduplicates an incident, records an inbox marker and optionally creates an internal notification inside one caller-owned SQLite transaction;
- is consumed by a dedicated SLA incident outbox worker.

It is a source-specific SLA workflow. Do not fabricate an SLA breach envelope to report a Foundation audit append failure, and do not widen its event schema implicitly. A future generic operational exception event would need its own exact event type, schema, producer identity, scope and consumer contract.

## 6. D01 operational interpretation

For an EC-02 denial append failure:
1. Preserve the original authorization result as DENIED or NOT_FOUND.
2. Track the denial-event delivery state separately as UNKNOWN / NOT_PROVEN.
3. Do not retry with a new random event ID; D02 stable identity and exact read-back are prerequisites for same-event reconciliation.
4. Do not grant access, retry the protected operation, create a new permission grant or treat the denial as a business mutation.
5. Do not claim that a log entry is an incident, an incident is an alert, or a local notification is externally delivered.
6. Keep the affected evidence boundary and exact Group/Company/Business scope narrow.
7. Preserve actor provenance: trusted employee ID, raw compatibility actor, virtual-agent employee ID, worker ID and principal ID are not interchangeable.

The lower-level raw-actor compatibility method `AccessController.require(actor_id, ...)` does not receive a TrustedRequestContext. It cannot safely create a trusted exact-scope incident using the raw actor string as a trusted identity. Any future operational signal from that path requires a separately accepted system/source identity and bounded scope contract; no such identity is invented here.

## 7. Options for D01/D02/Architecture decision

### Option A — Extend the existing trusted application boundaries (recommended for design review)

Add a trusted, exact-scope, idempotent creation method to `IncidentApplicationService`, and a trusted role-queue creation method to `InternalNotificationService`. Both would:
- require a verified TrustedRequestContext and exact typed Scope;
- use an approved permission identifier (not selected by this note);
- bind a stable source-event/exception identity to complete immutable incident/notification content;
- compare same-identity existing content and fail closed on conflict;
- use the existing shared transaction only where all participating repositories share the same connection;
- distinguish incident creation, local notification creation and any external delivery result;
- preserve source actor/operation references without raw exception text, secrets or provider payloads.

This reuses existing registries/inboxes and does not create a parallel queue. It still requires D01/D02/D05/D04 and Architecture/Security acceptance, a trusted system/source identity decision for lower-level producers, exact permissions, and transaction/recovery tests.

### Option B — Emit a typed operational exception event through the existing platform outbox

Define a new bounded event contract for Foundation audit-delivery UNKNOWN, then consume it through an existing event/outbox worker and the trusted incident/notification creation boundary.

This preserves producer isolation but introduces a new event type, schema, identity, outbox mapping, consumer and retry/recovery path. It is not a “free” use of the existing SLA handler and is more complex than Option A. It requires separate D02/D01/D05/D04/Architecture acceptance.

### Option C — Retain log-only best-effort handling

This is the current behavior. It preserves denial semantics and avoids unsafe low-level writes, but does not satisfy the D05 requirement for a separate operational exception channel or prove durable handling. It may remain a temporary fail-closed behavior while the approved channel is unavailable; it is not W1 operational closure.

**Recommendation:** use Option A as the smallest design direction for cross-domain review, while retaining current fail-closed denial behavior until the trusted boundary and D02 append contract are accepted. This is a recommendation, not an accepted D01 decision.

## 8. Required decisions and tests before implementation

| Owner | Decision/evidence required |
|---|---|
| D01 | Whether to use Option A; what constitutes an operationally actionable append failure; dedupe/aggregation, quarantine scope, coordinator and role-queue handoff; no numeric severity/threshold invented |
| D02 | Stable source event identity, typed append result, exact same-event read-back, transaction ownership, safe failure code and source-to-incident/notification identity mapping |
| D05 | Exact permission identifiers and policy treatment for incident/notification creation; classification of the operational exception record; no implicit Owner authority |
| D04 | Field allowlist, actor/scope/source references, minimization, retention, access, export and legal-hold treatment |
| Architecture/Security | Trusted system/source identity, exact scope, common failure domain, same-identity conflict behavior, transaction coupling and recovery boundaries |
| Owner | Any production activation, external alert provider, staffing/queue appointment, paid service or deployment remains separately reserved |

Minimum tests:
- denial remains DENIED/NOT_FOUND when Foundation append fails;
- append failure creates a separately observable UNKNOWN only through the accepted trusted channel;
- missing/invalid TrustedRequestContext or scope fails closed;
- raw actor strings cannot be promoted to trusted incident actors;
- same source identity + same immutable content is idempotent;
- same source identity + changed scope/incident/recipient/content is a conflict;
- incident commit succeeds but notification commit fails, and vice versa, with exact transaction outcome;
- lost commit acknowledgement is resolved by exact same-identity read-back;
- role-queue membership is checked at exact Business scope;
- local notification creation is not reported as external delivery;
- no raw exception message, traceback, credential, token or provider payload enters the incident/notification record.

## 9. Non-authorization and status

- Current EC-02 denial behavior: original denial preserved; denial AuditEvent delivery may be UNKNOWN; diagnostic logging is best-effort.
- Trusted incident creation: NOT PRESENT.
- Trusted notification creation: NOT PRESENT.
- Low-level incident/inbox creation: PRESENT, but not an acceptable substitute for trusted application boundaries.
- SLA incident linkage: source-specific and not reusable as a generic audit exception channel.
- Option A: RECOMMENDED FOR DESIGN REVIEW ONLY; NOT ACCEPTED.
- No new event schema, queue, API, permission, identity, notification provider, severity, staffing, retention, external alert, deployment or production behavior is approved.
- W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2.

Documentation/source review only. No runtime, API, schema, permissions, incident/notification behavior, credentials, provider, key, retention, export, deployment or external action is changed or authorized.


## 10. Current-main decision supersession — 2026-12-13

D01-W1-EC02-004 now selects Option A as the logical design direction, extended for Group/Company/Business and SYSTEM_UNRESOLVED_TARGET scope. The original source event ID and D02 fingerprint are the only idempotency/reconciliation identity; no retry, replacement event or authorization replay is allowed. The original denial remains primary. The current same-connection SQLite incident/outbox and Business-only trusted APIs are insufficient; a separately verified failure domain, trusted system/source identity, D05/D04 approval and Owner-reserved production topology remain open. See `D01_W1_EC02_DENIAL_GAP_OPERATIONAL_DESIGN_DECISION_2026-12-13.md`. The design is accepted with conditions only; no runtime implementation or durable channel is claimed.
