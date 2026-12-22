# D02 EC-08 — TIA Immutable Envelope Projection

**Date:** 22 December 2026  
**Scope:** `tia.tool.invoke`, eight Owner-selected immutable semantic rows  
**Status:** FOUNDATION PORT + SOURCE OUTBOX IMPLEMENTED / TOOLBROKER TYPED MAPPING + D05 GATE IMPLEMENTED / TIA WITNESS CONTRACT IMPLEMENTED / PRODUCTION WITNESS ADAPTER NOT SELECTED / D04-D05 CROSS-DOMAIN ACCEPTANCE OPEN  
**Related:** `D02_EC08_TIA_SOURCE_TRANSITION_IDENTITY_DESIGN_2026-12-22.md`; D04-W1-EC08-002; D05-W1-FND061-001; `EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`.

## 1. Purpose

Turn the conditional D04 minimization conditions and D05 actor/effect dispositions into a concrete candidate mapping for the existing provider-neutral `FoundationAuditEnvelopeV1`. This is a technical mapping recommendation, not a new D04/D05 decision. It must be accepted by the relevant cross-domain contract before implementation.

## 2. Candidate field projection

| Envelope field | Proposed source | Rule / acceptance condition |
|---|---|---|
| `source_system` | Fixed `tia.tool_broker` | Stable namespace for the TIA ToolBroker producer. |
| `source_event_id` | Durable source-intent ID | `tia.tool.invoke:v1:<intent_uuid>`; UUIDv5 is derived from the domain-separated, length-framed transition-key SHA-256 and frozen with the event content. A fresh observation discriminator is required for each distinct replay observation. |
| `producer_event_name` | Fixed `tia.tool.invoke` | Exact Foundation producer action. Keep this constant; do not invent a separate producer action per outcome. |
| `actor_ref` | Exact source actor selected by ToolBroker | Policy-bound: preserve `context.worker_id` as a worker reference. Role-only: preserve `context.role.role_id` as a role reference, never as a person. |
| `actor_kind` | Trusted execution provenance | Policy-bound worker kind only when the Foundation-authenticated worker proof is present; role-only uses role kind and remains UNKNOWN / NOT_PROVABLE for D05 attributable-actor closure. Do not infer from string shape. |
| `scope_ref` | Exact source-native opaque `scope_key` | Preserve the exact current source value without parsing, widening, reconstructing or inferring Group/Company/Business ancestry. It does not prove full ancestry. |
| `resource_type` | Fixed `tia_tool_invocation` | Exact task-invocation resource discriminator. |
| `resource_id` | `task_id` | Retain task ID once, here; never duplicate it in free-form reason/provenance. |
| `outcome` | ToolBroker's closed selected row | One of the eight selected source-native values; execution outcome only, never append state. This is where the semantic transition row is represented. |
| `occurred_at` | Source transition timestamp | Capture at the semantic transition, persist with intent, and never regenerate during append retry/restart. Do not call it provider-effect time unless the source proves that. |
| `correlation_id` | Trusted task correlation | Preserve when present and trusted; correlation only, not identity or causation. |
| `policy_class_ref` | D05 policy/effect decision reference | Policy-bound READ_ONLY → W1-EC-08 / FOUNDATION_ONLY; INTERNAL_WRITE → W1-EC-08 / WITNESS_REQUIRED; EXTERNAL_SIDE_EFFECT → W1-EC-08 / WITNESS_REQUIRED. Must come from trusted ToolSpec/task policy, not caller payload. |
| `provenance_refs` | Closed, versioned, D04-approved reference grammar | See §3. Preserve only source-derived references needed for exact reconciliation. |

The current envelope has no dedicated `tool_id`, `attempt_id`, `approval_ref`, `idempotency_key` or effect field. Do not silently overload unrelated typed fields. Any use of `provenance_refs` must be a formally accepted, versioned grammar with per-reference bounds and exact comparison semantics.

## 3. Conditional provenance reference set

Recommended initial allowlist, subject to D04 confirmation:

| Reference | Disposition | Rationale |
|---|---|---|
| `tool_id:<canonical-registered-id>` | REQUIRED | D04 requires the canonical ToolSpec/registry identifier. It must not be payload supplied. |
| `tool_ref:<exact-ledger-tool-ref>` | REQUIRED if needed for exact ledger join | Current invocation ledger key includes `tool_ref = tool_id + input_contract + output_contract`; do not reconstruct the contract-qualified key from an unversioned tool ID. |
| `idempotency_key:<opaque-key>` | RETAIN | Recommended because the exact TIA invocation ledger identity is `(task_id, tool_ref, idempotency_key)` and the envelope has no dedicated invocation-reference field. It remains an operation reference, not event identity. |
| `attempt_id:<governed-attempt-id>` | OPTIONAL | Include only when supplied by the policy-bound worker lease/claim. Omit for role-only execution. |
| `approval_ref:<verified-approval-id>` | OPTIONAL | Include only after authoritative EC-03 verification for the exact task/action/scope/payload context. Otherwise omit entirely. |
| `payload_digest:<algorithm-version>:<digest>` | OMIT BY DEFAULT | The invocation ledger already binds the idempotency key to its stored payload digest, and the verified approval record binds the approved payload digest. A duplicate digest in the Foundation audit event adds no distinct reconciliation key unless an end-to-end requirement demonstrates otherwise. Reintroduce only with D04 approval, a versioned canonicalization rule and a proven independent use. |
| `principal_ref:<authenticated-principal-id>` | AVAILABLE IN POLICY-BOUND CONTEXT AFTER PR #1940; D04 ACCEPTANCE REQUIRED | `AgentActorProvenance.principal_id` is captured from the authenticated Foundation `TrustedPrincipal.principal_id`; retain it distinctly from employee and worker IDs. |
| `employee_ref:<employee-id>` | AVAILABLE IN POLICY-BOUND CONTEXT AFTER PR #1940; D04 ACCEPTANCE REQUIRED | `AgentActorProvenance.employee_id` is carried separately from `worker_id`; Foundation authorization enforces their equality for the exact worker claim. Do not collapse the two fields in the audit projection. |
| `role_ref:<role-id>` | CONDITIONAL | Preserve the role separately from worker/employee identity when it is needed to prove the exact authorization decision. Do not equate role with actor. |
| `scope_proof_ref:<immutable-proof-id>` | CONDITIONAL / NOT CURRENTLY ESTABLISHED | Only if a trusted, versioned, historical Foundation scope resolver produces an immutable ancestry proof. Never synthesize it from current registry state or the opaque scope key. |

The `provenance_refs` grammar is a candidate only. It must reject unknown prefixes, duplicate singleton references, empty values, malformed encoding, control characters and oversized values. No numeric limits are invented in this document.

## 4. Actor and effect conditions

### Policy-bound worker

D05 allows:
- READ_ONLY as FOUNDATION_ONLY;
- INTERNAL_WRITE as WITNESS_REQUIRED;
- EXTERNAL_SIDE_EFFECT as WITNESS_REQUIRED, with exact human approval and destination idempotency/fencing.

The authenticated worker path checks the Foundation principal's employee ID equals the claimed worker ID and validates exact role/scope assignment. PR #1940 adds `AgentActorProvenance` to `AgentExecutionContext` for the concrete Foundation authorizer path. It carries distinct `principal_id`, fixed `principal_type=virtual_agent` (guaranteed by Foundation's `authenticate_virtual_agent` contract), `employee_id`, `worker_id`, `role_id`, exact task `Scope`, and the Foundation authentication timestamp. The temporary Foundation session is revoked before the typed result returns. The source event/sink does not yet serialize this object into the envelope; D04 must accept the reference grammar before it is used for audit persistence. Legacy/custom worker authorizers without the richer method continue through the compatibility fallback and do not fabricate this proof. If a Foundation port omits principal/authentication facts, existing worker authorization may still succeed under its existing checks, but the context carries no typed actor proof; it is not promoted to attributable-actor closure.

The source must also prove that the task execution policy effect and ToolSpec effect are consistent. A trusted policy/effect reference must not be copied from caller payload.

### Role-only execution

The current role-only path uses `role_id` as the sink actor and has no `AgentActorProvenance`. D05 explicitly classifies this as UNKNOWN / NOT_PROVABLE for EC-08 attributable-actor closure. The event may preserve `actor_ref=role_id` and `actor_kind=role` as a truthful source fact, but it must not be counted as an attributable human/employee event or as D05 closure. This document does not disable role-only runtime execution; no future effectful role-only adapter is authorized by this mapping.

## 5. Scope conditions

D04 accepts preservation of the exact opaque source scope value and prohibits parsing, reconstruction, widening or inferred ancestry. Therefore:

