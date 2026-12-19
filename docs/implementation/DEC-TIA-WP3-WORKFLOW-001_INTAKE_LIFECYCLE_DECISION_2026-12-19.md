# TIA WP-3 Intake Workflow and Lifecycle Decision

**Decision ID:** DEC-TIA-WP3-WORKFLOW-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL WORKFLOW BASELINE ONLY  
**Work:** Issue #1053; WP-3 Capability-Led Intake  
**Related:** DEC-TIA-WP3-INTAKE-001; DEC-TIA-DATA-002; DEC-AUTH-004; TIA-DEC-2026-12-10-01; W1/#521.

## 1. Authority and scope

The assistant records this bounded workflow decision from the D01 Operations perspective under DEC-AUTH-004, while also respecting EMP-001's TIA commercial Data Owner accountability and D07's canonical Group opportunity boundary.

This is one assistant interim role-substitution decision, not a separate D01 Agent/human approval or independent assurance. It defines a conceptual lifecycle for TIAIntakeSignal only. It does not define runtime workflow code, task APIs, permissions, persistence, audit events, retention, automatic classification, external actions or production activation.

## 2. Workflow principles

1. A TIAIntakeSignal is a research/intake item, not a TradeRequest, Offer or D07 OpportunityRecord.
2. Intake workflow status is separate from claim assessment, counterparty verification, source freshness and legal review outcomes.
3. No workflow status implies verified capability, buyer demand, qualified opportunity, legal eligibility, stock, availability, capacity or willingness to transact.
4. Missing information may park the affected signal or analysis; it must not block unrelated TIA requests or other signals.
5. Every transition must be attributable and evidence/reason-backed. No silent status promotion.
6. A signal may be researched without inventing a buyer, problem, quantity, price, forecast or TradeRequest.
7. D07 review is a hand-off, not an automatic opportunity creation or stage transition.
8. Retention/archive/deletion is not inferred from workflow closure; it remains subject to D05 policy and W1 technical controls.

## 3. Conceptual lifecycle states

| State | Meaning | Permitted next states |
|---|---|---|
| RECEIVED | A candidate signal has been captured for triage, subject to an approved handling path. | TRIAGE |
| TRIAGE | Check exact scope, source attribution, relevance, obvious duplicates, missing data and handling restrictions. | RESEARCH, PARKED, REJECTED, CLOSED_NO_ACTION |
| RESEARCH | Gather and preserve relevant source/evidence observations; develop explicit hypotheses without converting them to facts. | EVIDENCE_REVIEW, PARKED, REJECTED |
| EVIDENCE_REVIEW | Assess individual claims/dimensions, provenance, conflicts, temporal meaning and permitted commercial use. | RESEARCH, PARKED, READY_FOR_D07_REVIEW, REJECTED |
| PARKED | Work is paused pending a named evidence/input/policy dependency; record what is missing and what resumes the work. | TRIAGE, RESEARCH, EVIDENCE_REVIEW, REJECTED, CLOSED_NO_ACTION |
| READY_FOR_D07_REVIEW | A candidate hand-off package is prepared for D07 consideration; it is not a D07 opportunity and does not imply acceptance. | EVIDENCE_REVIEW, PARKED, CLOSED_NO_ACTION |
| REJECTED | The signal is not suitable for the defined TIA research purpose; record reason and supporting evidence. | No ordinary forward transition; reopening requires a new attributable decision and new evidence. |
| CLOSED_NO_ACTION | TIA intake work is complete without D07 hand-off or further action; this is workflow closure only. | Reopen only through a new attributable decision and new evidence. |

No VERIFIED, QUALIFIED_OPPORTUNITY, D07_CREATED, PROMOTED, CONTRACTED or AVAILABLE state is part of the TIA intake lifecycle.

A future LINKED_TO_D07 reference may be added only after the D07 representation/link contract and W1 controls are accepted. It is not selected as a current state.

