# ARCHSEC-W1-EC01-EC04-001 — Bounded Architecture & Security Technical Review

**Date:** 2026-12-04  
**Reviewing function:** Architecture & Security  
**Authority:** DEC-AUTH-001 bounded technical-review authority and DEC-W1-001 responsibility allocation  
**Status:** REVIEWED-WITH-BLOCKERS — internal technical design review only

## 1. Scope and limitation

This review challenges the source and technical boundaries for D05 EC-01 through EC-04. It is an internal Architecture/Security review, not AD-040 independent assurance, not cross-department technical acceptance and not production security approval. EC-05–EC-11 are covered separately by ARCHSEC-W1-EC05-EC11-001; EC-12 by ARCHSEC-W1-EC12-001.

## 2. Findings and blockers

### ARCHSEC-W1-EC01-001 — Authentication and identity source coverage
**Severity:** HIGH  
Identity/session producers span trusted authentication, session stores, external identity bindings and workforce identity lifecycle. Pre-service rejection, Foundation authorization denial and identity transition are distinct source boundaries. A generic invocation record does not prove the exact authentication/identity outcome.

**Required closure:** D02 complete call-site/outcome map; tests for allowed/denied/not-found, session create/revoke, external binding/state transitions, stale/revoked sessions and audit append rejection/lost acknowledgement. Prove actor/principal/employee/worker binding and no credential/token/session secret in event/log/trace/error/test.

### ARCHSEC-W1-EC01-002 — Identity lifecycle vs permission revocation
**Severity:** MEDIUM  
'identity.lifecycle.transition' and 'access.revoke.identity_lifecycle' are separate correlated events. Merging them could obscure whether identity state or permission grant changed.

**Required closure:** Preserve distinct event IDs and producer provenance; test correlated transitions without double-counting or inferring one from the other.

### ARCHSEC-W1-EC02-001 — Authorization and mutation transaction gaps
**Severity:** HIGH  
Legacy grant/revoke and role-permission paths use repository transactions, while scoped grant/revoke and authorization append paths do not consistently share a transaction with the mutation/decision. In-memory transactions do not prove durable atomicity.

**Required closure:** D02 per-call-site transaction map; inject append rejection/lost ack and commit ambiguity across grant/revoke, role mappings and require/require_scope allowed/denied/not-found; preserve actual authorization result and UNKNOWN when mutation/append outcome is unclear.

### ARCHSEC-W1-EC02-002 — Owner-reserved authority and exact target scope
**Severity:** HIGH  
Owner-only permission and authority-rule controls require exact approver and scope. An audit row alone does not prove that the permission catalogue definition, target role, authority rule and requested Business scope were correctly bound.

**Required closure:** negative cross-scope and non-Owner tests; verify exact Owner approval, target permission/role, scope hierarchy and immutable grant identity. No privilege seeding or permission widening.

### ARCHSEC-W1-EC03-001 — Segregation of duties and approval source separation
**Severity:** HIGH  
ApprovalWorkflow reviewer checks and governance DecisionPolicyService may not share identical reviewer-independence logic. ApprovalRequest, ApprovalRecord, DecisionRecord, provider-overrun artifact, catalog case events and Company Factory Owner-decision artifact are separate objects.

**Required closure:** prove preparer/requester/reviewer/approver independence, active CEO/director resolution and Owner-only final decision; test each workflow path and append failure; bind exact case version, package fingerprint, scope and evidence reference; no approval-to-activation inference.

### ARCHSEC-W1-EC03-002 — Evidence references and final decision semantics
**Severity:** MEDIUM  
ApprovalRecord is created only for approved requests in the inspected Foundation workflow; rejected decisions remain request-transition evidence. Company Factory Owner-decision preparation artifact is not the final ApprovalRecord.

**Required closure:** preserve source semantics and separate IDs; test rejected/withdrawn/approved transitions, evidence reference integrity and no fabricated ApprovalRecord or final decision.

### ARCHSEC-W1-EC04-001 — Policy and permission catalogue Owner-only transitions
**Severity:** HIGH  
PolicyRecord and permission catalogue lifecycle have Owner-only activation/retirement boundaries. A draft or inactive record must not be treated as active configuration.

**Required closure:** exact producer/state transition inventory, Owner identity binding, append failure/rollback tests and no fallback to a prior version after a latest DRAFT/RETIRED state.

### ARCHSEC-W1-EC04-002 — SoD version transaction and latest-state semantics
**Severity:** HIGH  
Foundation SoD policy versions use append-only SQLite persistence and require the Foundation policy repository and approval repository to share the same SQLite connection; approval requires exact current Foundation Owner approval and evidence-integrity verification. Latest DRAFT/RETIRED blocks fallback to an older APPROVED version.

**Required closure:** prove the runtime composition uses the shared connection; fault-inject approval evidence mismatch, append rejection/lost ack and transaction rollback; test stale/concurrent version transitions and latest-state blocking.

## 3. Cross-class technical evidence required

1. Complete source call-site and dynamic action enumeration.
2. Trusted actor/principal/employee/role/worker binding and exact scope negative tests.
3. Mutation/decision transaction and audit append fault matrix.
4. Denial preservation when audit append fails.
5. Owner-reserved control and segregation-of-duties tests.
6. Immutable evidence/reference linkage and minimization.
7. UNKNOWN and same-identity resolution for ambiguous commits.
8. Exact tests against supported adapters; in-memory reference tests are not production durability proof.

## 4. Cross-department conditions

- D02: producer mapping, technical contract, transaction/acknowledgement semantics and fault tests.
- D01: operational denial preservation, UNKNOWN/quarantine and no-blind-retry handling.
- D04: records provenance, evidence reference, minimization and lifecycle advice.
- AD-040: independently appointed reviewer must challenge exact source/test evidence; this review is not AD-040.
- Owner/CEO reserved authority remains reserved.

## 5. Conclusion

Architecture/Security reviewed EC-01 through EC-04 with blockers. Material open items include complete authentication/denial mapping, non-transactional scoped authorization paths, exact Owner authority/scope binding, approval reviewer independence, source-object separation, and SoD shared-connection/latest-state proof. This review does not accept a technical contract or authorize runtime implementation, permission changes or production readiness.
