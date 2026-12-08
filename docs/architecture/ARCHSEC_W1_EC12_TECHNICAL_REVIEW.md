# Architecture & Security Review — EC-12 Secret Access Audit

**Review ID:** ARCHSEC-W1-EC12-001  
**Date:** 2026-12-04  
**Status:** REVIEWED-WITH-BLOCKERS — technical design only; not cross-department contract acceptance or independent assurance  
**Reviewed contract:** D02-W1-EC12-001  
**Policy authority:** D05-W1-EC12-001  
**Related bounded reviews:** D01-W1-EC12-001; D04-W1-EC12-001  
**Scope:** Source boundaries, authorization, identity, metadata minimization, append/failure semantics, read/enumeration integrity and trust-boundary dependencies for EC-12.

## 1. Review authority and independence

This is a bounded project Architecture/Security technical review under DEC-AUTH-001, based on the current source and contracts inspected below. It is not a formal independent security certification, external penetration test, AD-040 assurance opinion, production risk acceptance or Owner approval.

The review author is also participating in the D02 contract preparation. Accordingly, this record does not satisfy the independent assurance requirement. AD-040 must independently challenge the design and evidence after D02, D01, D04 and Architecture/Security findings are reconciled.

## 2. Evidence inspected

- `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md` §§1–9.
- `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_ASSESSMENT.md` §§1–4.
- `docs/implementation/SECRET_ACCESS_AUDIT_IDENTITY_AND_ENUMERATION_CONTRACT_PROPOSAL.md` §§1–8.
- `docs/implementation/W1_D05_EC12_SECRET_AUDIT_DECISION.md`.
- `docs/implementation/D01_W1_EC12_OPERATIONAL_REVIEW.md`.
- `docs/implementation/D04_W1_EC12_RECORDS_REVIEW.md`.
- `src/group_foundation/secrets.py`, including `SecretAccessAuditEvent`, `SecretAuditPort`, `SecretAccessService`, and the in-memory reference adapters.
- `src/tia/agents/secret_gateway.py`, including task capability, role capability, exact Business alias mapping, Foundation authorization and second SecretAccessService policy gate.
- `docs/implementation/FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md` §§1–3, 6–9.
- `docs/architecture/AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` and `docs/implementation/W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md` for the limits of existing witness/history/recovery reference capabilities.
- Organizational & Leadership Manual §15 and D02 Technology & AI Systems DOS; Architecture Master Register AD-003, AD-005, AD-033, AD-034, AD-035, AD-036 and AD-038 as applicable.

## 3. Overall disposition

The D02 contract is **directionally consistent with the source and approved D05 policy objectives**, subject to the blockers and conditions below. Its separation of Foundation, TIA gateway and SecretAccessService evidence; metadata-only records; stable operation/event identity; typed append acknowledgement; explicit UNKNOWN; separate read-only enumeration; and prohibition on blind retries are appropriate design requirements.

The current implementation does not satisfy those requirements. The contract correctly describes a future design boundary, but durable intent/terminal append, source audit coverage, identity binding, provider idempotency/status, historical-read authorization and independent trust/durability remain unresolved.

**Disposition:** REVIEWED-WITH-BLOCKERS. Do not authorize runtime schema/API/provider implementation from this review. First resolve the conditions in §8 and reconcile the contract.

## 4. Source-boundary and authorization findings

### 4.1 Separate authoritative sources — aligned, but coverage is not yet proved

The inspected TIA gateway performs local task/capability/role-capability/exact-Business/alias checks, then calls the Foundation `ToolCapabilityAuthorizer`, then invokes `SecretAccessService`, which applies a second explicit SecretAccessPolicy gate.

The D05/D02 source-boundary rule is correct:
- TIA-local pre-service denials belong to TIA gateway/application audit.
- Foundation authorization denials belong to Foundation authorization/audit.
- Requests reaching SecretAccessService belong to SecretAccessAuditEvent.
- A pre-service denial must not be fabricated as a SecretAccessAuditEvent.

**Blocker A1 — TIA-local denial evidence:** the inspected `secret_gateway.py` rejection branches raise `TIASecretAccessDenied` but do not themselves append a TIA application-audit event. The current assessment proves that pre-service rejections do not create Secret events; it does not prove that every local rejection is durably recorded by an authoritative TIA audit source. D02 must map each local rejection to an existing source and provide exact source/test evidence. Until then, local-denial coverage is UNKNOWN / NOT_PROVABLE. Do not add a duplicate or fabricated Secret event to close this gap.

**Additional Foundation denial finding:** `ScopedAccessControl._audit_scope_denial` appends the denial event before `require_scope` raises. If that append itself fails, the append exception can replace the intended authorization denial, the same failure pattern identified in SecretAccessService F-02. The policy must preserve the deny result independently of audit availability and use the governed exception channel; this needs a Foundation-specific fault test and should be reconciled with D01/D02 rather than assumed fixed by the Secret service change.

