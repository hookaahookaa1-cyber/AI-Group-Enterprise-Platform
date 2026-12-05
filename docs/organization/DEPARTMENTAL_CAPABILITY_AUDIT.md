# AI Group Departmental Capability Audit

**Status:** Owner-directed audit and specification work in progress  
**Authority:** Owner instruction, 28 November 2026  
**Scope:** All nine central departments and the shared operating capabilities required to make them executable  
**Execution constraint:** Pause feature expansion of TIA, Telegram, voice/calls, external integrations and launch work while this audit is in progress. Necessary corrections to existing foundations and documentation are allowed. No paid activation, production credentials, external outreach, deployment or live operation is authorized by this audit.

## 1. Purpose

The purpose is to establish whether each AI Group department is a real, bounded professional operating function rather than a named Agent with a job description.

The audit must define what each department is professionally expected to do, what operating systems and tools it needs, what knowledge and data it relies on, how work is performed, what outputs it must produce, how quality is measured, and where human review or Owner approval is mandatory.

The intended outcome is an organization capable of receiving a well-formed task, routing it to a competent function, executing it within explicit boundaries, producing evidence-backed outputs, measuring performance, learning from reviewed outcomes and improving without silently expanding its authority.

## 2. Source baseline and interpretation

This audit extends, and must not silently replace, the approved source baseline:

- AI Group Organizational & Leadership Manual: organizational purpose, nine departments, executive authority, director responsibilities, deliverables, KPIs, continuous corporate intelligence and improvement, and the explicit statement that detailed tools/systems per function remain to be completed.
- Implementation Master Blueprint: Group Foundation, Shared Platform Services, Group Operating Systems, TIA Business Systems, requirements, test/acceptance strategy and phased implementation.
- Architecture Master Register: approved architecture catalogue AD-001 through AD-073, cross-architecture boundaries, data ownership, identity/access, integration, operations and governance.
- 01 Master Project Spec and Appendix A: TIA's specialized commercial scope and evidence-first/buyer-first business model.
- Later Owner-approved decisions: stable AI-agent identity with configurable presentation; separate human workforce competency/talent profiles; Owner-reserved approvals and provider/production activation controls.

The source documents distinguish design approval from implementation, testing, integration and operational status. This audit preserves that distinction. It must not claim a capability exists merely because a department responsibility, architecture title or proposed tool is mentioned.

## 3. Non-negotiable operating model

Each department must be specified as a bounded operating system with:

1. **Mandate and service catalogue** — what it owns, serves, and explicitly does not own.
2. **Professional capability map** — business functions and sub-functions, not just agent names.
3. **Process playbooks** — trigger, prerequisites, ordered steps, decision rules, exception paths and completion conditions.
4. **Inputs and data contracts** — required fields, accepted formats, source/provenance, freshness, validation and missing-data handling.
5. **Outputs and deliverables** — defined schemas/templates, evidence requirements, intended recipient and quality threshold.
6. **Tools and integrations** — approved tools, tool purpose, access scope, provider constraints, cost/quota, fallback and prohibited use.
7. **Knowledge and reference sources** — authoritative sources, source hierarchy, update cadence, jurisdiction/sector applicability and citation/evidence rules.
8. **Agent role and prompt package** — role instructions, task-specific prompts, structured input/output schemas, examples, refusal/escalation rules and versioning.
9. **Decision and authority boundaries** — what the agent may decide, recommend, draft, execute, or must escalate; no authority inferred from job title.
10. **Quality assurance** — validation rules, independent review where needed, test cases, error taxonomy and acceptance criteria.
11. **Performance and learning** — operational KPIs, quality metrics, baseline, feedback capture, controlled prompt/tool changes and regression evaluation.
12. **Dependencies and handoffs** — upstream/downstream departments, service expectations, event/task contracts and ownership of shared records.
13. **Security, privacy and compliance** — least privilege, business/tenant scope, sensitive data restrictions, retention, audit and professional/human review.
14. **Continuity and manual fallback** — safe pause, retry, degraded mode, manual steps, recovery and no-duplicate behavior.

An Agent is the execution identity/persona assigned within this system. It is not a substitute for the system, professional process, governed data, tools or quality controls.

## 4. Capability maturity states

Every capability and tool must be assigned exactly one evidence-based state:

| State | Meaning | Minimum evidence |
|---|---|---|
| Concept | Mentioned as an idea or possible need | Source or rationale |
| Designed | Functional behavior and boundaries documented | Approved or clearly proposed design |
| Specified | Inputs, outputs, process, tools, authority and acceptance criteria detailed | Complete capability specification |
| Implemented | Code/configuration exists | Repository path, version/commit and implementation evidence |
| Tested | Defined tests passed | Test IDs, environment, result and defects |
| Integrated | Connected to required platform/department services | Integration test and data/permission flow evidence |
| Operational | Approved real workflow runs reliably | Operational evidence, owner, runbook, monitoring and acceptance |
| Deferred | Intentionally postponed | Reason, dependency, trigger/condition to revisit |

