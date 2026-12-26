# FND-079 PostgreSQL Model-Usage — Delegated D02/D04 Typed-Audit Decision

**Date:** 2026-12-26  
**Status:** ACCEPT-WITH-BOUNDS — exact FND-079 non-production source protocol  
**Authority:** DEC-AUTH-001/002, DEC-W1-001, DEC-AUTH-004 and Owner's explicit cross-functional delegation clarification, 26 December 2026.  
**Related:** D05-W1-EC09-001; D05-W1-ROW-002; D01-W1-EC09-003; D04-W1-EC09-003; ARCHSEC-W1-EC09-003; FND-079; Issue #417; PR #1420; D02 source review dated 12 December 2026.

## 1. Decision scope

This is one delegated D02/D04 decision-surrogate disposition for the exact PostgreSQL model-usage source outbox (FND-079). It is not a human departmental signature, independent AD-040 assurance, production acceptance or a blanket decision for other EC-09 producers. The typed Foundation-only relay scope is deliberately restricted to the two D05 FOUNDATION_ONLY outcomes; the other two D05 WITNESS_REQUIRED outcomes remain pending and are not acknowledged by this relay.

D05 already approves only the four exact model-usage actions:
- tia.model_usage.reservation_created
- tia.model_usage.released_before_invocation
- tia.model_usage.invocation_counted
- tia.model_usage.invocation_outcome_uncertain

No wildcard action family, provider usage, provider reconciliation, paid provider use or financial commitment is added.

## 2. D02 — exact source identity and immutable event envelope

**ACCEPT-WITH-BOUNDS**

### 2.1 Source identity

- Fixed source namespace: tia.model_usage.
- Exact source event identity: the immutable source outbox row's outbox_id, created with the source event/outbox transaction and preserved across every relay attempt and process restart.
- The identity pair is (source_system, source_event_id) = (tia.model_usage, outbox_id).
- The outbox row remains the source record. Foundation's physical legacy event_id derivation is an adapter detail and is not substituted for the source-namespaced identity.
- The source actor mapping is frozen once in foundation_actor_id before Foundation append. A worker-bound event must use the exact worker/role/Group/Company/Business resolution and preserve the worker/task_attempt references. A role-only event uses the Foundation-authenticated virtual-agent employee resolved for that exact role and scope; a role ID is never represented as a human employee ID.
- Reconstructed retries must use the persisted outbox preimage and frozen actor, never mutable runtime identity or newly generated IDs.

### 2.2 Typed Foundation envelope

Use the existing FoundationAuditEnvelopeV1 and FoundationAuditAppendPort against the authoritative audit_events store **only for reservation_created and released_before_invocation**. D05-W1-EC09-001 explicitly classifies invocation_counted and invocation_outcome_uncertain as WITNESS_REQUIRED. This Foundation-only relay must reject those two event types before actor resolution, append or source ACK; they remain PENDING and are exposed through a separate read-only witness-required inventory until an exact EC-10 witness path is composed and accepted:
- source_system = tia.model_usage;
- source_event_id = exact outbox_id;
- producer_event_name = one of the two D05 FOUNDATION_ONLY actions supported by this relay: tia.model_usage.reservation_created or tia.model_usage.released_before_invocation;
- actor_ref = the frozen Foundation employee identity;
- actor_kind = worker_employee when worker_id is present and exact worker/task_attempt binding is verified; otherwise virtual_agent_employee for the role-only Foundation principal;
- scope_ref = canonical compact JSON containing the exact group_id, company_id and business_id;
- resource_type = tia_model_usage;
- resource_id = exact reservation_id;
- outcome = exact approved lifecycle_status;
- occurred_at = event_time normalized to UTC;
- correlation_id = exact source correlation_id;
- policy_class_ref = omitted; do not invent a D05 sub-class reference not present in the accepted decision;
- provenance_refs carry the D04-approved canonical reason projection and the exact D05 decision reference.

The canonical reason projection is deterministic compact UTF-8 JSON with sorted keys and schema tia.model_usage.audit.v1. It preserves only the D04-approved source allowlist: provider_id, model_id, target_id, contract_version, task_id, reservation_id, idempotency_key, actor_role_id, worker_id, task_attempt_id, lifecycle_status and optional failure_code. It excludes prompts, inputs/outputs, token counts, costs, provider payload, details_json, raw exceptions, secrets and unrestricted free text.

No parallel Foundation table, second audit ledger, new event action, or additional payload field is introduced.

### 2.3 Transaction owner and append result

This append/ACK protocol applies only to the two FOUNDATION_ONLY event types. It is not a substitute for the EC-10 witness/commit/history proof required for invocation_counted and invocation_outcome_uncertain.

The model-usage source state/event/outbox remain atomically committed by the existing caller-owned TIA transaction. Foundation delivery is a separate post-commit transaction owned by the Foundation typed adapter. Do not pass a source UoW reference into Foundation or claim cross-store atomicity.

The relay must call append with no transaction_ref and accept only a typed FoundationAuditAppendReceipt bound to the exact envelope identity and complete canonical immutable content.

- COMMITTED is provisional until read_exact returns FOUND_MATCH with full immutable-content equality.
- REJECTED is a bounded pre-mutation rejection and is held under the D01 disposition.
- CONFLICT is an immutable identity/content conflict and is quarantined.
- UNKNOWN, STAGED, malformed receipt, exception or missing acknowledgement is not success. The relay performs exact read-only reconciliation using the same identity; absent complete proof, the row remains held/quarantined.
- A source ACK is written only after exact primary read-back proves FOUND_MATCH.
- Source ACK failure leaves the source outbox undelivered. A reconstructed relay first reads the same identity and may ACK the already committed event; it must not append a second logical event or replay the model invocation.

