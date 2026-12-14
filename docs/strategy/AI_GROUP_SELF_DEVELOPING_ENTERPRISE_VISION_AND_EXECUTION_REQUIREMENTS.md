# AI Group — Self-Developing Enterprise Operating Vision & Execution Requirements

**Document type:** Group-wide operating vision and implementation clarification  
**Status:** Proposed implementation baseline for Owner/CEO review; does not supersede approved architecture decisions  
**Scope:** AI Group, all operating Companies/businesses, shared departments, Company Factory and the Group technology platform  
**Related architecture:** AD-044, AD-066, AD-018, AD-019, AD-020, AD-035, AD-038, AD-041, AD-042, AD-014  
**Related implementation baseline:** Departmental Capability Audit Findings; Enterprise Capability Implementation Roadmap  
**Decision authority:** Owner retains reserved decisions; CEO coordinates execution within delegated authority

---

## 1. Executive intent

AI Group is intended to be an enterprise capable of **creating, operating, managing, improving and developing companies—and continuously improving the platform and capabilities through which it does so**.

AI Group is not merely a collection of chat agents, a dashboard, or a software platform that waits for the Owner to identify every task. It must proactively identify business needs, capability gaps, technology and market developments, evaluate possible responses, present material choices to the Owner, and execute approved or delegated work through the responsible departments and shared systems.

TIA is the first operating company/business through which this Group-level capability is to be demonstrated. Building and operating TIA must therefore strengthen and prove the AI Group engine rather than create a parallel company stack.

The governing loop is:

**Observe → Detect need/opportunity → Research → Assess fit and feasibility → Compare build/buy/partner/defer → Estimate value, cost and resources → Recommend → Owner/authorized decision → Design → Implement → Integrate → Operate → Measure value → Learn and improve.**

This is a continuous operating capability, not a one-time project phase.

## 2. Non-negotiable operating principles

1. **Business outcomes lead.** During MVP and controlled commercial experimentation, prioritize measurable commercial learning and results. Controls must be proportionate to the actual data, activity and risk; do not impose enterprise-scale process overhead on public-data experiments without a concrete reason.
2. **Owner directs; CEO orchestrates.** The Owner must be able to communicate with the CEO through the Group Command Center/Dashboard, state outcomes in natural language, ask questions, request changes and make reserved decisions. The CEO translates direction into accountable work, coordinates departments and reports progress and evidence.
3. **Departments discover and improve proactively.** Departments must monitor their domains, identify unmet requirements and capability gaps, and propose improvements. They must not wait for the Owner to specify every missing capability.
4. **Reuse before duplication.** A Company consumes Group shared services and its approved company-specific configuration. Do not create a second database, agent runtime, identity system, task engine, audit system, design system or development platform when an adequate Group capability exists or is planned as the canonical shared capability.
5. **Evidence before claims.** Distinguish documented intent, design, prototype, tested implementation, integrated workflow, deployed service and operationally accepted capability.
6. **Research is not approval.** Research findings and recommendations do not themselves authorize spending, contracts, paid providers, external commitments, production deployment or other Owner-reserved decisions.
7. **Implementation is a managed engineering service.** Approved code changes are delivered through D02/Programming and the authorized repository workflow, with review, tests, CI, traceability and rollback/recovery planning appropriate to impact.
8. **Learning is retained.** Successful, failed, inconclusive and invalidated experiments all produce structured learning; no result is generalized beyond its tested scope.
9. **Company autonomy with Group governance.** Each Company retains its business identity, objectives, data ownership and scoped permissions while consuming Group capabilities under tenant/company boundaries and accountable audit.
10. **Continuous improvement is bounded by authority.** AI Group may detect, analyze, design and prepare improvements continuously. Execution follows existing delegation and approval boundaries.

## 3. Owner–CEO control and interaction model

The Group Command Center/Dashboard is the Owner's primary control surface. It must support a durable conversation and decision workflow, not just display static reports.

### 3.1 Owner capabilities

The Owner should be able to:

- Talk to the CEO through text, voice and relevant document/context attachments.
- State business outcomes, priorities, constraints and questions without having to know the internal department or technical terminology.
- Ask the CEO to investigate a need, assess a proposed technology, compare alternatives, explain a gap or prepare an implementation proposal.
- Change authorized Company or Group configuration through a governed, versioned control surface where the setting is designed to be configurable.
- Ask for a software or workflow change; the CEO routes it to D02/Programming for repository implementation when it requires code.
- Review recommendations, options, assumptions, evidence, costs, dependencies, risks, expected outcomes and unknowns.
- Approve, reject, defer, request changes or set conditions for decisions reserved to the Owner.
- See the resulting task, responsible department, status, repository change/PR, test evidence, release state and post-implementation outcome.

### 3.2 CEO responsibilities

The CEO must:

1. Interpret the Owner's intent and clarify only material ambiguity.
2. Identify the business/company scope and impacted capabilities.
3. Decompose the request into accountable departmental work and shared-service dependencies.
4. Ask the relevant departments for evidence-based assessment.
5. Consolidate conflicting findings and surface trade-offs.
6. Distinguish actions within delegation from Owner-reserved decisions.
7. Present a decision brief with a recommended option and viable alternatives.
8. After the required decision, coordinate implementation and acceptance.
9. Report completion with evidence and any residual limitations.
10. Track whether the expected business value was actually achieved.

The CEO must not imply that an Owner approval occurred when it did not, or represent an internal role-based challenge as independent assurance.

### 3.3 Configuration change versus code change

These are separate delivery paths:

- **Configuration change:** A supported setting (for example, company policy, workflow threshold, model routing policy, feature setting or data-handling mode) is changed through a versioned, authorized Dashboard workflow. The change must show scope, effective time, actor, previous/new value, impact and rollback path.
- **Code/product change:** A behavior not exposed as a supported setting requires a software change. The CEO commissions D02/Programming, which inspects the repository, prepares a design and implementation, updates code/tests/docs, opens a Pull Request and reports CI/review/release status.
- **Architecture or reserved decision:** A material architecture change or Owner-reserved action is presented to the Owner before the restricted implementation or activation step.

A Dashboard conversation alone does not magically modify source code. It must create and track the proper governed work item and repository delivery path.

## 4. Continuous research, technology intelligence and capability discovery

AI Group must maintain an ongoing view of developments relevant to its businesses and its own operating capability.

### 4.1 Research coverage

Research is not limited to AI models. It includes:

- AI models, agents, tools, APIs, orchestration and evaluation methods.
- Software engineering, databases, cloud/runtime infrastructure, security, observability and automation.
- Search, browser, data acquisition, trade intelligence and verification tools.
- Commercial, market, sector, customer, competitor and business-model developments.
- Management, operations, productivity, finance, legal/compliance and organizational practices.
- Emerging requirements of current Companies and likely future operating businesses.
- New internal and external resources, skills, datasets, services and partnerships.

### 4.2 Research outputs

Material findings should be stored as dated, traceable records containing:

- Research question and business decision context.
- Source, publisher, URL or source identifier, publication date and retrieval date.
- Product/model/tool version and jurisdiction/market where relevant.
- Evidence and direct source claims, separated from analyst interpretation.
- Reliability, recency, corroboration, limitations and confidence.
- Alternatives, cost/availability/quota, integration effort and provider dependencies.
- Recommendation, next review date and trigger for re-evaluation.

Do not claim continuous monitoring merely because a one-shot research runner or source registry exists. Monitoring requires an actual schedule/trigger, successful execution evidence, freshness policy, failure handling and a surfaced result.

## 5. Capability and resource gap management

AI Group must know what capabilities it has, what they support, where they are used, and what is missing.

### 5.1 Capability inventory

Maintain a canonical, versioned inventory of:

- Group shared services and their accountable service owners.
- Department services, task types, inputs, outputs, SLAs and escalation paths.
- Company-specific capabilities and their shared-service dependencies.
- Agent roles, prompt packages, tool manifests, evaluation suites and release versions.
- Software components, APIs, data stores, integrations and runtime dependencies.
- Available internal skills, capacity and authorized resources.
- External providers, products, services, contracts, quotas, pricing and exit paths.
- Capability maturity and operational evidence, not merely a list of names.

The inventory must link to existing catalogues, service registries, repositories and knowledge records rather than create competing systems of record.

### 5.2 Gap detection