### 4.2 Trusted actor and scope binding

The gateway derives the SecretAccessContext principal from `context.role.role_id` after Foundation authorization and uses the exact Business-derived scope key. This is preferable to accepting actor/scope from a task payload, but the future event contract must explicitly bind the actor to the validated workload/assignment context and document which trusted identity is authoritative.

**Condition A2:** D02 and Architecture/Security must specify the trusted actor reference, role/assignment linkage, exact Business/resource scope and correlation source. Untrusted task fields must never override them. Fresh authorization must be required at every protected access; this review grants no permission or role.

### 4.3 Fail-closed dual authorization

The two gates must remain conjunctive: a Foundation denial cannot be overridden by a Secret policy allow; a Secret policy denial cannot be overridden by Foundation authorization. Unknown authorization, missing scope, unavailable policy or untrusted identity must not become allow. Preserve separate source records and avoid double-counting one logical attempt.

## 5. Operation and audit failure semantics

### 5.1 F-01 — mutation may succeed before audit append

Current `put_version`, `activate_version` and `retire_version` call the provider mutation and only then call `_record`. `SecretAuditPort.record` returns no typed acknowledgement and the included store is in-memory. The current code therefore does not prove durable intent-before-effect, terminal audit commitment, stable event identity or provider idempotency.

The D02 future contract correctly requires durable intent before mutation and explicit UNKNOWN after an ambiguous post-mutation terminal append. However, it must not claim that an interface-level intent solves the crash window without a concrete durability/atomicity model.

**Condition A3:** specify the intent write/ack boundary, provider idempotency/status contract, terminal append semantics, stable event/operation identity, same-identity status resolution and exact proof required to resolve UNKNOWN. Add fault tests for each mutation. Until the provider guarantees and tests exist, quarantine/hold and no blind retry remain mandatory under D01.

### 5.2 F-02 — denial must survive denial-evidence failure

Current `_authorize` calls `audit.record(denied)` before raising `AccessDeniedError`. If the sink raises, the sink exception can replace the denial. This conflicts with the approved D05 rule that denial remains denial even when denial-evidence append fails.

**Condition A4:** future behavior must preserve the denial result independently from the audit append result and surface append failure through the separately governed D01 operational exception path. The exception path must not share an unexamined common failure domain with the failed Secret audit sink. No fail-open behavior is permitted. Test denial-sink failure and exception-channel failure separately.

### 5.3 F-03 — provider failure representation

The current service records a known not-found read but does not uniformly record provider failures for read/write/activate/list/retire. D02's normalized `provider_failure` outcome is appropriate only where the service was reached and the operation result can be represented without claiming that a possibly effective operation had no effect.

**Condition A5:** define per-operation provider failure/unknown semantics, normalize error categories, preserve operation identity and never persist raw exception strings, provider response bodies or secret-bearing data. Test each operation class.

### 5.4 Read operations and wrapper behavior

For `retrieve_jit`, the provider read occurs before the success audit append. The gateway wraps any SecretAccessService exception as a generic `TIASecretAccessDenied`. This avoids exposing provider/policy details to the agent, but it also means the caller-facing error is not itself a typed audit/operation outcome. A read may have reached the provider while its audit append failed.

**Condition A6:** separate safe caller-facing error minimization from internal typed operation/audit state. Preserve UNKNOWN and stable identity internally; do not mislabel an audit append failure as proof of authorization denial or provider failure. Confirm whether secret material is ever returned to the trusted adapter when required audit evidence is unavailable, consistent with D05 fail-closed policy.

## 6. Identity, enumeration, history and trust boundaries

1. The current event has no event ID, stream ID, sequence, schema version, correlation or causation ID. The port has no read/snapshot/page/terminal-completeness operation. The in-memory list is not durable history.
2. D02's pinned snapshot, bounded pages, bound cursors, strict ordering, duplicate/gap detection, high-water/count and terminal-proof requirements are appropriate operational completeness controls.
3. A count/high-water value from the same provider is not cryptographic proof against malicious provider omission or rollback. Authenticated manifests, independent checkpoint custody and anti-rollback trust must remain separate from the Secret event store.
4. Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent, SecretAccessAuditEvent, TIA application audit and the D01 operational incident/exception record remain separate evidence systems. The cross-store register explicitly states that Foundation audit is not hash-chained by Group Tool's witness chain and that SQLite is reference/development persistence.
5. Existing Group Tool witness/history/recovery reference implementations do not automatically cover SecretAccessAuditEvent. No automatic bridge, completeness claim, or shared trust anchor is established.

**Condition A7:** keep write and historical-read interfaces separate. Define exact-scope historical-read authorization, actor/purpose attribution, audit-history access evidence, snapshot and cursor binding, independent verification inputs and UNKNOWN behavior. No historical-read permission, provider or trust root is approved here.

