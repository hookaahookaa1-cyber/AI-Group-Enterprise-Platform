# AI Group Implementation Dependency & Capability Ownership Map

**Status:** Controlled implementation map — documentation baseline; not a new architecture decision  
**Version:** 3.1 — 2026-12-16 W0 post-1640 current-main checkpoint  
**Repository baseline before W0 traceability batch:** `main` at `0f67adafc59de51366c268598ee55d2353cc191f` (2026-12-16; after PR #1635 execution-document synchronization). **Latest relevant application-code baseline:** `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a` (PR #1629 W1 D02 standalone COMMITTED-audit correction; PR #1634 is documentation-only). The implementation inventory is grounded in live repository paths and exact PR/workflow evidence; path presence remains distinct from test execution and operational acceptance.  
**Parent plan:** [Master Execution Plan](MASTER_EXECUTION_PLAN.md)  
**Parent program:** [Issue #510](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/510)  
**Shared Foundation blocker:** [Issue #521](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/521)

> This map makes the existing approved sequence more executable. It does not replace the Organizational Manual, Architecture Master Register, Implementation Master Blueprint, Owner decisions, department specifications, issue acceptance criteria or source code. It does not create new services, departments, agents, systems of record or provider decisions. A capability area is a logical ownership boundary; it does not imply a separate microservice or database.

## 1. Why this map exists

The Master Execution Plan defines W0-W7 and the Group-first **production integration/acceptance gate**. Under DEC-PROGRAM-001, bounded TIA product design, implementation and testing may proceed in parallel with Group Foundation work where dependencies permit; TIA production integration remains after accepted Group controls/W7. The Enterprise Capability Roadmap defines dependency-ordered shared services and department dependencies. This document connects those directions to implementation ownership, current repository evidence and reusable delivery slices so that a department does not rebuild a capability already owned elsewhere.

The governing rule is **Build Once, Reuse Everywhere**:

- Shared capabilities have one accountable functional owner and one governed contract.
- Departments consume shared capabilities and own only their specialist business rules, records and workflows.
- TIA owns trade-specific commercial behavior; it does not replace Group identity, task, approval, evidence, audit, knowledge, finance or reporting authorities.
- Existing implementations must be inspected and classified before a new implementation is proposed.
- "Present in source" is not equivalent to integrated, accepted, production-ready or activated.

## 2. Authority and interpretation

Apply sources in this order, subject to the latest explicit Owner decision:

1. Organizational & Leadership Manual — nine departments, shared-services model and operating-business boundaries.
2. Architecture Master Register — AD-001..AD-073, architecture relationships, data ownership and cross-cutting boundaries.
3. Implementation Master Blueprint — Foundation, shared platform services, TIA business systems, records, integration and original phase gates.
4. Master Execution Plan and Issue #510 — W0-W7 Group-first sequence and acceptance gates.
5. Enterprise Capability Implementation Roadmap — shared-service workstreams and D01-D09 dependencies.
6. Issue #521 / #455 / #417 / #518 — active blocker scope and approval boundaries.
7. Department Operating Specifications, source code, tests, workflows, PRs and current CI — implementation evidence.

**Important source constraints**

- Architecture Master Register §§5-9 explicitly separate data, identity/security, workflow/integration, operations and business architecture responsibilities. One architecture ID is not automatically one deployable service.
- AD-066 is the Company Factory / venture-development architecture. It is not a tenth department or an automatic legal-entity creation path.
- AD-073 is the shared-services architecture; central services must not be duplicated inside each operating business without a documented operational reason.
- The Architecture Master Register says not to invent details for AD-037, AD-043 or AD-044. This map does not assign them new implementation behavior.
- The Organizational Manual §20 assigns central shared-service responsibilities and specialist operating-business consumption. The Appendix A TIA commercial vision remains subordinate to approved current TIA role boundaries and Owner decisions.
- SQLite modules described below are reference/development/test implementations only. No production database, KMS/HSM, independent audit witness, monitoring vendor, AI provider or deployment target is selected here.

## 3. Dependency graph

The graph below is the default order. Parallel work is allowed only when the named prerequisites, contracts and authority boundaries are already satisfied.

```mermaid
flowchart TD
  W0["W0 — source, code, issue and evidence reconciliation"]
  W1["W1 — shared Foundation trust and persistence"]
  W2["W2 — canonical enterprise execution model and shared services"]
  W3["W3 — nine departmental P0 capabilities"]
  W4["W4 — Company Factory under AD-066"]
  W5["W5 — cross-department scenarios"]
  W6["W6 — operational platform, security and recovery"]
  W7["W7 — Group-engine acceptance"]
  TIA["TIA integration and operational acceptance"]
  LAUNCH["Separate Day-One launch decision"]
  W0 --> W1 --> W2 --> W3 --> W4 --> W5 --> W6 --> W7 --> TIA --> LAUNCH
  W3 -. "D07 coordinates; D03/D06/D05/D01 mandatory; others conditional" .-> W4
```

### 3.1 W0 — establish the actual baseline

Before changing a capability:

- Reconcile current `main`, open PRs, blockers, exact-head CI and stale continuation notes.
- Map source responsibility and architecture decision to capability, code, tests, accountable owner and acceptance evidence.
- Reconcile Group `TaskRecord`, TIA `AgentTaskEnvelope/Result` and platform `EventEnvelope`; do not create a second system of record.
- Keep discrepancies and unknowns explicit.

**Gate:** each active P0 work package has source traceability, one accountable owner, prerequisites, scope, acceptance evidence and next action.

#### 3.1.1 Owner-approved Group Intelligence re-baseline (DEC-GROUP-004)

The baseline now includes a dedicated Group Intelligence Authority: a central, Owner-authorized analytical principal able to inspect the underlying business records and source evidence needed for Group-wide intelligence across Company scopes. Access is not restricted to uploader-owned records, aggregated indicators, or a partial data feed selected by each company. It may include confidential commercial details—buyers, suppliers, products, specifications, prices, offers, contracts, inventory, capacity, logistics, customers and transaction records—when relevant to the assigned intelligence purpose.

This is a governed central read/analysis authority, not general cross-company access for every Agent or employee. It must authenticate as its own stable principal, bind each run to an approved purpose/task, enforce lawful exclusions (including credentials, secrets and cryptographic material), preserve provenance, record access and derived findings, and prevent analytical read authority from becoming write or external-action authority. Company isolation remains enforced for ordinary company principals; Group Intelligence is the explicitly authorized exception. Decryption, where required, occurs only inside the authorized service boundary and does not authorize plaintext export or external-provider transfer.

Functional ownership: D07 Strategy & Business Development. D03 AI Research supports research methods and source quality; D06 Finance validates cost/margin/economic assumptions; D05 Legal & Governance reviews legal/regulatory constraints; D02 Technology implements identity, data access and audit controls. Reuse AD-003, AD-018, AD-019, AD-036 and AD-041; create no new department or architecture ID.

W0 maps each data domain and source-of-record to its owner/steward/custodian, storage/access path, classification, evidence lineage, relevant APIs/services, tests and acceptance gaps. The initial bounded inventory is maintained in [W0 Group Intelligence Data Domain & Source Register](W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md); it explicitly marks warehouse/storage capacity as UNKNOWN until a source is verified. W1 implements the central principal and durable access/audit contracts only after identity, EC-05 and D02 contracts are reconciled. W3 delivers the owned opportunity workflow and departmental P0 integrations. No phase is added and W0–W7 order is unchanged.

### 3.2 W1 — shared Foundation (Issue #521; coordinate with #455)

Order the work by data and trust dependencies, not by department:

1. **Persistence/transaction boundaries:** inventory each store and its actual transaction owner; define provider-neutral repository/Unit-of-Work and migration contracts; preserve independent commit boundaries where they exist.
2. **Identity and exact-scope authority:** resolve trusted principals, workforce status, assignments, role permissions, Business scope and revocation; credentials and permission grants remain separate. Add the dedicated Group Intelligence principal and its explicit cross-company read-purpose policy from DEC-GROUP-004; do not widen ordinary company-agent scopes.
3. **Audit, witness and outbox:** preserve existing audit boundaries; define event identity, integrity, independent witness/anchor obligations, append-before-ack, idempotent receipts and recovery.
4. **Operator/recovery controls:** least-privilege exception queues, separation of duties, fresh authorization, incident and restore procedures.

These workstreams can overlap only where their contracts are stable. Do not claim atomicity across stores unless the same transaction or an explicit tested protocol proves it.

**Gate:** rollback, concurrency/CAS, migration, restart, backup/restore, wrong-scope, revocation, replay, tamper, outage and recovery evidence. Test doubles do not satisfy independent production durability.


### 3.2.1 Issue ownership boundary: #521 and #455

These issues overlap in their historical wording, but they serve different acceptance scopes. Use the following crosswalk to prevent duplicate implementation:

| Control area | Shared Group owner — Issue #521 | TIA-specific owner — Issue #455 | Dependency / rule |
|---|---|---|---|
| Persistence and transactions | Provider-neutral repository/Unit-of-Work, schema migration, transaction ownership, concurrency, backup/restore and recovery contracts across Group scopes | Atomicity and recovery for TIA usage reservation, ToolBroker invocation, reconciliation case, overrun resolution and TIA outbox | TIA must consume the shared persistence contract; it must not create a second transaction framework or assume cross-database atomicity |
| Audit, witness and outbox | Group/Foundation audit boundaries, append-witness/anchor obligations, integrity, retention/recovery-source requirements and generic outbox guarantees | TIA provider-usage and reconciliation outbox relays, settlement audit linkage and TIA-specific event/receipt mapping | TIA relays publish into the governed shared audit boundary; they do not create another audit authority or claim independent witness durability |
| Workload identity | Group-wide principal/role/scope identity, issuer/verifier contracts, revocation, credential lifecycle and fail-closed behavior | TIA runtime binding of the authorized actor to exact Business, capability, provider/model/tool and execution attempt | TIA consumes Foundation identity and revalidates the exact scope; it does not implement a separate identity issuer or widen permissions |
| Receipt trust | Generic witness/anchor receipt integrity, authenticated history and recovery evidence requirements | Provider-specific usage receipt authenticity, provider/version/request/receipt identity, units, cost/currency, idempotency and response-digest binding | Provider receipt settlement remains TIA-specific; adapter diagnostics or typed records alone are not authenticated proof |
| Operator recovery | Group-wide least-privilege exception queues, separation of duties, fresh authorization, incident and restore procedures | TIA OPEN overrun/reconciliation cases, ambiguous provider outcomes, reservation resolution and TIA-specific operator evidence | TIA cases use shared authority and audit controls; unknown outcomes are never blindly replayed |
| Acceptance order | Group-wide W1/W7 controls and evidence across all departments and Company Factory scopes | TIA production integration and operational acceptance against the accepted Group engine | Complete and accept W7 before TIA production integration; Day-One launch remains a separate Owner decision |

**Issue-reference reconciliation:** a historical comment on #455 referred to #522 as the dedicated shared-engine issue. The live #522 is now the Company Factory operating-plan issue, while live #521 is explicitly titled and scoped as the Group shared persistence, audit and workload-identity engine. For current execution, treat #521 as the shared Foundation blocker and #455 as the TIA-specific production-control issue. Preserve the historical comment; do not silently retarget or close either issue.

This crosswalk clarifies ownership only. It does not change architecture, authorize TIA production integration, select a provider, or waive any #455 acceptance criterion.

### 3.3 W2 — canonical execution and shared services

After the Foundation authority and persistence seams are clear:

1. Reconcile canonical work/task/execution/result/event contracts.
2. Complete service catalogue, process ownership and task intake/decomposition/dependencies.
3. Complete assignment eligibility, competency/capacity interfaces and handoff acceptance/rejection.
4. Implement DEC-GROUP-008 shared human task publication: one canonical WorkItem appears on both eligible human dashboards; the first valid human claim creates the single accountable ExecutionRun; the other dashboard reflects the claim; decline/expiry/reassignment and evidence hand-back are controlled; the originating AI workflow resumes only after validation.
5. Keep WorkItem, ExecutionRun, ExecutionResult, Assignment, Review/Approval, Handoff and EventEnvelope as separate linked contracts. Do not merge their lifecycles or create a parallel HumanTask engine.
6. Complete evidence/document/knowledge lifecycle and permission-aware retrieval.
7. Complete approval, review, escalation, audit and exception workflows.
8. Complete versioned prompt/tool/model/evaluation registries and governed runtime binding.
9. Complete reporting/KPI/usage read models.
10. Add internal communication adapters only after native task and decision records are authoritative.

**Gate:** one work item can be created, assigned, executed, handed off, reviewed, rejected/reworked, approved and closed with evidence; scope, audit and idempotency survive retries and restart.

**Canonical-record rule:** the existing Group task record and TIA agent execution envelope must be reconciled through explicit references/adapters and a migration/compatibility plan. Neither may be silently declared the universal replacement for the other.

### 3.4 W3 — departmental P0 capabilities

The nine departments are not nine independent platforms. Their P0 work is ordered by shared-service dependencies:

| Department | P0 responsibility | Prerequisites / dependencies | Shared capability consumed; specialist ownership retained |
|---|---|---|---|
| D01 Operations | Service catalogue, service/process ownership, work intake, handoffs, SLA, escalation and operational reporting | W1 authority/audit; W2 task, workflow, handoff and reporting contracts | Consumes Foundation, task/workflow, evidence, audit and reports; owns operating process and service ownership |
| D02 Technology & AI Systems | Architecture traceability, SDLC, security/change/release, service inventory, runtime operations and recovery | W1 identity/persistence/audit; W2 service/task/catalogue contracts | Owns technical implementation and runtime operations; does not create a parallel identity, task or audit authority |
| D09 HR & Talent | Workforce lifecycle, verified competency, assignment eligibility/capacity, development and agent presentation | Foundation identity/assignment; W2 task demand; D04 knowledge; D05 privacy/legal controls | Consumes Foundation identity and task/capacity contracts; owns talent and competency records |
| D04 Learning & Knowledge | Document/content lifecycle, controlled SOPs, permission-aware retrieval, learning paths and effectiveness | Evidence/storage, permissions, W2 knowledge contracts and D09 workforce context | Owns knowledge/content lifecycle; consumes common identity, evidence, records and audit |
| D05 Legal & Governance | Jurisdiction/source evidence, obligations, contract review, compliance calendar and counsel escalation | W1 identity/evidence/approval/audit; W2 workflow; D01 operational processes; D06 financial context | Owns legal/compliance interpretation and review; consumes shared records and approval, not a parallel permission engine |
| D06 Finance & Administration | Budget/forecast, cost models, finance evidence, usage controls, reconciliation and tax-profile boundaries | W1 persistence/authority/audit; W2 workflow/reporting; verified legal-entity facts and D05 legal context | Owns finance controls and financial records; TIA consumes deal-analysis inputs but does not duplicate the Group finance ledger |
| D03 AI Research & Innovation | Evidence/source registry, research briefs, provider/tool evaluation, experiments and innovation portfolio | D04 knowledge, D02 technology, D06 finance and D05 legal | Owns research evidence and recommendations; cannot activate providers, spend or data transfers |
| D07 Strategy & Business Development | Opportunity/venture intake, evidence-backed classification, business cases, portfolio and Company Factory coordination | D03 research, D06 finance, D05 legal, D01 operations; Foundation/approval and W2 workflow | Owns strategy and venture coordination; Company Factory remains a Group capability under AD-066 |
| D08 Marketing & Communications | Audience/market insight, brand/content, campaign/lead workflows and controlled publication requests | D07 strategy, D05 legal, D06 finance, evidence/knowledge and approvals | Owns marketing workflows and assets; consumes shared approval, evidence, knowledge and reporting |

This is a dependency order, not a claim that one department must be fully finished before any work in the next can start. A department may deliver a bounded vertical slice as soon as its listed contracts are ready. The D01-D09 DOS and capability audit remain the detailed acceptance sources.

### 3.5 W4 — Company Factory (AD-066)

Company Factory follows the Group Foundation, canonical execution services and the required departmental P0 capabilities. Per Issue #510:

- D07 coordinates the venture lifecycle.
- D03, D06, D05 and D01 are mandatory evaluation participants.
- D02, D08, D09 and D04 participate conditionally according to the proposed business.
- A versioned Company Blueprint precedes provisioning.
- Company/business/platform record/legal entity remain distinct.
- Provisioning, workforce, permission grants, systems, data and readiness are separate gated actions.

**Gate:** exact blueprint version and scope are approved; reclassification invalidates stale decisions where required; planning/preflight creates no hidden workforce, permission, spend, legal entity or activation.

### 3.6 W5-W7 and TIA

- **W5:** execute the approved cross-department scenarios for venture lifecycle, task lifecycle, workforce revocation, budget/usage, incident recovery, document/evidence and company isolation.
- **W6:** prove operations, security, monitoring, backup/restore, incident response, degraded mode, capacity and runbooks. Do not invent SLO/RTO/RPO values before measurement.
- **W7:** accept the Group engine only with all shared services, nine departmental P0 capabilities, Company Factory, end-to-end scenarios and operational evidence. Owner acceptance is explicit.
- **TIA:** only after W7, integrate TIA with Group identity, tasks, workforce, evidence, approvals, audit, finance, reporting and knowledge. TIA retains trade-specific records and workflows; no parallel Group system of record.
- **Day-One launch:** remains a separate Owner decision after readiness evidence.

## 4. Shared capability ownership matrix

"Owner" below means accountable functional owner for the capability, not necessarily a single code directory or an authorization to create a new service.

| Shared capability / record family | Accountable owner | Canonical implementation boundary / evidence to inspect | Consumers and non-duplication rule |
|---|---|---|---|
| Group, Company, Business scope and organization | Foundation / Group governance; D01 operational stewardship, D07 venture lifecycle | `src/group_foundation/`; registry models/repositories; AD-001/002/073 | All departments and Company Factory. No department-owned duplicate Group/Company/Business register |
| Principal identity, workforce identity, assignments, roles and permissions | Foundation; D09 owns workforce/talent domain; D05 governs policy | `src/group_foundation/trusted_identity.py`, `workforce_identity.py`, registry/access/governance modules; AD-004/005/031/033 | All services must resolve trusted identity and exact scope through governed Foundation contracts; no local permission authority |
| Owner decisions, approvals, policy and separation of duties | Foundation governance; D05 policy ownership; Owner reserved authority | Foundation governance/approval modules; AD-016/017/040 | Every department consumes shared approval/decision records; domain-specific review criteria stay in the owning department |
| Persistence, transactions, migrations and store conformance | Platform/Foundation technical owner D02; data ownership remains with each domain | Foundation repository and platform Unit-of-Work/migration contracts; Issue #521; persistence register | Shared contract, domain-owned repositories. Do not merge stores or transaction boundaries without evidence |
| Audit, witness, outbox, event and idempotency | Platform/Foundation technical owner D02; control policy under D05/Owner | `src/ai_group_platform/events.py`, Foundation audit modules, witness/outbox contracts; Issue #521 | Every domain emits/consumes governed events and audit references; do not create independent departmental audit ledgers as authority |
| Task, workflow, execution, handoff, review and escalation | D01 process ownership; D02 technical implementation; Foundation supplies authorization | `src/group_operating_systems/tasks/`; `src/tia/agents/contracts.py`; `ENTERPRISE_TASK_CONTRACT_RECONCILIATION.md`; DEC-GROUP-008; AD-009/073 | Keep WorkItem/TaskRecord and TIA AgentTaskEnvelope/Result distinct; link bounded ExecutionRuns; implement one shared human WorkItem audience and atomic claim; no duplicate task engine or conflated status model |
| Human/AI workforce fit | `src/group_operating_systems/hr/models.py`, `hr/matching.py`, `workforce/fit_assessment.py`, Company Factory workforce-fit services | HumanTalentProfile, competency and human/agent fit-assessment references exist; complete live eligibility/capacity integration and shared human dashboard dispatch are not proven |
| Workforce competency and capacity | D09 | Foundation workforce identity plus `src/group_operating_systems/hr/` and `src/group_operating_systems/workforce/`; AD-004/031 | Reuse HumanTalentProfile, competency taxonomy, matching and fit-assessment components; assignment consumes eligibility/capacity; departments declare required skills, not separate workforce registries |
| Evidence, documents, knowledge and retention | D04 records/knowledge ownership; D05 legal retention policy; domain Data Owners own domain facts | Foundation evidence, D04 knowledge/records modules, TIA evidence/verification modules; AD-003/036/038 | Common provenance, version, access and retention controls; domain-specific evidence schemas remain in their domain |
| Service catalogue and service levels | D01 | Operations/service catalogue and platform health/incident interfaces; AD-034/073 | All departments register services and owners in the common catalogue; no private competing service inventory |
| Runtime, event delivery, scheduler, worker, health, backup and recovery | D02 | `src/ai_group_platform/runtime.py`, `events.py`, worker/scheduler/health/backup modules; AD-006/011/013/034 | Shared operational primitives; departments supply handlers and service-specific runbooks |
| Provider/model catalogue, routing, evaluation and usage controls | D02 technical runtime; D03 research/evaluation; D06 cost governance; Owner provider/spend approval | `src/ai_group_platform/` model/usage modules and `src/tia/agents/` routed execution; Issue #417 | Shared provider-neutral contracts and controls. TIA/business agents do not import provider SDKs or self-authorize paid usage |
| Finance, budget, ledger, cost and commitment controls | D06; Owner for reserved approvals | `src/group_operating_systems/finance/`, Foundation usage/approval interfaces; AD-015/029/050 | TIA Commercial Analyst calculates transaction economics from sourced inputs; authoritative Group finance/commitment records remain with D06 |
| Legal entity, contract, obligation and compliance records | D05; Owner/qualified counsel for reserved determinations | Legal/Governance OS and Foundation legal-entity/evidence records; AD-017/030 | TIA keeps trade transaction context and contract analysis; legal interpretations/approvals remain with D05 and qualified reviewers |
| Strategy, opportunity and venture portfolio / Company Factory | D07; D03/D06/D05/D01 required contributors | `src/group_operating_systems/strategy/`, Company Factory docs and AD-066 | TIA trade opportunities remain TIA-owned; Group venture classification and Company Factory lifecycle remain D07/AD-066 |
| Department-specific commercial TIA records | TIA domain owner / relevant operating responsibility | `src/tia/` requests, discovery, counterparties, evidence, outreach, offers, analysis and agents; Master TIA Spec and Appendix A | TIA owns trade requests, buyers/suppliers, offers, RFQs and opportunity pipeline. It consumes Group services and does not duplicate them |

### 4.1 Data ownership guardrail

The Architecture Master Register §6 and Blueprint §6 require a Data Owner, Data Steward and Data Custodian by dataset, an explicit System of Record, provenance, history and company/business isolation. The matrix above assigns functional accountability only. It does not override dataset-level ownership or invent a new System of Record. Where code or source documents do not establish the exact record owner, mark it **TBD / source decision required** rather than guessing.

## 5. Current implementation inventory — verified sample, not a completion claim

The following paths were checked on the audit baseline. They demonstrate that reusable foundations already exist and must be extended/reconciled rather than recreated. This is a focused inventory, not an exhaustive audit of every module.

| Area | Existing repository evidence | Correct interpretation / remaining work |
|---|---|---|
| Foundation persistence | `src/group_foundation/sqlite_repository.py` | SQLite reference repository with related registry/governance records. Map schema clusters, migrations and transaction boundaries before refactoring |
| Trusted identity and workload credentials | `src/group_foundation/trusted_identity.py`, `cloud_run_identity.py`, `cloud_run_workload_identity.py`; production credential contract; focused identity/workload tests | Provider-neutral principal/session/replay boundary and a Cloud Run bootstrap-exchange reference exist; internal signing is an injected protocol, and production key custody/issuer/deployment are not implemented |
| Workforce lifecycle | `src/group_foundation/workforce_identity.py` | Owner-controlled identity lifecycle; not a credential issuer or deployed-agent provisioner |
| Group task lifecycle | `src/group_operating_systems/tasks/lifecycle_application.py`, `handoffs.py`, `src/tia/agents/contracts.py` | Group TaskRecord and TIA execution contracts are distinct reference components; W2 must define WorkItem-to-ExecutionRun linkage, shared human claim and hand-back without collapsing their state models |
| Platform runtime | `src/ai_group_platform/runtime.py` | Provider-neutral local/reference composition for events, scheduler, workers, health, usage, backup and related stores; does not select production providers or start live processes by itself |
| Platform event outbox | `src/ai_group_platform/events.py` | SQLite reference outbox with idempotency, lease/retry/dead-letter semantics; not proof of production broker durability |
| TIA task contract | `src/tia/agents/contracts.py` | Framework-independent TIA task/result records; do not silently replace Group task records |
| TIA runtime | `src/tia/agents/runtime.py` | Foundation-backed reference composition; does not select a model, start a worker process or activate tools |

### 5.1 Known inspection cautions

- The Phase Tracker records Foundation repository complexity and separate stores in `trusted_identity.py`; notably, replay consumption owns an independent transaction boundary. Do not fold it into a shared Unit-of-Work migration or alter its commit semantics without a dedicated approved, tested work package.
- Existing department audit statements are bounded by their inspected paths and dates. "Not identified" in an earlier audit is not proof of absence. Recheck current source/tests before marking a capability missing.
- The master plan's initial D01-D09 maturity table is preliminary; use the current department DOS, capability audit, source code and tests for final work-package status.
- PR #169 (AIMO) is a draft proposal, not an approved architecture decision. This map does not depend on or approve it.
- Issue #518 is a legal/tax source review gate; captured or indexed sources must not be activated as legal/tax rules without qualified review and Owner approval.


### 5.2 W1 acceptance status — current reference evidence, not gate closure

The four W1 workstreams have meaningful reference implementation and contract evidence, but **none is thereby accepted as production-ready**. Use this table to choose the next bounded work without rebuilding existing foundations.

| W1 workstream | Existing shared capability and evidence | Current status | Remaining acceptance gap |
|---|---|---|---|
| **1A — Persistence / transactions** | Provider-neutral repository Unit-of-Work contract and SQLite reference adapter (PR #585); checksummed schema migration contract/runner (PR #611); event-outbox idempotency and independent-connection CAS increments (PRs #613/#614); 24-table Foundation registry migration inventory/adoption through PR #654; cross-store ownership register and bounded initializer guards (PRs #659, #661, #668, #669) | **Partial — reference contracts and selected store adoption** | Repository-wide conformance/adoption and recovery evidence across every independently owned store; production database, cross-database atomicity, remote backup/restore, retention and disaster recovery remain unselected/unaccepted |
| **1B — Audit / witness / outbox** | Separate Foundation audit and Group Tool hash-chain audit boundaries; prepared append coordinator and local outbox recovery; adversarial/reference tests in PRs #670 and #677; proposed provider-neutral history-proof/receipt-verification semantics in `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` | **Partial — local/reference protocol; extension proposal only** | The five-operation runtime witness port still cannot prove committed-history completeness or cryptographic receipt authenticity. The proposal requires architecture/security review before any runtime API or reference implementation; independent durable witness/recovery source, monotonic anti-rollback, retention/restore and production monitoring remain open |
| **1C — Workload identity / credentials** | `src/group_foundation/trusted_identity.py` provides verified-claim resolution, external bindings, sessions and replay protection; Cloud Run bootstrap verifier/exchange is a reference adapter with an injected internal issuer; contract and tests exist in `PRODUCTION_WORKLOAD_CREDENTIAL_ISSUER_VERIFIER_CONTRACT.md` | **Partial — provider-neutral reference boundary** | Production internal signer/verifier, approved algorithm/profile and key lifecycle, KMS/HSM custody, durable production registration/replay stores, distributed session/middleware deployment, and safe idempotent reconciliation of unknown credential-issuance outcomes remain open |
| **1D — Operator workflow / recovery** | Foundation Owner-only approvals and separation-of-duties checks; platform incident/health and audit/outbox recovery contracts and reference components; draft `W1_FOUNDATION_AUDIT_IDENTITY_RECOVERY_OPERATIONS_RUNBOOK.md` | **Partial — governed reference workflows and draft runbook** | Consolidated Group-wide exception queue ownership, production alert delivery/on-call, independent reviewer operations, restore drills, evidence retention and exercised/accepted end-to-end runbooks remain open |

**Workload identity detail (1C):** the current `InternalWorkloadCredentialIssuer.issue(...)` port accepts issuer, subject, audience and lifetime, but has no stable request/idempotency correlation for an unknown issuance outcome. The production contract explicitly requires safe reconciliation rather than blind re-issuance. The current `VerifiedIdentityClaims` record and reference tests do not constitute a production signing-key lifecycle or cryptographic trust-root implementation. Do not add a new issuer API, credential profile, key store, KMS/HSM adapter or production composition without the required contract/security review and separate Owner decision.

**W1 continuation rule:** finish provider-neutral per-store conformance and adoption work where it can be proved using existing contracts and test doubles. Keep production provider, key custody, independent witness/recovery-source, retention and operational deployment decisions separate. Do not use passing local tests to close a W1 production acceptance gate.

**Current-main W1 follow-up reconciliation through PR #746:** the detailed entries below record the exact bounded changes and workflow evidence. The current summary is:

- **1A — Persistence/transactions:** PRs #681, #683 and #685 add Unit-of-Work, Foundation transaction and inbox commit-failure coverage; PR #694 adds Foundation rollback on cancellation-like failures; PR #725 hardens the existing Platform Event Outbox transaction ownership and cancellation windows. PR #726 separately hardens the shared worker-heartbeat store's constructor and record transaction; PR #728 guards the existing Consumer Inbox constructor; PR #729 guards the recurring schedule store constructor; PR #746 guards the Group Mobile Telegram gateway constructor. These are reference-store conformance improvements, not production persistence or universal cross-store atomicity.
- **1B — Audit/witness/outbox:** PR #703 hardens Group Tool audit append rollback; PR #711 verifies append-or-confirm cancellation/retry for TIA reconciliation and provider-usage outboxes. Independent durable witness, authenticated complete-history proof, anti-rollback durability and production recovery remain open.
- **1C — Workload identity/replay:** PRs #687 and #692 add replay-store commit-failure and cleanup-failure recovery tests. Production signer/verifier, key custody/rotation, distributed revocation and unknown-issuance reconciliation remain open.
- **1D — Operator/audit workflow:** PRs #696 and #698 make Owner session inventory, authentication failure and audit-history events durable within the Foundation reference transaction boundary. PR #719 hardens the shared Platform Incident Registry; PR #721 exposes its trusted, bounded active-incident read; PR #724 hardens D01 SLA incident linkage and dead-letter replay rollback; PR #726 hardens worker-heartbeat transaction ownership; PR #728 and #729 harden the shared Consumer Inbox and recurring schedule store initializers; PR #746 guards the mobile Telegram inbox constructor against committing a caller-owned transaction. Consolidated production exception queues, independent reviewer operations, alerting/on-call and restore drills remain open.
- **TIA-specific #455/#417 consumers:** PRs #688–#690 and #705, #707, #709, #711, #713 and #715 add bounded model-usage, reconciliation and provider-usage outbox transaction/retry/health evidence. PR #715 adds failure-isolated batch relay and payload-free health snapshots; it does not add a scheduler, alerting, dead-letter operations, production persistence or provider receipt trust.

**PR #719 exact evidence:** merged to main as `35233ed7ecc42ba91b9d2c99bf8e3f49b210acd9` from exact tested head `eb178506bf1accc0306c66df8e87ce611f84bf47`. The Final Enterprise Batch ran `tests.test_platform_incidents` and `tests.test_foundation_incident_authorization` explicitly (**12 passed**) and the D01–D09 acceptance suite (**939 passed, 0 failures, 0 errors, 0 skipped**) in run [46884545034](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46884545034); Activity Ledger [46884559631](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46884559631) succeeded.

**PR #721 exact evidence:** merged to main as `7d197cfa17b5d4c3b24a8065d4dd88e4343b2ed3` from exact tested head `dc51110610f3e5e2f15c5fa311c3f9e1eebcd6f7`. Final Enterprise Batch [46885847923](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46885847923) passed **940 tests, 0 failures, 0 errors, 0 skipped**, including the new exact-Business incident-list regression; Activity Ledger [46885766223](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46885766223) succeeded.

**PR #724 exact evidence:** merged to main as `11c6cacb2e6de5d05b876d4f3f372e8728c95f33` from exact tested head `9f6fee0568a56690d20ee28b586e2277a01385f7`. Final Enterprise Batch [46887540664](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46887540664) passed **942 tests, 0 failures, 0 errors, 0 skipped**; Group Operating Systems Reference Persistence [46887540586](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46887540586) and Project Activity Ledger [46887465297](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46887465297) succeeded.

**PR #725 exact evidence:** merged to main as `36b664b27728a8590a2dd6f0fa72280e048473e4` from exact tested head `fc32421bf8f2dad97941d32b7260b01d54e74787`. Platform Outbox Crash Recovery [46888415451](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46888415451), Final Enterprise Batch [46888415472](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46888415472), and Project Activity Ledger [46888415455](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46888415455) all succeeded.

**PR #726 exact evidence:** merged to main as `2ddf16068fae9313af55b6cf35c632fd789bbad0` from exact tested head `90c9bd04ae70ec5d4e6e7c10e927b25ee5886d13`. Final Enterprise Batch [46902739793](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46902739793) and Project Activity Ledger [46902739777](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46902739777) both succeeded. The Final Enterprise Batch now explicitly includes `tests.test_platform_worker`.

**PR #728 exact evidence:** merged to main as `0630f945dd366e27147133d69898e0d23636b280` from exact tested head `fee2887ff2a787413182a427f5fe5f79e308c195`. Final Enterprise Batch [46904253015](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904253015) passed **944 D01–D09 acceptance tests**; the explicit shared Platform incident/authorization/outbox/worker/inbox step passed **46 tests**. Activity Ledger [46904241419](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904241419) succeeded.

**PR #729 exact evidence:** merged to main as `89a54892a021aaf4c08c6681d5b4f51121d42616` from exact tested head `b0606482fdfa16f756b9944a68da2ff32fdf744b`. Final Enterprise Batch [46904657181](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904657181) passed **944 D01–D09 acceptance tests**; the explicit shared Platform incident/authorization/outbox/worker/inbox/schedule-store step passed **49 tests**. Activity Ledger [46904590009](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904590009) succeeded.

**Next W1 action:** continue the current-main Architecture/Security/Operations review of matrix GAP-06/GAP-07 and the §10 decision inventory. Code inspection confirms that TIA reconciliation/model-usage relays append to Foundation audit only; the Foundation-witnessed Group Tool adapter covers the separate Group Tool audit sink and is not a Foundation-event bridge. Do not add a bridge, reconciler runtime, new API or cryptographic implementation until the existing contracts are approved. W1 remains open; W2/VS-01 is downstream of W1 acceptance. Keep production persistence, cross-database atomicity, independent witness/recovery, retention and DR explicitly open.

All these increments remain reference/test evidence. They do not close #521, #455, #417, W1, Phase 6 or W7.

### 5.3 W3 departmental P0 implementation crosswalk — current-main path inspection

The following is a current-main **code/test presence inventory** for the nine departmental P0 domains. It corrects the gap between the high-level W3 sequence and the actual repository paths. A path or test file proves that a reference implementation or test exists; it does not prove that the complete DOS, cross-department integration, operational controls or W3 acceptance gate has passed. The listed tests are representative evidence pointers, not a claim that they all ran on the current main head.

| Department / governing source | Existing code on current main | Representative existing tests | Still required before W3 acceptance |
|---|---|---|---|
| **D01 Operations** — D01_OPERATIONS_ORGANIZATIONAL_MANAGEMENT_DOS.md; AD-002/009/011/020/034/041 | src/group_operating_systems/operations/, tasks/, meetings/, reports/, performance/; shared task and SLA services remain the common workflow boundary | test_d01_integrated_task_cycle.py, test_operations_query_service.py, test_group_task_lifecycle.py, test_group_task_handoff_repository_migrations.py, test_sla_review_operational_reporting.py, test_group_meetings.py, test_group_operational_reports.py | Prove service ownership/catalogue, cross-department intake and handoff acceptance/rejection, SLA escalation/recovery, incident linkage and operational reporting in W5 scenarios; do not create another task engine |
| **D02 Technology & AI Systems** — D02_TECHNOLOGY_AI_SYSTEMS_DOS.md; AD-005/006/007/011/012/013/014/033/034/035 | src/group_operating_systems/technology/, tools/; shared runtime, events, workers, scheduler, health, incidents, backup and usage under src/ai_group_platform/ | test_technology_operations_workflows.py, test_group_tool_broker.py, test_group_tool_audit_witness_adversarial.py, test_platform_runtime.py, test_platform_backup.py, test_platform_incidents.py, test_platform_health.py | Prove traceable SDLC/change/release/security operations, service inventory, incident/restore drills and measured observability. Production identity, infrastructure and providers remain separate Owner decisions |
| **D03 AI Research & Innovation** — D03_AI_RESEARCH_INNOVATION_TECH_INTELLIGENCE_DOS.md; AD-018/035/036/041 | src/group_operating_systems/research/, evaluation/; model research/catalogue capabilities also consume shared platform contracts | test_research_intelligence_workflows.py, test_department_evaluation_runner.py, test_model_research_sources.py, test_model_research_runner.py, test_model_evaluation_store.py | Prove reproducible, source-backed research briefs, source freshness, provider/tool evaluation, experiment records and innovation-portfolio outcomes; evaluation must not activate a provider or spend |
| **D04 Learning & Knowledge** — D04_LEARNING_DEVELOPMENT_KNOWLEDGE_DOS.md; AD-003/018/036/038 | src/group_operating_systems/knowledge/ including knowledge lifecycle, learning modules, paths and assignments; Foundation evidence remains shared | test_group_knowledge.py, test_knowledge_learning_management.py, test_group_knowledge_repository_migrations.py, test_group_learning_repository_migrations.py | Prove permission-aware retrieval, controlled/versioned SOP and content lifecycle, retention/export rules and learning-effectiveness evidence with D05 and workforce consumers |
| **D05 Legal & Governance** — D05_LEGAL_GOVERNANCE_DOS.md; AD-016/017/030/033/039/040 | src/group_operating_systems/legal/, jurisdiction/; Foundation decision, approval, permission and audit authorities remain shared | test_legal_governance_workflows.py, test_group_jurisdiction_context.py, test_department_activity_jurisdiction_context.py, test_approval_workflow.py | Prove evidence-backed obligation/contract review, compliance calendar and counsel escalation. Issue #518 requires qualified review before Egypt legal/tax source activation; no automated legal conclusion is accepted |
| **D06 Finance & Administration** — D06_FINANCE_ADMINISTRATION_DOS.md; AD-015/029/050/060 | src/group_operating_systems/finance/ includes budgets, ledger, invoices, tax evidence and venture financial models | test_finance_budget_service.py, test_finance_double_entry_ledger.py, test_finance_invoice_lifecycle.py, test_finance_tax_evidence.py, test_group_finance_controls.py | Prove auditable budget/usage decisions, ledger and reconciliation controls, finance evidence and tax-profile boundaries. Production accounting, banking/ERP, live tax/FX and unapproved spending remain gated |
| **D07 Strategy & Business Development** — D07_STRATEGY_BUSINESS_DEVELOPMENT_DOS.md; AD-001/019/066/073 | src/group_operating_systems/strategy/ includes venture intake/classification/evaluation, Company Blueprint, provisioning plans, preflight, Owner decision and readiness artifacts | test_strategy_business_development_workflows.py, test_strategy_venture_classification.py, test_strategy_company_blueprint.py, test_strategy_company_factory_preflight.py, test_strategy_company_factory_owner_decision.py, test_strategy_company_provisioning.py | Prove the full #510 Company Factory lifecycle and W4/W5 cross-functional participation; exact blueprint/scope binding and separate readiness gates must hold, with no hidden provisioning or activation |
| **D08 Marketing & Communications** — D08_MARKETING_COMMUNICATIONS_DOS.md; AD-021/022/032/069 | src/group_operating_systems/marketing/ contains models, repository and MarketingApplicationService for brand, product briefs, creative assets, campaigns, listings, leads and performance | test_marketing_communications_workflows.py | A dedicated marketing OS does exist on current main; this supersedes the 2026-11-28 preliminary audit statement that one was not identified. Still prove end-to-end approval/publication evidence, campaign/lead outcomes and channel controls; no external publication is authorized by this map |
| **D09 HR & Talent** — D09_HR_TALENT_MANAGEMENT_DOS.md; AD-004/031/035/073 | src/group_operating_systems/hr/ and workforce/ include onboarding/offboarding, training/performance, competency taxonomy, matching and Company Factory fit assessment | test_hr_lifecycle_workflows.py, test_competency_taxonomy.py, test_foundation_gated_workforce_assignment.py, test_company_factory_workforce_fit_assessment.py, test_tia_agent_workforce_candidates.py | Prove workforce lifecycle, verified competency/eligibility/capacity and assignment freshness across departments; no HR or Company Factory workflow may grant permissions automatically |

**Crosswalk interpretation:** all nine departments have identifiable reference code and representative tests in the current tree. This corrects the earlier tendency to equate an old audit's limited search scope with absence of implementation. It does **not** mean all nine P0 capability sets are complete. The next W3 step is to trace each DOS requirement to its exact code path, test case, consumer and acceptance evidence; keep unresolved requirements explicit rather than labelling a whole department complete or missing.




### 5.4 W1 1D incident, notification, dead-letter and audit-recovery ownership crosswalk

This crosswalk records the current source-of-truth boundaries found in code. It does not introduce a new operator subsystem.

| Capability | Existing owner and source of truth | Current governed path | Boundary and remaining gap |
|---|---|---|---|
| Incident lifecycle | Shared Platform Runtime; `platform_incidents` and `platform_incident_events` | `SQLiteIncidentRegistry`; `HealthIncidentBridge`; `IncidentApplicationService.get/list_active/transition`. Read uses `operations.incident.read`; transitions use action-specific incident permissions and exact Business scope. PR #721 adds a bounded 1–100 active-list read. | The registry is the incident-state record, not event-delivery state. The health bridge opens/deduplicates non-healthy checks; a later healthy check does not auto-resolve an incident. Closure remains an authorized operator transition. |
| Event delivery and dead-letter | Platform event runtime; `platform_event_outbox` is the source of truth for delivery status, attempts, leases and DEAD_LETTER state. | PR #725 hardens the shared outbox's schema initialization and owned transaction operations. D01 `SLAIncidentDeadLetterGovernanceService` lists/replays only `operations.sla.breach.confirmed`, exact Business scope, `operations.outbox.dead_letter.read/replay`, reason/correlation and a maximum of two replays. PR #724 hardens replay rollback; `platform_dead_letter_operator_actions` records the operator replay audit. | This is a domain-specific SLA dead-letter control, not a Group-wide incident queue. The event outbox remains the delivery record; the incident registry is updated by the SLA worker/handler after replay. |
| SLA incident linkage | D01 Operations; `operations_sla_incident_inbox` links source event IDs to the shared Platform Incident Registry | `SLABreachIncidentEventHandler.handle` writes incident, inbox marker and optional notification in one shared connection transaction; PR #724 adds cancellation rollback and retry evidence. | Preserve one event ID and existing atomic linkage; do not create another incident or inbox store. |
| Worker heartbeat | Shared Platform Runtime; `platform_worker_heartbeats` | `SQLiteWorkerHeartbeatStore` stores bounded completion counters/timestamp; PR #726 adds caller-transaction constructor guard and cancellation-safe owned `record()` rollback. | Health probes may consume heartbeat data; it is not an incident, event-delivery or external process-supervision system. |
| Internal notification | D01 Operations; `platform_internal_notifications` and `platform_internal_notification_actions` | `InternalNotificationService` provides bounded inbox reads and acknowledge/resolve actions. Role-queue membership is verified against an active Foundation workforce assignment and exact scope. | This is a notification/work-assignment inbox, not the incident lifecycle record and not a dead-letter store. Do not merge these records. |
| Group Tool audit integrity | D02/Group Tool; local hash-chain audit log plus the provider-neutral `AuditAnchorStore` port | `AuditChainAnchorCoordinator` verifies/anchors the local chain; `AuditAnchorHealthProbe` records a bounded health result in the supplied `HealthRegistry`. The operations/monitoring/recovery contract is proposed under #455. | No production independent anchor provider, trust root, retention system or scheduled monitor is selected. The health probe is not automatically composed into `PlatformRuntime`; the GitHub workflow is test-only. |
| TIA audit relay | TIA domain; reconciliation and model-usage source outboxes own delivery/ack state; Foundation audit events are the append-only destination. | `src/tia/agents/reconciliation_outbox.py` and `src/tia/agents/model_usage_audit.py`; PR #715 adds bounded batch relay and payload-free pending/delivered/oldest-pending health snapshots. | Relay calls remain caller-operated. Their result snapshots are not automatically recorded in the shared `HealthRegistry` or converted to incidents; no scheduler, alert delivery or production relay service is established. |
| Shared health-to-incident bridge | Platform Runtime; `HealthRegistry` is the in-process aggregate snapshot | `HealthIncidentBridge.record_snapshot` turns non-healthy `HealthSnapshot` checks into deduplicated Business incidents. An explicitly shared registry can accept probe results such as audit-anchor health. | The bridge does not close incidents when checks become healthy and does not itself deliver alerts. No automatic TIA relay-health adapter/wiring was found in the current composition. |

**Ownership rule:** incident lifecycle state, event-delivery state, internal notification state, audit-integrity history and TIA source-outbox state remain separate systems of record. Consumers may correlate them through stable event/incident references; they must not duplicate or merge their state tables.

**Next bounded code candidate:** inspect `SQLiteModelConfigurationStore.__init__` and all direct constructor callsites. It changes `row_factory`, creates its version/head/audit tables and commits without first rejecting an active caller-owned transaction. PlatformRuntime has an upstream idle-connection guard, but the public store constructor remains directly callable. Add an early guard and sentinel-row/row-factory preservation regression. Preserve the existing model-configuration source of truth and versioning contract; do not add a second configuration store.

## 6. Vertical-slice delivery pattern

A vertical slice is one small business capability implemented end-to-end across its necessary layers, with a real consumer and evidence. It is not a horizontal build of all database tables followed by all APIs and all screens.

Every slice follows this sequence:

1. **Source and outcome:** cite requirement, AD, department responsibility and expected business result.
2. **Ownership and records:** name functional owner, Data Owner/Steward/Custodian where known, System of Record and exact scope.
3. **Contract first:** define/version request, response, event and failure contracts; record compatibility with existing records.
4. **Authority first:** bind trusted identity, Business scope, permissions and approval requirements before side effects.
5. **Implementation:** reuse the owning shared capability; add only the specialist domain logic.
6. **Evidence and operations:** audit/correlation/idempotency, bounded retries, safe failure and recovery.
7. **Tests:** unit/component, integration, cross-scope/denial, duplicate/concurrency, outage/restart and relevant end-to-end case.
8. **Consumer integration:** demonstrate at least one real department/business consumer through the governed contract.
9. **Acceptance:** attach exact commit, PR, test IDs, workflow run, result, limitations and reviewer/Owner acceptance where required.

### 6.1 Recommended first vertical slices

| Slice | End-to-end outcome | Shared foundations exercised | First consumer / acceptance focus |
|---|---|---|---|
| VS-01 Governed work item | Create → assign → execute → handoff → review/rework → approve/close with evidence | Identity/scope, task contract, workforce eligibility, evidence, audit/event, reporting | D01 plus one second department; reconcile Group TaskRecord and TIA envelope without duplicate SoR |
| VS-02 Evidence/document lifecycle | Register source/document → classify → authorize → review/version → retrieve/export/retain | Identity, evidence provenance, document/knowledge lifecycle, audit, retention | D04 with D05/legal review and a TIA evidence consumer |
| VS-03 Governed usage/commitment | Request → authority check → approval → reserve → execute → receipt/reconcile or safe uncertainty | Foundation approval, exact scope, usage guard, audit/outbox, finance reporting | D06 and D02; keep all provider calls fake/local and zero-cost unless separately approved |
| VS-04 Venture/Company Blueprint | Intake → classify → cross-functional evaluation → independent review → Owner decision → versioned blueprint | Task/handoff, evidence, knowledge, finance/legal, approval, Company/Business scope | D07 with mandatory D03/D06/D05/D01 contributors under #510; planning must not activate anything |

The sequence of slices is a recommended proof strategy, not a new architecture dependency. Start with the first slice whose prerequisite contracts are actually ready and whose scope can be accepted independently.

## 7. Universal acceptance gates

A component or slice is not "done" until its applicable gates are evidenced:

- **G0 Source traceability:** source requirement, AD, owner responsibility and scope are linked.
- **G1 Ownership/data:** one accountable capability owner; dataset owner/steward/custodian and System of Record are explicit or marked unresolved.
- **G2 Contract:** versioned schema/API/event; compatibility and failure semantics defined.
- **G3 Authority:** trusted principal, exact Group/Company/Business scope, least privilege, separation of duties and approval stops tested.
- **G4 Integrity:** atomicity boundaries, idempotency, audit, provenance and no-duplicate behavior demonstrated.
- **G5 Tests:** normal, incomplete, ambiguous, conflicting, denied, adversarial, duplicate, concurrent, outage and recovery cases appropriate to risk.
- **G6 Integration:** at least one consumer uses the governed contract; no parallel record/permission/workflow authority created.
- **G7 Operations:** health/readiness, logs/metrics, runbook, backup/restore and incident behavior where the component is operationally relevant.
- **G8 Acceptance evidence:** exact branch/commit/PR, test IDs, workflow run/result, limitations and explicit acceptance state recorded.
- **G9 Activation boundary:** production provider, paid usage, live credential, external outreach, deployment and launch remain separately approved actions.

Statuses must remain distinct: **Designed → Implemented → Tested → Integrated → Operationally Accepted → Production Activated**. Never skip a status by implication.

## 8. Rework-prevention rules

1. Search current source, tests, docs, PRs and issues before creating a new module or record.
2. Extend the existing accountable capability unless evidence shows it is unsuitable and an approved change authorizes replacement.
3. One authoritative record per data domain; cross-domain consumers use stable IDs/contracts, not copied editable records.
4. One identity/authorization authority; no department-local role or permission engine.
5. One governed task/execution contract family with explicit adapters; no department-specific task engine clones.
6. One shared audit/event/notification/operations boundary; domain events carry references, not duplicate business truth.
7. Domain owners retain specialist logic: D06 owns finance policy, D05 legal review, D09 workforce, D04 knowledge, D07 venture, TIA trade workflows.
8. Keep provider-neutral ports and deterministic fakes; never embed a provider SDK or secret into a business domain.
9. A passing test suite is evidence for its tested scope only; it does not prove production or phase acceptance.
10. Reopen this map only when a source decision, verified code finding, acceptance failure or Owner-approved scope change materially changes a dependency. Record the reason and affected rows; do not re-plan the whole project for routine implementation changes.

## 9. Immediate execution sequence

1. This map is the canonical W0 dependency/ownership crosswalk. Review base: `main` at `1e5b7864354595699b4b5f5a3b29339a616b7750`; latest application-code baseline: PR #801 merge `0e728569359279a1685e715b32d3441da48a9d3a`. Documentation path presence is not acceptance evidence.
2. PR #786 is the refreshed W1 matrix successor; PR #761 is closed as superseded. PR #800 added the 1B Architecture/Security decision inventory. GAP-01–GAP-05 are covered by named reference tests; GAP-06/GAP-07 remain design/contract review; GAP-08/GAP-09 remain contract-gated; GAP-10 remains operationally gated.
3. PR #801 adopts the existing shared `SQLiteSchemaMigrationRunner` for the TIA Counterparty SQLite reference repository. Exact-head Final Enterprise Batch run [47055894752](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47055894752) passed focused migration/repository tests. This is reference-only schema adoption, not production persistence, TIA production integration or W7 acceptance.
4. GAP-06 source finding: `ReconciliationOutboxRelay` and `SQLiteModelUsageAuditOutboxRelay` deliver to Foundation `audit_events` with append-or-confirm and source acknowledgement. `FoundationWitnessedGroupToolAuditSink` requires a `SQLiteGroupToolAuditSink` plus `AuditAppendWitnessCoordinator`; it witnesses Group Tool audit, not Foundation audit events. No end-to-end Foundation-event-to-witness bridge was found in the inspected paths. Do not infer that all Foundation events are witnessed.
5. GAP-07 first-safe direction: any future cross-store inventory starts read-only and must use stable source IDs, immutable digests, exact scope, explicit source watermarks and deterministic complete pagination. It classifies confirmed match, confirmed gap, conflict and unknown/not-provable; it cannot acknowledge, mutate, repair or advance any source.
6. Before runtime work, Architecture/Security must resolve the existing matrix §10 questions and approve the event-class coverage authority, correlation envelope, source acknowledgement states, witness stream/epoch mapping, receipt/history verifier boundary and quarantine/replay ownership in the existing contracts. Operations must resolve recovery and operator ownership. This is review of existing proposals, not approval by this map.
7. Keep GAP-08/GAP-09 history proof, receipt authenticity, checkpoint monotonicity and recovery-source independence behind the proposed contracts. Keep GAP-10/1D on the existing HealthRegistry, HealthIncidentBridge, Incident Registry and internal inbox; do not create duplicate incident or notification systems.
8. Continue W1 1A/1C only for new source-backed failure windows. Preserve independent store ownership; do not repeat PR #681–#746 tests or force a universal Unit-of-Work.
9. W1 acceptance precedes W2. Only after W1 acceptance, reconcile Group task records and TIA AgentTaskEnvelope/Result through explicit adapters/references and compatibility tests, then deliver VS-01 through the shared lifecycle.
10. After that, complete D01–D09 P0 integration, Company Factory W4 under AD-066, W5 cross-department scenarios, W6 operational/security/recovery acceptance and explicit Owner W7 acceptance. TIA production integration follows W7; Day-One launch remains separately gated.

## 10. Change control

Any proposed dependency or ownership change must include: source/decision basis, current implementation evidence, affected consumers, data/authority impact, migration/compatibility plan, tests, rollback and required Owner decision. This map may clarify sequencing but cannot silently change approved architecture.

**End of Implementation Dependency & Capability Ownership Map.**


### W1 1A bounded conformance evidence — PR #681 (2026-12-02)

- PR #681 merged as `3160b6e624cce323df6e90f762186192fa5fb3ac`; exact tested head `b74a599b96ea52a3a8841cf3bc0ff5852b03efc1`.
- Added one test in `tests/test_platform_unit_of_work.py`: a cancellation-like `BaseException` escaping the shared Unit-of-Work transaction rolls back repository writes and closes the transaction.
- Exact-head Final Enterprise Batch Acceptance run [46816344365](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46816344365): **935 passed, 0 failures, 0 errors, 0 skipped**; Activity Ledger run [46816344254](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46816344254): success.
- Evidence is limited to the shared reference Unit of Work and this rollback case. It does not establish repository-wide per-store conformance, production persistence, cross-database atomicity, backup/restore or disaster recovery. SQLite remains reference/test-only; W1 and Phase 6 remain unaccepted.


### W1 1A bounded commit-failure evidence — PR #683 (2026-12-02)

- PR #683 merged as `ed09b7b291c508f84399a891172437f874a56f73`; exact tested head `e5fe6dc3a94d59d4bc4289b28e6d08ad961bb0aa`.
- Added a deferred foreign-key commit-failure test in `tests/test_platform_unit_of_work.py`. It verifies that an integrity error raised by SQLite during commit causes the shared Unit of Work to roll back the write and close the transaction.
- Exact-head Final Enterprise Batch Acceptance run [46816838810](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46816838810): **936 passed, 0 failures, 0 errors, 0 skipped**; Activity Ledger run [46816838634](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46816838634): success.
- This is one reference-adapter commit-failure proof, not repository-wide per-store conformance or production persistence/recovery. SQLite remains reference/test-only; W1 and Phase 6 remain unaccepted.


### W1 1A inbox/Unit-of-Work commit-failure integration evidence — PR #685 (2026-12-02)

- PR #685 merged as `47f2f4b31f05cf4fa93897d3421faac8c753321b`; exact tested head `0f35c385bdcdcf43c657d5dd727bc35d89f5c1c7`.
- Added an integration test proving a deferred-constraint commit failure rolls back both the inbox deduplication marker and handler repository effect; after repairing the prerequisite, the same event can be retried successfully exactly once.
- Exact-head Final Enterprise Batch Acceptance run [46817185786](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46817185786): **936 passed, 0 failures, 0 errors, 0 skipped**; Activity Ledger run [46817185782](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46817185782): success.
- Evidence is limited to the SQLite reference inbox and shared Unit of Work. It does not establish repository-wide per-store conformance or production persistence/recovery. SQLite remains reference/test-only; W1 and Phase 6 remain unaccepted.


### W1 1C workload replay commit-failure evidence — PR #687 (2026-12-02)

- PR #687 merged as `ec9479754f53cf744df3e2510ee247247022dc13`; exact tested head `52183d4dcd6858664c2bfc823b36521dcdb234a8`.
- The independent SQLite workload-credential replay store now rolls back its adapter-owned transaction on non-integrity insert/commit failures and re-raises the original error. A deterministic regression verifies no marker remains, the connection is idle, and retrying the same credential ID records one marker.
- Exact-head Final Enterprise Batch Acceptance [46818671547](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46818671547), Workload Identity Contract Tests [46818671552](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46818671552), TIA Agent Runtime Tests [46818671701](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46818671701), and Activity Ledger [46818671632](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46818671632) all succeeded.
- Scope remains reference-only: production durable replay storage, signer/verifier and key lifecycle, KMS/HSM custody, distributed session deployment, and safe unknown-issuance reconciliation remain open. SQLite remains reference/test-only; W1 and Phase 6 remain unaccepted.


### W1 1B model-usage audit append/ack uncertainty evidence — PR #688 (2026-12-02)

- PR #688 merged as `c99c1b2ca2ac6795b1e152809ac4d102372df001`; exact tested head `d9e4c1e0976a27b87761195ff9bf80abec653862`.
- Added a test-only regression for the case where Foundation SQLite durably commits a model-usage audit event but the append response is lost. The relay confirms the exact immutable event before acknowledging its source outbox, and the test verifies persistence after database reopen and no duplicate on retry.
- Exact-head Final Enterprise Batch Acceptance [46819578301](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46819578301), TIA Agent Runtime Tests [46819578325](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46819578325), and Project Activity Ledger [46819578237](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46819578237) succeeded; all four exact-head check runs completed successfully.
- This is bounded SQLite reference-store protocol evidence only. It does not prove distributed atomicity, independent witness durability, production persistence or Phase 6 acceptance. SQLite remains reference/test-only; Issue #521 remains open.


## TIA SQLite audit outbox acknowledgement transaction ownership — PR #689 (2026-12-02)

- PR #689 merged to `main` as `b576685ac2b56b5eaf7cb2c30e3ad750176dd7f9`; exact tested head `91abcc57aa61fa31164a4e1e31f7ff6315ed3f8e`.
- The provider-usage and TIA reconciliation SQLite reference stores now own their audit-outbox acknowledgement transactions: reject a pre-existing caller transaction, start a short `BEGIN IMMEDIATE`, commit the delivery marker on success, and roll back on any `BaseException` while preserving the original error.
- Added focused tests for successful acknowledgement leaving the connection idle, rejection of caller-owned active transactions, and rollback after an injected update failure.
- Exact-head Enterprise Batch Acceptance [46820919587](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46820919587), TIA Agent Runtime [46820919681](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46820919681), Reconciliation [46820919516](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46820919516), Governed Provider Integration [46820919513](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46820919513), Async Provider Usage [46820919540](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46820919540), and Activity Ledger [46820919497](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46820919497) all succeeded; all six exact-head check runs completed successfully.
- Classification: bounded transaction-ownership hardening for two SQLite reference adapters only. No production persistence, distributed atomicity, external audit witness, provider trust, or production acceptance is inferred. SQLite remains reference/development/test-only. Issue #455 remains open; its wider P0 acceptance gates remain unmet.


## TIA model-usage outbox caller-transaction ownership evidence — PR #690 (2026-12-02)

- PR #690 merged to `main` as `fb48b1130307d8447293d00ca85a529788a87cda`; exact tested head `6f8782c75d51054983b2a3432c6918d72b74275d`.
- Added a test-only regression in `tests/test_tia_model_usage_audit.py` where a caller-owned source transaction begins after the Foundation append but before source-outbox acknowledgement. The test proves the relay rejects its nested `BEGIN IMMEDIATE` without rolling back the caller transaction, leaves the source outbox pending, then retries by confirming the exact existing immutable Foundation event and acknowledges without duplication.
- Exact-head Enterprise Batch Acceptance [46822137199](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46822137199), TIA Agent Runtime [46822137186](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46822137186), and Activity Ledger [46822137202](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46822137202) all succeeded.
- Classification: one additional TIA model-usage SQLite reference-adapter acknowledgement/retry conformance proof; test-only, with no runtime, schema, migration, provider, credential, permission, deployment or production behavior change. It does not establish distributed atomicity, independent production audit durability, production persistence or W1/Phase 6 acceptance. SQLite remains reference/development/test-only; Issue #455 remains open.


## W1 1C workload credential replay cleanup failure recovery — PR #692 (2026-12-02)

- PR [#692](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/692) merged to `main` as `c33223afe6c2cf576415d5395daeaf5fcabd6cc0`; exact tested head `e64ffc6df29ae74484a34331427328556223d4d5`.
- Hardened `SQLiteWorkloadCredentialReplayStore.consume`: expired replay-marker cleanup now has the same adapter-owned rollback boundary as insertion/commit. If the cleanup DELETE fails, the adapter rolls back its transaction and re-raises the original exception.
- Added a regression test using an aborting SQLite DELETE trigger. It verifies the failed call leaves the connection outside a transaction, preserves the old expired marker, does not insert the new credential marker, and succeeds exactly once after the injected failure is removed.
- Exact-head validation: Workload Identity Contract Tests [46823026747](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46823026747), TIA Agent Runtime Tests [46823026600](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46823026600), Final Enterprise Batch Acceptance [46823026699](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46823026699), and Project Activity Ledger [46823027077](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46823027077) all completed successfully.
- Classification: bounded SQLite reference-adapter recovery hardening. No schema, migration, production database, signer/verifier, KMS/HSM, credential issuance, permission, provider or deployment changes. SQLite remains reference/development/test-only. This does not satisfy production workload identity, close Issue #521, close Issue #455, or accept W1/Phase 6.


## W1 1A Foundation transaction cancellation rollback — PR #694 (2026-12-02)

- PR [#694](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/694) merged to `main` as `11fe76a04016300e723c2ecc6bd93167b0b92b1b`; exact tested head `f527cfa4f9e2e087830c98c278edeabb298c227f`.
- `SQLiteRegistryRepository.transaction()` now catches `BaseException` at its owned transaction boundary, rolls back when still active, refreshes its in-memory read model from persisted records, and re-raises. This extends rollback protection to cancellation-like exceptions as well as ordinary exceptions.
- Added a session-administration regression test that injects a cancellation-like `BaseException` during the administrative revocation audit append, after the session update. It verifies the session remains active, no revocation audit event remains, and the connection is idle after rollback.
- Exact-head Final Enterprise Batch Acceptance [46824142120](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46824142120) and Project Activity Ledger [46824142153](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46824142153) both succeeded.
- Classification: bounded SQLite reference transaction hardening. No schema, migration, identity/session policy, production database, provider, credential, permission, deployment or production service changes. SQLite remains reference/development/test-only. This does not complete shared Foundation acceptance or Phase 6; Issue #521 and Issue #455 remain open.


## W1 1D Owner session inventory audit transaction — PR #696 (2026-12-02)

- PR [#696](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/696) merged to `main` as `eaf08f7447c45a72154b849562126001a6e5cb6b`; exact tested head `345475cb443da46f6c45dcf53b33d83cef3f7f2c`.
- The Owner-only `list_employee_sessions_as_owner` facade now appends its inventory audit event within the Foundation repository transaction boundary. When it owns the transaction, the event is committed before the method returns; when a caller transaction already exists, the method preserves caller ownership.
- Added regression tests proving the inventory audit survives repository close/reopen, and that an injected failure after the audit append rolls the event back and leaves the connection idle.
- Exact-head Final Enterprise Batch Acceptance [46824520803](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46824520803) and Project Activity Ledger [46824520879](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46824520879) both succeeded.
- Classification: bounded SQLite reference session-audit transaction hardening. No schema, migration, session policy, identity provider, credential, permission, deployment or production service changes. SQLite remains reference/development/test-only. Issue #521 and Issue #455 remain open; Phase 6 remains In Progress.


## W1 1D standalone authentication and audit-history event durability — PR #698 (2026-12-02)

- PR [#698](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/698) merged to `main` as `2d830471d525542aaed3e5158f818c63c56e2bd5`; exact tested head `e695a44a665f4dd1a46b379a8f4cc61c5bc4209f`.
- Added `FoundationApplication._append_audit_in_transaction` for standalone security audit events. It commits when it owns the repository transaction and joins an existing caller-owned transaction without committing it.
- Applied the helper to human authentication failure/workforce denial, workload authentication failure/principal/assignment denial, and Owner audit-history reads.
- Added regression tests proving authentication-failure and audit-history read events survive repository close/reopen, and that the connection is idle when the facade returns.
- Exact-head Final Enterprise Batch Acceptance [46825027915](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46825027915) and Project Activity Ledger [46825027841](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46825027841) both succeeded.
- Classification: bounded SQLite reference application-audit transaction hardening. No schema, migration, identity/session policy, provider, credential, permission, deployment or production service changes. SQLite remains reference/development/test-only. Issues #521 and #455 remain open; Phase 6 remains In Progress.


## W1 evidence content compensation on cancellation — PR #701 (2026-12-02)

- PR [#701](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/701) merged as `5bdba86d212828b3751b314c9b1e1c5e2c958707`; exact tested head `845b75d7d610b4fc4d3aa2940136eb145c19227a`.
- Evidence registration now compensates a newly written content object when metadata/audit persistence is interrupted by a cancellation-like `BaseException`, not only ordinary exceptions.
- Regression coverage proves the object, metadata and audit state are all absent after failure and the transaction is idle. Exact-head Enterprise Batch [46826484652](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46826484652) and Activity Ledger [46826484680](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46826484680) succeeded.
- This is reference-path compensation hardening only; it does not establish durable production evidence storage, production retention/encryption or Group-engine acceptance.


## W1 Group Tool audit append cancellation rollback — PR #703 (2026-12-02)

- PR [#703](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/703) merged as `a3d39e5254889ba354c10341abcd3c3b9d421180`; exact tested head `5c04987fb0cfb7472c195906dfd215e3d99b3d94`.
- The Group Tool audit sink now rolls back the local chain append and matching outbox transition for cancellation-like `BaseException` failures at commit. Regression coverage proves the outbox stays `WITNESSED`, the chain remains valid, and retry commits exactly once.
- Exact-head Audit Append Witness Protocol [46827014210](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014210), Audit Witness Conformance [46827014105](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014105), Prepared Audit Envelope [46827014093](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014093), Enterprise Batch [46827014230](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014230) and Activity Ledger [46827014128](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014128) succeeded.
- Reference transaction recovery only; independent durable witness, authenticated complete history and production operational acceptance remain open.


## W1 TIA model-usage relay cancellation recovery — PR #705 (2026-12-02)

- PR [#705](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/705) merged as `cb88ad3c208e8ec97a3894d15c839016908e1c6f`; exact tested head `63b210b391ea8fff4e4205dc58364c8f1e777096`.
- The relay uses the Foundation Unit-of-Work for idle SQLite connections and rolls back/re-raises cancellation-like `BaseException` failures before source-outbox acknowledgement. The regression verifies pending-source preservation and exactly-once retry.
- Exact-head TIA Agent Runtime 46827848124, Enterprise Batch 46827848061 and Activity Ledger 46827848052 succeeded.
- Reference-only recovery; production persistence, relay scheduler/monitoring and W1 acceptance remain open.


## W1 TIA reconciliation cancellation rollback — PR #707 (2026-12-02)

- PR [#707](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/707) merged as `e8b08c97c2510ef4a4ed241d265ad8af73b77751`; exact tested head `344ff3a3221e0a9abe443b2972ce35d5883c5a1d`.
- Case creation and coordinated settlement/release roll back active transactions on cancellation-like `BaseException` failures. Tests verify invocation, usage reservation, case and audit-outbox consistency.
- Exact-head TIA Reconciliation 46828623567, TIA Agent Runtime 46828623588, Enterprise Batch 46828623577 and Activity Ledger 46828623697 succeeded.
- SQLite reference-only. Production persistence and relay operations remain open.


## W1 TIA provider-usage-overrun cancellation recovery — PR #709 (2026-12-02)

- PR [#709](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/709) merged as `5e54a5dc2617bfb40acd92b610c9fc1c5e6a93be`; final exact tested head `f2de23f2f2938c230bba5a875b470be4e6b7d043`.
- Overrun case creation and Owner-approved settlement now roll back active transactions on cancellation-like `BaseException` failures. The regression verifies usage, invocation, case and audit-outbox consistency.
- Exact-head TIA Reconciliation 46829307903, TIA Agent Runtime 46829307902, Enterprise Batch 46829307921 and Activity Ledger 46829307982 succeeded.
- SQLite reference-only; production approval evidence and operational recovery remain open.


## W1 TIA audit outbox cancellation/retry conformance — PR #711 (2026-12-02)

- PR [#711](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/711) merged to `main` as `c3a2b004af85ed0e1c155b0a8147733bb5bc0013`; exact tested head `5c8103b61309506c5b206be74b0d56da72d999be`.
- Added deterministic cancellation-like `BaseException` tests for both reconciliation and provider-usage audit outbox relays. Cancellation after the immutable Foundation event append but before source acknowledgement propagates while leaving the source event pending; retry confirms the exact Foundation event without duplication.
- Exact-head TIA Reconciliation Audit Outbox [46830001081](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001081), TIA Reconciliation [46830001042](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001042), Governed Provider Integration [46830001150](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001150), Final Enterprise Batch [46830001201](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001201), and Project Activity Ledger [46830001072](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001072) all succeeded.
- Classification: test-only conformance evidence for the existing idempotent append-or-confirm relay. No runtime, schema, migration, approval policy, provider, credential or deployment changes. Durable production persistence, relay scheduling/monitoring and independent recovery remain open acceptance obligations; SQLite remains reference/development/test-only.


## W1 evidence compensation failure and orphan discovery — PR #713 (2026-12-02)

- PR [#713](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/713) merged as `10df0ec1ba7f3babece52e827ee8ebdc7f2d307e`; exact tested head `340c94b871ba5c72299c9b8fa65be0b09ad7da4d`.
- Preserves the original evidence metadata/audit failure when compensation delete fails; adds read-only scoped orphan discovery, with no automatic deletion.
- Regression verifies cancellation, failed cleanup, discoverability of the orphan and no metadata/audit partial commit.
- Exact-head Enterprise Batch 46830524056 and Activity Ledger 46830524074 succeeded.
- Production content storage, retention and operational orphan recovery remain open.


## W1 TIA audit outbox batch isolation and health visibility — PR #715 (2026-12-02)

- PR [#715](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/715) merged to `main` as `a148bc97dbb4674a9be6145c0e0676ac6457d263`; exact tested head `89e01cfbaa22ca55543b11fbe67416ca0230bd75`.
- Added bounded `relay_batch` and `relay_provider_usage_batch` APIs for the SQLite reference reconciliation and provider-usage audit outboxes. Ordinary per-event failures are reported by event ID and do not prevent later independent events in the same batch from progressing. Cancellation-like `BaseException` is not swallowed; the source remains pending for idempotent retry.
- Added payload-free health snapshots: pending count, delivered count and oldest pending timestamp. No event payloads or exception details are exposed in batch results.
- Existing fail-fast relay APIs remain compatible. No scheduler, retry timer, dead-letter schema, monitoring vendor, production persistence, migration or deployment was introduced.
- Exact-head TIA Reconciliation Audit Outbox [46841133118](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133118), TIA Reconciliation [46841133164](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133164), TIA Governed Provider Integration [46841133149](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133149), TIA Async Provider Usage [46841133202](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133202), TIA Agent Runtime [46841132891](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841132891), Final Enterprise Batch [46841133249](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133249), and Project Activity Ledger [46841133093](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133093) all succeeded.
- Remaining operational acceptance: durable production stores, a governed scheduler/retry policy, monitored alerting/on-call, dead-letter and owner-reviewed recovery workflow, restart/restore evidence and independent audit witness. SQLite remains reference/development/test-only.


## W1 1D shared Platform Incident Registry transaction-safety increment — PR #719 (2026-12-02)

- PR [#719](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/719) merged to main as `35233ed7ecc42ba91b9d2c99bf8e3f49b210acd9`; exact tested head `eb178506bf1accc0306c66df8e87ce611f84bf47`.
- `SQLiteIncidentRegistry` now rejects direct schema initialization when the supplied connection already has a caller-owned transaction, before changing row factory or creating tables/indexes.
- Its adapter-owned `open_or_get(commit=True)` and `transition` transactions now roll back and re-raise cancellation-like `BaseException`. The explicit `commit=False` caller-owned path is preserved, including when cancellation occurs between the incident-row and event-row writes.
- Added five focused regressions and corrected a pre-existing brittle health-incident assertion to verify per-service deduplication rather than assuming only one unhealthy probe exists.
- Exact-head Final Enterprise Batch [46884545034](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46884545034): focused incident and Foundation authorization tests **12 passed**; D01–D09 suite **939 passed, 0 failures, 0 errors, 0 skipped**. Project Activity Ledger [46884559631](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46884559631) succeeded.
- Classification: shared Platform reference transaction hardening only. No schema, migration, permission, identity, event, provider, notification, scheduler, production persistence, deployment or production acceptance change. SQLite remains reference/development/test-only; Issue #521, Issue #455, Phase 6 and W1 acceptance remain open.


## W1 1D shared incident read facade — PR #721 (2026-12-02)

- PR [#721](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/721) merged as `7d197cfa17b5d4c3b24a8065d4dd88e4343b2ed3`; exact tested head `dc51110610f3e5e2f15c5fa311c3f9e1eebcd6f7`.
- `IncidentApplicationService.list_active` now authorizes the existing `operations.incident.read` permission for an exact Business scope before reading the existing Platform incident registry.
- `SQLiteIncidentRegistry.list_active` applies the existing 1–100 bounded-list pattern, ordered by opened timestamp and incident ID. No new permission, table, notification channel, UI, scheduler or external service was added.
- Added regression coverage for permission enforcement, Business isolation, deterministic ordering and invalid limits.
- Exact-head Final Enterprise Batch [46885847923](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46885847923): **940 passed, 0 failures, 0 errors, 0 skipped**; Activity Ledger [46885766223](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46885766223) succeeded.
- Classification: shared Platform reference application/read-path increment only. It does not establish a production operator console, alert delivery, scheduling, incident auto-resolution, or production acceptance. W1/#521, #455, Phase 6 and W7 remain open.


## W1 bounded source/callsite audit closeout addendum — PR #746

- PR [#746](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/746) merged as `ab1c02eac2f512be449c1b1f7f0925306508bc7b`.
- The bounded final audit found and guarded the `TelegramOwnerCommandGateway.__init__` commit hazard. The constructor now fails closed when the shared inbox/outbox connection is already in a caller-owned transaction, before schema side effects.
- The regression proves caller transaction and sentinel preservation and absence of a newly created Telegram inbox table. Focused workflow [46935471055](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46935471055): **12 passed, 0 failures, 0 errors**.
- No production composition callsite was found in the bounded search; Telegram mobile remains an unactivated reference adapter.
- This completes the currently identified constructor-ownership follow-up from the bounded W1 source/callsite audit; it does not certify every repository or close W1.

Next: consolidate the W1 1A evidence matrix and maintain separate open acceptance work for independent witness/complete history/anti-rollback, production identity/key custody, retention/durability, restore/DR and operator acceptance. TIA Discovery schema work is parked behind W7 per the Group-first sequence.


## 10. Live implementation and evidence refresh — 2026-12-03 (main 588fadf196085ffe9e0348c341873caf5ccd0401)

This refresh reconciles the existing dependency/ownership map with the current main-based repository state. It does not replace the source specifications or change architecture ownership.

### 10.1 Source set rechecked

- `AGENTS.md` and `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md`: startup, evidence and closeout rules.
- `docs/implementation/MASTER_EXECUTION_PLAN.md`, `PHASE_TRACKER.md`, `project-activity-ledger:docs/implementation/AUTOMATED_ACTIVITY_LOG.md`, `AI_GROUP_ENGINE_COMPLETION_PROGRAM.md` and `ENTERPRISE_CAPABILITY_IMPLEMENTATION_ROADMAP.md`. The event ledger is isolated on its own branch and is not merged to `main`.
- `docs/implementation/PHASE6_OPERATIONAL_ACCEPTANCE_GAP_MATRIX.md` and `FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md`.
- Original project sources: `01_MASTER_PROJECT_SPEC.md`, `Appendix_A_TIA_Expanded_Business_Vision-1.md`, `AI Group – Organizational & Leadership Manual.md`, `Implementation_Master_Blueprint.md`, and `Architecture_Master_Register.md`.
- Live main, open PRs, Issues #510/#521/#455/#417 and exact-head CI for PR #768.

### 10.2 Department ownership and first delivery order

The nine central departments remain the approved set; the eight-central-employee baseline is unchanged. The implementation sequence below is a dependency-based delivery order, not a change to the reporting structure:

1. **D01 Operations & Organizational Management** — own service/process catalogue, operational workflow, task/handoff/SLA/escalation and operational reporting. This is the first vertical-slice integrator because it consumes and exposes the shared work lifecycle.
2. **D02 Technology & AI Systems** — own architecture/SDLC/security/release/runtime/recovery implementation and technical conformance. It provides the engineering and runtime control surface; it does not own Group identity or task policy.
3. **D09 HR & Talent Management** — own workforce lifecycle, competency, assignment eligibility and capacity; consume Foundation identity and the shared task-demand contract.
4. **D04 Learning, Development & Knowledge Management** — own document/content/SOP/knowledge lifecycle and permission-aware retrieval; consume Foundation evidence, identity and access.
5. **D05 Legal & Governance** — own legal/compliance interpretations, obligations and review criteria; consume shared evidence, approvals, audit and workflow.
6. **D06 Finance & Administration** — own budget, cost, finance records, reconciliation and tax-profile boundaries; consume legal-entity facts and shared approval/evidence.
7. **D03 AI Research, Innovation & Technology Intelligence** — own research/source evidence, briefs, experiments and provider/tool evaluation; depend on D04 knowledge, D02 technology, D06 finance and D05 legal.
8. **D07 Strategy & Business Development** — own venture intake/classification, portfolio/business-case synthesis and Company Factory coordination; depend on D03/D06/D05/D01.
9. **D08 Marketing & Communications** — own audience/brand/content/campaign/lead workflows and controlled publication requests; depend on D07 strategy, D05 legal, D06 finance, evidence and approvals.

This order permits bounded parallel work where listed shared contracts already exist. It does not mean that each department is built as a separate platform, nor does it imply a separate database, service or central employee.

### 10.3 Current component classification

| Capability | Existing repository evidence | Current classification / remaining gate |
|---|---|---|
| Group registry, identity, access, workforce and governance | `src/group_foundation/`; Foundation registry, trusted identity/session, access, approvals, governance and evidence tests | Implemented reference capabilities; production persistence, issuer/key custody, external durability and operational acceptance remain open |
| Shared runtime, event/outbox/inbox, scheduler, workers, health/incidents, usage and model registry | `src/ai_group_platform/`; dedicated tests under `tests/test_platform_*.py` and related platform suites | Substantial reference implementation; reconcile remaining store transaction/conformance coverage and prove production operations |
| Shared operating systems | `src/group_operating_systems/`; D01-D09 systems, task/meeting/knowledge/finance/legal/HR/marketing/strategy/technology modules | Existing functional modules; department P0 integration and owner-accepted end-to-end slices remain the gate, not module presence |
| TIA business domain | `src/tia/`; request/discovery/counterparty/website/evidence/verification/outreach/offers/analysis/reporting/agents | Reference implementation exists; bounded product development may proceed in parallel under DEC-PROGRAM-001; Group W7 must precede TIA production integration/operational acceptance; live providers and external dispatch remain gated |
| API and UI | `src/ai_group_api/`, `web/` | API/application surfaces exist; do not infer a completed executive/mobile dashboard from limited frontend footprint |
| Company Factory | `src/group_operating_systems/strategy/` and related Company Blueprint/preflight/workforce tests | Reference lifecycle/planning capabilities exist; full gated provisioning, four independent readiness dimensions and operational acceptance remain required |
| Cross-store persistence/audit | `FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md`, migration suites, audit/witness/outbox tests | 24 Foundation registry tables have checksummed migration/baseline coverage; distinct stores and independent durability remain separate gaps |
| Operations/security/recovery | Phase 6 gap matrix, platform health/incidents/backup, audit witness and runbook drafts | Partial/reference verified; production monitoring/on-call, independent witness, restore drills, key custody and measured service objectives remain open |

### 10.4 Vertical-slice delivery contract

Every vertical slice must pass these gates before it is considered accepted:

1. **Traceability:** approved source/AD/requirement/Owner decision and issue are identified.
2. **Ownership:** one functional owner, one data owner/system of record, explicit consumers and no duplicate authority.
3. **Contract:** versioned input/output/state/error/idempotency/scope semantics; provider boundary where replaceability applies.
4. **Security:** trusted actor, exact Group/Company/Business scope, least privilege, SoD and secret/data handling.
5. **Persistence:** transaction owner, migration, concurrency/CAS, retry/unknown-outcome and recovery semantics documented and tested.
6. **Evidence:** immutable source/evidence/audit linkage and observable outcome.
7. **Tests:** focused unit/contract/adversarial tests plus relevant integrated suite on the exact PR head.
8. **Operations:** health/readiness, alerts, ownership, runbook and restore/recovery proof where the component is operationally relevant.
9. **Acceptance:** consumer integration, negative/cross-scope cases, explicit owner acceptance and a separate production gate where applicable.

### 10.5 W1 GAP-06 — exact evidence

PR [#768](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/768) merged to main as `54f4f22775edecdfe946d567d0f0c56060fbadb6`. Exact tested PR head: `634a68005762034b6252e20a61114eba42f63254`.

- Regression: Foundation `list_audit_events` throws during the initial idempotency preflight; the relay propagates the exception, performs no `append_audit`, and leaves the source outbox `PENDING`.
- TIA Agent Runtime [46966585946](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46966585946): **171 passed, 0 failures, 0 errors**.
- Final Enterprise Batch [46966585914](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46966585914): **974 passed, 0 failures, 0 errors, 0 skipped**; audit baseline/idempotency and D01-D09 acceptance steps passed.
- Project Activity Ledger [46966586026](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46966586026): success; event capture only, not a test suite.

This is a test-only reference-path result. It does not establish production persistence, independent witness, complete authenticated history, cryptographic receipt verification, anti-rollback, production key custody, retention/DR or Phase 6 acceptance. Issue #521 remains open; Phase 6 remains In Progress; SQLite remains reference/development/test-only.


### 10.6 Current-main W1 review and code baseline reconciliation — 2026-12-03

- Current main review base: `1e5b7864354595699b4b5f5a3b29339a616b7750`; latest application-code baseline: PR #801 merge `0e728569359279a1685e715b32d3441da48a9d3a`.
- PR #786 merged as the refreshed successor to PR #761. The current matrix records GAP-01–GAP-05 as covered, GAP-06/GAP-07 as design/contract review, GAP-08/GAP-09 as contract-gated and GAP-10 as operationally gated. PR #761 is closed as superseded; do not treat it as open or revive its branch.
- PR #800 added the bounded W1 1B Architecture/Security decision inventory in matrix §10. It is an inventory only; it does not approve the proposed History-Proof extension, trust bootstrap, receipt format, checkpoint namespace, recovery adapter, provider, algorithm, KMS/HSM or key custody.
- PR #801 merged as `0e728569359279a1685e715b32d3441da48a9d3a`. TIA Counterparty uses the existing shared checksummed `SQLiteSchemaMigrationRunner`; matching legacy tables are adopted without row rewrite and schema drift fails closed. Exact PR head `59c703e5b4656905b1494dc8901086800d4be0f2` passed focused migration/repository tests and Final Enterprise Batch [47055894752](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47055894752). This is a SQLite reference adapter only.
- Open blockers #510, #521, #455 and #417 remain open. PR #743 is a documentation inventory; PR #744 remains parked until Group W7; PR #169 remains a Draft AIMO proposal.
- No production database, witness, recovery source, crypto profile, provider, key custody, scheduler, external alert delivery or production activation is selected. W1, Phase 6 and W7 remain unaccepted.

### 10.7 Source-level bridge boundary check — 2026-12-03

The following current-main paths were inspected to distinguish existing capability from the missing integration:

| Existing path | Verified behavior | What it does not prove |
|---|---|---|
| `src/tia/agents/reconciliation_outbox.py` | Deterministic TIA reconciliation event ID; payload-minimized Foundation `AuditEvent`; append-or-confirm by exact ID/content; source outbox acknowledged after Foundation confirmation | No witness intent/receipt is created; no independent witness acceptance or complete-history proof |
| `src/tia/agents/model_usage_audit.py` | Foundation actor is resolved and frozen; allowlisted lifecycle event is appended/confirmed; source outbox acknowledgement uses a separate PENDING→DELIVERED transaction | No Foundation-to-witness bridge, authenticated receipt or recovery-source confirmation |
| `src/group_operating_systems/tools/foundation_context.py` | `FoundationWitnessedGroupToolAuditSink` composes `SQLiteGroupToolAuditSink`, `AuditAppendWitnessCoordinator` and Foundation authorization for Group Tool calls | It is not an adapter over Foundation `audit_events`; the class name must not be mistaken for a Foundation event witness bridge |
| `src/group_operating_systems/tools/audit_witness.py` | Five-operation witness port supports PREPARED/local commit/COMMITTED and exact read-after-unknown handling | Does not enumerate complete committed history or authenticate a production receipt; current concrete witness is a test double |
| `src/group_foundation/repository.py` and `sqlite_repository.py` | Foundation `AuditEvent` carries event ID, actor, action, resource, scope, outcome, reason, time and correlation; repository append/list APIs are the Foundation audit boundary | No versioned event-class coverage policy or cross-store witness correlation contract was found in the inspected code |

Disposition: this confirms the existing design-review finding for matrix GAP-06. It does not authorize a bridge implementation. The first GAP-07 work remains a read-only, completeness-aware inventory proposal under the existing contracts; no reconciler runtime or new system of record is introduced.

---

## 11. Current-main reconciliation — 2026-12-04 (supersedes the earlier §9 execution snapshot)

This addendum refreshes the implementation evidence and next action against the 2026-12-04 repository activity, Issue #521 comments, the v1.53 Master Execution Plan and the live Phase Tracker. It does not change the approved W0-W7 sequence, capability ownership, architecture catalogue or production/activation boundaries.

### 11.1 Current repository and governance baseline

- Latest observed main HEAD: 4633fddc4a2c3b097e4fa8b18f306a3958c4a29e (2026-12-04; refreshed from the live default branch).
- Latest application-code merge relevant to W1 recovery: PR #830, merge commit e07269f3210a96fb6fb7a2316c6f9a55422499eb.
- Master Execution Plan v1.53 was refreshed by PR #833, merged as 57c16bb8c022a226e92ba425ae0b229cdd7399e5; its exact PR head 92c52cf37c122cb6f90a00e021a6a8eb2eb9bc25 passed Final Enterprise Batch run [47275977305](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47275977305).
- Live open PR search returned #743 (TIA schema-migration inventory), #744 (TIA Discovery migration, explicitly parked behind W7), and #169 (draft AIMO proposal). None authorizes TIA production integration or changes the Group-first sequence.
- Issues #510, #521, #455 and #417 remain open. #521 is the active shared Foundation blocker; #455 and #417 remain TIA-specific consumers/gates.
- Phase Tracker continues to record Phases 0-5 as accepted reference baselines, Phase 6 In Progress, and Day-One Launch not started. Reference acceptance is not production/operational acceptance.

### 11.2 W1 recovery-source and anti-rollback evidence added since the prior map baseline

The prior §5.2/§9 summary predates the following merged reference increments. Record these as implemented/tested reference semantics, not durable production services:

| PR | Added reference capability | Exact-head evidence recorded in Issue #521 |
|---|---|---|
| #815 | Signed manifest/page/receipt validation, trusted starting-checkpoint matching, digest-chain and pagination continuity, terminal head/root reconciliation | Audit Witness Conformance: 72 passed; Final Enterprise Batch: 976 passed |
| #817 | Root-signed, sequence-bound key delegation/revocation and explicit epoch-transition verification | Audit Witness Conformance: 87 passed; Final Enterprise Batch: 976 passed |
| #820 | Provider-neutral recovery-source port and signed recovery-package verifier bound to the trusted checkpoint | Audit Witness Conformance: 99 passed; Final Enterprise Batch: 976 passed |
| #822 | Signed recovery write receipts and exact cross-check against separately verified witness history | Audit Witness Conformance: 109 passed; Final Enterprise Batch: 976 passed |
| #824 | Fail-closed restore-state assessment for local/recovery/witness high-water, gap, duplicate and conflict states | Audit Witness Conformance: 117 passed; Final Enterprise Batch: 976 passed |
| #826 | Stable idempotency and crash-window resolver for FOUND / NOT_FOUND / UNAVAILABLE outcomes | Audit Witness Conformance: 128 passed; Final Enterprise Batch: 976 passed |
| #828 | Test-only recovery-source crash/snapshot fault injection, same-key retry and manifest-pinned pagination | Audit Witness Conformance: 132 passed; Final Enterprise Batch: 976 passed |
| #830 | Source-signed monotonic recovery checkpoints, exact manifest/root binding, prior-checkpoint lineage and anti-rollback/epoch checks | Audit Witness Conformance: 139 passed; Final Enterprise Batch: 976 passed |

These increments materially improve reference verification and failure-window evidence. The recovery record factory currently consumes PreparedGroupToolAuditEvent, the separate Group Tool event shape, rather than Foundation AuditEvent. They do **not** provide a durable independent recovery adapter, independent administrative/failure domain, production checkpoint store, WORM/TPM/HSM, root private-key custody/rotation, durable acknowledgement, retention, backup/restore service, scheduler, operational monitoring or production integration. A signed DURABLE receipt authenticates the source's assertion; it does not independently prove physical durability.

### 11.3 Revised W1 component classification

| W1 area | Current classification | Remaining boundary |
|---|---|---|
| 1A Persistence / transactions | Partial — provider-neutral contracts, SQLite reference runner and bounded per-store transaction/migration evidence | Repository-wide independent-store conformance; production database, cross-database atomicity, remote backup/restore, retention and DR remain open |
| 1B Audit / witness / recovery | Stronger partial reference protocol — manifest/page/receipt verification, delegated key/epoch semantics, recovery-package verification, write-receipt comparison, restore-state assessment, crash resolver and monotonic checkpoint reference are tested | Independent durable witness/recovery source and checkpoint persistence; complete-history/source-retention proof; approved trust-root/key custody; runtime append/restore integration; operational acceptance remain open |
| 1C Workload identity / credentials | Partial — trusted principal/session/replay and reference bootstrap contracts | Production signer/verifier, approved profile and key lifecycle, durable production replay/session stores, distributed middleware/revocation and unknown-issuance reconciliation remain open |
| 1D Operator workflow / recovery | Partial — Foundation approvals/SoD, incident/health, internal inbox and reference recovery procedures | Consolidated authorized exception workflow, external alert delivery/on-call, independent reviewer operations, exercised restore drills, retention and accepted runbooks remain open |

Do not describe W1 as accepted or production-ready. Issue #521 remains OPEN; W1 is still a blocker to W2/VS-01. Issue #455 remains a separate TIA production-control gate.

### 11.4 Updated immediate execution sequence

Follow the current Master Execution Plan v1.54 §11. The next work is a bounded Architecture/Security/Operations contract review, not a new runtime bridge or production adapter:

1. **GAP-06 — Foundation-to-witness event-class bridge:** inspect and approve the event-class coverage owner, immutable cross-store correlation, source acknowledgement states, stream/epoch mapping, receipt/history verification and quarantine/replay authority. Existing TIA relays append to Foundation audit; the witnessed Group Tool sink is a separate audit boundary, not a Foundation audit bridge.
2. **GAP-07 — cross-store completeness:** design the first reconciler as read-only, with complete enumeration/high-water semantics and explicit confirmed-match, confirmed-gap, conflict and unknown/not-provable outcomes. Incomplete pages, permission limits, retention gaps or inconsistent snapshots must never yield a healthy result.
3. **GAP-08/GAP-09 — history proof and recovery trust:** reconcile the newly tested PR #815–#830 reference semantics with the existing proposed contracts. Architecture/Security/Operations review must decide what proof is still missing for independent recovery-source administration, trusted checkpoint persistence, retention/restore skew and operational ownership. Do not invent cryptographic profiles, trust roots, providers, KMS/HSM or key custody.
4. **GAP-10 / W1 1D — operator controls:** reuse HealthRegistry, HealthIncidentBridge, Incident Registry and the internal notification inbox. External alert delivery, paging/on-call, operational thresholds, independent reviewer separation and restore exercises remain unaccepted; do not create a second incident or notification system.
5. Continue W1 1A/1C only for newly evidenced failure windows. Preserve independent store transaction ownership and existing identity contracts; no generic constructor sweep or universal Unit-of-Work.
6. **Only after W1 acceptance:** proceed to W2 canonical Group task/execution/result/event reconciliation; then deliver VS-01 as a real Group work lifecycle using explicit Group/TIA adapters without replacing either system of record.
7. Complete W3 D01-D09 P0 integration, W4 Company Factory under AD-066, W5 cross-department scenarios, W6 operational/security/recovery acceptance and explicit Owner W7 acceptance. Resume TIA production integration only after W7. Day-One launch remains a separate Owner decision.

### 11.5 Map maintenance disposition

- Sections 3, 4, 6 and 7 remain the approved dependency graph, ownership matrix, vertical-slice pattern and universal component gates; no redesign is warranted from the current evidence.
- Section 5.2 and the prior §9 snapshot must be read together with this addendum; where W1 1B evidence differs, this 2026-12-04 reconciliation is the newer status.
- No department, employee, service, system of record, provider, production database, paid usage, live credential, outbound commercial action, deployment or launch is created or authorized by this map update.
- PR #836 proposes Master Execution Plan v1.54 and refreshes the W1 review record. The next dependency-safe increment is the GAP-06/GAP-07 Architecture/Security review and GAP-08/GAP-09 Operations reconciliation described above, while preserving the W1 gate.


### 11.6 W1 EC-05 / F-01 — evidence registration scope characterization (2026-12-06)

- PR [#984](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/984) merged as `14746ca585f9f9f17e083bdc62233707bdf6989e`; exact tested head `c60d7d9a738ffe41a7263ff60b743308bf02d661`.
- Added `test_register_evidence_as_currently_does_not_require_exact_scope_permission` in `tests/test_trusted_identity.py`. The authenticated active employee has a valid Business resource but no scoped evidence-registration grant; the current `FoundationApplication.register_evidence_as` facade still registers the object and metadata.
- Exact-head Final Enterprise Batch run [47682878078](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47682878078) and Project Activity Ledger run [47682873248](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47682873248) succeeded.
- Classification: test-only characterization of the existing F-01 facade gap. It does not add a permission identifier, change runtime behavior, or establish a desired authorization policy. The test uses the in-memory evidence content adapter and is reference evidence only.
- **Remaining:** D02/D05 must define and accept the exact evidence-registration permission/action mapping and required review before any runtime authorization patch. Do not infer permission from uploader identity, resource existence or storage scope. W1 remains OPEN and blocks W2; AD-040 remains NOT STARTED / NOT ACCEPTED; production evidence storage and independent recovery remain separate acceptance obligations.


### 11.7 W1 EC-05 — preserve receipt-integrity failure when compensating cleanup fails (PR #995, 2026-12-06)

- PR [#995](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/995) merged as `6526b46986e227eb1600a83da99800f454a9db64`; exact tested head `0abad35f4c75fe6d3249a6be087e14e106debddf`.
- In `src/group_foundation/evidence.py`, when the content-store receipt size/digest does not match the submitted content, the service now preserves the primary `InvalidRecordError` if compensating `delete_scoped` also fails, chaining the cleanup exception as its cause.
- Replaced the previous characterization in `tests/test_evidence_registry.py` with a regression asserting primary-error precedence, explicit cleanup cause, no metadata/audit publication and continued visibility of the scoped orphan through the existing read-only listing.
- Exact-head Final Enterprise Batch run [47688874820](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47688874820): **983 passed, 0 failures, 0 errors, 0 skipped** across 124 acceptance modules; TIA tests excluded. Activity Ledger run [47688874818](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47688874818) succeeded.
- Classification: bounded Foundation reference-path error-precedence fix with regression coverage. It does not prove production object-store behavior, durable cross-store intent/acknowledgement, exact-scope evidence authorization, production retention or W1 acceptance. The orphan remains discoverable, not automatically deleted.
- **Next:** continue EC-05 exact-scope authorization policy and cross-store ambiguity design through Owner-led internal verification under DEC-GROUP-003. No external reviewer is a prerequisite; no permission names/grants are inferred from this fix.


## 12. AD-001–AD-073 capability reconciliation link — 2026-12-07

The complete catalogue-level AD crosswalk and initial evidence classifications are maintained in `OWNER_DIRECTED_ENTERPRISE_CAPABILITY_RECONCILIATION_AND_REWORK_PREVENTION.md` §12. This dependency map remains the ownership/dependency reference; it does not duplicate the 73 architecture specifications or turn each AD into a standalone service.

Implementation order remains dependency-led: W0 source/evidence reconciliation; W1 Foundation identity, authorization, persistence, audit and recovery; W2 canonical execution/shared services; W3 D01–D09 P0 workflows; W4 AD-066 Company Factory; W5 cross-department scenarios; W6 operations/security/continuity; W7 Group acceptance; TIA production integration after W7. Company Factory activates only applicable capabilities and reuses Group Core/specialist packs/company modules.

The 73-row crosswalk is an initial working classification, not per-AD acceptance. Each row must be validated with exact code, test, CI and operational evidence before W0 closes. Canonical design specifications for AD-037/042/043/044 are recovered; AD-047 approval is evidenced but its full specification remains a source-recovery gap; AD-048/057/058 baseline catalogue entries are approved, while their separate reviewed adaptation proposals remain unratified; AD-057's original detailed specification remains source-limited. No AD-074 is created.

## 13. DEC-GROUP-015 — Group Command Center and multimodal interaction (2026-12-07)

Canonical requirement: `docs/product/GROUP_COMMAND_CENTER_AND_MULTIMODAL_INTERACTION_REQUIREMENTS.md`. The Group Command Center is the comprehensive Holding management and operating experience; Telegram is a Group-wide companion adapter. Both web/mobile and Telegram must use the same governed backend intake, identity, authorization, task, document, event and audit services. Text, voice/audio and file/document inputs preserve original payloads and provenance; transcripts/OCR/extractions are linked derived artifacts. The Document Center reuses AD-038; AD-037 owns the workplace/interaction experience; AD-058 governs relevant external stakeholder interaction.

Dependency order is unchanged. W0 maps source and implementation evidence; W1 must close its identity, exact authorization, persistence, audit and recovery gates before W2. The dashboard/Telegram experience must not bypass W1 or create parallel task/document/approval stores. Later acceptance belongs in the existing W3/W5/W6/W7 work packages according to the actual integration slice. No new phase, AD ID, department or production authorization is created.

## 14. W0 source evidence — mobile dashboard, Telegram and voice (2026-12-07)

W0 source register §6.72 maps the bounded current implementation: `mobile/dashboard.py` is a compact projection builder; `mobile/telegram_adapter.py` and `telegram_gateway.py` implement normalized text-command ingress, pairing, exact-scope authorization port, deduplication, transactional inbox/outbox and an injected document-intake port; `mobile/voice_and_calls.py` provides provider-neutral voice-draft and call-policy contracts. The corresponding focused test modules and Telegram workflow are identified in §6.72.

Not established by inspected source: complete Group Command Center UI, multi-domain read orchestration, Document Center, deployed Telegram webhook/outbound delivery, concrete secure document intake, Telegram voice/audio download and storage, live transcription/TTS, or in-app calling. DEC-GROUP-015 is the approved target, not implementation evidence.

W0 continues the source inventory. W1 remains OPEN/BLOCKING W2; do not turn these reference components into a production authority surface or add cross-domain reads before exact identity/scope authorization and persistence/audit/recovery gates are accepted. Extend existing components under the existing W3/W5/W6/W7 sequence; no new phase or duplicate store.

## 15. W0 source evidence — evidence registry versus Document Center (2026-12-07)

W0 source register §6.73 records the exact inspection of `group_foundation/evidence.py`, `filesystem_evidence_store.py`, `EVIDENCE_REGISTRY_DESIGN.md` and `test_filesystem_evidence_store.py`. The existing scoped evidence registry and local filesystem adapter are reference capabilities; the adapter declares encryption_at_rest=false, retention_enforced=false and signed_download_urls=false.

A general Document Center, secure web/mobile upload and preview, malware scanning, general document version/review lifecycle, secure download/export, OCR/extraction and production Telegram file ingestion are not established by the inspected paths. Evidence attachment is not equivalent to document management.

W1 exact-scope evidence authorization, cross-store UNKNOWN semantics, audit completeness, independent recovery, administrative separation and Owner-approved retention remain dependencies. Reuse AD-038; do not create a parallel document store or start production document access before the applicable gates.

## 16. W0 source evidence — TIA claim provenance versus file evidence (2026-12-07)

W0 source register §6.74 maps `tia/evidence/models.py`, `sqlite_repository.py` and `tests/test_tia_evidence.py`. TIA `EvidenceItem`/`ClaimAssessment` persist source observations and attributed claim assessments; the repository does not fetch/validate websites or store file bytes. Foundation `EvidenceRecord`/`EvidenceContentStore` instead manage resource-scoped files and integrity metadata.

Keep these record families typed and linked, not merged: a source observation is not a downloadable document, and a file digest does not validate a commercial claim. Group Knowledge/Document Center may connect them through explicit references and provenance. Cross-company reads remain gated by W1 exact-scope authorization and audit.

## 17. W0 source evidence — D04 knowledge, workforce learning and commercial outcome learning (2026-12-07)

See W0 source register §6.75. Existing D04 knowledge service provides Draft→independent Review→Owner-approved Publish, supersession/archive history and purpose-audited Published-only reads with classification/audience checks. D04 learning provides Group-scoped training modules, assessments, paths, human/AI assignments and verified evaluation results. Marketing captures evidence-referenced campaign performance snapshots; finance and D03 research preserve their own domain records.

These are not equivalent to the approved automatic Group-wide commercial outcome-learning loop. The inspected code does not establish one shared event/learning contract connecting supplier responsiveness, quote/negotiation, delivery/quality, cost, customer and settlement outcomes to reusable Group recommendations. Nor does it itself implement Share-by-Default discovery/reuse without routine per-record publication friction.

Reconcile in existing AD-003/018/036/041, D03/D04 and commercial architectures. Preserve narrow protected-data controls and source provenance; do not create a parallel knowledge store. W1 exact-scope authorization/audit/recovery remains a prerequisite to expanding cross-company reads.
## 18. W0 source evidence — task execution, handoffs, outputs and SLA (2026-12-07)

See W0 source register §6.76. Task execution envelope, lifecycle, evidence-backed outputs/review, cross-department handoffs and task performance calculations have concrete domain/application code and focused test suites. The SLA reference runtime is explicitly local SQLite, caller-driven and non-background; the integrated D01 cycle uses synthetic ports/test-only catalog approval. These do not prove production autonomous dispatch, durable distributed execution or live external operations.

Dependencies: W1 exact-scope identity/authorization/audit and durable-store gates; W3 approved department capability packages; W5 integrated cross-department scenarios; W6 production worker/scheduler recovery and operational security; W7 enterprise acceptance. Human-required work must reuse the approved dual-dashboard Owner/VP atomic claim pattern, while task assignment remains distinct from transaction approval. Link task/output/handoff evidence to commercial outcomes and the §6.75 institutional learning loop. No parallel task platform or new phase.
## 19. W0 source evidence — TIA queued agent execution and recovery (2026-12-07)

See W0 source register §6.77. TIA contains an implemented reference worker path: exact-scope role-bound envelopes, task-scoped Foundation authorization, injected executor, SQLite lease/attempt store, fencing generations, lease renewal, bounded retry/failover, result validation, dead-letter/review handling and unknown-effect protection. The worker is caller-driven via bounded `run_once`; queue, executor and authorizer production deployment are not established by these sources.

Dependencies: W1 identity/authorization/audit and durable recovery gates; W2 shared execution/event services; W3 department capability packages; W5 integrated cross-department scenarios; W6 worker/queue operational recovery; W7 acceptance. Reuse the TIA implementation without creating a parallel Group queue; retain typed links among TIA AgentTask, Group TaskExecutionEnvelope, TaskRecord, Assignment and WorkItem. Preserve idempotency, fencing, effect class and review of uncertain external effects.
## 20. W0 source evidence — venture lifecycle and Company Factory (2026-12-07)

See W0 source register §6.78. D07 has versioned pre-evidence venture intake, explainable classification, conditional department/work-package evaluation, independent review, Owner decision and explicit catalog package binding. Company Factory has versioned blueprint, planned platform registry provisioning, company operating/role/workflow/environment plans, four evidence-backed readiness dimensions, non-authorizing consistency preflight, exact source-chain Owner decision and D09 workforce preparation/fit assessment.

Dependencies: W1 identity/authority/audit and durable evidence; W3 approved department packages; W4 Company Factory; W5 end-to-end opportunity-to-company scenarios; W6 legal/operational continuity and activation safety; W7 enterprise acceptance. The current source chain intentionally stops before legal entity creation, workforce/permission provisioning, systems/integrations, customer channels and launch. Reconcile VP delegated authority and AD-005 Group Core + specialist-pack selection; maintain distinct platform registry and legal-entity records. Link actual outcomes to §6.75 learning and §6.76–§6.77 execution records. No parallel Company Factory or new phase.
## 21. W0 evidence — TIA and Group Core / D07 opportunity integration (2026-12-07)

See W0 source register §6.79. TIA already reuses Foundation trusted identity, exact Group/Company/Business scope, scoped permissions, audit, approval requests, provider governance and agent workload authorization. Its internal request→discovery→candidate→evidence/verification→RFQ/offer→analysis/risk/report chain has focused and end-to-end tests.

No typed TIA-to-D07 opportunity/counterparty/evidence adapter was established in the inspected code. D07 `OpportunityRecord` carries generic source/evidence references; venture evaluation describes D07 reconciliation but does not itself consume TIA commercial records. The required handoff is therefore a W0 gap to be specified against existing AD-003/018/036/041, AD-009, AD-072 and Group execution/outbox services—not a reason to create a parallel opportunity or counterparty system.

Dependencies: W1 Foundation authorization/audit/evidence/outbox boundaries; W2 canonical shared execution and event services; W3 D03/D04/D07 approved capability packages; W5 end-to-end cross-department opportunity scenarios; W6 retry/recovery/observability; W7 enterprise acceptance. Preserve source-domain ownership, typed references, exact scope, idempotency, provenance and independent authority gates. No new phase or AD ID.


## 22. W0 dependency — Company Factory specialist-pack selection and activation boundary (2026-12-07)

See W0 source register §6.80. The inspected Company Blueprint/Operating Plan/Preflight path supports descriptive company-specific capability planning and exact cross-artifact coverage checks, but does not establish typed Group Core capability selection or versioned Industry/Commodity Specialist Pack resolution. Existing test fixtures prove non-activating planning consistency, not pack catalogue resolution.

Dependencies: preserve DEC-GROUP-005 and AD-066; W1 identity, scope, audit and durable evidence controls; W3 approved department capability packages; W4 Company Factory; W5 company-model and cross-company scenarios; W6 pack-version change, rollback and activation safety; W7 enterprise acceptance. Preflight must validate exact pack/version compatibility and dependency closure while remaining non-authorizing. Pack activation, workforce/agent assignment, permissions, systems/integrations and launch remain separate governed stages. No parallel catalogue, new AD ID or phase.


## 23. W0 dependency — department catalog approval, D07 binding and Company Factory composition (2026-12-07)

See W0 source register §6.81. The Department Capability Catalog and TaskEnvelope binder exist as reference metadata contracts; catalog approval cases/events and Foundation audit have an application/API path. The inspected approval service does not bridge an Approved case into an authoritative immutable `CatalogStatus.APPROVED` catalog projection, while downstream readiness/binding requires that status. D01 has one seed builder (4 services, 4 tasks, 4 prompts, 18 tools, 4 evaluation suites), all Draft; D02–D09 catalogue seed coverage is not evidenced by the bounded search. D07 has explicit, independently reviewed work-package binding to exact approved packages, but current tests construct synthetic Approved catalog fixtures. Company Factory does not consume the catalog or bind selected Group Core/specialist packs in Blueprint/preflight.

Dependencies: W1 exact-scope identity, authorization, approval/audit, snapshot integrity and durable recovery; W2 canonical execution/event services; W3 all nine department P0 package definitions, approval projection and acceptance; W4 AD-066 Company Factory typed capability/pack composition; W5 D07 opportunity-to-task-to-company scenarios; W6 catalog/pack version change, recovery, operational monitoring and activation safety; W7 enterprise acceptance. Preserve separate records for catalog definition, catalog approval case, D07 mapping/review, Group task, Company Blueprint and runtime activation. No parallel catalog, new AD ID or phase; W2 remains blocked by W1.


## 24. W0 dependency — provider lifecycle, adapter registry and P0 integration matrix (2026-12-07)

See W0 source register §6.82. Current code has a reusable Business-scoped provider execution/metering primitive plus TIA-scoped Discovery/Website and model-provider registries/adapters. It does not establish the Group-wide Provider Pool Registry, shared Capability Contract/Adapter Manifest catalogue, policy router, nine-department integration matrix or universal conformance/activation/rollback lifecycle specified under DEC-ARCH-002. Provider receipt authenticity and production billing-grade settlement remain open under Issue #455.

Dependencies: W1 exact-scope authorization, audit, credential/session and durable recovery boundaries; W2 canonical execution/tool contracts; W3 P0 integration matrix and internal/adapter/manual dispositions for D01–D09; W4 Company Factory provider/capability selection with isolated configuration and no automatic credentials/paid activation; W5 cross-department conformance and controlled switching tests; W6 quotas/cost, secrets, monitoring, incident, rollback, export and runbooks; W7 evidence-backed Owner acceptance. Reuse TIA registries and provider executor where semantics fit; do not merge TIA-specific records or build a parallel provider system. No vendor selection, credentials, paid service, production activation or new phase.


## 26. W0 dependency — AD-059 simplified scope approved (2026-12-07)

The Owner approved a concise AD-059 scope covering counterparty/transaction risk indicators, inconsistency detection, evidence/history, and escalation for qualified review. Dependencies: AD-016, AD-028 and AD-060. Reuse existing Group records and controls; do not infer legal obligations or treat alerts as findings. Jurisdictional rules require validation and reserved actions remain approval-gated. Design approval does not establish implementation. W1 remains OPEN / BLOCKING W2; W7 acceptance remains required.

## 27. W0 dependency — AD-060 credit and trade-finance coverage (2026-12-07)

Reuse D06 ledger, invoice/settlement, budget and funding records where applicable, but preserve the distinction between these records and AD-060 credit/facility decisions. W0 has not established a complete AD-060 workflow or detailed approved specification. Any later design must link to AD-016 risk, AD-029 finance, AD-030 legal and relevant trade records; W1 controls and W7 acceptance remain mandatory. No lending or guarantee execution is inferred.

## 28. W0 dependency — AD-061 due-diligence coverage (2026-12-07)

Reuse D05 legal-entity, contract, official-source and compliance-obligation records where appropriate. A dedicated AD-061 supplier/value-chain assessment, remediation and monitoring lifecycle remains unverified. Any future work must preserve evidence, jurisdiction, review and Owner approval boundaries; do not infer universal obligations. W1 controls and W7 acceptance remain mandatory.

## 29. W0 dependency — AD-062–AD-064 specialist coverage (2026-12-07)

Reuse D08 rights evidence, D03 source governance and D02 incident primitives without treating them as complete architecture coverage. W3 maps departmental capabilities; W5 validates cross-company scenarios; W6 proves incident, continuity and recovery operations; W7 accepts evidence. Preserve separate ownership for IP rights, information integrity and enterprise crisis command.

## 30. W0 AD-065–AD-073 implementation dependency summary (2026-12-07)

- **AD-065–066:** Group intelligence feeds market/country context into D07; Company Factory reuses AD-019, existing departments and shared services. Company creation and activation remain separate approvals.
- **AD-067–068:** reuse AD-021 relationships, AD-030 legal contracts, AD-019 portfolio and D06 financial analysis; no inferred JV, equity, acquisition or capital transaction.
- **AD-069–070:** reuse AD-022 commercial/customer, AD-032 marketing, AD-058 collaboration and AD-030 legal; listing preparation is not a marketplace, and brand/license records are not franchise operations.
- **AD-071–072:** reuse AD-017 governance, AD-028 trade, AD-052 market entry, AD-022 commercial and AD-050 pricing; catalogue scope is not an operating government-relations or tender lifecycle.
- **AD-073:** reuse AD-002 operating model and AD-034 service management; D01 catalogue/handoff primitives do not prove Group-wide service contracts, SLAs/OLAs or intercompany delivery.

Detailed classifications are in W0 source register §§6.62–6.70. W3/W5/W6/W7 remain the implementation, integration, operational and acceptance gates; no new phase or architecture ID is created. W1 remains OPEN / BLOCKING W2.

## 31. W0 dependency — trusted Finance and Legal read paths (2026-12-07)

Reuse D06 invoice/budget/ledger and D05 legal records, but complete authorized/audited read, exact-scope search, pagination and bulk contracts before relying on them as Group intelligence inputs. The current bounded review found invoice and legal due-obligation listings capped at 500 without completeness detection, while budget reports fail closed at the same cap; D06 invoice/budget/ledger read facades lack focused service-level test invocations and D05 due-obligations has only a happy-path read test. Knowledge/Research reads remain exact-scope, purpose-bound and audited, but no Group Intelligence principal or cross-company read/search service is implemented; Group-wide knowledge reuse is not automatically delivered by these services. Add explicit completeness/snapshot semantics, purpose, denial, audit-failure and pagination tests at the existing service boundaries; implement the DEC-GROUP-004 exception only under its dedicated W1 authorization/audit contract. Bind source provenance and freshness consistently. Keep repository methods separate from application authorization/audit services. Reconcile within AD-003/018/036/038/041 and existing Finance/Legal services; no duplicate read model. W1 shared authorization/audit exit evidence remains a prerequisite to W2.

## 32. W0 audit completeness dependency (2026-12-07)

W0 can identify current source read paths and known gaps, but cannot claim a complete audit producer/read/search/bulk inventory until W1 supplies the approved D05 event classes, D02 producer/envelope/correlation contract and stable enumeration completeness boundary, with D01 operational handling and AD-040 assurance. Preserve UNKNOWN / NOT_PROVABLE for incomplete lists. Issue #521 and W1 GAP-06–GAP-10 remain the governing work; W1 acceptance blocks W2.

## 33. W0 source freshness dependency (2026-12-07)

Reuse TIA source/offer/verification timestamps and the third-party inventory contract; connect them through existing AD-003/018/036/038/041 provenance and analytics services. Define source/product/market/decision-specific freshness, refresh, stale-state and UNKNOWN behavior before cross-domain aggregation. Inventory design is not runtime implementation. Preserve immutable history; no global TTL or automatic current-availability claim.


## 34. W3 departmental service and handoff contract closure — 2026-12-14

AG-DSHC-001 v1.0.0 is now the canonical internal service/interface contract set for D01–D09. It defines the common WorkItem/TaskExecutionEnvelope use, nine department service input/output/acceptance boundaries, explicit HandoffRecord protocol, six existing cross-department scenario bindings, specialist ownership and Owner-reserved actions. Contract design is **APPROVED UNDER DELEGATION**; see `docs/organization/DEPARTMENT_SERVICE_AND_HANDOFF_CONTRACTS.md`.

This closes the interface-definition gap only. It does not close W1, authorize W2, approve/activate department catalogues, seed Foundation grants, instantiate agents, connect production persistence/evidence/scheduler/runtime, or resume TIA production integration. Current-main evidence still shows D01 catalogue packages Draft, no boundedly identified D02–D09 seed builders, and no authoritative approval-case-to-immutable-Approved-catalog projection. Follow the contract document's dependency-safe implementation order and preserve W0–W7, Issue #521 and TIA Issue #455.

---
## Owner-approved Group ↔ TIA ownership and dependency update — 2026-12-16

The Owner confirmed that AI Group must remain a complete enterprise platform for multiple Group companies. TIA is intended to be **created, governed and managed by AI Group**, not treated as a standalone product that precedes or replaces the Group engine. TIA is the first operating business/use case proving the Group's shared capabilities. Other future companies must be able to consume the same shared departments and Foundation services without duplicating them.

Dependency implications:
1. W1 Foundation identity, authorization, exact-scope isolation, audit and authority are prerequisites to trusted company/business operation.
2. W2 canonical execution/workforce/services are prerequisites to consistent Group-managed operating workflows.
3. W3 nine departmental P0 capabilities supply shared professional services to TIA and later companies.
4. W4 Company Factory governs company classification, blueprint, preflight and gated provisioning; platform records are not legal incorporation.
5. W5/W6 prove cross-department operation, security, observability and continuity.
6. W7 accepts the Group engine; only then may TIA production composition and operational acceptance pass the Group production dependency gates.

Bounded TIA non-production development may run in parallel where it does not create a competing system of record or bypass W1/DB2-L/W7. TIA production remains gated.

**Approved programme weights:** Group 60%, TIA 40%. Provisional estimates are Group 25%, TIA product 55%, TIA operational readiness 10%, TIA composite ~42%, overall ~32%; do not treat these as gate statuses.

**Controlling execution dashboard:** `docs/implementation/AI_GROUP_TIA_MASTER_REVIEW_AND_EXECUTION_ROADMAP.md`. Existing service ownership remains unchanged: D03 owns canonical research records; D05 legal/rights; D06 finance/remuneration; D07 opportunity identity/lifecycle. Do not create parallel masters.

---
## Current-main W0 reconciliation and W1 transaction correction — 16 December 2026

Current baseline: `3f7b13344ad4e51128137176c5ce5f26b5a744f8`. Detailed evidence: `docs/implementation/AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`.

The 73-AD catalogue and department map are complete at the architecture-ID relevance level, but requirement-level traceability is incomplete: 68 unique TR-BASE IDs across 74 rows, six duplicated identifiers (051–056), and 13 AD IDs not directly referenced by the base traceability matrix. This is a W0 traceability gap, not authority to create new ADs or duplicate records.

PR #1625 corrected the implicit PostgreSQL transaction left by trusted session/identity reads in `_trusted_employee_id()`; standalone authorization can now reach the durable COMMITTED audit path. Exact-head and post-merge required checks passed. PR #1623 was closed unmerged. This does not prove the protected-operation authorization UoW or independent audit recovery.

Dependencies remain:
1. W0 source restoration and source→requirement→AD→code→test→operations crosswalk.
2. W1 production-reachable Foundation identity, exact-scope authorization, protected-operation UoW, durable audit/witness/recovery.
3. DB2-L transaction/outbox/reconciliation and restore acceptance.
4. W2 canonical execution/workforce; W3 shared D01–D09 P0 services; W4 Company Factory; W5 integrated scenarios; W6 operations/continuity; W7 formal Group acceptance.
5. TIA production composition and operational acceptance after Group gates.

AI Group remains the full multi-company platform; TIA is an AI Group-created and managed operating business consuming shared services. Do not reverse this dependency or narrow the platform to TIA.

---
## Current-main PR stack disposition — 16 December 2026

The current main baseline is `b5b718fa776c8091578d7d5e7154f9f3f40d1353`. W0 decision PR #1627 ported three delegated design baselines and preserved the W0 checklist update. Four stale W0 drafts (#1258/#1260/#1261/#1259) and superseded W1 PR #1623 were closed unmerged after preservation/correction. Ten older drafts remain non-mergeable and are not dependencies or accepted scope. Reconcile only unique current findings; no bulk rebase/merge. Itemized statuses are in the W0 baseline register §8.

---
## Historical W1 D02 standalone receipt boundary — superseded by PR #1629

This paragraph records the pre-#1629 state only. PR #1629 subsequently merged and restored COMMITTED-only standalone authorization per D02. The remaining production-reachable Foundation composition and protected-operation UoW gaps remain open; W1 continues to block W2.

---
## Final W1 D02 standalone authorization status — 16 December 2026

Current main: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1625 fixed the trusted identity read transaction lifecycle; PR #1629 removed the facade-owned transaction and `allow_staged=True` from standalone `check_scope_access_as()`. Standalone authorization now rejects caller-owned transactions and requires default `allow_staged=False` / durable COMMITTED audit.

Exact-head checks on #1629 head `b0b7b22318d7232630cfe7f748b73cc273a466dc`: PostgreSQL 519 passed (`49881699151`); Final Enterprise Batch 1,055 passed, 0 failures/errors/skips (`49881699559`, TIA excluded); Activity Ledger `49881699185`; DB2-L AST `49881699339`; W1 D05 AST `49881699182`; Workload Auth `49881699278`; EC-06 `49881699198`. Post-merge W1 D05 census `49882275792` and Activity Ledger `49882275641` succeeded.

#1623 closed unmerged; #1625 and #1629 merged. W1 remains OPEN/BLOCKING W2; no production protected-operation UoW, production composition, full injected-binding closure, denial durability or independent audit recovery is claimed.

---
## W1 production composition and protected-operation UoW evidence — 16 December 2026

The current W1 D05 AST/source census v5 records 43 source-level `require_scope` calls across 37 files, including 38 injected authorizer Protocol calls. Its constructor scan covered 425 source files and 353 test/reference files with zero parse errors; it found 194 direct-name constructor candidates across the 38 classes, but only three source constructor candidates, all inside `build_foundation_group_tool_broker`, which has no non-test source caller. All 38 classes have test/reference constructor candidates; 35 have no direct source constructor candidate in `src/`. `FoundationApplication` itself has test/reference construction only. Six injected `AccessController.require` callers and all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE. Post-merge W1 D05 census `49882275792` passed.

No production source callsite currently opts into `allow_staged=True`; the staged adapter methods/tests exist, but no proven production protected operation combines its write and Foundation audit event in the same caller-owned Workforce UoW. This is a composition and transaction-boundary gap, not a missing unit test.

The next integrated W1 batch must establish the real Group API/worker composition root, bind the 38 injected authorizers and six AccessController callers to concrete Foundation implementations and active permission IDs, select one concrete protected operation with a same-connection UoW, and prove committed/staged/denial/lost-ack/rollback/restart/recovery semantics. No generic callback API or blanket staged permission should be introduced.


## Final repository checkpoint after PR #1629 — 16 December 2026

Latest repository main: `f0b1330080401e2b9c6e71620bc3bd96f98f43a4` (documentation synchronization); latest application-source baseline: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`.

PR #1623 is closed unmerged/superseded. PR #1625 corrected trusted identity read transaction ownership; PR #1629 restored COMMITTED-only standalone authorization per D02. Exact-head and post-merge checks are recorded in the W0 baseline register. W1 remains open because the production-reachable Foundation composition and concrete protected-operation UoW are not proven; no production source callsite currently opts into STAGED. This remains a W1 prerequisite before W2.


---
## Current-main checkpoint after PR #1634 — 16 December 2026

Repository `main`: `ffd75714caa809c690f76771c40aba3763b37d18`. Latest application-source baseline: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`; PR #1634 was documentation-only. The five original project documents are historical seed lineage and do not require restoration. W0 continues as successor-record traceability and evidence reconciliation, not seed-file recovery.

PR #1634 exact-head Enterprise Batch and Project Activity Ledger checks passed. No post-merge `push` workflow runs were returned for the merge SHA. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN / GATED.


---
## W0 traceability integrity checkpoint — 16 December 2026

Base main before this batch: `0f67adafc59de51366c268598ee55d2353cc191f`. The corrected TRACEABILITY_MATRIX has 73 rows / 73 unique internal keys after removing six byte-identical duplicate copies and adding TR-BASE-069..073 from Owner-approved AD-037/042/043/044 specifications and the Owner-approved AD-059 scope. Direct AD mapping is 66/73; seven remaining architecture-level requirement gaps are explicitly dispositioned in W0 baseline §5.1. AD-049 and AD-059 are mapped for bounded scope but remain unevidenced operationally. No new architecture, department, service or system of record is introduced. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2.


---
## Post-PR #1636 W0 current-main checkpoint — 16 December 2026

Current main: `0c997ec2d0dedf072cafd9abe89c3150f69bdccb`. The W0 source register cross-references TR-BASE-069..073 at the relevant approved AD scope sections. Seven architecture IDs remain direct requirement-elaboration gaps: AD-061, AD-062, AD-063, AD-068, AD-070, AD-071 and AD-072. Matrix status is 73 rows / 73 unique keys and 66/73 direct AD mappings. No new architecture, department, service or system of record was introduced. PR #1636 exact-head checks passed; no post-merge push runs were returned. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2.


---
## Post-PR #1637 W0 source/test evidence checkpoint — 16 December 2026

Current main: `922571cee68457f29c30a75c0e8de55cb8ca2c95`. W0 source register §6.151 documents bounded source/test evidence for AD-061/062/063/068/072 and bounded negative-search results for AD-070/071. Existing D05/D08/D03/D07/TIA primitives are partial and do not close the seven remaining direct AD requirement-elaboration gaps. No new architecture, department, service or system of record is introduced. PR #1637 exact-head checks passed; no post-merge push run was returned. W0 remains ACTIVE / NOT CLOSED.


---
## W0 Owner decision gate — 16 December 2026

Current main before this batch: `fa63f6def654f442325e26879084fde331215b19`. The seven remaining direct AD requirement-elaboration gaps are consolidated in [W0 Owner Decision Gap Register](W0_OWNER_DECISION_GAP_REGISTER_2026-12-16.md). The register is a decision brief only. Do not implement new architecture scope until Owner-approved requirements, owners, canonical records and acceptance criteria exist. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2.


---
## W0 governance decision check — 16 December 2026

Current main before this batch: `8d8b962e9186efac065f252f43c7f619c7731d3f`. The Owner Decision Gap Register records a bounded search of DECISION_REGISTER and OWNER_DECISIONS_AND_CONTINUITY_RECORD; no explicit decision reference for AD-061/062/063/068/070/071/072 was found. This is not proof that no broader decision applies. Owner confirmation is required before creating requirements or implementation scope. W0 remains ACTIVE / NOT CLOSED.


---
## W0 post-PR #1640 checkpoint — 16 December 2026

Current main: `276e1954825ce88e833a9257157b9e76d36b58df`. PR #1640 exact-head Enterprise Batch and Activity Ledger checks passed; post-merge Activity Ledger passed; no post-merge Enterprise Batch run was returned. Seven direct AD gaps remain pending Owner disposition; no new architecture, department, service or system of record is introduced. W0 remains ACTIVE / NOT CLOSED.
