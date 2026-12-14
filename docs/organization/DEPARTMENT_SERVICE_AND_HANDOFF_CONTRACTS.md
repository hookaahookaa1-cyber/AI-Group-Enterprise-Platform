# AI Group Department Service & Handoff Contracts

**Contract set:** AG-DSHC-001  
**Version:** 1.0.0  
**Status:** Approved under Owner-delegated interim departmental decision-surrogate authority — internal operating/interface design only  
**Decision date:** 14 December 2026  
**Applies to:** D01–D09, AI Group shared services, operating Companies/Businesses and TIA as a consumer  
**Authority:** DEC-AUTH-001/002/003; approved Organizational & Leadership Manual; AD-001..AD-073; existing department DOS and canonical task/handoff contracts

## 1. Purpose and scope

This document closes the minimum common operating interfaces required for the nine central departments to work as one Group service organization. It defines who supplies a service, what the requester must provide, what the department must return, how the result is accepted, and where authority or specialist boundaries remain.

These are **internal service and technical interface contracts**, not legal/commercial agreements. The `AG.D01...` through `AG.D09...` identifiers below are documentation-level contract references only; they do not claim registered runtime IDs, JSON Schemas, populated catalogue packages or enabled adapters. They do not sign contracts, appoint legal representatives, create employees or agents, grant permissions, approve spending, activate providers, authorize external communication, or authorize production deployment.

The current assistant acts as the Owner-delegated interim decision surrogate across D01–D09 for routine internal design, coordination and reversible execution. This is not a claim that production department Agents exist or that a human department director reviewed this document. The authority basis is **Approved under Delegation**.

## 2. Canonical contract architecture — reuse, do not duplicate

The contract set composes existing repository concepts. It creates no parallel task, event, assignment, approval, evidence or identity system.

| Concern | Canonical owner/contract | Binding rule |
|---|---|---|
| Enterprise work item | Group `TaskRecord` | Sole parent business-task record and lifecycle |
| Execution requirements snapshot | `TaskExecutionEnvelope` | Immutable creation-time requirements snapshot; not a second task state machine |
| Department service/task/prompt/tool/evaluation definitions | `DepartmentCapabilityCatalog` | Exact IDs and versions; draft metadata is not executable |
| One execution attempt | Future `ExecutionRun` contract | Child of WorkItem; implementation remains subject to W1/W2 acceptance |
| Submitted task output | Existing `TaskOutputRecord` | Current/reference output projection; do not treat it as immutable artifact archive |
| TIA execution result | `AgentTaskResult` | Remains TIA-specific; link by exact typed reference/digest, do not duplicate payloads |
| Immutable execution content | W2-A `ExecutionArtifact` direction | Sole future content-payload owner; do not create another artifact store |
| Review and reserved approval | Foundation Review/Approval records | Review is not approval; action-specific approval remains authoritative |
| Cross-department transfer | Existing `HandoffRecord` and handoff application service | Explicit receiving-service acceptance/rejection; no silent acceptance |
| Event notification | `EventEnvelope` | Delivery/notification only; never the WorkItem or business outcome SoR |
| Identity and authorization | Foundation | Trusted principal, active assignment, exact scope, permissions and approvals are derived/rechecked here |

**Compatibility rules**
- Do not merge Group WorkItem, TIA AgentTask, ExecutionRun, Assignment, Handoff, Review/Approval or Event into one entity/status model.
- Preserve current EventEnvelope Business-scope limitation until the separately specified typed-scope evolution is accepted; do not silently invent Group-only or Company-only event support.
- TIA AgentTask remains Business-scoped under its current contract.
- Do not implement W2 execution-run/artifact changes ahead of W1/#521 acceptance.
- Existing handoff acceptance does not automatically assign or start the receiving task. The receiver's next assignment/start remains a separate authorized lifecycle operation.

## 3. Common service-request contract

Every departmental request must be representable through the existing Group WorkItem and its immutable TaskExecutionEnvelope snapshot.

### 3.1 Required request fields

1. Stable WorkItem ID; source/request reference; idempotency key where intake is retryable; correlation ID.
2. Trusted requester principal and exact Group/Company/Business scope, derived from authenticated Foundation context.
3. One accountable receiving department/service owner; requesting department/business; named service and exact version.
4. Business objective, expected outcome, priority with reason, due date and any applicable service-level policy reference.
5. Versioned task-definition, input-contract, output-contract and workflow/playbook references.
6. Structured inputs, source/evidence references, data classification, freshness and permitted-use context.
7. Required competencies and minimum demonstrated proficiency; required capabilities and permission references (references are not grants).
8. Exact versioned tool allowlist; approval-policy reference when required; no caller-supplied permission or approval claims.
9. Observable acceptance criteria, dependencies, reviewer where policy requires, and expected handoff recipient.
10. Failure, clarification, refusal, retry, escalation and safe fallback behavior.

