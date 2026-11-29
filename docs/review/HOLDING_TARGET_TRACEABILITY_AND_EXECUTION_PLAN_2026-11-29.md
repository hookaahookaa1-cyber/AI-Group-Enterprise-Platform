# Holding Target Traceability & Incremental Execution Plan

**Assessment date:** 2026-11-29  
**Target source:** `AI_Holding_Target_Operating_Model_AR.docx` (uploaded project reference, sections 1–13 and department/output tables)  
**Supporting project sources:** `Implementation_Master_Blueprint.md`, `Architecture_Master_Register.md`, `AI Group – Organizational & Leadership Manual.md`, `01_MASTER_PROJECT_SPEC.md`, `Appendix_A_TIA_Expanded_Business_Vision-1.md`  
**Repository baseline:** `main` at `4e521b9dc1c91e86dd87b182179a09ae9c75ab57`  
**Branch:** `review/holding-target-traceability-2026-11-29`  
**Change type:** Review and planning artifact only. No application code, runtime configuration, provider selection, production deployment, or business scope was changed.

---

## 1. Purpose and assessment rules

This document converts the target Holding Operating Model into a traceable, incremental work plan against the current repository. It is not an implementation declaration.

Status vocabulary:

- **Implemented & tested (reference):** Code exists and relevant repository tests exercise it. This does not mean production operation.
- **Partially implemented:** Some domain logic/contracts/tests exist, but one or more important workflow, integration, evidence, persistence, or acceptance elements are missing.
- **Design/catalogue only:** Architecture, capability metadata, contracts, or plans exist, without a demonstrated working end-to-end capability.
- **Not evidenced:** No adequate code/test/operational evidence was found in the inspected baseline.
- **Not production-verified:** A reference implementation may pass tests, but no live production configuration/provider/environment evidence exists.

No capability is marked complete solely because a module, class, endpoint, or test fixture exists. Synthetic adapters, in-memory repositories, SQLite reference adapters, and test-only authorization fixtures are identified as such.

## 2. Current implemented architecture (repository view)

The repository has a coherent layered direction:

1. **Group Foundation — `src/group_foundation/`**
   - Group/company/business registry and scoped access.
   - Workforce identity, assignments, permissions, governance and approvals.
   - Evidence registry and audit-related controls.
   - SQLite and in-memory/reference adapters coexist; the constructor in `FoundationApplication` defaults to an in-memory repository unless a repository is supplied.
2. **Group Operating Systems — `src/group_operating_systems/`**
   - Department capability metadata and task binding.
   - Task lifecycle, outputs, review, handoffs and SLA workflows.
   - Finance, HR/workforce, knowledge, legal, marketing, meetings, research, strategy, technology, reports and operations services.
   - The capability catalog explicitly describes itself as declarative metadata; it does not itself execute department work or grant authority.
3. **Platform Runtime — `src/ai_group_platform/`**
   - Event/outbox/inbox, scheduler, worker, usage, health, incidents, backup and model/provider registry components.
   - `PlatformRuntime` explicitly composes a caller-supplied SQLite connection; it does not start threads, open network listeners, load credentials or select external providers.
4. **TIA business system — `src/tia/`**
   - Trade requests, discovery-result ingestion, counterparties, website evidence, verification, outreach/RFQ approval, offer intake, landed-cost/risk analysis, reports and agent task contracts/worker.
   - Discovery ingestion says it ingests sourced candidates and does not search the web itself.
   - Website inspection coordinates an adapter and evidence repository; it does not fetch pages itself.
5. **API/UI — `src/ai_group_api/` and `web/src/`**
   - FastAPI health/readiness and optional authentication/model-management routes.
   - Optional D07 venture-intake GET/POST/PATCH API routes now exist behind explicit Foundation session/CSRF composition; there is still no full Owner operating console for the holding and subsidiaries.

