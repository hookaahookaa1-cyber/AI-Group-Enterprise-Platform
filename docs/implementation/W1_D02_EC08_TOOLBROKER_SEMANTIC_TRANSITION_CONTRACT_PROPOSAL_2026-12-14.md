# W1 D02 EC-08 — ToolBroker Semantic-Transition Contract Matrix

**Document ID:** D02-W1-EC08-TOOLBROKER-TRANSITION-CONTRACT-PROPOSAL-001  
**Date:** 2026-12-14  
**Baseline:** current `main` inspected 2026-12-14  
**Status:** SOURCE-ROW BASELINE — D02 OWNER-SELECTED (21 DEC 2026); DEPENDENT CROSS-DOMAIN ACCEPTANCE OPEN  
**Scope:** `ToolBroker.invoke` semantic execution transitions and their audit-production boundary  
**Related:** D02 EC-08 options packet; D04-W1-EC08 source-record minimization disposition and core provenance proposal; D05-W1-FND061 actor/effect disposition; FND-061 sink characterization; Issue #1358.

> This document remains a source/test map, not an implementation specification. The Owner has selected the bounded EC-08 D02 semantic rows and dispositions in TIA-DEC-2026-12-21-05. No concrete event-ID algorithm, digest preimage, immutable envelope, final D04 fields, transaction binding, canonicalization implementation, Foundation API acceptance, runtime behavior or permission to migrate the TIA audit sink is established.

## 1. Contract boundary: two independent state dimensions

Every row below distinguishes:

1. **Execution semantic state** — what the ToolBroker knows about the tool operation (for example, started, completed, known not executed, or outcome unknown).
2. **Audit append state** — what the Foundation append boundary can prove (COMMITTED, REJECTED, UNKNOWN, or an exact duplicate/conflict result, subject to a future typed contract).

The current `ToolAuditSink.record_attempt` returns `None`; the current Foundation sink generates a fresh UUID event ID for each call and exposes neither a typed receipt nor exact event-ID lookup. Therefore current ToolBroker outcome strings are **not** Foundation append acknowledgements. A known execution denial may coexist with an unresolved audit append; a completed tool operation may coexist with an unresolved terminal audit append.

## 2. Source-row semantic transition matrix

The evidence references below identify source/test locations to be revalidated against the exact implementation at implementation time. Existing fake-sink tests do not prove Foundation typed append durability.

