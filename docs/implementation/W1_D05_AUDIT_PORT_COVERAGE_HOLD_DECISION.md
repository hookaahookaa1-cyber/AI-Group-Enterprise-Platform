# D05-W1-SOURCE-PORT-001 — Audit Port Coverage Hold & Classification Boundary

**Date:** 2026-12-05  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 interim D05 decision-surrogate delegation; DEC-W1-001 responsibility allocation  
**Status:** APPROVED — conservative interim classification hold only  
**Scope:** Newly identified audit-like Protocols and source ports outside the bounded D05 EC-01–EC-12 action lists  
**Evidence:** W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md; current-main source inspections listed there

## 1. Decision

D05 confirms that the existing EC-01 through EC-12 policy-class boundaries remain unchanged until a separate source-backed D05 extension decision is recorded.

Newly identified audit-like Protocols and non-Foundation source ports must not be silently treated as already covered by an existing class merely because their names or business purpose appear related. A Protocol declaration or injected audit sink does not prove a concrete authoritative source, durable persistence, complete event coverage or a policy-class assignment.

This is a conservative coverage hold. It prevents unreviewed scope expansion; it does not create a new policy class or declare the candidate sources legally insignificant.

## 2. Candidate mapping for review only

| Candidate source family | Candidate relationship for D05 review | Current disposition |
|---|---|---|
| CloudRun WorkloadExchangeAuditSink (issued/denied) | EC-01 Identity, Authentication & Session | Candidate only; not included in current EC-01 action list |
| TaskCreationAuditSink / TaskTransitionAuditSink | EC-07 Workflow, Task & Operational Output | Candidate only; requires bounded source/action and sink review |
| TaskOutputAuditSink | EC-07 | Already identified as a D05 EC-07 condition; concrete sink remains NOT PROVEN |
| HandoffAuditSink / OperationsReadAuditSink / EvaluationRunAuditSink | EC-07 | Candidate only; not included in current EC-07 action list |
| TalentProfileAuditSink / AgentCapabilityProfileAuditSink | Workforce/talent record family | UNCLASSIFIED; no current D05 class assignment |
| TalentMatchAuditSink / AgentCapabilityMatchAuditSink | Workforce matching/assignment decision evidence | UNCLASSIFIED; no current D05 class assignment |
| ReconciliationAuditSink | EC-09 Provider, Model & Usage Accounting | Candidate relationship only; concrete sink/actor resolver remains NOT PROVEN |
| TIA ToolAuditSink / FoundationRegistryToolAuditSink | EC-08 TIA Commercial Process & Tool Activity | Existing bounded EC-08 mapping; composition and actor binding remain subject to existing conditions |
| GroupToolAuditSink / FoundationWitnessedGroupToolAuditSink | EC-10 Group Tool Execution & Witness Proof | Existing bounded EC-10 mapping; this is not a Foundation AuditEvent bridge |

The candidate relationships are not approvals to include those actions in the D05 class catalogue. No source outside the current bounded decision lists is silently included by this table.

## 3. Required evidence for any future extension

Before a candidate action is added to an existing class or a new class is proposed, D05 requires:

1. Exact source file, producer call sites, dynamic action values and alternate/pre-Service branches.
2. Source-of-record and concrete sink/adapter/runtime composition; Protocol-only dependencies must be marked NOT PROVEN.
3. Trusted actor/principal/employee/role/worker and exact Group/Company/Business scope provenance.
4. Operation outcome versus audit append acknowledgement, transaction boundary, idempotency and UNKNOWN behavior.
5. Payload minimization and sensitive workforce/commercial/credential fields.
6. D01 operational handling, D04 records lifecycle and Architecture/Security technical review.
7. AD-040 independent assurance after the contract and evidence are reconciled.

D05 will record any class extension as a new versioned decision. No policy-class assignment may be inferred from method names, package location or a test fake.

## 4. Non-authorization

This decision does not:
- approve or add EC-13 or any other new class;
- expand EC-01–EC-12 action coverage;
- grant HR/workforce/task/operations/audit-history permissions;
- approve a concrete audit sink, adapter, database, schema, provider or bridge;
- set sensitivity labels, retention, legal hold, deletion, export or data-residency policy;
- authorize runtime implementation, replay, restore, deployment, production activation or launch.

**Disposition:** APPROVED as a conservative classification hold. The candidate source inventory remains BOUNDED / INCOMPLETE. W1/#521 remains OPEN and W2 remains BLOCKED pending W1 acceptance.
