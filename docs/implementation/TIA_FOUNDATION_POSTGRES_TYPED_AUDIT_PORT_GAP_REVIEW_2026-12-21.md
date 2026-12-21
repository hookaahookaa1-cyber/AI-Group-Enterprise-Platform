# TIA / Foundation — PostgreSQL Typed Audit Port Gap Review

**Date:** 21 December 2026  
**Evidence baseline:** `main` at `319713e4a9b745f22c1e50e9f715857eb292c2d1`  
**Status:** SOURCE-GROUNDED TECHNICAL GAP REVIEW — NO RUNTIME OR SCHEMA AUTHORIZATION  
**Related:** #521, #1358, #455; EC-08 D02 dependency ledger (2026-12-18); FND-074 transaction-bound typed append decisions; Foundation group-wide append/ack contract.

## 1. Executive finding

The current PostgreSQL Foundation audit repository does **not** implement `FoundationAuditAppendPort`. It implements the older `AuditEvent` repository contract and a separate typed receipt/read-back API, `append_audit_once` / `lookup_audit_event`. These are useful existing primitives, but they are not structurally or semantically interchangeable with the newer source-namespaced envelope contract.

The TIA `FoundationRegistryToolAuditSink` is further upstream of that gap: it calls legacy `append_audit`, returns no receipt, creates a fresh UUID event ID on each call, collapses scope to one key, and puts metadata into a free-form `reason`. It therefore cannot establish stable semantic-event identity, typed append acknowledgement, exact read-back or the EC-08 actor/scope evidence required for conformance.

**Disposition:** do not add a speculative PostgreSQL adapter or migrate the TIA sink in this slice. First close the EC-08 producer-specific D02 decisions and obtain the required Foundation / Architecture-Security cross-domain acceptance. A parallel table or guessed mapping would contradict the recorded decisions.

## 2. Source-grounded comparison

### 2.1 New provider-neutral contract

`src/group_foundation/audit_contract.py` defines:

- `FoundationAuditEnvelopeV1` with source system/event identity, producer event, actor reference/kind, scope reference, resource type/ID, outcome, occurrence time, correlation reference, optional policy class and provenance references;
- source-namespaced identity `(source_system, source_event_id)`;
- canonical immutable-content serialization and full-content receipt binding;
- `FoundationAuditAppendReceipt` with `STAGED / COMMITTED / REJECTED / CONFLICT / UNKNOWN`;
- exact lookup outcomes `FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN`;
- caller-owned transaction semantics: an inner adapter returns STAGED; only the outer transaction owner resolves final state.

The protocol does not define a producer's identity derivation, actor/scope mapping, event policy, timestamp grammar or field classification. Those must come from accepted source decisions.

### 2.2 Existing PostgreSQL Foundation store

`src/group_foundation/postgres_audit_store.py::PostgreSQLFoundationAuditStore` currently persists the legacy `audit_events` shape:

- `event_id`, `actor_id`, `action`, `resource_type`, `resource_id`, `scope_key`, `outcome`, `reason`, `occurred_at`, `correlation_id`;
- `append_audit` is a legacy append returning no typed receipt;
- `append_audit_once` returns the older `AuditAppendReceipt`, keyed by legacy `event_id` and a content fingerprint/result code;
- `lookup_audit_event` performs exact legacy-event lookup and compares the legacy immutable fields;
- its transaction participant uses the caller's psycopg connection and preserves caller-owned transaction boundaries.

This is not the new envelope's source namespace/event ID pair, and the legacy row does not persist the new envelope's distinct actor kind, exact scope reference, producer event name, policy class reference or provenance references as first-class fields. A `scope_key` or free-text `reason` cannot be silently reinterpreted as those fields. A digest receipt is not a substitute for the new contract's complete immutable-content receipt.

### 2.3 Existing reference adapters

`src/group_foundation/audit_adapters.py` supplies in-memory and SQLite reference implementations of the new port. The SQLite adapter owns the separate `foundation_audit_contract_events` table. Existing FND-074 decisions explicitly state that this table is not the authoritative `audit_events` system of record and that no parallel audit table/event is authorized for that path.

No PostgreSQL implementation of `FoundationAuditAppendPort` was found in the current source tree. The PostgreSQL legacy repository must not be described as such an implementation.

### 2.4 TIA producer boundary

`src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink` currently:

- accepts a `RegistryRepository` exposing only legacy `append_audit`;
- creates `tia-audit:{uuid4()}` on each call, so retries do not retain one stable semantic transition identity;
- chooses Business, else Company, else Group as one `scope_key`, losing the exact multi-level scope tuple;
- writes task/tool/idempotency/digest/approval/attempt metadata into free-form `reason`;
- returns `None`, exposing neither typed receipt nor exact-event lookup.

The source currently has no accepted EC-08 producer identity preimage/transition map that would authorize replacing these values with a new envelope. In particular, task ID, attempt ID, idempotency key and correlation ID must not be promoted to event identity by inference.

## 3. Binding decisions and limits

