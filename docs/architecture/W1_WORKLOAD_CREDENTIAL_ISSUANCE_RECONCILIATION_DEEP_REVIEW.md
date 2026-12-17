# W1 Workload Credential Issuance Reconciliation — Deep Review

**Status:** Engineering review note; proposed state model, not an approved runtime contract  
**Date:** 2026-12-03  
**Related:** Issue #521; Issue #455; PR #752 (first-pass review); refreshed in PR #796; `docs/architecture/PRODUCTION_WORKLOAD_CREDENTIAL_ISSUER_VERIFIER_CONTRACT.md`  
**Reviewed source:** `src/group_foundation/cloud_run_workload_identity.py`, `src/group_foundation/trusted_identity.py`, `tests/test_cloud_run_workload_identity.py`, `tests/test_cloud_run_workload_credential_contract.py`, `tests/test_workload_credential_key_lifecycle_contract.py`, and `docs/architecture/PRODUCTION_WORKLOAD_CREDENTIAL_ISSUER_VERIFIER_CONTRACT.md`

## 1. Purpose and boundary

This note deepens the source-backed review recorded in PR #752. It describes the current failure window, the invariants a future design must preserve, and a candidate reconciliation state model for Architecture/Security review.

It does not approve a runtime API, idempotency-key format, token persistence strategy, cryptographic profile, database, KMS/HSM, provider, production deployment, or credential issuance. SQLite and fake adapters remain reference/test-only.

## 2. Current implementation sequence

The current `CloudRunWorkloadCredentialExchange.exchange()` performs these operations in order:

1. Verify the supplied Cloud Run bootstrap token.
2. Require a bootstrap credential ID.
3. Consume the bootstrap credential replay identifier.
4. Resolve the Owner-provisioned registration and verify that it is active and exactly matches the verified external issuer/subject and configured internal issuer.
5. Call `InternalWorkloadCredentialIssuer.issue(issuer, subject, audience, lifetime_seconds)`.
6. Record an `issued` audit event and return the bearer credential.

The current issuer Protocol accepts claims and lifetime only. It has no stable issuance request identity, exact-claims fingerprint, idempotency contract, status lookup, or reconciliation operation. The SQLite registration adapter stores identity bindings and active state; it is not an issuance ledger. The focused tests cover a successful exchange, bootstrap replay rejection, inactive/unknown registrations and lifetime bounds, but do not exercise ambiguous issuer outcomes.

## 3. Concrete unknown-outcome windows

### 3.1 Issuer committed, response lost

The issuer may persist or activate a credential and then time out, disconnect, or raise before the exchange receives the bearer value. The caller cannot distinguish “not issued” from “issued but response lost.”

A retry with the same bootstrap token is rejected because step 3 has already consumed its replay identifier. A retry with a fresh bootstrap token is a new bootstrap proof and, without a separate stable issuance-request identity, can create a second issuance for what the caller believes is the same operation.

Blind retry is therefore unsafe; treating every fresh bootstrap token as permission for a new issuance is also unsafe.

### 3.2 Issuer returned credential, audit append failed

The current code calls the issuer before recording the `issued` audit event. If that audit append fails, the exception path attempts to record a generic `denied` event and re-raises. The credential may already exist even though the caller receives an error and no successful exchange result.

This is another ambiguous outcome, not proof that issuance failed. The audit failure may also cause the denial-audit call to fail and obscure the original error. A future design must preserve the primary failure and expose a bounded, non-secret reconciliation signal.

### 3.3 Process interruption between external effects

A process can stop after bootstrap replay consumption, during issuer execution, after issuer commit, or after credential creation but before durable exchange completion. In-memory call state cannot resolve these cases after restart.

## 4. Required invariants for any future design

