# Secret Access Audit — D02 Technical Assessment

**Status:** Source-grounded technical assessment for review; no implementation authorization  
**Baseline:** `377bd4f0249b080231343776c63c24b86c65cf19`  
**Related design:** `SECRET_ACCESS_AUDIT_IDENTITY_AND_ENUMERATION_CONTRACT_PROPOSAL.md`  
**Scope:** `src/group_foundation/secrets.py`, `src/tia/agents/secret_gateway.py`, and their focused tests.

## 1. Current verified behavior

### 1.1 Event and port

`SecretAccessAuditEvent` currently contains `actor_id`, `secret_id`, `scope_key`, `action`, `outcome`, optional `version_id`, and `occurred_at`. It has no event ID, stream ID, sequence, schema version, correlation ID, or causation ID.

`SecretAuditPort` defines only `record(event)`. `InMemorySecretAuditStore` appends to a public in-memory list. The module explicitly describes the included adapters as in-memory references for tests/development and not production secret management.

### 1.2 Secret service event points

- `_authorize` records a `denied` event when scope or secret policy authorization fails.
- `put_version` records `secret.write / staged` after the provider write returns.
- `activate_version` records `secret.activate / active` after activation returns.
- `retrieve_jit` records `secret.read / not_found` for `RecordNotFoundError`, or `secret.read / allowed` after a successful read.
- `list_versions` requires `secret.read` authorization but records the action as `secret.list_versions / allowed`.
- `retire_version` records `secret.retire / retired` after retirement returns.

The service does not currently record provider exceptions other than the explicit not-found read case. A policy denial is recorded before raising `AccessDeniedError`.

### 1.3 TIA Foundation gateway boundary

`TIAFoundationSecretGateway.retrieve_for_adapter` performs local task/capability/scope/alias checks, then calls the Foundation `ToolCapabilityAuthorizer`, then calls `SecretAccessService.retrieve_jit`.

The gateway catches and wraps Foundation authorization exceptions before the secret service is invoked. The focused test `test_foundation_denial_prevents_secret_store_read` asserts that this denial leaves the Secret audit event list empty. Unknown aliases, cross-business references, and missing task capability are also rejected before the secret service and do not create a SecretAccessAuditEvent in the focused tests.

Accordingly, the Secret stream is not a complete record of all attempts to retrieve a TIA secret. Foundation-side evidence may exist elsewhere, but no mapping/bridge is established by these modules.

## 2. Failure-boundary findings

### F-01 — Audit append failure after a successful secret mutation

For write, activation, and retirement, the provider mutation completes before `_record` invokes `audit.record`. If the audit sink raises, the caller sees an exception although the secret mutation may already have succeeded. The current interface does not represent this as a typed unknown outcome, and it does not provide an idempotency key or operation-status lookup to resolve it.

**Required future design/test:** Explicitly model the action-commit/audit-append boundary. Test provider success followed by audit append failure for each mutating operation. The chosen behavior must make the ambiguous result visible and resolvable without silently repeating a mutation or claiming rollback.

### F-02 — Denial evidence depends on audit sink availability

When authorization is denied, `_authorize` calls `audit.record` before raising `AccessDeniedError`. If recording fails, the audit exception may replace the intended denial exception. No explicit failure policy or typed combined result is defined.

**Required future design/test:** Specify whether denial is still returned, whether the operation is blocked pending durable denial evidence, and how both the authorization decision and evidence-write failure are surfaced. Preserve both facts; do not silently discard either.

### F-03 — Provider failures are not consistently represented

The current service records a read not-found result, but provider errors from read, write, activate, list, and retire are not uniformly converted into audit outcomes. The code does not establish whether every such failure is intentionally out of scope or an evidence gap.

**Required future design/test:** D05 must define in-scope outcomes; D02 then maps provider failure categories without recording secret material or untrusted exception text. Add focused tests only after the outcome taxonomy is disposed.

### F-04 — Pre-service TIA denials are outside the Secret event stream

Foundation authorization denial and local gateway rejections occur before `SecretAccessService`. Existing tests explicitly show Foundation denial results in an empty Secret audit stream.

**Required future design/test:** Decide the authoritative source for each denial class. Do not duplicate Foundation events into SecretAccessAuditEvent or claim one stream is complete without an approved cross-source identity/mapping and completeness contract.

### F-05 — Event identity and enumeration are absent

The event model has no stable event identity/sequence, and the port has no read/snapshot/page/completeness operations. The current in-memory list cannot establish durable history, snapshot isolation, or completeness.

**Required future design/test:** Implement only after D05 disposition of EC-12 and D02 acceptance of the contract. Test stable retry identity, atomic sequence assignment, snapshot pinning, cursor binding/non-advancement, ordering, duplicate detection, gaps, terminal proof and incomplete enumeration fail-closed behavior.

## 3. Existing protections evidenced by code/tests

- Secret values are held in `SecretMaterial` and its `repr`/string output redacts the value.
- Secret audit events contain metadata fields only; focused tests assert secret bytes are absent from event representation.
- The TIA gateway requires a registered alias and exact Business scope.
- TIA retrieval performs a fresh Foundation authorization check and then a second explicit deny-by-default SecretAccessPolicy check.
- Focused tests cover denial, JIT retrieval, version lifecycle, resource scope, redaction, and the two authorization gates.

These tests do not establish production durability, independent audit custody, complete attempt coverage, append atomicity, snapshot completeness, retention, restore, or production key/credential custody.

## 4. D02 proposed implementation sequence — gated

1. Wait for D05 disposition of EC-12 and the relevant outcome/source inclusion questions.
2. Agree with D05 on whether the Secret stream is standalone or nested under an access/security class, and on the source of record for pre-service denials.
3. Define typed append result/failure semantics and mutation idempotency/unknown-outcome resolution before changing service ordering.
4. Define stable event identity and stream/sequence semantics with concurrency and migration compatibility.
5. Define a separate read-only snapshot/page port and explicit completeness proof; keep it separate from the write port if privilege separation requires it.
6. Add provider contract tests and fault-injection tests for F-01 through F-05.
7. Only then consider a durable provider, independent trust anchors, recovery bridge, or deployment as separate governed decisions.

## 5. Explicit non-decisions

This assessment approves no EC-12 classification, event inclusion policy, outcome taxonomy, mandatory audit rule, fail-open/fail-closed policy, schema/API, durable adapter, provider, encryption/key custody, permission model, retention/legal hold, deletion, replay/restore, cross-source bridge, production deployment, or production readiness.
