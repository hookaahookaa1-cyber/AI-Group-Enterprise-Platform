# EC-08 Cross-Domain Acceptance Package — 21 December 2026

**Purpose:** source-grounded handoff for D01, D04, D05, Foundation and Architecture/Security after Owner selection of EC-08 D02 and merge of the ToolBroker source map.  
**Scope:** exact Foundation producer action `tia.tool.invoke`; eight Owner-selected immutable semantic rows.  
**Status:** ENGINEERING ACCEPTANCE PACKAGE / NOT A DECISION / NOT A RUNTIME AUTHORIZATION.

## 1. Baseline

- Owner decision `TIA-DEC-2026-12-21-05` merged in PR #1829 (merge `0360a1d1763a00e9c4a990e1cb6190b217c47d5f`).
- Source map/dependency ledger merged in PR #1830 (merge `baffda7fe0cf97af8aaaea8055ffbc88fd541aec`).
- Included rows: `not_executed_destination_fence_unavailable`, `not_executed_fence_unavailable`, `not_executed_stale_lease`, `idempotent_replay` (cached READ_ONLY observation), `started`, `not_executed_before_provider`, `outcome_unknown`, `completed`.
- Deferred: generic pre-entry validation denials and invocation claim-conflict/reconciliation branches.
- Current TIA sink remains non-conformant: legacy `append_audit -> None`, random event ID per call, no typed receipt/exact lookup, collapsed scope key, structured metadata in free-form `reason`.
- `src/group_foundation/audit_contract.py` defines provider-neutral envelope/receipt/lookup types and transaction semantics, but no PostgreSQL implementation of `FoundationAuditAppendPort` exists. The PostgreSQL legacy repository is not that port. SQLite reference adapter uses a separate non-authoritative table.

## 2. Existing D04/D05 dispositions — carry forward, do not reopen

### 2.1 D04 records/provenance

`D04_W1_EC08_TIA_TOOL_AUDIT_SOURCE_RECORD_MINIMIZATION_DISPOSITION_2026-12-09.md` is **ACCEPT-WITH-CONDITIONS** for records/provenance only.

- Keep `task_id` once as typed `resource_id`; remove duplicate from `reason`.
- Retain canonical registered `tool_id`.
- Retain `idempotency_key` and `payload_digest` only if D02 proves their distinct reconciliation/approval need; digest requires explicit canonicalization/version binding.
- `approval_ref` only when present and successfully verified against authoritative EC-03 context; `attempt_id` only from governed worker lease/claim.
- Preserve actor source fact without claiming role ID is a person; preserve exact opaque scope without reconstructing ancestry; preserve source-native outcome/time/correlation without promoting them to event identity or append acknowledgement.
- Exclude raw payload, serialized task, provider response, exception/stack, credentials/secrets/aliases, approval-evidence content and unrestricted free text.
- No new numeric bounds or identifier grammars were approved. Closed syntax, UTF-8 bounds, control-character rules, aggregate bound and digest/canonicalization version still require source-derived specification and tests.
- Retention, legal hold, deletion, historical read/export, named stewardship and final access lifecycle remain separate conditions.

This conditional disposition is not a final schema/allowlist approval. D04 must identify which conditions the selected D02 mapping satisfies and which D04-owned conditions remain open.

### 2.2 D05 actor/effect

`W1_D05_FND061_TOOLBROKER_ACTOR_EFFECT_DISPOSITION_2026-12-09.md` is **APPROVE-WITH-CONDITIONS** for exact actor/effect row policy.

- Policy-bound worker + READ_ONLY: FOUNDATION_ONLY.
- Policy-bound worker + INTERNAL_WRITE: WITNESS_REQUIRED.
- Policy-bound worker + EXTERNAL_SIDE_EFFECT: WITNESS_REQUIRED with exact human approval and destination idempotency/fencing; no external send is authorized.
- Role-only execution for any effect: UNKNOWN / NOT_PROVABLE, not accepted for attributable-actor closure. Role ID is not a human, employee or authenticated principal.
- Worker ID, role ID, principal ID and employee ID remain distinct typed identities; never infer actor kind from string shape.
- Role-only runtime branch is not disabled by this disposition. Any future role-only injected effectful adapter must fail closed or have an accepted broker guard before production composition.

No live witness bridge, actor schema, role-only closure, external adapter or production effectful composition is approved.

## 3. D01 operational acceptance remains open

`TIA_D01_UNKNOWN_OPERATIONS_CURRENT_MAIN_CLOSURE_MATRIX_2026-12-18.md` is source reconciliation, not D01 acceptance. Bounded ToolBroker sequencing exists; operational ownership, durable hook result, typed audit receipt/read-back and restart recovery remain open.