For each Company and Group function, compare:

- Business objectives and required outcomes.
- Customer, supplier, market and regulatory requirements.
- Current process/service requirements.
- Current capabilities and demonstrated maturity.
- Resource, skill, capacity and dependency constraints.
- Quality, cost, cycle-time and reliability evidence.

A gap record should state the unmet requirement, business impact, affected scope, evidence, urgency, current workaround, dependencies, options and accountable owner.

### 5.3 Resource discovery

Before recommending a new purchase or build, inspect resources already available within AI Group and the relevant Company: shared services, existing code, reusable modules, authorized tools, agent capabilities, knowledge, skills and unused capacity. Record whether a resource is actually available and authorized; do not infer availability from documentation alone.

## 6. Build, buy, partner, reuse or defer assessment

For each material capability gap, evaluate at least the relevant alternatives:

1. Reuse an existing AI Group capability.
2. Extend an existing internal component.
3. Build a new internal component.
4. Adopt an external free/open-source or free-tier service.
5. Purchase or subscribe to an external service.
6. Partner or outsource a bounded part.
7. Defer, monitor or redesign the requirement.

The assessment should compare:

- Fit to business requirements and expected outcome.
- Functional completeness, quality and reliability.
- Delivery time and internal engineering effort.
- Total cost, free-tier limits, usage variability and likely future cost.
- Required people/skills/capacity and opportunity cost.
- Integration complexity and dependencies.
- Data handling, provider terms, licensing, IP and jurisdictional considerations proportionate to the use.
- Security, permissions, auditability and operational burden.
- Portability, exportability, lock-in and exit/replacement path.
- Support, continuity, scalability and failure modes.
- Reversibility and a bounded validation method.

The recommendation must state what can be done internally, what depends on an external service, what is unavailable, what remains uncertain, and what decision or resource is needed. A paid service is never treated as selected or activated merely because it scores highest.

## 7. Departmental operating responsibilities

The following allocation clarifies how the existing departments contribute. It does not create new departments or override their approved mandates.

| Function | Primary responsibility in the improvement loop |
|---|---|
| CEO / Group orchestration | Intake, prioritization, cross-department coordination, decision briefs, delegated execution and outcome accountability |
| D03 AI Research, Innovation & Technology Intelligence | Technology/market scanning, research, evidence appraisal, comparative evaluation, feasibility recommendation, experiment design and results synthesis |
| D02 Technology & AI Systems / Programming | Architecture and engineering assessment, internal build feasibility, repository implementation, integration, testing, release engineering and technical operations |
| D07 Strategy & Business Development | Strategic fit, market/customer/business-model implications, opportunity prioritization and portfolio alignment |
| D06 Finance & Administration | Cost/resource scenarios, budgets, cash/economic implications and realized financial value |
| D05 Legal & Governance | Applicable legal, regulatory, contractual, licensing, IP and policy review |
| D01 Operations | Process impact, service ownership, handoffs, operational capacity, service levels and continuous process improvement |
| D04 Learning & Knowledge | Curated research, reusable knowledge, lessons, procedures and learning distribution |
| D08 Marketing & Communications | Customer/audience insight, proposition, market communication and adoption feedback |
| D09 HR & Talent | Verified competencies, workforce/agent capability, skills gaps and capacity development |
| Relevant Company Owner/Manager | Defines business need, validates operational fit and accepts the delivered capability |

Where a department is unstaffed, an authorized interim role-based decision surrogate may perform a documented internal challenge. It must be labeled as such and must not be presented as independent review.

## 8. Research-to-implementation lifecycle

Every material improvement follows the appropriate stages below. Small delegated changes may use a proportionate path, but must retain traceability.

