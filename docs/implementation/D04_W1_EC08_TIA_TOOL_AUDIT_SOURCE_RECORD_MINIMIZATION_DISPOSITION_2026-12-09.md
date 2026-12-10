# D04-W1-EC08-002 — TIA ToolBroker Audit Source-Record Minimization Disposition

**Decision date:** 2026-12-09  
**Department:** D04 Learning, Development & Knowledge Management  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** ACCEPT-WITH-CONDITIONS — EC-08 records/provenance objective only  
**Policy class / source action:** W1-EC-08 / `tia.tool.invoke`  
**Source:** `FoundationRegistryToolAuditSink` and `ToolBroker.invoke`  
**Related:** FND-061; `D04_W1_EC08_TIA_TOOL_AUDIT_SOURCE_RECORD_MINIMIZATION_PROPOSAL_2026-12-08.md`; `D04_W1_EC08_TIA_TOOL_AUDIT_CORE_PROVENANCE_FIELDS_PROPOSAL_2026-12-08.md`; `W1_D02_TIA_FOUNDATION_AUDIT_APPEND_ACK_AND_READBACK_CONTRACT_PROPOSAL_2026-12-08.md`; `W1_D05_FND061_TOOLBROKER_ACTOR_EFFECT_DISPOSITION_2026-12-09.md`; Issue #521.

## 1. Decision

D04 accepts with conditions the source-record minimization and provenance objectives proposed for the single EC-08 Foundation ToolBroker audit action `tia.tool.invoke`.

The accepted records direction is:

1. Preserve each justified identity and provenance field once, in its authoritative typed location where one exists.
2. Do not duplicate `task_id` in free-form `reason`; the current source already uses it as typed `resource_id`.
3. Do not retain raw tool payload, serialized task, provider response, exception/stack trace, credentials, secrets, secret aliases, approval-evidence content or unrestricted free text in this audit source record.
4. Keep the Foundation source record, TIA invocation ledger, EC-03 approval record, Group Tool witness stream and operational incident/reconciliation records separate. References may correlate them only where the source and authorization contract justify the link.
5. Preserve source-native distinctions and unresolved provenance as UNKNOWN / NOT_PROVABLE. Minimization must not manufacture missing actor, scope, causation, event identity or history evidence.

This is a D04 records/provenance disposition only. It is not D02 technical-contract acceptance, D05 actor/effect policy, Architecture/Security acceptance, AD-040 assurance or W1 gate acceptance.

## 2. Field-level disposition

| Field | D04 disposition | Conditions / boundary |
|---|---|---|
| `task_id` | RETAIN ONCE as typed `resource_id`; REMOVE from `reason` | Preserve the exact task resource reference. Do not duplicate it in another free-form field. |
| `tool_id` | RETAIN | Must be the canonical registered tool identifier from the trusted ToolSpec/registry path, not a payload-supplied display string. Contract/version binding remains a D02 decision. |
| `idempotency_key` | RETAIN CONDITIONALLY | Retain only if D02 proves it is needed for audit-to-invocation-ledger reconciliation and no equally reliable typed reference already provides that link. Treat as opaque operational metadata, not as event identity. |
| `payload_digest` | RETAIN CONDITIONALLY | Retain only if D02 confirms the exact reconciliation/approval purpose and binds it to an explicit canonicalization/algorithm version. Never retain payload bytes. The digest is not a complete event-integrity proof. |
| `approval_ref` | RETAIN ONLY WHEN PRESENT AND SUCCESSFULLY VERIFIED | It must resolve to the authoritative EC-03 approval record for the exact task/action/scope/payload context. An identifier alone is not proof of approval. |
| `attempt_id` | RETAIN WHEN PRESENT | Only when sourced from the governed worker lease/claim. Do not synthesize it for role-only execution or conflate it with task, invocation or event identity. |
| `actor_id` | PRESERVE SOURCE FACT; ATTRIBUTION CONDITIONAL | Do not label a role ID as a human, employee or authenticated principal. Apply the D05 FND-061 actor/effect disposition; role-only attribution remains UNKNOWN / NOT_PROVABLE for EC-08 closure. |
| `scope_key` | PRESERVE EXACT OPAQUE SOURCE VALUE | Do not parse, reconstruct, widen or infer scope ancestry. D02 must define the authoritative scope resolver; unresolved ancestry remains UNKNOWN / NOT_PROVABLE. |
| `outcome` | PRESERVE SOURCE-NATIVE EXECUTION OUTCOME | Do not normalize away source outcomes. This field describes ToolBroker execution disposition, not whether the audit append committed. |
| `correlation_id` | RETAIN WHEN SOURCE-SUPPLIED AND TRUSTED | Correlation only; it is not a source event ID, causation proof, invocation key or completeness proof. Do not fabricate missing values. |
| `event_id` | PRESERVE AS DISTINCT SOURCE EVENT ID; SEMANTICS OPEN | D02 must decide stable semantic-transition identity and retry/restart behavior. D04 does not select an algorithm or allocation mechanism. |
| `occurred_at` | PRESERVE SOURCE-NATIVE TIME | Do not reinterpret event construction time as proof of business-effect time. D02/source mapping must distinguish required operation timestamps where applicable. |
| `reason` | NO UNRESTRICTED FREE-FORM CONTENT | Remove duplicated task ID and do not use this field as a container for arbitrary identifiers, payload, provider response or exception text. Its final source representation and any permitted bounded contents remain subject to D02/D04 review. |

