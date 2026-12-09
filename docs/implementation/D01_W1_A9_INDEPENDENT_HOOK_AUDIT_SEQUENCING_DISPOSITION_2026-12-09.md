# D01-W1-A9-001 — Independent Reconciliation-Hook and Terminal UNKNOWN-Audit Sequencing

**Decision date:** 2026-12-09  
**Department:** D01 Operations & Organizational Management  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** ACCEPT-WITH-CONDITIONS — bounded operational sequencing only  
**Scope:** TIA ToolBroker post-adapter-entry failure path; invocation ledger transition, provider-specific reconciliation hook and terminal Foundation `outcome_unknown` audit attempt  
**Related:** FND-061; A9; `W1_A9_D01_UNKNOWN_BUSINESS_AND_AUDIT_OUTCOME_REVIEW_2026-12-09.md`; `W1_D01_D02_INDEPENDENT_HOOK_AUDIT_FAILURE_REVIEW_2026-12-09.md`; `W1_D01_MARK_UNKNOWN_LEDGER_TRANSITION_CONTRACT_REVIEW_2026-12-09.md`; Owner-selected Option A in `W1_A9_D02_RECONCILIATION_HOOK_DECISION_OPTIONS_PACKET_2026-12-09.md`; Issue #521.

## 1. Decision

D01 accepts with conditions **independent reconciliation-hook and terminal UNKNOWN-audit attempts after the exact invocation ledger has been proven to be in the same invocation's non-replayable `outcome_unknown` state**.

This selects Option 2 from the D01/D02 independent hook/audit sequencing review for the bounded operational ordering question:

1. Prove the exact invocation identity `(task_id, tool_ref, idempotency_key)` has transitioned from `started` to `outcome_unknown`, or use an exact same-identity read-back only if D02 separately accepts that idempotent confirmation rule.
2. Keep the business outcome UNKNOWN and the invocation non-replayable.
3. Attempt the existing source-specific reconciliation hook and capture its bounded outcome.
4. Regardless of whether that hook succeeds or fails, attempt the terminal Foundation `outcome_unknown` audit append.
5. Preserve the reconciliation-case outcome and audit-delivery outcome as separate facts. Neither may overwrite or imply the other.
6. If the audit append throws or its acknowledgement is ambiguous, retain audit delivery as UNKNOWN until exact same-event evidence resolves it. Do not infer REJECTED from an exception.
7. Do not automatically replay the provider operation, release the invocation claim or create a replacement event/operation identity.

This decision concerns D01 operational sequencing only. It does not accept the D02 ledger-transition API, hook descriptor, caller-visible exception contract, append acknowledgement contract or runtime implementation.

## 2. Why this ordering is selected

Current-main source revalidation confirms:

- `ToolBroker.invoke` calls `invocation_ledger.mark_unknown(...)` after adapter entry and before the optional hook.
- The current structural hook receives the original exception object.
- If the hook raises, ToolBroker immediately raises a normalized error and does not attempt the terminal `outcome_unknown` audit append.
- If the hook succeeds, ToolBroker attempts the terminal audit append; if that append raises, the caller receives a separate normalized error.
- `SQLiteTIAToolInvocationLedger.mark_unknown` conditionally updates only a `started` row but does not inspect `rowcount` and returns `None`; it therefore does not prove that exactly one expected transition occurred.
- The current Foundation audit sink does not provide typed append acknowledgement or exact-event read-back.

The independent-attempt ordering better preserves the three distinct facts: business invocation remains UNKNOWN, reconciliation-case creation may succeed/fail/be unknown, and terminal audit delivery may independently succeed/fail/be unknown. A hook failure must not suppress a separate evidence attempt once the ledger transition is proven.

## 3. Operational state separation

| Dimension | D01-required interpretation |
|---|---|
| Business invocation | `UNKNOWN` after adapter entry unless authoritative source evidence proves a different result; never infer NOT_EXECUTED from hook/audit failure. |
| Invocation ledger | `OUTCOME_UNKNOWN` only when exact transition proof exists; otherwise `TRANSITION_UNCONFIRMED` / quarantined and non-replayable. |
| Reconciliation case | `CREATED`, `FAILED`, or `UNKNOWN`; a case failure does not alter the business outcome. |
| Terminal audit delivery | `ACKNOWLEDGED`, `REJECTED_CONFIRMED`, `UNKNOWN`, or `NOT_ATTEMPTED`; append exception is not proof of absence. |
| Operator posture | Hold/quarantine until same-identity evidence and fresh authorization support resolution. |

