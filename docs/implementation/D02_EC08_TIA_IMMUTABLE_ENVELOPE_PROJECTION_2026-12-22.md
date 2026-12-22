# D02 EC-08 — TIA Immutable Envelope Projection

**Date:** 22 December 2026  
**Scope:** `tia.tool.invoke`, eight Owner-selected immutable semantic rows  
**Status:** INTERNAL FIELD-MAPPING RECOMMENDATION / D04-D05 + FOUNDATION ACCEPTANCE REQUIRED / NO IMPLEMENTATION AUTHORIZATION  
**Related:** `D02_EC08_TIA_SOURCE_TRANSITION_IDENTITY_DESIGN_2026-12-22.md`; D04-W1-EC08-002; D05-W1-FND061-001; `EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`.

## 1. Purpose

Turn the accepted D04 minimization conditions and D05 actor/effect dispositions into a concrete candidate mapping for the existing provider-neutral `FoundationAuditEnvelopeV1`. This is a technical mapping recommendation, not a new D04/D05 decision. It must be accepted by the relevant cross-domain contract before implementation.

## 2. Candidate field projection

| Envelope field | Proposed source | Rule / acceptance condition |
|---|---|---|
| `source_system` | Fixed `tia.tool_broker` | Stable namespace for the TIA ToolBroker producer. |
| `source_event_id` | Durable source-intent ID | `tia.tool.invoke:v1:<intent_uuid>`; generated once and frozen with the event content. |
| `producer_event_name` | Fixed `tia.tool.invoke` | Exact D05-approved Foundation action; do not replace with an invented per-outcome action. |
| `actor_ref` | Exact source actor selected by ToolBroker | Policy-bound: preserve `context.worker_id` as a worker reference. Role-only: preserve `context.role.role_id` as a role reference, never as a person. |
| `actor_kind` | Trusted execution provenance | Policy-bound worker kind only when the Foundation-authenticated worker proof is present; role-only uses role kind and remains UNKNOWN / NOT_PROVABLE for D05 attributable-actor closure. Do not infer from string shape. |
| `scope_ref` | Exact source-native opaque `scope_key` | Preserve the exact current source value without parsing, widening, reconstructing or inferring Group/Company/Business ancestry. It does not prove full ancestry. |
| `resource_type` | Fixed `tia_tool_invocation` | Exact task-invocation resource discriminator. |
| `resource_id` | `task_id` | Retain task ID once, here; never duplicate it in free-form reason/provenance. |
| `outcome` | ToolBroker's closed selected row | One of the eight selected source-native values; execution outcome only, never append state. |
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

The authenticated worker path checks the Foundation principal's employee ID equals the claimed worker ID and validates exact role/scope assignment. PR #1940 adds `AgentActorProvenance` to `AgentExecutionContext` for the concrete Foundation authorizer path. It carries distinct `principal_id`, fixed `principal_type=virtual_agent` (guaranteed by Foundation's `authenticate_virtual_agent` contract), `employee_id`, `worker_id`, `role_id`, exact task `Scope`, and the Foundation authentication timestamp. The temporary Foundation session is revoked before the typed result returns. The source event/sink does not yet serialize this object into the envelope; D04 must accept the reference grammar before it is used for audit persistence. Legacy/custom worker authorizers without the richer method continue through the compatibility fallback and do not fabricate this proof.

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

## 7. Foundation storage compatibility direction

The current PostgreSQL Foundation store persists the legacy ten-column `audit_events` record. The new envelope must not be shoved into the legacy `reason` field.

Preferred direction:
1. Keep the existing `audit_events` table as the one authoritative Foundation audit system of record.
2. Add the source namespace/event ID pair and the full canonical immutable envelope to that same table through a backward-compatible, additive migration only after Foundation/Architecture-Security accepts the schema.
3. Preserve the legacy `event_id` unique constraint and define a collision-safe mapping from the source-namespaced identity pair; never rely on an ambiguous delimiter concatenation without a versioned grammar and uniqueness proof.
4. Keep legacy columns populated through a documented projection for existing consumers; do not silently change their semantics.
5. Add a unique constraint/index for `(source_system, source_event_id)` and exact primary lookup over that pair.
6. Store full canonical immutable content in an authoritative column; a digest may accelerate comparison but cannot replace full-content equality.
7. Keep exact lookup on the authoritative primary; incomplete read, replica uncertainty, timeout or unproven absence returns UNKNOWN.
8. Do not create a parallel Foundation audit table or treat the SQLite reference table as production storage.

The exact migration, column types, backfill/defaults, legacy compatibility, transaction reference, primary/replica behavior, backup/restore, retention and failure-domain proof remain Foundation/Architecture-Security acceptance items.

## 8. Decisions still open

1. D04: accept the proposed reference allowlist, especially retaining the exact contract-qualified `tool_ref` and `idempotency_key`, and omitting duplicate `payload_digest` by default; finalize syntax, byte limits and lifecycle.
2. D05: confirm the exact worker/role actor representation, effect reference and witness obligations for the eight rows.
3. D02: bind the source outbox intent to the source transition and define replay-observation append-failure behavior without weakening the accepted Option A.
4. Foundation/Architecture-Security: accept the same-store additive schema, identity uniqueness, exact primary lookup, transaction owner and compatibility/failure-domain contract.
5. Keep role-only attribution UNKNOWN / NOT_PROVABLE and scope ancestry UNKNOWN / NOT_PROVABLE unless independent source evidence closes them.

## 9. Non-authorization

This document changes no code, schema, API, permissions, credentials, retention, provider behavior, external delivery, deployment or production state. It does not authorize the Foundation migration, TIA outbox, sink migration, witness bridge, runtime activation or W1/#521, DB2-L/#1358 or TIA Production/#455 closure.

**Result:** the identity mechanism is now defined for internal planning; the immutable envelope is narrowed to a minimal, source-grounded candidate. The next step is acceptance/reconciliation of the conditional D04/D05 fields and the same-store Foundation schema contract, not speculative coding.