## 3. Bounds and syntax

The inspected source currently establishes only these relevant facts:

- ToolBroker rejects empty idempotency keys and applies a 256-character maximum.
- ToolBroker currently computes a 64-character lowercase hexadecimal SHA-256 payload digest over canonical JSON payload bytes.
- The sink does not enforce closed identifier grammars, finite per-field UTF-8 byte limits, control-character rejection or an aggregate metadata/reason ceiling for the other relevant values.

D04 therefore requires that any future accepted source representation have closed, versioned syntax; per-field UTF-8 byte bounds; control-character handling; an aggregate serialized-record bound; and explicit digest/canonicalization versioning.

**No new numeric limits or identifier grammars are selected by this decision.** The 256-character idempotency-key bound and current digest shape are source observations, not a general-purpose limit for other identifiers or a sink-level accepted contract. D02/D04 must derive any further bounds from exhaustive actual producer/source evidence and compatibility tests. Values must never be silently truncated or reinterpreted.

## 4. Core provenance and separation rules

- Preserve the exact source-native typed resource, scope, action, outcome, occurrence-time and correlation values; do not fill missing parent scope IDs or infer a complete organizational hierarchy from one opaque key.
- Preserve worker ID, role ID, principal ID and employee ID as distinct identity types. D05's current FND-061 decision accepts policy-bound worker branches only under its stated conditions; role-only actor attribution remains UNKNOWN / NOT_PROVABLE.
- Keep execution outcome separate from append acknowledgement. A ToolBroker outcome such as `started`, `completed` or `outcome_unknown` does not establish Foundation `COMMITTED`, `REJECTED` or `UNKNOWN`.
- Keep source event identity, logical invocation identity, attempt identity, task/resource identity and correlation identity distinct.
- Do not include raw `reason` or its digest in witness envelopes, fingerprints, manifests, cursors, receipts, recovery records or cross-source proofs by default. The exact immutable fingerprint preimage remains a D05/D04/D02 and Architecture/Security dependency; this decision does not resolve it.

## 5. Conditions before implementation

1. D02 must decide the stable event identity lifecycle, immutable equality, typed append acknowledgement, exact-event read-back and transaction ownership. PR #1250 is a D02 decision-request draft and is not itself acceptance.
2. D02 must prove whether `idempotency_key`, `payload_digest` and `attempt_id` each provide a distinct necessary reconciliation link; remove any redundant copy.
3. D02/D05/Architecture-Security must bind the actor kind, effect class, exact task/tool/scope and source transition without inferring identity from string shape.
4. D02 must define the exact opaque-scope resolution and source/stream boundary. No synthetic historical ancestry or cross-company permission is implied.
5. D04/D05/Legal-Governance must separately resolve classification, named record ownership/stewardship, retention, legal hold, deletion, historical-read and export policy. Those lifecycle matters are not approved here and may include Owner-reserved decisions.
6. D01 must define UNKNOWN, quarantine, incident ownership, escalation and same-identity resolution; a local append exception is not proof that an incident was durably recorded.
7. Architecture/Security must review the concrete source-specific contract and common-mode/failure-domain assumptions. AD-040 remains a separate independent assurance gate.

## 6. Evidence required before this disposition can be called implemented

The later D02 implementation proposal must test at least:

- Task ID appears once as typed resource identity and is not duplicated in `reason`.
- Only approved, necessary, source-derived references are retained; optional values are absent rather than empty.
- Maximum accepted UTF-8 byte length, one byte over, malformed encoding, control characters, empty/whitespace values and aggregate overflow are rejected without truncation.
- Digest syntax and canonicalization version are validated against the exact producer contract.
- Raw payload, secret, credential, provider response, exception, stack trace and approval-evidence sentinels never appear in the record.
- Role-only and policy-bound actor branches preserve the D05 distinction.
- Exact scope, actor, action, resource, outcome, timestamp and correlation are not silently rewritten.
- Same event ID with changed immutable source content is not accepted as an exact match, including while the `reason` fingerprint preimage remains unresolved.

## 7. Non-authorization and status

This decision does not approve a Foundation schema/API, typed metadata extension, reason encoding, final numeric limits, event-ID algorithm, fingerprint preimage, append receipt, source topology, database/provider, witness mapping, historical-read/export permission, sensitivity tier, retention/legal hold/deletion rule, credentials/key custody, runtime integration, deployment or production activation.

It does not close FND-061, D02, D05 actor binding, Architecture/Security blockers, GAP-06/GAP-07, AD-040 or W1/#521. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2.

**Disposition:** ACCEPT-WITH-CONDITIONS for the EC-08 `tia.tool.invoke` records/provenance minimization objective only.