| Stage | Required output | Accountable lead |
|---|---|---|
| 1. Signal / need | Dated signal, request or observed gap | Requesting Company/department or monitoring function |
| 2. Qualification | Scope, affected outcome, urgency and decision context | CEO with relevant business owner |
| 3. Research | Evidence pack, sources, alternatives and unknowns | D03 |
| 4. Capability assessment | Existing capability/resource map and gap analysis | Relevant department; D02 for technical capability |
| 5. Feasibility and options | Reuse/build/buy/partner/defer comparison | D03 + D02 + relevant specialists |
| 6. Value and resource case | Expected benefit, cost, effort, capacity and assumptions | D07/D06 with CEO |
| 7. Governance review | Applicable legal, security, data, IP and operational constraints | Relevant control owners |
| 8. Decision | Explicit disposition, conditions, authority and rationale | Owner or delegated authority |
| 9. Design | Accepted requirements, architecture, interfaces, acceptance criteria and rollback | D02 with domain owner |
| 10. Implementation | Versioned code/configuration, tests, docs and PR | D02/Programming |
| 11. Integration and acceptance | End-to-end scenario evidence and receiving-owner acceptance | D02 + receiving department/Company |
| 12. Release and operation | Approved deployment/release, monitoring, support and recovery evidence | Service owner and D02 |
| 13. Value review | Actual outcome against baseline, cost and success criteria | Business owner with D06/D07 |
| 14. Learning and refresh | Reusable lesson, updated capability inventory and next review trigger | D04 + D03 + service owner |

A proposal can be rejected, deferred, monitored, tested, developed, purchased, partnered or adopted. Not every research item becomes a project or product.

## 9. Experimentation and MVP operating mode

The MVP must prove the commercial workflow and the Group's ability to improve itself. The process must be lean enough to permit fast learning while preserving traceability and explicit authority boundaries.

- Prioritize experiments that test a real business hypothesis and produce measurable commercial or operational learning.
- Use public and otherwise authorized sources where suitable; preserve source provenance and respect applicable source/provider terms.
- Do not make confidentiality process more restrictive than the actual data and the Owner-approved experiment require.
- Private customer documents, non-public RFQs/offers/negotiations and paid-source/subscription data remain within the designated internal handling boundary unless the Owner explicitly changes the applicable policy through the authorized governance process and the transfer is otherwise permitted.
- Where a task combines public and private inputs, keep the private inputs in internal services. Run separable public research independently rather than forwarding a private-data-derived payload to an external model.
- A test/PoC does not imply production readiness, external commitment, paid activation or commercial launch.
- Record the hypothesis, baseline, success/failure criteria, scope, environment, resource limit, result and rollback/stop condition.
- Failed or inconclusive tests are retained as learning, not hidden or automatically treated as proof that the underlying idea is invalid.

**MVP principle:** use the lightest controls that preserve the Owner's actual boundaries and prevent material unintended commitments. Increase controls when the business, data, legal obligations, customer commitments or operating impact actually change.

## 10. Self-development of AI Group itself

AI Group is also a subject of its own capability discovery and improvement loop.

It must periodically assess:

- Whether its departments can fulfill their approved service catalogues.
- Whether a service has an accountable owner, executable workflow, prompt/tool package, data contract and evaluation.
- Whether shared components are reusable, reliable, maintained and operationally evidenced.
- Whether agent performance, quality, latency, cost and failure rates meet the intended outcome.
- Whether new technology can materially improve the Group's cost, speed, quality, resilience or commercial capability.
- Whether technical debt, unsupported dependencies, duplicated components or provider lock-in are increasing.
- Whether missing skills, tools, capacity, data or integrations prevent delivery.
- Whether the Group's own Owner/CEO/department workflows are effective.

Improvement recommendations must be prioritized by business impact, evidence, effort, urgency, reversibility and dependency—not by novelty or technical prestige.

The Group may autonomously monitor, research, identify gaps, prepare designs and propose work. It may implement routine reversible improvements within explicit delegation. It must present reserved strategic, structural, financial, legal, external-commitment and material architecture decisions to the Owner.

## 11. Required management views

The Dashboard/Command Center should progressively provide the following connected views, reusing existing Group systems:

1. **Owner–CEO workspace:** conversation, instructions, decision requests, approvals and follow-up.
2. **Company health and performance:** objectives, commercial outcomes, operational status, risks and capability dependencies.
3. **Research and technology radar:** new developments, source freshness, relevance, evidence and recommended action.
4. **Capability inventory and gap register:** existing, partial, missing, blocked and unverified capabilities by Company and department.
5. **Build/Buy/Partner decisions:** options, cost, value, internal feasibility, provider dependency and Owner decision state.
6. **Innovation/experiment portfolio:** hypotheses, experiments, results, decisions and adoption status.
7. **Programming delivery:** repository, branch/PR, reviewers, CI, test evidence, release status, defects and rollback.
8. **Resource and cost view:** internal capacity, external dependencies, usage, cost and budget status.
9. **Value realization:** expected versus actual benefit, baseline, measurement period and variance.
10. **Audit and decision history:** who requested, assessed, decided, implemented, approved and accepted each material change.