This separation is a sound foundation for multi-company growth. The main deficit is not a need to replace these layers; it is the missing integrated venture-evaluation and portfolio lifecycle, plus production integration and operational acceptance.

## 3. Department/capability mapping

The target model's department list is a functional responsibility map. The current approved organizational baseline remains nine central departments/eight central virtual employees (DEC-BASE-013); do not create new departments or employees as a side effect of this mapping.

| Target function | Existing home / evidence | Status | Gap to target |
|---|---|---|---|
| Executive office / central coordination | AI Group CEO/Owner authority in the Organizational Manual; D01 task, handoff, report, meeting and incident capabilities; Foundation approval/decision boundaries | Partially implemented | No demonstrated holding-wide venture intake, department selection, conflict resolution, evidence completeness gate and executive decision pack as one workflow |
| Research & market | D03 research/source/model intelligence; TIA discovery ingestion and evidence/verification | Partially implemented | No live search/source provider accepted; no full market sizing, customer discovery, competitor/substitute and market-demand dossier |
| Strategy & business model | D07 has StrategicObjective, OpportunityRecord, OpportunityStage, market sizing (TAM/SAM/SOM), BusinessCase, revenue evidence and portfolio snapshot; StrategyApplicationService enforces evidence-backed progression and Owner approval | Implemented & tested (reference), partial for holding venture scope | Existing opportunity is a commercial/business opportunity, not a generic incomplete venture brief; business case has limited financial fields and fixed Finance/Legal/Operations reviews; no full pricing/channel/competitive/strategic scenario dossier |
| Finance & investment | D06 budgeting, invoicing, ledger and tax evidence; D06 venture financial scenario calculator; D07 BusinessCase stores forecast revenue, startup/operating cost, assumptions and evidence; TIA landed-cost/margin analysis | Partially implemented | New D06 calculator covers explicit conservative/base/upside periods, unit economics, operating break-even, cash flow, funding need, payback, ROI and user-defined sensitivities; it remains pure/unpersisted and unlinked to D07 BusinessCase, with no tax/FX/financing/discounting or actual-vs-plan integration |
| Technology & product | D02 technology/AI systems and platform runtime; model/provider registries | Partially implemented | No venture-specific technical feasibility/MVP estimate and dependency assessment; production provider/runtime not selected or deployed |
| Operations & resources | D01 operations/tasks/handoffs/SLA/reports; D09 workforce capability and assignment | Partially implemented | No standard operating model and resource plan generated from an approved venture brief |
| Marketing, sales & growth | D08 marketing/communications workflows; TIA outreach drafting and approval boundary | Partially implemented | No validated CAC/funnel/retention/sales-channel model or live CRM/campaign operations |
| Legal & compliance | D05 legal/governance models, workflows and Foundation approval controls | Partially implemented | No jurisdiction-specific legal research/registry integration or qualified legal opinion; incorporation/licensing checklist per venture absent |
| Risk, audit & verification | Foundation governance/audit/evidence; D01 independent review workflow; TIA verification/risk review | Partially implemented | No holding-level independent challenge of every venture dossier, confidence by axis, red-flag gate and evidence sufficiency decision |
| Portfolio & performance | D01 reports/performance metrics; D07 strategy; D06 budgets | Partially implemented | No subsidiary portfolio register, company-level KPI/budget variance, board review, intervention, scale/pivot/stop lifecycle demonstrated |

### Organizational mapping note

The target model describes an executive office plus nine functional areas. The approved Organizational Manual/Decision Register retains nine central departments and eight central virtual employees, with no central TIA Business Lead or ninth central employee. This plan therefore maps target functions into existing departments and control roles without changing headcount or organization. A separate Owner decision is required only if the target is intended to change the approved department/employee baseline or establish a new independent Risk/Audit or Portfolio department. This is not a prerequisite for documenting and testing the capabilities inside the existing structure.

## 4. Target requirement traceability matrix