D01 must explicitly disposition:
1. State owner and authorized case/queue owner for each UNKNOWN dimension: business effect, invocation ledger, reconciliation-case creation, Foundation audit delivery and usage/settlement.
2. Severity, escalation channel, response target/SLA, aging, outage and incident-declaration criteria. No numeric defaults are inferred.
3. Least-privilege read-only inspection, exact-scope access, evidence custody and reviewer separation.
4. Per-dimension resolution evidence: same-identity case/event read-back, full immutable equality, authoritative completeness, transaction outcome and source completeness.
5. Permitted terminal operator actions and approval boundaries. Inspection alone cannot authorize re-invocation, reservation release, settlement, permission change or approval override.
6. Restart/recovery owner and periodic reconciliation of stranded invocation/case/outbox state.
7. Caller-visible error precedence and safe bounded diagnostics when ledger, hook and audit fail in combination.
8. D04-aligned classification, access/history, retention, legal hold, deletion and export; D05/Architecture-Security-aligned actor/scope/witness handling.
9. Explicit treatment of cached READ_ONLY replay while an earlier terminal append remains UNKNOWN. Replay observation is distinct and never resolves the earlier append.

Interim safe state: UNKNOWN remains open; no blind replay, replacement event ID, automatic release/settlement or resolution from exception text, local cache, filtered absence or void return.

## 4. Foundation + Architecture/Security acceptance checklist

Target: one implementation of `FoundationAuditAppendPort` against the authoritative Foundation audit system of record; no parallel journal/table.

### 4.1 Identity and immutable envelope
- Map `(source_system, source_event_id)` to authoritative persisted identity without namespace loss/collision ambiguity.
- Accept EC-08 producer/contract-version identity derivation and durable transition source for all selected rows, including cached replay. D02 selected only a hybrid namespacing abstraction; no concrete preimage/algorithm is approved.
- Accept complete immutable field projection/equality. No structured metadata in `reason`; no inferred actor, scope ancestry, event order or causation.
- Define actor kind, exact task/resource, tool/action, policy class, scope provenance, outcome, occurrence time, correlation and approved provenance refs.
- Accept D04 bounds, optional-field absence, canonicalization/digest version, malformed/oversized/control-character rejection and no truncation.

### 4.2 Transaction and receipt
- Prove exact psycopg connection/UoW binding; caller-owned transactions are never silently committed.
- Define Foundation-owned standalone transaction where no genuinely shared UoW exists.
- Define `STAGED` and transaction reference; only outer transaction owner resolves final state.
- Prove `COMMITTED`, `REJECTED`, `CONFLICT`, `UNKNOWN` for commit, rollback, append-before-commit failure, append-then-error and lost commit acknowledgement.
- Assume no cross-store atomicity among invocation ledger, case, audit store, provider effect or usage settlement.

### 4.3 Exact lookup and completeness
- Primary authoritative lookup by source namespace + event identity.
- `FOUND_MATCH` requires full immutable-content equality; `FOUND_CONFLICT` preserves same-ID/different-content conflict.
- `NOT_FOUND_COMPLETE` requires authoritative complete-absence proof, not filtered listing, replica lag, cache miss, partial pagination or unavailable DB.
- `UNKNOWN` for incomplete lookup, timeout, replica uncertainty, unavailable store or unprovable completeness.
- Restart recovery retains same identity and distinguishes same-attempt consumption, other-attempt consumption, authoritative non-consumption, conflict and UNKNOWN.

### 4.4 Security, failure domain and restore
- Threat model namespace collision, spoofing, enumeration, authorization, cross-scope access, immutable-field mutation and transaction-reference forgery.
- Prove primary/replica consistency, backup/restore, failover and recovery; restore must not erase the only evidence for unresolved attempts.
- Analyze common-mode failure: separate interfaces do not prove independent failure domains.
- PostgreSQL tests: commit/rollback/lost-ack, restart, same-ID match/conflict, complete absence, incomplete history and concurrent append.
- Architecture/Security sign-off and AD-040 independent assurance remain separate gates.

## 5. Dependency-ordered exit criteria

1. D04 confirms exact conditional field/provenance decisions for the eight rows and closes or names remaining lifecycle/bounds conditions.
2. D05 confirms actor/effect/scope/witness mapping for those rows, retaining role-only UNKNOWN.
3. D01 accepts UNKNOWN ownership, quarantine, escalation, inspection, resolution, restart and cached replay interaction.
4. Foundation + Architecture/Security accept authoritative PostgreSQL API, identity/projection, transaction ownership, exact read-back/completeness and recovery/failure domains.
5. Only then implement one Foundation-backed adapter, PostgreSQL conformance/failure tests and bounded TIA producer migration. No parallel audit table.
6. Re-evaluate #521, #1358 and #455 against their own exit criteria; no automatic issue closure or production acceptance.