These are logical views over shared records and workflows, not a mandate to create ten separate applications or databases.

## 12. Capability maturity and truthful status

Use distinct evidence states; do not collapse them into a single AI-generated readiness label:

- **Not specified:** requirement or operating contract is absent.
- **Specified:** approved or draft requirement exists, clearly labeled.
- **Designed:** architecture and interfaces are defined.
- **Implemented:** code/configuration exists in a known branch/commit.
- **Tested:** identified tests passed on an identified commit/CI run.
- **Integrated:** the end-to-end workflow works across its dependencies.
- **Operational:** deployed with accountable ownership, monitoring, support and recovery.
- **Accepted:** the receiving owner/authorized authority accepted the defined scope based on evidence.

Also record partial, blocked, deferred, failed and not assessed states where appropriate. A reference implementation is not automatically an operational service. A passing unit test is not proof of production readiness.

## 13. Implementation gaps to make explicit

The current repository audit identifies important gaps between the approved direction and demonstrated integrated operation. These are requirements for planned implementation, not claims that every capability is absent:

### P0 — Core operating loop

- A canonical, queryable capability/service inventory linked to Companies, departments, code, agents, resources and evidence.
- A structured capability-gap record and workflow from signal through disposition and closure.
- A shared research-to-decision work item with explicit ownership, handoff, status, evidence and decision history.
- An integrated Owner–CEO decision workflow that can create, track and close cross-department requests.
- A decision brief contract covering alternatives, value, costs, resources, dependencies, confidence, unknowns and approval authority.
- A repository delivery workflow connecting CEO requests to D02 tasks, PRs, CI evidence, release and post-release value review.
- A consistent evidence/provenance and knowledge-retention path across research, decisions, implementation and outcomes.
- Department service catalogues and executable workflows with accountable owners and measurable acceptance.

### P1 — Continuous discovery and improvement

- Scheduled/event-triggered research monitoring beyond one-shot source fetches, including freshness, source failures and actionable alerts.
- Technology radar and provider/tool catalogue with version, policy/terms, quotas, pricing, capability, portability and exit path.
- Repeatable build/buy/partner/reuse assessment with internal resource discovery and total-cost/value scenarios.
- Skills and capacity matching based on verified competency, authorization and availability.
- Cross-company capability dependency and reuse map.
- Experiment/PoC portfolio integrated with development and adoption handoffs.
- Outcome measurement comparing expected versus realized commercial and operational value.
- Controlled prompt, tool, workflow and agent improvement with regression/evaluation history.

### P2 — Mature enterprise operation

- Integrated company health and portfolio views with leading and lagging indicators.
- Proactive technical-debt, dependency, security, provider and continuity review.
- Automated but governed recommendation of platform upgrades and architecture evolution.
- Company Factory feedback loop: compare each Company's blueprint and actual operation, identify reusable patterns and improve the Factory itself.
- Continuous learning and training paths derived from validated operational and research outcomes.

The detailed implementation order must be dependency-driven and must reuse canonical Group systems. Do not create parallel registries or databases to satisfy this document.

## 14. Initial acceptance scenarios

The vision is not considered demonstrated until representative scenarios pass with traceable evidence.

### SC-AI-DEV-01 — New technology opportunity
D03 detects a relevant new technology, validates source evidence and freshness, compares alternatives, and produces a recommendation. D02 assesses internal feasibility. D06/D07 estimate cost and business value. CEO presents the decision to Owner. No paid activation occurs without the required decision.

### SC-AI-DEV-02 — Internal capability gap
A Company needs a capability that is not currently available. The Group checks shared resources and existing code first, records the gap, compares reuse/build/buy/partner/defer, routes work to the correct department, and tracks delivery and acceptance.