| Target requirement (source section) | Current evidence in repository | Status | Acceptance evidence still required |
|---|---|---|---|
| Holding is one coordinated platform, not disconnected chatbots (§1, §3) | Foundation, Operating Systems, Platform Runtime and TIA packages; architecture boundaries and task handoff tests | Implemented & tested (reference), partial as a whole | One end-to-end multi-department holding workflow with shared project context and governed authority |
| Owner retains reserved decisions and approvals (§1, §4.8, §9) | Foundation approval workflow, role/permission registries, trusted request context, SoD tests | Implemented & tested (reference) | Production identity/session, Owner MFA/enrollment and deployment acceptance |
| Capture incomplete venture idea and clarify assumptions (§2, §4.1) | TIA trade request lifecycle; D01 task creation; D07 strategy domain | Partially implemented | Generic venture intake/Project Brief, versioned assumptions, missing-info questions and decision history |
| Create unified Project Brief (§4.2) | D07 OpportunityRecord captures market, geography, customer problem, buyer segment, solution, source/evidence refs, forecast and stage; versioned SQLite repository | Partially implemented | It requires a sufficiently formed, evidence-backed opportunity at creation; it is not an intake record for an incomplete idea and has no versioned assumption/unknown register or cross-department project aggregate |
| Select and dispatch participating departments (§4.3) | D01 capability catalog, task envelopes, workforce assignment and cross-department handoff | Partially implemented | Tested orchestration policy that selects departments from venture type/risk and creates parallel/sequential work packages |
| Gather current, reliable, attributable evidence (§4.4) | Foundation evidence; TIA evidence/source metadata; discovery and website adapter ports | Partially implemented | Approved live source connectors, freshness/quality rules, corroboration and source terms review |
| Build conservative/base/upside financial scenarios and sensitivities (§4.5) | D06 `VentureFinancialModel` calculates three explicit scenarios, period cash flows, contribution/unit, break-even, funding need, payback, ROI and user-defined sensitivity; D07 BusinessCase remains the approval record | Partially implemented | Calculator is pure and not persisted/authorized or linked to D07 BusinessCase; no tax/FX/financing/discount rate or reconciliation to actual finance records |
| Independent challenge and rework (§4.6) | D07 requires independent market-sizing review and distinct Finance, Legal and Operations reviewers on BusinessCase; Foundation SoD; D01 task review; TIA risk review | Partially implemented | Existing D07 review is a fixed three-function sign-off, not dynamic participation by relevant departments; no holding-wide red-team challenge, severity/contradiction register or universal rework loop |
| Executive consolidated recommendation (§4.7) | Group reports and TIA reporting | Partially implemented | One venture decision report with recommendation, rationale, evidence, per-axis confidence, unknowns and transition criteria |
| Five explicit decision options (§6) | Foundation decisions/policies and TIA risk records | Not evidenced as the target venture decision policy | Decision enum/policy for proceed, pilot, more information, defer, reject; critical vetoes and override rationale |
| No incorporation/spend/commitment before Owner approval (§4.8, §9) | Owner-only reserved approval model, permissions and approval workflows | Implemented & tested (reference) | Enforce the same approval gate in venture plan creation, purchase/contract/integration actions and production APIs |
| Convert approval into formation/launch plan (§7) | D01 tasks, D06 budgets, D02 technology, D08 marketing and D09 workforce services | Not evidenced as a connected workflow | Approved decision-to-plan transformation with milestones, budget, owners, shared services and subsidiary-specific capabilities |
| Subsidiary operating support and portfolio monitoring (§2, §7) | D07 opportunity/revenue pipeline snapshot; D01 operational reports and task performance; D06 budgets | Partially implemented | Existing portfolio read model is commercial-opportunity scoped; subsidiary-level company KPI baselines, actual-vs-plan, capital allocation, periodic review and scale/pivot/stop decisions remain unproven |
| Shared platform services and data isolation (§8) | Foundation scope model, permissions, runtime components and architecture registers | Implemented & tested (reference), not production verified | Multi-company integration acceptance on selected production database/identity and provider boundaries |
| Human-in-the-loop, evidence, source traceability and audit (§9) | Foundation approvals, evidence, audit; TIA source/evidence references; SoD tests | Implemented & tested (reference), partial end-to-end | Venture-specific evidence completeness, confidence freshness, audit retention and production immutable/anchored audit |
| Quality, security, privacy and retention (§8–9) | Foundation permissions, evidence metadata, audit hash chain/anchor contract, health and backup reference | Partially implemented | Production retention, privacy/jurisdiction policy, independent anchor provider, immutable archive, security operations |
| Staged build and proof before autonomy (§9–10) | Phase gates and reference acceptance process in Blueprint/Phase Tracker | Implemented as governance process | Preserve gate discipline through each new venture workflow and production release |

