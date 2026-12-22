# D01 EC-08 — Owner Operational Decision Brief

**Date:** 22 December 2026  
**Baseline:** `main` after PR #1933, code baseline `560e4418d048f5dcf3562367fa5656821fda60a8`  
**Status:** OWNER INTERIM DISPOSITION ACCEPTED / NOT D01 ACCEPTANCE / NO RUNTIME AUTHORIZATION  
**Related:** #521, #1358, #455; `EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`; `TIA_D01_UNKNOWN_OPERATIONS_CURRENT_MAIN_CLOSURE_MATRIX_2026-12-18.md`; D02 Owner decision `TIA-DEC-2026-12-21-05`.

## 1. Purpose and decision boundary

The EC-08 cross-domain package records D02's bounded Owner selection, D04's conditional records/provenance disposition and D05's conditional actor/effect disposition. D01 operational acceptance remains open. This brief translates the current project operating reality into a conservative interim operating model for the Owner to accept or change.

This is **not** an independent D01 department sign-off, not a Foundation or Architecture/Security acceptance, and not authorization to implement the PostgreSQL typed-audit adapter or activate production.

## 2. Source-grounded current state

- **D02:** Owner selected all nine bounded D02 dispositions for the exact producer action `tia.tool.invoke`; the selected source rows are the eight existing ToolBroker transitions. No concrete event-ID preimage/algorithm, final immutable projection or Foundation API mapping was selected.
- **D04:** `D04-W1-EC08-002` is ACCEPT-WITH-CONDITIONS for records/provenance minimization only. Numeric bounds, canonicalization/version, retention, legal hold, deletion, historical read/export and final field allowlist remain open.
- **D05:** `D05-W1-EC08-001` is APPROVE-WITH-CONDITIONS for the exact actor/effect policy. Policy-bound READ_ONLY is FOUNDATION_ONLY; policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT are WITNESS_REQUIRED; role-only actor attribution remains UNKNOWN / NOT_PROVABLE.
- **D01:** no accepted operational owner/queue, severity/SLA, alert/escalation route, operator authority, exact resolution evidence or restart runbook is established. The D01 current-main matrix is source reconciliation, not acceptance.
- **Foundation + Architecture/Security:** the concrete authoritative PostgreSQL API, typed receipt, exact primary read-back, complete-absence proof, caller-owned transaction behavior, restore/failover and failure-domain evidence remain open.
- **PR #1932:** proves bounded PostgreSQL incident-projection recovery through `TIAAgentTaskWorker.run_once` using actual PostgreSQL task/reconciliation/incident/notification stores and Foundation workforce enumeration. Foundation workload authorization and the synthetic recipient queue remain controlled test dependencies. It does not implement EC-08 typed audit or prove live Foundation authentication/notification delivery.

## 3. Recommended interim operating model — Owner-only, fail-closed

This recommendation matches the fact that the project currently has one active human Owner and no staffed D01 operations team or independent reviewer.

### 3.1 Ownership and authority

- **Operational state owner / final case owner:** the TIA Owner (human).
- **Technical custodian:** TIA Technical & Programming Lead (ChatGPT) may collect repository evidence, inspect authorized records, maintain the runbook and prepare a resolution recommendation. It is not a human principal, independent reviewer or approval authority.
- No other employee, operator, queue owner or on-call person is assumed.
- Final resolution of a business-effect, provider, settlement, approval or external-action ambiguity remains with the Owner under the existing governed authority path.

### 3.2 Queue, notification and service level

- No production `D01_OPERATIONS_REVIEW` queue is considered staffed or configured by this brief. Its use in tests is synthetic only.
- No automated email, external alert, page, webhook or other notification transport is authorized.
- Escalation is manual to the Owner through the project conversation until an approved operational channel exists.
- No numeric response SLA, retry target or on-call coverage is claimed. Record case age for visibility only; aging does not authorize automatic closure or replay.
- Do not create a production incident/notification projection until the caller has an explicitly accepted severity and a real authorized recipient/queue. The severity and recipient remain explicit caller policy, not inferred defaults.

### 3.3 Inspection and evidence custody

- Inspection is read-only and restricted to the exact Business scope and exact task/invocation/case identity.
- Preserve worker ID, role ID, principal ID, employee ID, task ID, attempt ID, tool ID, invocation idempotency key, payload digest/version, provider/reservation references, source event identity and observed timestamps as distinct facts.
- Do not retrieve or persist raw tool payloads, serialized tasks, provider responses, credentials, secrets, approval-evidence content, exception text or stack traces as audit metadata.
- A role ID is not a person. A single opaque scope key is not proof of full Group/Company/Business ancestry.

### 3.4 Resolution evidence and permitted actions

A dimension remains UNKNOWN until its own authoritative evidence is available. Resolution requires the same source identity, full immutable-content equality, authoritative primary read-back and a proof of complete absence where absence is claimed. Filtered listing, cache miss, replica lag, exception text, void return or unavailable database is not proof.