Missing or contradictory mandatory inputs produce `clarification_required` or a bounded blocked state. The assistant must not fabricate them.

### 3.2 Required service response

A department returns:
- WorkItem/Execution reference and exact service/task-definition version;
- outcome status: completed, partial, clarification_required, blocked, rejected or failed;
- typed output matching the declared output contract;
- evidence/source references, dates, provenance and verification results;
- facts, estimates, assumptions, inferences and unknowns distinguished;
- acceptance checks, warnings, residual risks and unresolved dependencies;
- proposed actions not executed;
- review/approval state and exact reference where applicable;
- next action and accountable receiving owner.

A plausible narrative without the required structured output/evidence is not a completed service.

## 4. Department service contracts

Each contract below is the minimum interface for the department's existing mandate and DOS service catalogue. It does not assert that every listed capability is automated or production-operational.

### D01 — Operations & Organizational Management
**Contract:** `AG.D01.OperationsService@1.0.0`  
**Primary services:** OPS-SVC-001..010.

- **Receives:** business outcome/request; requester and trusted scope; priority/due date; required deliverables; evidence; dependencies; expected recipient; risk and authority constraints.
- **Returns:** triaged WorkItem or precise clarification; accountable service owner; dependency/handoff plan; status and SLA-policy reference; bottleneck/escalation report; accepted handoff receipt or reasoned rejection.
- **Acceptance:** one accountable owner; exact scope; defined output and acceptance criteria; dependencies visible; no silent handoff acceptance; task completion only after evidence-backed output and required review.
- **Boundary:** coordinates the process; does not make Finance/Legal/HR/technical professional decisions, grant access, approve commitments or replace domain data owners.
- **Turnaround:** no universal time target is invented. D01 assigns a policy/SLA class and due date from measured workload and task criticality.

### D02 — Technology & AI Systems
**Contract:** `AG.D02.TechnologyService@1.0.0`  
**Primary services:** TECH-SVC-001..012.

- **Receives:** approved requirement/source; business and data scope; current architecture/code/contracts; functional and non-functional acceptance criteria; expected environment; risk/effect class; dependency and rollback constraints.
- **Returns:** traceable technical design/ADR; interface and data contracts; implementation/adapter where authorized; test and CI evidence; threat/security findings proportionate to the activity; operational/runbook and rollback notes; exact changed paths and commit/PR evidence.
- **Acceptance:** no duplicate system of record; approved architecture and owner boundaries preserved; contracts/versioning and migration compatibility explicit; relevant tests pass on exact head; known limitations and residual risks disclosed.
- **Boundary:** implements and operates approved technology. It does not create business authority, approve paid providers/credentials, make legal/tax policy, or deploy/cut over production without the reserved approval.

### D03 — AI Research, Innovation & Technology Intelligence
**Contract:** `AG.D03.ResearchService@1.0.0`  
**Primary services:** RDI-SVC-001..010.

- **Receives:** decision question; intended use; geography/jurisdiction/sector/product/model version; date range; confidence requirement; source constraints and research budget/permission boundary.
- **Returns:** research plan; dated source/evidence matrix; primary-source claims; corroboration/conflicts; source authority/freshness assessment; benchmark or feasibility result where applicable; assumptions, unknowns, limitations and confidence; recommendation (reject, monitor, research further, bounded pilot or submit for approval).
- **Acceptance:** material claims trace to source and date; direct source claims are separated from analyst inference; source independence and freshness are assessed; uncertainty is explicit; no unsupported market or vendor claims.
- **Boundary:** discovers and evaluates. It does not install tools, activate providers, transfer production data, change configuration or implement without D02 and the relevant approvals.

### D04 — Learning, Development & Knowledge Management
**Contract:** `AG.D04.KnowledgeService@1.0.0`  
**Primary services:** LKM-SVC-001..010.

- **Receives:** source artifact or proposed knowledge; domain owner; business scope and audience; classification/retention; source/evidence references; intended use; review/approval authority and effective date.
- **Returns:** classified/versioned knowledge item; provenance and ownership metadata; review/publication state; controlled SOP/playbook/prompt/training artifact; supersession links; freshness/review schedule; transfer acknowledgement or quality-gap report.
- **Acceptance:** source and domain owner are identifiable; audience and scope are enforced; draft/review/approved/published/superseded states are distinct; version/effective date/history retained; permissions are not inferred from publication.
- **Boundary:** governs knowledge lifecycle and presentation. The originating domain owner remains responsible for factual/professional correctness; D04 cannot approve policy or broaden access.