## 5. Critical gaps and risks

### G0 — Must close before the target holding workflow can be accepted

1. **No generic incomplete-idea intake and holding Project Brief.** D07 already has a substantial evidence-backed Opportunity → Market Sizing → Business Case → Owner Approval lifecycle. However, OpportunityRecord is created only after source/evidence references exist and does not serve as the generic first capture for an incomplete founder idea; the existing D07 flow should be extended, not replaced.
2. **No holding-level venture orchestrator.** D01 can create/assign/handoff tasks, and D07 has an existing gated opportunity/business-case workflow. No proven process translates an initial venture brief into the relevant D01 work packages, binds outputs back to the D07 record and reconciles them into one decision dossier.
3. **No integrated evaluation report and decision policy.** Current reports do not demonstrate the target's nine evaluation dimensions, per-axis confidence, explicit unknowns and five decision outcomes.
4. **No approved decision-to-formation workflow.** Existing task and budget components are not yet connected to create a subsidiary plan after explicit Owner approval.
5. **No portfolio-level subsidiary lifecycle.** Company-level actual-vs-plan, KPI, capital allocation and intervention workflows are not evidenced as one product capability.
6. **Production boundary is incomplete.** Phase 6 remains in progress; Phase 7 launch and Phase 8 expansion have not started.

### G1 — Required for credible operational use

- Live research/search and website/browser source adapters with documented terms and source quality.
- Production identity/OIDC configuration, session controls and role/grant provisioning.
- Production persistence, queue/broker and process supervision.
- Independent immutable audit archive and production anchor/custody decision.
- External monitoring, alerting, incident ownership, runbooks and recovery tests.
- Real provider integrations and measured cost controls.
- Data classification, retention and jurisdiction-specific policies.

### G2 — Growth capabilities

- CRM and campaign delivery; partner and customer portals.
- ERP/banking/payment/tax integrations where approved.
- Subsidiary-specific domain expert workflows and professional sign-offs.
- Advanced portfolio analytics and cross-company shared-service cost allocation.

## 6. Recommended incremental delivery sequence

This sequence preserves the existing packages. New work should be additive and use existing Foundation, D01 task, evidence, approval, report and audit services wherever they meet the contract. Each increment must be isolated, tested, and reviewed before the next.

### Track 0 — Phase 6 completion (continue existing work; do not restart)

**Goal:** Finish production-neutral operational acceptance and close only evidence-backed gaps.

- Complete live OIDC configuration and trusted Owner enrollment in a controlled environment after approved provider setup.
- Decide and provision the production database, queue/broker, secret manager, object/evidence storage and deployment environment only through the existing Owner decision process.
- Connect external process supervision, durable monitoring/alerting, incident escalation and runbooks.
- Select external immutable audit anchor/archive, retention and custody.
- Repeat authorization, isolation, restart, concurrency, backup/restore and failure-injection tests on selected infrastructure.
- Re-run Phase 6 TIA request-to-report with authorized real source/provider adapters before unpausing TIA.

**Exit:** Phase 6 matrix closed with provider/environment evidence, Owner-approved residual risks and explicit operational acceptance. No launch is implied.

