# W1 D02 — Workload Authentication Attempt Identity, Audit Receipt & Recovery Design

**Date:** 2026-12-19  
**Status:** INTERNAL TECHNICAL DESIGN DRAFT — NOT AN ACCEPTED CONTRACT  
**Baseline:** `main` at `3c5867ddd76895b5a702b7371c3289042d860b03`  
**Related:** W1/#521; DB2-L/#1358; production/#455; D01 UNKNOWN operations matrix; D02 GAP-06/GAP-07 proof review; D04 lifecycle/minimization; D05 EC-01 identity audit disposition; OWNER-DEC-TIA-W1-001 (Option A).  
**Scope:** Foundation `authenticate_virtual_agent()` denial and success transaction acknowledgement boundaries.

> This document is a source-grounded design worksheet. It does not select a technical contract, event-ID derivation, credential correlation field, schema, API, permission, retry policy, incident route, retention rule, provider, key custody, runtime composition or production behavior. It records options and proof obligations for D01/D02/D04/D05 and Architecture/Security review.

## 1. Purpose

Current-main tests characterize several distinct workload-authentication outcomes where the database effect and caller-visible result diverge. The next safe step is to define a source-specific identity/receipt/recovery contract before changing the producer.

The design must let an authorized operator or caller resolve one exact authentication attempt without:
- replaying a credential or creating a replacement identity;
- inferring success from a session row alone;
- inferring denial-audit persistence from an exception type;
- searching incomplete audit history;
- exposing bearer credentials, raw claims or provider payloads;
- weakening replay protection, exact Group/Company/Business scope or active assignment checks.

This is limited to the Foundation workload-auth path. It does not generalize the contract to other audit producers.

## 2. Current-main source baseline

### 2.1 Producer behavior

`FoundationApplication.authenticate_virtual_agent(credential, role_id, scope)` currently:

1. verifies the credential and consumes replay state through the workload authentication boundary;
2. resolves the issuer/subject binding and checks the employee/virtual-agent identity;
3. checks an active assignment for the exact role and Group/Company/Business scope;
4. on three denial branches, creates a random UUID event ID inside the call and invokes `_append_audit_in_transaction()`, which wraps legacy `append_audit()` in a repository transaction;
5. on success, creates the session and appends the success audit event in one repository transaction;
6. returns the trusted context only after the success transaction exits.

The three denial actions remain distinct:
- `identity.workload.authentication.failure` — verifier/replay/binding failure; actor SYSTEM; target `workload_credential / credential_attempt`; scope key `identity:workload`;
- `identity.workload.authentication.denied` — invalid or non-virtual principal; actor SYSTEM; target the principal; employee scope;
- `identity.workload.assignment.denied` — no exact active role/scope assignment; actor employee; target principal; Business scope.

No raw credential is intentionally written to the audit event.

### 2.2 Existing adapter capability

Foundation already exposes `AuditAppendReceipt` / `AuditAppendStatus`, canonical immutable-event SHA-256, `append_audit_once()`, and typed exact-event lookup. PostgreSQL append-once owns its transaction when idle and can return COMMITTED / `ACK_LOSS_CONFIRMED` after exact primary read-back. Caller-owned transactions remain UNKNOWN unless an explicitly approved staged path applies.

This is a reusable adapter capability, not proof that workload authentication uses it. The current workload-auth producer still uses legacy `append_audit()` and does not validate or return a typed receipt.

### 2.3 Observed failure classes

| Boundary | Durable effect observed | Current caller result | Replay/session consequence |
|---|---|---|---|
| Denial append rejected before commit | No denial event | Raw persistence exception, not intended domain denial | Previously consumed replay marker remains; no session |
| Denial event commits, acknowledgement is lost | Denial event exists | Raw OperationalError, not intended domain denial | Replay marker remains; no session |
| Success session + audit commit, acknowledgement is lost | Session and success event exist | Exception before trusted context/session ID is returned | Replay marker remains; blind retry is rejected |
| Process loss after an effect but before caller receives its identifier | Depends on the exact crash boundary | No stable caller-held recovery handle is established | No blind retry or replacement identity |

The first two denial cases can produce the same class of caller-visible persistence exception while having opposite audit persistence outcomes. The success case is a separate authentication-effect UNKNOWN.