| Source row / branch | Execution meaning | Audit production observed | Evidence / current limitation | Contract question |
|---|---|---|---|---|
| Pre-entry validation: lease, registered tool, capability/effect, key/payload, approval, adapter and per-call authorization checks | Rejected before invocation claim or adapter entry | Not uniformly audited by ToolBroker; no event must be invented | `ToolBroker.invoke`; focused denial tests in `tests/test_tia_tool_broker.py` | **D02 DECISION REQUIRED:** define whether any of these denials are in EC-08 scope. Do not silently add producer rows. |
| Destination fencing unavailable | `not_executed_destination_fence_unavailable`; effectful adapter not entered | One denial audit attempt | `ToolBroker.invoke`; ToolBroker fake-sink tests | Is this a semantic transition event or a state/diagnostic update? **D02 DECISION REQUIRED.** |
| Invocation-ledger fence unavailable | `not_executed_fence_unavailable`; adapter not entered | One denial audit attempt | `ToolBroker.invoke`; policy-bound ledger integration tests | Event vs state update and stable semantic identity: **D02 DECISION REQUIRED.** |
| Atomic lease/attempt fence rejects claim | `not_executed_stale_lease`; adapter not entered | One denial audit attempt | `ToolBroker.invoke`; lease/fencing tests | Event vs state update and identity boundary: **D02 DECISION REQUIRED.** |
| Invocation claim conflicts or requires reconciliation | No new adapter execution is authorized | No uniform ToolBroker audit append on these exception branches | `ToolBroker.invoke`; invocation-ledger conflict/reconciliation tests | Whether conflict/reconciliation state is an EC-08 event is **D02 DECISION REQUIRED**; do not synthesize one. |
| Cached READ_ONLY result | Existing completed result returned without a second adapter call | `idempotent_replay` audit attempt | `test_read_only_call_is_audited_and_completed_result_replays_without_second_call` in `tests/test_tia_tool_broker.py` | Is each replay a distinct event, a state update, or a linked observation? **D02 DECISION REQUIRED.** |
| Start append accepted by current sink call | Claim is retained; adapter may proceed after the call returns | `started` append attempt before adapter entry | `ToolBroker.invoke`; fake-sink tests; current sink returns no receipt | Define typed append proof and the point at which the producer may enter the adapter: **D02 + Foundation contract required.** |
| Start append raises / acknowledgement lost | Execution is not entered; claim retained and reconciliation required | Append state is unknown to the caller; may have committed | `test_start_audit_lost_ack_retains_claim_and_blocks_same_identity_replay`; `test_start_audit_definite_rejection_also_retains_claim_without_typed_ack_contract` | A typed REJECTED vs UNKNOWN result and exact lookup/recovery semantics are required. No new event identity or replay may be inferred. |
| Adapter entered; ambiguous exception/timeout | `outcome_unknown`; external/internal effect may have occurred | Terminal `outcome_unknown` append attempted; reconciliation hook is attempted independently in current source | `tests/test_tia_tool_broker.py`; `tests/test_tia_ec12_broker_gateway_integration_probes.py`; current `tool_broker.py` | Does UNKNOWN create an immutable event, transition an existing record, or both? **D02 DECISION REQUIRED.** |
| Trusted pre-provider signal | `not_executed_before_provider`; trusted adapter/gateway signal states provider operation was not entered | Terminal denial append attempted in the relevant gateway path | ToolBroker gateway integration probes | Preserve the trusted signal boundary. Event vs state update and proof fields: **D02 DECISION REQUIRED.** |
| Adapter returns; output validates; invocation ledger completes | `completed`; operation result known and invocation ledger is completed | Terminal `completed` append attempted after ledger completion | ToolBroker success tests; PostgreSQL ToolBroker integration path | A failed audit append cannot roll back an already committed effect. Define reconciliation linkage/append proof; **D02 DECISION REQUIRED.** |
| Terminal append raises after successful execution | Execution remains completed; reconciliation required; no blind adapter replay | Append may be rejected or may have committed without acknowledgement | `test_final_audit_failure_after_tool_execution_requires_reconciliation` (fake sink append-then-raise) | Distinguish execution completion from append state; exact lookup must resolve the same semantic event, not create a fresh one. |
| Reconciliation hook / terminal audit after fresh UNKNOWN transition | Execution remains UNKNOWN and non-replayable absent authoritative resolution | Current source attempts hook and terminal audit independently after fresh exact UNKNOWN transition | PR #1494 source revalidation; ToolBroker integration tests | Hook outcome, durable case identity, append result and ordering remain separate evidence; source sequencing alone is not durability proof. |

### 2.1 Required invariant across all rows

An unresolved audit append must never authorize:
- a fresh event ID for the same logical semantic transition;
- a second adapter/provider execution;
- conversion of UNKNOWN into REJECTED or COMMITTED without authoritative evidence;
- deletion or rewriting of prior evidence;
- treating a filtered list result or an unrelated correlation match as exact event proof.

A retry must carry the same logical transition identity **only after D02 selects and versions the identity contract**. This proposal deliberately does not define that identity's preimage or algorithm.

## 3. Candidate producer identity and envelope requirements (unselected)

The eventual contract needs to distinguish at least:
- invocation/task identity;
- attempt identity where supplied by a governed lease;
- semantic transition identity (not interchangeable with task, attempt, idempotency key or Foundation event ID);
- immutable event content/version;
- append receipt and exact read-back identity;
- correlation context, which does not itself prove causation or identity.

**D02 decisions still open:** semantic transition key/preimage; event-ID derivation; canonical encoding and version; immutable fields; treatment of repeated replay; whether selected branches are events or state updates; transaction-owner binding; exact lookup result vocabulary; and behavior under append/read-back ambiguity. Do not derive these from current SHA-256 payload digest or UUID sink behavior.

## 4. D04 records/provenance boundary

The following reflects the current D04 minimization direction, not an approved final schema.