### Track 1 — Venture intake and Project Brief (extend D07; do not create a parallel strategy engine)

**Goal:** Create a generic, versioned project record without changing TIA request models.

- Define venture brief domain model: idea, problem, customer, proposed solution, geography, revenue hypothesis, constraints, assumptions, evidence gaps, owner, scope and lifecycle.
- Link the venture to Foundation Group/Company/Business scope, but do not create a legal entity automatically.
- Add versioning, status transitions, decision history and evidence references.
- Add acceptance tests for incomplete briefs, version changes, scope isolation and audit.

**Exit:** An initial idea can be captured, revised and traced without starting research or spending.

### Track 2 — Departmental evaluation orchestration

**Goal:** Reuse D01 task and handoff lifecycle.

- Create an explicit evaluation plan with selected departments, task definitions, dependencies, deadlines, deliverable contracts and required evidence.
- Use existing catalog binding and handoff workflow; do not let the catalog itself imply execution or authorization.
- Support parallel work where independent and sequential work where dependencies exist.
- Enforce scope, assignment, least privilege, idempotency and review requirements through Foundation.
- Add synthetic end-to-end tests first; live execution only after Phase 6 gates.

**Exit:** One venture brief produces a reproducible set of scoped departmental work packages and tracked outputs.

### Track 3 — Evidence-backed evaluation work products

**Goal:** Build reusable evaluation outputs, not free-form report prose.

- Research/market: segment, demand evidence, competitor/substitute map, pricing and source freshness.
- Strategy: value proposition, positioning, revenue model, pricing, channels and options.
- Finance: extend the existing D07 BusinessCase with setup/run-rate detail, unit economics, period cash flow, break-even, funding and scenario sensitivity; retain current approval and review controls.
- Technology/product: architecture options, MVP scope, effort, external dependencies and security/privacy issues.
- Operations/resources: operating workflow, roles, capacity, automation and human checkpoints.
- Marketing/sales: acquisition funnel, channel assumptions, CAC hypothesis, retention and pilot plan.
- Legal/compliance: jurisdictional questions, permits/contracts/IP/privacy checklist and expert referral.
- Risk/audit: independent challenge, source/accounting checks, severity, confidence and unresolved contradictions.
- Portfolio/performance: strategic fit, capital competition, shared-service demand and post-launch KPIs.

**Exit:** Every material assertion is classified as sourced fact, estimate, assumption or recommendation and links to evidence or an explicit evidence gap.

### Track 4 — Consolidated venture decision report

**Goal:** Provide the exact target decision artifact.

- Build report sections from accepted departmental outputs.
- Show confidence separately by axis, evidence quality/freshness, missing data, scenario assumptions, risks and mitigation.
- Support five outcomes: proceed, limited pilot, more information, defer, reject.
- Define critical vetoes (e.g. unresolved legal/safety/security issue) and require rationale for overrides.
- Keep recommendation separate from Owner decision; no score may automatically authorize incorporation, expenditure or external commitments.

**Exit:** A complete synthetic venture scenario yields a reviewable report and a recorded Owner decision with full audit trace.

### Track 5 — Approval-to-formation plan and subsidiary monitoring

**Goal:** Turn an approved recommendation into controlled execution.

- Create formation/launch plan only after explicit Owner approval.
- Generate milestones, budget proposal, accountable roles, MVP, dependencies, shared-service selections and specialist capability requirements.
- Establish subsidiary KPI and budget baselines and actual-vs-plan review.
- Add periodic scale/pivot/stop recommendations, all subject to authority policy.
- Test denial before approval, scope changes, budget overrun, and approval revocation.

**Exit:** Approved venture plan and company-level performance review work end-to-end in a controlled test environment.

### Track 6 — Controlled expansion

Only after launch and operating evidence: add live providers, subsidiary-specific systems, CRM/ERP and advanced portfolio features as approved. Do not introduce provider spend or new legal/regulated activity without explicit Owner approval.

