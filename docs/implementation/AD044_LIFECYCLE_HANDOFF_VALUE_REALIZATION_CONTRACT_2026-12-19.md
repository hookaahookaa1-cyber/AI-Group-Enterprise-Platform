# AD-044 lifecycle, handoff and value-realization integration contract

**Date:** 2026-12-19  
**Status:** Design-only integration contract; no runtime, schema, migration or operational acceptance  
**Authority:** Owner-approved AD-044; DEC-GROUP-012; existing AD-009/018/019/029/030/038/041/042 contracts  
**Implementation boundary:** W1 remains open; W2 remains blocked/not accepted. This document does not authorize task-runtime or production changes.

## 1. Purpose

Define the lifecycle boundary after experiment, PoC, prototype and solution-validation evidence has been captured. The contract connects AD-044 decisions to existing Group work, portfolio, approval, legal, finance, records, analytics and knowledge systems without creating a parallel project, task, approval, evidence or analytics store.

The lifecycle is not a single status field. Experiment outcome, innovation decision, work handoff, receiving acceptance, delivery, adoption and value review remain distinct records and decisions.

## 2. Canonical ownership and reuse

| Concern | Canonical owner / record | AD-044 integration rule |
|---|---|---|
| Research and experiment evidence | AD-018 Research / Evidence / Knowledge; existing D03 research records | Reference exact research, experiment, result, PoC, prototype and validation IDs/evidence refs. Do not copy source payloads or create a second evidence store. |
| Strategy, opportunity, portfolio and business case | AD-019 | AD-044 supplies evidence and a decision recommendation. Portfolio priority, investment and initiative ownership remain with AD-019 and its authority. |
| Work item, workflow, approval and handoff | AD-009; Group TaskRecord and HandoffRecord | Use the existing TaskRecord as work-item system of record and HandoffRecord as the cross-task handoff contract. Do not create an InnovationTask or AD-044 approval engine. |
| Risk, policy and decision | AD-016 / AD-017 and Foundation approval records | Resolve applicable risk/control and approval requirements before the corresponding action. Research approval is not spend, contract, development, adoption or production approval. |
| Cost and budget | AD-029 | Cost assumptions and actuals are referenced from governed finance records; no cost or budget authority is created here. |
| Legal, contracts and IP | AD-030 / AD-061 | Rights, confidentiality, background/foreground IP, licensing, publication and partner terms receive the applicable legal review before external or protected action. |
| Records and documents | AD-038 | Retain authoritative records and document versions through the existing records lifecycle. |
| Analytics and value metrics | AD-041 | Metric definitions, observations, aggregation and reporting remain in analytics. AD-044 supplies measurement context and links, not a competing KPI database. |
| Quality and nonconformity | AD-042 | Quality criteria, failed controls and corrective action use the existing quality system. |
| Knowledge and lessons | AD-018 / AD-038; D04 curation | Failed, inconclusive, invalidated and successful learning is retained with provenance and limitations. |

## 3. Decision boundary after validation

The experiment/result status does not determine the innovation decision. A result marked VALIDATED means only that the declared criteria were met within the tested scope and conditions.

The authorized decision owner records one distinct decision:
- **Approved for Development** — evidence supports a development proposal; this is not proof that development started.
- **Approved for Adoption** — an adoption route is approved within its authority; this is not proof of deployment or production activation.
- **Repeat / Redesign** — additional experiment or revised hypothesis/scope is required.
- **Partner** — explore a partnership route, subject to legal, IP, confidentiality, conflict and external-commitment controls.
- **Deferred** — retain the rationale, conditions and review trigger.
- **Rejected** — retain the rationale and evidence; rejection does not erase learning.

The decision record should reference the evidence set, scope, limitations, risk, dependencies, strategic fit, receiving business/owner (if known), resource/cost assumptions, unresolved unknowns, decision authority and timestamp. Do not infer authority from the person who prepared or executed the experiment.

## 4. Handoff contract using existing Group task records

### 4.1 Preconditions

A handoff may be proposed only after:
1. The relevant development/adoption decision exists and its approval requirements are satisfied.
2. A receiving owner/service is identified and has a defined acceptance boundary.
3. A canonical target TaskRecord exists, created through the existing AD-009 task application and authorization path. A proposed target task is not created by the AD-044 domain model.
4. Source and target task IDs, exact Foundation Scope, sending/receiving departments and target service are known.
5. The handoff evidence and acceptance criteria are prepared and reference existing immutable evidence/document versions.
6. Dependencies, cost/resource assumptions, risks, legal/IP constraints and operational obligations are stated or explicitly marked unknown.
7. The SLA due time, recipient owner, correlation ID and idempotency key are supplied by the governed handoff workflow.