## 3. Contract invariants

Any D02 proposal must preserve all of the following:

1. **One logical attempt:** one stable attempt identity is established before the first side effect that needs recovery.
2. **Immutable binding:** the attempt identity is bound to issuer, verified credential identity, principal resolution, role, exact scope and operation kind. A conflicting reuse must not overwrite prior content.
3. **No bearer material:** no raw credential, access token, signature, secret, full claims payload or sensitive provider response enters audit, diagnostics or operator-facing status.
4. **Replay remains authoritative:** an attempt ID is not a replay bypass and does not make a consumed credential reusable.
5. **Separate outcomes:** authentication effect, denial/success audit append, session creation, audit delivery and operator incident handling remain separately observable.
6. **Typed append semantics:** accept COMMITTED only for a schema-valid receipt bound to exact event ID and immutable content fingerprint; REJECTED, CONFLICT and UNKNOWN remain distinct.
7. **Same-identity lookup:** recovery queries the exact pre-existing attempt/event identity against the authoritative source. A fresh event ID is never substituted during recovery.
8. **No false NOT_FOUND:** absence is terminal only when the authoritative lookup contract proves complete for that exact identity; filtered history listing is insufficient.
9. **No blind replay:** UNKNOWN remains held until exact same-identity status is established under an approved recovery capability.
10. **Domain-error precedence:** a denial remains denied even if denial-audit persistence fails; persistence errors must not turn a denial into an authentication success or leak unbounded internals.
11. **Exact scope:** actor and resource scope must be derived from verified Foundation state, not caller-provided labels.
12. **Fresh authorization:** any operator inspection or resolution requires fresh least-privilege authorization and an auditable decision; read-back alone does not authorize release.

## 4. Attempt identity options for D02/D04 review

No option is selected by this draft.

| Option | Shape | Benefits | Risks / required review |
|---|---|---|---|
| A — caller-held opaque attempt ID | Trusted caller creates a high-entropy ID before the authentication call and reuses it only for that logical attempt; Foundation binds it to verified credential identity, role and scope | Caller already knows the recovery handle; supports restart and same-identity lookup without deriving from claims | Caller lifecycle and trust boundary; duplicate/conflicting binding; privacy/correlation; propagation through TIA worker and non-TIA callers |
| B — deterministic opaque identity from verified credential identity | Derive a stable attempt key from issuer + signed credential ID (JTI) + operation kind using a reviewed canonicalization/derivation scheme | Same verified credential resolves to same identity across process restart; no extra caller parameter | Correlation/linkability and retention concerns; derivation/key custody if keyed; JTI entropy/uniqueness assumptions; D04 minimization review; collision/domain-separation proof |
| C — server-generated ID persisted with replay consumption | Replay-store consume operation creates and persists an attempt ID with the replay marker, returning the ID to the caller | Identity and replay marker can be committed at one source boundary | Lost response immediately after replay commit can still hide the new ID; requires lookup by a pre-existing credential identity or caller-held idempotency key |
| D — existing worker attempt ID | TIA worker's existing attempt identity is passed to Foundation and bound to the verified workload principal/role/scope | Can correlate the authentication boundary to an already persisted task attempt | Not universal to Foundation callers; verify that it exists before auth and is stable across worker restart; do not confuse task attempt ID with credential replay identity |

D02 must assess whether one option is valid for all Foundation callers or whether a provider-neutral Foundation attempt contract accepts an explicit caller idempotency key while TIA supplies its existing worker attempt ID. D04 must decide whether the selected correlation fields, hashes and retention are acceptable. D05 must preserve the three exact action/actor/scope dispositions.

## 5. Event identity and immutable content

A future event identity must be stable for the same attempt and action, and different for different action boundaries. Candidate constructions for review include:
- a versioned namespace + attempt ID + action;
- a persisted event ID stored on the attempt record before append;
- an adapter-owned deterministic mapping from a validated attempt identity.

No construction is approved here. A random UUID generated only inside the append call is not sufficient for process-loss recovery because the caller cannot later name the exact event.

