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