1. **Stable intent identity:** one logical issuance intent has a stable correlation identity across retries and process restarts. It is scoped to the verified bootstrap principal/registration and cannot be selected to impersonate another workload.
2. **Exact intent binding:** the identity is immutably bound to a canonical, versioned fingerprint of issuer, subject, audience, lifetime, credential profile and any other security-relevant claims. Reuse with different claims is rejected, not treated as an update.
3. **Issuer idempotency:** repeated submission of the same intent cannot create a second active credential. A different intent cannot alias the existing record.
4. **Reconciliation before re-execution:** an unknown outcome is queried/reconciled before another issuance attempt. “Not found” is not automatically proof of non-issuance unless the issuer contract defines a linearizable, authoritative status result and its consistency window.
5. **Bootstrap replay remains enforced:** reconciliation must not become a replay bypass. The design must distinguish re-presenting an already-consumed bootstrap proof for the exact same bound intent from replaying it to create a new intent. This requires an explicit trust/expiry/registration policy and security review.
6. **Bearer confidentiality:** bearer credentials, signatures and private key material never enter logs, audit payloads, issue comments or plaintext operational records. Any durable response-recovery design needs an explicitly reviewed confidentiality, access, expiry and deletion model.
7. **Current authorization wins:** before returning or re-delivering a credential, recheck registration status, credential status/revocation, audience and expiry. A prior successful issuance does not override later revocation.
8. **Audit truthfulness:** audit distinguishes request accepted, issuance confirmed, issuance unknown, issuance denied and reconciliation outcomes. It must not record `denied` as a substitute for an unknown external result.
9. **Failure preservation:** audit/cleanup errors must not silently replace the primary issuer or exchange failure. Secondary failures should be retained as bounded diagnostic metadata without secret payloads.
10. **No permission side effects:** issuance remains separate from Foundation permission grants and does not widen role, capability or Business scope.

## 5. Candidate state model for review

The following is a conceptual state model only; names and transitions require Architecture/Security approval.

| State | Meaning | Permitted next action |
|---|---|---|
| `REQUEST_RECORDED` | Stable intent and claims fingerprint durably recorded before issuer side effect | Submit exact intent |
| `ISSUING` | Issuer operation has been entered; outcome may become ambiguous | Await result or reconcile |
| `ISSUED` | Issuer confirms a credential bound to the exact intent | Deliver only under current authorization and secure response policy |
| `OUTCOME_UNKNOWN` | Timeout, connection loss, process interruption or post-issue audit failure prevents certainty | Reconcile; do not create a new intent or blindly issue |
| `FAILED_FINAL` | Issuer provides an authoritative terminal non-issuance result | New intent only under explicit policy |
| `REVOKED` / `EXPIRED` | Previously issued credential is no longer deliverable/valid | Deny; require fresh authorized issuance intent |

Required transition properties:

- The request record and exact fingerprint must be durable before the issuer side effect, or the issuer itself must provide an equivalent atomic idempotency boundary.
- Every transition must be compare-and-set or otherwise concurrency-safe for the same intent.
- A crash after issuer commit but before local `ISSUED` persistence must recover through issuer status/reconciliation.
- Reconciliation must be safe under concurrent callers and repeated restarts.
- A terminal `FAILED_FINAL` result must be based on an issuer guarantee, not a timeout, empty local cache, or eventually consistent “not found.”
- State retention and deletion must not erase the evidence needed to prevent duplicate issuance while an intent can still be replayed.

## 6. Decision questions before runtime changes

Architecture/Security must decide:

1. Who creates the stable intent ID: trusted exchange boundary, authenticated caller, or issuer? What prevents caller-selected collisions and cross-principal reuse?
2. What canonical encoding and versioned fingerprint format bind the exact claims? How are omitted/defaulted claims normalized?
3. Does the issuer offer idempotent create plus authoritative status lookup? What are its linearization and consistency guarantees?
4. What is the recovery response if issuance succeeded but the original bearer response was lost: encrypted short-lived response escrow, safe re-issuance of the same credential, or forced revocation and fresh issuance? Each option has different key custody and replay implications.
5. How does the bootstrap replay store cooperate with a previously consumed bootstrap proof for an already-recorded intent without permitting a second intent?
6. What happens if registration is deactivated, the internal principal is revoked, the credential expires, or the signing key is emergency-revoked between issuance and response recovery?
7. Which store owns the issuance ledger and how is its transaction boundary related to replay consumption, issuer side effects and audit/outbox append? If these are separate stores, what explicit saga/reconciliation protocol applies?
8. Which audit event is authoritative for an issuance whose signer succeeded but whose audit sink was unavailable?
9. What are the bounded retention, privacy, access-control, deletion and incident procedures for intent metadata and any encrypted bearer recovery material?

No answer should be inferred from the current SQLite reference adapter or the issuer Protocol.

## 7. Minimum future conformance scenarios

Before production use, add deterministic tests for:

- Same intent submitted concurrently: exactly one credential issuance.
- Same intent retried after a confirmed result: no second issuance; exact same terminal status.
- Same intent ID with a different claims fingerprint: hard rejection and security audit.
- Issuer commits then drops the response: retry reconciles to the original issuance without duplicate creation.
- Issuer does not commit and returns an authoritative terminal failure: safe terminal failure and explicitly controlled new intent.
- Issuer status temporarily unavailable or eventually consistent: remain `OUTCOME_UNKNOWN`; no blind retry.
- Process crash after bootstrap replay consumption but before issuer entry.
- Process crash after issuer commit but before local state/audit completion.
- Audit append failure after issuer success: preserve unknown/confirmed issuer outcome and reconcile without mislabeling it as denied.
- Registration deactivation, principal/session revocation, key revocation and expiry before response recovery: deny delivery.
- Concurrent reconciliation and restart: one consistent state, no duplicate issuance.
- Bearer redaction across application logs, audit events, exceptions, task records and operational diagnostics.
- Exact principal/audience/lifetime/profile binding and no permission-grant side effect.