The immutable event fingerprint must cover every approved immutable Foundation audit field. The contract must specify:
- canonical serialization version;
- event schema/version;
- exact action and actor mapping for each denial/success branch;
- exact resource type/ID and scope key derivation;
- bounded reason vocabulary and metadata minimization;
- correlation/causation references that do not reveal bearer material.

Do not store a raw JTI or credential identity in a general-purpose audit reason. Whether an opaque digest may be stored, where it may be stored, and how long it may be retained are D04 decisions.

## 6. Transaction ownership and outcome model

The technical proposal must map each state boundary rather than claiming a global transaction:

| Boundary | Current owner | Required future proof |
|---|---|---|
| Credential verification and replay consumption | Workload authentication/replay adapter | Stable attempt binding; commit/ack outcome; exact status after restart |
| Principal/binding/assignment resolution | Foundation application + repository reads | Same attempt remains associated with the exact verified identity and requested role/scope |
| Denial audit append | Foundation repository | Typed receipt; exact read-back; append rejection vs commit-ack loss distinguished |
| Session + success audit | Foundation repository transaction | Session and audit atomicity; typed transaction outcome; same-attempt recovery of the committed session ID without credential replay |
| Operator quarantine/status | Not implemented | D01-owned operational workflow and D02 trusted API/port; no direct table mutation |
| Cross-store TIA caller state | TIA worker/runtime | DB2-L same-identity mapping; no assumed Foundation/TIA atomicity |

A proposed state vocabulary may include PENDING, COMMITTED, REJECTED, CONFLICT and UNKNOWN per boundary, but D02 must define exact semantics and D01 must accept the operational interpretation. One aggregate status must not hide disagreement between the authentication effect and its audit evidence.

## 7. Same-identity recovery requirements

A recovery operation must accept only the stable attempt identity and an authorized scope; it must not accept a new credential as a substitute for the original attempt.

Minimum outcomes:
- **FOUND_EXACT:** exact attempt and event content are authoritatively confirmed; return only the minimum status/session reference permitted by the approved caller contract.
- **FOUND_CONFLICT:** same identity is bound to different immutable content; quarantine and require review.
- **NOT_FOUND_COMPLETE:** authoritative exact-identity lookup proves no record exists for the boundary; this does not itself authorize re-invocation.
- **UNKNOWN_INCOMPLETE:** lookup unavailable, stale, filtered, non-primary or incomplete; preserve UNKNOWN.

The contract must answer whether a successful session can be resumed by a same-attempt reference without presenting the consumed workload credential again. If so, it must revalidate active binding, principal, role, exact scope, session status/expiry and current authorization. It must never disclose a CSRF secret or bearer token from the original context. If the session cannot be safely resumed, the result remains a controlled UNKNOWN/hold rather than a replacement credential or blind retry.

Process restart tests must cover every durable boundary and preserve the same attempt/event/session identities.

## 8. Required failure and conformance matrix

D02 should turn these into exact-head tests on both the in-memory/SQLite reference adapter and disposable PostgreSQL 17 conformance path, with production claims kept separate:

1. Invalid credential rejected before replay consumption.
2. Valid credential with unmapped subject after replay consumption.
3. Inactive or mismatched identity binding.
4. Human/non-virtual workforce identity.
5. Missing active role/Company/Business assignment.
6. Denial append rejected before commit.
7. Denial append commits but acknowledgement is lost.
8. Exact denial event already exists with same content.
9. Same event ID exists with different immutable content.
10. Exact lookup is unavailable, stale, non-primary or incomplete.
11. Success session+audit transaction rejected before commit.
12. Success session+audit transaction commits but acknowledgement is lost.
13. Process exits after replay commit but before principal resolution.
14. Process exits after denial audit commit but before caller receives the result.
15. Process exits after session+success-audit commit but before context/session ID is returned.
16. Repeated status lookup is read-only and idempotent.
17. Attempt ID is reused with a different credential identity, role, scope or action.
18. Cross-Business attempt lookup is denied.
19. Raw credential, token, claims, exception text and payload are absent from persisted audit and safe diagnostics.
20. Retry/recovery does not invoke the verifier/issuer again unless an accepted state explicitly proves a new attempt is allowed.

Each case must assert replay marker count/state, session count/state, exact audit event identity/content, connection state, caller-visible domain result, durable attempt/quarantine state and post-restart read-back.