### 2.4 Exact read-back and completeness

Use FoundationAuditAppendPort.read_exact. Accept only:
- FOUND_MATCH with the exact stored envelope and complete immutable-content equality;
- FOUND_CONFLICT as an integrity conflict;
- NOT_FOUND_COMPLETE as exact authoritative absence from the primary under the source-pair unique identity;
- UNKNOWN as incomplete/unavailable/contradictory lookup.

A filtered list, cache, replica, partial page or generic exception is not a complete absence result. The PostgreSQL Foundation store's exact source-pair lookup and unique index are the required adapter boundary. The relay does not implement a second list-based approximation.

### 2.5 Restart and recovery

The durable source row preserves outbox_id, source event, event type/time, exact Group/Company/Business scope, reservation/task/correlation/idempotency/role/worker/attempt metadata and frozen Foundation actor. The envelope is reconstructed deterministically from those values.

Required recovery cases:
1. Foundation append commits but its response is lost: exact primary read-back finds the same envelope; then source ACK.
2. Foundation append returns UNKNOWN and exact read-back is unavailable: D01 hold/quarantine; no blind append.
3. Foundation event exists with different content: D01 integrity quarantine.
4. Foundation event is absent with complete primary proof: same-identity append is permitted; no replacement event ID.
5. Foundation event is confirmed but source ACK fails or its response is lost: retry confirms the same envelope and source ACK compare-and-set; no duplicate event.
6. Process/repository reconstruction: same source identity, actor and immutable content; no model/provider invocation replay.

## 3. D01 operational disposition — existing decision retained

D01-W1-EC09-003 remains the governing bounded disposition:
- UNKNOWN, incomplete read-back and deterministic pre-write rejection are durable exact-record holds/quarantine;
- immutable identity/content conflict is durable integrity quarantine;
- held rows are excluded from ordinary relay scheduling;
- no automatic release, replacement identity, direct database repair, provider/model invocation replay or wider Business lock;
- a future resolution path is read-only first and requires the original identity and exact content.

This D02 decision does not expand D01 release authority, assign a human operator, set an SLA/retry interval, or create an incident/notification workflow.

## 4. D04 disposition — typed-envelope projection

**ACCEPT-WITH-BOUNDS**

The D04-W1-EC09-003 allowlist and canonical reason JSON are preserved without adding a Foundation schema field: the exact canonical reason JSON is carried as one bounded producer-owned provenance reference in FoundationAuditEnvelopeV1.provenance_refs, alongside the D05 decision reference. This is a typed-envelope placement of the already approved minimized projection, not a new data field or broader disclosure purpose.

No token count, cost, provider payload, prompt, generated output, raw exception, secret or free text may be added. No new retention, deletion, export, identifier or numeric bound is selected.

## 5. Architecture/Security and failure-domain boundary

ARCHSEC-W1-EC09-003 remains an internal source-level challenge with conditions, not independent certification. This implementation must prove exact actor/scope binding, immutable envelope equality, exact primary read-back, source ACK ordering, restart behavior and D01 hold semantics.

Source and Foundation connections may be separate connections in the same disposable PostgreSQL test database. This does not establish independent production failure domains, backup/restore independence, production audit durability or W1 acceptance. No cross-store atomicity claim is made.

## 6. Implementation authorization and remaining gates

Authorized:
- migrate the FND-079 PostgreSQL relay's two FOUNDATION_ONLY outcomes (reservation_created and released_before_invocation) from legacy filtered AuditEvent list/append to the existing typed FoundationAuditAppendPort;
- keep invocation_counted and invocation_outcome_uncertain PENDING and outside ordinary Foundation-only relay scheduling until an exact EC-10 witness adapter and commit/history proof are accepted;
- preserve the source outbox schema and D01 terminal QUARANTINED behavior unless an additive, separately tested source migration is demonstrably required;
- add exact typed-envelope construction, typed receipt validation, exact primary read-back and source ACK recovery tests;
- run consolidated PostgreSQL, TIA Agent Runtime, Enterprise Batch, D05 census, DB2-L census and Project Activity checks on the exact PR head.

Not authorized or not established:
- paid provider usage, paid fallback, billing or spending;
- live provider calls, credentials, external data transfer or external communication;
- production runtime activation, deployment, cutover or production writes;
- independent AD-040 assurance, independent failure-domain durability, or W1/#521 acceptance;
- changing other EC-09 producer families or global D02 R1/R2/R3/R5 decisions.

## 7. Outcome

The FND-079 source-specific D02 typed append/identity/read-back/restart contract and D04 typed-envelope placement are accepted with bounds for the two D05 FOUNDATION_ONLY outcomes only. The two D05 WITNESS_REQUIRED outcomes remain unacknowledged and require EC-10 witness proof. Global D02, W1/#521, DB2-L/#1358, TIA Production/#455 and all production activation gates remain separate.


## 7.1 SQLite reference path exclusion

This FND-079 D02/D04 decision does not accept the SQLiteModelUsageAuditOutboxRelay as a typed Foundation producer or as proof of exact primary read-back. The SQLite relay remains a local/reference list/append adapter, now restricted by D05 to FOUNDATION_ONLY outcomes. It is not a production durability path, an EC-10 witness path, or evidence for global D02 closure.