All fake issuer and in-memory/SQLite scenarios must be labelled reference conformance, not proof of production signer, distributed idempotency, durable replay, key custody or availability.

## 8. Current conclusion

The current code has a demonstrable ambiguity window because bootstrap replay consumption precedes an issuer Protocol that has no idempotency or reconciliation surface, and the successful issuance audit occurs after the issuer side effect. Existing tests do not cover these outcomes.

The correct next step is Architecture/Security review of the stable-intent, issuer-idempotency, bearer-recovery and replay-interaction decisions. Do not change the runtime API or implement a persistence/crypto strategy until those decisions are approved. W1/#521 and Phase 6 remain open; no production identity provider, database, KMS/HSM or production activation is selected.


## 9. Current-main source revalidation — 2026-12-03

Re-read the above source and focused tests against the current-main snapshot used for the refreshed review. The material contract gap remains:

- `InternalWorkloadCredentialIssuer.issue(...)` still accepts only issuer, subject, audience and lifetime. It exposes no stable issuance request ID, canonical claims fingerprint, idempotency guarantee, status query or reconciliation method.
- `CloudRunWorkloadCredentialExchange.exchange(...)` still consumes the bootstrap credential replay identifier before registration lookup and issuer invocation. `SQLiteWorkloadCredentialReplayStore.consume(...)` commits that replay marker in its own adapter-owned transaction; it is not atomically linked to an issuance intent or the issuer side effect.
- `SQLiteCloudRunWorkloadRegistrationStore` stores Owner-provisioned identity bindings and active state only. It is not an issuance ledger and cannot answer whether an issuer committed a credential whose response was lost.
- `WorkloadExchangeAuditSink.record(...)` accepts only outcome, internal subject and reason code; it does not carry a stable request identity, claims fingerprint, issuer receipt or reconciliation status.
- The broad exception boundary encloses both `issuer.issue(...)` and the subsequent `audit.record(outcome="issued", ...)`. If issuance succeeds but the `issued` audit append fails, the exception handler attempts to append a generic `denied` event. That can misstate a possibly issued credential as denied; failure of the denial append can also obscure the primary audit/issuer error. This is an unknown outcome, not proof of non-issuance.
- Current focused tests cover successful exchange, replay rejection, wrong audience, inactive/unknown registration, lifetime bounds, registration persistence/uniqueness/validation, and key rotation/revocation/claim checks. They do not cover issuer commit with lost response, post-issue audit failure, stable-intent idempotency, same-ID concurrency, restart reconciliation, authoritative issuer status, or secure bearer recovery.
- `PRODUCTION_WORKLOAD_CREDENTIAL_ISSUER_VERIFIER_CONTRACT.md` §6 already requires fail-closed unknown-outcome handling and stable idempotency/reconciliation; §§7–8 distinguish fake conformance from production acceptance. The current implementation and tests do not yet satisfy that evidence bar.

**Disposition:** the deep review preserves the first-pass findings from PR #752 and adds the concrete post-issue audit-misclassification window plus a candidate state model. That model is conceptual only. Do not add a parallel contract, issuance table, coordinator API, token escrow, idempotency-key format, cryptographic profile, signer, database, KMS/HSM or provider until Architecture/Security review the existing governing contract and approve the semantics. No runtime or production change is made by this review.


## 10. Bounded reference fix — do not emit false denial after issuer entry (17 December 2026)

The Cloud Run exchange now separates pre-issuance bootstrap/registration validation from the issuer side effect. It records a `denied` event only for failures before invoking the issuer. Once `InternalWorkloadCredentialIssuer.issue(...)` is entered, issuer exceptions, malformed returned credentials, and post-issuance `issued` audit failures propagate without appending a contradictory `denied` event. Focused tests cover an issuer timeout and a post-issue audit-sink failure.

This is a narrow correction to the reference boundary's audit classification; it does **not** solve unknown issuance. The current Protocol still has no stable request/idempotency correlation, status lookup, reconciliation or safe bearer recovery. The caller may still not know whether a credential was committed. No new state store, API, issuer behavior, token escrow, cryptographic profile, production adapter or retry is introduced. The existing production contract's UNKNOWN/reconciliation requirement remains unsatisfied; W1/#521 remains OPEN.