If a receiving TaskRecord or authorized recipient does not yet exist, retain the decision as awaiting work-item setup; do not fabricate a target task or mark the handoff accepted.

### 4.2 Existing HandoffRecord mapping

Use the existing `src/group_operating_systems/tasks/handoffs.py::HandoffRecord` fields:

| Handoff field | AD-044 meaning |
|---|---|
| `scope` | Exact Group/Company/Business Foundation scope; no inferred widening. |
| `source_task_id` / `target_task_id` | Existing canonical source and receiving TaskRecord IDs. |
| `source_department_id` / `target_department_id` | Accountable sending and receiving departments. |
| `target_service_id` | Existing receiving service definition. |
| `sender_principal_ref` / `sender_employee_id` | Authenticated sending actor under Foundation. |
| `recipient_owner_ref` | Exact receiving service owner reference. |
| `evidence_refs` | Exact research, result, validation, risk, cost, legal and document references needed for acceptance. |
| `acceptance_criteria` | Observable conditions the receiving owner must verify before accepting the handoff. |
| `sla_due_at` | Agreed response deadline; not a delivery completion promise. |
| `idempotency_key` / `correlation_id` | Governed deduplication and traceability identifiers. |
| `status` / `history` | Existing Proposed, Accepted, Rejected, Cancelled or Escalated handoff lifecycle and actor history. |

Do not add an AD-044-only handoff table, duplicate task IDs, duplicate evidence payloads or a parallel handoff status machine. Where the current HandoffRecord cannot express a required typed relationship, document the gap for the owning AD-009/W2 contract process; do not silently extend runtime contracts in this package.

### 4.3 Receiving acceptance

- **Proposed** means sent for receiving-owner review; it is not acceptance.
- **Accepted** is recorded only by the authorized receiving service owner under the existing handoff lifecycle.
- **Rejected** requires a reason and remains traceable; the sender may revise/re-submit through the governed workflow.
- **Escalated** requires a reason and follows the existing escalation path.
- **Cancelled** is available only under the existing sender authority rule.

Acceptance confirms receipt of the stated scope, evidence and obligations. It does not approve spend, legal commitment, external communication, production deployment or a downstream task action. Any downstream task/assignment is separately authorized through AD-009 and Foundation.

### 4.4 Minimum acceptance checklist

The receiving owner verifies:
- correct receiving business/service and exact scope;
- objective, expected outcome and deliverable are clear;
- source evidence is accessible, version-pinned and sufficiently complete;
- validation scope, environment, limitations and failed/inconclusive findings are disclosed;
- acceptance criteria are testable and not merely aspirational;
- dependencies, risks, controls, unresolved decisions and operational support are visible;
- cost/resource assumptions and funding authority are explicit, including unknowns;
- legal/IP/data/contract/publication obligations are identified and routed;
- ownership for delivery, operations and post-adoption measurement is assigned;
- a baseline and measurement window exist before implementation where value is to be claimed.

## 5. Delivery and adoption are separate gates

After handoff acceptance, the receiving owner uses the canonical project, portfolio, product/service, process or Company Factory route applicable to the decision. AD-044 does not instantiate or run the receiving project.

The following are distinct:
1. Handoff Accepted.
2. Receiving work item/project authorized and created.
3. Development or configuration work started.
4. Delivery output reviewed and accepted under its owning workflow.
5. Applicable security, legal, quality, change and release approvals completed.
6. Production/adoption action separately authorized and executed.
7. Adoption operationally confirmed by the receiving owner.

No prior state implies the next. A successful prototype, an accepted handoff or an approved development decision is not production readiness.

## 6. Value-realization measurement contract

### 6.1 Ownership

AD-041 remains the system for metric definitions, observations, aggregation and analytics. AD-029 remains authoritative for financial amounts and cost records. AD-044 records the innovation context and references the governed metric/measurement evidence; it does not create a second metric ledger.

### 6.2 Required measurement specification before implementation

For each material expected benefit, define:
- metric ID/reference, name, definition, unit and calculation method;
- baseline value, baseline period, source and evidence reference;
- target or expected range only where an accountable owner has approved one;
- measurement population, denominator, exclusions and segmentation;
- intended benefit owner and expected realization window;
- attribution assumptions and material external factors;
- measurement frequency and responsible data/metric owner;
- known data-quality limitations and confidence.

No target, baseline or ROI is invented when source data is absent. If the baseline is unavailable, record that limitation and do not claim realized value until an approved baseline or alternative measurement method is established.

### 6.3 Post-implementation review