## 9. Review and dependency sequence

1. **D02:** propose the exact stable attempt identity, event identity, immutable content, receipt validation, transaction owner, lookup and caller result contract.
2. **D04:** review identity/correlation minimization, storage location, access, history, retention, legal hold, export and deletion implications. No retention value is inferred.
3. **D05:** confirm the exact three denial action mappings and the success action boundary; no wildcard or new policy class is inferred.
4. **D01:** accept operational handling for each per-boundary UNKNOWN/CONFLICT/REJECTED state, including named ownership, queue, escalation, response targets, restart/recovery and terminal operator actions. This draft does not assign staffing or invent an SLA.
5. **Architecture/Security:** review transaction topology, threat model, cross-store/common-mode failure, exact-scope status API and recovery privilege boundary.
6. **Implementation:** only after the source-specific contract and dependent decisions are accepted, implement the bounded Foundation slice and exact-head failure/restart tests.
7. **DB2-L:** consume the accepted Foundation contract when mapping the PostgreSQL Agent Runtime; do not create a duplicate attempt or audit system.

## 10. Explicit non-decisions and status

This draft does not:
- choose Option A/B/C/D;
- derive an event ID or credential fingerprint;
- add an attempt table/column, schema, migration or API;
- change `authenticate_virtual_agent()`, replay consumption, session creation or error mapping;
- authorize credential issuance/replay, quarantine release or session recovery;
- change D05 policy, D04 retention/classification, permissions, provider configuration or deployment;
- establish independent durability, complete GAP-07 history, backup/restore, operational ownership or production readiness.

**Disposition:** design input only. W1/#521 and DB2-L/#1358 remain OPEN; TIA production/#455 remains GATED. The Owner-approved Option A permits provider-neutral non-production implementation within approved contracts, but does not waive source-specific D01/D02/D04/D05 and Architecture/Security acceptance dependencies.


## 11. Current-main reconciliation against the existing D02 append contract — 2026-12-19

This addendum incorporates the already-recorded Foundation append/acknowledgement design direction and the latest current-main source/test evidence. It does not convert the cross-domain D02 decision into an accepted workload-auth contract.

### 11.1 Controlling generic D02 constraints

`W1_D02_FOUNDATION_APPEND_ACK_INTERNAL_DECISION_2026-12-09.md` records the provider-neutral design position as **accepted for fresh Architecture/Security review only**; implementation and generic cross-domain acceptance remain conditional. For this workload-auth proposal, the following are constraints, not fresh choices:

- A semantic event identity must exist before its first append attempt and remain stable across retry, restart and lost acknowledgement. One logical invocation/attempt may emit multiple semantic events, so attempt ID, invocation ID and event ID are not interchangeable.
- A source may derive a versioned event identity from a stable producer transition key or allocate it once and persist it in a source-owned intent/transition record before append. The producer-specific preimage and mechanism remain to be reviewed.
- Immutable equality is full canonical-content equality under an approved version; a fingerprint is an accelerator, not sole proof.
- A shared caller-owned unit of work may return only STAGED. Only its outer transaction owner resolves COMMITTED/REJECTED/UNKNOWN. A standalone repository-owned append may resolve its own transaction.
- Exact event lookup is separate from complete history enumeration, independent witness/anchor proof and independent durability. Incomplete or stale lookup is UNKNOWN, never absence.

Accordingly, the four attempt-identity options in §4 must not be treated as permission to mint a Foundation event ID directly from an attempt ID. The eventual mapping must preserve distinct event identities for each semantic action (three denial branches and success) and bind each event to its own immutable content.

### 11.2 Current Foundation workload-auth producer is not wired to that contract

Current `FoundationApplication.authenticate_virtual_agent()` still:

1. calls the configured workload identity boundary, which consumes replay state;
2. resolves the principal, active virtual-agent workforce identity and requested role/scope assignment;
3. creates a fresh random UUID event ID inside each denial branch and calls `_append_audit_in_transaction()`, which uses legacy `repository.append_audit()`;
4. creates the session and a separately fresh random success-audit event ID inside a repository transaction, again using legacy `append_audit()`;
5. returns the trusted context only after the success transaction exits.