## 7. Required test strategy

Every increment must include:

1. Unit tests for invariants and validation.
2. Repository tests for persistence, reopen and migration where applicable.
3. Authorization tests for role, assignment, exact scope, revoked identity and cross-company denial.
4. Evidence tests for provenance, freshness, classification and integrity.
5. Workflow tests for retries, idempotency, handoff, rejection, escalation and recovery.
6. End-to-end scenario tests using clearly labelled synthetic adapters.
7. Provider contract tests separately from synthetic tests.
8. Live integration acceptance only after provider approval and controlled environment setup.
9. Regression of relevant existing Phase 1–6 suites.
10. Explicit test report: environment, commit, run ID, passed/failed/skipped, known limitations and approver.

A green synthetic suite is reference acceptance only. It must not be described as production operation.

## 8. Immediate execution backlog

| Order | Work item | Existing assets to reuse | Deliverable / exit condition | Gate |
|---|---|---|---|---|
| 0.1 | Refresh Phase 6 gap matrix from current main and preserve current TIA pause | Phase Tracker, Phase 6 Gap Matrix, current CI | One current evidence ledger with exact unresolved items | No Owner decision unless provider/cost choice is needed |
| 0.2 | Validate D01 task/handoff/catalog activation state | D01 catalog seeds, task application, handoffs, evaluation runner | Record approved vs draft catalogue state and a cross-department acceptance test | Owner approval required for catalog production activation |
| 0.3 | Verify Foundation-to-API identity/session composition | FoundationApplication, OIDC routes, API dependencies | Controlled configuration checklist and integration tests | Provider/credential decision is Owner-gated |
| 1.1 | Draft venture brief requirements and domain contract | Foundation scope/evidence/audit, D07 strategy | Reviewed domain contract and state machine | No new legal entity or spending |
| 1.2 | Draft evaluation plan contract and orchestration policy | D01 task catalog, workforce assignment, handoffs | Reproducible task graph and department selection tests | No autonomous external actions |
| 1.3 | Define evaluation report schema and confidence model | Group reports, TIA reporting, evidence models | Schema with fact/estimate/assumption/recommendation and per-axis confidence | Owner approval for final decision policy |
| 2.x | Implement tracks 1–4 incrementally | Existing services and test patterns | Venture evaluation reference workflow | Approval gate before formation |
| 3.x | Implement formation and portfolio lifecycle | Existing D01/D06/D07/D09 capabilities | Approved-plan and subsidiary performance scenario | Owner approval for commitments |
| 4.x | Production deployment and expansion | Phase 6/7/8 controls | Production acceptance and launch approval | Explicit Owner launch approval |

## 9. Important decision register items (do not silently assume)

1. **Department structure:** Target functional list includes risk/audit and portfolio/performance as distinct functions, while the approved organization baseline remains nine departments/eight central employees. This plan maps them to existing roles/departments. Owner decision is needed only if a separate department or staffing change is intended.
2. **Venture lifecycle authority:** The target says the Owner decides formation and material capital allocation. Before Track 4/5, the exact delegated authority and thresholds for pilot budgets, recurring spend, contracts and hiring must be explicitly approved.
3. **Legal jurisdiction and entity model:** The target does not establish a legal holding or subsidiaries. Country-specific incorporation, privacy, tax, retention and licensing decisions remain open until a real venture/jurisdiction is selected.
4. **Production providers:** Database, identity, queue, search/browser, model, storage and hosting remain unselected. This plan does not select or activate them.
5. **Reuse boundary:** D07 Strategy & Business Development is the existing holding-level opportunity/business-case system and should remain the source of truth for the evidence-backed commercial opportunity, market-sizing, business-case approval and opportunity revenue pipeline. The new capability is limited to pre-evidence venture intake and cross-department orchestration/report composition.\n6. **TIA relationship:** The approved baseline keeps TIA as the first operating business (Trade Facilitator & Commercial Intelligence) rather than the holding's generic venture portfolio engine. TIA remains a business system and can provide trade/market intelligence where relevant.