After adoption, compare actual observations with the approved baseline over a stated period. Record:
- actual value, unit, period, method and source evidence;
- variance against baseline and target (if any);
- realized benefit and attributable share, with assumptions;
- actual cost/resource consumption from canonical finance/operations records;
- adverse effects, quality issues, risk changes and unintended consequences;
- adoption/use level and denominator;
- confidence, limitations and unresolved data gaps;
- decision: continue, optimize, scale subject to approval, pause, reverse or close.

Forecast benefit, experiment result and realized post-adoption value are three different evidence classes. Do not present a forecast or synthetic test result as realized commercial or operational value.

### 6.4 Candidate measures

Use AD-044's candidate measures only with explicit definitions and denominators: conversion to development/adoption, adoption rate, value realization, resource efficiency, time to validated learning, experiment evidence completeness, outcome distribution and lessons captured from failed/inconclusive experiments. Targets are not prescribed by this contract.

## 7. Lessons and closure

D04 curates reusable learning through existing AD-018/038 services. Preserve:
- original hypothesis and version;
- experiment/PoC/prototype/validation outcome;
- exact tested scope, environment, method and evidence refs;
- failed, inconclusive or invalidated findings and their limitations;
- decision and handoff rationale;
- receiving-owner feedback;
- post-adoption measurement and unintended outcomes.

An innovation item may be closed only through its owning lifecycle, with outstanding handoff, legal/IP, finance, records, risk and value-review obligations resolved or explicitly transferred. Do not close the underlying research record merely because a receiving project was created.

## 8. Roles and separation

- D03 owns research method, experiment design, evidence synthesis and limitations.
- D07 coordinates strategic/venture interpretation and portfolio alignment.
- D02 implements approved technical work within its engineering gates.
- D01 evaluates operating integration and receiving workflow.
- D06 validates cost/resource assumptions and finance references.
- D05 routes applicable legal, regulatory, policy, IP and contracting review.
- D08 contributes market/customer/commercial adoption evidence.
- D04 curates knowledge and lessons.
- The relevant Business/Service Owner accepts the handoff and owns delivery/adoption operations.
- Owner retains reserved strategic, structural, spending and external-commitment authority.

Where materiality/risk requires independent evaluation, the review must be genuinely separate from preparation/execution and follow the applicable governance controls. Do not fabricate multi-actor approval or independent review where no authorized reviewer exists; route the gap to the actual authority.

## 9. State separation and transition matrix

| Object | State / event | Permitted next step | Must not imply |
|---|---|---|---|
| Experiment result | Validated / Failed / Inconclusive / Invalidated | Decision review, repeat/redesign or close research record | Development/adoption approval |
| Innovation decision | Approved for Development / Adoption | Prepare authorized receiving work item and handoff | Work has started or production is approved |
| Handoff | Proposed | Receiving owner review | Acceptance |
| Handoff | Accepted | Receiving lifecycle may proceed under its own authority | Spend, contract or production authorization |
| Delivery | In progress / output submitted | Owning workflow review and acceptance | Adoption or value realization |
| Adoption | Separately authorized and operationally confirmed | Start post-adoption measurement | Benefit already realized |
| Value review | Baseline/actual comparison complete | Continue, optimize, scale subject to approval, pause, reverse or close | Unmeasured forecast is realized value |

## 10. Dependencies, blockers and acceptance evidence

This contract is design-only. Implementation of cross-system handoff or task orchestration remains subject to W1 exit and the authorized W2 entry gate. Existing handoff/task reference components do not establish a complete shared execution runtime or operational acceptance.

Before implementation, the owning departments must confirm:
- exact typed references between AD-044 evidence, decision, TaskRecord, HandoffRecord and receiving project/portfolio records;
- required approval/policy checks and separation-of-duties conditions;
- receiving-owner acceptance/rejection and recovery behavior;
- exact-scope authorization and audit evidence;
- baseline/actual metric lineage and data-quality controls;
- post-adoption review and knowledge-curation ownership.

Acceptance evidence must include representative accepted/rejected handoffs, duplicate/idempotency and concurrency behavior, authorization-denial tests, failure/recovery tests, exact-scope checks, evidence accessibility, measurement lineage and exact-head CI. No claim of operational acceptance follows from this design document.

## 11. Explicit non-authorization

This document does not authorize:
- new persistence, database tables, migrations, APIs, events or runtime composition;
- new project, task, approval, handoff, evidence, portfolio, analytics or knowledge systems;
- experiment execution, external provider activation, production data or production changes;
- spending, procurement, investment, contracts, legal formation or external commitments;
- publication, commercialization, adoption, release or deployment;
- closure of W0/W1/W2 or any other phase/gate.

The immediate implementation boundary is limited to the already approved, non-persistent AD-044 domain records in PR #1758. Any future cross-system implementation must follow the owning architecture, W1/W2 gates and reserved Owner approvals.