Never collapse these states. “Implemented” does not mean “tested”; “tested” does not mean “integrated”; “integrated” does not mean “operational”.

## 5. Audit method and work order

### Stage A — Source traceability and baseline reconciliation
- Extract every department's approved purpose, responsibilities, deliverables, authority limits and KPIs from the Organizational Manual.
- Map the Blueprint's Group Foundation, Shared Platform Services and Group Operating Systems to the department responsibilities.
- Map relevant AD-001..AD-073 architecture entries to capabilities without inventing missing source detail.
- Record contradictions, duplication, missing requirements and unverified implementation claims.
- Reconcile the current GitHub implementation and tests separately from the design documents.

**Exit gate:** every department responsibility has a source reference or is explicitly marked as a proposed elaboration; no source conflict is silently resolved.

### Stage B — Department capability decomposition
For each of the nine departments:
- Break the mandate into professional functions and sub-functions.
- Define service catalogue and service recipients.
- Define process playbooks and standard task types.
- Specify inputs, outputs, schemas, evidence and completion conditions.
- Define handoffs and ownership of records.
- Define authority boundaries and human review.

**Exit gate:** every responsibility has at least one executable task definition or a documented reason why it is advisory/strategic only.

### Stage C — Tools, knowledge and prompt/toolkit design
For each function:
- Identify required tool categories and candidate tools.
- Compare candidate tools using fitness, licensing/terms, data protection, API availability, access controls, exportability, quotas, cost and fallback.
- Identify authoritative data/reference sources and jurisdiction/sector scope.
- Create versioned prompt packages and structured I/O schemas.
- Define tool permissions and safe-use policy.
- Distinguish native platform capabilities from external SaaS tools and human-operated websites.

**Exit gate:** no tool is approved solely because it is popular or free; each selected tool has a documented use case, risk/cost review and owner.

### Stage D — Implementation and integration mapping
- Map each specified capability to existing code, tests, platform services and architecture decisions.
- Identify missing code, schemas, adapters, permissions, UI, provider choices and runbooks.
- Reuse shared services; do not build nine duplicate task, identity, audit, document or approval systems.
- Keep specialist business logic and data ownership within the responsible department/system.
- Sequence implementation by dependencies and value to the whole enterprise, not by convenience.

**Exit gate:** each capability has a traceable implementation plan, dependency graph, test plan and priority.

### Stage E — Acceptance and workforce enablement
- Build representative task scenarios for each department.
- Test normal, incomplete-input, conflicting-evidence, tool-failure, permission-denial and escalation cases.
- Measure correctness, completeness, evidence quality, policy compliance, latency/cost and repeatability.
- Create onboarding/training material and a controlled change process.
- Only after evidence and Owner approval may an individual capability be activated operationally.

**Exit gate:** each department meets its minimum viable operating standard and cross-department handoffs work in an end-to-end enterprise scenario.

## 6. Department order

All nine departments are in scope. The audit order is chosen by dependency and risk, not organizational rank:

1. Operations & Organizational Management — task contracts, process ownership, service levels, handoffs and exception handling.
2. Technology & AI Systems — tool execution, integration, security, testing, runtime and reliability foundations.
3. AI Research, Innovation & Technology Intelligence — evidence-based discovery and evaluation of tools, sources and methods.
4. Learning, Development & Knowledge Management — governed knowledge, playbooks, prompt packages and training.
5. Legal & Governance — authority, legal/regulatory research boundaries, contracts, compliance and risk review.
6. Finance & Administration — accounting/financial controls, budgeting, cost models and jurisdiction-specific tax intelligence.
7. Strategy & Business Development — market/sector intelligence, business cases, portfolio and opportunity assessment.
8. Marketing & Communications — market research, brand/content/creative, campaign and channel operations, lead measurement.
9. Human Resources & Talent Management — AI/human workforce lifecycle, competency, capacity, performance and future human staffing.

This is an audit/specification sequence, not a reorganization or change to reporting lines. Cross-cutting controls from Legal, Finance, Technology and Operations apply from the beginning even when their detailed department audit occurs later.

## 7. Minimum Department Operating Specification (DOS)

Each department dossier must contain:

- Department ID, name, director/acting assignment, scope and source references.
- Mission, internal/external service recipients and exclusions.
- Service catalogue with service IDs, priority, expected turnaround and escalation.
- Function tree and capability IDs.
- Task types with trigger, required fields, workflow, decision points and completion definition.
- Input/output schemas and canonical record ownership.
- Tools matrix: category, candidate, approved status, purpose, permissions, data class, cost/quota, terms, fallback and evidence.
- Knowledge/source matrix: source, authority level, jurisdiction/sector, refresh policy and citation requirements.
- Prompt/toolkit inventory with version, owner, test cases and change history.
- Authority matrix: may research / analyze / draft / recommend / execute / approve; required human checkpoints.
- QA plan, test suite, measurable KPIs and error handling.
- Integration/handoff map and service dependencies.
- Security/privacy/compliance controls and retention.
- Implementation mapping: existing code, missing work, tests, runtime and deployment status.
- Prioritized roadmap and explicit deferred items.