## 11. Internal Architecture/Security decision-surrogate review — 17 December 2026

**Authority:** DEC-AUTH-001..004 interim decision-surrogate delegation across D01–D09.  
**Disposition:** **REVIEWED-WITH-CONDITIONS — logical contract direction and test-only conformance planning; production runtime NOT AUTHORIZED.**  
**Review character:** internal Architecture/Security decision-surrogate review, not independent assurance, a separate human approval, or Owner acceptance.

### 11.1 Accepted logical requirements

The existing production contract and Sections 3–7 above support the following bounded direction for a future provider-neutral issuance interface:

1. **Stable request identity:** the trusted runtime caller supplies one opaque idempotency/request identifier before its first exchange attempt and preserves it across retries and process restarts. It is not a secret and grants no authority. The exchange binds it to the verified bootstrap issuer/subject, the exact active internal registration and the intended internal principal. Reuse by another principal/registration is a hard conflict.
2. **Immutable claims binding:** the trusted exchange computes a versioned canonical fingerprint over every security-relevant issuance input, including internal issuer, internal subject, exact audience, lifetime, credential profile/version and any allow-listed claims. The same request identifier with a different fingerprint is rejected; it is never interpreted as an update. The canonicalization and fingerprint version must be explicit and testable.
3. **Issuer idempotency:** the issuer must treat repeated submission of the same request identifier and fingerprint as one logical issuance. It must not create a second credential. The issuer is authoritative for whether its side effect committed.
4. **Authoritative status:** the issuer must expose a status query for the same request identifier and fingerprint. A terminal non-issuance result may be accepted only when the issuer defines an authoritative consistency/linearization guarantee. An eventually consistent or unavailable lookup remains UNKNOWN; an unqualified “not found” is not proof of non-issuance.
5. **No permission side effect:** the issuance request and result carry identity only. Foundation continues to resolve role, exact scope, permission grants and approvals independently at every protected operation.

These are logical contract requirements, not a selection of a concrete provider, persistence store, token format or cryptographic implementation.

### 11.2 Bootstrap replay interaction

- Every presented bootstrap proof remains subject to one-time replay consumption. Re-presenting the same consumed proof is rejected.
- A retry using a fresh, independently verified bootstrap proof for the same active registered workload may query/reconcile the already-bound request identifier and fingerprint. It may not create a second intent or broaden the claims.
- A request identifier cannot be reused across a different verified external subject, internal registration, internal principal or claims fingerprint.
- Reconciliation is not a replay bypass and does not convert a previous UNKNOWN result into FAILED_FINAL without an authoritative issuer result.

### 11.3 Bearer response recovery — preferred direction and hard condition

- **Preferred logical direction:** the issuer supports safe re-delivery of the exact same credential for the same immutable request identifier/fingerprint after current registration, credential, audience, expiry and key-status checks. Re-delivery must not create a second credential or extend its authority/lifetime.
- The application/Foundation layer must not introduce a local plaintext bearer store or a new application-side token escrow as a shortcut.
- If the issuer cannot safely re-deliver the same credential, a new issuance must remain blocked until the issuer can authoritatively confirm revocation/terminal non-delivery of the prior credential. Otherwise the outcome remains UNKNOWN and quarantined.
- The exact issuer-side recovery mechanism, storage, cryptographic key custody, access separation, retention and deletion behavior are not selected here. Those are implementation and Owner-reserved boundaries.

### 11.4 Truthful outcome and audit semantics

The logical issuance lifecycle must distinguish:
- pre-issuer validation denial;
- issuer-confirmed issuance;
- authoritative final non-issuance;
- outcome unknown / reconciliation pending;
- subsequent revocation or expiry.

Once the issuer side effect may have started, the system must not record a generic denial as a substitute for UNKNOWN. These are logical states only: no new Foundation audit action string, producer classification, D05 eligibility or retention policy is approved by this review.

### 11.5 Test-only conformance direction

A deterministic fake issuer may be used to design and test the logical contract before any production signer is selected. Minimum cases:

- same request identifier/fingerprint submitted concurrently produces one issuance;
- same request identifier/fingerprint repeated after success returns the same issuance result without a second credential;
- same request identifier with a different fingerprint is rejected;
- issuer commit followed by lost response is reconciled to the same issuance;
- authoritative terminal non-issuance is distinguished from unavailable/eventually consistent status;
- fresh bootstrap proof reconciles the same request while reuse of the consumed proof is denied;
- process restart, concurrent reconciliation, registration/key revocation and expiry are fail-closed;
- post-issuer audit failure remains UNKNOWN/confirmed according to authoritative issuer state, never false denial;
- bearer values and key material are absent from logs, audit, task records and diagnostic payloads.

