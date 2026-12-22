# D02 EC-08 — TIA ToolBroker Source-Transition Identity Design

**Date:** 22 December 2026  
**Scope:** exact producer action `tia.tool.invoke`; the eight Owner-selected immutable semantic rows  
**Status:** INTERNAL TECHNICAL DESIGN DIRECTION / CROSS-DOMAIN ACCEPTANCE REQUIRED / NO IMPLEMENTATION AUTHORIZATION  
**Related:** `W1_D02_EC08_DECISION_DEPENDENCY_LEDGER_2026-12-18.md`; `W1_D02_EC08_TOOLBROKER_SEMANTIC_TRANSITION_CONTRACT_PROPOSAL_2026-12-14.md`; `EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`; `D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`.

## 1. Decision summary

Select a **durable source-transition intent ID** as the concrete producer identity input for the internal EC-08 design:

- `source_system = "tia.tool_broker"`
- `source_event_id = "tia.tool.invoke:v1:<intent_uuid>"`
- `intent_uuid` is generated once for one semantic transition, persisted durably before the Foundation append attempt, and reused unchanged for append retry, exact lookup, process restart and recovery.
- The exact canonical immutable envelope and occurrence timestamp are persisted with that intent. A retry must not reconstruct them from current task state or generate a new timestamp.
- Foundation identity remains the pair `(source_system, source_event_id)`; the versioned prefix is a readable namespace, not a substitute for the source-system field.

This is preferred over deriving an event ID directly from task ID, attempt ID, idempotency key, correlation ID, payload digest or outcome. Those values describe the invocation or its provenance; none alone is a durable identity for every selected semantic transition. A deterministic hash of those values would also collapse repeated cached READ_ONLY observations unless another durable observation discriminator were added.

The design is selected as the internal technical direction for further contract work. It is **not** a D02 cross-domain acceptance, D04 field approval, D05 actor/scope/witness approval, Foundation API/schema approval, or permission to change runtime behavior.

## 2. Why durable intent is required

The selected source rows include both invocation lifecycle events and observations that can occur more than once:

- `started`, `completed`, `outcome_unknown` and `not_executed_before_provider` relate to a particular invocation lifecycle.
- `not_executed_destination_fence_unavailable`, `not_executed_fence_unavailable` and `not_executed_stale_lease` can be observed before a normal invocation claim is durably established.
- Each `idempotent_replay` is a distinct cached-result retrieval observation, even though the underlying invocation identity is unchanged.

The current invocation key `(task_id, tool_ref, idempotency_key)` is the logical identity of the tool operation, not the identity of every semantic transition or every replay observation. `attempt_id` is optional and only authoritative when supplied by a governed lease. `correlation_id` is not causation or uniqueness. The current UUID-per-sink-call is not retry-stable.

A source-owned durable intent supplies the missing identity and freezes the exact event content before delivery.

## 3. Source outbox boundary

Use one TIA source-side delivery-intent/outbox component for the selected rows. It is **not** a second audit system of record.

Its responsibilities are limited to:

1. Persist one intent ID, source event name, exact immutable envelope bytes, schema/canonicalization version, source occurrence timestamp and delivery state.
2. Enforce uniqueness of the intent ID and immutable-content equality.
3. Preserve the same intent through append acknowledgement loss, retry and process restart.
4. Retain enough state to reconcile the same Foundation event by exact identity; never allocate a replacement ID for an unresolved intent.
5. Keep source execution state, Foundation append state and delivery state as separate dimensions.

It must not become a general audit-history query store, duplicate Foundation event journal, independent witness, operator queue or external notification service. The authoritative audit record remains Foundation's single accepted system of record. No new parallel Foundation audit table is proposed.

The source outbox is necessary because the selected denial rows may precede the invocation ledger claim and because multiple replay observations can share one invocation key. A single event-ID column on the invocation row cannot represent all eight rows without losing these distinctions.

## 4. Identity and immutable-retry rules

| Property | Rule |
|---|---|
| Namespace | Fixed `source_system="tia.tool_broker"`; producer action remains `tia.tool.invoke`. |
| Event ID | `tia.tool.invoke:v1:<intent_uuid>`, generated once and durably stored before append. |
| Identity | Exact pair `(source_system, source_event_id)`. |
| Immutable content | Persist the complete canonical envelope once; compare full content, not digest alone. |
| Same ID + same content | Idempotent same-event retry/read-back. |
| Same ID + different content | CONFLICT; quarantine for Owner resolution; never overwrite. |
| New semantic transition | New intent ID. |
| New cached READ_ONLY replay observation | New intent ID for that observation; link to the original invocation only through an approved provenance reference. |
| Append retry / restart | Reuse the exact same intent ID, timestamp, canonicalization version and immutable bytes. |
| Unknown lookup | Keep the intent UNKNOWN; no replacement ID and no provider/tool re-entry. |