## 8. Cross-department operating principles

- Shared platform services are reused; specialist departments own their professional processes and domain rules.
- Every task has one accountable owner, a clear requester, scope, due/priority, inputs, output contract and status.
- A handoff is not complete until the receiving department acknowledges the required artifact or records a reasoned rejection.
- Agents work only within their assigned role, active permissions, business scope and tool allowlist.
- Prompts do not grant permissions. Tool Broker/Foundation authorization remains authoritative.
- External communication, publication, paid activity, legal/financial commitments and other reserved actions require the applicable approval.
- Research outputs distinguish verified facts, sourced claims, estimates, assumptions and unknowns.
- The system records the prompt/tool/model versions and evidence needed to reproduce and evaluate material work, subject to privacy and secret-handling constraints.
- Learning from outcomes may improve prompts, playbooks and evaluation sets through controlled versioning; it cannot silently change permissions, models, tools, budgets or reserved decisions.

## 9. Relationship to TIA and the pause

TIA depends on the central departments. Its commercial workflow cannot be considered enterprise-ready if it relies on unsupported or undefined capabilities such as market intelligence, legal/regulatory checks, financial costing, marketing/customer communications, technology operations or knowledge management.

During this audit:
- Do not start new TIA feature work or expand external integrations.
- Preserve the existing TIA design and code; do not discard or rewrite it.
- Allow only fixes needed for security, data integrity, auditability, build/test reliability or audit traceability.
- Map each TIA stage to the department capabilities it consumes.
- Reopen TIA implementation only after the Owner-approved capability readiness gate is met.

## 10. Enterprise readiness gate

AI Group is ready to resume the paused TIA roadmap only when:

1. All nine Department Operating Specifications are completed and traceable to the approved source baseline.
2. Each department has a minimum viable service catalogue, executable task types, input/output contracts and authority boundaries.
3. Critical shared capabilities (identity/access, tasks/workflow, evidence/knowledge, audit, approvals, documents, observability, cost controls) have verified implementation/integration status.
4. Required tools and data sources have been evaluated; selected tools have permission, privacy, terms and cost/fallback decisions.
5. Prompt/toolkit packages are versioned and have representative evaluation tests.
6. Cross-department handoffs and exception/escalation paths pass integrated scenarios.
7. Department KPIs and quality baselines can be measured.
8. No critical unresolved security, legal, financial, data ownership or operational risk remains.
9. The Owner accepts the readiness evidence and explicitly authorizes resumption.

This gate does not require every future enterprise capability or paid provider to be activated. It requires a credible, bounded, testable operating capability for the work AI Group and TIA are expected to perform.

## 11. Change control

This audit is additive to the approved baseline. Any change to organizational structure, reserved authority, legal/financial commitments, production providers, paid services or external action policy requires the normal approval route. Proposed additions must identify whether they are:
- already covered by an approved responsibility/architecture,
- a missing specification of an existing requirement,
- a new capability requiring Owner decision, or
- explicitly deferred.

No new central department, ninth employee, TIA Business Lead position or standalone Contract & Entity Intelligence Agent is created by this audit.


## 12. Parallel specialist-domain coverage review — non-blocking

Apply the companion `docs/organization/SPECIALIST_DOMAIN_COVERAGE_REVIEW.md` progressively as a parallel, non-blocking workstream. It supplies the L0–L4 placement model, specialist-domain inspection hypotheses for D01–D09, cross-department ownership prompts, gap classifications and prioritization guidance.

This review does not pause or reorder W0–W7, does not add a prerequisite to TIA continuation, and does not require all nine departmental reviews to finish before implementation proceeds. Findings are evidence-checked incrementally. A finding enters the active implementation scope only when it directly affects the component currently being built, security, authorization, data isolation or operational correctness. Other findings remain in the Specialist Domain Coverage Backlog for their appropriate existing stage.

The hypothesis lists are prompts, not claims that capabilities are absent or approved. Record each finding as covered, underspecified, missing specification, missing implementation, reusable specialist-pack candidate, company-specific, duplicate, deferred or Owner-decision-required. Do not convert a proposed specialist domain into an organization, employee, reporting-line, architecture, permission or authority change without the applicable Owner approval.

The nine-department/eight-employee baseline and all existing W0–W7 dependencies remain unchanged. Specialist coverage completion is a status of this parallel review only; it is not a Group-engine or TIA acceptance gate.
