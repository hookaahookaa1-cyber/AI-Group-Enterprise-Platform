# D02 EC-08 — TIA ToolBroker Source-Transition Identity Design

**Date:** 22 December 2026  
**Scope:** exact producer action `tia.tool.invoke`; the eight Owner-selected immutable semantic rows  
**Status:** FOUNDATION PORT + SOURCE OUTBOX + POSTGRESQL INVOCATION LEDGER + TOOLBROKER COMPOSITION IMPLEMENTED / CROSS-DOMAIN ACCEPTANCE OPEN  
**Related:** `W1_D02_EC08_DECISION_DEPENDENCY_LEDGER_2026-12-18.md`; `W1_D02_EC08_TOOLBROKER_SEMANTIC_TRANSITION_CONTRACT_PROPOSAL_2026-12-14.md`; `EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`; `D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`.

## 1. Decision summary

Select a **durable source-transition intent ID** as the concrete producer identity input for the internal EC-08 design:

- `source_system = "tia.tool_broker"`
- `source_event_id = "tia.tool.invoke:v1:<intent_uuid>"`
- `producer_event_name = "tia.tool.invoke"` remains the fixed Foundation producer action; the selected semantic transition is carried in the envelope `outcome` field, not by inventing per-outcome producer actions.
- `intent_uuid` is deterministically derived once per semantic transition: a domain-separated, length-framed SHA-256 transition-key digest is mapped through UUIDv5 using the fixed URL namespace. The raw transition key is not persisted; only its digest is stored. Repeated delivery/recovery of the same transition therefore resolves to the same source identity.
- The exact canonical immutable envelope and occurrence timestamp are persisted with that intent. A retry must not reconstruct them from current task state or generate a new timestamp.
- Foundation identity remains the pair `(source_system, source_event_id)`; the versioned prefix is a readable namespace, not a substitute for the source-system field.

The transition key is a semantic, versioned tuple rather than any one task/attempt/idempotency/correlation/payload/outcome field. It must include a fresh observation discriminator for every distinct cached READ_ONLY replay and every independently observed denial. This prevents repeated replay observations from collapsing to one identity while making retries of the same transition stable.

The design is selected as the internal technical direction for further contract work. It is **not** a D02 cross-domain acceptance, D04 field approval, D05 actor/scope/witness approval, Foundation API/schema approval, or permission to change runtime behavior.

## 2. Why durable intent is required

The selected source rows include both invocation lifecycle events and observations that can occur more than once:

- `started`, `completed`, `outcome_unknown` and `not_executed_before_provider` relate to a particular invocation lifecycle.
- `not_executed_destination_fence_unavailable`, `not_executed_fence_unavailable` and `not_executed_stale_lease` can be observed before a normal invocation claim is durably established.
- Each `idempotent_replay` is a distinct cached-result retrieval observation, even though the underlying invocation identity is unchanged.

The current invocation key `(task_id, tool_ref, idempotency_key)` is the logical identity of the tool operation, not the identity of every semantic transition or every replay observation. `attempt_id` is optional and only authoritative when supplied by a governed lease. `correlation_id` is not causation or uniqueness. The current UUID-per-sink-call is not retry-stable.

A source-owned durable intent supplies the missing identity and freezes the exact event content before delivery.

## 3. Source outbox boundary

PR #1944 implements one TIA source-side delivery-intent/outbox component, `tia_tool_audit_outbox`, for the selected rows. It is **not** a second audit system of record.

Its responsibilities are limited to:

1. Persist one deterministic intent ID, source event name, exact immutable envelope bytes, schema/canonicalization version, source occurrence timestamp and delivery state.
2. Enforce uniqueness of the semantic transition digest and intent ID, plus immutable-content equality.
3. Preserve the same intent through append acknowledgement loss, retry and process restart.
4. Retain enough state to reconcile the same Foundation event by exact identity; never allocate a replacement ID for an unresolved intent.
5. Keep source execution state, Foundation append state and delivery state as separate dimensions.

It must not become a general audit-history query store, duplicate Foundation event journal, independent witness, operator queue or external notification service. The authoritative audit record remains Foundation's single accepted system of record. No new parallel Foundation audit table is proposed.

The source outbox is necessary because the three selected fence-denial rows may precede a normal invocation claim and because multiple replay observations can share one invocation key. A single event-ID column on the invocation row cannot represent all eight rows without losing these distinctions. PR #1944 implements the outbox and typed Foundation relay; PR #1948 injects it into `PostgreSQLTIAToolInvocationLedger` and commits selected invocation transitions and source intents atomically on the exact same caller-owned connection. PR #1953 composes that ledger/outbox/relay with ToolBroker through `build_postgres_tia_tool_broker`; PR #1962 adds the optional TIA witness coordinator.

## 4. Identity and immutable-retry rules