- keep the existing source-native opaque `scope_key` as `scope_ref` for this source version;
- do not replace it with a reconstructed tuple or a guessed parent chain;
- do not claim that `business:<id>` alone proves its Company/Group ancestry;
- if an immutable trusted scope-proof reference becomes available, carry it separately and only after D02/D05/Architecture-Security acceptance;
- otherwise the full hierarchy/ancestry remains UNKNOWN / NOT_PROVABLE, even when the ToolBroker was authorized against an exact task Scope.

This intentionally preserves the source fact without overstating what the audit record proves.

## 6. Outcome and timestamp semantics

The only accepted EC-08 v1 outcome values are:

- `not_executed_destination_fence_unavailable`
- `not_executed_fence_unavailable`
- `not_executed_stale_lease`
- `idempotent_replay`
- `started`
- `not_executed_before_provider`
- `outcome_unknown`
- `completed`

No generic pre-entry validation denial or invocation claim-conflict/reconciliation branch is added.

`outcome` describes ToolBroker execution semantics. Foundation append state remains a separate typed receipt state. The source transition timestamp must be frozen with the durable intent; Foundation append/recording time is a distinct fact and must not overwrite it.

## 7. Foundation storage compatibility direction — implementation status

PR #1942 implements the typed Foundation append/read/resolve port on the existing `audit_events` table:

1. Keep `audit_events` as the one authoritative Foundation audit system of record.
2. The new migration component `group_foundation.audit_events.typed_contract` adds nullable `source_system`, `source_event_id`, `schema_version` and full canonical `immutable_content BYTEA` to that same table. The old exact-ten-column v1 migration history/checksum is preserved and is not re-verified against the expanded table. No parallel Foundation event table.
3. Preserve the legacy global `event_id` uniqueness constraint through a domain-separated, length-framed SHA-256 compatibility mapping from the source identity pair; do not use delimiter concatenation.
4. Legacy methods/readers remain compatible. Typed legacy projection leaves free-form `reason` empty; it does not serialize raw payload or arbitrary metadata.
5. The typed source identity pair has a partial unique index; all typed columns are all-or-none. Exact primary lookup is protected by a transaction-scoped advisory lock for the source identity.
6. Full canonical immutable bytes are stored and compared; a digest does not replace byte equality.
7. The adapter implements standalone commit-ack recovery and caller-owned STAGED/resolve semantics. Replica uncertainty, incomplete read and unproven absence remain UNKNOWN.
8. The SQLite reference adapter is not production storage. The TIA source outbox is a separate source-side delivery intent, not a second Foundation audit store.

The implementation is code-level only. No production database migration was applied. Foundation/Architecture-Security acceptance of the API/receipt, exact primary read-back, complete-absence proof, transaction owner, legacy export/readers, backup/restore, retention and failure-domain boundaries remains open.

## 8. Decisions still open

1. D04: accept the proposed reference allowlist, especially retaining the exact contract-qualified `tool_ref` and `idempotency_key`, and omitting duplicate `payload_digest` by default; finalize syntax, byte limits and lifecycle.
2. D05: confirm the exact worker/role actor representation, effect reference and witness obligations for the eight rows.
3. D02: bind the source outbox intent to the source transition and define replay-observation append-failure behavior without weakening the accepted Option A.
4. Foundation/Architecture-Security: accept the same-store additive schema, identity uniqueness, exact primary lookup, transaction owner and compatibility/failure-domain contract.
5. Keep role-only attribution UNKNOWN / NOT_PROVABLE and scope ancestry UNKNOWN / NOT_PROVABLE unless independent source evidence closes them.

## 9. Non-authorization

This document records code-level implementation in PRs #1942 and #1944–#1946. Those PRs add migration files and adapters, but no production database migration was applied, no ToolBroker sink was activated, and no external delivery, credential, provider behavior, deployment or production release occurred. It does not close D04/D05 or Foundation/Architecture-Security acceptance, authorize the witness bridge or runtime activation, or close W1/#521, DB2-L/#1358 or TIA Production/#455.

**Result:** the Foundation typed port and TIA source outbox/relay exist in code, but the candidate envelope mapping is not accepted or wired into ToolBroker. The next step is to bind source intents atomically to invocation-ledger transitions, then reconcile the conditional D04/D05 reference grammar and cross-domain acceptance before runtime activation.


## 10. Implementation status — 22 December 2026

