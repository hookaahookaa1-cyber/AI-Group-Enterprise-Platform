# EC-08 ToolBroker — Owner Decision Brief: Typed Envelope Provenance

**Date:** 22 December 2026  
**Status:** OPTION A ACCEPTED BY OWNER on 22 December 2026; implementation in progress  
**Scope:** Final D04 field allowlist for the eight D02-selected `tia.tool.invoke` semantic rows, with the D05 actor/effect constraints carried forward.

## 1. Current verified implementation

- PR #1948 merged as `0c521f89df8dcde00bdaa8f0f4e9b56fe655deee`.
- `PostgreSQLTIAToolInvocationLedger` now accepts typed `TIAAuditIntent` values and persists them in the same PostgreSQL transaction as the matching invocation transition, requiring the exact same connection object as the source outbox.
- Atomic paths covered: initial claim + `started`; cached READ_ONLY claim + distinct `idempotent_replay`; `completed`; `not_executed_before_provider`; and `outcome_unknown`.
- Repeated UNKNOWN and lost COMMIT acknowledgement require exact source-intent proof. SQLite reference storage rejects typed intents rather than silently dropping them.
- Exact-head PostgreSQL Conformance passed **695 tests**; TIA Runtime, Tool Broker, Provider Integration, Final Enterprise Batch Acceptance, D02-L, D05 and Project Activity Ledger checks succeeded.
- The ToolBroker still uses its legacy sink. No ToolBroker envelope builder, relay-before-effect path or runtime injection was activated by PR #1948.

## 2. Decision boundary

The source identity algorithm and eight semantic outcomes are already selected as the internal technical direction. This brief does **not** ask to reopen those choices.

The unresolved issue is the immutable envelope's `provenance_refs` allowlist. D04 accepted minimization only with conditions; it did not approve the final field set, syntax, byte limits or lifecycle. D05's actor/effect conditions remain conditional. The next ToolBroker mapping must not invent a broader metadata policy.

## 3. Option A — bounded operational provenance (recommended)

Accept the following versioned reference set for ToolBroker v1:

| Reference | Rule |
|---|---|
| `tool_id:<canonical-registered-id>` | Required; taken only from the registered ToolSpec. |
| `tool_ref:<exact-contract-qualified-ref>` | Required; exact ledger key, not reconstructed from an unversioned display ID. |
| `idempotency_key:<opaque-key>` | Required; operation reference, not event identity. |
| `attempt_id:<governed-attempt-id>` | Optional; include only for an exact policy-bound lease. |
| `approval_ref:<verified-approval-id>` | Optional; include only after exact Foundation approval verification. |
| `principal_ref:<authenticated-principal-id>` | Include only when typed Foundation actor provenance is present. |
| `employee_ref:<employee-id>` | Include only when typed Foundation actor provenance is present and worker/employee equality was validated. |
| `role_ref:<role-id>` | Include only from the exact execution context/provenance. |

Additional rules:
- Omit `payload_digest` by default; the invocation ledger and verified approval record already bind the payload. Reintroduce only with a separately proven need and D04 approval.
- Policy-bound actor: `actor_ref=worker:<worker_id>`, `actor_kind=worker` only when the typed Foundation-authenticated provenance snapshot is present and matches the context. Preserve principal, employee and role as separate references; do not collapse them.
- Without typed actor proof, preserve only truthful role attribution (`actor_ref=role:<role_id>`, `actor_kind=role`) and retain D05 status UNKNOWN / NOT_PROVABLE. Never infer a person from a role or worker-shaped string.
- `scope_ref` preserves the exact source-native scope key; do not parse it or claim hierarchy proof. `resource_id` is task ID once. Correlation remains correlation only.
- No raw payload, provider response, credentials, secrets, free-form exception text, stack trace or approval evidence content.

**Benefit:** enables exact source reconciliation and preserves authenticated identity distinctions without duplicating payload data.  
**Cost:** requires a bounded reference grammar and final per-reference byte limits, plus explicit retention/export treatment.

## 4. Option B — minimal envelope only

Use the typed envelope's fixed fields (actor, scope, task resource, outcome, occurrence time, correlation and policy reference) and keep `provenance_refs=()`.

**Benefit:** smallest metadata footprint and avoids introducing a reference grammar now.  
**Cost:** the Foundation event cannot directly expose the canonical tool/contract/idempotency linkage needed for practical cross-record reconciliation; the deterministic event ID remains opaque and the source outbox does not retain the raw transition key.

## 5. Recommendation

**Recommend Option A**, with the exact eight prefixes listed above and the exclusions/rules stated here. It gives the minimum useful operational linkage while retaining the existing minimization principle. Do not add `payload_digest`, scope ancestry proofs, or other fields by implication.