| Property | Rule |
|---|---|
| Namespace | Fixed `source_system="tia.tool_broker"`; producer action remains `tia.tool.invoke`. |
| Event ID | `tia.tool.invoke:v1:<intent_uuid>`, where UUIDv5 is derived from the domain-separated transition-key SHA-256 digest. |
| Identity | Exact pair `(source_system, source_event_id)`. |
| Immutable content | Persist the complete canonical envelope once; compare full content, not digest alone. |
| Same ID + same content | Idempotent same-event retry/read-back. |
| Same ID + different content | CONFLICT; quarantine for Owner resolution; never overwrite. |
| New semantic transition | New transition key and deterministic intent ID. |
| New cached READ_ONLY replay observation | Include a fresh observation discriminator in the transition key; link to the original invocation only through an approved provenance reference. |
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

PR #1944 implements caller-owned `persist_in_current_transaction` and standalone `record` operations with exact transition-key read-back after a lost commit acknowledgement. PR #1948 then injects the outbox into `PostgreSQLTIAToolInvocationLedger` and persists typed intents in the same source transaction as selected claim, replay, completion and UNKNOWN transitions. PR #1953 supplies the explicit caller-owned PostgreSQL ToolBroker composition; PR #1958 exercises the full ToolBroker journey against the actual `PostgreSQLFoundationAuditStore` in disposable PostgreSQL. This proves bounded code/test integration, not production Foundation acceptance or full worker-runtime composition.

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

For all eight rows, the Foundation envelope keeps `producer_event_name="tia.tool.invoke"` fixed. The selected row name is carried in `outcome`; do not create a separate producer action name per outcome.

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

PR #1942 implements the typed Foundation append/read/resolve port on the **same authoritative Foundation `audit_events` table**:

1. Preserve the legacy audit API/readers during a compatibility transition.
2. Add nullable `source_system`, `source_event_id`, `schema_version` and full canonical `immutable_content BYTEA` through the new migration-component identity; preserve the old exact-ten-column v1 migration history/checksum.
3. Preserve legacy global `event_id` uniqueness through a domain-separated, length-framed SHA-256 compatibility mapping from the source identity pair.
4. Use a partial unique source-pair index and all-or-none typed columns; exact primary lookup is protected by an identity-scoped transaction advisory lock.
5. Compare full canonical immutable bytes. The adapter covers standalone commit-ack recovery and caller-owned STAGED/resolve semantics; incomplete lookup, replica uncertainty and unproven absence remain UNKNOWN.
6. Do not create `foundation_audit_contract_events` or another parallel Foundation audit table.

This is code-level implementation only. No production database migration was applied. The exact migration, receipt, legacy projection, uniqueness, transaction, complete-absence, restore/failover and Foundation-owned transaction semantics still require Foundation + Architecture/Security acceptance.

## 9. D01 interim operating disposition carried forward

The Owner accepted on 22 December 2026:

- temporary Owner-only fail-closed operations; no staffed queue, external alert transport, numeric SLA or on-call assumption;
- cached READ_ONLY replay Option A: fresh exact actor/scope authorization, cached result only, no adapter/provider re-entry, a distinct stable replay-observation identity, and the earlier terminal append remains UNKNOWN until authoritative same-identity resolution.

This is an interim Owner disposition, not independent D01 acceptance or Foundation/Architecture-Security acceptance. It changes no runtime behavior. Any failure of the replay observation's own append must remain a separate append-UNKNOWN dimension; this design does not silently resolve it by the earlier terminal event.

## 10. Implementation status and remaining closure

1. PR #1942 implements the generic Foundation typed PostgreSQL append/read/resolve port on the existing `audit_events` table. No production database migration was applied.
2. PR #1944 implements the PostgreSQL TIA source outbox and typed Foundation relay. PR #1945 adds the outbox tests to the PostgreSQL conformance workflow and aligns the allowed `outcome` values with the exact eight D02-selected rows. PR #1946 fixes the envelope contract: fixed `producer_event_name="tia.tool.invoke"`; selected row belongs in `outcome`.
3. PR #1948 implements exact-connection atomic outbox writes alongside selected invocation transitions; PR #1953 composes the invocation ledger, source outbox, typed Foundation relay and ToolBroker; PR #1958 verifies a disposable-PostgreSQL ToolBroker journey against the real Foundation audit-store adapter. The builder is caller-owned and opt-in; it does not automatically enter the worker runtime or authorize activation.
4. D01 interim Owner-only operations and cached READ_ONLY Option A are accepted, but this is not independent D01 operational acceptance.
5. D04 field allowlist, size bounds, canonicalization/version lifecycle, retention, deletion, legal hold and export rules remain conditional/open.
6. D05 exact actor/effect enforcement and independent witness obligations remain cross-domain gates. Role-only attribution remains UNKNOWN / NOT_PROVABLE.
7. Foundation and Architecture/Security still need to accept the concrete API/receipt, primary read-back, complete-absence proof, transaction ownership, failure-domain, restore/failover and witness model before activation.

## 11. Explicit non-authorization

PRs #1942 and #1944 add code and migration files; no production database migration was applied, no TIA ToolBroker sink was activated, and no external delivery, credential, provider behavior, deployment or production release occurred. This document does not close D01/D04/D05 or Foundation/Architecture-Security acceptance, and does not authorize runtime activation or gate closure.