- PR #1942 merged as `76d015021540a5a7f82fe676cc0202c9cdda6cc8`: typed PostgreSQL Foundation append/read/resolve on the same `audit_events` table.
- PR #1944 merged as `8c204f56ccc6d774459b42c0a9f9699f1ae33cf2`: PostgreSQL TIA source outbox `tia_tool_audit_outbox` and Foundation relay.
- PR #1945 merged as `659257eac8f6f2cd1ab4219626ab7b30a0ee5c30`: exact eight-outcome allowlist and explicit PostgreSQL conformance workflow coverage; **687 tests passed**, including the outbox module.
- PR #1946 merged as `bb884f6a72a85b87111dd6e1015848a6786d839a`: fixed `producer_event_name="tia.tool.invoke"`; selected transition row remains in `outcome`. Exact-head PostgreSQL conformance again passed **687 tests**, with TIA Runtime and Enterprise acceptance also successful.
- Not yet implemented: envelope construction from the real ToolBroker execution context; injection of the outbox into `PostgreSQLTIAToolInvocationLedger`; atomic intent writes with claim/complete/not-executed/unknown/replay transitions; and runtime relay composition. The current ToolBroker still uses the legacy audit sink.
- D04 field allowlist/size bounds/canonicalization/retention/export, D05 actor/effect/witness acceptance, Foundation/Architecture-Security acceptance and production gates remain open.




## 8. Implemented D05 policy-class reference grammar — 22 December 2026

PR #1959 implements the `policy_class_ref` mapping using only trusted ToolSpec effect and exact authenticated worker provenance. The TIA outbox enforces this finite v1 allowlist:

| Exact reference | Disposition | Relay behavior |
|---|---|---|
| `D05-W1-FND061-001/FOUNDATION_ONLY/READ_ONLY` | Policy-bound READ_ONLY | Foundation exact append/read-back may acknowledge source delivery. |
| `D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE` | Policy-bound INTERNAL_WRITE | Foundation alone cannot acknowledge; source remains PENDING and adapter entry is blocked. |
| `D05-W1-FND061-001/WITNESS_REQUIRED/EXTERNAL_SIDE_EFFECT` | Policy-bound EXTERNAL_SIDE_EFFECT | Foundation alone cannot acknowledge; source remains PENDING and adapter entry is blocked. |
| `D05-W1-FND061-001/UNKNOWN_NOT_PROVABLE/ROLE_ONLY` | Role-only actor form | Preserve the role actor without treating it as a human; not accepted for EC-08 attributable-actor closure. |

The reference is derived from the registered ToolSpec and verified execution provenance, never caller payload. No independent witness adapter is configured. WITNESS_REQUIRED remains deliberately non-activatable until the separately durable witness contract and receipt/recovery proof are implemented.


## 9. TIA-owned witness contract implementation — 22 December 2026

- Owner accepted Option B in `D02_EC08_TIA_INDEPENDENT_WITNESS_BRIDGE_OWNER_DECISION_2026-12-22.md`.
- PR #1962 merged as `0aea4ba49c5543fab04640beedb57212798bffe3`.
- The TIA-owned `TIAAuditWitnessStore`, intent/receipt records and coordinator are implemented in `src/tia/agents/audit_witness.py`. They do not import or reuse Group Tool EC-10 witness event types, identities, stream or stores.
- WITNESS_REQUIRED relay path now orders PREPARED TIA witness → exact Foundation append/read-back → COMMITTED TIA witness receipt → TIA source outbox DELIVERED. If no caller-supplied witness store exists, Foundation is not appended and the event stays PENDING; adapter entry remains blocked.
- Migration 0021 adds the bounded `TIA_WITNESS_CONFLICT` terminal quarantine code. READ_ONLY remains Foundation-only.
- Exact-head CI passed: 297 TIA Agent Runtime unit tests, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- The in-memory adapter is test-only. No durable independent provider, cryptographic receipt authenticity, authenticated complete-history proof, trusted checkpoint/anti-rollback, restore/failover or production operations have been established. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 10. Exact witness coordinator policy enforcement — 22 December 2026

- PR #1964 merged as `86a7caf35c3b8643d1a62bc41b730da8ee6a90ac`.
- The TIA witness coordinator independently validates the exact D05 WITNESS_REQUIRED allowlist (INTERNAL_WRITE / EXTERNAL_SIDE_EFFECT), fixed `tia.tool_broker` source, fixed `tia.tool.invoke` producer action, the eight D02 outcomes and worker actor kind. It rejects role actors and malformed policy references.
- The ToolBroker composition test verifies that a caller-supplied TIA witness store is wired into the exact relay/coordinator graph, while the default builder remains unconfigured and fail-closed.