### SC-AI-DEV-03 — Owner requests a software change
Owner asks CEO through the Dashboard for a business behavior change. CEO identifies whether configuration suffices or code is required. For code, D02 creates a repository-linked task and PR, runs required CI, reports review/release gates, and connects the change to post-release outcome measurement.

### SC-AI-DEV-04 — Company policy changes with business maturity
Owner directs CEO to change a Company policy (for example, data handling, model routing or operating thresholds). CEO identifies the policy owner, affected workflows and impact, presents any reserved decision, then applies a versioned configuration/policy change through the authorized interface and verifies enforcement. A code change is commissioned only if no supported configuration path exists.

### SC-AI-DEV-05 — AI Group improves itself
The platform/department audit identifies a missing or underperforming Group capability. D03 researches possible approaches; D02 maps existing components and internal build feasibility; relevant departments assess operational, financial and governance implications. CEO presents options and executes the authorized choice. The resulting capability inventory and roadmap are updated.

### SC-AI-DEV-06 — Failed experiment produces learning
An approved bounded experiment fails or is inconclusive. The result, method, environment, limitations and evidence are retained. The system determines whether to stop, repeat, redesign, partner or defer; it does not mislabel the hypothesis as disproven outside the tested scope.

### SC-AI-DEV-07 — Reusable capability across Companies
A capability developed for TIA is assessed for Group reuse. D02 and the domain owner separate common platform functionality from TIA-specific business logic, assess tenancy/permissions and operating cost, and propose promotion into a shared service without leaking TIA data or creating duplicate systems.

## 15. Implementation sequence

1. **Baseline and traceability:** map this vision to existing architecture decisions, department mandates, source files, code, tests and CI; classify each requirement using the maturity states in §12.
2. **Minimum shared contracts:** complete the capability/service inventory, gap record, research/decision work item, decision brief, handoff and evidence links using existing Group registries and workflows.
3. **Owner–CEO control loop:** connect Dashboard conversation to CEO orchestration, decision requests, configuration changes and repository-linked programming work.
4. **D03 research loop:** implement actionable research monitoring, evidence records, technology radar, tool/provider comparison and research-to-decision handoff.
5. **D02 engineering loop:** connect accepted requirements to repository tasks, design, PR, CI, release and post-release measurement.
6. **Resource and value assessment:** integrate D06/D07 cost, capacity, commercial case and value realization; include reuse/build/buy/partner/defer.
7. **Cross-department/company scenarios:** execute §14 scenarios and record evidence, defects and residual gaps.
8. **Continuous improvement:** schedule capability reviews, research refresh, service health checks and outcome reviews; feed validated learning back into Company Factory and Group platform roadmaps.

The implementation sequence is a target plan, not evidence that any listed capability is already operational. Active TIA work and previously approved stage gates remain governed by their existing decisions; this document does not silently pause, reorder or waive them.

## 16. Governance and change control

- This document clarifies the intended operating model and implementation requirements. It does not silently amend AD-044, AD-066, department mandates, the Architecture Master Register or Owner-reserved authority.
- Where this document and an existing approved decision appear inconsistent, record the conflict and route it through the applicable decision/change process; do not silently override either.
- Owner decisions, CEO delegated decisions, internal role-based challenges, implementation approvals and independent assurance must be separately identified.
- Any material implementation proposal must identify the source requirement, affected Companies/departments, existing reusable components, code paths, tests, cost/provider dependencies, approval needs, rollout/rollback and acceptance evidence.
- No production deployment, paid service activation, external contractual commitment or commercial launch is authorized by this document alone.

## 17. Source baseline and known limitations

This clarification is grounded primarily in:

- AD-044 — Unified Enterprise Innovation, Research & Experimentation Management Architecture.
- D03 AI Research, Innovation & Technology Intelligence Department Operating Specification.
- D02 Technology & AI Systems Department Operating Specification.
- Departmental Capability Audit Findings.
- Enterprise Capability Implementation Roadmap.
- Existing Company Factory design direction under AD-066.

The repository audit describes a mixture of architecture, draft departmental specifications, reference components and test evidence. It explicitly identifies the gap between generic reference components and complete department-specific executable workflows. The requirements in §13 are therefore a consolidated implementation-gap register, not a claim that no related component exists. Each item must be revalidated against current code and CI when its implementation work begins.