1. **Generic D02:** source-specific stable identity, versioned immutable equality, staged transaction receipt, final owner resolution and exact lookup vocabulary are selected as design semantics for fresh cross-domain review. This does not accept the EC-08 producer mapping or an adapter implementation.
2. **EC-08 D02:** the 18 December dependency ledger leaves event-vs-state-update treatment for ToolBroker branches, stable identity inputs/preimage, immutable projection, Foundation API mapping, transaction ownership and failure behavior unresolved. It explicitly blocks the TIA typed-receipt integration until WP-B/WP-C/WP-D prerequisites are accepted.
3. **D04:** EC-08 minimization conditions constrain retained metadata and prohibit unrestricted free-text duplication. They do not authorize an event schema, identity preimage, bounds or retention by implementation inference.
4. **D05:** `tia.tool.invoke` has bounded policy-class dispositions. Policy classification does not prove producer conformance. Policy-bound READ_ONLY is FOUNDATION_ONLY; policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT are WITNESS_REQUIRED; role-only actor paths remain UNKNOWN / NOT_PROVABLE for attributable-actor closure.
5. **D01:** UNKNOWN/quarantine/reconciliation must remain distinct from success or rejection. No blind retry, fresh event ID or automatic release follows from an ambiguous append.
6. **FND-074:** its durable-intent and outermost-transaction decisions are specific to Company Factory provisioning. They are not TIA ToolBroker identity decisions and must not be generalized to EC-08.

## 4. Why no code change is safe in this slice

A PostgreSQL implementation of the new port would need to answer, with accepted authority:

- how `(source_system, source_event_id)` maps to the authoritative legacy event row without losing namespace or collision semantics;
- how each envelope field maps to an accepted Foundation field without stuffing structured values into `reason` or synthesizing actor/scope provenance;
- whether the existing schema can represent the full immutable envelope or requires an Owner-governed migration;
- how the transaction reference is bound to the exact psycopg connection and outer UoW owner;
- how staged receipt state and UNKNOWN recovery survive adapter/process restart;
- how exact primary read-back proves full-content match, conflict and complete absence;
- which source transition is being appended, and whether its identity and content are stable across retry/restart.

The current decisions do not authorize selecting these mappings or changing the schema. Implementing them now would create a second representation or silently reinterpret legacy records. A test-only adapter against a parallel table would not close the system-of-record gap.

## 5. Dependency-safe next sequence

1. Complete EC-08 D02 source-row decisions: exact ToolBroker branches, event versus state update, transition ordering, durable source identity inputs, immutable projection and operation-versus-append state.
2. Reconcile those choices with D04 minimization and D05 actor/effect/scope rules; retain role-only UNKNOWN status.
3. Obtain D01 acceptance for the EC-08 append/read-after-access UNKNOWN and quarantine/reconciliation behavior.
4. Obtain Foundation and Architecture/Security acceptance of the concrete same-system-of-record API, PostgreSQL transaction ownership, exact primary read-back, completeness and recovery behavior.
5. Only then implement one adapter against the authoritative Foundation audit system of record, add PostgreSQL conformance/failure tests, and migrate the TIA producer in the same bounded integration package.
6. Keep #521, #1358 and #455 open until their own exit criteria are evidenced.

## 6. Non-authorization

This review changes no code, schema, migration, producer behavior, permission, credential, provider, retention, export or runtime. It authorizes no production database selection, live retrieval/provider call, external transfer, paid usage, witness bridge, deployment, production activation or phase acceptance.

**Result:** the next safe engineering action is a decision-complete EC-08 producer contract, not a speculative PostgreSQL adapter.


## 7. Current-main update — Owner D02 selection and PR #1830 merge (21 December 2026)

- Owner D02 selection TIA-DEC-2026-12-21-05 is merged (#1829); exact eight-row ToolBroker source mapping is merged in PR #1830 (`baffda7fe0cf97af8aaaea8055ffbc88fd541aec`).
- The next handoff is consolidated in `docs/implementation/EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`.
- Existing D04 EC-08 disposition is ACCEPT-WITH-CONDITIONS for records/provenance only; existing D05 FND-061 disposition is APPROVE-WITH-CONDITIONS for actor/effect row policy. These are not new schema/API/runtime approvals.
- D01 operational ownership, queue/escalation, exact UNKNOWN resolution, restart recovery and cached READ_ONLY replay interaction remain open.
- The provider-neutral `FoundationAuditAppendPort` contract exists, but no PostgreSQL implementation is present. The legacy PostgreSQL audit repository is not that port; the legacy TIA sink remains non-conformant.
- No adapter/schema/runtime change is authorized before D04/D05/D01 and Foundation + Architecture/Security acceptance. #521, #1358 and #455 remain OPEN / gated.


## 7. Current-main update — Owner D02 selection and PR #1830 merge (21 December 2026)

- Owner D02 selection TIA-DEC-2026-12-21-05 is merged (#1829); exact eight-row ToolBroker source mapping is merged in PR #1830 (`baffda7fe0cf97af8aaaea8055ffbc88fd541aec`).
- Cross-domain review handoff is consolidated in `docs/implementation/EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`.
- Existing D04 EC-08 disposition is ACCEPT-WITH-CONDITIONS for records/provenance only; existing D05 FND-061 disposition is APPROVE-WITH-CONDITIONS for actor/effect row policy. Neither is a new schema/API/runtime approval.
- D01 operational ownership, queue/escalation, exact UNKNOWN resolution, restart recovery and cached READ_ONLY replay interaction remain open.
- Provider-neutral `FoundationAuditAppendPort` exists, but no PostgreSQL implementation is present. The legacy PostgreSQL audit repository is not that port; the legacy TIA sink remains non-conformant.
- No adapter/schema/runtime change is authorized before D04/D05/D01 and Foundation + Architecture/Security acceptance. #521, #1358 and #455 remain OPEN / gated.
