# W1 D02 — Workload Authentication Cross-Department Decision Matrix

**Date:** 2026-12-19  
**Status:** WORKING DECISION MATRIX — SOURCE-GROUNDED; NOT A CONTRACT OR ACCEPTANCE  
**Baseline:** `main` at `4ff6037e098066cb88e7411752ecf507cbccf4a2`  
**Related:** W1/#521; DB2-L/#1358; production/#455; PR #1750; D01 acknowledgement/quarantine model; D04 cross-class records lifecycle reconciliation; D05 EC-01 decision; Architecture/Security D02 append/ack review; DEC-GROUP-003.

> This matrix organizes the exact decisions and evidence needed to progress the workload-authentication producer. It does not create policy, select an identity algorithm, approve data fields, alter departmental decisions, authorize source/schema/API changes or close W1.

## 1. Decision authority and precedence

1. **DEC-GROUP-003 is controlling for the private project's assurance model.** The Owner decided that internal development, technical acceptance and operational learning must not depend on an external company, third-party assessor, independent human reviewer or separate assurance agent. The assistant performs documented source review, adversarial analysis, test design/execution, integration checks and evidence preparation; the Owner retains final approval and reserved authority. External independent assessment is deferred until the Owner separately explores commercialization.
2. This supersedes any earlier statement that AD-040 appointment is an internal delivery prerequisite. AD-040 remains traceability material and may be pursued if the Owner later chooses; it is **not a blocker** to internal W1 progress. No independent assurance or certification claim may be made.
3. DEC-GROUP-003 does **not** waive D01/D02/D04/D05 responsibilities, Architecture/Security technical challenge, exact-scope authorization, failure-domain separation, fault testing, evidence, W0–W7 sequencing, Owner-reserved approvals or production gates.
4. DEC-W1-001 assigns D05 policy stewardship, D02 technical custody, D01 operational workflow ownership and D04 records-lifecycle consultation. DEC-AUTH-001 delegates routine internal departmental decision-surrogate authority to the assistant within the project mandate; it does not transfer Owner/CEO reserved authority or silently accept another department's open conditions.
5. The 9 December owner-led Architecture/Security review accepted five **generic D02 semantics with conditions**. It did not accept this workload-auth producer's attempt identity, event mapping, immutable field set, transaction composition, implementation or runtime use. A fresh source-specific Architecture/Security challenge remains necessary before implementation of those elements.

## 2. Workload-auth decision matrix

| ID | Decision required | Responsible function(s) | Current grounded disposition | Evidence required to close | Gate |
|---|---|---|---|---|---|
| WA-01 | Stable authentication-attempt identity available before replay side effects | D02; Architecture/Security challenge | OPEN. PR #1750 records four options (caller-held opaque ID, deterministic opaque credential identity, replay-store-persisted ID, existing worker attempt ID); none selected. | Threat/privacy analysis; uniqueness and retry/restart semantics; prove identity exists before replay commit and is caller/source recoverable; negative tests for cross-identity and cross-scope access. | D02 contract + Arch/Sec |
| WA-02 | Bind attempt to verified issuer/subject/credential identity without retaining bearer material | D02; D04; D05; Architecture/Security | OPEN. No digest, fingerprint, claims field or correlation handle is approved for persistence. | Field-by-field purpose/source/access/minimization rationale; secret-leak tests across DB, logs, traces, exceptions and metrics; prove binding cannot become a replay bypass. | D04/D05 + D02 |
| WA-03 | Distinct stable event identity for each semantic outcome | D02; D05 | OPEN. Existing producer still uses legacy append with fresh random per-call event IDs. | Exact mapping for credential/binding failure, principal denial, assignment denial and success; stable IDs before append; same-ID/same-content and same-ID/conflicting-content tests. | D02 contract |
| WA-04 | Exact actor, resource and scope provenance | D05; D02; Architecture/Security | EC-01 policy objective approved with conditions; source-specific mapping remains open. Source observations are not a final envelope contract. | Reconcile source call sites to D05 rows; preserve SYSTEM vs validated employee/principal; exact trusted scope resolution; stale assignment, wrong actor, wrong role and cross-scope negative tests. Never parse scope strings or infer employee-to-Business ancestry. | D05 conditions + D02 + Arch/Sec |
| WA-05 | Immutable event content and minimum witness metadata | D05; D04; D02 | OPEN for this producer. D05 WITNESS_REQUIRED eligibility does not approve every field or prove live witness coverage. Actor/resource IDs are not automatically witness metadata. | Exact per-action allowlist, source-native full event preservation, canonicalization/versioning, reason representation and minimization rationale; prove no raw credentials, claims, tokens or exception payloads. | D04/D05 + D02 |
| WA-06 | Replay consumption, session creation and audit append transaction ownership | D02; source owners; Architecture/Security | OPEN. Existing PostgreSQL tests establish separate failure boundaries, not a cross-store atomic protocol. | Transaction diagram and owner for every boundary; staged vs final receipt; COMMITTED/REJECTED/UNKNOWN semantics; outer rollback, commit-then-lost-ack and process-loss tests. Do not infer atomicity across stores. | D02 + Arch/Sec |
| WA-07 | Typed append receipt and exact same-identity read-back | D02; Architecture/Security | Generic semantics accepted with conditions; workload producer is not wired to typed append/read-back. | Exact event-ID lookup with authoritative consistency boundary; FOUND_MATCH/FOUND_CONFLICT/NOT_FOUND_COMPLETE/UNKNOWN; prove NOT_FOUND_COMPLETE separately from filtered history and GAP-07. | D02 + Arch/Sec |
| WA-08 | Caller-visible denial/error precedence when denial evidence append fails | D02; D01; Architecture/Security | OPEN. Current tests show persistence exceptions can surface; no approved safe domain-result contract. | Specify preserved denial classification and bounded diagnostic/incident reference for REJECTED/UNKNOWN; test that evidence failure never creates a session or converts denial into allow. | D01/D02 + Arch/Sec |
| WA-09 | Recover successful session after commit acknowledgement loss | D02; D01; Architecture/Security | OPEN. Current caller may not receive session_id; `resume_session(session_id)` is not attempt-based recovery. | Same-attempt authorized lookup of minimum committed session reference; recheck principal, external binding, current role/scope authorization, expiry and revocation; never return bearer/CSRF secrets; restart tests. | D02 + Arch/Sec |
| WA-10 | UNKNOWN hold, quarantine and operational resolution | D01; D02; Architecture/Security | D01 accepts operational principles with conditions; workload-auth handling remains a draft extension. Trusted incident creation/delivery and ownership are unproven. | Source-specific state transitions, exact affected boundary, trusted existing incident/outbox application boundary, deduplication and separate delivery receipt; no direct low-level writes or parallel queue. No invented owner, queue, severity, SLA, retry budget or escalation target. | D01 + D02 + Arch/Sec |
| WA-11 | Sensitivity, ownership, retention, legal hold, deletion, archival and historical-read/export | D04; D05/Legal; Owner where reserved | OPEN. D04 accepts provenance/minimization objectives with conditions but explicitly does not assign sensitivity taxonomy or named owners, set lifecycle values or grant historical-read/export. | Explicit records classification vs sensitivity distinction; named accountable data owner/steward/custodian where required; approved retention/legal-hold/deletion/access/export rules; access-history evidence. | D04/D05; Owner reserved matters |
| WA-12 | Source-specific Architecture/Security challenge | Architecture/Security | **REVIEWED-WITH-BLOCKERS / OPEN FOR CLOSURE** after the internal source-specific challenge in §12. No workload-auth contract or implementation is accepted. | Resolve the blockers in §12 and obtain the required D02/D04/D05/D01 dispositions; re-review material source/contract changes before implementation. | Arch/Sec |
| WA-13 | Internal technical acceptance and Owner gate | Assistant under delegated mandate; Owner for reserved authority | Routine source analysis and bounded tests may proceed within delegation. Formal W1/phase acceptance and reserved decisions remain with Owner/governed gate. | Exact-head source/test evidence, limitations, unresolved risk register and explicit Owner acceptance where required. | Owner / W1 gate |
| WA-14 | External independent assurance | Owner only if commercialization path later requires it | NOT A CURRENT INTERNAL BLOCKER under DEC-GROUP-003. AD-040 reviewer appointment is deferred; do not claim independent assurance. | Only if Owner later elects commercialization or otherwise reactivates an external assurance requirement. | Deferred; not on internal critical path |

## 3. D05 EC-01 interpretation for this producer

D05-W1-EC01-001 and its supplement approve the EC-01 identity/authentication/session policy class with conditions. They require distinct treatment of authentication failure, known identity/policy denial, successful authentication, workload credential/replay failure, inactive/non-virtual principal denial, missing role/scope assignment, session lifecycle and external identity binding.

For the current workload producer:

- FND-039 `identity.workload.authentication.failure` remains distinct from principal denial, assignment denial and success.
- FND-040 `identity.workload.authentication.denied`, FND-041 `identity.workload.assignment.denied` and FND-042 `identity.workload.authentication.success` are recorded as WITNESS_REQUIRED policy rows for future implementation.
- WITNESS_REQUIRED is policy eligibility, not evidence that a witness is currently emitted, received, durable or complete.
- Preserve SYSTEM when identity is not established; do not invent a human actor. Preserve validated employee/principal attribution where the source establishes it.
- Keep employee identity scope separate from organizational Group/Company/Business scope. The Business scope row requires authoritative exact-match resolution; a textual prefix is not proof.
- Preserve authentication, session, external identity and workforce identity events as distinct source records. Correlate only with trusted causation/correlation references; do not merge or double-count.

## 4. D01/D04/Architecture/Security constraints

### D01 — operational

- Known authentication denial remains denial even if audit append fails.
- Ambiguous append, replay or session outcome remains UNKNOWN; no blind retry or replacement identity/session.
- Quarantine only the exact affected operation/resource/stream boundary supported by evidence.
- Reuse existing incident/outbox/notification systems only through trusted exact-scope application boundaries; no parallel exception queue or direct low-level persistence writes.
- Named owner, queue, transport, severity, numeric SLA, retry count and escalation target are not established by the current workload-auth draft.

### D04 — records and minimization

- Keep Foundation AuditEvent, replay marker, authentication attempt, session, witness receipt and incident/notification as distinct records.
- Preserve source-native identity and original source record; correlation does not transfer source authority.
- Do not persist credentials, bearer tokens, signatures, raw claims, raw provider payloads or unbounded exception text.
- Do not assume that a digest, fingerprint, principal reference, employee reference, role, scope or correlation handle is approved for storage.
- Sensitivity labels, named data ownership, retention, legal hold, deletion, archival, historical-read and export remain open.

### Architecture/Security — technical challenge

- Generic D02 invariants (stable event identity, full immutable equality, staged/final acknowledgement, exact-event lookup outcomes and explicit transaction ownership) are accepted as design semantics with conditions.
- Source-specific identity, immutable fields, event mapping, exact scope binding, transaction composition, typed producer wiring, same-attempt session recovery and full-history proof are not thereby accepted.
- Cross-class findings on trusted actor/scope, source coverage, complete enumeration and trusted incident creation remain relevant blockers.

## 5. Execution order

1. **Complete source evidence package:** reconcile current producer call sites and exact test names against FND-039–FND-042; label each fact as source-observed, policy-approved, designed, implemented or tested.
2. **Resolve WA-01/02/04/05:** prepare a minimized identity and actor/scope proposal without selecting unapproved fields. Record alternatives and threat/privacy consequences.
3. **Resolve WA-03/06/07:** prepare per-action event identity, immutable content, transaction owner and exact read-back proposal; do not create a second generic audit store/API.
4. **Resolve WA-08/09:** define denial-preserving caller outcomes and success-session same-attempt recovery; design failure matrix before code.
5. **Resolve WA-10/11:** reconcile D01 trusted operational boundary and D04 lifecycle requirements; escalate only reserved Owner matters.
6. **Architecture/Security challenge:** review the exact source-specific contract and adversarial tests.
7. **Bounded implementation:** only after the relevant source-specific contract is accepted; implement in an integrated package, then run exact-head PostgreSQL persistence and enterprise checks.
8. **W1 gate:** present implementation, test, operational and residual-risk evidence for Owner/governed acceptance. No phase or production status is inferred from narrow tests.

## 6. Current status and non-authorization

- PR #1750 remains a Draft design worksheet; its workload-auth identity/recovery choices remain unselected.
- This matrix is a new working artifact, not departmental acceptance or Owner gate approval.
- No source, test, schema, API, permission, credential, provider, replay/session, runtime, retention, incident workflow, deployment or production behavior is changed or authorized here.
- W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED; GAP-06/GAP-07 remain OPEN.
- DEC-GROUP-003 removes external AD-040 appointment as an internal delivery prerequisite, but does not remove technical review, test, evidence, Owner acceptance or production gates.

## 7. Source records

- `docs/governance/DECISION_REGISTER.md` — DEC-GROUP-003, DEC-W1-001 and DEC-AUTH-001.
- `docs/architecture/W1_D02_FOUNDATION_APPEND_ACK_OWNER_LED_ARCHSEC_REVIEW_2026-12-09.md` — generic D02 semantics accepted with conditions; workload-specific implementation remains open.
- `docs/architecture/ARCHSEC_W1_CROSS_CLASS_ENVELOPE_AND_OPERATIONS_RECONCILIATION.md` — cross-class blockers.
- `docs/implementation/W1_D05_EC01_IDENTITY_AUDIT_DECISION.md` — EC-01 policy disposition and conditions.
- `docs/implementation/D04_W1_CROSS_CLASS_RECORDS_LIFECYCLE_RECONCILIATION.md` — D04 provenance/minimization acceptance with lifecycle open.
- `docs/implementation/D01_W1_EC01_EC04_OPERATIONAL_REVIEW.md` and `docs/implementation/D01_W1_AUDIT_ACKNOWLEDGEMENT_QUARANTINE_INCIDENT_STATE_MODEL_DRAFT.md` — D01 operational principles and open dependencies.
- `docs/implementation/W1_D02_WORKLOAD_AUTH_DENIAL_IDENTITY_RECEIPT_RECOVERY_DESIGN_DRAFT_2026-12-19.md` — source-specific D02 draft and test crosswalk.
- `docs/implementation/W1_CROSS_DEPARTMENT_CLOSURE_GATE_REGISTER_2026-12-08.md` — W1 closure gates (reconcile its AD-040 line with later DEC-GROUP-003 before use).


## 8. WA-01–WA-05 current-main source evidence crosswalk (19 December 2026)

**Evidence baseline:** current `main` at `4ff6037e098066cb88e7411752ecf507cbccf4a2`. Source inspection only. This section records observable implementation and the exact remaining contract decisions; it does not select an identity option or authorize code changes.

