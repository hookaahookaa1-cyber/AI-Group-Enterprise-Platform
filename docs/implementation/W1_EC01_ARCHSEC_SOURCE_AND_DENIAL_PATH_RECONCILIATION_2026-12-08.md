# W1 EC-01 — Architecture/Security Source and Denial-Path Reconciliation

**Date:** 2026-12-08  
**Status:** BOUNDED SOURCE REVIEW / ARCHITECTURE-SECURITY FINDINGS — OPEN; NOT RUNTIME ACCEPTANCE  
**Repository baseline:** branch `docs/w1-d02-d05-current-main-reconciliation-20261207`, reviewed PR head `7eeae7ec3affdb4e1acbfbec5e1d2221495ea3d9`  
**Policy authority:** D05-W1-EC01-001 (2026-12-04), APPROVE-WITH-CONDITIONS — policy-class boundary only  
**Related:** D02 EC-01 mapping (2026-12-07); A10 Foundation denial-preservation work; D05 producer/action schedule reconciliation

## 1. Purpose and decision boundary

This increment reopens the exact EC-01 D05 decision, existing D02 mapping and the named Foundation implementation/test sources. It checks the Architecture/Security implications of actor attribution, scope/resource provenance, denial preservation, transaction boundaries and credential/session minimization.

D05 EC-01 covers:
- workforce and workload authentication outcomes, including credential-verification failure, inactive/unregistered principal denial, assignment denial and successful authentication/session creation;
- session lifecycle and inventory access;
- external identity binding and active/inactive state;
- workforce principal identity lifecycle.

The decision is policy-boundary approval only. It does not approve a final event schema, exhaustive producer schedule, witness coverage/bridge, adapter, API, runtime change or production implementation. `access.revoke.identity_lifecycle` remains EC-02; preserve it as a distinct permission-grant event and correlate only through trusted references. Session revocation caused by identity lifecycle remains an EC-01 session event.

## 2. Reviewed source baseline

Exact branch files and blob SHAs:
- `src/group_foundation/application.py` — `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a`
- `src/group_foundation/request_boundary.py` — `c2849cd7aa149527340b4f8b699201f785835a39`
- `src/group_foundation/workforce_identity.py` — `4306af3d61bf63481cf826f168f5021c01300ab4`
- `src/group_foundation/trusted_identity.py` — `[reviewed branch file; exact SHA not recorded in this bounded output]`
- `tests/test_request_boundary.py` — `106a302a17b64801dcea64437e2f78c8765e8078`
- `tests/test_trusted_identity.py` — `fca3d7502fdec1f690d6fe4a7cb049b223c6bb7c`
- `tests/test_identity_session_atomicity.py` — `65fa84d60efa593ed888ae3b2cc40e962b3301a6`
- `tests/test_session_administration_atomicity.py` — `afcec34651e1d947a65867594f7407a3e17f0c31`

The pre-existing D02 EC-01 map remains a bounded map, not a repository-wide census. The wider Foundation producer inventory is also bounded and does not prove every caller, adapter or dynamic action path.

## 3. Source findings

### 3.1 Human authentication

`FoundationApplication.authenticate` calls the configured `AuthenticationBoundary`. On `AuthenticationError`, it appends `identity.authentication.failure` through `_append_audit_in_transaction`, then re-raises. If append raises, the append exception replaces the original authentication failure. The inactive/missing workforce identity branch similarly appends `identity.authentication.denied` before raising `AccessDeniedError`; append failure replaces the intended denial.

Successful human authentication creates the session and appends `identity.authentication.success` inside one repository transaction. The SQLite-focused rollback evidence is useful reference-adapter evidence only; it is not production durability evidence. The in-memory repository explicitly does not provide durable transactional rollback.

### 3.2 Workload authentication

`authenticate_virtual_agent` records distinct failure/denial outcomes:
- `identity.workload.authentication.failure` for verifier, claim, binding or replay-protection rejection;
- `identity.workload.authentication.denied` for missing, non-virtual, non-virtual-agent or inactive workforce identity;
- `identity.workload.assignment.denied` for absence of an active assignment matching the requested role and scope;
- `identity.workload.authentication.success` with session creation on success.

The first three denial/failure branches append before returning the intended `AccessDeniedError`; an append exception can replace that result. Successful session creation and its success event share a repository transaction.