| Field / evidence | Proposed handling | Conditions / unresolved points |
|---|---|---|
| `event_id` | Retain as source event identity | Stable retry identity and algorithm are D02 decisions; current UUID-per-call is not retry-safe. |
| `actor_id` | Preserve source-asserted value verbatim | Do not infer personhood or actor namespace from string. Actor-kind/provenance needs trusted evidence. |
| `action` | Preserve exact registered producer action (`tia.tool.invoke`) | Not a substitute for D05 policy-class evidence. |
| `resource_type`, `resource_id` | Typed task resource; store task ID once as `resource_id` | Do not duplicate task ID in free-form reason. |
| `scope_key` | Preserve exact opaque source scope key | Current sink selects Business, else Company, else Group; this does not prove full ancestry or source authorization. |
| `outcome` | Preserve source-native execution disposition | Closed/versioned vocabulary requires D02; never use as append status. |
| `occurred_at`, `correlation_id` | Preserve with explicit source semantics | Foundation creation time is not necessarily provider-effect time; correlation is not causation. |
| `tool_id` | Canonical registered tool identifier | Canonical registration and grammar/length bounds need decision. |
| `attempt_id` | Conditional; only from governed lease | Do not invent for role-only/unbound execution. |
| `idempotency_key`, `payload_digest` | Conditional; retain only if D02 proves distinct reconciliation need | Current payload digest implementation is not an approved D02 digest preimage/version. |
| `approval_ref` | Conditional; only after exact approval verification | No caller-supplied unverified reference may be presented as approved provenance. |
| Raw payload, secrets, provider response, exception text, unrestricted free text | Prohibited from the audit record | Continue payload-free/minimized record design; sentinel tests required. |

Current sink reason concatenates task ID, tool ID, idempotency key, payload digest and approval reference (plus attempt ID) as free text. This is a source fact and a known mismatch with the D04 minimization direction; this proposal does not change it.

## 5. D05 actor/effect and scope evidence

- D05 disposition: policy-bound `READ_ONLY` is `FOUNDATION_ONLY`; policy-bound `INTERNAL_WRITE` and `EXTERNAL_SIDE_EFFECT` are `WITNESS_REQUIRED`.
- The policy-bound worker path has evidence of authenticated employee/worker binding and task scope checks in the bounded Foundation authorizer integration test.
- The role-only path records `context.role.role_id` as the audit actor. A role ID is not an employee/principal identity; D05 classifies role-only attribution as `UNKNOWN / NOT_PROVABLE` for EC-08 closure.
- The above is not a general runtime ban on role-only execution. It is also not proof that a role-only event satisfies attributable audit requirements.
- ToolSpec effect and task policy effect are present in the broker's decision logic, but the current Foundation sink does not persist them as typed audit fields.
- The current sink derives one opaque scope key from a typed Scope. It does not independently authenticate the actor, prove scope ancestry, or persist full parent scope identifiers.

**Required before closure:** explicit trusted actor kind/provenance; effect/policy-class evidence; exact scope authorization and ancestry provenance; and a decision on role-only activity. These are not supplied by this proposal.

## 6. Foundation append, exact lookup and transaction ownership requirements

A future TIA sink contract must be reviewed against the Foundation-owned append contract and must not create a parallel audit journal.

At minimum, acceptance evidence must distinguish:
- **COMMITTED:** durable append acknowledgement with a receipt tied to the exact immutable event;
- **REJECTED:** authoritative proof that this event was not committed;
- **UNKNOWN:** append may have committed; caller cannot infer absence or safely allocate a new identity;
- exact lookup: FOUND_EXACT, NOT_FOUND_AUTHORITATIVE, CONFLICT, or UNKNOWN (subject to D02/ Foundation vocabulary approval).

These labels are requirements for review, not accepted API names or a selected contract. Exact lookup must be against the authoritative primary/read path with completeness semantics, not a filtered list or stale replica.

Transaction ownership must be explicit:
- a sink may join a caller-owned unit of work but must not commit or roll it back;
- a standalone append may own its short transaction only under an approved Foundation contract;
- a receipt staged inside an outer unit of work is not final COMMITTED proof until the owner commits and confirms;
- rollback, commit-ack loss, connection loss and process restart must preserve the UNKNOWN/reconciliation boundary.

Do not implement a TIA migration until D02 event semantics, D04 records fields, D05 actor/effect requirements, Architecture/Security and Foundation transaction/read-back acceptance are resolved.

## 7. Test-gap matrix (not evidence of existing coverage)

