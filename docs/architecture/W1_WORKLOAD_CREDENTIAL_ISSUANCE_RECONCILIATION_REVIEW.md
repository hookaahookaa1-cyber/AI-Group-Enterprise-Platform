# W1 1C — Workload Credential Issuance Reconciliation Review

**Status:** Assistant first-pass source review; proposal for architecture/security review only.  
**Scope:** Existing Cloud Run bootstrap-to-internal-workload credential exchange and its unknown-outcome behavior.  
**Decision boundary:** No runtime API, cryptographic profile, issuer, database, KMS/HSM, hosting provider, or production activation is selected or authorized by this note.

## 1. Reviewed sources

- `docs/architecture/PRODUCTION_WORKLOAD_CREDENTIAL_ISSUER_VERIFIER_CONTRACT.md`
- `src/group_foundation/cloud_run_workload_identity.py`
- `src/group_foundation/trusted_identity.py`
- `tests/test_cloud_run_workload_identity.py`

This is a bounded source review, not an independent security assessment or complete repository certification.

## 2. Contract-to-code findings

### 2.1 Stable issuance correlation is required by the contract but absent from the port

The production contract §6 states that an issuance timeout is an unknown outcome and requires a stable request/idempotency correlation strategy plus safe reconciliation where supported.

The current `InternalWorkloadCredentialIssuer.issue(...)` protocol accepts only issuer, subject, audience, and lifetime. It has no stable request identifier, claims fingerprint, status lookup, or reconciliation operation.

### 2.2 Bootstrap replay is consumed before the issuer is called

`CloudRunWorkloadCredentialExchange.exchange(...)` verifies the bootstrap token, consumes its credential ID through the replay store, resolves the active registration, and only then calls `issuer.issue(...)`.

If the issuer commits issuance but the response is lost, the caller sees an exception/timeout. A retry with the same bootstrap token is rejected by replay protection before reaching the issuer. A new bootstrap token may represent a different exchange attempt and must not silently be treated as the same issuance request.

### 2.3 Current tests do not establish unknown-outcome reconciliation

The focused tests cover successful issuance, bootstrap replay rejection, inactive/unknown registration, lifetime bounds, and SQLite registration behavior. They do not simulate:
- issuer commits issuance and then loses the response;
- timeout before issuance is committed;
- reconciliation by stable request identity;
- retry with exact same claims versus changed claims;
- concurrent requests using the same idempotency identity;
- process restart between issuer commit and caller acknowledgement.

### 2.4 Audit records are currently coarse for reconciliation

The exchange records `issued` after the issuer returns and records a generic denial reason on exceptions. There is no explicit durable issuance-intent or unknown-outcome state represented by this interface. The audit sink contract itself accepts outcome, internal subject, and reason code only.

## 3. Risk statement

The current exchange cannot safely distinguish “not issued” from “issued but acknowledgement lost” at its public boundary. Blind retry can either be blocked by consumed bootstrap replay or, if replay policy is weakened without a durable idempotency design, risk issuing a second credential. This is a contract/code gap, not evidence that a production issuer is currently deployed.

## 4. Provider-neutral design questions for review

Before any runtime change, Architecture and Security should decide:

1. **Request identity:** What stable, non-secret exchange request ID identifies one intended issuance? How is it bound to the verified bootstrap issuer/subject, registered internal subject, audience, lifetime, and credential profile?
2. **Exact-request binding:** What canonical claims fingerprint is persisted so the same request ID with altered claims is rejected?
3. **Durable state machine:** Which states are required (for example, prepared, issuing, issued, denied, outcome-unknown, reconciled), and which transitions are atomic and auditable?
4. **Issuer idempotency:** Can the selected issuer guarantee one logical issuance for a request ID? Can it safely return/recover the same result without creating a second credential?
5. **Bearer recovery:** If issuance succeeded but the response was lost, can the same credential be safely re-delivered, or must the design revoke/expire it and require a separately authorized new exchange? Do not persist raw bearer tokens merely to simplify retries.
6. **Replay interaction:** How does bootstrap-token one-time consumption relate to durable exchange intent so a retry can reconcile an existing request without accepting a replay as a new request?
7. **Atomicity boundary:** Which records share a transactional store, and how are unknown outcomes handled across independent issuer, replay, audit, and registration stores?
8. **Retention and privacy:** What minimal request metadata, fingerprints, and status evidence are retained, for how long, and with what access controls?
9. **Operational controls:** Which alerts, operator actions, and Owner approvals apply to stuck or irreconcilable issuance requests?

## 5. Candidate conformance scenarios

After semantics are approved, a provider-neutral conformance suite should include:
- issuer commits then drops response; reconciliation returns the original logical issuance without minting another;
- issuer fails before commit; retry/reconciliation has a deterministic safe result;
- same request ID and same claims is idempotent;
- same request ID with changed subject, audience, lifetime, or profile is rejected;
- concurrent same-ID requests produce one logical issuance;
- process restart at each state transition preserves recoverability;
- replayed bootstrap token cannot create a second issuance but may only enter a narrowly defined reconciliation path for the exact pre-existing request;
- issuer, replay store, audit sink, or state store outage fails closed;
- no raw bearer credential or private key material appears in logs or durable audit metadata.

These are proposed test scenarios, not existing test results.

## 6. Recommended sequencing

1. Obtain Architecture and Security review of request identity, issuer idempotency, state machine, bearer recovery, and replay interaction.
2. Decide whether the existing issuer port can be extended or whether a separate exchange coordinator/reconciliation port is required.
3. Define a provider-neutral contract and state-transition table before implementation.
4. Implement deterministic fake-based conformance tests only after contract approval.
5. Select and assess production issuer, durable state/replay stores, key custody, monitoring, and operational ownership through the existing Owner-governed gates.

## 7. Explicit non-decisions

This review does not authorize a production issuer, signer/verifier, algorithm, key store, database (including Supabase), new runtime API, production workload credential issuance, or paid service. SQLite and in-memory components remain reference/test mechanisms unless separately accepted. W1 Phase 6 and issue #521 remain open.