The workload replay marker is a separate boundary: the SQLite replay store consumes the credential ID independently before Foundation's later identity/assignment/session checks. A consumed marker followed by later denial or audit/session failure is not proof of successful authentication. Retry/reuse and ambiguous outcomes require explicit handling; blind credential replay is not established as safe.

### 3.3 Request boundary

`RequestAuthenticationGuard.authenticate` validates and binds a correlation context. A missing/blank credential writes `identity.authentication.failure` directly through the repository before raising `AccessDeniedError`. Immediate trusted-context validation failure can revoke the just-issued session, then append `request.authentication_boundary.denied`, then re-raise. Both direct append paths can replace the intended denial if append raises.

The generic request-boundary event is distinct from credential-verification failure and workforce identity denial. The source passes correlation ID into the helper and establishes `correlation_context` around the call; exact event correlation must remain verified across repository adapters and all composition roots. Do not treat the generic boundary event as a substitute for a more specific authentication outcome.

### 3.4 Session lifecycle and inventory

The inspected application paths include self-revoke, Owner administrative revoke, Owner inventory read, Owner bulk revoke, and boundary-validation revoke. Session mutation and the corresponding event are grouped in repository transactions. Existing SQLite fault tests characterize rollback for self/admin/bulk revocation and inventory audit append failure. This does not prove production adapter behavior, distributed session-store atomicity or independent witness acknowledgement.

`resume_session` revalidates format, session active/expiry/CSRF state, external identity binding and active workforce identity, then issues a fresh in-process context. No distinct resume event is emitted in the inspected method. Do not invent one; D05 must decide exact policy treatment if it is to be included in the approved producer/action schedule. CSRF verification also has no separate observed Foundation AuditEvent in the inspected method.

### 3.5 External identity binding/state

Owner-only binding and activation/deactivation are performed with repository transactions and corresponding `external_identity.bind` / `external_identity.state` events. Deactivation revokes linked active sessions and emits `identity_session.revoke_external_identity` per session in the same transaction. Existing source structure supports the intended atomic grouping on a transactional adapter; bounded tests cover state/session behavior, but the exact per-branch append rejection and commit-then-lost-ack matrix is not proven by this review.

### 3.6 Workforce identity lifecycle and EC-02 separation

The Owner-context application lifecycle path updates identity status, revokes active sessions with `identity_session.revoke_lifecycle`, revokes grants with `access.revoke.identity_lifecycle`, and emits `identity.lifecycle.transition` within a repository transaction. The separate `IdentityLifecycleService.transition` source also performs identity status and grant-revocation events in a repository transaction; callers and composition paths must be inventoried so the two service surfaces are not mistaken for one exhaustive producer path.

Keep:
- `identity.lifecycle.transition` — EC-01 identity-state transition;
- `identity_session.revoke_lifecycle` — EC-01 session lifecycle side effect;
- `access.revoke.identity_lifecycle` — EC-02 permission-grant revocation.

Preserve separate source events and trusted correlation/causation references. Do not merge or double-count them.

## 4. Actor, scope and resource provenance

Observed patterns are intentionally not interchangeable:
- un-attributable credential attempts use `SYSTEM`, generic `authentication_attempt:credential_attempt` resource and `identity` scope;
- workload credential attempts use `SYSTEM`, generic workload credential attempt and `identity:workload` scope;
- workforce identity denials use employee/principal references;
- successful authentication uses the authenticated employee and session/workload identity reference;
- session actions use the authenticated Owner/employee or SYSTEM for boundary/lifecycle actions, with employee-scoped references;
- external binding/state actions use the enrolled Owner employee and target employee/principal references;
- identity lifecycle uses Owner actor, employee scope and principal identity resource;
- linked grant revocations use Business scope and permission-grant resource under EC-02.

These are source-specific references, not a universal organizational scope. Do not derive Group/Company/Business scope from an employee/principal identifier or parse opaque `scope_key`. Exact scope authority and any witness eligibility require the approved D05 row and authoritative source mapping.

## 5. Existing test evidence — inspected, not executed