### D05 — Legal & Governance
**Contract:** `AG.D05.LegalGovernanceService@1.0.0`  
**Primary services:** LEG-SVC-001..012.

- **Receives:** exact question and intended use; jurisdiction and subnational authority; legal entity or explicit not-yet-established status; activity/product/sector/transaction; parties and roles; relevant/effective dates; source documents and evidence.
- **Returns:** sourced legal/regulatory issue brief; applicable provisions and effective dates; party/authority/contract metadata; clause-linked issues; obligation/trigger/deadline/evidence register; privacy/IP/terms flags; unknowns/conflicts; counsel/authority escalation questions.
- **Acceptance:** jurisdiction/entity/activity assumptions explicit; official sources preferred and dated; source text separated from preliminary interpretation; material clauses/issues linked to exact evidence; counsel requirement stated.
- **Boundary:** provides governance and preliminary legal intelligence. It does not issue a binding legal opinion, certify compliance, sign/accept/amend/terminate a contract, file with an authority or replace qualified counsel.

### D06 — Finance & Administration
**Contract:** `AG.D06.FinanceService@1.0.0`  
**Primary services:** FIN-SVC-001..012.

- **Receives:** exact Group/Company/Business and verified legal-entity scope where relevant; period/date; transaction type; counterparty; amount/currency; source documents; account/cost centre/project/deal; tax and FX sources/effective dates; approval/commitment references; assumptions.
- **Returns:** budget/forecast/variance; cost allocation/unit economics; landed-cost/margin/sensitivity model; cash-flow and working-capital view; invoice/ledger/reconciliation evidence where supported; tax-obligation profile and calendar; control exceptions and professional-review needs.
- **Acceptance:** formulas and source data reproducible; actual/committed/forecast/proposed values separate; currency/rate source and date visible; entity/jurisdiction/tax period not assumed; exceptions and missing inputs explicit.
- **Boundary:** prepares financial information and controls. No payment, transfer, bank-account change, filing, paid subscription, statutory certification or binding tax/accounting position without the applicable authority and qualified review.

### D07 — Strategy & Business Development
**Contract:** `AG.D07.StrategyService@1.0.0`  
**Primary services:** STR-SVC-001..010.

- **Receives:** strategic question; target customer/market/geography/period; product/service and business-model assumptions; evidence and source matrix; capacity/dependency constraints; Finance/Legal/Operations inputs where required.
- **Returns:** strategic objective; market/competitor map and transparent sizing method; opportunity qualification and stage rationale; business model; decision-ready business case; partner/market-entry assessment; portfolio/early-warning report; next validation decision.
- **Acceptance:** facts, estimates, assumptions and hypotheses separated; TAM/SAM/SOM method and source inputs visible; financial/legal/operational inputs retain their specialist ownership; forecast/pipeline separated from contracted/invoiced/collected revenue.
- **Boundary:** coordinates and synthesizes strategy. It cannot create a Company/legal entity, approve investment/spending, sign a partnership or make a binding commercial commitment.

### D08 — Marketing & Communications
**Contract:** `AG.D08.MarketingService@1.0.0`  
**Primary services:** MKT-SVC-001..012.

- **Receives:** verified product/service fact sheet; product owner; target audience/market; objective/KPIs; claims and substantiation; price/currency/availability; channel/platform; rights/consent; budget and approval state.
- **Returns:** positioning/message framework; content/creative brief and assets; campaign/listing draft; channel-policy and rights checklist; lead/handoff record with source/consent; measured performance report with publication evidence where publication was separately authorized.
- **Acceptance:** claims trace to verified product facts; image/content rights and consent documented; draft is distinguished from published content; organic vs paid is explicit; metrics distinguish reach/inquiries/leads from sales/revenue.
- **Boundary:** prepares and measures marketing work. No external publication, outbound campaign, paid placement, account activation or automated page/listing action without channel permission and required approval.

### D09 — Human Resources & Talent Management
**Contract:** `AG.D09.WorkforceService@1.0.0`  
**Primary services:** HR-SVC-001..012.

- **Receives:** task role and required competencies/minimum levels; verified scope; due date/effort; active workforce/role context; availability/capacity; qualifications and independence requirements.
- **Returns:** eligible human/Agent candidates; verified vs self-reported competency evidence; capacity snapshot; exclusions and reasons; explainable match recommendation; onboarding/offboarding or presentation-only change proposal; workforce gap report.
- **Acceptance:** active identity and role are resolved independently by Foundation; minimum proficiency is evidence-backed; capacity and scope checked; persona/display attributes never imply authority; human employment decisions retain human oversight.
- **Boundary:** manages workforce and capability evidence. It does not grant Foundation permissions, appoint/remove reserved roles, create agents, or automate adverse employment decisions.