Permitted interim actions:
1. Preserve the original identity and state.
2. Quarantine/hold the affected invocation or audit append.
3. Collect exact-scope read-only evidence.
4. Record which independent dimension is known, rejected or UNKNOWN.
5. Prepare a recommendation and route it to the Owner.

Not permitted from inspection or a local exception alone:
- re-invoke a provider or adapter;
- mint a replacement event ID or case identity;
- release a reservation, settle usage or assert no business effect;
- override approval, permission or scope;
- send an external communication or make a commercial commitment;
- close an UNKNOWN case without same-identity authoritative evidence.

### 3.5 Restart and recovery

- The existing recovery runner is invoked after each TIA worker batch, including an empty batch, and rechecks the exact Business assignment before per-case processing.
- A worker restart can re-scan durable OPEN cases; projection remains idempotent. This is bounded worker-loop behavior, not a scheduled daemon or guaranteed periodic service.
- If no worker process is running, no automatic recovery or SLA is claimed. The case remains OPEN for the Owner.
- No second queue, scheduler, processed marker or speculative recovery store is introduced.

### 3.6 Error precedence

Keep these states independent: provider/business effect, invocation ledger, reconciliation-case creation, Foundation audit append/read-back and usage/settlement.

- Start-audit REJECTED or UNKNOWN: do not enter the adapter; retain the exact claim/identity for resolution.
- After adapter entry: preserve the provider result or UNKNOWN result. A terminal audit failure never authorizes repeating the provider effect.
- A reconciliation-hook failure does not suppress the separate terminal audit attempt.
- `ALREADY_UNKNOWN` repeats neither downstream attempt automatically.
- Caller diagnostics should expose bounded reason codes and each dimension's state, never raw exception/traceback/payload/secret material.

## 4. Cached READ_ONLY replay while a prior terminal append is UNKNOWN — Owner choice

The Owner-selected D02 scope includes the existing `idempotent_replay` source row. Current source can return an already-completed cached READ_ONLY result without re-entering the adapter, while attempting a distinct replay observation. That later observation does not resolve the earlier terminal append ambiguity.

Two bounded policies are available:

| Option | Operational rule | Consequence |
|---|---|---|
| **A — permit constrained cached retrieval (recommended)** | Revalidate the exact actor and scope; return only the already-cached result of the completed READ_ONLY invocation; do not re-enter the adapter; record a distinct replay observation with its own stable identity; keep the earlier terminal append UNKNOWN until its own exact read-back resolves it. | Preserves the observed source behavior and D02-selected replay row without repeating the provider effect. Requires D01/D02 to accept the observation identity and its own append ambiguity handling before activation. |
| **B — hold cached retrieval** | Do not return the cached result while the earlier terminal append remains UNKNOWN; release it only after exact authoritative resolution of that append. | Stricter fail-closed posture, but changes the observed source behavior and reduces read availability. Requires an explicit runtime change and acceptance. |

Neither option is implemented or authorized by this brief.

## 5. D01 disposition recommendation

Adopt the Owner-only interim operating model in §3, with Option A in §4 as the preferred future policy, subject to the required D01/D02 and Foundation/Architecture-Security acceptance.

This would resolve the immediate ambiguity about who receives an UNKNOWN case without inventing a staffed queue, SLA or external alert service. It would **not** close all D01 requirements: D04 lifecycle/retention, exact typed audit receipt/read-back, Foundation transaction/failure-domain acceptance, live alert delivery, restore drills and independent assurance remain separate gates.

## 6. Owner decision — ACCEPTED 22 December 2026

The Owner explicitly approved both recommended interim dispositions in the project conversation on 22 December 2026:

1. **Ownership/operations — ACCEPTED:** adopt the temporary Owner-only fail-closed model in §3. The Owner is the sole human operational case owner. No staffed queue, external alert transport, numeric SLA or on-call coverage is assumed or created.
2. **Cached READ_ONLY replay — OPTION A ACCEPTED:** after fresh exact-actor/scope authorization, permit retrieval of only the already-cached result of the completed READ_ONLY invocation; do not re-enter the adapter or repeat the provider effect; record a distinct replay observation with its own stable identity; keep the prior terminal append UNKNOWN until that same append identity is resolved through authoritative evidence.

This is an accepted **interim Owner operating disposition**. It is not independent D01 acceptance, Foundation acceptance, Architecture/Security acceptance, or authorization to activate runtime behavior. The selected policy must still be reconciled with the final EC-08 typed-audit contract and required cross-domain acceptances before implementation/activation. Until then, the running system's behavior remains unchanged and UNKNOWN remains open under the existing fail-closed behavior.

## 7. Explicit non-authorization

This brief records the Owner's interim operating disposition only; it changes no code, schema, API, permission, credential, provider, retention rule, notification transport, external commitment, deployment or production state. It does not close #521, #1358 or #455. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.