The following test source definitions were inspected; none was run in this increment:
- `tests/test_request_boundary.py`: trusted actor derivation, missing credential rejection, forged-context denial, correlation binding, and selected real-application correlation propagation. No injected append-failure case was located in this file for the missing-credential or generic boundary-denial append paths.
- `tests/test_trusted_identity.py`: verifier/claims/issuer/audience/time/binding validation, application authentication/session behavior, and external-binding/lifecycle integration. It includes selected secret-absence assertions for credential strings in audit-event representations. This is not end-to-end sink/output minimization proof.
- `tests/test_identity_session_atomicity.py`: SQLite transaction rollback when lifecycle session revocation fails; no comprehensive matrix for every lifecycle audit append failure/lost acknowledgement.
- `tests/test_session_administration_atomicity.py`: SQLite authentication-failure audit persistence, Owner inventory audit persistence/rollback, bulk/admin/self-revoke rollback, and history controls. These are reference-adapter tests, not production durability proof.

Existing successful/rollback tests do not prove every denial branch preserves its original caller-visible result when audit append fails. No inspected test here establishes generic Foundation commit-then-lost-ack resolution, stable same-event identity, or production adapter behavior.

## 6. Architecture/Security gaps and required evidence

1. **Denial preservation:** fault-inject definite append rejection for human credential failure, inactive workforce identity, workload verifier/replay failure, workload principal denial, workload assignment denial, missing credential and generic request-boundary denial. The intended AuthenticationError/AccessDeniedError must remain the caller-visible decision; evidence failure must be represented separately under an accepted contract.
2. **UNKNOWN / lost acknowledgement:** do not equate a pre-persistence exception with commit-then-lost-ack. Foundation's generic append contract still lacks accepted typed acknowledgement, transaction-ownership and exact same-event resolution semantics. Lost-ack conformance remains required but is not generically executable until that contract is accepted.
3. **Workload replay boundary:** characterize replay-marker commit followed by downstream identity/assignment/session/audit failure. No blind retry or claim of success; retain UNKNOWN where terminal effect/commit cannot be established.
4. **Transaction coverage:** fault-test session creation/revocation, inventory, external binding/state, linked session revocation, identity transition and linked EC-02 grant revocation on each selected adapter. SQLite reference behavior is not production topology/durability evidence.
5. **Correlation:** prove exact correlation propagation for missing credential, application authentication failure, workload authentication, immediate boundary denial, session and identity lifecycle, across each supported composition/adapter.
6. **Actor/scope:** establish trusted actor provenance and exact target/resource/scope for each action. Preserve SYSTEM for unattributable attempts; never infer an identity. Keep employee/principal references distinct from organizational scope.
7. **Minimization:** expand beyond event repr assertions to logs, traces, metrics, exception chains, verifier/provider snapshots, session stores, test output and CI artifacts. Credential values, access tokens, session secrets, CSRF tokens, private keys and raw authentication material remain prohibited.
8. **Completeness:** enumerate all callers, alternate/legacy paths, injected verifier/binding/session/replay adapters, API composition roots and all action/outcome branches. Unobserved actions remain UNKNOWN / NOT_PROVABLE; do not invent a resume/CSRF event.
9. **Cross-class boundary:** retain grant revocation as EC-02 and identity/session lifecycle as EC-01, with correlation but no merge/double count.

## 7. Disposition

**EC-01 Architecture/Security source review: PARTIALLY EVIDENCED; DENIAL-PRESERVATION AND END-TO-END TRUST/MINIMIZATION CONDITIONS OPEN; NOT ACCEPTED.**

The source review confirms useful transaction grouping and selected SQLite test coverage, alongside caller-result replacement defects in pre-effect denial/failure audit paths and unresolved workload replay/append acknowledgement boundaries. The bounded files do not prove exhaustive repository-wide call-site coverage, end-to-end redaction, production durability, complete history or failure-domain independence.

This record is documentation/source reconciliation only. Tests were inspected, not run. No runtime fix, schema/API/permission/provider/credential/key/retention/notification/export/replay/restore/deployment/production change is made or authorized. It approves no new action, event class, witness mapping or bridge.

Routine authorized Group-wide commercial collaboration, internal reads, research, comparison, verification, analysis and coordination remain low-friction; audit-witness eligibility/completeness is not access control.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; the three mandatory production gates remain NOT PROVEN; TIA production integration remains after accepted W7; PR #1067 remains Draft and unmerged.