## 5. Cross-department handoff contract

**Contract:** `AG.Handoff@1.0.0` — logical interface over the existing HandoffRecord/application service, not a new entity or database.

A valid handoff contains:
1. Source WorkItem and completed source-task reference.
2. Exact Group/Company/Business scope and requesting/receiving department/service IDs.
3. Named receiving service owner derived from the approved service package.
4. Deliverable/output-contract version and evidence references/digests.
5. Acceptance criteria, known limitations, assumptions and unresolved questions.
6. Dependency/priority/due date and service-level policy reference, if defined.
7. Correlation/idempotency identity and audit lineage.
8. Explicit receiver outcome: accepted, rejected with reason, or clarification requested.

**Protocol**
- Sender submits a completed, evidence-backed deliverable; it creates only the governed receiving Draft task.
- Receiver checks scope, completeness, output contract, evidence integrity and acceptance criteria.
- Receiver explicitly accepts, rejects with a reason, or requests clarification.
- A rejection returns a precise remediation request to the sender; no silent overwrite or deletion.
- Acceptance closes the handoff transfer only. It does not automatically assign/start the receiving task or authorize a downstream side effect.
- Duplicate/retried handoffs must be idempotent. A sender cannot impersonate the receiver or self-accept where independent receipt is required.
- Cross-Company disclosure requires the exact Foundation purpose/scope permission; a Group handoff is not blanket permission to expose another Company's raw records.
- If the recipient or evidence verifier is unavailable, preserve the handoff as pending/blocked and continue unrelated safe work.

## 6. Standard service-level and exception rules

- No fixed universal SLA is invented in this contract set. Each service may define a response/target class after representative workload and criticality data exists. D01 coordinates the policy and reporting; the specialist service owner owns its delivery estimate.
- Every request has an accountable owner, status, due date or explicit no-date reason, dependency state and next action.
- Clarification is preferred over fabricated input. A blocked state names the exact dependency, owner and unblock condition.
- Retry is bounded and idempotent. Ambiguous external side effects are never blindly replayed.
- When a control blocks one high-risk action, constrain that action and preserve safe/unrelated work.
- Ordinary commercial/analytical work uses effective baseline security. Actual financial instruments, movement/custody of money/value, payment initiation, settlement/trading, or live bank/wallet/payment APIs trigger heightened authorization, transaction-integrity and data-protection controls for the affected capability under DEC-AUTH-003.
- No service can downgrade a higher/specific legal, safety, privacy, foundational trust or production-gate requirement.

## 7. Standard cross-department workflow bindings

These bindings reuse the six existing scenarios in `CROSS_DEPARTMENT_ACCEPTANCE_SCENARIOS.md`; they do not create new processes or alter their approval gates.

| Workflow | Lead/coordinator | Required specialist contracts | Conditional participants | Closure evidence |
|---|---|---|---|---|
| Tool adoption / process improvement (SCN-001) | D01 | D03 research, D05 terms/privacy, D06 cost, D02 technical fit | D04 knowledge after acceptance; CEO/Owner at reserved approvals | Comparison, technical/legal/cost evidence, bounded pilot and measured outcome |
| Country/market entry (SCN-002) | D07 | D03 evidence, D05 jurisdiction, D06 tax/cost, D01 operations | D08 audience/channel, D09 capacity, D02 systems, D04 knowledge | Market study, official obligations, cost model, capacity/operating plan and decision |
| TIA buyer/supplier opportunity (SCN-003) | D01 intake; D07 qualification/synthesis | D03 evidence, D05 legal/trade, D06 landed cost, D08 approved content preparation, D01 handoffs | D02 runtime/integration, D04 knowledge; Owner for outreach/commitment | Verified opportunity pack, approved outreach evidence, normalized offer, cost/risk analysis and Owner decision |
| Marketplace listing (SCN-004) | D01 coordination; D08 delivery | D08 product/claim/rights pack, D05 review where applicable, D06 price/budget, D07 market context | D03 source research; D04 reusable SOP | Validated listing draft, approval and separate publication proof |
| Entity financial/tax readiness (SCN-005) | D01 coordination; D06 financial pack | D05 entity/jurisdiction research, D06 finance/tax, D07 business assumptions, D02 system fit | D04 SOP/knowledge | Verified entity/jurisdiction facts, sourced tax matrix, control map and Owner review |
| Skills-based assignment (SCN-006) | D01 work coordination | D09 eligibility/capacity; Foundation identity/permission checks | D02 runtime binding; D04 onboarding knowledge | Explainable match, verified competency/capacity and authorized assignment |