### 8.1 WA-01 — Attempt identity before replay side effect

**Observed source**
- `WorkloadIdentityBoundary.authenticate()` delegates to `AuthenticationBoundary`; the bounded verifier first validates claims and calls `replay_store.consume(issuer, subject, credential_id, expires_at)` before the internal identity binding is resolved. See `src/group_foundation/trusted_identity.py:663-693, 696-715`.
- PostgreSQL replay storage has a unique key on `(issuer, subject, credential_id)`; `consume()` owns an independent transaction and returns a Boolean. See `src/group_foundation/postgres_trusted_identity.py:77-119`.
- A random session ID is created only after successful claim verification and identity resolution. There is no observed caller-visible attempt handle persisted before replay consumption, nor a durable mapping from the consumed replay tuple to a later authentication attempt, audit event or session.

**Disposition**
- The replay tuple is a credential-replay key, not automatically an authentication-attempt identity. It is not evidence of an attempt handle that survives a lost acknowledgement and can safely recover the original result.
- Options A–D remain unselected. Do not promote the credential replay tuple, a credential digest, or the later session ID into the D02 attempt identity without D04 minimization, D05 provenance and Architecture/Security review.
- Required proof before implementation: pre-side-effect stable handle; binding to the intended principal/role/scope without storing raw credential material; same-identity lookup after lost acknowledgement and process restart; conflict and incomplete-lookup outcomes.

### 8.2 WA-02 — Credential binding and minimization

**Observed source**
- `VerifiedIdentityClaims` contains issuer, subject, audience, issued/expiry times, optional not-before/nonce and credential ID (`src/group_foundation/trusted_identity.py:22-31`).
- The bounded workload verifier requires non-empty issuer, subject, audience and credential ID; checks issuer/audience, time bounds and maximum lifetime; then passes issuer, subject, credential ID and expiry to replay storage (`trusted_identity.py:663-693`).
- The PostgreSQL replay table stores issuer, subject, credential ID and expiry only; this is not raw credential persistence (`postgres_trusted_identity.py:24-34, 90-119`). The inspected path does not persist the raw credential, nonce, complete claims payload or a credential digest in that replay table.

**Disposition**
- The source shows a minimal replay key relative to the verified claims object, but it does not itself establish D04 sensitivity labels, named data ownership, retention, legal hold, deletion, archival, residency or history/export permission.
- Do not add raw credential/token/signature/provider payload, credential digest, extra claims, or a new correlation field by default. Any additional metadata needs a documented purpose, minimization rationale and explicit D04/D05/Architecture-Security disposition.
- Issuer/subject/credential ID remain identity-bearing values; their use in a durable attempt/event key requires privacy and retention review, not just technical availability.

### 8.3 WA-03 — Per-action stable event identity and append path

**Observed source**
- `FoundationApplication.authenticate_virtual_agent()` creates four separate random event IDs at the point each event is constructed: FND-039 failure (line 220), FND-040 principal denial (239), FND-041 assignment denial (263), and FND-042 success (282), all using `uuid4().hex` (`src/group_foundation/application.py:208-289`).
- The three denial/failure branches call `_append_audit_in_transaction()`, which calls legacy `repository.append_audit()`; the success branch writes session plus audit through `repository.append_audit()` inside a repository transaction.
- The PostgreSQL audit adapter separately exposes typed `append_audit_once()` and exact event lookup (`src/group_foundation/postgres_audit_store.py:150-249`), but this producer does not call those APIs.

**Disposition**
- A new random event ID on each invocation is not stable same-event identity across retry/restart. A typed adapter capability elsewhere in the repository is not proof of producer wiring.
- Do not implement event-ID derivation or producer migration until D02 chooses the attempt identity and immutable per-action event mapping, and defines caller-owned versus adapter-owned transaction semantics.
- FND-042 success remains distinct from denial recovery: session creation and success audit share one repository transaction, while replay consumption was already committed separately. The existing commit-then-lost-ack test proves an UNKNOWN caller outcome, not same-attempt recovery.

### 8.4 WA-04 — Actor, resource and scope provenance

| D05 row | Current source values | Boundary that remains open |
|---|---|---|
| FND-039 | Actor `SYSTEM`; resource `workload_credential / credential_attempt`; scope `identity:workload`; outcome `denied`. | Credential/replay/binding failure remains distinct from principal and assignment denial. No raw credential metadata is justified by this row. |
| FND-040 | Actor `SYSTEM`; resource `workload_identity / principal_id`; scope `employee:employee_id`; outcome `denied`. | Employee scope is an identity reference, not Group/Company/Business organizational scope. |
| FND-041 | Actor `employee_id`; resource `workload_identity / principal_id`; scope `business:scope.business_id`; outcome `denied`. | Exact Business-scope resolution and actor metadata minimization remain subject to D05/D04; no inferred parent/child scope is permitted. |
| FND-042 | Actor `employee_id`; resource `workload_identity / principal_id`; scope `employee:employee_id`; outcome `authenticated`. | Success provenance is not interchangeable with assignment/business authorization evidence. |

D05 EC-01 row-level disposition records FND-039–FND-042 as `WITNESS_REQUIRED`. That is policy eligibility/requirement, not live witness coverage, exact technical mapping approval or permission to add metadata. Source actor/resource/scope expressions are observations only; actor inclusion in witness metadata requires D05 justification and D04 minimization. See `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md` and `W1_D05_EC01_IDENTITY_AUDIT_DECISION.md`.

### 8.5 WA-05 — Immutable content and minimum witness metadata

**Observed source**
- The producer supplies event ID, actor, action, resource type/ID, scope key, outcome and bounded reason text for the denial/failure branches; success omits a reason.
- The audit adapter's typed append computes a content fingerprint and performs exact event lookup/content comparison before returning a typed status. This capability is adapter-level and not used by this workload-auth producer.
- D04 accepts records/provenance and minimization objectives with conditions, while lifecycle decisions remain open. D04 requires minimal accountability/provenance metadata and prohibits duplicating full evidence, commercial, provider, tool or secret payloads into audit metadata.

**Disposition**
- No new universal envelope, witness bridge, payload capture, actor field expansion, digest, retention period, deletion rule, legal hold, archival or history/export permission is approved by this crosswalk.
- The exact immutable field set and canonical equality contract for each of FND-039–FND-042 must be selected in the source-specific D02 contract and reviewed by D04/D05/Architecture-Security before implementation.
- A filtered history query or missing row is not proof of authoritative absence; GAP-06 source identity and GAP-07 complete-history enumeration remain separate proof obligations.

### 8.6 Test evidence crosswalk and limits