**Condition A8:** document a threat/failure-domain model covering the Secret audit store, D01 exception channel, Foundation audit, witness/recovery/checkpoint authorities, identity plane, backup plane and privileged administrators. A separate table/service alone is not proof of independence.

## 7. Security and data-minimization findings

- `SecretMaterial.__repr__` and `__str__` redact the secret value; this is a useful local safeguard, not a complete leak-prevention guarantee.
- The audit event is currently metadata-only. The future field allowlist must remain minimized: trusted actor reference, minimized secret alias/reference, exact scope, action, normalized outcome, timestamp, stable identities/sequence, trusted correlation and necessary version reference only.
- Never log secret bytes, plaintext credentials, tokens, private keys, retrieved material, secret-bearing request bodies, provider response bodies or raw exception text.
- Principal and Business references can themselves be sensitive metadata; constrain access and avoid unnecessary export.
- The in-memory SecretStore, policy and audit adapters are test/development references only. They do not establish production secret management, durable audit, encryption, key custody, retention or independent custody.
- Any schema migration must preserve existing `outcome` values and provenance; no silent reinterpretation or destructive rewrite.

**Condition A9:** D02 supplies field-level redaction tests for all success, denial, provider-failure and UNKNOWN paths, including errors and adapter boundaries. AD-040 must independently challenge the test coverage and evidence integrity.

**A9 source reconciliation (2026-12-08):** `W1_A9_METADATA_MINIMIZATION_AND_REDACTION_RECONCILIATION_2026-12-08.md` confirms only local protections: `SecretMaterial` repr/str redaction, a metadata-only SecretAccessAuditEvent shape, and a TIA integration sentinel assertion over TIA/Secret in-memory event reprs on selected success/adapter-failure paths. These do not cover exception chains, logs/traces/metrics, provider payloads/responses, D01 incident metadata, witness/recovery/exports or test/CI output. No tests were run in this increment. A9 remains OPEN; end-to-end redaction is NOT PROVEN.

## 8. Required closure conditions

| ID | Required closure evidence | Owner/reviewer |
|---|---|---|
| A1 | Complete mapping of TIA-local pre-service denials to the authoritative TIA audit source; distinguish generic invocation `started`/`outcome_unknown` from a source-classified denial; provide source/test evidence; otherwise explicit UNKNOWN | D02; TIA application owner |
| A10 | Foundation scope-authorization denial remains a denial when `_audit_scope_denial` append fails; separate operational exception evidence and fault test | Foundation/D02; D01; Architecture/Security; AD-040 |
| A2 | Trusted actor, role/assignment and exact-scope binding contract; no task-payload authority | D02; Architecture/Security |
| A3 | Durable intent, provider idempotency/status, terminal append and F-01 fault tests for each mutation | D02; provider-neutral architecture; AD-040 |
| A4 | Denial-preserving F-02 behavior and separate exception-channel failure tests | D02; D01; Architecture/Security; AD-040 |
| A5 | Per-operation provider-failure and ambiguity mapping with redaction tests | D02; AD-040 |
| A6 | Typed internal UNKNOWN state and safe caller-facing error mapping for read/audit failure | D02; Architecture/Security |
| A7 | Separate least-privilege historical-read contract, attributable access history and fail-closed snapshot/page completeness | D02; D05; D04; Architecture/Security |
| A8 | Bounded source-backed threat/failure-domain inventory completed in `docs/implementation/W1_A8_THREAT_MODEL_AND_FAILURE_DOMAIN_INDEPENDENCE_RECONCILIATION_2026-12-08.md`; logical component separation is documented, but production provider/region/account/process, privileged-admin, identity/key, backup/restore and monitoring independence remain NOT PROVEN; A8 stays OPEN pending actual topology/control-plane evidence | Architecture/Security; D01; AD-040 |
| A9 | Field-level minimization/redaction conformance evidence and source-provenance tests | D02; AD-040 |

## 9. Final review boundary

This review finds the D02 technical direction conditionally aligned with D05-W1-EC12-001 and the D01/D04 bounded reviews, but the conditions in §8 are material and remain open. It does not accept the full cross-department contract or authorize runtime implementation.

Before runtime work:
1. D02 must reconcile A1–A9 into a versioned contract and conformance matrix.
2. D01 must confirm its operational exception/UNKNOWN runbook conditions remain satisfied.
3. D04 must confirm the records lifecycle and historical-access questions remain explicit.
4. Architecture/Security must review the revised contract and evidence.
5. AD-040 must independently assure control objectives, testability, source completeness, minimization and trust/failure-domain assumptions.
6. Any reserved Owner decision remains reserved.

No schema/API/provider/topology, permission, credential/key custody, retention, legal hold/deletion, cross-source bridge, replay/restore, deployment, production alerting or launch is approved. W1/#521 and Phase 6 remain open.
