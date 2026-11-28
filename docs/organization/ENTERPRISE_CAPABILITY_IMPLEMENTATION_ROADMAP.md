# AI Group Enterprise Capability Implementation Roadmap

**Status:** Proposed dependency-ordered roadmap  
**Owner direction:** Pause TIA feature expansion and Phase 6 resumption until enterprise capability readiness is evidenced and accepted.

## 1. Guiding sequence

Do not implement nine isolated software stacks. Complete the common enterprise operating contract first, then build specialist domain systems on shared platform services, then prove cross-department workflows.

The order is dependency-driven:
1. Define what work means and who owns it.
2. Define identity, authority, evidence, approvals and handoffs.
3. Define the professional operating capabilities of each department.
4. Implement the shared registries/contracts and specialist systems.
5. Evaluate prompts/tools and prove representative workflows.
6. Resume TIA only after the enterprise gate.

## 2. Workstreams and gates

### Workstream A — Specification baseline and traceability
**Artifacts:** audit method, nine DOS drafts, capability register, architecture traceability, task/prompt/tool standard, repository findings.

**Exit:** each source responsibility maps to a capability, task type, output and owner; gaps and unknowns are explicit; Owner/CEO review completed.

### Workstream B — Canonical enterprise execution model
**Artifacts:** WorkItem, ExecutionRun, ExecutionResult, TaskDefinition, PromptPackage, ToolManifest, EvaluationSuite, Handoff and Review/Approval contracts.

**Exit:** current Group TaskRecord, TIA AgentTaskEnvelope/Result and EventEnvelope are reconciled; migration/compatibility plan and schema tests approved; Foundation remains permission authority.

### Workstream C — Shared operating systems
Implement in order:
1. Service catalogue and department ownership.
2. Task intake, workflow, dependencies, handoff acceptance/rejection and escalation.
3. Workforce eligibility/capacity interface.
4. Evidence/document/knowledge lifecycle and permission-aware retrieval.
5. Approval/review and audit integration.
6. Prompt/tool/evaluation registries and version lifecycle.
7. Reporting, KPI and usage/cost read models.
8. Internal communication/announcement adapter only after native task/decision semantics are complete.

**Exit:** representative shared services integrated and tested; no duplicate systems of record; cross-scope and approval controls verified.

### Workstream D — Department domain systems

| Order | Department | First implementation focus | Dependencies |
|---|---|---|---|
| D01 | Operations | Service catalogue, task contract, handoffs, status, escalation and process improvement | Workstream B/C |
| D02 | Technology | SDLC/security/release, service inventory, runtime integration and operations | Workstream B/C |
| D03 | AI Research | Evidence/source registry, research briefs, tool comparison, experiment and innovation portfolio | Knowledge, Technology, Finance, Legal |
| D04 | Learning/Knowledge | Content/document lifecycle, retrieval, SOP/prompt registry and learning paths | Evidence/storage, permissions, HR |
| D05 | Legal/Governance | Jurisdiction/source registry, contract obligations, compliance calendar and counsel escalation | Evidence, approval, Finance, Operations |
| D06 | Finance | Budget/forecast, accounting integration, cost models, tax profiles and reconciliations | Legal entity facts, evidence, approvals |
| D07 | Strategy | Market/sector intelligence, opportunity qualification, business case and portfolio | Research, Finance, Legal, Operations |
| D08 | Marketing | Audience research, creative assets, campaigns, listings, leads and analytics | Strategy, Legal, Finance, evidence |
| D09 | HR/Talent | Competency registry, skills/capacity matching, agent profiles and human workforce lifecycle | Foundation identity, Knowledge, privacy/legal |

**Exit:** each department's P0 task types have registered schemas, tool manifests, prompt packages, evaluation cases and owner-approved procedures.

### Workstream E — Tool/provider evaluation and controlled pilots
- Evaluate candidate SaaS/tools only after task use cases and data classes are known.
- Score terms, privacy, security, API, quotas, cost, exportability, fallback and human workflow.
- Prefer existing platform capabilities and free/manual processes when adequate.
- Pilot only in bounded, approved, non-production scope.
- Paid activation, credentials, external data transfer and production deployment require separate Owner approval.

**Exit:** every adopted tool has a decision record, owner, integration boundary, permission model, cost/limit policy and exit path.

### Workstream F — Evaluation, training and acceptance
- Build normal, incomplete, ambiguous, conflicting, adversarial, permission-denied, cross-scope, tool-failure, duplicate and recovery test cases.
- Run prompt/tool/model regression against approved synthetic/authorized datasets.
- Train Agents and any human operators using versioned playbooks.
- Measure quality, evidence discipline, repeatability, cycle time, cost and error rates.
- Run SCN-001 through SCN-006 from the cross-department scenario pack.

**Exit:** scenarios pass, defects resolved or accepted, dashboards and runbooks available, CEO/Owner sign-off recorded.

## 3. Priority classification

- **P0 — Blocking:** identity/scope/permissions, task contracts, service ownership, evidence, approvals, audit, handoffs, prompt/tool/evaluation versioning, critical security and data integrity.
- **P1 — Needed for core commercial operations:** finance costing/tax inputs, legal/regulatory source capability, research/market intelligence, strategy qualification, marketing communications, knowledge and operational reporting.
- **P2 — Expansion:** advanced LMS, advanced BI, automated marketplace publishing, broader HRIS, advanced collaboration products, advanced campaign automation and additional provider integrations.
- **P3 — Deferred until justified:** virtual office/avatars, unnecessary real-time communication features, complex autonomous loops and speculative integrations.

Priority is about dependency and business risk, not the perceived prestige of a department.

## 4. TIA resume gate

TIA feature work may resume only after:
- All nine DOS are reviewed and accepted as sufficient for initial operating scope.
- P0 task definitions and service catalogues are approved.
- Group Work Item ↔ Agent Execution contracts are reconciled and tested.
- Foundation identity, scope, permission, secret and approval boundaries are verified end-to-end.
- Required evidence/document/knowledge path is secure and traceable.
- Required Finance, Legal, Strategy, Research, Marketing, Operations and Technology workflows exist at minimum viable level.
- Prompt/tool/evaluation packages are versioned and regression-tested.
- SCN-003 TIA commercial cycle passes in controlled test conditions with real evidence inputs and correct approval stops.
- No unresolved critical security, legal, financial or operational risk remains.
- Owner explicitly accepts readiness and authorizes resumption.

## 5. Not required before TIA resumption

The following are not blockers unless the initial business model proves they are needed:
- Fully automated HRIS/payroll for future human workforce.
- Every possible accounting ERP module if an approved external accounting system will be system of record.
- Fully autonomous marketplace/social publication.
- Paid CRM/marketing automation platform.
- Video calls, avatars or virtual office.
- Full enterprise automation of every AD-001..AD-073 architecture.

## 6. Governance and change control

- Existing merged TIA work is preserved; no rewrite or rollback is implied.
- No new central department or employee role is created by this roadmap.
- Shared services are implemented once; departments own domain processes and data.
- Architecture decision changes remain subject to the Architecture Master Register process.
- Paid services, production providers, external outreach, legal/financial commitments, production deployment and launch require explicit approval.
- Every milestone reports design, specification, implementation, test, integration and operational state separately.