## 6. Explicit non-authorization

This package makes no new D01/D04/D05/Foundation/Architecture/Security decision. It selects no event-ID algorithm/preimage, schema, API mapping, field bounds, retention, legal hold, operator authority, SLA, queue, witness bridge, provider, credentials, paid usage, external transfer, deployment, activation or production readiness. It does not authorize adapter coding before acceptance.

**Current state:** D02 selected; source map merged; D04/D05 conditional dispositions exist; D01 operational acceptance and Foundation/Architecture-Security PostgreSQL acceptance remain open. No end-to-end typed PostgreSQL ToolBroker audit path is implemented or proven.


## 7. Owner operational decision brief — 22 December 2026

PR #1934 merged as `037a54427b2093e15c28279ecdff21736d522531` and added `D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`.

The brief recommended a temporary Owner-only fail-closed operating model because no staffed D01 queue, on-call route or external alert transport is established. The Owner accepted that model and cached READ_ONLY replay Option A in the project conversation on 22 December 2026; the accepted disposition is recorded in Section 8 below and the decision brief. This is an interim Owner operating disposition, not independent D01 or cross-domain acceptance. UNKNOWN remains open until authoritative same-identity resolution, runtime behavior remains unchanged, and Foundation/Architecture-Security PostgreSQL API/receipt/read-back/completeness/transaction/failure-domain gates remain blocking. PR #1932's PostgreSQL incident-projection worker-loop proof is a separate internal recovery boundary and does not close EC-08 typed audit.



## 8. Owner interim operational disposition accepted — 22 December 2026

The Owner accepted the two interim choices recorded in `D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`:

1. Owner-only fail-closed operations: the Owner is the sole human case owner; no staffed queue, external alert transport, numeric SLA or on-call coverage is assumed or created.
2. Cached READ_ONLY replay Option A: require fresh exact actor/scope authorization; return only the already-cached completed READ_ONLY result; do not re-enter the adapter or repeat the provider effect; record a distinct replay observation with its own stable identity; leave the earlier terminal append UNKNOWN until authoritative same-identity resolution.

This is an interim Owner disposition, not D01 independent acceptance and not Foundation or Architecture/Security acceptance. No runtime behavior changes are authorized by this selection. The final typed-audit contract, receipt/read-back/completeness, transaction ownership, failure-domain and witness gates remain blocking; #521, #1358 and #455 remain open/gated.



## 9. D02 durable source-transition identity design — 22 December 2026

The internal technical design direction is recorded in `D02_EC08_TIA_SOURCE_TRANSITION_IDENTITY_DESIGN_2026-12-22.md`:

- Use a durable source-transition intent UUID generated once per selected semantic event and persisted with the exact immutable envelope and occurrence time before Foundation append.
- Namespace it as `source_system="tia.tool_broker"` and `source_event_id="tia.tool.invoke:v1:<intent_uuid>"`.
- Reuse the exact identity/content across append retry, exact read-back and process restart. Same ID/different content is CONFLICT; no replacement ID.
- Every cached READ_ONLY replay observation gets a distinct durable intent identity; the logical invocation key is not an observation ID.
- A TIA source outbox is only a delivery-intent/recovery mechanism. Foundation remains the single authoritative audit store; no parallel Foundation audit table is proposed.

This is an internal design direction, not a D02 cross-domain acceptance or implementation authorization. D04 final fields/bounds/lifecycle, D05 actor/effect/scope/witness, Foundation same-store API/schema/receipt/primary-read/completeness/UoW/failure-domain, and Architecture/Security acceptance remain open. The next package must finalize the immutable envelope and same-store compatibility/migration contract before code changes.



## 10. Candidate immutable envelope projection — 22 December 2026

The source-grounded candidate is recorded in `D02_EC08_TIA_IMMUTABLE_ENVELOPE_PROJECTION_2026-12-22.md`. It maps the eight selected ToolBroker rows to the provider-neutral `FoundationAuditEnvelopeV1` while preserving D04/D05 limits:

- Fixed `source_system="tia.tool_broker"`, durable versioned intent ID, and fixed producer action `tia.tool.invoke`.
- Preserve task ID once as `resource_id`; preserve the exact opaque source scope as `scope_ref` without reconstructing ancestry; preserve source-native outcome, frozen source occurrence time and correlation-only semantics.
- Use a trusted actor/effect policy reference. Policy-bound worker identity requires a separately typed Foundation principal/employee provenance receipt that the current `AgentExecutionContext` does not yet carry. Role-only actor remains UNKNOWN / NOT_PROVABLE.
- Candidate references: canonical `tool_id`, exact contract-qualified `tool_ref` where needed for ledger reconciliation, `idempotency_key`, governed `attempt_id`, and verified `approval_ref` only. Recommend omit duplicate `payload_digest` by default because the invocation ledger/verified approval record already binds it; any separate need must be proven and accepted by D04.
- Keep Foundation's existing `audit_events` as the single authoritative system of record. A backward-compatible additive migration and full canonical immutable content column are the preferred direction only if Foundation/Architecture-Security accept compatibility and uniqueness proof. No parallel Foundation audit table.

This is an internal candidate, not D04/D05/ Foundation/Architecture-Security acceptance. No code/schema/runtime changes. Remaining: actor provenance, exact scope proof, reference grammar/bounds/lifecycle, same-store migration/API, transaction ownership, exact primary lookup and completeness/failure-domain acceptance.



## 11. Foundation same-table typed migration compatibility — 22 December 2026

The Foundation migration analysis is recorded in `D02_EC08_FOUNDATION_AUDIT_EVENTS_COMPATIBILITY_MIGRATION_DESIGN_2026-12-22.md`.

The current `group_foundation.audit_events` v1 migration verifies an exact ten-column schema. The shared PostgreSQL migration runner re-verifies every applied migration on later `apply()`/`verify()`, and the recorded v1 checksum cannot be changed. Therefore, adding typed columns under the old migration component would break future verification; rewriting v1 would break migration history.

Preferred internal direction:
- retain the existing authoritative `audit_events` table and legacy columns;
- add typed columns through a **new migration-component identity**, leaving the old v1 history/checksum untouched;
- store source namespace, source event ID, schema version and full canonical immutable bytes on the same audit row;
- retain legacy rows unchanged without fabricated backfill;
- keep the legacy global `event_id` as a stable compatibility key, with the source pair and full immutable content authoritative;
- do not create a parallel Foundation audit event table.

This is not Foundation/Architecture-Security acceptance or schema authorization. The legacy consumer/export census (especially `reason`), exact identity uniqueness, transaction ownership, primary read-back/completeness, restore/failover, D04/D05 fields and production gates remain open. No code/schema/runtime changes.



## 12. Policy-bound actor provenance implementation — PR #1940 — 22 December 2026

PR #1940 merged as `38c82f7f1cc97bf63873e6a90ab5c7510891eb1d`.

- The policy-bound Foundation authorizer now returns a typed `AgentActorProvenance` containing distinct principal ID, principal type, employee ID, worker ID, role ID, exact task Scope and Foundation authentication timestamp.
- The execution service checks exact worker/employee, role and scope equality before propagating the proof to `AgentExecutionContext`.
- Incomplete provenance fails closed; the temporary Foundation session is revoked. Existing custom authorizers retain the fallback without fabricated proof. Role-only actor remains UNKNOWN / NOT_PROVABLE.
- Exact-head TIA Runtime (287 tests), Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all succeeded.
- The ToolBroker audit sink and Foundation typed envelope are not yet wired to this object; D04 reference grammar and D05 cross-domain acceptance remain open. No schema/runtime activation.



## 13. PostgreSQL Foundation typed audit port implementation — PR #1942 — 22 December 2026

PR #1942 merged as `76d015021540a5a7f82fe676cc0202c9cdda6cc8`.

- Implemented the generic typed append/read/resolve port on the existing Foundation `audit_events` table.
- Introduced migration component `group_foundation.audit_events.typed_contract` with nullable `source_system`, `source_event_id`, `schema_version` and full canonical `immutable_content BYTEA`; old v1 history/checksum remains untouched; no parallel audit table.
- Source-pair uniqueness, all-or-none typed columns, domain-separated length-framed compatibility `event_id`, full-content comparison, primary-only advisory-locked exact reads, commit-ack recovery and caller-owned transaction resolution are implemented.
- Legacy methods/readers remain; typed legacy projection uses empty `reason`. The complete export/reader census and final D04 acceptance remain open.
- Exact-head PostgreSQL conformance passed **675 tests**. TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger all succeeded.
- No production DB migration or TIA ToolBroker/source-outbox integration occurred. No external delivery, witness activation, deployment or production release. D04/D05 and Foundation/Architecture-Security cross-domain acceptance, restore/failover and independent assurance remain open.