A successful hook does not establish audit delivery. A successful audit append does not establish reconciliation-case creation. Neither one proves the provider effect. Incident existence, if later proven, does not prove technical resolution or external notification delivery.

## 4. Conditions and boundaries

1. **Ledger transition proof first.** The current void `mark_unknown` return is not accepted as proof. D02 must define exactly-one-row transition proof and whether already-UNKNOWN exact read-back is an idempotent confirmation. Missing, conflicting or ambiguous rows remain transition-unconfirmed and non-replayable.
2. **No unproven hook invocation.** Do not invoke the provider reconciliation hook as if the business ledger were durably UNKNOWN when transition proof is missing. D02 must define the safe quarantined behavior for transition-unconfirmed state.
3. **Independent evidence attempts.** After the exact UNKNOWN transition is proven, hook failure must not suppress the terminal UNKNOWN audit attempt. Preserve each result independently.
4. **Bounded failure handoff.** The hook must not receive arbitrary raw exception objects, messages, args, context or traceback by default. Follow the Owner-selected Option A direction only after D02/D04/D01 and Architecture/Security accept the exact closed descriptor and its source-specific validation. This decision does not define descriptor fields or limits.
5. **Caller-visible precedence remains D02-owned.** D01 does not select which normalized error wins when the invocation, hook and audit all fail, nor does it approve exception chaining/context suppression. D02 must define this deterministically without leaking unapproved data.
6. **No new operational infrastructure.** Reuse the existing provider-specific hook, Foundation sink, invocation ledger and governed incident/outbox/notification systems. This decision creates no new service, queue, port, store, alert channel, permission or composition root.
7. **No invented operational targets.** No severity thresholds, retry budgets, paging targets, response-time objectives, RTO/RPO, retention duration, staffing/on-call commitment or external delivery guarantee is selected.
8. **No production claim.** The current source/test path is a reference implementation. This decision does not establish a production ledger, durable Foundation store, trusted incident creation, external notification delivery or independent failure domain.

## 5. Minimum fault-injection evidence

Before implementation acceptance, tests must prove at least:

| Case | Required operational result |
|---|---|
| Ledger transition confirmed; hook succeeds; audit succeeds | Business remains UNKNOWN; hook and audit separately confirmed; no replay. |
| Ledger transition confirmed; hook fails; audit succeeds | Business remains UNKNOWN; case failure and audit success both observable. |
| Ledger transition confirmed; hook succeeds; audit rejects before commit | Business remains UNKNOWN; audit status is REJECTED only with definitive source proof; no replay. |
| Ledger transition confirmed; hook fails; audit rejects | Both failures independently represented; no automatic replay. |
| Ledger transition confirmed; hook fails; audit commits but acknowledgement is lost | Hook failure and audit UNKNOWN remain distinct; same-event reconciliation only; no duplicate. |
| Ledger transition unconfirmed / zero rows / conflicting terminal row | No false claim of durable UNKNOWN; remain non-replayable/quarantined; no provider replay. |
| Ledger commit succeeds but method response is lost | Do not infer rejection; exact same-identity read-back or remain transition UNKNOWN. |
| Process restart after provider entry | Preserve the same invocation identity and non-replayable posture; no replacement identity or blind replay. |

The exact event identity, immutable equality, append COMMITTED/REJECTED/UNKNOWN semantics and read-back tests remain under D02's separate contract.

## 6. Required cross-department inputs

- **D02:** exact ledger transition proof, hook descriptor/interface, independent attempt orchestration, caller-visible error precedence, typed Foundation append acknowledgement and exact-event read-back.
- **D04:** source-record minimization and bounded failure metadata. D04-W1-EC08-002 is a bounded input for the EC-08 source record; broader exception/telemetry sinks remain separately reviewed.
- **D05:** exact actor/effect and event-class policy; no role-only actor or candidate producer is promoted by this D01 decision.
- **Architecture/Security:** hostile adapter/hook reachability, exception sinks, exact scope, common-mode/failure-domain assumptions and source-specific security review.
- **AD-040:** any retained assurance scope remains separate; this internal D01 decision is not independent assurance.

## 7. Non-authorization and status

This decision does not authorize runtime changes, tests as an implementation, schema/API changes, permissions, providers, credentials, keys, telemetry, retention/export, replay, restore, deployment, production activation, external provider calls, spending, buyer/supplier outreach or RFQ dispatch.

It does not close A9, FND-061, D02, D04, Architecture/Security blockers, GAP-06/GAP-07 or W1/#521. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2.

**Disposition:** ACCEPT-WITH-CONDITIONS for the D01 operational sequencing of the exact post-entry UNKNOWN path only.