The existing `AuditAppendReceipt` / exact-event lookup adapter capability is therefore not evidence that this producer receives or validates a typed receipt. The present producer does not expose a stable attempt/event handle to its caller and does not resolve a typed final transaction outcome.

### 11.3 Current evidence crosswalk and residuals

| Evidence / source | What it establishes | What it does not establish |
|---|---|---|
| Foundation append/ack internal D02 decision (2026-12-09) | Generic stable event identity, immutable equality, staged-vs-final receipt, explicit transaction owner and exact lookup semantics as a design position for fresh review. | Workload-auth identity preimage, event mapping, D04/D05/D01 synchronization, fresh Architecture/Security acceptance or implementation authorization. |
| `PostgreSQLFoundationAuditStore` | PostgreSQL exact event-ID lookup, immutable field comparison, primary check and typed append outcomes for the adapter boundary. | That `authenticate_virtual_agent()` uses `append_audit_once()`, that the adapter resolves the producer's session/replay outcome, or that it supplies a stable attempt identity. |
| `PostgreSQLWorkloadCredentialReplayStore` and replay tests | Replay identity is consumed once; bounded PostgreSQL tests cover duplicate/concurrent consumption and transaction behavior. | A caller-visible recovery handle returned before/with replay consumption, or a status resolver that maps the consumed replay identity to the exact auth attempt, denial event or session. |
| PRs #1726/#1730/#1732/#1734/#1735/#1738 and D01 current-main addendum | PostgreSQL test characterization of success commit-ack loss and denial append rejection/commit-ack loss across the existing three denial action classes and validation causes. | Typed UNKNOWN, durable attempt/quarantine record, exact same-attempt lookup, process-loss recovery, or recovery of a session ID not returned to the caller. |
| PR #1754 (merged) | Adds explicit PostgreSQL denial commit-ack-loss coverage for non-virtual-principal and missing exact role/scope assignment branches; exact-head required checks passed. | Any change to producer semantics, event identity, typed receipt or operational recovery. |
| `resume_session(session_id)` | Existing session-cookie resume path checks session state/expiry, external identity binding and active workforce identity. | Recovery by attempt identity when the caller never received `session_id`; it does not prove the original authentication transaction outcome or revalidate the original requested role/scope assignment as an auth-attempt recovery contract. |
| DB2-L Agent Runtime composition matrix | Existing PostgreSQL storage/application test seams and explicit SQLite-bound Agent Runtime composition limitations. | A trusted production Agent Runtime composition root, non-test issuer/verifier/credential-provider configuration or accepted cross-store recovery protocol. |

### 11.4 Workload-auth contract questions that remain source-specific

Before implementation, the reviewed contract must answer these questions without conflating separate identities:

1. **Pre-side-effect recovery handle:** what trusted caller-held or source-owned identifier exists before replay consumption can commit, so process loss cannot strand an attempt whose newly generated identifier is unknown to the caller?
2. **Replay binding:** how is that handle immutably bound to the verifier's authenticated issuer/subject/credential identity without persisting bearer material or making the attempt ID a replay bypass?
3. **Per-action event mapping:** how are the three existing denial actions and the success action assigned stable, distinct event IDs before append, with exact actor/resource/scope provenance?
4. **Success atomicity:** what is the exact transaction owner for replay consumption versus session+success-audit commit? If they are separate transactions, what durable source intent/status links them without claiming cross-store atomicity?
5. **Session recovery:** how can a caller authorized for the exact attempt learn only the minimum committed session reference after lost acknowledgement, while rechecking active binding, principal, current role/scope authorization, session expiry/revocation and current authorization? No CSRF secret or bearer token may be recovered.
6. **Typed caller outcome:** what safe domain result is returned for denial when audit append is REJECTED, CONFLICT or UNKNOWN, and what bounded diagnostic/incident reference is exposed? The existing denial tests demonstrate raw persistence exceptions on append rejection and commit-ack loss; the desired domain-error precedence is not yet the current behavior.
7. **Authoritative absence:** which exact primary/transaction/retention boundary permits NOT_FOUND_COMPLETE for an attempt or event, and how is that proof distinct from GAP-07 complete-history enumeration?
8. **Operational resolution:** who owns UNKNOWN/CONFLICT cases, what read-only inspection and independent approval are required, and what terminal actions are allowed? No owner, queue, SLA, alert route or automatic release is inferred here.