## 10. Source and evidence index

- Target operating model: uploaded `AI_Holding_Target_Operating_Model_AR.docx`, sections 1–13 and tables (target requirements and output acceptance).
- Organizational baseline: uploaded `AI Group – Organizational & Leadership Manual.md`, especially §§3–7, 17–24, 29–42.
- Implementation sequence: uploaded `Implementation_Master_Blueprint.md`, especially §§3–13, 17–21.
- Architecture baseline: uploaded `Architecture_Master_Register.md`, AD-001–AD-073 and §§5–12.
- TIA original scope: uploaded `01_MASTER_PROJECT_SPEC.md` and `Appendix_A_TIA_Expanded_Business_Vision-1.md`.
- Repository implementation status: `docs/implementation/PHASE_TRACKER.md`.
- Phase 6 operational gaps: `docs/implementation/PHASE6_OPERATIONAL_ACCEPTANCE_GAP_MATRIX.md`.
- Approved constraints: `docs/governance/DECISION_REGISTER.md`.
- Relevant implementation paths: `src/group_foundation/`, `src/group_operating_systems/`, `src/ai_group_platform/`, `src/tia/`, `src/ai_group_api/`, `web/src/`, and `tests/`.

**Progress update (2026-11-29):** D07 pre-evidence venture intake and opt-in Foundation-authenticated API routes are merged. D06 also has a pure evidence-labelled three-scenario financial calculator. The latest financial-model acceptance run passes 417 tests across 68 modules; this does not represent production deployment.\n\n**Assessment conclusion:** Preserve the existing architecture and avoid a parallel strategy engine. D07 already implements an evidence-backed opportunity, market-sizing, multi-department business-case review, Owner approval and opportunity revenue pipeline. Finish Phase 6 as already authorized, then extend D07 with a pre-evidence venture intake and compose it with D01 orchestration, Foundation controls and existing departmental work products. Do not weaken existing evidence gates, convert TIA into the holding portfolio system, create a new architecture number, or start production launch/paid integrations without the relevant Owner decisions.


**Owner decision and implementation update (2026-11-29):** DEC-VENTURE-001 is approved. The default evaluation plan requires D07 coordination, D03 research, D06 finance, D05 legal/compliance and D01 operations. D02, D08, D09 and D04 are selected only when explicit venture-profile tags match the documented capability triggers. An independent reviewer must be distinct from preparers and the Owner decision-maker; this is a control, not a new department. The initial implementation is a deterministic, non-dispatching plan builder linked to a discovery-ready `VentureIntakeBrief`, preserving Foundation scope and a dependency graph. It does not create D01 tasks, assign staff, initiate research, persist a plan, approve spending, incorporate a company or create external commitments. Production execution, authorization and persistence remain separate future increments and are still gated by Phase 6 and Owner authority.


**Further venture workflow delivery (2026-11-29):**
- PR #387 merged: DEC-VENTURE-001 and deterministic conditional department selection with dependency-ordered draft work packages and a mandatory independent-review gate.
- PR #390 merged: SQLite reference persistence and Foundation exact-scope create/read/list authorization with strategy audit events for evaluation plans. Permission references remain injected; no role grants or default authority were created.
- PR #391 merged: evidence-traceable 12-section recommendation report matching the Holding Target Operating Model, claim classification (sourced fact, estimate, assumption, recommendation), evidence/assumption references, per-section confidence rationale, source quality/freshness notes, complete selected-department output references, independent review, and five recommendation outcomes.
- Latest enterprise acceptance on the report increment: 443 tests passed, 0 failures, 0 errors, 0 skipped. This remains reference acceptance only.
- The report cannot record or substitute for the Owner decision. Critical vetoes require explicit Owner risk acceptance; formation, spend and external commitments remain unauthorized. No D01 task dispatch or live provider execution is wired by these increments.