**Owner decision:** Option A is accepted. The Technical Lead is authorized to implement the exact allowlist above. The implementation grammar is: exactly one occurrence per prefix, fixed prefix order as listed, ASCII opaque values matching `[A-Za-z0-9._~|/-]{1,128}`, maximum eight references, and maximum 1,024 aggregate UTF-8 bytes. Reject unknown prefixes, duplicate/out-of-order refs, control characters, whitespace, empty values and over-limit values. The exact contract-qualified `tool_ref` retains its literal `|` separators. `payload_digest` remains excluded. Actor provenance is worker-attributed only when typed Foundation provenance matches exact task scope, role, worker and employee/worker equality; otherwise actor attribution is role-only and remains UNKNOWN / NOT_PROVABLE under D05. Scope reference follows the existing source-native most-specific resource convention (Business, else Company, else Group) without claiming hierarchy proof. Each cached replay observation must carry a distinct observation identity, stable across retry of that same observation. Any later retention, legal-hold, deletion or export decision remains separate and is not settled by this field selection.

## 6. No implied authorization

This accepted field selection authorizes implementation and conformance testing only. It does not authorize production migration, Foundation external delivery, witness operation, credentials, live provider calls, deployment or runtime activation. The PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`. The accepted Owner-only interim operating model and cached READ_ONLY replay Option A remain unchanged.



## 7. Implementation evidence — 22 December 2026

- Owner accepted Option A. The bounded grammar and typed intent factory merged in PR #1950 (`e943e96c6f24de1ef8b014ee35f239ef66ef18d0`).
- Optional ToolBroker wiring merged in PR #1951 (`5483bf696bd6b7829ac6690b96cece69bfde46b0`). In typed mode, invocation claim + start/replay source intent are atomic; Foundation COMMITTED is required before adapter entry or cached replay return. Terminal intent/state pairs are atomic before relay.
- Exact-head CI passed: TIA Governed Tool Broker, PostgreSQL Persistence Conformance, TIA Agent Runtime, Governed Provider Integration, TIA Reconciliation, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- The optional relay is not automatically composed by the PostgreSQL runtime builder. Existing callers remain on the legacy sink unless they explicitly inject the exact shared typed relay/outbox. This is an implementation capability, not a live delivery or production activation claim.
- Remaining: real PostgreSQL end-to-end ToolBroker relay journey; Foundation primary read-back and complete-absence proof; independent witness durability; failure-domain/restore evidence; D04 retention/legal-hold/deletion/export lifecycle; cross-domain EC-08 acceptance. Runtime remains `NON_ACTIVATABLE`.



## 8. PostgreSQL ToolBroker composition follow-up — 22 December 2026

- PR #1953 merged as `0818b1ad6437b563c78f1cc906a1fae71fef7823`.
- Added an explicit caller-owned PostgreSQL composition factory for the invocation ledger, typed source outbox, Foundation typed relay and ToolBroker. Exact connection and outbox identity are enforced; no migration, transaction, append, provider call or runtime activation occurs at construction.
- Exact-head TIA Agent Runtime, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger workflows passed.
- This does not yet establish the full PostgreSQL ToolBroker journey under a live PostgreSQL test connection, nor Foundation read-back, complete absence, independent witness durability or cross-domain EC-08 acceptance.



## 9. Exact Foundation read-back recovery evidence — 22 December 2026

- PR #1955 merged as `20f084d64375b3814098d2b925f80b78eaf7847d`.
- Typed relay now requires `read_exact` and implements append-or-confirm behavior with exact canonical immutable equality. A previous append that committed but lost its acknowledgement is confirmed by exact lookup and is not appended again. UNKNOWN/incomplete read-back leaves the source outbox PENDING; complete absence allows a later same-identity append; content conflict is quarantined.
- Disposable PostgreSQL integration tests cover the full ToolBroker start → Foundation COMMITTED → Discovery adapter → atomic completed intent → Foundation COMMITTED journey and a fail-closed UNKNOWN read-back path that prevents adapter entry.
- Exact-head PostgreSQL conformance, TIA runtime, enterprise batch acceptance and census/ledger workflows passed.
- This is test-port contract conformance, not live Foundation service proof. Authoritative primary lookup semantics, complete-absence evidence, witness durability, restore/failure domain and cross-domain acceptance remain open.



## 10. Real PostgreSQL Foundation store integration — 22 December 2026

- PR #1958 merged as `57a70944804e02af7205fd2d916d95f1c24acfc8`.
- Full ToolBroker → TIA PostgreSQL source outbox → real PostgreSQL Foundation typed audit store → exact read-back → Discovery Candidate destination is now covered in a disposable isolated-schema integration test.
- Both `started` and `completed` events are delivered and confirmed as exact matches. The deterministic fault-injection suite separately covers acknowledgement loss, delayed read-back, conflict and UNKNOWN fail-closed behavior.
- This is PostgreSQL adapter integration evidence, not independent failure-domain, live service, restore/failover, witness or production acceptance.