The UUID is an opaque durable source-intent key, not a claim that task or employee identity is globally unique. Contract version is explicit in the source event ID and must also be represented in the immutable envelope schema version.

## 5. Persistence and transaction ownership

- The source transition and its durable intent should be committed atomically in the TIA source database wherever they share one authoritative TIA transaction.
- For a pre-claim denial, persist the denial observation and intent in a short source-owned transaction before attempting Foundation append.
- For `started`, persist the intent after the invocation claim but before adapter entry. Adapter entry is permitted only after the Foundation start event has a typed authoritative `COMMITTED` receipt.
- For terminal events, preserve the completed/UNKNOWN/not-executed execution state independently from the Foundation append state. A terminal append failure never repeats an already-entered tool effect.
- For cached replay, create a new observation intent after fresh exact actor/scope authorization; never re-enter the adapter and never use the replay observation to resolve an earlier terminal append.
- Foundation append uses its own explicit transaction unless a genuinely shared caller-owned UoW is proven and accepted. The Foundation adapter must never silently commit a caller-owned transaction.
- No cross-store atomicity is assumed between TIA invocation/outbox state, Foundation audit, reconciliation case, provider effect or usage settlement.

If source-intent persistence itself fails, do not attempt a Foundation append with an ephemeral ID. Preserve the known execution decision, expose a bounded audit-intent persistence failure/UNKNOWN dimension, and retain the existing fail-closed/no-replay rules. This failure path requires explicit tests before implementation.

## 6. Selected rows and identity cardinality

| Selected row | Identity cardinality | Source-intent rule |
|---|---|---|
| `not_executed_destination_fence_unavailable` | One per observed denial transition | Persist a fresh intent for each source observation; do not derive from a task or lease ID alone. |
| `not_executed_fence_unavailable` | One per observed denial transition | Same; denial may precede invocation claim. |
| `not_executed_stale_lease` | One per observed stale-lease transition | Same; preserve attempt/worker references only when verified from the governed lease. |
| `idempotent_replay` | One per cached retrieval observation | Always a new intent ID; same invocation key does not deduplicate distinct retrievals. |
| `started` | At most one semantic start event for the accepted invocation claim | Persist one intent bound to that claim; all retries/read-backs reuse it. |
| `not_executed_before_provider` | One terminal event for the trusted pre-provider signal | Persist once for the exact invocation transition; no event from untrusted exception text. |
| `outcome_unknown` | One terminal event for the fresh `started → outcome_unknown` transition | Persist once; `ALREADY_UNKNOWN` repeats neither the hook nor terminal append automatically. |
| `completed` | One terminal event for the validated completed transition | Persist once after the durable invocation-ledger completion; terminal append recovery never repeats the effect. |

Generic pre-entry validation denials and invocation claim-conflict/reconciliation branches remain deferred exactly as selected. This design adds no new event classes.

## 7. Envelope projection remains a separate dependency

The identity mechanism does not finalize the envelope's fields. The following still require reconciliation against D04, D05 and Foundation's accepted API:

- `actor_ref` and `actor_kind`: worker/principal/employee/role remain distinct. A role-only actor may be recorded as a role reference but remains UNKNOWN / NOT_PROVABLE for attributable-actor closure under D05.
- `scope_ref`: preserve the exact trusted scope evidence. Do not collapse Business/Company/Group or infer ancestry from a single `scope_key`; the historical resolver/provenance contract remains open.
- `resource_type/resource_id`: task resource, with task ID stored once.
- `outcome`: closed source-native execution disposition; never append state.
- `policy_class_ref`: must point to the trusted D05 policy/effect decision, not a caller-supplied label.
- `provenance_refs`: only D04-approved conditional references (for example canonical tool, verified approval, governed attempt and any separately justified idempotency/digest reference). No raw payload, provider response, secret, exception, stack or unrestricted free text.
- `occurred_at`: source occurrence time, frozen in the intent; Foundation append time remains a separate fact.
- `correlation_id`: preserved as correlation only, never used as identity.

No new numeric bounds, retention period, legal hold, deletion, export or historical-read permission is inferred here.