| Required test | What it must prove | Current bounded evidence / gap |
|---|---|---|
| Real PostgreSQL ToolBroker → TIA sink → Foundation typed append integration | One event's immutable fields and receipt survive the complete path | No such typed TIA sink path identified; current integrated policy-bound persisted-event test uses SQLite reference Foundation. |
| Stable identity on same semantic-event retry | Same transition resolves to same identity/content | Current sink creates a fresh UUID per call; no accepted identity contract. |
| Exact duplicate vs same-ID content conflict | Duplicate exact content is idempotent; changed immutable content conflicts | Foundation store-level duplicate/conflict tests exist; not integrated through TIA sink. |
| Definite append rejection | REJECTED is distinguishable from UNKNOWN; adapter remains unentered for start row | ToolBroker fake-sink rejection test only; no typed TIA/Foundation proof. |
| Append-then-error / lost commit acknowledgement | Exact authoritative lookup resolves same event without fresh identity | Current fake sink append-then-raise test; no full TIA sink + PostgreSQL lost-ack test identified. |
| Primary read-back unavailable/incomplete/stale | Result remains UNKNOWN; no negative inference from incomplete evidence | No TIA integration test identified. |
| Process restart after append ambiguity | Reconciliation resolves original event identity and does not replay effect | SQLite normal reopen test exists; not ambiguity/recovery test. |
| Outer UoW commit/rollback | Audit and domain participant share owner transaction; staged receipt is not final commit | Foundation repository UoW tests exist; no TIA sink integration proving caller ownership. |
| Role-only actor integration | Persist role actor distinctly without mislabelling as person; enforce D05 disposition | Separate actor-selection tests exist; no bounded concrete-sink persisted-event integration found. |
| Early denial coverage | Explicitly enumerate which pre-entry denials are in/out of EC-08; no fabricated events | Current branches are not uniformly audited; decision required. |
| Sensitive-field sentinel scan | Payload, secret, provider response and exception sentinels never persist | Payload-free normal tests exist; full failure-path sentinel scan not identified. |
| Exact scope provenance | Authorized exact Business/Company/Group ancestry is provable, not inferred from opaque key | Sink requires Scope and selects one key; ancestry proof remains absent at sink boundary. |
| Actor-kind/effect typed fields | Trusted actor kind and effect/policy class persist with source evidence | Current sink does not persist these as typed fields. |
| Complete history / witness semantics | Required transitions cannot be omitted, reordered or hidden by filtered query | Existing exact event/list tests do not prove complete witnessed history. |

## 8. Sequencing and decision ownership

1. D02 Owner decision: select semantic transition rows, event-vs-state-update treatment, immutable envelope/version, stable identity and recovery semantics.
2. D04 decision: finalize minimum records/provenance fields, conditional fields, bounds/grammars and prohibited content.
3. D05 + Architecture/Security: resolve actor kind, role-only path, effect-class witness requirements and exact scope evidence.
4. Foundation: accept typed append, exact primary lookup, complete history and explicit UoW/receipt semantics.
5. Only after the above: implement the TIA sink adapter and producer integration tests; keep invocation ledger and Foundation audit responsibilities distinct.
6. Re-run exact-head PostgreSQL and full relevant CI, then obtain W1/#521 and TIA integration gate decisions. No gate is closed by this document.

## 9. Non-authorization and status

This document changes no code, schema, API, runtime composition, permissions, credentials, provider configuration, retention, export, deployment or external workflow. It does not authorize data transfer, live provider use, paid usage, supplier outreach, production activation, replay or gate waiver.

**Status remains: PROPOSAL / NOT SELECTED / NOT ACCEPTED.** D02 EC-08, D04, D05, Foundation append/read-back/UoW acceptance, W1 / Issue #521 and TIA production integration / Issue #455 remain open unless separately and explicitly closed by their accountable owners.


## 10. Owner-selected EC-08 source mapping — 21 December 2026

**Authority:** TIA-DEC-2026-12-21-05 (Owner-approved D02 selection).  
**Implementation state:** source-mapped / not implemented / not tested end-to-end / not operationally accepted.

The Owner selected the existing ToolBroker-emitted rows below for the exact producer action `tia.tool.invoke`. This section supersedes the historical "D02 DECISION REQUIRED" labels in the original proposal only for the selected semantic classification. The historical matrix is retained as evidence of the pre-decision state.