### 11.5 Updated bounded disposition

The generic append/ack design supplies reusable semantics, and PostgreSQL tests now characterize important producer failure boundaries. The workload-auth producer remains on legacy append calls with random per-call event IDs, and no same-attempt recovery path is established. The next engineering artifact should therefore be a source-specific contract proposal and exact test crosswalk, not a second generic audit API, duplicate event store, schema, runtime factory or immediate producer rewrite.

W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED. D01 operational ownership, D04 minimization/lifecycle, D05 source/action/actor/scope disposition and fresh Architecture/Security review remain separate dependencies. No runtime/API/schema/permission/credential/provider/retention/deployment/production change is authorized by this addendum.


## 12. Exact current-main test crosswalk — 2026-12-19

This section names the existing PostgreSQL tests so future D02 implementation cannot accidentally duplicate already-characterized failure cases or overstate their scope. Test names are source references, not a claim that this documentation commit reran them.

| Current test | Established characterization | Remaining D02 gap |
|---|---|---|
| `test_workload_credential_validation_denial_audit_failures_preserve_replay_state` | Injected failure of the `identity.workload.authentication.failure` audit append across verifier/claims/issuer/audience/time/lifetime/credential/replay causes; asserts no denial event/session and distinguishes replay-marker state by validation stage. | No stable caller-known attempt handle, typed receipt, same-attempt lookup or quarantine state. |
| `test_workload_auth_rejects_unmapped_subject_and_persists_failure_audit` | Valid synthetic credential for an unmapped subject consumes replay identity and persists the existing failure action when append succeeds. | Does not resolve append ambiguity or establish a source-owned attempt record. |
| `test_workload_denial_audit_commit_ack_loss_leaves_durable_denial_but_unknown_caller` | Failure-action denial event and replay marker are durable after injected lost COMMIT acknowledgement; caller receives an OperationalError; no session is created and no event handle is returned. | No caller-visible typed UNKNOWN or exact event read-back handle. |
| `test_workload_auth_denial_audit_failure_preserves_replay_but_surfaces_sink_error` | A failure-action denial append rejected before commit leaves replay marker state intact, creates no denial event/session and surfaces the sink exception. | No accepted domain-error precedence or stable recovery identity. |
| `test_workload_principal_and_assignment_denial_audit_failures_preserve_replay` | Principal-denied and assignment-denied audit append failures are distinct from verifier/binding failure; replay remains consumed and no denial event/session is committed. | No typed receipt, exact status lookup or quarantine workflow for either action. |
| `test_workload_principal_and_assignment_denial_commit_ack_loss_preserve_unknown_outcomes` | PR #1754 merged test: principal-denied and assignment-denied events can commit while acknowledgement is lost; caller receives OperationalError; replay marker remains; no session is created. | No caller-visible event identity or same-attempt resolution. |
| `test_workload_auth_commit_ack_loss_leaves_caller_outcome_unknown_without_blind_replay` | Success session+audit transaction can commit while the caller loses the acknowledgement; replay marker prevents blind second authentication/session creation. | No way to recover the original session reference by an attempt identity the caller already knows. |
| `test_workload_success_audit_failure_rolls_back_session_but_keeps_replay_marker` | Success-audit append failure rolls back session creation while replay consumption remains committed. | No typed outcome/attempt status joining the separate replay and session/audit boundaries. |
| `test_foundation_application_authenticates_authorizes_and_revokes_on_postgres` | Positive synthetic-verifier composition: exact role/scope assignment, authorization, session revocation and refusal to resume a revoked session. | Not a live issuer/verifier/provider test and not commit-ack-loss recovery. |

### 12.1 Required new tests after contract acceptance

The following are not claimed as existing tests and must be designed only after the relevant D02/D04/D05/D01/Architecture-Security decisions are accepted:

1. Attempt identity is durably available before replay consumption can commit; process loss immediately after replay commit can recover it without a new credential attempt.
2. Same attempt + same verified issuer/subject/credential identity/role/scope is idempotently resolved; a changed binding is a conflict and cross-scope lookup is denied.
3. Each semantic action has its own stable event ID before append; same ID/same full immutable content confirms, while same ID/different content conflicts without overwrite.
4. The workload-auth producer uses the approved typed append contract; inner staged receipt cannot be mistaken for a final commit.
5. Denial append rejection and commit-ack loss produce the approved safe domain result plus bounded diagnostic/incident reference, without leaking raw sink exceptions.
6. Success commit-ack loss resolves the original session reference using same-attempt authorization, then revalidates binding, active principal, exact requested role/scope, expiry and revocation; no bearer or CSRF secret is returned.
7. Restart after each independent transaction boundary preserves attempt/replay/event/session identity and never blindly re-invokes the verifier.
8. Authoritative exact absence is tested separately from history enumeration; incomplete/stale/replica lookup remains UNKNOWN.
9. UNKNOWN/CONFLICT creates or updates only the approved D01 operational record through a trusted boundary; operator resolution is read-only unless a separately approved action is invoked.
10. Safe diagnostics and persisted records exclude raw credential, token, claims payload, exception text and traceback locals.

**Test disposition:** the current-main tests provide meaningful PostgreSQL failure characterization for all three denial actions and success commit-ack loss. They do not yet test a stable workload-auth attempt identity, producer wiring to typed append/read-back, process-loss recovery, durable quarantine, session recovery by attempt ID, or operational incident delivery. No new tests were run for this documentation-only addendum.



## 13. D01/D04/D05 source-specific crosswalk — 2026-12-19

This section reconciles the workload-auth proposal with the current D01 operational draft, the D04 cross-class records/lifecycle disposition, the D05 bounded 77-row schedule and the 19 December D02 GAP-06/GAP-07 proof review. It records source-backed constraints and unresolved mappings; it is not a new departmental decision or acceptance.

### 13.1 Exact D05 action rows and source-observed actor/scope

The D05 row-level schedule records these exact EC-01 rows as WITNESS_REQUIRED:

| Row | Exact action | D05 resource type | D05 scope expression | Policy disposition |
|---|---|---|---|---|
| FND-040 | `identity.workload.authentication.denied` | `workload_identity` | `employee:{principal.employee_id}` | WITNESS_REQUIRED |
| FND-041 | `identity.workload.assignment.denied` | `workload_identity` | `business:{scope.business_id}` | WITNESS_REQUIRED |
| FND-042 | `identity.workload.authentication.success` | `workload_identity` | `employee:{principal.employee_id}` | WITNESS_REQUIRED |

The current-main call-site schedule additionally records the producer's actor and resource-ID expressions:

| Action | Source-observed actor | Source-observed resource ID | Source-observed scope |
|---|---|---|---|
| `identity.workload.authentication.denied` | `SYSTEM` | `principal.principal_id` | `employee:{principal.employee_id}` |
| `identity.workload.assignment.denied` | `principal.employee_id` | `principal.principal_id` | `business:{scope.business_id}` |
| `identity.workload.authentication.success` | `principal.employee_id` | `principal.principal_id` | `employee:{principal.employee_id}` |

These are distinct source observations, not a final D02 actor/scope contract. In particular:

- D05 WITNESS_REQUIRED is policy eligibility, not live witness coverage or approval of every field in a witness envelope.
- The call-site schedule labels its actor/resource/scope rows as candidates pending exact D02 actor/scope/identity/transaction/outcome/ack proof.
- D05/D04 guardrails say `actor_id` is not automatically included in witness metadata; actor inclusion requires exact action-level D05 justification and D04 minimization review. The actor field must not be copied into a proposed witness preimage merely because it exists on the source AuditEvent.
- The employee scope on FND-040/FND-042 is an identity reference, not an organizational Group/Company/Business scope. No employee-to-Business or employee-to-Group ancestry may be inferred.
- The Business scope on FND-041 must still be resolved through the authoritative, versioned, exact-match scope mapping and compared with the caller's independently authorized scope. The string prefix is not proof.
- Resource ID inclusion is also conditional on the exact metadata allowlist; principal IDs must not be added to witness metadata by default.

The separate `identity.workload.authentication.failure` action (credential verification/replay/binding failure) is FND-039 in the row-level schedule and remains a distinct action from the three rows above. It must not be collapsed into principal denial or assignment denial.

### 13.2 D04 minimization and lifecycle constraints