Current-main PostgreSQL tests include:
- `test_workload_credential_validation_denial_audit_failures_preserve_replay_state`
- `test_workload_auth_rejects_unmapped_subject_and_persists_failure_audit`
- `test_workload_denial_audit_commit_ack_loss_leaves_durable_denial_but_unknown_caller`
- `test_workload_principal_and_assignment_denial_commit_ack_loss_preserve_unknown_outcomes` (merged PR #1754)
- `test_workload_auth_denial_audit_failure_preserves_replay_but_surfaces_sink_error`
- `test_workload_principal_and_assignment_denial_audit_failures_preserve_replay`
- `test_workload_auth_commit_ack_loss_leaves_caller_outcome_unknown_without_blind_replay`
- `test_workload_success_audit_failure_rolls_back_session_but_keeps_replay_marker`

These characterize selected failure, rollback, replay-preservation and commit-ack-loss behaviors. They do **not** prove a stable pre-replay attempt identity, typed producer append wiring, stable per-action event IDs, authoritative same-attempt absence, same-attempt session recovery, restart recovery, live witness coverage, complete history, or W1/DB2-L acceptance.

### 8.7 WA-01–WA-05 recommendation (not an approval)

Proceed with contract selection, not source modification. Keep attempt identity separate from credential replay identity, invocation identity, event identity and session identity. Require the chosen attempt handle to exist before replay side effects, be bound to immutable intended operation context, and support exact same-identity recovery without persisting credential secrets. Define each action's event ID and immutable content only after the identity and transaction ownership decisions are accepted. Preserve FND-039/FND-040/FND-041 distinctions and FND-042 success atomicity; map actor/resource/scope against exact D05 rows and D04 minimization. Then obtain source-specific Architecture/Security review, D01 operational disposition and Owner gate acceptance before implementation.

**Non-authorization:** this section is documentation-only source reconciliation. No code, test, schema, API, permission, credential, provider, replay/session, retention, witness, incident, runtime, deployment or production change is made or authorized. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.


## 9. WA-06–WA-09 current-main source evidence crosswalk (19 December 2026)

**Evidence baseline:** current `main` at `4ff6037e098066cb88e7411752ecf507cbccf4a2`. This addendum describes existing adapter and producer boundaries; it does not approve a new transaction protocol or recovery API.

### 9.1 WA-06 — Replay, session and audit transaction ownership

**Observed source**
- The workload verifier calls `replay_store.consume()` before `AuthenticationBoundary` resolves the external identity binding (`src/group_foundation/trusted_identity.py:663-693, 696-715`). The PostgreSQL replay adapter requires an idle connection and owns its cleanup + unique-insert transaction (`src/group_foundation/postgres_trusted_identity.py:77-119`).
- `PostgreSQLIdentityBindingStore.get()` uses an adapter-owned read transaction when the connection is idle, but joins an existing caller UoW without taking ownership (`src/group_foundation/postgres_identity_stores.py:209-229`). This avoids conflating the binding lookup with the later session write transaction.
- For successful workload authentication, `FoundationApplication.authenticate_virtual_agent()` creates the session and appends the success audit event inside one `repository.transaction()` (`src/group_foundation/application.py:274-289`). Replay consumption is already a separate earlier commit; there is no atomic transaction spanning replay consumption and session+audit.
- For denial/failure, `_append_audit_in_transaction()` wraps legacy `repository.append_audit()` in a repository transaction (`application.py:289-294`). It does not produce a caller-visible typed final receipt.

**Disposition**
- Current source supports a bounded statement: replay consumption and session+success-audit are distinct persistence boundaries; session and success audit are grouped in the repository UoW. Do not describe the entire authentication path as cross-store atomic.
- For caller-owned outer transactions, adapter-level STAGED is not final COMMITTED. The exact outer owner must resolve commit/rollback/UNKNOWN. The workload producer currently does not use that typed receipt contract.
- Required before implementation: explicit UoW ownership diagram for replay, binding read, workforce/assignment reads, session write and audit append; prove connection idle/active behavior and final outer-transaction outcome under rollback, commit-then-lost-ack and process loss.

### 9.2 WA-07 — Typed append receipt and exact read-back

**Observed source**
- PostgreSQL audit storage exposes exact event lookup against the primary and distinguishes `FOUND_EXACT`, `FOUND_CONFLICT`, `NOT_FOUND_COMPLETE` and `UNKNOWN_INCOMPLETE`; it returns UNKNOWN for active caller transactions or unavailable/non-authoritative lookup (`src/group_foundation/postgres_audit_store.py:150-219`).
- `append_audit_once()` supports adapter-owned COMMITTED and explicit caller-UoW STAGED semantics, verifies immutable content and exact read-back, and preserves UNKNOWN when final outcome cannot be established (`postgres_audit_store.py:221-310`).
- The workload-auth producer at `application.py:208-289` still calls `repository.append_audit()`, not `append_audit_once()` or `lookup_audit_event()`.

**Disposition**
- The adapter capability is real but not wired to this producer. Its exact event-ID lookup is not GAP-07 complete-history enumeration and does not by itself prove a source's complete history.
- A producer integration contract must specify who owns the outer transaction, when STAGED becomes final, how a commit acknowledgement loss is recovered, and how immutable event content is compared under the same stable event ID.
- No negative absence conclusion may be based on filtered `list_audit_events()`, stale replicas, incomplete history or an unavailable lookup.

### 9.3 WA-08 — Denial/error precedence when evidence append fails

**Observed source**
- In each denial branch, the application calls `_append_audit_in_transaction()` before raising the intended `AccessDeniedError` (`application.py:214-272`). If the audit sink raises, control never reaches the intended domain denial; the sink exception is the caller-visible exception.
- The current PostgreSQL test suite explicitly characterizes append rejection and commit-then-ack-loss. The D01 current-main reconciliation records that rejection can leave no denial event/session while replay remains consumed, and commit-then-ack-loss can leave a durable denial event but an UNKNOWN caller outcome and no session.
- The exact denial tests include `test_workload_credential_validation_denial_audit_failures_preserve_replay_state`, `test_workload_auth_denial_audit_failure_preserves_replay_but_surfaces_sink_error`, `test_workload_principal_and_assignment_denial_audit_failures_preserve_replay`, `test_workload_denial_audit_commit_ack_loss_leaves_durable_denial_but_unknown_caller`, and `test_workload_principal_and_assignment_denial_commit_ack_loss_preserve_unknown_outcomes`.

**Disposition**
- This is observed behavior, not an approved error-precedence contract. Do not mask the sink error, silently convert UNKNOWN to a clean denial, retry with a new event ID, or create a session.
- The future contract must preserve the known denial classification while separately reporting evidence-persistence state (REJECTED vs UNKNOWN) through a bounded, approved diagnostic/incident reference. D01 must approve the operational handling before implementation.
- Tests must assert no session on all denial append failure paths, durable exact denial on commit-then-ack-loss, no blind replay, and safe caller-visible result precedence without raw exception leakage.

### 9.4 WA-09 — Successful session recovery after commit acknowledgement loss

**Observed source**
- The successful path creates a random session ID during credential authentication and persists that session with the success audit record. If the transaction commits but its acknowledgement is lost, the application raises before returning the `TrustedRequestContext`; the caller therefore does not receive the generated session ID.
- `resume_session(session_id)` requires the caller already to possess a syntactically valid session ID. It checks session activity/expiry/CSRF digest, rechecks the external identity binding and confirms the employee and principal identity remain Active (`application.py:301-336`). It does not recover by authentication-attempt identity and does not re-evaluate the original role/Group/Company/Business assignment.
- D01's 19 December current-main addendum records the exact test outcome: session + success audit committed, caller receives an exception before context/session ID, replay marker remains, and blind retry is rejected. It explicitly says no same-identity exact read-back, process-loss recovery or caller-facing session recovery handle exists.

**Disposition**
- `resume_session(session_id)` is a known-session resume operation, not a lost-ack recovery protocol. The fact that a session row exists is not sufficient evidence that the original caller is entitled to receive it.
- Any future recovery must be keyed by the approved stable attempt identity, verify the same immutable principal/role/scope intent, recheck current authorization and revocation/expiry, and return only the minimum safe session reference. It must never recover or expose the original bearer credential or CSRF secret.
- Required tests: commit-then-lost-ack followed by same-attempt lookup; wrong-attempt and wrong-principal denial; changed/inactive binding; assignment revocation/scope change; expired/revoked session; concurrent recovery; process restart; and no secret disclosure.

### 9.5 WA-06–WA-09 disposition

The current code and tests provide useful failure characterization, but do not implement a typed caller outcome, stable attempt handle, workload producer typed append, denial incident/quarantine integration, authoritative same-identity recovery, session recovery after process loss or a complete history proof. Keep WA-06–WA-09 OPEN pending source-specific D02 contract, D01/D04/D05 dispositions and Architecture/Security challenge. This addendum is documentation-only; no code, test, schema, API, permission, credential, provider, replay/session, retention, witness, incident, runtime, deployment or production behavior is changed or authorized.


## 10. WA-10 D01 UNKNOWN / quarantine / incident source crosswalk (19 December 2026)

**Evidence baseline:** current `main` at `4ff6037e098066cb88e7411752ecf507cbccf4a2`. This is a source and decision reconciliation, not D01 operational acceptance or permission to create incidents, notifications, queues or runtime states.

### 10.1 WA-10 — UNKNOWN classification and hold/quarantine boundary

**Draft D01 posture**
- The workload-auth scenario extension in `D01_W1_AUDIT_ACKNOWLEDGEMENT_QUARANTINE_INCIDENT_STATE_MODEL_DRAFT.md:240-280` identifies three ambiguous outcomes: denial append rejected before commit; denial append committed but COMMIT acknowledgement lost; and session+success-audit committed but acknowledgement lost before the session/context is returned.
- The same draft distinguishes validation stages: some malformed/invalid claims fail before replay consumption; a valid credential for an unmapped subject and later principal/assignment denials consume replay first. Therefore the exception alone does not prove whether the replay marker exists.
- Its first-response proposal is to preserve the exact attempt and requested scope without bearer/raw-token material; classify UNKNOWN at the attempt boundary; hold the attempt; prohibit blind retry, replacement credential identity, replacement session and broad subject-based session inference; resolve only through exact same-identity evidence under a source-specific D02 contract and fresh authorization.
- The draft explicitly states the caller currently lacks a stable attempt/event ID, typed receipt and exact status/read-back handle. It also states the resolution step is not executable by the caller today.

**Current source disposition**
- The PostgreSQL tests characterize the three ambiguity shapes but do not create a durable UNKNOWN state, quarantine record, trusted incident API, alert, same-identity recovery or process-loss recovery. This agrees with the current-main D01 closure matrix and its 19 December workload-auth addendum.
- FND-079's D01 hold decision is a separate, bounded model-usage relay disposition. It preserves the exact source outbox row, excludes it from ordinary relay scheduling and prohibits automatic release; it does not establish a workload-auth quarantine implementation or incident channel.

**Disposition**
- Treat caller outcome as UNKNOWN and hold the exact logical attempt; do not convert persistence failure into authentication success or a clean denial with confirmed evidence.
- No replay, retry, replacement identity/session, automated release, or broad session lookup. The future recovery handle and hold state must be selected by D02 and operationally accepted by D01, with D04/D05 and Architecture/Security conditions closed.
- Do not infer that the FND-079 source-row hold can be copied to workload authentication; the source identity, durable owner and recovery contract differ.

### 10.2 WA-10 supporting evidence — Existing incident and notification boundaries are not a workload-auth exception channel

**Observed source**
- `SQLiteIncidentRegistry.open_or_get()` requires a Business ID, service ID and fingerprint, deduplicates only active incidents by Business/service/fingerprint, and is a low-level persistence operation (`src/ai_group_platform/incidents.py:73-190`). It has no exact Group/Company/SYSTEM_UNRESOLVED_TARGET source-event contract for workload-auth.
- `IncidentApplicationService` exposes trusted exact-Business `get`, `list_active` and `transition` operations (`src/ai_group_platform/incident_workflow.py:15-64`); it has no trusted open/create operation. Its scope guard requires a `TrustedRequestContext` and a Business-scoped `Scope`.
- `FoundationApplication.transition_incident_as()` also supports only a trusted actor, exact Business permission and transition of an existing incident (`src/group_foundation/application.py:1410-1430`). It does not create a system-origin incident or represent an unresolved/missing Business.
- `SQLiteInternalNotificationInbox.create_incident_notification()` is a low-level write with fixed `SLA_INCIDENT_OPENED` type and a Business-bound deterministic notification ID (`src/ai_group_platform/internal_notifications.py:102-127`). `InternalNotificationService` exposes trusted exact-Business inbox read and acknowledge/resolve operations, not notification creation (`internal_notifications.py:169-240`).
- The integrated `SLABreachIncidentEventHandler` is source-contract-specific. Its atomic incident/inbox/optional-notification behavior and failure rollback/replay test do not prove a generic workload-auth incident channel (`src/group_operating_systems/tasks/sla_incident_linkage.py`; `tests/test_internal_notification_inbox_and_incident_workflow.py:267+`).
- `HealthIncidentBridge.record_snapshot()` creates incidents only from non-healthy health checks and caller-supplied Business scope (`src/ai_group_platform/incidents.py:281-315`). `PlatformRuntime.record_health_incidents(business_id)` is caller-invoked and records aggregate health probes (`src/ai_group_platform/runtime.py:220-223`); it is not a per-auth-attempt UNKNOWN event bridge.

**Related decision boundary**
- D01-W1-EC02-004 selects extension of existing trusted incident/application boundaries as a logical direction for its EC-02 denial-gap family, not a runtime/API/schema approval and not a blanket workload-auth decision. Its exact-scope/system-unresolved-target, same-source identity and separately verified failure-domain conditions remain prerequisites.
- The internal Architecture/Security challenge is REVIEWED-WITH-CONDITIONS for that design direction. It requires authenticated system/source identity, exact scope, same-source idempotency/read-back and independent failure-domain proof. It does not approve implementation.

**Disposition**
- Do not write directly to `SQLiteIncidentRegistry` or `SQLiteInternalNotificationInbox`; do not repurpose the SLA breach handler; do not fabricate a Business ID, SLA event, actor, permission or role queue; do not create a parallel exception queue.
- Existing trusted incident and notification services are lifecycle/read boundaries, not trusted creation boundaries for this source. Their local SQLite storage is not proven independent from Foundation audit failure.
- A future implementation must reuse the existing Operations incident/inbox system only after a source-neutral trusted creation contract, exact scope including unresolved/system scope, stable identity/deduplication, D04/D05 metadata rules, transaction/failure-domain design and D01 acceptance are in place.

### 10.3 WA-10 supporting evidence — Ownership, escalation, notification delivery and closure

**Observed governance / operational evidence**
- The D01 draft names D01 Operations & Organizational Management as operational owner and D02 as technical custodian at the document level. It does not appoint a named human owner/on-call route, queue recipient, escalation target, alert transport, severity, numeric SLA, retry limit or restore authority.
- The workload-auth §14.4 dependencies explicitly leave named operational ownership, trusted incident/notification path, alert delivery, escalation, numeric service levels/retry limits and restart/process-loss drills open.
- The current internal notification service is a local Business-scoped inbox. Its role queue is checked against an explicit Foundation role mapping and active assignment, but no mail/SMS/pager/webhook/chat delivery provider or external delivery receipt is present in this service.
- A local notification row, acknowledgement or resolution is not proof of external delivery, on-call response, human acceptance or independent failure-domain durability.
- The EC-02 design direction and Architecture/Security challenge prohibit treating the current same-connection incident/outbox/inbox as an independent failure domain from Foundation audit append.

**Disposition**
- No queue, staffing assignment, named owner, severity/SLA, paging/email/SMS, external provider, escalation schedule, retry limit, RTO/RPO, retention value or restore authority is inferred or approved here.
- Record four separate facts in any future accepted operational model: source operation/effect; source audit append/read-back; incident record creation/state; notification local creation/delivery/human acknowledgement. One must not stand in for another.
- Incident closure requires exact original source identity and scope, authoritative same-identity evidence for every relevant outcome, preserved immutable evidence and authorized reviewer disposition. If evidence remains incomplete or unavailable, retain UNKNOWN/quarantined.
- Operator inspection must remain read-only and exact-scope unless a separately approved transition permission applies. Opening an incident or local notification cannot authorize replay, session issuance, settlement, permission change or quarantine release.



### 10.4 WA-11 — D04 records lifecycle and minimization disposition

**Existing D04 disposition**
- D04-W1-EC01-EC04-001 accepts records/provenance objectives with conditions for EC-01 through EC-04. D04-W1-EC05-EC11-001 and D04-W1-EC12-001 separately accept their bounded records/provenance objectives with conditions.
- The current cross-class D04 reconciliation explicitly does not upgrade these reviews to full W1 records-lifecycle acceptance. It preserves source-of-record separation, stable native identity, correlation without record merging, metadata minimization and governed historical retrieval.
- D04 leaves the following OPEN: sensitivity taxonomy/labels; named Data Owner/Steward/Custodian; retention schedule; legal-hold/investigation triggers and duration; deletion/erasure/disposal; historical-read permission and purpose; export/external disclosure; access-history auditability; recovery-source retention/administration; and cross-source completeness where snapshot/high-water/terminal proof is absent.
- No numeric retention, legal-hold, deletion, backup, RTO/RPO, paging or service threshold is selected.

**Workload-auth application**
- Keep replay marker, authentication attempt, Foundation AuditEvent, session, witness receipt, incident, notification and any recovery proof as separate source records. A correlation reference does not transfer source authority or make the records interchangeable.
- Do not store raw credential, bearer token, signature, complete claims/provider payload or unbounded exception text. Do not assume credential ID, issuer/subject, digest, fingerprint, principal/employee reference, role/scope or correlation handle is approved merely because source code can access it.
- The current replay table's stored issuer/subject/credential ID is an observed implementation fact, not a D04-approved retention or historical-read decision for a future attempt/quarantine record.
- No source-specific retention period, legal hold, deletion, archival, historical-read or export permission for FND-039–FND-042 is established by the current D04 material.

**Disposition**
- WA-11 remains OPEN until the exact workload-auth record inventory, sensitivity classification, named ownership, allowed metadata, retention/legal-hold/deletion, access-history and historical-read/export purposes are explicitly reconciled with D04/D05/Legal and Owner where reserved.
- Do not add a credential digest or new attempt/correlation metadata to close a technical gap by convenience. Identity and recovery requirements must first be minimized and justified in D02, then reviewed against D04/D05.
- Do not interpret D04 ACCEPT-WITH-CONDITIONS as permission to persist new fields or as lifecycle-policy approval.

### 10.5 WA-12 — Source-specific Architecture/Security challenge

**Current review evidence**
- The cross-class Architecture/Security reconciliation is **REVIEWED-WITH-BLOCKERS**, not acceptance. It states that source identity/operation correlation, actor/scope binding, typed durable acknowledgement, complete enumeration, trusted incident creation, independent failure domains and operational evidence remain unresolved.
- The review explicitly records that the D01 acknowledgement/quarantine model has no trusted incident/notification creation path or external delivery evidence; D04's lifecycle values remain open.
- The EC-02 denial-gap Architecture/Security challenge is **REVIEWED-WITH-CONDITIONS for logical design only**. It requires authenticated system/source identity, exact scope including unresolved target, same-source idempotency/read-back and separately verified failure-domain proof. It does not approve workload-auth implementation.
- The owner-led 9 December review accepted only generic D02 append/ack semantics with conditions. It is not a source-specific review of the current workload-auth matrix. A bounded source-specific internal challenge is now recorded in §12; its disposition is REVIEWED-WITH-BLOCKERS, not acceptance, and it does not technically accept WA-01–WA-11.

**Required challenge package**
1. Exact workload-auth source/call-site and test crosswalk WA-01–WA-11, including the current denial and success commit-ack-loss evidence.
2. Threat model for attempt/event/session identity separation, credential/claims minimization, replay binding, cross-principal/scope confusion, stable event IDs and immutable conflict behavior.
3. Transaction/failure-domain topology covering replay consume, identity binding lookup, workforce/assignment checks, session write, audit append, incident record, local notification and external delivery as distinct boundaries.
4. Exact-primary read-back semantics and explicit proof limits: exact event lookup is not complete history; filtered history is not authoritative absence; a local incident/notification row is not independent evidence.
5. D01 UNKNOWN/quarantine handling and D04/D05 actor/scope/metadata constraints, plus adversarial fault tests for rejection, commit-then-lost-ack, conflict, unavailable lookup, process restart and no blind replay.
6. Explicit list of unresolved blockers, accepted assumptions and non-authorizations; no self-certification of review closure.

**Disposition**
- WA-12 has received the bounded internal source-specific challenge in §12 and is **REVIEWED-WITH-BLOCKERS / OPEN FOR CLOSURE**. Existing generic or EC-02 reviews alone did not satisfy the gate; this challenge identifies unresolved source-specific blockers and is not acceptance.
- The challenge must be recorded as an internal technical review with its independence limitations disclosed. It must not be described as independent assurance or certification.
- Do not implement source/schema/API/permission/incident/notification/replay/recovery changes until the source-specific contract and required technical challenge are accepted.

### 10.6 WA-10–WA-12 consolidated status

| Decision | Status | What is already evidenced | What remains unproven |
|---|---|---|---|
| WA-10 D01 UNKNOWN/hold/incident operations | OPEN for workload-auth; D01 principles accepted with conditions | PostgreSQL ambiguity tests; draft first-response posture; bounded Business incident lifecycle, SLA linkage and local inbox | Stable attempt identity, durable workload-auth hold, trusted create boundary, exact system/unresolved scope, independent failure domain, named operational owner/queue, external delivery and process-loss recovery |
| WA-11 D04 lifecycle/minimization | OPEN | D04 provenance/minimization objectives accepted with conditions across EC-01–EC-12 | Workload-auth sensitivity/ownership, allowed new metadata, retention, legal hold, deletion, historical-read/export and access-history policy |
| WA-12 Architecture/Security challenge | REVIEWED-WITH-BLOCKERS / OPEN FOR CLOSURE | Fresh internal challenge recorded in §12; exact source, test and failure-boundary evidence reviewed | Resolution of identity, scope, transaction, typed receipt, recovery, D01/D04/D05 and operational blockers; follow-up review after material contract/source changes |

**Evidence classification:** Designed (D01 draft / EC-02 design direction); Implemented (bounded Business incident lifecycle, local notification inbox and SLA-specific linkage); Tested (selected SLA rollback/replay and workload-auth PostgreSQL ambiguity characterization); Not implemented/proven (workload-auth UNKNOWN persistence, quarantine, trusted incident creation, trusted notification creation, independent failure domain, external alert delivery, named Operations ownership, same-identity recovery, process-loss recovery and operational acceptance).

**Non-authorization:** documentation-only. No source, test, schema, API, permission, role, queue, credential, provider, retry, replay, incident, notification, retention, deployment or production behavior changed or authorized. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.

### 11. WA-13 — Internal technical acceptance evidence package

**Package status:** PREPARED FOR INTERNAL TECHNICAL REVIEW — NOT ACCEPTED; OWNER GATE NOT SUBMITTED OR CLOSED.  
**Evidence baseline:** repository `main` at `4ff6037e098066cb88e7411752ecf507cbccf4a2`; source files and test names below were inspected on that baseline. PR #1756 is a documentation working branch and remains Draft.

#### 11.1 Authority and review boundary

- DEC-AUTH-001/002/004 and DEC-W1-001 provide delegated authority for routine internal technical analysis, source review, test design/execution and evidence preparation within the approved project boundaries.
- DEC-GROUP-003 establishes Owner-led internal verification for this private project. External AD-040 appointment is deferred and is not a prerequisite to internal delivery. This does not authorize an independent-assurance or certification claim.
- The Owner retains final program/W1 gate acceptance and reserved decisions. This package is not an Owner approval, departmental sign-off, Architecture/Security closure, W1 exit or production authorization.
- WA-12 remains OPEN. A fresh source-specific Architecture/Security challenge is still required; generic D02 semantics and prior EC-02 reviews do not close it.
- WA-01–WA-11 remain OPEN or conditional as stated in this matrix. Therefore this package can establish review readiness and evidence traceability, but cannot recommend implementation release or mark WA-13 accepted.

#### 11.2 Evidence inventory — source-observed

| Evidence item | Exact repository location / observed boundary | Classification and limit |
|---|---|---|
| Workload authentication producer | `src/group_foundation/application.py:208` — `authenticate_virtual_agent()`; `:289` — `_append_audit_in_transaction()` | IMPLEMENTED source behavior. Current producer still follows the legacy append path; it does not establish typed append-once receipt wiring or stable same-attempt recovery. |
| Workforce repository append boundary | `src/group_foundation/postgres_workforce_repository.py:338` — `append_audit()`; `:347` — `append_audit_once()`; `:351` — `append_audit_once_staged()` | IMPLEMENTED adapter capabilities. Their existence does not prove the workload-auth producer invokes them or that caller/outer transaction ownership is correct for this producer. |
| Typed audit-store boundary | `src/group_foundation/postgres_audit_store.py:129` — legacy `append_audit()`; `:221` — typed `append_audit_once()` | IMPLEMENTED adapter capability. Exact event lookup/typed outcomes do not by themselves prove complete history enumeration, independent durability or source-producer integration. |
| Current source-to-test crosswalk | `tests/test_postgres_foundation_workforce_repository.py` | TESTED only for the exact named cases below and their tested PostgreSQL fixtures/configuration. No broader W1 guarantee is inferred. |
| Source-specific D02 design worksheet | PR #1750, Draft and unmerged | DESIGNED only. Attempt identity options remain unselected; no contract or implementation authorization. |
| Cross-department decision matrix | This PR #1756, Draft and unmerged | DOCUMENTED working reconciliation only; not a departmental contract or acceptance. |

#### 11.3 Exact test evidence currently identified

The current-main PostgreSQL test file contains the following relevant cases:

- `test_workload_credential_validation_denial_audit_failures_preserve_replay_state`
- `test_workload_auth_rejects_unmapped_subject_and_persists_failure_audit`
- `test_workload_denial_audit_commit_ack_loss_leaves_durable_denial_but_unknown_caller`
- `test_workload_principal_and_assignment_denial_commit_ack_loss_preserve_unknown_outcomes`
- `test_workload_auth_commit_ack_loss_leaves_caller_outcome_unknown_without_blind_replay`
- `test_workload_success_audit_failure_rolls_back_session_but_keeps_replay_marker`
- `test_foundation_application_authenticates_authorizes_and_revokes_on_postgres`

**Additional merged exact-head evidence:** PR #1754 added `test_workload_principal_and_assignment_denial_commit_ack_loss_preserve_unknown_outcomes`. Its test head was `6b3e5374181cd9e7c92655557f1d8b804bd85ae2`, merged as `1da242668607f3bb76317f215cbe253302ea9181`. The recorded exact-head checks were PostgreSQL Persistence Conformance run `50506987806`, Final Enterprise Batch run `50506987875`, TIA DB2-L AST Census run `50506987861`, and Project Activity Ledger run `50506987855`, all SUCCESS.

**What these tests establish:** selected denial persistence/rollback behavior, replay-marker preservation, and caller-visible UNKNOWN after specified commit-ack-loss scenarios. The merged PR #1754 test specifically covers principal and assignment denial events under commit-then-lost-ack.

**What they do not establish:** pre-side-effect durable attempt identity; typed append-once producer wiring; exact same-attempt authoritative read-back; complete-history proof; process-loss/restart recovery; durable workload-auth UNKNOWN/quarantine/incident handling; successful session recovery when the original caller did not receive a session ID; approved retention/metadata; or W1/DB2-L acceptance.

#### 11.4 Current verification state for this evidence package

- PR #1756 documentation head `33c142bb0a1f1d4d099dcd44666fbb2119b89b64`: Project Activity Ledger run `50515641128` completed SUCCESS. A second ledger run `50515652441` was still IN_PROGRESS at the last poll; it is not counted as a pass or failure.
- On the preceding PR head `68848778dd86871fa1174523c7654cbdfb4211b2`, Project Activity Ledger run `50514562863` completed SUCCESS.
- Final Enterprise Batch for the current documentation head, run `50515641113`, completed SKIPPED; its job `enterprise-batch-tests` was also SKIPPED. The preceding head's Final Enterprise Batch run `50514549683` was likewise SKIPPED. Neither is a test pass.
- No application tests were run for the documentation-only PR #1756 update. No test result is claimed for this package's current documentation head.
- PR #1756 remains OPEN / Draft / unmerged. PR #1750 remains OPEN / Draft / unmerged.
- W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.

#### 11.5 WA-13 review checklist and disposition

| Review question | Current disposition | Required next evidence/action |
|---|---|---|
| Is delegated authority for internal technical evidence preparation established? | YES, within DEC-AUTH-001/002/004, DEC-W1-001 and TIA delegation limits | Preserve the authority boundary and decision trace. |
| Is the workload-auth producer contract accepted? | NO — WA-01–WA-11 remain open/conditional | Resolve source-specific identity, metadata, event mapping, transaction, read-back, recovery, D01 and D04 requirements. |
| Is source-specific Architecture/Security challenge complete? | NO — WA-12 OPEN | Conduct and record the fresh source-specific challenge against the consolidated contract and adversarial evidence. |
| Are the cited tests evidence of selected behaviors? | YES, narrowly and only at their exact commits/configurations | Retain exact test names, commit SHAs and workflow run IDs; do not generalize beyond tested branches. |
| Does the current PR head have a passing full enterprise test batch? | NO — Final Enterprise Batch SKIPPED | Run the applicable required checks when a code-bearing, reviewable head exists and the workflow is eligible; do not treat SKIPPED as SUCCESS. |
| Has W1 or DB2-L been formally accepted? | NO | Present the complete closure evidence and residual-risk record to the Owner/governed gate; obtain explicit acceptance. |
| Is external independent assurance required for private internal delivery? | NO, deferred by DEC-GROUP-003 | Make no independent assurance/certification claim; revisit only if the Owner elects that path. |

**WA-13 disposition:** INTERNAL TECHNICAL EVIDENCE PACKAGE PREPARED; TECHNICAL ACCEPTANCE NOT DECLARED; OWNER GATE OPEN. The present evidence is sufficient to support a bounded internal review of what is implemented and tested, and to identify the remaining blockers. It is not sufficient to accept the workload-auth contract, close WA-12, close W1/#521, close DB2-L/#1358, authorize W2, or authorize production.

**Non-authorization:** this section is documentation-only. It does not change source, tests, schema, API, permissions, credentials, providers, replay/session behavior, retention, incident/quarantine/notification behavior, runtime, deployment or production configuration.

## 12. WA-12 — Internal source-specific Architecture/Security adversarial challenge

**Review date:** 2026-12-19  
**Review baseline:** `main` at `4ff6037e098066cb88e7411752ecf507cbccf4a2`; source-specific D02 draft PR #1750 head `83730ca82b6a7b947ec890cfeb3c1a04f4bebffe`; this matrix's preceding reviewed head `2c7d9e43b94392a328a6cd2a451ae85d942f1394`.  
**Authority:** Owner-delegated internal review under DEC-AUTH-001/004 and DEC-GROUP-003.  
**Reviewer limitation:** The same assistant prepared the matrix and performed this adversarial challenge as the delegated internal D02/Architecture-Security decision surrogate. This author/reviewer conflict is disclosed. The review is not an independent human review, external assurance, certification or Owner acceptance.  
**Disposition:** **REVIEWED-WITH-BLOCKERS — WA-12 OPEN FOR CLOSURE.** No implementation is authorized.

### 12.1 Review scope and evidence

The review covers the Foundation workload-authentication path `FoundationApplication.authenticate_virtual_agent()`, its verifier/replay boundary, PostgreSQL audit/replay adapters, current PostgreSQL tests, the source-specific D02 worksheet in PR #1750, and the current D02 GAP-06/GAP-07 source review (§§24–26). It does not conflate this producer with `CloudRunWorkloadCredentialExchange`, which is a separate credential-issuance source family.

Exact source evidence inspected:

- `src/group_foundation/application.py:208–289` — workload-auth producer, denial branches, success transaction, and legacy append helper.
- `src/group_foundation/trusted_identity.py:489–570, 648–693` — verified-claim validation, replay consumption and identity-binding resolution.
- `src/group_foundation/postgres_trusted_identity.py:77–120` — PostgreSQL replay-store adapter-owned transaction.
- `src/group_foundation/postgres_workforce_repository.py:338–358` — legacy and typed audit append boundaries.
- `src/group_foundation/postgres_audit_store.py:221 onward` — typed append and exact-event lookup capability.
- `src/group_foundation/models.py:29–33` — `Scope` is a dataclass with optional Company and Business IDs and no local validation in its declaration.
- `tests/test_postgres_foundation_workforce_repository.py:713–802, 1057–1197` — denial commit-ack-loss, success commit-ack-loss and success-audit rollback characterization.
- `docs/implementation/W1_D02_GAP06_GAP07_CROSS_DOMAIN_PROOF_REVIEW_2026-12-19.md:740–825` — current source identity/receipt/recovery analysis and test evidence.

### 12.2 Adversarial findings

| ID | Challenge finding | Evidence and consequence | Required disposition |
|---|---|---|---|
| AS-WA-01 | No stable attempt handle exists before replay consumption | The bounded verifier consumes `(issuer, subject, credential_id)` before binding/workforce/assignment resolution. The replay store owns a separate commit. No authentication-attempt record or caller-known recovery ID is bound to that marker. | D02 must select and prove a pre-side-effect attempt identity; D04 must review any stored linkage. No option A/B/C/D in PR #1750 is selected by this review. |
| AS-WA-02 | Per-action event IDs are generated too late and are not recoverable | Each denial and success event gets a fresh random UUID inside the producer call. A retry cannot name the original event; the caller receives no event ID or typed receipt. | D02 must define distinct stable event identity for each semantic action, available before append and immutable across retry/restart. |
| AS-WA-03 | Producer bypasses existing typed append/read-back capabilities | The producer calls `_append_audit_in_transaction()` and legacy `repository.append_audit()`. Typed `append_audit_once()` and exact lookup exist in adapters, but no producer wiring or validated receipt is present. | Resolve exact transaction ownership, typed COMMITTED/REJECTED/UNKNOWN/CONFLICT semantics and same-identity exact lookup before source integration. Exact lookup is not GAP-07 complete-history proof. |
| AS-WA-04 | Replay, denial append and success session/audit are separate transaction boundaries | Replay is committed by its adapter before later identity/assignment resolution. Denial append has its own repository transaction. Success session plus success audit share a later repository transaction. No global atomicity across these boundaries is proven. | D02 must state each transaction owner and recovery boundary. Do not claim cross-store atomicity or treat the replay marker as a session/audit outcome. |
| AS-WA-05 | Denial append failure obscures the primary denial and leaves persistence ambiguous | Existing tests show pre-commit append rejection and commit-then-lost-ack can both surface as raw persistence exceptions. The caller cannot infer whether the denial event exists from the exception. No durable UNKNOWN/quarantine record is created. | D01/D02 must define a safe caller-visible denial result plus typed UNKNOWN/REJECTED status and trusted operational handling. No blind retry. |
| AS-WA-06 | Successful session can commit without the caller receiving its reference | The success session and audit may commit before the caller receives the context. The replay marker then prevents blind replay. `resume_session(session_id)` requires the very session ID the caller may have lost. | Define authorized same-attempt recovery of the minimum session reference, with fresh principal/binding/role/scope/expiry/revocation checks; never recover bearer or CSRF secrets. |
| AS-WA-07 | Actor/resource/scope mapping needs a source-specific exactness decision | Current source uses SYSTEM for pre-principal and principal denials, employee actor for assignment denial/success, employee scope for principal denial/success, and `business:{scope.business_id}` for assignment denial. The assignment predicate treats null Company/Business values on an assignment as broad matches. The `Scope` dataclass itself does not validate a complete organizational tuple. | D05/D02 must prove the intended assignment inheritance rule, exact Business target and trusted scope authority; test missing/mismatched Group/Company/Business and wildcard/broad assignments. Do not infer ancestry or parse a scope string. |
| AS-WA-08 | Source-action census has a further context-validation failure path | After assignment passes, a context missing session ID, expiry or CSRF state raises `AccessDeniedError` without an explicit workload-auth denial event. This path is not one of FND-039–FND-042 as currently mapped. | Add it to the source census and obtain a D05 disposition; do not invent a new action or silently treat it as covered by an existing row. |
| AS-WA-09 | D01 operational resolution is not implemented for this producer | The source/tests do not create a durable workload-auth UNKNOWN/hold/quarantine record, trusted incident, notification or operator status-resolution path. Existing local incident/inbox services are not a proven workload-auth creation boundary or external alert channel. | D01 must accept an exact-scope operational design with real ownership/queue/transport and failure-domain evidence before implementation. No parallel queue or direct low-level writes. |
| AS-WA-10 | D04 lifecycle and metadata authority are incomplete | No new attempt/correlation field, credential digest, retention, legal hold, deletion, historical-read or export rule is approved. Existing replay columns are observed implementation, not blanket approval for future records. | D04/D05/Legal and Owner where reserved must decide the exact field purpose/access/lifecycle. Preserve source-record separation and exclude bearer/raw claims. |
| AS-WA-11 | GAP-07 and production composition remain distinct unresolved boundaries | Exact event lookup does not prove full-history completeness. The reviewed PostgreSQL Foundation application path is a bounded service/test composition, not proof of an activated production TIA worker/API factory or live verifier/key custody. | Keep GAP-07 and production/runtime gates open. No production credential/provider activation or deployment inference. |

### 12.3 Positive controls and bounded test evidence

The review recognizes these implemented/tested controls without expanding their meaning:

- The verifier boundary checks verified claims, issuer/audience, time bounds, credential ID and replay uniqueness before resolving the internal identity binding.
- PostgreSQL replay consumption uses an adapter-owned transaction and rejects use while the connection is already in a transaction.
- Success session creation and success audit append are in the same repository transaction in the inspected producer.
- Existing PostgreSQL tests distinguish selected denial append rejection, denial commit-then-lost-ack, success audit rollback, and success commit-then-lost-ack. PR #1754 adds principal/assignment denial commit-ack-loss coverage and its recorded exact-head required checks passed.
- The typed PostgreSQL audit adapter provides reusable receipt and exact-event lookup capabilities, but they are not wired into this producer.

These are bounded source/test facts. They do not establish same-attempt recovery, process-loss recovery, durable quarantine, full-history proof, live production composition or W1 acceptance. No tests were run for this documentation review.

### 12.4 Review disposition and closure conditions

**Disposition: REVIEWED-WITH-BLOCKERS.** The challenge confirms the source-specific D02 draft is directionally necessary and identifies additional source-boundary questions, especially assignment-scope breadth and the unclassified incomplete-context denial path. It does not approve an identity option, event-ID algorithm, immutable field set, typed producer API, transaction topology, retry/recovery policy, incident workflow, retention value or runtime change.

WA-12 remains OPEN FOR CLOSURE until the applicable blockers are resolved and the consolidated source-specific contract is reviewed against the final proposed design and adversarial tests. WA-01–WA-11 retain their existing OPEN/conditional dispositions. A material change to source, identity, transaction or recovery design requires a follow-up challenge.

**Non-authorization:** documentation-only. No application source, tests, schema, API, permissions, credentials, provider, replay/session behavior, audit behavior, incident/quarantine, notification, retention, deployment or production configuration changed or authorized. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.

## 13. Unified attempt-identity and exact-scope contract proposal (WA-01 / WA-02 / WA-04 / WA-07)

**Status:** DESIGN PROPOSAL FOR D02/D04/D05 AND OWNER REVIEW — NO OPTION SELECTED; NO IMPLEMENTATION AUTHORIZED.  
**Evidence baseline:** current-main source inspected at `4ff6037e098066cb88e7411752ecf507cbccf4a2`; current source-specific design worksheet PR #1750 at `08b67ec52dca6b5eff26c7b04b18acc555589609`.  
**Purpose:** consolidate the four attempt-identity options into one provider-neutral contract candidate and close the ambiguity between logical attempt, credential replay, semantic audit event, invocation and session identities.

### 13.1 Decision principles

1. The recovery handle must be known to the trusted caller **before** the first irreversible side effect, including replay-marker consumption.
2. The handle identifies one logical authentication attempt only. It is not a credential, proof of identity, replay exemption, authorization grant, session ID or audit event ID.
3. Credential replay identity remains independently authoritative and one-time. Reusing an attempt handle cannot make a consumed credential reusable.
4. One attempt may produce several semantic events. Attempt ID, invocation ID, credential replay identity, event ID and session ID remain separate typed identities with separate lifecycles.
5. A retry with the same attempt and identical immutable request is a status/recovery operation, not a second authentication attempt. Reuse with changed principal evidence, role, scope, operation or request content is a conflict.
6. No raw credential, signature, token, full claims, provider payload or unbounded exception text is retained in attempt, audit, incident or diagnostic records.
7. The selected design must survive process restart and commit-then-lost-ack at each independently committed boundary. If evidence is incomplete, the result remains UNKNOWN; it is not inferred absent.

### 13.2 Evaluation of the four options

| Option | Before-replay handle | Process/restart recovery | Provider-neutral Foundation callers | D04/linkability exposure | Main unresolved issue |
|---|---|---|---|---|---|
| A — caller-held opaque attempt ID | YES, if mandatory and validated before verifier/replay side effects | Strongest caller-known recovery path; depends on durable binding/status records | YES, as a Foundation contract | Low-to-moderate; depends on retention and reuse domain | Trusted caller must create and preserve a high-entropy idempotency key; caller boundary and collision/reuse controls must be specified |
| B — deterministic opaque identity from verified credential identity | NO, not available until verification reveals the credential identity | Potentially strong after verification | Potentially | Moderate-to-high due to stable correlation; keyed derivation introduces key custody | Does not solve a lost response at the replay-consumption boundary unless an independent lookup key already exists |
| C — server-generated ID persisted with replay consumption | NO, the newly generated ID can itself be lost with the response | Strong only if another pre-existing lookup key exists | YES | Depends on stored mapping and access | Circular lost-ack problem: caller cannot query by an identifier it never received |
| D — existing TIA worker attempt ID | YES only when TIA has durably created it before calling Foundation | Strong for that TIA workflow if worker restart preserves it | NO, not for every Foundation caller | Depends on worker attempt retention and cross-system access | It is a source of Option A's caller-held key for TIA, not a universal Foundation contract |

**Comparative conclusion:** B and C alone do not solve the pre-replay lost-ack problem. D is valuable for TIA but is not a universal Foundation interface. A is the only option that can satisfy the pre-side-effect caller-known-handle requirement across Foundation callers, provided its trust boundary and persistence contract are accepted.

### 13.3 Preferred candidate for review (not selected)

The preferred candidate to take into D02/D04/D05 review is:

- **Foundation contract:** require a caller-supplied, high-entropy opaque `auth_attempt_id` (Option A) before any verifier/replay side effect. Foundation validates its syntax/size and binds it once to a canonical request envelope.
- **TIA adapter:** when the caller is the TIA worker, supply its already durable worker attempt ID (Option D) as the value of `auth_attempt_id`; do not mint a second independent TIA attempt identity. This is an adapter mapping, not permission to make all Foundation callers depend on TIA internals.
- **Credential binding:** after cryptographic verification, bind the attempt to the verified credential identity and resolved principal without persisting bearer material. The exact representation of issuer/subject/credential-ID linkage, whether a keyed pseudonymous reference is needed, key custody and retention remain D04/D05/Architecture-Security decisions. No digest, HMAC, raw JTI or additional column is approved here.
- **Replay:** keep the existing replay identity and one-time consume semantics separate. The replay marker is not the attempt record and does not prove the later audit/session outcome. The contract must explicitly resolve the crash window between replay commit and durable attempt-to-replay binding; no claim of atomicity is made by this proposal.
- **Events:** derive or allocate one stable event identity per semantic action only after D02 accepts an immutable, versioned event-identity mapping. Do not reuse `auth_attempt_id` as an event ID. Distinguish the four current action classes: credential/replay/binding failure, principal denial, assignment denial and authentication success. Any additional incomplete-context denial path identified in §12 must first receive a D05 source-action disposition.
- **Recovery:** status lookup accepts the attempt handle plus an authorized scope and returns only a typed state and minimum non-secret result. It never replays the credential, returns raw claims, reveals CSRF material, or searches broadly by subject. Session recovery, if accepted, must issue a fresh trusted context only after rechecking active binding, principal, role, exact scope, session status/expiry/revocation and current authorization.

This candidate uses A as the portable contract and D as a TIA-specific source of the same caller-known key. It does **not** choose the final identity algorithm, field set, schema, API or transaction topology.

### 13.4 Identity separation and immutable request envelope

The D02 contract should keep these identities distinct:

| Identity | Meaning | Must not be used as |
|---|---|---|
| `auth_attempt_id` | Caller-known handle for one logical authentication attempt, established before side effects | Credential, replay key, event ID or session ID |
| `invocation_id` | One process/API invocation; may change on retry | Stable attempt or semantic event identity |
| Credential replay identity | Existing verified issuer + subject + credential ID tuple used for one-time consumption | Caller recovery handle or authorization |
| `event_id` | Stable identity for one immutable semantic audit action | Attempt ID or transaction ID |
| `session_id` | Identity of a committed authenticated session | Recovery handle unless an approved attempt-to-session mapping exists |
| Transaction/receipt identity | Adapter/transaction-specific commit and acknowledgement evidence | Cross-boundary logical attempt identity |

The canonical request envelope should include only fields D02/D04/D05 approve. Candidate semantic inputs are operation kind, requested role, requested scope, and a versioned caller/tenant namespace. Principal and credential binding are added only after successful verification. Canonicalization, Unicode rules, namespace ownership, field immutability, collision handling and conflict comparison must be specified before implementation. A fingerprint may accelerate comparison but cannot replace full canonical-content equality.

### 13.5 Unified scope contract candidate

Current source evidence shows the assignment predicate requires an exact Group match but treats a null Company or Business on an assignment as a broad match. The `Scope` dataclass permits optional Company and Business IDs and performs no organizational hierarchy validation itself. This is not enough evidence to infer that broad assignments are intended inheritance grants.

The candidate contract is:

1. Treat scope as a structured tuple `(group_id, company_id, business_id)`, never a parsed string or inferred ancestry.
2. Resolve every supplied identifier against the authoritative Group → Company → Business relationship before authorization. Reject unknown, inactive, mismatched or cross-parent combinations.
3. Define whether a request is Group-wide, Company-wide or Business-specific explicitly. Do not silently interpret `None` as wildcard.
4. An assignment with a null descendant may authorize descendants only if the authoritative D05 policy explicitly defines that grant mode, its source, actor, approval and audit semantics. Otherwise require exact tuple equality.
5. A Business-specific assignment must not authorize a sibling Business, a different Company or a different Group. A Company-wide grant must not be inferred from a Business-scoped assignment.
6. The decision must record the exact requested scope and the exact grant scope separately, using only D05-approved provenance fields. The policy must define whether a descendant authorization is an explicit inheritance decision or a direct exact match.
7. Missing hierarchy records, ambiguous parentage, unavailable scope evidence or inconsistent tuples fail closed and produce a typed authorization result; they must not be converted into a broader match.

**Open D05/Owner question:** is a null Company/Business assignment an intentional ancestor-level grant, or merely an incomplete/legacy record? Until that question is answered with authoritative domain evidence and adversarial tests, the current broad-match behavior must not be treated as approved inheritance.

### 13.6 Required state and transaction contract questions

The preferred candidate is not implementable until D02 resolves the following boundaries:

- How does the caller create and durably retain `auth_attempt_id` before the first call?
- Which durable source first binds the attempt ID to the immutable request envelope?
- What happens if attempt registration commits but acknowledgement is lost?
- What happens if replay consumption commits before the attempt-to-replay binding commits?
- Can replay consumption and attempt binding share one transaction without violating current adapter ownership, or must the protocol use a typed recoverable intermediate state?
- Which source is authoritative for attempt status, event receipt and session reference? How are disagreement and stale replicas represented as UNKNOWN?
- How does exact same-attempt lookup distinguish FOUND_EXACT, FOUND_CONFLICT, NOT_FOUND_COMPLETE and UNKNOWN_INCOMPLETE?
- What independent evidence proves NOT_FOUND_COMPLETE for this attempt source, without confusing it with GAP-07 complete-history enumeration?
- How does success-session recovery avoid returning the original CSRF secret while still allowing a safe fresh context?
- Which D01 owner/queue/transport resolves long-lived UNKNOWN, and what happens if that channel itself is unavailable?
- Which D04/D05 fields, access purposes, retention, legal-hold, deletion and history-read/export permissions are accepted?

No transaction ordering or atomicity claim is selected in this section. In particular, Option A solves caller knowledge of the handle; it does not by itself solve durable state registration, replay binding or multi-store atomicity.

### 13.7 Minimum adversarial acceptance suite for the candidate

Before any source integration, tests must cover at least:

1. Missing, malformed, low-entropy or unauthorized attempt handle is rejected before verifier/replay invocation.
2. Same attempt + same canonical request is recognized as the same logical attempt after process restart.
3. Same attempt + changed role, scope, operation, namespace or credential binding is a conflict; no overwrite.
4. Two concurrent invocations with the same attempt cannot create two replay consumptions, semantic events or sessions.
5. Attempt-registration commit with lost acknowledgement is recovered by the caller-known handle.
6. Replay commit with lost acknowledgement is resolved without credential replay or replacement attempt.
7. Process loss between replay consumption and attempt-to-replay binding yields a typed recoverable state, never inferred success/absence.
8. Each denial action and success has its own stable event ID and immutable full-content comparison.
9. Typed append receipt and exact primary read-back are exercised through the actual workload-auth producer, not only adapter unit tests.
10. Caller-owned transaction returns STAGED only; outer transaction owner resolves final COMMITTED/REJECTED/UNKNOWN.
11. Incomplete, stale, filtered or replica-only lookup returns UNKNOWN_INCOMPLETE, not NOT_FOUND_COMPLETE.
12. Session+success-audit commit with lost acknowledgement is resolved by the same attempt handle without returning the old CSRF secret.
13. Revoked principal, changed binding, removed assignment, changed role/scope, expired session or revoked session blocks recovery.
14. Group/Company/Business tests cover exact matches, permitted explicit ancestor grants, sibling rejection, mismatched parentage, missing hierarchy and null/legacy assignment fields.
15. The additional incomplete-context denial path in §12 receives an explicit D05 action disposition and matching tests.
16. No raw credential, bearer token, signature, full claims, unbounded exception or unapproved digest appears in persisted records, logs or operator output.
17. D01 UNKNOWN hold/incident creation, operator resolution and failed notification transport are tested only after the actual owner/queue/transport contract is accepted.

### 13.8 Decision request and current disposition

| Decision owner | Exact question | Current status |
|---|---|---|
| D02 | Accept caller-known opaque attempt handle as the preferred candidate, and define immutable request, replay binding, event IDs, transaction and receipt/read-back semantics | PROPOSED — OPEN |
| D04 | Approve or reject each proposed linkage field, purpose, sensitivity, access, retention, legal hold, deletion, recovery and history/export behavior | OPEN — NO FIELD APPROVED |
| D05 | Decide exact Group/Company/Business grant semantics, null-descendant behavior, actor/resource/scope mapping and additional denial action census | OPEN |
| D01 | Define trusted UNKNOWN hold, operational owner/queue, resolution evidence and alert/transport failure behavior | OPEN |
| Architecture/Security | Re-review the final source-specific contract, threat model, transaction/failure domains, key custody, replay and recovery controls | REVIEWED-WITH-BLOCKERS; FOLLOW-UP REQUIRED |
| Owner | Resolve reserved policy choices and formally accept the applicable W1 gate after evidence is complete | NOT SUBMITTED / OPEN |

**Disposition:** Option A with a TIA-specific Option D adapter is the preferred design candidate for review, not an accepted decision. No Option A/B/C/D has been selected. WA-01/02/04/07 remain OPEN pending the listed decisions and proof. WA-12 remains REVIEWED-WITH-BLOCKERS / OPEN FOR CLOSURE. WA-13 remains prepared for internal technical review, not accepted.

**Non-authorization:** documentation-only. No source, test, schema, API, permissions, credential, provider, replay/session, audit, incident/quarantine, notification, retention, runtime, deployment or production behavior changed or authorized. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.


## 14. Attempt/replay/outcome transaction state machine

**Status:** SOURCE-RECONCILED TRANSACTION DESIGN OPTIONS FOR D02 / D04 / D05 / D01 REVIEW — NOT SELECTED; NO IMPLEMENTATION AUTHORIZED.  
**Evidence baseline:** current main source fetched during this review; PR #1756 documentation branch at 0ccb404855548d72eec5f571a644531cd7114242.

### 14.1 Current transaction topology (observed)

The inspected PostgreSQL path has three distinct write boundaries:

1. **Replay consumption:** PostgreSQLWorkloadCredentialReplayStore.consume() rejects a non-idle connection, deletes expired replay rows and inserts the issuer/subject/credential-ID tuple inside its own connection.transaction(). It commits before returning true; a duplicate key returns false. The current table has no attempt handle, outcome state or receipt mapping.
2. **Denial audit:** after WorkloadIdentityBoundary.authenticate() returns or raises, FoundationApplication.authenticate_virtual_agent() emits the relevant denial through _append_audit_in_transaction(), which opens a separate repository transaction and calls legacy append_audit(). The intended AccessDeniedError is raised only after that helper returns. An audit failure or lost commit acknowledgement can replace the intended denial at the call boundary.
3. **Success session + audit:** the producer creates the session and appends the success audit event inside one repository.transaction(). The transaction can commit while its acknowledgement is lost; the caller then receives an exception and never receives the in-memory context/session handle. A blind retry is rejected by the already-committed replay marker.

The workforce repository, audit store, identity session/binding stores and replay adapter are composed over a PostgreSQL connection in the inspected test setup. However, the replay adapter explicitly owns its own commit boundary and requires the connection to be idle. Sharing a connection object is therefore not evidence of one shared unit of work. The current producer also calls legacy append_audit(), not the typed receipt/read-back API.

### 14.2 Boundary-by-boundary failure map

| Boundary | Current durable effect | Lost-ack / crash ambiguity | Safe current interpretation |
|---|---|---|---|
| Caller creates logical attempt | No Foundation attempt record or required caller handle in the current method signature | Caller may not possess a stable key recognized by Foundation | No same-attempt recovery contract exists |
| Credential verification / binding | Verification and binding resolution occur before replay consume; verifier claims are not an attempt record | Process loss leaves no Foundation attempt status | No persistent attempt evidence |
| Replay consume | Unique replay row commits independently | Commit may succeed while acknowledgement is lost; no attempt-to-replay mapping or exact attempt lookup | Do not retry the credential; outcome unresolved |
| Principal / assignment decision | Reads occur after replay commit | Process loss can leave consumed replay with no denial event or session | Consumed replay proves neither denial classification nor session outcome |
| Denial audit | Audit append commits in its own repository transaction | Commit-then-lost-ack can leave durable denial while caller sees an exception; append rejection leaves replay consumed without denial event | Preserve UNKNOWN |
| Success session + event | Session and success event commit together in repository transaction | Commit-then-lost-ack leaves durable session/event but caller receives no context | UNKNOWN to caller; resume_session(session_id) cannot help when caller never received session ID |
| Retry after replay commit | Replay guard rejects credential | Does not reveal whether original attempt ended in denial, success, or incomplete processing | Replay rejection is not recovery |

### 14.3 Candidate durable attempt state machine

This is a contract candidate, not existing schema or code:

| State | Meaning | Permitted next action |
|---|---|---|
| REGISTERED | Caller-known attempt ID is bound to immutable request envelope; no credential side effect confirmed | Start or resume same attempt only |
| VERIFYING | One invocation owns/leases processing; no replay outcome claimed | Continue under bounded lease/fencing; expired lease requires exact inspection |
| VERIFICATION_REJECTED | Verification failed and source action is durably recorded | Return mapped denial; no replay consume implied |
| REPLAY_CONSUMED | Replay uniqueness decision is durably bound to this attempt | Never submit same credential as a new attempt; continue same attempt or hold |
| PRINCIPAL_REJECTED | Verified principal failed accepted workforce/virtual-agent rule and semantic event is durable | Return mapped denial |
| ASSIGNMENT_REJECTED | Principal passed but exact D05 role/scope authorization failed and semantic event is durable | Return mapped denial |
| SUCCEEDED | Session reference and success event are durably committed and bound to attempt | Return/reconstruct only a fresh context after current authorization checks |
| REJECTED | Terminal non-success result is durable with accepted source-action classification | Return stable denial result |
| UNKNOWN | A write or acknowledgement boundary cannot be authoritatively resolved | Hold same attempt; no blind replay, replacement attempt or automatic release |
| CONFLICT | Same attempt ID was presented with different immutable request content or identity binding | Reject and preserve evidence; no overwrite |

D02 must define concurrency ownership, lease expiry, fencing, terminality and whether intermediate states are externally observable. UNKNOWN is not a terminal business denial; it is a persistence-certainty status. An authoritative exact read may later resolve it.

### 14.4 Transaction topology options

**Option T1 — one authoritative PostgreSQL unit of work (preferred for feasibility review, not selected).**

Subject to Architecture/Security and adapter-owner confirmation, adapt replay consumption to join an explicitly caller-owned transaction rather than requiring an idle connection and committing independently. On one authoritative connection, the outer owner could atomically coordinate attempt record, replay uniqueness row, semantic audit event and (on success) session row. The outer owner alone commits and resolves the final result. The audit adapter's existing rule remains: caller-owned writes can report only STAGED; only the outer owner may report final COMMITTED, REJECTED or UNKNOWN.

This can eliminate the current replay-to-attempt binding gap only if all required records participate in the same database transaction and no adapter silently commits. It still needs a caller-known attempt ID, unique immutable request binding, replay uniqueness, durable attempt-to-replay relationship, authoritative exact lookup after commit-ack loss, same-transaction denial event and success session/event writes, concurrency serialization, and a defined recovery-read outage result.

The existing replay adapter does not meet T1 today. This changes its transaction contract and requires adapter-specific design, tests and review. No claim is made that all production deployments use one database, connection or transaction manager.

**Option T2 — multiple durable transactions with explicit recoverable hand-offs (not preferred unless T1 is unavailable).**

If replay and attempt/outcome records cannot share one unit of work, every boundary needs a durable, queryable hand-off with a stable identity known before the boundary. A commit-then-lost-ack at any step must be resolved by exact lookup against the authoritative source before proceeding. The design must cover attempt registration ack loss, replay commit ack loss, crash after replay commit but before attempt-to-replay binding, denial-event ack loss, success session/event ack loss, and disagreement or unavailability between stores.

A separately committed replay marker followed by later attempt binding has an unavoidable crash window unless the replay source itself stores a stable attempt reference or a proven atomic coordinator exists. Adding such a reference is a D04 data-minimization/retention decision and a schema change requiring approval. If no exact recovery witness exists, state remains UNKNOWN; do not infer NOT_FOUND_COMPLETE from a filtered event list or stale replica.

### 14.5 Exact lookup and result semantics

The attempt-status port should be keyed by caller-known attempt handle and authorized namespace/scope, not broad subject search:

- FOUND_EXACT: authoritative attempt record and immutable request envelope match; return typed state and minimum permitted result.
- FOUND_CONFLICT: handle exists but immutable request, role, scope, namespace or approved credential binding differs; do not mutate original attempt.
- NOT_FOUND_COMPLETE: only when authoritative attempt store proves a complete primary lookup for this handle and contract establishes no prior committed attempt. This is attempt-store completeness, not GAP-07 complete audit-history enumeration.
- UNKNOWN_INCOMPLETE: timeout, connection failure, stale/replica-only read, partial index, unavailable source, uncertain transaction outcome or insufficient proof. Preserve UNKNOWN and hold.

A replay-row lookup by issuer/subject/credential ID is not attempt-status lookup. Nor is list_audit_events() with resource filters proof of absence. Existing audit exact-event lookup concerns one known event ID; it does not establish complete-history enumeration or an attempt-to-event relationship.

### 14.6 Required recovery behavior by failure point

1. **Attempt registration acknowledgement lost:** query by the already caller-known handle. Exact record resumes; conflict rejects; authoritative complete absence may permit registration with the same handle; incomplete lookup remains UNKNOWN.
2. **Replay commit acknowledgement lost:** query same attempt state and authoritative replay/attempt binding. Never resubmit credential until source proves prior transaction did not consume it. Without proof, hold UNKNOWN.
3. **Crash between replay and binding:** T1 makes the writes atomic. Under T2, replay source must carry an approved stable attempt reference or a recovery coordinator must prove binding; otherwise UNKNOWN is mandatory.
4. **Denial audit rejected before commit:** do not claim a fully recorded terminal denial. Preserve primary authentication/authorization reason separately from audit sink failure, but only after D01/D02 define durable hold/incident channel and error precedence. Do not invent a queue or write to unrelated Business incident tables.
5. **Denial event commit acknowledgement lost:** exact lookup using preallocated stable event ID and same immutable content can resolve only if producer uses typed append/read-back. Until then, caller outcome remains UNKNOWN.
6. **Success session + event commit acknowledgement lost:** resolve by attempt handle and stable event/session mapping. Never require caller to guess session ID; never return old CSRF secret. A fresh context requires current binding, virtual-agent status, role, exact scope, session state/expiry/revocation and current authorization checks.
7. **Recovery source unavailable or evidence conflicts:** retain UNKNOWN/CONFLICT and use only the D01-approved operational path. No blind retry, automatic quarantine release or replacement attempt.

### 14.7 Cross-department decisions still required

| Owner | Required decision before implementation |
|---|---|
| D02 | Select T1 or fully specified T2; define attempt states, transaction owner, idempotency/concurrency, event IDs, receipts, exact lookup completeness and commit-ack-loss semantics |
| D04 | Approve minimum persisted attempt/replay linkage fields, purpose, sensitivity, authorized readers, retention, legal hold, deletion, recovery-source retention and export rules |
| D05 | Classify every source action (including incomplete-context path in §12); approve actor/resource/scope fields and exact Group/Company/Business grant semantics |
| D01 | Name real UNKNOWN hold/incident owner, queue, resolution authority, alert transport, failure handling and release evidence; define behavior when channel unavailable |
| Architecture/Security | Review caller-supplied attempt-handle trust boundary, entropy/reuse/collision controls, transaction topology, failure domains, replay, recovery authorization and operational threat model |
| Owner | Accept reserved policy choices and W1 gate after evidence and reviews complete |

### 14.8 Minimum additional conformance tests

1. Caller-known handle survives process restart and is scoped so one tenant/caller cannot read another attempt.
2. Concurrent calls with same handle serialize to one logical outcome; changed immutable request returns CONFLICT.
3. Attempt registration commit-ack loss resolves by exact primary lookup.
4. Under T1, replay consume, attempt binding and outcome/event/session writes commit or roll back as one unit; injected failure at every write boundary proves no partial state.
5. Under T2, every independently committed boundary has exact stable lookup and crash test, including replay-to-binding gap.
6. Replay commit-ack loss never results in credential resubmission or a second logical attempt.
7. Denial-audit failure preserves primary decision classification while reporting persistence/hold state under accepted D01 contract.
8. Denial and success receipts are obtained through actual workload-auth producer; STAGED is not surfaced as final COMMITTED.
9. Success session/event commit-ack loss recovers same logical outcome without exposing prior CSRF material.
10. Unavailable, stale, filtered, conflicting or incomplete lookup remains UNKNOWN/CONFLICT; only proven authoritative complete lookup produces NOT_FOUND_COMPLETE.
11. Process termination is injected after each durable boundary, not only simulated by raising after a Python context manager exits.
12. Tests verify no unapproved credential identifier, raw claim, digest, correlation key or linkage field is persisted or emitted.

### 14.9 Disposition

**Finding:** current implementation has independently committed replay and audit/session boundaries, no required caller-known attempt handle, no durable attempt state machine, and no attempt-to-replay/session recovery mapping. Existing tests characterize selected denial and success commit-ack-loss outcomes but do not implement recovery.

**Candidate direction:** evaluate T1 first because inspected adapters share a connection in PostgreSQL test composition, but do not treat that as proof of current atomicity or production topology. If T1 is rejected, T2 must close every independent-commit crash window with an approved durable hand-off. No design may leave the replay-to-binding gap and still claim recoverability.

**Disposition:** WA-01 and WA-04 remain OPEN. WA-02/WA-07 remain OPEN as in §13. WA-12 remains REVIEWED-WITH-BLOCKERS / OPEN FOR CLOSURE. WA-13 remains PREPARED FOR INTERNAL TECHNICAL REVIEW — NOT ACCEPTED. D02/D04/D05/D01 and Architecture/Security decisions remain outstanding.

**Non-authorization:** documentation-only. No source, tests, schema, API, permissions, credentials, provider, replay/session/audit behavior, incident/quarantine, notification, retention, runtime, deployment or production behavior changed or authorized. No tests run for this documentation update. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.


## 15. Reconciliation with the accepted replay transaction boundary

**Status:** CORRECTIVE SOURCE RECONCILIATION — supersedes the §14 characterization of T1 as the preferred feasibility direction. No implementation selected or authorized.

### 15.1 Controlling existing contract

The repository already records a deliberate, tested transaction contract for both reference SQLite and PostgreSQL Foundation workload replay:

- `SQLiteWorkloadCredentialReplayStore` schema initialization participates in a caller-owned schema transaction, but each `consume()` requires an idle connection and owns its cleanup + unique-insert commit/rollback.
- `PostgreSQLWorkloadCredentialReplayStore` has the same consume ownership: it rejects a non-idle connection, then commits cleanup + replay insertion in its own `connection.transaction()`.
- `FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md` explicitly lists this adapter as a counterexample that must remain unchanged and says to preserve its independent consume commit boundary.
- The current-main DB2-L reconciliation states: replay consumption is deliberately separate and must not be flattened into one transaction with binding/assignment validation and session+audit creation.
- The current-main W1 GAP-06/GAP-07 review repeats that same ordering and distinguishes the replay marker from later session/audit writes.

This is stronger than a local implementation detail. It is a current project contract supported by adapter tests and repeated governing reconciliation records. §14's T1 wording was therefore too permissive: it presented a single-UoW rewrite as the preferred feasibility path without first reopening that accepted boundary.

### 15.2 Corrected T1 disposition

**T1 — merge replay consumption into the authentication UoW — NOT ELIGIBLE UNDER THE CURRENT CONTRACT.**

It is not a routine adapter refactor and must not be treated as the default solution. It would:
- change the explicit idle-connection / adapter-owned consume contract;
- alter the accepted replay-before-binding/assignment/session ordering;
- invalidate or require deliberate replacement of existing transaction-ownership tests;
- require coordinated SQLite reference and PostgreSQL adapter decisions, not just a PostgreSQL change;
- reopen the Foundation cross-store persistence decision and Architecture/Security review.

T1 may be reconsidered only if the Owner explicitly reopens the controlling transaction-boundary decision and the relevant Foundation/Architecture authorities accept a replacement contract. Until then, preserve the independent replay commit. No source or test change is authorized by §14.

### 15.3 Revised design space while preserving replay independence

The design problem is not “make every operation one transaction.” It is “make each independently committed boundary recoverable by a caller-known stable attempt identity, without blind credential replay.”

The only candidate worth carrying forward under the existing boundary is a **T2 hand-off protocol**, still unselected and subject to D02/D04/D05/D01/Architecture/Security review:

1. **Attempt registration:** create a caller-known opaque attempt handle and bind it to an immutable, minimized request envelope before credential side effects. Registration has its own commit/ack-loss lookup contract.
2. **Replay consume:** preserve the replay adapter's independent transaction. To resolve its commit-ack loss by attempt, the replay commit needs an approved, stable attempt reference stored atomically with the replay key (or an equally strong binding written in the exact same replay transaction). A later best-effort write to another table is not sufficient.
3. **Post-replay decision:** principal/assignment checks remain after replay consumption as today. A crash after replay commit but before a decision must be discoverable as an incomplete attempt, not mistaken for a denial or success.
4. **Denial outcome:** the denial event and the attempt's terminal denial classification should be committed under one explicitly owned outcome UoW where the source topology permits. A failure before that commit leaves the attempt unresolved/held; D01 must define the real hold path and error precedence.
5. **Success outcome:** the session, success event and attempt's success/session reference should commit in one explicitly owned outcome UoW where the source topology permits. Lost acknowledgement is resolved by attempt handle; do not require the caller to know a session ID it never received.
6. **Recovery:** a same-attempt status read uses the authoritative attempt source and replay binding, then revalidates current identity, role, exact scope, binding, session and authorization before issuing any fresh context. It never returns prior CSRF material.

This candidate does **not** claim a distributed transaction. If attempt, replay, session and audit records do not share a proven transaction domain, every independently committed transition needs a stable hand-off and exact authoritative read-back. Any uncloseable gap remains UNKNOWN.

### 15.4 Data and compatibility consequences

A replay-to-attempt reference is not currently present in the four-column replay table. Adding it, introducing a companion binding table, or persisting any deterministic/pseudonymous credential correlation value is a D04-governed data-model decision, not an implied implementation detail.

Before such a field can be considered, D04 must decide:
- the minimum value needed to bind one replay consume to one attempt;
- whether the handle itself is opaque, caller-generated, namespace-scoped and non-secret;
- whether the replay record should store the handle or a separate reference;
- authorized read paths and cross-tenant non-disclosure;
- retention/expiry alignment between replay markers and attempt recovery;
- deletion, legal hold, backup/restore and incident evidence obligations;
- whether the same design is acceptable in both SQLite reference and PostgreSQL adapters.

No raw credential, token, JTI, claims payload, digest, HMAC or deterministic derivation is approved by this section.

### 15.5 Corrected transaction-ownership facts

The current PostgreSQL identity-binding adapter now closes its standalone read transaction: `get()` wraps its SELECT in `connection.transaction()` when the connection is idle, while participating without taking ownership inside an existing UoW. Therefore the earlier implicit-SELECT transaction hazard recorded in historical review evidence must not be repeated as a current-main defect.

This does not make replay part of the session/audit UoW. The replay adapter still requires an idle connection and commits independently. The session+success-audit write is still grouped in the repository UoW, while the exact outer commit owner must be verified from the actual composition/caller for each deployment; test composition alone does not establish production ownership.

### 15.6 Required amendments to §14 interpretation

Read §14 with these corrections:

- §14.4 T1 is a rejected-by-current-contract option, not the preferred feasibility path. Reopening it requires explicit Owner and Architecture/F​​oundation decision.
- §14.4 T2 is the only candidate family consistent with the current replay boundary, but it is incomplete until the replay commit contains an approved same-transaction attempt binding and every later outcome boundary has exact recovery.
- “Same authoritative PostgreSQL connection” is not sufficient evidence of atomicity; transaction owner and adapter commit semantics govern.
- The same independent replay contract exists in SQLite reference and PostgreSQL adapters. Any future change must reconcile both and their conformance tests.
- No new status, field, table, event identity, credential correlation, recovery API, incident queue, permission or retention behavior is selected.

### 15.7 Disposition

**Corrected finding:** the current project contract intentionally keeps replay consumption in its own adapter-owned commit boundary. The attempt-recovery design must bridge that boundary; it must not erase it by assumption.

**Next decision request:** D02 should specify the exact T2 attempt-to-replay binding and recovery protocol while preserving the independent consume commit. D04 must approve the minimum linkage and lifecycle. D05 must finalize source action/actor/scope semantics. D01 must define UNKNOWN hold and release authority. Architecture/Security must review the revised protocol. Owner approval is required for any reopening of the replay transaction contract.

**Disposition:** WA-01 and WA-04 remain OPEN. WA-02/WA-07 remain OPEN. WA-12 remains REVIEWED-WITH-BLOCKERS / OPEN FOR CLOSURE. WA-13 remains PREPARED, NOT ACCEPTED. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.

**Non-authorization:** documentation-only. No source, tests, schema, API, permissions, credentials, replay/session/audit behavior, incident/quarantine, notification, retention, runtime, deployment or production behavior changed or authorized. No tests run for this documentation update.


## 16. T2 replay-to-attempt binding alternatives and expiry constraints

**Status:** D02/D04 OPTION ANALYSIS — NO DATA MODEL OR IMPLEMENTATION SELECTED.

### 16.1 Required invariant

For a replay consume whose COMMIT acknowledgement is lost, a caller that already knows the opaque attempt handle must be able to query the authoritative replay source and distinguish:
- this exact attempt durably consumed this replay identity;
- this replay identity was already consumed by another attempt;
- the attempt is authoritatively known not to have consumed it;
- the source cannot prove any of the above.

The attempt reference and replay uniqueness decision must be written in the same replay transaction. A later update to an attempt table cannot close the crash window between replay COMMIT and that later update.

### 16.2 Storage alternatives

| Option | Atomic binding mechanism | Benefits | Material constraints |
|---|---|---|---|
| R1 — add opaque attempt reference to replay row | Add an approved attempt-reference column to \`workload_credential_replays\`; insert replay key + reference in the same adapter-owned transaction | One row is the replay decision and its attempt binding; direct exact lookup by attempt reference | Changes the four-column table contract; needs SQLite compatibility/migration design, PostgreSQL checksummed migration, D04 approval, retention/expiry policy, unique-attempt semantics and migration/backfill treatment for existing rows |
| R2 — companion binding table | Insert replay row and \`(attempt_id, replay_key)\` binding row in the same adapter-owned transaction | Keeps replay uniqueness table shape conceptually separate; explicit relationship can have its own constraints | Two tables must always be written/cleaned atomically in the same transaction; constraints and cleanup must prevent orphan/multiple bindings; still a schema and D04 decision |
| R3 — external attempt coordinator / later binding | Commit replay first, then write attempt mapping elsewhere | Superficially avoids changing replay schema | **Rejected as insufficient** unless a proven atomic coordinator spans both commits. A crash/lost acknowledgement between commits leaves the exact gap §14/§15 identify; no later best-effort write repairs it |
| R4 — derive attempt identity from credential identity | Compute a stable key from issuer/subject/credential ID | Avoids explicit caller-provided replay link | Does not provide a caller-known handle before verification/replay; creates deterministic credential correlation and key/retention risks; not approved by D04 and does not satisfy §13's pre-side-effect handle requirement |

R1 and R2 are both viable *shapes for review*, not selected recommendations. R3 is not a recovery protocol. R4 is inconsistent with the pre-verification attempt-handle requirement and remains outside approval.

### 16.3 Expiry and completeness

The current replay adapter deletes expired replay markers during a later consume. That behavior is valid for replay prevention, but it creates a strict recovery constraint if replay rows also become the only attempt-to-replay witness:

- An unresolved attempt must not lose its replay binding merely because the credential replay TTL elapsed.
- The replay anti-reuse retention window and the attempt/recovery evidence retention window serve different purposes and must not be conflated.
- If a compact binding is retained after replay expiry, D04 must approve its minimum fields, retention, deletion, legal hold, access and backup/restore behavior.
- If no binding is retained, the attempt ledger must preserve enough approved evidence to resolve the outcome without reconstructing it from an expired replay row.
- Absence from the replay table after expiry is **not** proof that the attempt never consumed the credential. It cannot yield NOT_FOUND_COMPLETE.
- Expiry cleanup must not delete a replay row while its attempt remains UNKNOWN or while an approved recovery/hold obligation is active.

This means the existing \`expires_at\` replay-marker semantics cannot automatically be reused as the attempt-status retention policy.

### 16.4 Proposed logical replay result (contract shape only)

A future attempt-aware replay port may need a typed result rather than the current boolean:

- \`CONSUMED_BY_THIS_ATTEMPT\`: exact replay key is bound to this attempt; continue status resolution without re-submitting the credential.
- \`ALREADY_CONSUMED_OTHER_ATTEMPT\`: replay key belongs to a different attempt; reject without disclosing the other attempt handle.
- \`NOT_CONSUMED_COMPLETE\`: authoritative primary proves no committed replay decision for this attempt/replay key and retention guarantees make absence meaningful.
- \`UNKNOWN_INCOMPLETE\`: source unavailable, transaction acknowledgement uncertain, stale/incomplete lookup, expired evidence or binding conflict.

This is not a proposal to expose issuer/subject/credential identifiers to callers. The public status surface should accept the attempt handle and authorized namespace only. The replay adapter may compare its protected internal replay key without returning it.

### 16.5 Concurrency and lifecycle rules requiring D02

1. One attempt handle is immutable and bound to one canonical request envelope; changed role/scope/namespace or request content returns CONFLICT.
2. One attempt may bind at most one credential replay decision unless D02 explicitly defines a multi-credential attempt model.
3. One replay key can be consumed by at most one attempt.
4. Concurrent same-attempt calls must serialize; they must not both proceed to create sessions or emit duplicate semantic outcomes.
5. A different attempt presenting an already-consumed replay key receives a generic denial; no cross-attempt existence oracle is exposed.
6. A process restart resumes by attempt handle and exact state lookup, never by blind credential retry.
7. Event IDs for denial/success are stable per semantic action and allocated before their append attempt; attempt ID is not reused as event ID.
8. Session recovery returns only a newly authorized context; it never reconstructs or returns the original CSRF secret.
9. A hold cannot be released by TTL expiry, missing row, replay rejection, or operator convenience. Release evidence and authority belong to D01.
10. Attempt and replay cleanup must be coordinated with unresolved-state retention, restore ordering and legal hold.

### 16.6 Decision owners

- **D02:** select the replay-binding contract shape, uniqueness rules, typed outcomes, concurrency/fencing and exact completeness semantics.
- **D04:** decide whether R1 or R2 is acceptable; define field minimization, sensitivity, readers, retention/expiry, legal hold, deletion, backup/restore and evidence preservation. No digest/HMAC/derived credential key is implied.
- **D05:** approve the source-action actor/resource/scope envelope separately from replay linkage; attempt correlation does not establish witness policy.
- **D01:** define the operational UNKNOWN hold and release process, including unavailable hold channel behavior. A typed database status alone is not an operational incident workflow.
- **Architecture/Security:** review cross-tenant attempt-handle isolation, enumeration resistance, entropy, replay-conflict disclosure, concurrency, failure-domain and recovery-read threats.
- **Owner:** approve any new schema/retention/transaction contract reserved to Owner.

### 16.7 Disposition

R1/R2 remain unselected. R3 does not close the replay-to-binding crash window. R4 does not satisfy pre-side-effect caller identity and raises unapproved correlation concerns. Expired replay absence is not authoritative attempt absence. The T2 design remains incomplete until D02 selects a same-transaction binding shape, D04 approves its lifecycle, and tests prove commit-ack loss, process restart, expiry, concurrency, cross-attempt conflict and authoritative lookup completeness for both SQLite reference and PostgreSQL adapters.

No schema, migration, API, credential linkage, retention, replay behavior, tests or runtime change is authorized. WA-01/WA-04 and W1 remain OPEN.


## 21. B0 source reconciliation — existing TIA worker attempt identity

**Question:** Can the existing TIA worker task-attempt identity serve as the B0 workload-auth attempt handle without adding a second attempt registry?

### 21.1 Source facts on current `main`

The current TIA task subsystem already creates a durable attempt identity for policy-bound worker claims:

1. `AgentTaskStore.claim()` creates a fresh `attempt_id` while holding the task-store claim transaction, writes it to `tia_agent_tasks.last_attempt_id`, appends the `claimed` attempt event, commits, and returns it in `AgentTaskLease` (SQLite `src/tia/agents/task_store.py:537-701`). The PostgreSQL implementation follows the same shape: it creates the token/attempt pair, updates `last_attempt_id`, appends the event and returns the lease from its transaction (`src/tia/agents/postgres_task_store.py:191-343`).
2. The task store exposes `get(task_id)`, `is_attempt_current(task_id, worker_id, attempt_id, fencing_generation)` and bounded `list_attempt_events(task_id, attempt_id, limit)`. The attempt-event stream includes claim and lifecycle events; the SQLite reference schema prevents event UPDATE/DELETE. The task row retains only the latest `last_attempt_id`; history is separate.
3. `TIAAgentWorker` passes `lease.worker_id`, `lease.attempt_id` and the fencing generation into `AgentExecutionService.execute()` (`src/tia/agents/worker.py:187-190`). The execution service performs worker-specific authorization before constructing `AgentExecutionContext` (`src/tia/agents/execution.py:86-160`).
4. The current worker authorizer receives only `task`, `role` and `worker_id`; it obtains the worker credential and calls `FoundationApplication.authenticate_virtual_agent(credential, role_id, scope)`. Neither the worker `attempt_id` nor the fencing generation is passed through this call today (`src/tia/agents/foundation_authorizer.py:78-134`; Foundation API in `src/group_foundation/application.py`).
5. PostgreSQL's task claim transaction and the task attempt-history stream are durable database records, but the current public task-store API does not define a typed, caller-correlated claim receipt or exact reconciliation operation for a claim whose COMMIT acknowledgement was lost.

### 21.2 B0 conclusion

The existing worker `attempt_id` is a **credible source for a B0 candidate handle after a lease has been successfully returned to the worker**. It is generated and committed before worker-specific Foundation authentication starts, and it already flows through the TIA execution path. This is stronger than inventing an unrelated per-authentication UUID and avoids proposing a parallel task-attempt registry for the normal worker path.

It is **not yet a complete B0 recovery contract**:

- The ID is generated inside `claim()`, not supplied by a caller before the claim transaction. If claim COMMIT succeeds but its acknowledgement/response is lost, the caller may know the task ID but not which newly generated attempt ID or claim token belongs to its invocation.
- `last_attempt_id` is mutable on a later claim. Attempt history preserves prior IDs, but `list_attempt_events` is a bounded history reader, not a typed exact-claim reconciliation contract; a task ID alone does not safely identify one concurrent claimant's lost response.
- A later lease expiry/reclaim creates a new attempt and increments the fencing generation. The earlier attempt becomes stale; its ID must not be silently rebound to the new lease or used to authorize a delayed Foundation outcome.
- Existing `authenticate_virtual_agent()` has no attempt parameter, no attempt-aware session/audit association and no same-attempt session recovery. Merely threading `attempt_id` into the authorizer would not solve stable semantic event identity, replay binding, transaction ownership or success-session commit-ack recovery.
- The task attempt history is an execution lifecycle stream, not a substitute for D02 exact-event lookup, GAP-07 complete-history/witness proof, or D01 UNKNOWN hold/release operations.

### 21.3 Candidate boundary for review — not selected

Carry the existing `AgentTaskLease.attempt_id` as the **candidate** workload-auth attempt handle only for policy-bound worker execution where the lease has been durably returned. Keep task ID, attempt ID, worker ID, fencing generation, credential replay identity, semantic audit event ID, Foundation session ID and transaction receipt distinct.

For the lost-claim-ack window, D02 must decide whether the task store can expose a caller-correlated claim intent/receipt using an already-governed task identity, or whether the caller must treat an unacknowledged claim as UNKNOWN until an authoritative task-store reconciliation resolves it. Do not infer the correct attempt from “latest attempt” under concurrency, do not reuse the task idempotency key as an auth attempt ID without D02/D04 approval, and do not mint a replacement auth attempt after an ambiguous claim.

If the existing task-attempt stream is reused, D02 must define the exact binding from task + attempt + worker + fencing generation to the auth envelope and its terminal status; D04 must approve the minimum retained linkage and lifecycle; D05 must approve actor/resource/scope semantics; D01 must define operational UNKNOWN handling; Architecture/Security must review concurrency, cross-namespace disclosure, lease expiry, restore and authoritative read semantics.

### 21.4 Required proof before implementation

- Claim COMMIT acknowledgement loss, response loss and process restart, including two concurrent workers claiming the same task.
- Exact reconciliation of the same claim without returning a claim token or disclosing another worker's attempt.
- Lease expiry/reclaim while Foundation authentication or its audit transaction is unresolved; stale attempt must not complete or create a session.
- End-to-end propagation of the exact attempt handle into Foundation authentication, stable semantic event IDs, replay binding, session recovery and typed final receipt.
- SQLite reference and PostgreSQL parity, transaction ownership and connection-idle assertions.
- Retention/cleanup/restore behavior for task attempt history and workload-auth recovery evidence; bounded listing must never be treated as authoritative absence.

### 21.5 Disposition

**B0 candidate found, contract incomplete.** Reuse of the existing TIA worker attempt ID is preferred for further review over a second task-attempt registry, but it is not selected or authorized. It solves the pre-auth identity gap only after successful lease delivery; it does not solve lost claim acknowledgement or any later D02/D01 recovery gap. No source, tests, schema, migration, API, credential, replay, retention, runtime, permission, incident/hold, deployment or production change is made or authorized by this analysis. No tests were run for this documentation-only reconciliation.

Companion: `W1_D02_WORKLOAD_AUTH_B0_EXISTING_TIA_ATTEMPT_ID_RECONCILIATION_2026-12-19.md`.


## 22. B0 claim acknowledgement recovery — option comparison

### 22.1 Existing task idempotency is not claim idempotency

The repository concurrency contract explicitly defines idempotency per operation and says a stable domain record ID or duplicate-create key is not automatically a replayable command receipt. The TIA Agent Task create identity is `(business_id, idempotency_key)` plus canonical task digest; it makes enqueue of the same task a no-op and changed content a conflict. It does not identify one later `claim()` invocation.

Current claim behavior is materially different:

- SQLite `claim()` owns `BEGIN IMMEDIATE`, chooses eligible PENDING tasks, generates a fresh `claim_token` and `attempt_id` inside the transaction, increments fencing generation, writes `last_attempt_id`, appends `claimed`, commits, then returns the lease.
- PostgreSQL claim similarly generates the token/attempt inside its transaction, writes the current attempt and event, then returns the lease.
- The active task row stores only the latest attempt ID and the current claim token. Append-only attempt events record the attempt ID, worker and fencing generation, but no caller claim-request identity.
- The worker calls `claim(limit, worker_id)`; there is no caller-supplied claim request ID or attempt handle. `TIAAgentWorker.run_once()` directly calls `store.claim(..., worker_id=worker_id)`; its class contract says the caller owns scheduling and process lifecycle. The worker receives the claim token only in the returned lease. This confirms the in-repository worker does not itself persist a pre-claim intent; any external supervisor intent remains UNKNOWN and must be evidenced, not assumed.

Thus a successful COMMIT with a lost response leaves the caller without the random attempt ID and claim token. Task enqueue idempotency cannot recover either value.

### 22.2 Candidate recovery options

| Option | Mechanism | Assessment |
|---|---|---|
| A. Caller-correlated claim intent | A durable caller creates a stable claim-request identity before calling claim; task store binds that identity to the exact task/attempt/worker/fence and returns the same lease on exact replay. | Semantically strongest. No current worker-side durable claim-intent source or claim API parameter exists. Must define batch semantics and secret claim-token recovery without exposing another worker's lease. |
| B. Recover all active leases by worker ID | After restart, query IN_PROGRESS rows assigned to the worker and reconstruct leases. | Not safe as a general exact replay: worker ID is an identity, not a unique claim invocation/process; concurrent polls or multiple processes with the same worker ID can make ownership ambiguous. It also risks returning claims not belonging to the recovering invocation. |
| C. Reuse task idempotency key / task ID | Treat task creation identity as claim identity. | Rejected. It identifies the task request, not a particular lease generation; one task can have multiple claims/retries. It would collapse distinct attempts and violate operation-specific idempotency scope. |
| D. Derive attempt/token deterministically | Derive attempt ID and possibly claim token from task, worker and generation or a stable request key. | Not currently supported. Requires a stable pre-claim generation/request input and, for a capability token, an approved secret/key custody and rotation contract. A derivation from public task/worker values is not a safe lease capability. |
| E. Add a separate claim-receipt registry | Persist claim-request to lease mapping independently. | Not preferred. It duplicates task/attempt state and adds a second lifecycle/retention/reconciliation surface when the task row and attempt history already own the claim state. No authorization to add it. |

### 22.3 Current preferred review direction — not selected

Carry Option A forward only if an existing, governed worker-supervisor boundary can durably create and retain a stable claim intent before the task-store call. The intent must be unique per claim operation, scoped to the worker principal and claim batch semantics, and survive process restart. The task store must atomically bind it to each resulting task/attempt/fencing tuple and expose an exact same-intent read-back that is complete, non-leaking and transactionally consistent.

If no such durable caller exists, do not pretend an in-memory UUID solves process-loss recovery. The honest outcome for a lost claim response remains UNKNOWN, with the affected task/claim held for authoritative reconciliation; the existing `NEEDS_REVIEW` / `LEASE_EXPIRED_OUTCOME_UNKNOWN` behavior is a safety precedent, not proof of a complete D01 owner/queue/alert/release operation.

Any Option A design must decide whether claim-token recovery is achieved by (i) caller-provided high-entropy token retained durably by the supervisor, (ii) an approved keyed derivation, or (iii) a narrowly authorized lease-reissue operation. These alternatives have different secret-custody, compromise, rotation and disclosure risks; no choice is made here. Never return the current plaintext claim token merely because a caller knows task ID or worker ID.

### 22.4 Required conformance before implementation

1. COMMIT succeeds but response is lost; same claim intent reconciles to exactly the same task set, attempt IDs, generation and lease capability.
2. COMMIT is rejected/rolled back; exact same intent can be safely resolved as not committed only with authoritative completeness proof.
3. Two concurrent calls with the same intent produce one logical claim result; changed worker, batch parameters or request digest conflicts.
4. Two concurrent calls from the same worker with different intents never receive each other's lease.
5. Process restart preserves the durable caller intent and its authority without logging/exposing the lease capability.
6. Lease expiry/reclaim while the original intent is unresolved does not rebind the old intent to a newer attempt or generation.
7. SQLite and PostgreSQL parity; caller-owned connection/transaction behavior; no implicit commit; exact read-back on authoritative primary; idle-connection and rollback assertions.
8. Retention/deletion/restore and cross-scope enumeration controls; bounded attempt history is never interpreted as authoritative absence.

### 22.5 Disposition

**Superseded on 20 December 2026 for PostgreSQL TIA supervisor mode:** PRs #1770 and #1774 now provide durable caller-correlated claim intent and restart-stable supervisor identity. See §22.6 below. This does not close the separate Foundation authentication attempt/event correlation or W1 gate. B is unsafe under concurrent worker processes; C is semantically wrong; D needs key/generation decisions; E duplicates state. No implementation option is selected or authorized. This remains documentation-only; no source, tests, schema, migration, API, worker, credential, runtime, retention, incident/hold or production behavior changed. No tests were run for this analysis.

Companion: `W1_D02_WORKLOAD_AUTH_B0_CLAIM_ACK_RECOVERY_OPTIONS_2026-12-19.md`.


### 22.6 Current-main reconciliation — PRs #1770 and #1774 (20 December 2026)

The Option A condition in §22.3 and the “no existing caller” conclusion in §22.5 are superseded for the PostgreSQL TIA supervisor path:

1. PR #1770 merged durable `claim_intent_id` support. The stable intent is prepared before claim, bound to one lease, recoverable as the exact active lease while unacknowledged, and acknowledged durably before execution. ACKNOWLEDGED intent replay is refused.
2. PR #1774 merged `get_or_create_supervisor_claim_intent(supervisor_id, worker_id, now)` and `TIAAgentTaskWorker.run_once(supervisor_id=...)`. PostgreSQL transaction/advisory locking serializes intent creation/rotation; active PENDING/CLAIMED intent is reused across restart; ACKNOWLEDGED/expired/stale intent rotates. Supervisor mode is one lease per run and requires batch size 1.
3. Exact-head PR #1774 validation passed: PostgreSQL Persistence Conformance (558 passed), TIA Agent Runtime Tests, TIA Portable Runtime, Final Enterprise Batch, TIA DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger. Post-merge main checks for Project Activity Ledger, TIA Portable Runtime and W1 D05 AST Census succeeded.
4. Scope remains PostgreSQL-only for durable supervisor cursors; SQLite does not implement this contract. A production supervisor deployment/factory is not established. A stable unique supervisor ID and trusted runtime factory must be configured by an authorized deployment; no deployment is implied.

**Remaining D02 boundary:** `FoundationAgentCapabilityAuthorizer` still calls `authenticate_virtual_agent(credential, role_id, scope)` without the worker attempt ID/supervisor correlation. `FoundationApplication.authenticate_virtual_agent()` still generates random per-call event IDs for workload-auth failure, principal denial, assignment denial and success. Claim recovery therefore does not solve same-attempt Foundation authentication recovery, stable semantic event identity, typed UNKNOWN/read-back, session recovery, D01 quarantine/incident operations, D04 linkage/retention, D05 actor/scope mapping or GAP-07 complete-history/witness proof.

**Disposition:** B0 claim acknowledgement recovery is implemented for the PostgreSQL supervisor path; Foundation authentication attempt/event correlation remains OPEN. No new attempt registry is warranted by the evidence. The next technical increment must follow accepted D02/D04/D05 and Architecture/Security contracts; this reconciliation alone does not authorize a linkage field, schema, API, retention rule or event-ID derivation.


**Owner decision:** R2 selected 20 December 2026. The PostgreSQL supervisor/claim-intent recovery already delivered by #1770/#1774 supplies the upstream worker attempt context; the companion R2 relation is for the distinct workload-auth replay-consumption binding. Do not create another claim-intent or task-attempt registry. R2 does not by itself close Foundation auth attempt/event correlation.



## Owner decision — R2 selected (20 December 2026)

**Owner decision: APPROVED.** Select R2, a separate companion replay-to-attempt binding relation, rather than adding an attempt reference to the existing replay row (R1). The companion relation and replay-consumption marker must be committed atomically in the same replay-consumption transaction. This preserves the existing replay-table contract and avoids expanding its immutable v1 column shape.

This selection closes the R1-versus-R2 design choice only. It does not approve concrete column names/types, indexes, retention periods, deletion/legal-hold rules, backup/restore policy, reader permissions, export, production migration or deployment. D04 must approve minimum fields, classification and lifecycle; D02 must complete typed consume/read-back/completeness semantics; D05 must finalize actor/resource/scope mapping; D01 must define UNKNOWN hold and release operations; Architecture/Security must review isolation, enumeration, transaction ownership and recovery threats.

Replay anti-reuse expiry and attempt/recovery evidence retention remain separate clocks. Expiry or cleanup of the replay marker must not erase the only evidence needed to reconcile an unresolved attempt. Missing or incomplete evidence is UNKNOWN, never proof of non-consumption. No blind credential replay is allowed after UNKNOWN.

Implementation is not authorized by this decision record alone. Prepare the bounded schema/adapter/test proposal only after the named dependencies are resolved and reviewed. No production activation is implied.