## 4. Transition controls

### RECEIVED → TRIAGE
Requires a source or originating context, capture time, exact known scope, and an approved handling path. If the source's rights/classification/purpose do not permit capture, do not persist the signal; hold outside the runtime path pending D05/Owner decision.

### TRIAGE → RESEARCH
Requires an in-scope research question, a named internal task owner/queue under D01 workflow, and a source/evidence plan. A possible duplicate is linked for review; no destructive merge is automatic.

### TRIAGE / RESEARCH / EVIDENCE_REVIEW → PARKED
Requires an explicit blocker reason and resume condition, such as missing source, unclear geography, unresolved attribution, missing evidence, legal-review dependency or W1/policy gate.

### RESEARCH → EVIDENCE_REVIEW
Requires preserved source references/wording, observation and collection times, scope and explicit unknown/conflict markers. Research completion does not mean evidence is sufficient.

### EVIDENCE_REVIEW → READY_FOR_D07_REVIEW
Requires all of the following:
- the signal has a coherent source/evidence narrative and exact scope;
- claims, facts, hypotheses, inferences, unknowns and conflicts are distinguished;
- no buyer/problem/quantity/forecast is fabricated;
- D07's current required fields and evidence entry criteria can be truthfully satisfied or a D07-approved capability-led representation exists;
- the hand-off does not rely on an unresolved legal/professional conclusion;
- the future TIA–D07 reference contract is available and accepted.

Until the D07 representation/link contract exists, the transition is not executable; keep the item in EVIDENCE_REVIEW or PARKED.

### Any active state → REJECTED / CLOSED_NO_ACTION
Requires a reason and attributable decision. Rejection/closure does not authorize deletion, nor erase evidence/history. Retention and destruction follow separately approved D05 policy.

## 5. D01 task and hand-off rules

- Research tasks are scoped to the signal and its exact Group/Company/Business context.
- Task status and signal status are distinct; completing a task does not automatically advance the signal.
- A hand-off must state the question for D07, evidence supplied, unknowns/conflicts, scope, and requested decision.
- D07 acceptance/rejection is a separate outcome. No D07 decision is fabricated by the TIA workflow.
- Repeated work is avoided by reusing existing Group task/workflow records when semantically appropriate; no parallel task master is created.
- Notifications are not the system of record.
- No signal transition dispatches outreach, supplier contact, RFQ, procurement, negotiation, contract, payment or external commitment.

## 6. Audit and implementation boundary

For future runtime acceptance, every transition must preserve:
- signal ID and version;
- prior and next state;
- exact scope;
- acting trusted principal and role/purpose;
- transition time;
- reason and evidence references;
- source/evidence state and relevant blocker;
- idempotency/concurrency result;
- durable audit acknowledgement and read-back.

These are requirements only. W1/#521 remains OPEN/BLOCKING; no runtime persistence, workflow API, permission or audit producer is authorized by this decision. DB2-L/#1358 and production/#455 remain separate gates.

## 7. Decision

**DEC-TIA-WP3-WORKFLOW-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL WORKFLOW BASELINE ONLY.**

This closes the routine D01-perspective conceptual lifecycle design for TIAIntakeSignal. It does not claim independent D01 assurance, authorize implementation, select retention/deletion policy, or change D07's canonical opportunity lifecycle.


## 8. Pure lifecycle implementation follow-through — 2026-12-19

The conceptual state graph in this decision is implemented as a pure function in `src/tia/intake/lifecycle.py` under `DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001`. It returns a new immutable signal and an in-memory transition-intent containing prior/next version, source/target status, actor, time, reason, evidence references and optional hand-off reference.

This does not persist a transition, create a durable audit event, establish trusted actor identity, provide idempotency/concurrency, or prove a commit. W1/#521 remains blocking for those controls and any workflow API/runtime activation. TIA Operational Acceptance run 50401037348 passed the focused lifecycle tests at the recorded head.