## 8. Foundation PostgreSQL system-of-record direction

The current PostgreSQL Foundation store writes the legacy ten-column `audit_events` record and does not implement `FoundationAuditAppendPort`. The internal target is:

1. Implement the new port against the **same authoritative Foundation audit system of record**.
2. Preserve the legacy audit API/readers during a compatibility transition.
3. Extend the existing `audit_events` representation additively only if the accepted Foundation design proves that it can persist the complete source-namespaced immutable envelope and exact lookup identity without loss.
4. Do not create `foundation_audit_contract_events` or another parallel Foundation audit table as a production substitute.
5. Exact primary lookup must compare the complete canonical immutable envelope and return `FOUND_MATCH`, `FOUND_CONFLICT`, `NOT_FOUND_COMPLETE` or `UNKNOWN` only when its authoritative completeness semantics are proven.

The exact migration shape, legacy projection, uniqueness constraints, compatibility/read-path behavior, restore/failover semantics and Foundation-owned transaction reference remain unselected pending Foundation + Architecture/Security review.

## 9. D01 interim operating disposition carried forward

The Owner accepted on 22 December 2026:

- temporary Owner-only fail-closed operations; no staffed queue, external alert transport, numeric SLA or on-call assumption;
- cached READ_ONLY replay Option A: fresh exact actor/scope authorization, cached result only, no adapter/provider re-entry, a distinct stable replay-observation identity, and the earlier terminal append remains UNKNOWN until authoritative same-identity resolution.

This is an interim Owner disposition, not independent D01 acceptance or Foundation/Architecture-Security acceptance. It changes no runtime behavior. Any failure of the replay observation's own append must remain a separate append-UNKNOWN dimension; this design does not silently resolve it by the earlier terminal event.

## 10. Required closure before implementation

1. D04: confirm the exact minimal immutable field projection, optional provenance references, canonicalization/digest version, field grammars/bounds, prohibited content and lifecycle conditions.
2. D05: confirm actor kind, effect/policy class, exact scope provenance and witness requirement for the eight rows; retain role-only UNKNOWN.
3. D01: carry the accepted Owner-only handling and Option A into the detailed per-dimension runbook; decide any still-unresolved replay-observation append-failure caller behavior before runtime change.
4. Foundation + Architecture/Security: accept the same-system-of-record persistence shape, source namespace identity, exact primary read-back, complete-absence proof, caller-owned transaction behavior, commit ambiguity, restore/failover and failure-domain limits.
5. Then implement the TIA source intent/outbox, PostgreSQL Foundation port and ToolBroker sink migration as one integrated package with exact-head PostgreSQL fault/restart tests.
6. Keep #521, #1358 and #455 open/gated until their own exit criteria are evidenced.

## 11. Explicit non-authorization

This design changes no code, schema, API, permission, credentials, retention, external delivery, provider behavior, deployment or production state. It does not authorize a parallel Foundation audit table, production adapter, ToolBroker sink migration, runtime activation or gate closure.

**Result:** the next engineering increment is to complete the D04/D05 envelope projection and Foundation same-store migration contract against this durable source-intent identity. Do not implement a speculative adapter or claim EC-08 conformance.


## 12. PR #1944 — PostgreSQL TIA ToolBroker source outbox and Foundation relay — 22 December 2026

- Merged as `8c204f56ccc6d774459b42c0a9f9699f1ae33cf2`.
- Added `tia_tool_audit_outbox` in TIA migration `0020`, a single source outbox for all eight selected ToolBroker event classes.
- Stores the exact canonical typed envelope as immutable bytes; the raw semantic transition key is not stored. Its domain-separated SHA-256 digest maps through UUIDv5 to a deterministic `tia.tool.invoke:v1:<intent_uuid>`.
- Delivery state is independent from invocation/business state: PENDING → DELIVERED or QUARANTINED. The database protects the source preimage, terminal delivery metadata and deletion; attempt metadata is monotonic.
- The relay uses a session-level advisory lock, does not hold a TIA transaction across Foundation I/O, and acknowledges only an exact Foundation `COMMITTED` receipt. Conflict, rejection and UNKNOWN are quarantined with bounded codes.
- Exact-head PostgreSQL Conformance passed **675 tests**; TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger succeeded.
- Not yet wired into `PostgreSQLTIAToolInvocationLedger` or `ToolBroker`; source-transition atomicity remains the next engineering task. No production migration or runtime activation.