## 12. PR #1944 — PostgreSQL TIA ToolBroker source outbox and Foundation relay — 22 December 2026

- Merged as `8c204f56ccc6d774459b42c0a9f9699f1ae33cf2`.
- Added `tia_tool_audit_outbox` in TIA migration `0020`, with immutable canonical envelope bytes and a deterministic semantic transition identity.
- The transition-key SHA-256 is domain-separated and length-framed; UUIDv5 maps the digest to `tia.tool.invoke:v1:<intent_uuid>`. The raw transition key is not stored.
- Delivery state is independent from invocation/business state: PENDING → DELIVERED or QUARANTINED. The database protects the source preimage, terminal delivery metadata and deletion; attempt metadata is monotonic.
- The relay uses a session-level advisory lock, does not hold a TIA transaction across Foundation I/O, and acknowledges only an exact Foundation `COMMITTED` receipt. Conflict, rejection and UNKNOWN are quarantined with bounded codes.
- The original PR #1944 exact-head PostgreSQL Conformance run passed 675 tests, but its explicit test list did not yet include the new outbox module. That result is not counted as outbox-specific validation; PR #1945 closes this workflow-coverage gap.
- At the time of PR #1944 merge, not yet wired into the invocation ledger or ToolBroker. Superseded by PR #1948 (atomic invocation/outbox transitions), PR #1953 (ToolBroker typed-audit composition) and PR #1958 (real Foundation PostgreSQL audit-store journey in disposable schemas). No production migration or runtime activation.



## 13. PR #1945 — exact D02 outcome allowlist and PostgreSQL test coverage — 22 December 2026

- Merged as `659257eac8f6f2cd1ab4219626ab7b30a0ee5c30`.
- The outbox adapter accepts exactly the eight selected semantic outcomes: `not_executed_destination_fence_unavailable`, `not_executed_fence_unavailable`, `not_executed_stale_lease`, `idempotent_replay`, `started`, `not_executed_before_provider`, `outcome_unknown`, and `completed`.
- Generic pre-entry denials and invocation claim-conflict/reconciliation branches remain excluded, matching D02.
- Added `tests/test_tia_postgres_tool_audit_outbox.py` and the outbox module/source paths to the PostgreSQL conformance workflow's explicit path filters and test command.
- Exact-head PostgreSQL Conformance passed **687 tests**, including all new outbox tests. TIA Runtime, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger succeeded.

## 14. PR #1946 — fixed producer action / outcome separation — 22 December 2026

- Merged as `bb884f6a72a85b87111dd6e1015848a6786d839a`.
- The envelope keeps `producer_event_name="tia.tool.invoke"` fixed to the accepted Foundation producer action.
- The eight selected semantic transition rows are carried in `outcome`; they are not separate producer action names.
- Conformance tests reject an invented producer action and reject outcomes outside the exact eight-row allowlist.
- Exact-head PostgreSQL Conformance passed **687 tests**; TIA Runtime, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger succeeded.
- PR #1948/#1953/#1958 subsequently complete bounded source-transition atomicity, ToolBroker typed-relay composition and disposable-PostgreSQL Foundation-store journey. No production migration, live Foundation service activation or worker-runtime activation.



## 15. PR #1948 — atomic source intent / invocation transitions — 22 December 2026

- Merged as `0c521f89df8dcde00bdaa8f0f4e9b56fe655deee`.
- `PostgreSQLTIAToolInvocationLedger` accepts an injected `PostgreSQLTIAToolAuditOutbox` only when both share the exact same connection object.
- Typed intents are persisted in the same transaction as `started` claim, cached READ_ONLY replay observation, `completed`, `not_executed_before_provider`, and `outcome_unknown` transitions. Repeated UNKNOWN and lost COMMIT acknowledgement require exact intent read-back/proof.
- The SQLite reference ledger rejects typed intents explicitly. PostgreSQL tests cover atomicity/rollback, outbox conflict, fenced replay identity, exact connection ownership and commit-ack ambiguity.
- Exact-head checks: PostgreSQL Conformance **695 passed**; TIA Runtime, Tool Broker, Provider Integration, Final Enterprise Batch Acceptance, D02-L/D05 census and Project Activity Ledger succeeded.
- PR #1953 wires the typed relay into the PostgreSQL ToolBroker builder; PR #1958 exercises the started/completed journey against the actual Foundation PostgreSQL audit store with exact read-back. PR #1959 enforces D05 effect-class behavior; PR #1962 integrates the optional TIA witness coordinator. The builder still requires caller-supplied dependencies and does not activate the full Agent Runtime. Adapter entry remains gated on the required exact Foundation COMMITTED receipt and, for WITNESS_REQUIRED effects, the exact committed TIA witness receipt.
- D04 final provenance allowlist is not accepted. Owner decision brief: `D04_EC08_TIA_TYPED_ENVELOPE_PROVENANCE_OWNER_DECISION_2026-12-22.md`.
- No production migration, external delivery activation, deployment or runtime release.
