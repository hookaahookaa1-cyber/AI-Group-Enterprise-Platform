# TIA D01 — Delegated Operational Disposition for UNKNOWN, Quarantine and Escalation

**Date:** 21 December 2026  
**Status:** APPROVED UNDER OWNER DELEGATION — PROJECT OPERATING MODEL  
**Applies to:** TIA implementation, integration, test and pre-production work  
**Authority:** Explicit Owner delegation in the TIA project conversation  
**Does not authorize:** Production activation, external notification, provider use, paid services, credential issuance, legal/retention commitments or replay/restore of uncertain external effects.

## 1. Decision

The TIA project is currently operated by the Owner and the delegated TIA execution lead. No departmental agents, staffed operational departments, independent reviewer, external on-call rota or separate specialist authority is currently active. The project will therefore not block internal engineering decisions while waiting for an unstaffed role.

The TIA execution lead is authorized to make and implement internal D01/D02/D04/D05 and architecture/security decisions needed to advance the agreed TIA MVP, provided the decision remains within the repository, test, development and pre-production boundary. This is a delegated project decision, not a claim that an independent department or assurance body reviewed it.

The Owner remains the decision-maker for actions requiring a real external person, legal interpretation or representation, a third-party commitment, paid spend, external account/credential authority, production exposure with material business risk, or any other action that cannot be completed solely inside the project boundary.

## 2. Operational roles for the current project

| Function | Current assignment | Boundary |
|---|---|---|
| Project/operational coordinator | TIA execution lead (assistant), under explicit Owner delegation | Maintains status, triage, evidence references and next actions; may not claim human attendance or independent review. |
| Technical executor | TIA execution lead (assistant), or explicitly invoked repository automation | Executes approved internal changes and tests; no external side effects without separate authorization. |
| Evidence custodian | Repository artifacts, exact commit/PR/test-run references; coordinated by TIA execution lead | Preserve source evidence and test results; never turn synthetic evidence into production proof. |
| Owner / reserved decision-maker | Project Owner | Decides external-person, legal, financial, third-party and material production-risk matters. |
| Independent assurance | Not staffed / not part of current delivery loop | Not a prerequisite for delegated internal engineering decisions; never claim independent assurance. |

A self-review by the execution lead plus automated tests is an internal engineering control only. It is not independent assurance.

## 3. Triage and escalation policy

Use the following project severity classes to prioritize engineering work. These are triage labels, not contractual SLAs or production paging commitments.

- **P0 — Stop affected path:** suspected secret/credential exposure, destructive data loss, cross-Business data exposure, integrity/identity corruption, or an uncontrolled external side effect. Stop the affected path, preserve evidence, prevent retries, and notify the Owner in the project conversation before any action that could widen impact. Continue unrelated safe work.
- **P1 — Critical blocked/ambiguous outcome:** a possibly completed external effect with missing acknowledgement, a source/audit identity conflict, an unrecoverable test or migration failure, or a blocker preventing the MVP's end-to-end path. Preserve UNKNOWN/CONFLICT, quarantine only the affected identity/scope, open or update a GitHub issue/PR work item, and escalate to the Owner when a reserved decision is required.
- **P2 — Degraded but contained:** a non-critical integration, observability, retry, or recovery gap with no evidence of an uncontrolled external effect. Record it, assign it to the execution backlog, and continue independent work.
- **P3 — Improvement:** cosmetic, convenience, or low-impact optimization. Defer until it supports an acceptance criterion or removes meaningful operational risk.

No response-time, paging, retry-count, retention, RTO or RPO value is created by this disposition. The current project has no staffed on-call rota or external notification transport.

## 4. UNKNOWN, conflict and quarantine handling

1. Preserve UNKNOWN whenever an operation may have taken effect but the source cannot prove the outcome. UNKNOWN is neither success nor definite failure.
2. Preserve CONFLICT when the same identity is associated with different immutable content, scope or provenance.
3. Quarantine only the affected source operation, event, task, reservation, stream or exact Business scope supported by evidence. Never widen quarantine to unrelated Businesses or services without evidence.
4. Do not blindly retry, replay, release a reservation, settle usage, mint a replacement identity, reset a sequence/epoch, or delete evidence.
5. Read-only investigation must use the original identity and exact scope. An exception message, local cache, filtered absence, void return or synthetic test is not proof of source absence or commit.
6. Resolution requires authoritative same-identity evidence and immutable-content/scope equality. If that evidence is unavailable, retain UNKNOWN/QUARANTINED and record the missing proof.
7. A retry may proceed only where the authoritative source proves non-commit, the source contract supports same-identity retry, exact scope is freshly authorized, and no duplicate external effect can occur.
8. Restore, release of a high-risk quarantine, and any action that could repeat or reverse an external business effect remain Owner-reserved unless a separately approved internal contract explicitly grants a narrower action.

## 5. Work tracking and incident-system boundary

- GitHub issues/PRs are the current project engineering work tracker. They may record severity, owner-delegated decision, exact affected identity (redacted as needed), commit/test references and next action.
- A GitHub issue is not a production incident record, external alert, human acknowledgement, or evidence that a customer/business has been notified.
- Reuse the existing Platform Incident Registry and internal notification inbox only through their trusted application services and only when the required create boundary, exact scope and stable idempotency semantics exist.
- Current source inspection shows that `IncidentApplicationService` supports trusted exact-Business reads and lifecycle transitions, but not trusted incident creation. `InternalNotificationService` supports trusted reads and acknowledge/resolve, but not trusted notification creation. Low-level registry/inbox writes are not an acceptable workaround.
- The SLA breach handler remains specific to its exact event contract. Do not fabricate an SLA event to represent a TIA or audit exception.
- Do not create a parallel exception queue. The next implementation step is to extend the existing trusted incident/notification application boundary with stable source identity, exact-scope authorization, idempotent create-or-confirm semantics and explicit outcome receipts, then prove it with failure-injection and restart tests.
- Local incident or inbox persistence must remain distinct from external delivery and human acknowledgement.

## 6. Owner escalation triggers

Escalate to the Owner only when one of these is actually required:
- a real person must be appointed to operate, review, inspect or respond;
- a legal, regulatory, contractual or records-retention interpretation/commitment is required;
- a paid provider, third-party account, external credential, external message or commercial commitment is required;
- production activation or a material production-risk exception is proposed;
- a restore/replay/settlement/reversal decision could create or repeat a real business effect;
- the decision changes the agreed project vision, business scope or reserved Owner authority.

For an Owner escalation, present the decision in plain language with options, recommendation, consequences, risks and the exact approval/action needed. Do not stop unrelated engineering work.

## 7. Acceptance and non-claims

This disposition is accepted under the Owner's explicit delegation for the current internal TIA project execution model. It resolves the artificial dependency on currently unstaffed departmental decision roles for internal engineering work.

It does **not**:
- close W1/#521, DB2-L/#1358, TIA Production/#455 or any independent assurance gate;
- establish a production incident manager, on-call rota, response SLA or external notification channel;
- implement trusted incident/notification creation, durable cross-system acknowledgement or production recovery;
- prove PostgreSQL authoritative persistence, Foundation destination delivery, independent witness durability, EC-08 typed audit acceptance or production readiness;
- authorize live external source retrieval, provider calls, paid usage, deployment or production activation.

**Next engineering action:** implement the missing trusted, exact-scope, idempotent incident/notification creation boundary by extending the existing application services (not by adding a parallel queue), while preserving the above UNKNOWN and no-blind-retry rules.