For venture evaluation, DEC-VENTURE-001 remains the specific rule: D07 coordinates; D03, D06, D05 and D01 are mandatory; D02, D08, D09 and D04 are conditional based on the venture. Do not turn conditional participants into blanket approvals.

## 8. Ownership and decision boundaries

| Decision/output | Accountable domain |
|---|---|
| Enterprise workflow, routing and handoff method | D01 |
| Technical architecture implementation, API/security/runtime | D02 |
| Research method, source quality and technology evaluation | D03 |
| Knowledge lifecycle, controlled publication and learning | D04 |
| Governance policy, legal issue spotting and counsel escalation | D05 |
| Financial definitions, cost, accounting evidence and tax-source analysis | D06 |
| Strategic interpretation, opportunity qualification and business-case synthesis | D07 |
| Brand, content, channel and campaign work | D08 |
| Workforce identity/competency/capacity recommendations | D09 |
| Identity, scope, permission and approval enforcement | Foundation |
| Reserved strategy, spending, legal/commercial commitment and production activation | Owner under the existing authority matrix |

No department may overwrite another department's professional result. A consuming department may challenge it with evidence and return a reasoned request for clarification/rework; it may not silently rewrite the source result.

## 9. Acceptance and current readiness status

### 9.1 Contract-design closure

The minimum D01–D09 interface semantics, common request/response contract, handoff protocol, cross-department participant map and authority boundaries are **closed at design level under delegation** by this version.

### 9.2 Implementation evidence — do not overstate

- Group TaskRecord, TaskExecutionEnvelope, TaskOutputRecord, Review and Handoff reference/application components exist; they are not a production-integrated enterprise runtime.
- D01 has a draft seed with four services, four task definitions, four prompts, 18 tool manifests and four evaluation suites. All remain Draft.
- The bounded current-main seed inspection identified D01 only; D02–D09 seed coverage is not evidenced. This is a search-bound finding, not proof that no department-specific source code exists.
- Catalog approval cases/events and API exist, but the approval service does not yet bridge an approved case into an authoritative immutable `CatalogStatus.APPROVED` catalog projection. The binder requires an Approved catalog.
- The existing handoff workflow supports explicit receiving acceptance/rejection and SLA escalation, but acceptance does not assign/start the receiving task.
- Production Foundation context/permission grants, durable production persistence, evidence provider, scheduler, department agent runtime, and production integrations remain separate dependencies.
- W1/#521 and W2 ordering remains controlling; this contract set does not authorize W2 or TIA production integration, and it does not close W0–W7, #521 or TIA #455.

### 9.3 What this closes now

The assistant can resume internal analysis, design, documentation, contract mapping, reversible implementation and test preparation across all nine departments without waiting for a production departmental Agent or repeating routine Owner decisions. Any workflow needing a live permission grant, catalog promotion, legal/tax professional judgment, paid service, external side effect, credentials or production gate remains bounded by its existing authority.

## 10. Next implementation order — dependency-safe

1. **W1 first:** close the applicable Foundation identity, exact-scope authorization, approval/audit, persistence ownership and recovery contracts under Issue #521.
2. **Catalog approval projection:** reconcile the approval case/event stream into an authoritative, immutable, versioned Approved catalog snapshot without mutating historical definitions or bypassing reviewer/CEO/director/Owner rules.
3. **Department P0 package definitions:** populate D02–D09 service/task/prompt/tool/evaluation definitions using these contracts and each DOS; reuse existing adapters and domain services; do not invent unavailable tool adapters or permissions.
4. **D01 package closure:** reconcile the four existing Draft D01 packages, exact tool manifests and evaluation suites; prove output/evidence/review/completion and handoff end-to-end before promoting any package.
5. **Cross-department scenarios:** execute SCN-001..006 with synthetic/authorized fixtures, failure/denial/duplicate/recovery paths and exact evidence; do not call local synthetic acceptance production readiness.
6. **W3/W5/W6/W7:** follow the Master Execution Plan and Implementation Dependency Map; no phase reorder.
7. **TIA:** continue only bounded work permitted by DEC-PROGRAM-001 and its dependencies; production integration remains gated by accepted Group contracts/W7 and Issue #455.

## 11. Change control

Changes to these interface contracts require a versioned amendment with source traceability, compatibility impact, migration/test plan and the responsible delegated decision record. A contract amendment does not by itself approve a catalog package, create a Foundation permission, activate a provider, transfer data externally or authorize production operation.