**Venture creator governance and API increment (2026-11-29):**
- DEC-VENTURE-002 is approved: initial idea creation is available to the Owner, the currently active AI Group CEO and D07 Strategy & Business Development role. CEO and D07 grants are explicit Owner-controlled Foundation role-permission mappings at Group scope; read/update and all execution/commitment permissions remain separate.
- PR #392 merged: added an explicit Owner-invoked, idempotent provisioning operation for CEO/D07 creator grants. It does not run at application startup and fails closed if approved roles or active Group-scope assignments are missing.
- The CEO role identifier was made stable and independent of the current employee holder so creator permission follows the CEO role through the Owner-approved succession lifecycle in DEC-ORG-001, not the former holder's employee ID.
- PR #393 merged: added optional authenticated API endpoints to create, read and list evaluation plans. Plan creation requires an authorized discovery-ready intake, session/CSRF controls, Foundation-scoped authorization and audit. API composition remains opt-in.
- Latest one-shot D01-D09 enterprise acceptance after these changes: 453 tests passed, 0 failures, 0 errors, 0 skipped.
- No tasks are dispatched, employees assigned, research executed, spending approved, company incorporated or external commitments made. Phase 6 production gates remain open; TIA remains paused.


**Recommendation report governance increment (2026-11-29):**
- PR #394 merged: added immutable SQLite reference persistence for venture evaluation reports, Foundation-scoped create/read/list authorization and D07 audit events.
- Report creation now requires an injected independent-review verifier to validate the review reference, reviewer employee, preparation team, authoritative Owner principal, plan and scope. The service fails closed when the verifier is absent or does not confirm the review.
- The report remains immutable and advisory; no Owner decision, risk acceptance, task dispatch, spend, incorporation or external commitment is inferred from a recommendation.
- Latest D01-D09 acceptance after this increment: 468 tests passed, 0 failures, 0 errors, 0 skipped.


**Report API delivery (2026-11-29):**
- PR #395 merged: optional authenticated endpoints submit, read and list immutable venture recommendation reports tied to a persisted evaluation plan.
- Submission requires exactly the 12 report sections and output references for every selected department. Claim classification, evidence/assumption references, per-axis confidence and source quality/freshness notes are preserved.
- Report persistence requires two independent injected checks: (1) artifact/evidence verifier confirms department outputs and evidence references; (2) independent-review verifier confirms the reviewer, preparers, Owner principal, plan and scope. Either missing or negative verification fails closed.
- Latest D01-D09 enterprise acceptance: 476 tests passed, 0 failures, 0 errors, 0 skipped.
- These API routes remain opt-in; the default application does not compose or activate venture services. Production providers, immutable evidence storage/retention, live departmental execution and Phase 6 operational acceptance remain outstanding.


**Final Owner decision gate (2026-11-29):**
- PR #396 merged: added one immutable Owner-only decision record per verified venture report, with outcomes proceed, limited pilot, request more information, defer and reject.
- The Owner must provide a reason when overriding the report recommendation. Approval in the presence of critical vetoes requires explicit risk acceptance and rationale. A limited-pilot approval requires measurable success/stop criteria.
- The record is explicitly non-executing: it does not dispatch tasks, assign employees, authorize spend, form a company or create external commitments. Those remain separately governed gates.
- Latest D01-D09 enterprise acceptance: 484 tests passed, 0 failures, 0 errors, 0 skipped.


**Owner decision API delivery (2026-11-29):**
- PR #397 merged: added opt-in authenticated POST/GET routes for the Owner-only final venture decision record. The application service verifies the enrolled Owner principal; D07/CEO creator rights do not confer this authority.
- CSRF is required for decision submission, trusted session for readback, and audit records retain the actual Owner principal and employee attribution.
- Latest D01-D09 acceptance: 494 tests passed, 0 failures, 0 errors, 0 skipped.