Fake tests prove protocol behavior only. They do not establish production signing, distributed idempotency, durable storage, KMS/HSM custody, deployment composition or availability.

### 11.6 Explicit limits and next action

This review approves the **logical requirements for a test-only, provider-neutral interface and deterministic fake-conformance design**. It does not approve production runtime changes or resolve the implementation-specific response-recovery mechanism.

The next safe engineering increment may define the test-only interface/fake against these semantics, without a production caller, database schema, token persistence, provider SDK, signer/verifier, credential, permission, secret or deployment. Before any production implementation, the selected issuer must demonstrate idempotent creation, authoritative status and safe same-credential re-delivery or authoritative revocation.

Owner-reserved matters remain unchanged: external provider selection/activation, production signer and key custody/KMS/HSM, live credentials/secrets, issuer/storage topology where it creates an external commitment, bearer retention/deletion policy, Cloud Run IAM/resources, production deployment/cutover and formal W1/Phase 6 acceptance.


### 11.7 Test-only fake conformance completed — PR #1662 (17 December 2026)

PR #1662 merged as `29611dcbef7df3b97595a25f56882e507fc09224`.

- Added a test-only `TestOnlyIdempotentIssuer` Protocol, immutable test request/fingerprint types, status model and in-memory `FakeIdempotentWorkloadIssuer` in `tests/test_cloud_run_workload_identity.py`.
- Extended `.github/workflows/workload-identity-contract-tests.yml` to run both `tests.test_cloud_run_workload_credential_contract` and `tests.test_cloud_run_workload_identity`, and to trigger on changes to the latter.
- Eight new cases prove fake behavior for same-intent idempotency, immutable fingerprint conflict, concurrent duplicate suppression, commit-then-lost-response re-delivery, unavailable status as UNKNOWN, authoritative not-found, status fingerprint mismatch and terminal revocation/expiry/final-failure.
- Exact-head Workload Identity Contract Tests `49974465160` passed: 24 tests total, including all eight new cases. TIA DB2-L AST Census `49974465182`, Final Enterprise Batch `49974465278`, Project Activity Ledger `49974465132`, `49974475290`, `49974542885` and push ledger `49974459049` passed.
- The post-merge push lookup returned no workflow runs for `29611dcbef7df3b97595a25f56882e507fc09224`; no post-merge CI pass is claimed.

The fake is test-only, in-memory and not imported by `src/`. It is not wired into `CloudRunWorkloadCredentialExchange`; the existing production-facing `InternalWorkloadCredentialIssuer.issue(...)` Protocol remains unchanged. The `test-v1:sha256` fingerprint is a test profile, not the production credential profile or signing algorithm. This proves no production issuer, durable/distributed idempotency, authoritative deployed status, bearer recovery, key custody, production runtime composition or W1 acceptance.

**Next:** continue the bounded W1 mapping of the actual API/worker composition boundary and Foundation identity/permission/grant bindings. Keep the production exchange/issuer integration blocked until the actual issuer and its safe recovery capability are selected and the Owner-reserved provider/key-custody/retention decisions are resolved.


### 11.8 Test-only caller reconciliation choreography — 17 December 2026

A follow-up test-only increment adds `TestOnlyIssuanceCoordinator` beside the in-memory fake in `tests/test_cloud_run_workload_identity.py`. It is not imported by `src/` and is not wired into `CloudRunWorkloadCredentialExchange`.

The deterministic choreography now exercises the reviewed caller behavior:

- Query authoritative status using the same stable request ID and immutable claims fingerprint before deciding whether to create or reconcile.
- Permit first issuance only after `NOT_FOUND_AUTHORITATIVE`.
- Permit issuer-native re-delivery only for the same immutable intent when status is `ISSUED`.
- Stop without another issue call for `PENDING`, `OUTCOME_UNKNOWN`, `FAILED_FINAL`, `REVOKED` or `EXPIRED`.
- Treat mismatched status identity/fingerprint or unsupported state as a hard conflict.

Five additional tests cover authoritative first issuance, commit-then-lost-response reconciliation to the same fake credential, UNKNOWN fail-closed behavior, PENDING fail-closed behavior and terminal-state non-redelivery.

This closes a test-design gap in the caller choreography only. It does not integrate the current Cloud Run exchange, provide a fresh-bootstrap-proof flow, change the production issuer Protocol, or authorize a production API/state store/retry/credential/secret/provider/deployment. W1/#521 remains OPEN; production issuance remains NOT IMPLEMENTED / NOT ACCEPTED.