D04 accepts bounded records/provenance and minimization objectives with conditions, but does not decide the remaining lifecycle policy. For this workload-auth proposal:

- Do not persist raw credentials, bearer tokens, signatures, full claims, raw provider payloads or unbounded exception text in audit, attempt, recovery or incident metadata.
- Do not assume that a credential/JTI digest, claims fingerprint, principal reference, employee reference, role, requested scope or correlation handle is approved for storage. Each proposed field needs a purpose, source, access boundary and minimization rationale.
- D04's general principles require source-native identity and source separation; correlation does not merge the replay marker, authentication attempt, Foundation AuditEvent, session, witness receipt or incident record.
- Sensitivity labels, named data ownership, retention duration, legal hold, deletion, archival, historical-read and export policy remain OPEN. This draft selects none of them.
- The metadata-linkage fingerprint guardrail is not a full-event digest and cannot prove fields excluded from its allowlist unchanged. The Foundation source remains authoritative for its complete original event.

### 13.3 D01 operational handling for this producer

The 19 December D01 draft extension gives a source-specific UNKNOWN posture for workload authentication:

| Scenario | D01 draft classification | Required handling |
|---|---|---|
| Denial append rejected before commit | UNKNOWN at the authentication-attempt boundary; no denial event and no session in the tested case | Hold the exact attempt; do not retry. Preserve the validation-stage distinction for replay state. |
| Denial event committed, COMMIT acknowledgement lost | UNKNOWN until exact same-identity evidence exists | Hold the attempt; no blind retry or replacement identity. |
| Session + success audit committed, acknowledgement lost | UNKNOWN; caller did not receive the trusted context/session ID | Do not infer authentication success or recover by broad subject search; no blind retry or replacement session. |

Operational constraints:

1. Preserve original attempt/event/session identities, exact requested scope and source outcomes; do not record bearer credentials or raw claims.
2. Resolve only by exact same-identity evidence under a future source-specific D02 contract and fresh authorization. Current workload-auth does not expose a caller-known stable attempt/event handle, so this resolution is not presently executable by the caller.
3. Do not call low-level incident/inbox persistence directly, create a parallel queue, or fabricate an incident/notification event. The trusted incident-creation and notification boundaries remain identified gaps.
4. No named owner, queue, transport, severity, numeric SLA, retry budget or escalation target is established. Do not invent one.
5. Quarantine is preservation/containment, not repair or deletion. No automatic release, replay, restore, append-block release or status mutation is authorized by this draft.
6. A local incident or inbox row would not prove external notification, paging, human acknowledgement or independent durability.

### 13.4 GAP-06/GAP-07 and acceptance implications

The 19 December D02 cross-domain proof review confirms that GAP-06 requires a source-specific row mapping covering stable source identity, exact D05 eligibility, typed actor/target, exact scope, transaction owner, immutable content/minimization, append receipt, acknowledgement order, ambiguity and restart recovery. GAP-07 separately requires source-pinned snapshot/high-water, deterministic pagination, continuity/count/integrity and terminal proof. Current filtered Foundation history lacks the snapshot/cursor/high-water/completeness contract; a missing event in that listing cannot be treated as CONFIRMED_GAP or NOT_FOUND_COMPLETE.

Accordingly, the following remain separate and open:

- D05 policy eligibility for FND-040–FND-042 is recorded, but actor-field inclusion, exact source-to-witness mapping and live witness coverage are not established.
- D04 has not approved a credential-linkage field, fingerprint, retention duration, access policy or deletion rule for this source.
- D01's workload-auth UNKNOWN handling is a draft extension, not an accepted runbook, trusted incident workflow or operational exercise result.
- D02 has not selected the attempt-identity option, event-ID mapping, typed producer receipt, authoritative exact-identity lookup or same-attempt session recovery contract.
- Architecture/Security review and AD-040 independent assurance remain required.
- The Foundation workload-auth producer remains on legacy append calls with fresh per-call event IDs; this documentation does not wire it to the typed append adapter.

**Disposition:** source-specific crosswalk only. No source, test, schema, API, permission, credential, provider, replay/session, retention, incident workflow, deployment or production behavior changed. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED; GAP-06/GAP-07 remain OPEN.
