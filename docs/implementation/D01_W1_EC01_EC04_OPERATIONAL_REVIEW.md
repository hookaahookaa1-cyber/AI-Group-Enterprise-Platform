# D01-W1-EC01-EC04-001 — Bounded Operational Review

**Date:** 2026-12-04  
**Department:** D01 Operations & Organizational Management  
**Authority:** DEC-AUTH-001 delegated D01 decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** ACCEPT-WITH-CONDITIONS — operational handling objectives only

## 1. Scope

This review covers operational handling objectives for D05 EC-01 through EC-04. It does not accept technical contracts, event schemas, permissions, providers, staffing, retention, legal hold, deletion, production alerts, deployment or production operation. EC-05–EC-11 are covered separately by D01-W1-EC05-EC11-001; EC-12 by D01-W1-EC12-001.

## 2. Common operating principles

- Authentication, authorization and Owner-reserved denials remain denials even if audit append fails.
- An ambiguous identity/session, grant/revoke, approval, decision or policy transition remains UNKNOWN until exact same-identity state is established.
- No blind retry of a mutation or approval transition after possible commit.
- Do not bypass Owner-only controls or infer approval from a request, review or draft.
- Keep requester/preparer, independent reviewer, CEO, Department Director, authorized executor, evidence custodian and Owner decision-maker distinct.
- Reuse existing incident/outbox/internal notification mechanisms; no parallel exception queue.
- No severity, paging, response-time, retry-count, retention, RTO or RPO values are invented.

## 3. Class-specific operational handling

### EC-01 — Identity, Authentication & Session
- Failed/denied workforce or workload authentication remains denied; audit failure cannot convert denial into a session.
- Session create/revoke and external identity binding/state transitions must preserve exact session/identity IDs and actor/scope.
- If session or identity transition commit is ambiguous, resolve the same identity read-only before retry; no new session or identity binding to mask uncertainty.
- Identity lifecycle transitions remain distinct from permission grant revocation under EC-02; correlate without merging.
- Do not infer user identity from display names or client-supplied actor fields.

### EC-02 — Access, Permission & Authority Changes
- Preserve denial when access/permission audit append fails.
- Grant/revoke and role-permission changes with uncertain commit must be quarantined and resolved by exact grant/mapping ID; no blind re-grant or re-revoke.
- Owner-reserved grants, revocations and authority-rule changes remain Owner-controlled; no operational bypass or automatic privilege seeding.
- If authorization event append is ambiguous, the decision result remains the actual allow/deny result; do not rewrite it to match audit state.
- Distinguish authorization outcome from approval request/decision evidence under EC-03.

### EC-03 — Approval, Decision & Reserved Authority
- A created/submitted/reviewed request is not a final approval. Only the exact final approval evidence and authorized approver state count.
- Preserve requester, preparer, independent reviewer, CEO, Department Director and Owner decision identities separately.
- A rejected final request is represented by its request transition; do not fabricate an ApprovalRecord.
- ApprovalRecord, DecisionRecord, catalog approval case/events, provider-overrun artifact and Company Factory Owner-decision preparation artifact remain separate evidence objects.
- An approval does not automatically activate a catalog package, dispatch a task, provision workforce, spend funds, incorporate a legal entity or send an RFQ.
- If a decision or approval append/commit is ambiguous, preserve UNKNOWN and resolve exact request/version before any dependent action.

### EC-04 — Policy, Governance & Control Configuration
- Owner-only permission catalogue activation/retirement and SoD approval controls remain enforced.
- Policy/permission catalogue/SoD version transitions must not be silently retried or rolled back after ambiguous commit.
- Latest SoD version is authoritative; latest DRAFT or RETIRED state blocks fallback to an older APPROVED version.
- A policy/configuration draft is not active configuration. No automatic activation or rollback is authorized.
- Preserve policy ID/version, scope, supersession and exact approval linkage for operational review.

## 4. Operational acceptance conditions

Before operational acceptance:
1. D02 must complete exact producer, actor/scope and append-failure mapping for each class.
2. Architecture/Security must validate denial-preserving failure behavior and Owner-reserved controls.
3. D04 must review provenance and records lifecycle.
4. Fault-injection evidence must prove ambiguous-commit quarantine and same-identity resolution.
5. AD-040 must independently challenge the evidence; this review is not AD-040.

## 5. Non-authorization

This review grants no identity appointment, permission, role, authority delegation, individual approval, spending, procurement, legal commitment, external outreach, production alerting, credential, retention, legal hold/deletion, deployment or launch authority.

## 6. Conclusion

D01 accepts operational handling objectives for EC-01 through EC-04 with conditions only. Exact runbooks, actor/scope mapping, append failure behavior and fault evidence remain open. This is not operational acceptance of W1 or production readiness.