| Selected source row | Current ToolBroker source evidence | Selected semantic classification | Producer-side boundary / still open |
|---|---|---|---|
| Destination-fence unavailable | `src/tia/agents/tool_broker.py`: `record_attempt(... outcome="not_executed_destination_fence_unavailable")` before raising `ToolLeaseFenceRejected` | Immutable denial event | Concrete identity inputs and envelope projection are unselected; audit sink currently has no typed receipt. |
| Invocation-ledger fence unavailable | Same module: `outcome="not_executed_fence_unavailable"` before adapter entry | Immutable denial event | Same identity/receipt gaps. |
| Stale lease / atomic claim fence rejected | Same module: `outcome="not_executed_stale_lease"` in `ToolInvocationLeaseFenceRejected` handler | Immutable denial event | Same identity/receipt gaps; preserve source-native denial. |
| Cached READ_ONLY result replay | Same module: cached result branch calls `record_attempt(... outcome="idempotent_replay")` and returns cached result without second adapter call | Distinct immutable observation event per replay | Must have distinguishable stable observation identity; does not resolve any earlier terminal append ambiguity. If identity cannot distinguish observations, defer emission rather than invent identity. |
| Start | Same module: `record_attempt(... outcome="started")` after claim and before adapter invocation | Immutable start event | Adapter entry must be blocked unless authoritative typed receipt is COMMITTED. Current legacy `None` return is not proof and current behavior is not yet compliant with this selected future gate. |
| Trusted pre-provider denial | Same module: `outcome="not_executed_before_provider"` in trusted pre-provider failure path | Immutable terminal denial event for same invocation attempt | Preserve trusted signal semantics; no new event for untrusted exception text. |
| Ambiguous adapter outcome | Same module: `outcome="outcome_unknown"` after adapter entry and ambiguous failure | Immutable terminal outcome event; execution state remains UNKNOWN | No automatic effect replay. D01 operational case/queue/release path and stable event identity remain open. |
| Completed | Same module: `outcome="completed"` after validated adapter return and invocation-ledger completion | Immutable terminal completion event | Terminal append ambiguity does not authorize repeating effect. Exact same-event read-back/reconciliation is not implemented end-to-end. |

**Explicitly deferred from EC-08 v1:** generic pre-entry validation denials and `ToolIdempotencyConflict` / `ToolReconciliationRequired` claim-conflict branches. They remain execution/control states, not inferred Foundation audit events. This selection does not prohibit separate future governance decisions.

### 10.1 Source-level invariants and known non-conformance

- Execution state and Foundation append state remain separate dimensions.
- The current `ToolAuditSink.record_attempt` protocol returns `None`; a normal return is not authoritative COMMITTED.
- `FoundationRegistryToolAuditSink` still generates a fresh `tia-audit:{uuid}` for each call, calls legacy `append_audit`, and has no typed receipt or exact lookup.
- The current sink chooses one `scope_key` (Business else Company else Group) and places task/tool/idempotency/digest/approval/attempt metadata into free-form `reason`. This is not an accepted final D04 projection and does not prove full scope ancestry.
- Cached READ_ONLY replay currently returns the cached result and separately attempts `idempotent_replay`; the existing behavior does not prove that event was durably committed.
- Start append failure retains the claim and prevents same-identity retry; terminal append failure after effect completion leaves execution completed and must not re-run the adapter. These existing behaviors are characterization, not typed-append conformance.

### 10.2 Required next implementation prerequisites

1. D04 approval of exact minimal fields, provenance, bounds, prohibited content and retention.
2. D05 / Architecture-Security acceptance of actor kind, role-only treatment, effect classification, witness requirements and exact scope ancestry evidence.
3. D01 acceptance of UNKNOWN case identity, queue ownership, alerts/escalation, operator resolution and release controls, including cached READ_ONLY behavior while prior terminal append remains UNKNOWN.
4. Foundation + Architecture/Security acceptance of authoritative PostgreSQL typed append/receipt, exact primary lookup, completeness semantics, caller-owned UoW versus Foundation-owned transaction, commit/rollback/lost-ack recovery and failure domain.
5. Only then implement one Foundation-backed adapter and WP-B/WP-C/WP-D tests. No parallel audit journal/table and no guessed producer identity.

**Disposition:** D02 source-row classification is selected. Concrete identity, envelope, API, final field schema, operational UNKNOWN workflow, cross-domain acceptance and implementation remain open.
